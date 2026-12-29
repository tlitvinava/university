"""
Парный бутстрэп-анализ устойчивости.

Сравниваются три модели:
  baseline            — только реальные окна;
  real_plus_synthetic — реальные + синтетика (по n_per_class на класс);
  control_real_x2     — реальные + столько же реальных окон, добранных
                        с возвращением внутри каждого класса.

Тест — сдвинутый: случайный масштаб амплитуды, растяжение по времени и
относительный шум по осям (sigma = 0.2 * std оси). Относительный шум
сохраняет примерно одинаковое SNR для всех классов, включая sitting.

Все параметры (разбиение, сиды, число сдвигов и бутстрэп-итераций, уровень
шума, диапазоны сдвига) берутся из configs/experiment.json.

Для каждой из N_SHIFT реализаций сдвига модели обучаются один раз, затем
accuracy сравнивается парным бутстрэпом по тестовым объектам. Итоговые
распределения объединяются по всем реализациям сдвига.

Бутстрэп ресэмплирует испытуемых (кластеры), а не отдельные окна: окна
одного человека зависимы, поэтому оконный бутстрэп занижал бы ширину
интервалов. Дополнительно выполняется формальный тест знаковых
перестановок на уровне испытуемых.

Дополнительно считаются per-class recall, balanced accuracy, macro-F1,
чувствительность к уровню шума и CI для чистого теста.

Сохраняет reports/bootstrap_results.json и
reports/bootstrap_distributions.npz (тяжёлые распределения).
"""
import argparse
import json
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent))
import numpy as np
from src.config import load_config
from src.data_loader import LABELS, load_motionsense
from src.features import extract_features_batch
from src.simulator import simulate_dataset
from src.model import build_model, evaluate_predictions
from src.evaluate import (
    bootstrap_p_value,
    make_shifted_test,
    mcnemar_test,
    paired_bootstrap_accuracy,
    paired_permutation_test,
    per_subject_accuracy,
    percentile_interval,
    sign_flip_test,
)

OUT = Path(__file__).resolve().parent.parent / "reports" / "bootstrap_results.json"

