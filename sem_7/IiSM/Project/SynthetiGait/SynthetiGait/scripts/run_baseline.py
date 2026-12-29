"""
Baseline только на реальных данных MotionSense.

Обучает RandomForest на train-испытуемых из конфига и оценивает на
отложенных тестовых испытуемых. Это опорный результат, с которым
сравниваются real+synthetic и контрольные модели.

Сохраняет reports/baseline_results.json. Параметры берутся из
configs/experiment.json.
"""
import argparse
import json
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent))
from src.config import load_config
from src.data_loader import LABELS, load_motionsense_split
from src.features import extract_features_batch
from src.model import train_and_evaluate

OUT = Path(__file__).resolve().parent.parent / "reports" / "baseline_results.json"

def parse_args() -> argparse.Namespace:
    """Аргументы командной строки."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config", type=Path, default=None,
        help="путь к JSON-конфигу (по умолчанию configs/experiment.json)",
    )
    parser.add_argument(
        "--output", type=Path, default=OUT,
        help="куда сохранить результаты baseline",
    )
    return parser.parse_args()

def main():
    args = parse_args()
    config = load_config(args.config)
    train_subjects = tuple(config["split"]["train_subjects"])
    test_subjects = tuple(config["split"]["test_subjects"])
    model_seed = config["model_seed"]

    X_tr, y_tr, X_te, y_te = load_motionsense_split(
        train_subjects=train_subjects,
        test_subjects=test_subjects,
    )
    F_tr = extract_features_batch(X_tr)
    F_te = extract_features_batch(X_te)

    _, metrics = train_and_evaluate(
        F_tr, y_tr, F_te, y_te,
        verbose=True,
        random_state=model_seed,
    )

    payload = {
        "dataset": "motionsense",
        "labels": LABELS,
        "split": (
            f"subjects {train_subjects[0]}-{train_subjects[-1]} train, "
            f"{test_subjects[0]}-{test_subjects[-1]} test"
        ),
        "train_subjects": list(train_subjects),
        "test_subjects": list(test_subjects),
        "model": {
            "type": "RandomForestClassifier",
            "n_estimators": 200,
            "random_state": model_seed,
        },
        "n_train": int(len(y_tr)),
        "n_test": int(len(y_te)),
        "metrics": metrics,
    }

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    print(f"Baseline results saved -> {args.output}")

if __name__ == "__main__":
    main()