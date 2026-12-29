"""
Главный эксперимент на MotionSense (4 класса):
  A) baseline: real train -> test on real;
  B) real + synthetic train -> test on real.
Тест — отложенные испытуемые из конфига (по умолчанию 17–24).

Реальные признаки и baseline обучаются один раз. Для каждого сида
синтетики обучается только модель real+synthetic, поэтому дорогие
загрузка данных и обучение baseline не повторяются.
"""
import argparse
import json
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent))
import numpy as np
from src.config import load_config
from src.data_loader import LABELS, load_motionsense_split
from src.features import extract_features_batch
from src.simulator import simulate_dataset
from src.model import train_and_evaluate

OUT = Path(__file__).resolve().parent.parent / "reports" / "experiment_results.json"

def parse_args() -> argparse.Namespace:
    """Аргументы командной строки."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config", type=Path, default=None,
        help="путь к JSON-конфигу (по умолчанию configs/experiment.json)",
    )
    parser.add_argument(
        "--output", type=Path, default=OUT,
        help="куда сохранить результаты",
    )
    return parser.parse_args()

def load_features(config: dict) -> dict:
    """Один раз загружает реальные данные и считает признаки."""
    train_subjects = tuple(config["split"]["train_subjects"])
    test_subjects = tuple(config["split"]["test_subjects"])

    X_tr, y_tr, X_te, y_te = load_motionsense_split(
        train_subjects=train_subjects,
        test_subjects=test_subjects,
    )
    F_tr, F_te = extract_features_batch(X_tr), extract_features_batch(X_te)

    n_per_class = config["synthetic"]["n_per_class"]
    if n_per_class is None:
        n_per_class = len(X_tr) // len(LABELS)

    return {
        "F_tr": F_tr,
        "y_tr": y_tr,
        "F_te": F_te,
        "y_te": y_te,
        "n_per_class": int(n_per_class),
    }

def train_baseline(data: dict, model_seed: int) -> dict:
    """Обучает baseline на реальных train-окнах."""
    _, metrics = train_and_evaluate(
        data["F_tr"], data["y_tr"], data["F_te"], data["y_te"],
        verbose=False,
        random_state=model_seed,
    )
    return metrics

def run_synthetic_seed(seed: int, data: dict, model_seed: int) -> dict:
    """Обучает real+synthetic для одного сида синтетики."""
    X_syn, y_syn = simulate_dataset(
        LABELS, n_per_class=data["n_per_class"], seed=seed
    )
    F_syn = extract_features_batch(X_syn)
    F_tr_mix = np.vstack([data["F_tr"], F_syn])
    y_tr_mix = np.concatenate([data["y_tr"], y_syn])
    _, metrics = train_and_evaluate(
        F_tr_mix, y_tr_mix, data["F_te"], data["y_te"],
        verbose=False,
        random_state=model_seed,
    )
    return metrics

def run(config: dict) -> list:
    """Считает baseline один раз и по одному real+synthetic на каждый сид."""
    data = load_features(config)
    print(
        f"Train: {data['F_tr'].shape}, test: {data['F_te'].shape}, "
        f"labels: {LABELS}, synthetic per class: {data['n_per_class']}"
    )

    model_seed = config["model_seed"]
    baseline = train_baseline(data, model_seed)
    print(f"Baseline accuracy: {baseline['accuracy']:.4f}")

    results = []
    for seed in config["experiment"]["seeds"]:
        mixed = run_synthetic_seed(seed, data, model_seed)
        results.append({
            "seed": seed,
            "synthetic_per_class": data["n_per_class"],
            "baseline": baseline,
            "real_plus_synthetic": mixed,
        })
        print(
            f"[seed {seed}] real+synthetic accuracy: "
            f"{mixed['accuracy']:.4f}"
        )
    return results

def main():
    args = parse_args()
    config = load_config(args.config)
    train_subjects = tuple(config["split"]["train_subjects"])
    test_subjects = tuple(config["split"]["test_subjects"])

    payload = {
        "dataset": "motionsense",
        "labels": LABELS,
        "split": (
            f"subjects {train_subjects[0]}-{train_subjects[-1]} train, "
            f"{test_subjects[0]}-{test_subjects[-1]} test"
        ),
        "runs": run(config),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps(payload, indent=2))

if __name__ == "__main__":
    main()