def parse_args() -> argparse.Namespace:
    """Аргументы командной строки."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config", type=Path, default=None,
        help="путь к JSON-конфигу (по умолчанию configs/experiment.json)",
    )
    parser.add_argument(
        "--output", type=Path, default=OUT,
        help="куда сохранить сводку bootstrap",
    )
    return parser.parse_args()

def bootstrap_settings(config: dict) -> dict:
    """Собирает параметры бутстрэпа из общего конфига."""
    block = config["bootstrap"]
    return {
        "seed": int(config["seed"]),
        "model_seed": int(config["model_seed"]),
        "n_boot": int(block["n_boot"]),
        "n_shift": int(block["n_shift"]),
        "alpha": float(block["alpha"]),
        "noise_mode": block["noise_mode"],
        "noise_scale": float(block["noise_scale"]),
        "sensitivity_scales": [
            float(value) for value in block["noise_sensitivity_scales"]
        ],
        "amplitude_range": tuple(
            float(value) for value in config["shift"]["amplitude_range"]
        ),
        "stretch_range": tuple(
            float(value) for value in config["shift"]["stretch_range"]
        ),
        "n_per_class": config["synthetic"]["n_per_class"],
        "train_subjects": tuple(config["split"]["train_subjects"]),
        "test_subjects": tuple(config["split"]["test_subjects"]),
    }

def resolve_n_per_class(settings: dict, n_train: int) -> int:
    """Число синтетических окон на класс: из конфига или как в train."""
    value = settings["n_per_class"]
    return int(value) if value is not None else n_train // len(LABELS)

def build_training_sets(F_tr: np.ndarray, y_tr: np.ndarray,
                        seed: int, n_per_class: int) -> dict:
    """
    Собирает три обучающих набора одинакового размера:
    real, real+synthetic и real+real (контроль).
    """
    X_syn, y_syn = simulate_dataset(LABELS, n_per_class=n_per_class, seed=seed)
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

def train_models(training_sets: dict, model_seed: int) -> dict:
    """Обучает по одной модели на каждый обучающий набор."""
    models = {}
    for name, (F, y) in training_sets.items():
        print(f"[train] {name}: {F.shape[0]} окон")
        model = build_model(random_state=model_seed)
        model.fit(F, y)
        models[name] = model
    return models

def summarize_scores(scores, alpha: float) -> dict:
    """Mean, std, перцентили и доверительный интервал уровня 1 - alpha."""
    scores = np.asarray(scores)
    low, high = percentile_interval(scores, alpha)
    return {
        "mean": float(scores.mean()),
        "std": float(scores.std()),
        "ci_low": low,
        "ci_high": high,
        "p05": float(np.percentile(scores, 5)),
        "p50": float(np.percentile(scores, 50)),
        "p95": float(np.percentile(scores, 95)),
    }

def strip_bootstrap_scores(boot: dict) -> dict:
    """Убирает тяжёлые массивы распределений, оставляя сводки."""
    for model in boot.get("models", {}).values():
        model.pop("scores", None)
    for difference in boot.get("differences", {}).values():
        difference.pop("scores", None)
        difference.pop("relative_scores", None)
    return boot

def aggregate_pvalues(results: list, alpha: float) -> dict:
    """Сводка p-value по нескольким реализациям сдвига."""
    p_values = np.array([r["p_value"] for r in results])
    return {
        "p_values": [float(p) for p in p_values],
        "median_p": float(np.median(p_values)),
        "max_p": float(p_values.max()),
        "n_significant": int(np.sum(p_values < alpha)),
        "n_total": int(p_values.size),
    }

def round_floats(value, digits: int = 6):
    """Округляет числа до digits значащих цифр, чтобы JSON не разрастался."""
    if isinstance(value, float):
        return float(f"{value:.{digits}g}")
    if isinstance(value, dict):
        return {key: round_floats(item, digits) for key, item in value.items()}
    if isinstance(value, list):
        return [round_floats(item, digits) for item in value]
    return value

def point_metrics(per_shift: list, models: dict, alpha: float) -> dict:
    """Средние balanced accuracy и macro-F1 по реализациям сдвига."""
    result = {}
    for name in models:
        result[name] = {}
        for metric in ("accuracy", "balanced_accuracy", "f1_macro"):
            values = [shift["metrics"][name][metric] for shift in per_shift]
            result[name][metric] = summarize_scores(values, alpha)
    return result

def per_class_recall(per_shift: list, models: dict, alpha: float) -> dict:
    """Recall по каждому классу: среднее по сдвигам и разницы с baseline."""
    result = {}
    for label in LABELS:
        result[label] = {}
        for name in models:
            values = [
                shift["metrics"][name]["recall_per_class"][label]
                for shift in per_shift
            ]
            result[label][name] = summarize_scores(values, alpha)

        for name in ("real_plus_synthetic", "control_real_x2"):
            base = np.asarray([
                shift["metrics"]["baseline"]["recall_per_class"][label]
                for shift in per_shift
            ])
            other = np.asarray([
                shift["metrics"][name]["recall_per_class"][label]
                for shift in per_shift
            ])
            key = f"{name}_minus_baseline"
            result[label][key] = summarize_scores(other - base, alpha)
    return result

def point_differences(per_shift: list, models: dict, alpha: float) -> dict:
    """Разницы point-метрик (balanced accuracy, macro-F1) с baseline."""
    result = {}
    for name in ("real_plus_synthetic", "control_real_x2"):
        key = f"{name}_minus_baseline"
        result[key] = {}
        for metric in ("accuracy", "balanced_accuracy", "f1_macro"):
            base = np.asarray([
                shift["metrics"]["baseline"][metric] for shift in per_shift
            ])
            other = np.asarray([
                shift["metrics"][name][metric] for shift in per_shift
            ])
            result[key][metric] = summarize_scores(other - base, alpha)
    return result

def subject_significance(y_true, preds: dict, subjects) -> dict:
    """
    Accuracy по испытуемым, парные разницы и точный тест знаковых
    перестановок на уровне испытуемых (а не отдельных окон).
    """
    subjects = np.asarray(subjects)
    per_model = {
        name: per_subject_accuracy(y_true, pred, subjects)
        for name, pred in preds.items()
    }
    order = sorted(per_model["baseline"], key=int)
    differences = {}
    tests = {}
    for name in ("real_plus_synthetic", "control_real_x2"):
        key = f"{name}_minus_baseline"
        differences[key] = {
            subject: (
                per_model[name][subject]["accuracy"]
                - per_model["baseline"][subject]["accuracy"]
            )
            for subject in order
        }
        tests[name] = sign_flip_test(
            [differences[key][subject] for subject in order]
        )
    return {
        "per_model": per_model,
        "differences": differences,
        "sign_flip_vs_baseline": tests,
    }

def noise_sensitivity(X_te, y_te, models, per_shift, settings: dict) -> dict:
    """
    Устойчивость вывода к уровню относительного шума.
    Для основного уровня переиспользует уже посчитанные сдвиги,
    для остальных — считает заново.
    """
    sensitivity = {}
    for scale in settings["sensitivity_scales"]:
        values = {name: [] for name in models}
        if scale == settings["noise_scale"]:
            for shift in per_shift:
                for name in models:
                    values[name].append(
                        shift["metrics"][name]["accuracy"]
                    )
        else:
            for shift in range(settings["n_shift"]):
                rng = np.random.default_rng(settings["seed"] + shift)
                X_shift, _ = make_shifted_test(
                    X_te, y_te, rng,
                    noise_scale=scale,
                    noise_mode=settings["noise_mode"],
                    amplitude_range=settings["amplitude_range"],
                    stretch_range=settings["stretch_range"],
                )
                F_shift = extract_features_batch(X_shift)
                for name, model in models.items():
                    values[name].append(
                        float((model.predict(F_shift) == y_te).mean())
                    )

        block = {
            name: summarize_scores(values[name], settings["alpha"])
            for name in models
        }
        block["difference_real_plus_synthetic_minus_baseline"] = (
            summarize_scores(
                np.asarray(values["real_plus_synthetic"])
                - np.asarray(values["baseline"]),
                settings["alpha"],
            )
        )
        block["difference_control_real_x2_minus_baseline"] = (
            summarize_scores(
                np.asarray(values["control_real_x2"])
                - np.asarray(values["baseline"]),
                settings["alpha"],
            )
        )
        sensitivity[f"{scale:g}"] = block
    return sensitivity

def make_conclusion(clean_metrics: dict, clean_boot: dict,
                    aggregated: dict, noise_scale: float,
                    significance: dict | None = None,
                    alpha: float = 0.05) -> str:
    """Формирует итоговую фразу с абсолютным и относительным улучшением."""
    acc = aggregated["accuracy"]
    diff = aggregated["differences"]
    syn = diff["real_plus_synthetic_minus_baseline"]
    ctrl = diff["control_real_x2_minus_baseline"]

    text = (
        f"Чистый тест: baseline {clean_metrics['baseline']['accuracy']:.3f}, "
        f"real+synthetic {clean_metrics['real_plus_synthetic']['accuracy']:.3f}, "
        f"control real x2 {clean_metrics['control_real_x2']['accuracy']:.3f}. "
        f"Сдвинутый тест (относительный шум sigma={noise_scale:g}*std, "
        f"бутстрэп по испытуемым): "
        f"baseline {acc['baseline']['mean']:.3f} "
        f"[{acc['baseline']['ci_low']:.3f}; {acc['baseline']['ci_high']:.3f}], "
        f"real+synthetic {acc['real_plus_synthetic']['mean']:.3f} "
        f"[{acc['real_plus_synthetic']['ci_low']:.3f}; "
        f"{acc['real_plus_synthetic']['ci_high']:.3f}], "
        f"control real x2 {acc['control_real_x2']['mean']:.3f} "
        f"[{acc['control_real_x2']['ci_low']:.3f}; "
        f"{acc['control_real_x2']['ci_high']:.3f}]. "
        f"Синтетика даёт {syn['mean']:+.3f} accuracy "
        f"(95% CI [{syn['ci_low']:+.3f}; {syn['ci_high']:+.3f}], "
        f"p={syn['p_value']:.4f}), относительно baseline "
        f"{syn['relative_mean']:+.1f}% "
        f"[{syn['relative_ci_low']:+.1f}%; {syn['relative_ci_high']:+.1f}%]. "
        f"Контроль real x2 даёт {ctrl['mean']:+.3f} "
        f"(95% CI [{ctrl['ci_low']:+.3f}; {ctrl['ci_high']:+.3f}], "
        f"p={ctrl['p_value']:.4f}). "
    )

    if syn["ci_low"] > 0:
        text += (
            "Разница синтетики с baseline статистически значима на уровне 5%: "
            "95% CI не содержит 0. "
        )
    else:
        text += (
            "95% CI разницы синтетики с baseline содержит 0: "
            "значимого улучшения не обнаружено. "
        )

    if ctrl["ci_low"] > 0:
        text += (
            "Контроль real x2 также значимо лучше baseline, "
            "поэтому часть эффекта может объясняться объёмом данных. "
        )
    else:
        text += (
            "Контроль real x2 не даёт значимого выигрыша, что указывает "
            "на роль разнообразия синтетики, а не только объёма. "
        )

    if significance is not None:
        syn_test = significance[
            "real_plus_synthetic_vs_baseline"
        ]["subject_sign_flip"]
        ctrl_test = significance[
            "control_real_x2_vs_baseline"
        ]["subject_sign_flip"]
        text += (
            f"Тест знаковых перестановок по испытуемым: синтетика "
            f"медианный p={syn_test['median_p']:.4f} "
            f"({syn_test['n_significant']}/{syn_test['n_total']} реализаций "
            f"сдвига с p<{alpha:g}), контроль real x2 медианный "
            f"p={ctrl_test['median_p']:.4f} "
            f"({ctrl_test['n_significant']}/{ctrl_test['n_total']}). "
        )

    recall = aggregated["per_class_recall"]
    parts = [
        f"{label} {recall[label]['real_plus_synthetic_minus_baseline']['mean']:+.3f}"
        for label in LABELS
    ]
    text += "Изменение recall по классам на сдвиге: " + ", ".join(parts) + ". "
    return text

def main():
    args = parse_args()
    config = load_config(args.config)
    settings = bootstrap_settings(config)
    dist_path = args.output.with_name("bootstrap_distributions.npz")

    X_tr, y_tr, _ = load_motionsense(
        subjects=settings["train_subjects"],
    )
    X_te, y_te, test_subjects = load_motionsense(
        subjects=settings["test_subjects"],
    )
    print(
        f"Train: {X_tr.shape}, test: {X_te.shape}, labels: {LABELS}, "
        f"test subjects: {sorted(int(s) for s in np.unique(test_subjects))}"
    )

    F_tr = extract_features_batch(X_tr)
    F_te = extract_features_batch(X_te)

    n_per_class = resolve_n_per_class(settings, len(y_tr))
    training_sets = build_training_sets(
        F_tr, y_tr, seed=settings["seed"], n_per_class=n_per_class
    )
    models = train_models(training_sets, settings["model_seed"])

    clean_metrics = {}
    clean_preds = {}
    for name, model in models.items():
        y_pred = model.predict(F_te)
        clean_preds[name] = y_pred
        clean_metrics[name] = evaluate_predictions(y_te, y_pred)

    clean_boot = paired_bootstrap_accuracy(
        y_te, clean_preds,
        n_iter=settings["n_boot"], seed=settings["seed"] + 300,
        alpha=settings["alpha"], groups=test_subjects,
    )
    strip_bootstrap_scores(clean_boot)
    clean_subject = subject_significance(y_te, clean_preds, test_subjects)

    per_shift = []
    score_buckets = {name: [] for name in models}
    diff_buckets = {}
    relative_buckets = {}
    mcnemar_buckets = {"real_plus_synthetic": [], "control_real_x2": []}
    permutation_buckets = {"real_plus_synthetic": [], "control_real_x2": []}
    subject_buckets = {"real_plus_synthetic": [], "control_real_x2": []}

    for shift in range(settings["n_shift"]):
        shift_seed = settings["seed"] + shift
        rng = np.random.default_rng(shift_seed)
        X_shift, _ = make_shifted_test(
            X_te, y_te, rng,
            noise_scale=settings["noise_scale"],
            noise_mode=settings["noise_mode"],
            amplitude_range=settings["amplitude_range"],
            stretch_range=settings["stretch_range"],
        )
        F_shift = extract_features_batch(X_shift)

        preds = {name: model.predict(F_shift) for name, model in models.items()}
        metrics = {
            name: evaluate_predictions(y_te, preds[name])
            for name in models
        }

        boot = paired_bootstrap_accuracy(
            y_te, preds,
            n_iter=settings["n_boot"], seed=settings["seed"] + 100 + shift,
            alpha=settings["alpha"], groups=test_subjects,
        )
        shift_subject = subject_significance(y_te, preds, test_subjects)
        for name in subject_buckets:
            subject_buckets[name].append(
                shift_subject["sign_flip_vs_baseline"][name]
            )

        for name in models:
            score_buckets[name].append(np.asarray(boot["models"][name]["scores"]))
        for key, value in boot["differences"].items():
            diff_buckets.setdefault(key, []).append(np.asarray(value["scores"]))
            relative_buckets.setdefault(key, []).append(
                np.asarray(value["relative_scores"])
            )
        strip_bootstrap_scores(boot)

        shift_mcnemar = {}
        shift_permutation = {}
        for name in ("real_plus_synthetic", "control_real_x2"):
            shift_mcnemar[name] = mcnemar_test(
                y_te, preds[name], preds["baseline"]
            )
            shift_permutation[name] = paired_permutation_test(
                y_te, preds[name], preds["baseline"],
                n_iter=settings["n_boot"], seed=settings["seed"] + 200 + shift,
            )
            mcnemar_buckets[name].append(shift_mcnemar[name])
            permutation_buckets[name].append(shift_permutation[name])

        per_shift.append({
            "shift_seed": shift_seed,
            "noise_scale": settings["noise_scale"],
            "metrics": metrics,
            "bootstrap": boot,
            "mcnemar_vs_baseline": shift_mcnemar,
            "permutation_vs_baseline": shift_permutation,
            "subject_accuracy": shift_subject["per_model"],
            "subject_differences": shift_subject["differences"],
            "subject_sign_flip_vs_baseline": (
                shift_subject["sign_flip_vs_baseline"]
            ),
        })
        print(
            f"[shift {shift + 1}/{settings['n_shift']}] "
            f"baseline={metrics['baseline']['accuracy']:.3f}  "
            f"real+synthetic={metrics['real_plus_synthetic']['accuracy']:.3f}  "
            f"control={metrics['control_real_x2']['accuracy']:.3f}"
        )

    distributions = {}
    for name, parts in score_buckets.items():
        distributions[f"accuracy_{name}"] = np.concatenate(parts)
    for key, parts in diff_buckets.items():
        distributions[f"diff_{key}"] = np.concatenate(parts)
        distributions[f"relative_{key}"] = np.concatenate(relative_buckets[key])
    np.savez_compressed(dist_path, **distributions)

    aggregated = {
        "accuracy": {
            name: summarize_scores(np.concatenate(parts), settings["alpha"])
            for name, parts in score_buckets.items()
        },
        "point_metrics": point_metrics(per_shift, models, settings["alpha"]),
        "differences": {},
        "differences_point_metrics": point_differences(
            per_shift, models, settings["alpha"]
        ),
        "per_class_recall": per_class_recall(
            per_shift, models, settings["alpha"]
        ),
    }
    for key, parts in diff_buckets.items():
        diff = np.concatenate(parts)
        relative = np.concatenate(relative_buckets[key])
        summary = summarize_scores(diff, settings["alpha"])
        rel_low, rel_high = percentile_interval(relative, settings["alpha"])
        summary.update({
            "relative_mean": float(relative.mean()),
            "relative_ci_low": rel_low,
            "relative_ci_high": rel_high,
            "p_value": bootstrap_p_value(diff),
        })
        aggregated["differences"][key] = summary

    significance = {}
    for name in ("real_plus_synthetic", "control_real_x2"):
        significance[f"{name}_vs_baseline"] = {
            "mcnemar": aggregate_pvalues(
                mcnemar_buckets[name], settings["alpha"]
            ),
            "permutation": aggregate_pvalues(
                permutation_buckets[name], settings["alpha"]
            ),
            "subject_sign_flip": aggregate_pvalues(
                subject_buckets[name], settings["alpha"]
            ),
        }

    sensitivity = noise_sensitivity(X_te, y_te, models, per_shift, settings)

    summary = {
        "config": {
            "dataset": "motionsense",
            "labels": LABELS,
            "split": (
                f"subjects {settings['train_subjects'][0]}-"
                f"{settings['train_subjects'][-1]} train, "
                f"{settings['test_subjects'][0]}-"
                f"{settings['test_subjects'][-1]} test"
            ),
            "n_boot": settings["n_boot"],
            "n_shift": settings["n_shift"],
            "alpha": settings["alpha"],
            "seed": settings["seed"],
            "model_seed": settings["model_seed"],
            "bootstrap_unit": "subject",
            "n_test_subjects": int(len(np.unique(test_subjects))),
            "synthetic_per_class": n_per_class,
            "train_sizes": {
                name: int(F.shape[0])
                for name, (F, _) in training_sets.items()
            },
            "shift": (
                f"amplitude U{settings['amplitude_range']}, "
                f"stretch U{settings['stretch_range']}, "
                f"{settings['noise_mode']} per-axis noise sigma = "
                f"{settings['noise_scale']:g} * std"
            ),
            "shift_noise_mode": settings["noise_mode"],
            "shift_noise_scale": settings["noise_scale"],
            "noise_sensitivity_scales": settings["sensitivity_scales"],
            "distributions_file": dist_path.name,
            "repeated_splits_file": "repeated_splits.json",
        },
        "clean_test": clean_metrics,
        "clean_test_bootstrap": clean_boot,
        "clean_test_subject_inference": clean_subject,
        "shifted_test": {
            "aggregated": aggregated,
            "noise_sensitivity": sensitivity,
            "per_shift": per_shift,
        },
        "significance": significance,
        "conclusion": make_conclusion(
            clean_metrics, clean_boot, aggregated, settings["noise_scale"],
            significance=significance, alpha=settings["alpha"],
        ),
    }

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(round_floats(summary), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(json.dumps(aggregated, indent=2, ensure_ascii=False))
    print(summary["conclusion"])
    print(f"Results saved -> {args.output}")
    print(f"Distributions saved -> {dist_path}")

if __name__ == "__main__":
    main()