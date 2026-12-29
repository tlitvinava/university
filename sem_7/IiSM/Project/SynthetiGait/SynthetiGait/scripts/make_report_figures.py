"""
Строит графики для отчёта:
1) Примеры реальных vs синтетических окон (4 класса)
2) Гистограмма accuracy baseline vs real+synthetic (bootstrap)
3) Матрица ошибок baseline

Параметры (сиды, разбиение) берутся из configs/experiment.json.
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
import seaborn as sns
from sklearn.metrics import confusion_matrix
from src.config import load_config
from src.data_loader import LABELS, load_motionsense_split
from src.features import extract_features_batch
from src.model import build_model
from src.simulator import simulate_window

FIG = Path(__file__).resolve().parent.parent / "reports" / "figures"
FIG.mkdir(parents=True, exist_ok=True)

def parse_args() -> argparse.Namespace:
    """Аргументы командной строки."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config", type=Path, default=None,
        help="путь к JSON-конфигу (по умолчанию configs/experiment.json)",
    )
    return parser.parse_args()

def fig_real_vs_synthetic(config: dict) -> None:
    """Примеры реальных и синтетических окон по классам."""
    train_subjects = tuple(config["split"]["train_subjects"])
    X_tr, y_tr, _, _ = load_motionsense_split(train_subjects=train_subjects)
    rng = np.random.default_rng(config["seed"])
    fig, axes = plt.subplots(2, 4, figsize=(16, 6), sharex=True)
    for col, cls in enumerate(LABELS):
        i = np.where(y_tr == cls)[0][0]
        for a in range(3):
            axes[0, col].plot(X_tr[i, :, a])
        axes[0, col].set_title(f"real {cls}")
        w = simulate_window(cls, rng)
        for a in range(3):
            axes[1, col].plot(w[:, a])
        axes[1, col].set_title(f"synthetic {cls}")
    plt.tight_layout()
    plt.savefig(FIG / "real_vs_synthetic.png", dpi=150)
    plt.close(fig)

def fig_bootstrap_hist() -> None:
    """Распределения accuracy и эффекта синтетики из bootstrap."""
    results_path = FIG.parent / "bootstrap_results.json"
    dist_path = FIG.parent / "bootstrap_distributions.npz"
    data = json.loads(results_path.read_text(encoding="utf-8"))
    aggregated = data["shifted_test"]["aggregated"]
    distributions = np.load(dist_path)

    models = [
        ("baseline", "baseline"),
        ("real_plus_synthetic", "real+synthetic"),
        ("control_real_x2", "control real x2"),
    ]
    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    for key, label in models:
        scores = distributions[f"accuracy_{key}"]
        sns.kdeplot(scores, label=label, fill=True, ax=axes[0])
        axes[0].axvline(aggregated["accuracy"][key]["mean"],
                        linestyle="--", alpha=0.6)
    axes[0].set_xlabel("accuracy on shifted test")
    axes[0].set_title("Распределения accuracy")
    axes[0].legend()

    diff_key = "real_plus_synthetic_minus_baseline"
    diff = aggregated["differences"][diff_key]
    diff_scores = distributions[f"diff_{diff_key}"]
    sns.kdeplot(diff_scores, fill=True, ax=axes[1], color="C2")
    axes[1].axvline(0, color="black", linestyle=":", label="нет эффекта")
    axes[1].axvline(diff["mean"], color="C2", linestyle="--", label="среднее")
    axes[1].axvspan(diff["ci_low"], diff["ci_high"], alpha=0.15,
                    color="C2", label="95% CI")
    axes[1].set_xlabel("разница accuracy (real+synthetic − baseline)")
    axes[1].set_title("Эффект синтетики")
    axes[1].legend()
    plt.tight_layout()
    plt.savefig(FIG / "bootstrap_distributions.png", dpi=150)
    plt.close(fig)

def fig_confusion(config: dict) -> None:
    """Матрица ошибок baseline на чистом тесте."""
    train_subjects = tuple(config["split"]["train_subjects"])
    test_subjects = tuple(config["split"]["test_subjects"])
    X_tr, y_tr, X_te, y_te = load_motionsense_split(
        train_subjects=train_subjects,
        test_subjects=test_subjects,
    )
    model = build_model(random_state=config["model_seed"])
    model.fit(extract_features_batch(X_tr), y_tr)
    y_pred = model.predict(extract_features_batch(X_te))
    cm = confusion_matrix(y_te, y_pred, labels=LABELS)
    fig, ax = plt.subplots(figsize=(6, 5))
    sns.heatmap(cm, annot=True, fmt="d", cmap="Blues",
                xticklabels=LABELS, yticklabels=LABELS, ax=ax)
    ax.set_xlabel("predicted")
    ax.set_ylabel("true")
    plt.tight_layout()
    plt.savefig(FIG / "confusion_baseline.png", dpi=150)
    plt.close(fig)

def main():
    args = parse_args()
    config = load_config(args.config)
    fig_real_vs_synthetic(config)
    fig_bootstrap_hist()
    fig_confusion(config)
    print(f"Figures saved -> {FIG}")

if __name__ == "__main__":
    main()