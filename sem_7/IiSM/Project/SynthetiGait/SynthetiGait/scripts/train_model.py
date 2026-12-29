"""
Обучение итоговой модели и сохранение её на диск.

По умолчанию модель обучается только на реальных train-испытуемых
MotionSense (по умолчанию 1–16) и оценивается на отложенных (17–24).
Параметры берутся из configs/experiment.json.
"""
import argparse
import json
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent))
from src.config import load_config, resolve_path
from src.data_loader import FS, LABELS, WINDOW, load_motionsense_split
from src.features import extract_features_batch
from src.model import build_model, evaluate_predictions, save_model

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=None)
    parser.add_argument("--output", type=Path, default=None)
    return parser.parse_args()

def main():
    args = parse_args()
    config = load_config(args.config)
    train_subjects = tuple(config["split"]["train_subjects"])
    test_subjects = tuple(config["split"]["test_subjects"])
    seed = config["model_seed"]
    output = args.output or resolve_path(config["model"]["output"])

    X_tr, y_tr, X_te, y_te = load_motionsense_split(
        train_subjects=train_subjects,
        test_subjects=test_subjects,
    )
    print(f"Train: {X_tr.shape}, test: {X_te.shape}, labels: {LABELS}")

    F_tr = extract_features_batch(X_tr)
    F_te = extract_features_batch(X_te)

    model = build_model(random_state=seed)
    model.fit(F_tr, y_tr)
    metrics = evaluate_predictions(y_te, model.predict(F_te))

    metadata = {
        "dataset": "motionsense",
        "labels": LABELS,
        "fs": FS,
        "window": WINDOW,
        "n_features": int(F_tr.shape[1]),
        "seed": int(seed),
        "n_train": int(len(y_tr)),
        "n_test": int(len(y_te)),
        "clean_metrics": metrics,
    }
    path = save_model(model, output, metadata)
    json_path = path.with_suffix(".json")
    json_path.write_text(json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"Accuracy={metrics['accuracy']:.4f}, "
          f"balanced={metrics['balanced_accuracy']:.4f}, "
          f"macro-F1={metrics['f1_macro']:.4f}")
    print(f"Модель сохранена -> {path}")

if __name__ == "__main__":
    main()