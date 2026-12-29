"""
Повторные разбиения по испытуемым (GroupKFold).

Одно фиксированное разбиение 1–16 / 17–24 не позволяет оценить, насколько
вывод устойчив к выбору тестовых людей. Здесь испытуемые из конфига делятся
на N_SPLITS фолдов: на каждом фолде модель обучается на одних людях и
проверяется на полностью отложенных других.

Важно: имитатор калибруется заново только по train-людям каждого фолда,
поэтому тестовые люди не участвуют ни в калибровке, ни в обучении.

Сравниваются три модели (baseline, real+synthetic, control real x2) на
чистом и сдвинутом тесте. Параметры сдвига и число фолдов берутся из
configs/experiment.json.

Сохраняет reports/repeated_splits.json.
"""
import argparse
import json
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent))
import numpy as np
from sklearn.model_selection import GroupKFold
from src.calibration import calibrate_classes, round_floats
from src.config import load_config
from src.data_loader import FS, LABELS, load_motionsense
from src.features import extract_features_batch
from src.simulator import build_params, simulate_dataset
from src.model import build_model, evaluate_predictions
from src.evaluate import make_shifted_test

OUT = Path(__file__).resolve().parent.parent / "reports" / "repeated_splits.json"
METRICS = ("accuracy", "balanced_accuracy", "f1_macro")
MODEL_NAMES = ("baseline", "real_plus_synthetic", "control_real_x2")

