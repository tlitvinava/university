"""
Live-распознавание активности по акселерометру телефона через Phyphox.

Скрипт загружает сохранённую модель, подключается к телефону, читает поток,
приводит его к 50 Гц и на каждом новом окне 128 отсчётов показывает
вероятности четырёх классов. Вероятности сглаживаются экспоненциальным
средним, чтобы подпись не «дрожала».

Остановка — Ctrl+C.
"""
import argparse
import sys
import time
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent))
import numpy as np
from src.features import extract_features
from src.model import load_model
from src.data_loader import LABELS, WINDOW
from src.phone import (
    DEFAULT_PORT,
    FS,
    READ_INTERVAL_S,
    PhyphoxClient,
    PhyphoxConnectionError,
    PhoneSession,
)

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MODEL = ROOT / "models" / "motionsense_rf.joblib"

def parse_args() -> argparse.Namespace:
    """Аргументы командной строки."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ip", required=True, help="IP телефона в локальной сети")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="порт Phyphox")
    parser.add_argument(
        "--model", type=Path, default=DEFAULT_MODEL,
        help="путь к .joblib (по умолчанию models/motionsense_rf.joblib)",
    )
    parser.add_argument(
        "--interval", type=float, default=0.5,
        help="как часто обновлять строку, секунды",
    )
    parser.add_argument(
        "--smooth", type=float, default=0.35,
        help="вес нового окна в экспоненциальном среднем (0, 1]",
    )
    parser.add_argument(
        "--units", choices=("ms2", "g"), default="ms2",
        help="единицы, которые отдаёт Phyphox (по умолчанию м/с^2)",
    )
    return parser.parse_args()

def format_probabilities(probabilities: np.ndarray, classes) -> str:
    """Строка вида ``walking 0.62 | running 0.05 | ...``."""
    by_label = {
        str(label): float(probability)
        for label, probability in zip(classes, probabilities)
    }
    parts = [
        f"{label} {by_label.get(label, 0.0):.2f}" for label in LABELS
    ]
    return " | ".join(parts)

def main():
    args = parse_args()
    if not 0.0 < args.smooth <= 1.0:
        raise SystemExit("--smooth должен быть в интервале (0, 1]")
    if not args.model.exists():
        raise SystemExit(
            f"Модель не найдена: {args.model}. "
            "Сначала выполните python scripts/train_model.py"
        )

    model, metadata = load_model(args.model)
    window = int(metadata.get("window", WINDOW))
    expected = len(extract_features(np.zeros((window, 3), dtype=np.float32)))
    n_features = metadata.get("n_features")
    if n_features is not None and int(n_features) != expected:
        print(
            f"Внимание: модель ждёт {n_features} признаков, "
            f"а извлекается {expected}. Проверьте версию src/features.py."
        )
    classes = [str(label) for label in model.classes_]

    client = PhyphoxClient(args.ip, port=args.port)
    try:
        try:
            selection = client.connect()
        except PhyphoxConnectionError as exc:
            raise SystemExit(f"Ошибка подключения: {exc}") from exc

        print(f"Эксперимент: {client.title or '(без названия)'}")
        print(f"Буферы: {selection.buffer_names}")

        session = PhoneSession(
            client,
            fs=FS,
            window=window,
            units=args.units,
        )
        print(
            f"\nМодель: {args.model.name}; классы: {classes}. "
            "Ctrl+C — остановка.\n"
        )

        try:
            session.start()
        except PhyphoxConnectionError as exc:
            raise SystemExit(f"Не удалось запустить запись: {exc}") from exc

        started = time.monotonic()
        smoothed = None
        last_output = 0.0
        last_length = 0
        connection_lost = False

        try:
            while True:
                try:
                    session.poll()
                except PhyphoxConnectionError as exc:
                    print(f"\n[Связь потеряна] {exc}")
                    print("Проверьте, не погас ли экран телефона и не отключился ли Wi-Fi.")
                    connection_lost = True
                    break

                current = session.latest()
                if current is not None:
                    features = extract_features(current).reshape(1, -1)
                    probabilities = model.predict_proba(features)[0]
                    if smoothed is None:
                        smoothed = probabilities.copy()
                    else:
                        smoothed = (
                            (1.0 - args.smooth) * smoothed
                            + args.smooth * probabilities
                        )
                    now = time.monotonic()
                    if now - last_output >= args.interval:
                        label = classes[int(np.argmax(smoothed))]
                        line = (
                            f"{label:8s} | "
                            f"{format_probabilities(smoothed, classes)} | "
                            f"{now - started:5.1f} с"
                        )
                        print("\r" + line.ljust(last_length), end="", flush=True)
                        last_length = len(line)
                        last_output = now
                time.sleep(READ_INTERVAL_S)

        except KeyboardInterrupt:
            print("\nОстановлено пользователем.")
        finally:
            session.stop()

        if smoothed is not None and not connection_lost:
            print(
                "\nИтог: "
                + format_probabilities(smoothed, classes)
                + f" (всего отсчётов: {session.sample_count})"
            )
    finally:
        client.close()

if __name__ == "__main__":
    main()