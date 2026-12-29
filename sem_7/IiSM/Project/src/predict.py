"""Демонстрация распознавания активности по сохранённой модели.

Скрипт загружает модель, обученную :mod:`src.train`, генерирует свежие
синтетические окна от **отложенных** субъектов (они не участвовали в обучении)
и печатает для каждого класса предсказание и вероятности всех четырёх классов.

Примеры
-------
    python -m src.predict --model baseline --demo all
    python -m src.predict --model deep --demo walking
    python -m src.predict --model baseline --demo stairs --n-windows 5

Результаты по каждому окну сохраняются в ``results/demo_predictions.csv``.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from src.generator import CLASS_NAMES, SyntheticAccelerometerGenerator
from src.models import load_model

PROJECT_ROOT = Path(__file__).resolve().parents[1]
MODELS_DIR = PROJECT_ROOT / "models"
RESULTS_DIR = PROJECT_ROOT / "results"

_EXTENSIONS: dict[str, str] = {"baseline": ".joblib", "deep": ".pt"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Демо-распознавание активности по сохранённой модели."
    )
    parser.add_argument("--model", type=str, default="baseline", choices=["baseline", "deep"],
                        help="Какую сохранённую модель использовать.")
    parser.add_argument("--model-path", type=str, default=None,
                        help="Путь к файлу модели (по умолчанию models/<model>.<ext>).")
    parser.add_argument("--metadata", type=str, default=None,
                        help="Путь к метаданным (по умолчанию models/<model>.metadata.json).")
    parser.add_argument("--demo", type=str, default="all",
                        choices=CLASS_NAMES + ["all"],
                        help="Какой класс демонстрировать (all -- все четыре).")
    parser.add_argument("--n-windows", type=int, default=3,
                        help="Число окон на каждого отложенного субъекта для каждого класса.")
    parser.add_argument("--seed", type=int, default=123,
                        help="Seed для генерации демо-окон (не влияет на обучение).")
    parser.add_argument("--out", type=str, default=str(RESULTS_DIR / "demo_predictions.csv"),
                        help="Куда сохранить предсказания по окнам.")
    return parser.parse_args()


def main() -> None:
    # Корректный вывод кириллицы в консоль Windows
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except (ValueError, OSError):  # pragma: no cover
            pass

    args = parse_args()

    model_path = Path(args.model_path) if args.model_path else (
        MODELS_DIR / f"{args.model}{_EXTENSIONS[args.model]}"
    )
    meta_path = Path(args.metadata) if args.metadata else (
        MODELS_DIR / f"{args.model}.metadata.json"
    )

    if not model_path.exists() or not meta_path.exists():
        print(f"Модель не найдена: {model_path}")
        print("Сначала обучите и сохраните модель:")
        print(f"  python -m src.train --model {args.model}")
        sys.exit(1)

    model = load_model(model_path)
    with meta_path.open("r", encoding="utf-8") as f:
        meta = json.load(f)

    class_names: list[str] = meta["class_names"]
    demo_subjects: list[int] = meta["demo_subject_ids"]
    duration_sec: float = float(meta["duration_sec"])
    generator = SyntheticAccelerometerGenerator(
        params=meta["generator_params"], seed=int(meta["generator_seed"])
    )
    rng = np.random.default_rng(args.seed)

    # 1. Генерируем окна отложенных субъектов и предсказываем
    demo_classes = CLASS_NAMES if args.demo == "all" else [args.demo]
    rows: list[dict[str, object]] = []
    windows: list[np.ndarray] = []

    for true_class in demo_classes:
        for subject_id in demo_subjects:
            for _ in range(args.n_windows):
                window = generator.generate_window(true_class, duration_sec, subject_id=subject_id)
                windows.append(window)
                rows.append({"true_class": true_class, "subject_id": subject_id})

    X = np.stack(windows)
    probs = model.predict_proba(X)
    pred_idx = np.argmax(probs, axis=1)

    for row, p, pi in zip(rows, probs, pred_idx):
        row["predicted_class"] = class_names[int(pi)]
        for i, cname in enumerate(class_names):
            row[f"p_{cname}"] = float(p[i])
    df = pd.DataFrame(rows)

    # 2. Печатаем сводку: средние вероятности по классам + accuracy
    print(f"Модель: {model_path} ({args.model})")
    print(f"Отложенные субъекты (не участвовали в обучении): {demo_subjects}")
    print(f"Окон: {len(df)} ({len(demo_classes)} класс(ов) x {len(demo_subjects)} субъектов "
          f"x {args.n_windows})\n")

    header = " | ".join(
        [f"{'истинный':<8}", f"{'предсказание':<12}"]
        + [f"{('P(' + c + ')'):>11}" for c in class_names]
        + [f"{'верно':>7}"]
    )
    print(header)
    print("-" * 72)

    for true_class in demo_classes:
        sub = df[df["true_class"] == true_class]
        mean_probs = [sub[f"p_{c}"].mean() for c in class_names]
        agg_pred = class_names[int(np.argmax(mean_probs))]
        n_correct = int((sub["predicted_class"] == true_class).sum())
        n_total = len(sub)
        line = " | ".join(
            [f"{true_class:<8}", f"{agg_pred:<12}"]
            + [f"{v:>11.3f}" for v in mean_probs]
            + [f"{n_correct}/{n_total}".rjust(7)]
        )
        print(line)

    accuracy = float((df["predicted_class"] == df["true_class"]).mean())
    print(f"\nДемо-accuracy: {accuracy:.4f} ({int((df['predicted_class'] == df['true_class']).sum())}"
          f"/{len(df)})")

    # 3. Сохраняем по-оконные предсказания
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_path, index=False)
    print(f"Предсказания по окнам сохранены: {out_path}")


if __name__ == "__main__":
    main()