def parse_args() -> argparse.Namespace:
    """Аргументы командной строки."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config", type=Path, default=None,
        help="путь к JSON-конфигу (по умолчанию configs/experiment.json)",
    )
    parser.add_argument(
        "--output", type=Path, default=OUT,
        help="куда сохранить сводку повторных разбиений",
    )
    return parser.parse_args()

def repeated_settings(config: dict) -> dict:
    """Собирает параметры повторных разбиений из общего конфига."""
    block = config["repeated_splits"]
    subjects = sorted(
        set(config["split"]["train_subjects"])
        | set(config["split"]["test_subjects"])
    )
    return {
        "seed": int(config["seed"]),
        "model_seed": int(config["model_seed"]),
        "n_splits": int(block["n_splits"]),
        "n_shift": int(block["n_shift"]),
        "noise_mode": block["noise_mode"],
        "noise_scale": float(block["noise_scale"]),
        "amplitude_range": tuple(
            float(value) for value in config["shift"]["amplitude_range"]
        ),
        "stretch_range": tuple(
            float(value) for value in config["shift"]["stretch_range"]
        ),
        "n_per_class": config["synthetic"]["n_per_class"],
        "subjects": tuple(subjects),
    }

def resolve_n_per_class(settings: dict, n_train: int) -> int:
    """Число синтетических окон на класс: из конфига или как в train."""
    value = settings["n_per_class"]
    return int(value) if value is not None else n_train // len(LABELS)

def summarize(values) -> dict:
    """Mean, std (ddof=1), min, max и сами значения по фолдам."""
    array = np.asarray(values, dtype=float)
    std = float(array.std(ddof=1)) if array.size > 1 else 0.0
    return {
        "mean": float(array.mean()),
        "std": std,
        "min": float(array.min()),
        "max": float(array.max()),
        "values": [float(value) for value in array],
    }

def summarize_effect(values) -> dict:
    """Сводка эффекта + число фолдов с положительным изменением."""
    result = summarize(values)
    result["n_positive"] = int(np.sum(np.asarray(values) > 0))
    result["n_total"] = int(len(values))
    return result

def build_training_sets(F_tr: np.ndarray, y_tr: np.ndarray,
                        params: dict, seed: int, n_per_class: int) -> dict:
    """Собирает baseline, real+synthetic и control real x2 для фолда."""
    X_syn, y_syn = simulate_dataset(
        LABELS, n_per_class=n_per_class, seed=seed, params=params
    )
    F_syn = extract_features_batch(X_syn)

    rng = np.random.default_rng(seed + 1000)
    F_ctrl, y_ctrl = [], []
    for label in LABELS:
        idx = np.flatnonzero(y_tr == label)
        chosen = rng.choice(idx, size=n_per_class, replace=True)
        F_ctrl.append(F_tr[chosen])
        y_ctrl.append(y_tr[chosen])

    return {
        "baseline": (F_tr, y_tr),
        "real_plus_synthetic": (
            np.vstack([F_tr, F_syn]),
            np.concatenate([y_tr, y_syn]),
        ),
        "control_real_x2": (
            np.vstack([F_tr, np.vstack(F_ctrl)]),
            np.concatenate([y_tr, np.concatenate(y_ctrl)]),
        ),
    }

def mean_metric(metrics_list: list, key: str) -> float:
    """Среднее значение метрики по реализациям сдвига."""
    return float(np.mean([metrics[key] for metrics in metrics_list]))

def mean_recall(metrics_list: list, label: str) -> float:
    """Средний recall класса по реализациям сдвига."""
    return float(np.mean([
        metrics["recall_per_class"][label] for metrics in metrics_list
    ]))

def main():
    args = parse_args()
    config = load_config(args.config)
    settings = repeated_settings(config)

    X, y, subjects = load_motionsense(subjects=settings["subjects"])
    print(
        f"All windows: {X.shape}, subjects: {len(np.unique(subjects))}, "
        f"labels: {LABELS}"
    )

    splitter = GroupKFold(n_splits=settings["n_splits"])
    folds = []

    for fold, (train_idx, test_idx) in enumerate(
        splitter.split(X, y, groups=subjects)
    ):
        train_subjects = sorted(int(s) for s in np.unique(subjects[train_idx]))
        test_subjects = sorted(int(s) for s in np.unique(subjects[test_idx]))
        X_tr, y_tr = X[train_idx], y[train_idx]
        X_te, y_te = X[test_idx], y[test_idx]

        # Калибровка только по train-людям этого фолда.
        # strict=False: если в фолде нет какого-то класса, берутся
        # параметры имитатора по умолчанию.
        classes = calibrate_classes(X_tr, y_tr, LABELS, fs=FS, strict=False)
        params = build_params(classes)

        F_tr = extract_features_batch(X_tr)
        F_te = extract_features_batch(X_te)
        n_per_class = resolve_n_per_class(settings, len(y_tr))
        sets = build_training_sets(
            F_tr, y_tr, params,
            seed=settings["seed"] + fold,
            n_per_class=n_per_class,
        )

        models = {}
        for name, (F, labels) in sets.items():
            model = build_model(random_state=settings["model_seed"])
            model.fit(F, labels)
            models[name] = model
            print(
                f"[fold {fold + 1}/{settings['n_splits']}] train {name}: "
                f"{F.shape[0]} окон"
            )

        clean = {
            name: evaluate_predictions(y_te, models[name].predict(F_te))
            for name in MODEL_NAMES
        }

        shifted = {name: [] for name in MODEL_NAMES}
        for shift in range(settings["n_shift"]):
            rng = np.random.default_rng(
                settings["seed"] + 1000 * (fold + 1) + shift
            )
            X_shift, _ = make_shifted_test(
                X_te, y_te, rng,
                noise_scale=settings["noise_scale"],
                noise_mode=settings["noise_mode"],
                amplitude_range=settings["amplitude_range"],
                stretch_range=settings["stretch_range"],
            )
            F_shift = extract_features_batch(X_shift)
            for name in MODEL_NAMES:
                shifted[name].append(
                    evaluate_predictions(
                        y_te, models[name].predict(F_shift)
                    )
                )

        shifted_models = {
            name: {
                "accuracy": mean_metric(shifted[name], "accuracy"),
                "balanced_accuracy": mean_metric(
                    shifted[name], "balanced_accuracy"
                ),
                "f1_macro": mean_metric(shifted[name], "f1_macro"),
                "recall_per_class": {
                    label: mean_recall(shifted[name], label)
                    for label in LABELS
                },
            }
            for name in MODEL_NAMES
        }

        shifted_differences = {}
        for name in ("real_plus_synthetic", "control_real_x2"):
            key = f"{name}_minus_baseline"
            shifted_differences[key] = {
                "accuracy": (
                    shifted_models[name]["accuracy"]
                    - shifted_models["baseline"]["accuracy"]
                ),
                "balanced_accuracy": (
                    shifted_models[name]["balanced_accuracy"]
                    - shifted_models["baseline"]["balanced_accuracy"]
                ),
                "f1_macro": (
                    shifted_models[name]["f1_macro"]
                    - shifted_models["baseline"]["f1_macro"]
                ),
                "recall_per_class": {
                    label: (
                        shifted_models[name]["recall_per_class"][label]
                        - shifted_models["baseline"]["recall_per_class"][label]
                    )
                    for label in LABELS
                },
            }

        fold_result = {
            "fold": fold,
            "train_subjects": train_subjects,
            "test_subjects": test_subjects,
            "n_train": int(len(y_tr)),
            "n_test": int(len(y_te)),
            "synthetic_per_class": n_per_class,
            "clean": clean,
            "shifted": {
                "n_shift": settings["n_shift"],
                "models": shifted_models,
                "differences": shifted_differences,
            },
        }
        folds.append(fold_result)

        print(
            f"[fold {fold + 1}/{settings['n_splits']}] "
            f"test subjects {test_subjects}: "
            f"clean baseline={clean['baseline']['accuracy']:.3f}, "
            f"real+synthetic={clean['real_plus_synthetic']['accuracy']:.3f}; "
            f"shifted baseline={shifted_models['baseline']['accuracy']:.3f}, "
            f"real+synthetic="
            f"{shifted_models['real_plus_synthetic']['accuracy']:.3f}"
        )

    summary = {
        "clean": {
            name: {
                metric: summarize([
                    fold["clean"][name][metric] for fold in folds
                ])
                for metric in METRICS
            }
            for name in MODEL_NAMES
        },
        "shifted": {
            name: {
                metric: summarize([
                    fold["shifted"]["models"][name][metric]
                    for fold in folds
                ])
                for metric in METRICS
            }
            for name in MODEL_NAMES
        },
        "clean_effect": {},
        "shifted_effect": {},
        "shifted_per_class_recall": {},
    }

    for name in ("real_plus_synthetic", "control_real_x2"):
        key = f"{name}_minus_baseline"
        summary["clean_effect"][key] = {
            metric: summarize_effect([
                fold["clean"][name][metric]
                - fold["clean"]["baseline"][metric]
                for fold in folds
            ])
            for metric in METRICS
        }
        summary["shifted_effect"][key] = {
            metric: summarize_effect([
                fold["shifted"]["differences"][key][metric]
                for fold in folds
            ])
            for metric in METRICS
        }

    for label in LABELS:
        summary["shifted_per_class_recall"][label] = {
            name: summarize([
                fold["shifted"]["models"][name]["recall_per_class"][label]
                for fold in folds
            ])
            for name in MODEL_NAMES
        }
        for name in ("real_plus_synthetic", "control_real_x2"):
            key = f"{name}_minus_baseline"
            summary["shifted_per_class_recall"][label][key] = summarize_effect([
                fold["shifted"]["differences"][key]["recall_per_class"][label]
                for fold in folds
            ])

    payload = {
        "dataset": "motionsense",
        "labels": LABELS,
        "config": {
            "n_splits": settings["n_splits"],
            "n_shift": settings["n_shift"],
            "shift_noise_mode": settings["noise_mode"],
            "shift_noise_scale": settings["noise_scale"],
            "shift": (
                f"amplitude U{settings['amplitude_range']}, "
                f"stretch U{settings['stretch_range']}, "
                f"{settings['noise_mode']} per-axis noise sigma = "
                f"{settings['noise_scale']:g} * std"
            ),
            "model_seed": settings["model_seed"],
            "seed": settings["seed"],
            "n_per_class": settings["n_per_class"],
            "subjects": list(settings["subjects"]),
            "calibration": "per fold, train subjects only",
            "splitter": "GroupKFold by subject",
        },
        "folds": folds,
        "summary": summary,
    }

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(round_floats(payload), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print("\n=== Повторные разбиения: сводка ===")
    for name in MODEL_NAMES:
        clean = summary["clean"][name]["accuracy"]
        shift = summary["shifted"][name]["accuracy"]
        print(
            f"{name:20s} clean {clean['mean']:.4f} ± {clean['std']:.4f} | "
            f"shifted {shift['mean']:.4f} ± {shift['std']:.4f}"
        )
    for key, effect in summary["shifted_effect"].items():
        acc = effect["accuracy"]
        print(
            f"{key:40s} {acc['mean']:+.4f} ± {acc['std']:.4f} "
            f"({acc['n_positive']}/{acc['n_total']} фолдов > 0)"
        )
    print(f"Results saved -> {args.output}")

if __name__ == "__main__":
    main()