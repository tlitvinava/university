"""
Генерирует сбалансированный синтетический датасет MotionSense и сохраняет его
в data/synthetic/ вместе с метаданными (seed, размер, параметры имитатора).

По умолчанию на класс генерируется len(y_train) // 4 окон — столько же,
сколько использует эксперимент real + synthetic. Параметры по умолчанию
берутся из configs/experiment.json.
"""
import argparse
import json
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent))
import numpy as np
from src.config import load_config
from src.data_loader import FS, LABELS, WINDOW, load_motionsense
from src.simulator import PARAMS, simulate_dataset

OUT_DIR = Path(__file__).resolve().parent.parent / "data" / "synthetic"
PARAMS_PATH = Path(__file__).resolve().parent.parent / "reports" / "simulator_params.json"

def parse_args() -> argparse.Namespace:
    """Аргументы командной строки."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config", type=Path, default=None,
        help="путь к JSON-конфигу (по умолчанию configs/experiment.json)",
    )
    parser.add_argument(
        "--n-per-class", type=int, default=None,
        help="окон на класс (по умолчанию из конфига или len(y_train) // 4)",
    )
    parser.add_argument(
        "--seed", type=int, default=None,
        help="сид генерации (по умолчанию из конфига)",
    )
    parser.add_argument(
        "--out", type=Path, default=OUT_DIR,
        help="каталог для .npz и .json",
    )
    return parser.parse_args()

def describe_params() -> dict:
    """Приводит PARAMS к JSON-совместимому словарю."""
    result = {}
    for label, params in PARAMS.items():
        result[label] = {
            key: value for key, value in vars(params).items()
        }
    return result

def describe_subjects(subjects) -> str:
    """
    Компактно описывает список испытуемых: диапазон для непрерывного
    списка и перечисление для произвольного набора.
    """
    values = sorted(int(value) for value in subjects)
    if not values:
        return "none"
    if values == list(range(values[0], values[-1] + 1)):
        return f"{values[0]}-{values[-1]}"
    return ",".join(str(value) for value in values)

def build_source_split(train_subjects, test_subjects) -> str:
    """Строка о разбиении, собранная из фактических списков конфига."""
    return (
        f"subjects {describe_subjects(train_subjects)} train, "
        f"{describe_subjects(test_subjects)} test"
    )

def build_metadata(config: dict, n_per_class: int, seed: int,
                   npz_name: str, calibration: dict | None) -> dict:
    """Собирает метаданные синтетического датасета."""
    train_subjects = tuple(config["split"]["train_subjects"])
    test_subjects = tuple(config["split"]["test_subjects"])
    return {
        "dataset": "motionsense",
        "source_split": build_source_split(train_subjects, test_subjects),
        "train_subjects": list(train_subjects),
        "test_subjects": list(test_subjects),
        "labels": LABELS,
        "fs": FS,
        "window": WINDOW,
        "n_per_class": n_per_class,
        "n_windows": int(n_per_class * len(LABELS)),
        "seed": seed,
        "npz_file": npz_name,
        "simulator": "src/simulator.py",
        "params": describe_params(),
        "calibration": calibration,
    }

def main():
    args = parse_args()
    config = load_config(args.config)
    train_subjects = tuple(config["split"]["train_subjects"])

    _, y_train, _ = load_motionsense(subjects=train_subjects)
    n_per_class = args.n_per_class
    if n_per_class is None:
        n_per_class = config["synthetic"]["n_per_class"]
    if n_per_class is None:
        n_per_class = len(y_train) // len(LABELS)
    seed = args.seed if args.seed is not None else config["synthetic"]["dataset_seed"]

    print(f"Generating {n_per_class} windows per class, seed={seed}")

    X_syn, y_syn = simulate_dataset(LABELS, n_per_class=n_per_class, seed=seed)
    args.out.mkdir(parents=True, exist_ok=True)
    npz_path = args.out / "motionsense_synthetic.npz"
    np.savez_compressed(npz_path, X=X_syn, y=y_syn)

    calibration = None
    if PARAMS_PATH.exists():
        calibration = json.loads(PARAMS_PATH.read_text(encoding="utf-8"))

    metadata = build_metadata(
        config,
        n_per_class=n_per_class,
        seed=seed,
        npz_name=npz_path.name,
        calibration=calibration,
    )
    metadata["n_windows"] = int(len(y_syn))
    meta_path = args.out / "motionsense_synthetic.json"
    meta_path.write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print(f"Synthetic data saved -> {npz_path} ({X_syn.shape})")
    print(f"Metadata saved -> {meta_path}")

if __name__ == "__main__":
    main()