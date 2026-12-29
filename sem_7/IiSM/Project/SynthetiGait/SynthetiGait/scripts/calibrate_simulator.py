"""
Калибрует имитатор по реальным данным MotionSense.

Скрипт считает параметры только по обучающим испытуемым из конфига
(по умолчанию 1–16) и сохраняет их в reports/simulator_params.json.
Логика калибровки вынесена в src/calibration.py, чтобы её можно было
переиспользовать для повторных разбиений по людям. Запуск идемпотентен.
"""
import argparse
import json
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent))
from src.calibration import calibrate_classes, round_floats
from src.config import load_config
from src.data_loader import FS, LABELS, WINDOW, load_motionsense

OUT = Path(__file__).resolve().parent.parent / "reports" / "simulator_params.json"

def parse_args() -> argparse.Namespace:
    """Аргументы командной строки."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config", type=Path, default=None,
        help="путь к JSON-конфигу (по умолчанию configs/experiment.json)",
    )
    parser.add_argument(
        "--output", type=Path, default=OUT,
        help="куда сохранить параметры имитатора",
    )
    return parser.parse_args()

def main():
    args = parse_args()
    config = load_config(args.config)
    train_subjects = tuple(config["split"]["train_subjects"])

    X, y, subjects = load_motionsense(subjects=train_subjects)
    print(f"Train windows: {X.shape}, subjects: {sorted(set(subjects))}")

    classes = calibrate_classes(X, y, LABELS, fs=FS, strict=True)
    for label, params in classes.items():
        print(f"[{label}] {int((y == label).sum())} окон -> {params}")

    summary = {
        "dataset": "motionsense",
        "train_subjects": list(train_subjects),
        "fs": FS,
        "window": WINDOW,
        "n_windows": int(len(y)),
        "classes": classes,
    }

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(round_floats(summary), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"Simulator params saved -> {args.output}")

if __name__ == "__main__":
    main()