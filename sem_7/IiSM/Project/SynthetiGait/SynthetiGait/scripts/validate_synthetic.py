"""
Валидация синтетики: сравнение распределений реальных и синтетических окон
по четырём классам MotionSense.

Для каждого класса считаются:
* KS-статистика по 24 признакам;
* standardized mean difference;
* MMD с RBF-ядром;
* energy distance.

Дополнительно строятся гистограммы и QQ-plot для std модуля ускорения.
Результаты сохраняются в reports/synthetic_validation.json,
графики — в reports/figures/.
"""
import argparse
import json
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent))
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from src.config import load_config
from src.data_loader import LABELS, load_motionsense
from src.features import extract_features_batch
from src.simulator import simulate_dataset
from src.validation import compare_distributions, standardize_like

MAG_STD = 19       # индекс признака "std модуля ускорения"
MAG_DIFF = 23      # индекс признака "средняя скорость изменения модуля"

OUT = Path(__file__).resolve().parent.parent / "reports" / "synthetic_validation.json"
FIG = Path(__file__).resolve().parent.parent / "reports" / "figures"
FIG.mkdir(parents=True, exist_ok=True)

def parse_args() -> argparse.Namespace:
    """Аргументы командной строки."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config", type=Path, default=None,
        help="путь к JSON-конфигу (по умолчанию configs/experiment.json)",
    )
    parser.add_argument(
        "--output", type=Path, default=OUT,
        help="куда сохранить JSON с метриками",
    )
    return parser.parse_args()

def round_floats(value, digits: int = 6):
    """Округляет floats, чтобы JSON не разрастался."""
    if isinstance(value, float):
        return float(f"{value:.{digits}g}")
    if isinstance(value, dict):
        return {key: round_floats(item, digits) for key, item in value.items()}
    if isinstance(value, list):
        return [round_floats(item, digits) for item in value]
    return value

def plot_histograms(table: dict) -> None:
    """Гистограммы реальных и синтетических признаков по классам."""
    fig, axes = plt.subplots(4, 2, figsize=(12, 12))
    for row, label in enumerate(LABELS):
        for col, (index, name) in enumerate(
            [(MAG_STD, "std |a|"), (MAG_DIFF, "mean |Δ|a||")]
        ):
            ax = axes[row, col]
            ax.hist(table[label]["real"][:, index], bins=30, alpha=0.55,
                    density=True, label="real")
            ax.hist(table[label]["synthetic"][:, index], bins=30, alpha=0.55,
                    density=True, label="synthetic")
            ax.set_title(f"{label}: {name}")
            ax.set_xlabel("standardized units")
            ax.legend()
    plt.tight_layout()
    plt.savefig(FIG / "synthetic_validation_hist.png", dpi=150)
    plt.close(fig)

def plot_qq(table: dict) -> None:
    """QQ-plot реальных против синтетических значений std |a|."""
    quantiles = np.linspace(0.01, 0.99, 99)
    fig, axes = plt.subplots(2, 2, figsize=(10, 9))
    for ax, label in zip(axes.ravel(), LABELS):
        real_q = np.quantile(table[label]["real"][:, MAG_STD], quantiles)
        syn_q = np.quantile(table[label]["synthetic"][:, MAG_STD], quantiles)
        low = float(min(real_q.min(), syn_q.min()))
        high = float(max(real_q.max(), syn_q.max()))
        ax.plot([low, high], [low, high], color="black", linestyle=":",
                label="y = x")
        ax.scatter(real_q, syn_q, s=12, label="quantiles")
        ax.set_title(f"QQ: {label}, std |a|")
        ax.set_xlabel("real")
        ax.set_ylabel("synthetic")
        ax.legend()
    plt.tight_layout()
    plt.savefig(FIG / "synthetic_validation_qq.png", dpi=150)
    plt.close(fig)

def main():
    args = parse_args()
    config = load_config(args.config)
    train_subjects = tuple(config["split"]["train_subjects"])
    n_synthetic = config["synthetic"]["validation_n_per_class"]
    seed = config["synthetic"]["validation_seed"]

    X_real, y_real, _ = load_motionsense(subjects=train_subjects)
    X_syn, y_syn = simulate_dataset(LABELS, n_per_class=n_synthetic, seed=seed)
    print(f"Real: {X_real.shape}, synthetic: {X_syn.shape}")

    per_class = {}
    raw = {}
    for label in LABELS:
        F_real = extract_features_batch(X_real[y_real == label])
        F_syn = extract_features_batch(X_syn[y_syn == label])

        # Приводим оба облака к масштабу реальных признаков класса.
        mean = F_real.mean(axis=0)
        std = F_real.std(axis=0, ddof=1)
        F_real_std = standardize_like(F_real, mean, std)
        F_syn_std = standardize_like(F_syn, mean, std)

        per_class[label] = compare_distributions(F_real_std, F_syn_std, seed=seed)
        raw[label] = {"real": F_real_std, "synthetic": F_syn_std}
        print(
            f"[{label}] median KS={per_class[label]['ks']['median_statistic']:.3f}, "
            f"mean|SMD|={per_class[label]['smd']['mean_abs_smd']:.3f}, "
            f"MMD2={per_class[label]['mmd2_rbf']:.4f}, "
            f"energy={per_class[label]['energy_distance']:.4f}"
        )

    macro = {
        "median_ks": float(np.mean([
            per_class[label]["ks"]["median_statistic"] for label in LABELS
        ])),
        "mean_abs_smd": float(np.mean([
            per_class[label]["smd"]["mean_abs_smd"] for label in LABELS
        ])),
        "mmd2_rbf": float(np.mean([
            per_class[label]["mmd2_rbf"] for label in LABELS
        ])),
        "energy_distance": float(np.mean([
            per_class[label]["energy_distance"] for label in LABELS
        ])),
    }

    summary = {
        "dataset": "motionsense",
        "labels": LABELS,
        "n_synthetic_per_class": n_synthetic,
        "seed": seed,
        "note": (
            "Признаки стандартизованы по среднему и std реальных окон "
            "соответствующего класса; KS и SMD считаются в этих единицах."
        ),
        "classes": per_class,
        "macro": macro,
    }
    args.output.write_text(
        json.dumps(round_floats(summary), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    plot_histograms(raw)
    plot_qq(raw)
    print(f"Validation saved -> {args.output}")
    print(f"Figures saved -> {FIG}")

if __name__ == "__main__":
    main()