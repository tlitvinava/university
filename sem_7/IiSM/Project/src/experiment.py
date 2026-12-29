"""Главный скрипт эксперимента (текущий этап -- только синтетика).

Пайплайн:

1. Загрузка параметров генератора из ``configs/generator_params.json``.
2. Генерация синтетического датасета (по умолчанию 500 окон на класс,
   20 субъектов, окна 2.56 с при 50 Гц).
3. Визуализация нескольких окон каждого класса (проверка реалистичности).
4. Бутстрэп-оценка baseline (RandomForest) и deep (CNN+LSTM) моделей.
5. Сохранение ``results/metrics.csv`` и графиков в ``results/figures/``.
6. Вывод mean ± std, 95% CI (перцентили) в консоль.
7. Попарное сравнение baseline vs deep через Wilcoxon signed-rank.

Данные берутся только через :mod:`src.data_loader`. При подключении реальных
данных (следующий этап) достаточно реализовать ``load_real_data`` -- этот
скрипт и ``bootstrap.py`` менять не нужно.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # безголовый режим (сохранение в файл)
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy.stats import wilcoxon  # noqa: E402

from src.bootstrap import bootstrap_evaluation  # noqa: E402
from src.data_loader import load_synthetic  # noqa: E402
from src.generator import CLASS_NAMES, DEFAULT_PARAMS_PATH  # noqa: E402
from src.models import get_model  # noqa: E402

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RESULTS_DIR = PROJECT_ROOT / "results"
FIGURES_DIR = RESULTS_DIR / "figures"


# ----------------------------------------------------------------------
# Визуализация сигналов
# ----------------------------------------------------------------------
def plot_signal_examples(
    X: np.ndarray, y: np.ndarray, path: Path, n_examples: int = 3, fs: int = 50
) -> None:
    """Строит примеры окон для каждого класса (по осям x/y/z)."""
    fig, axes = plt.subplots(len(CLASS_NAMES), 3, figsize=(14, 10), sharex=True)
    time = np.arange(X.shape[1]) / fs

    for class_idx, class_name in enumerate(CLASS_NAMES):
        class_windows = np.where(y == class_idx)[0][:n_examples]
        for axis in range(3):
            ax = axes[class_idx, axis]
            for w in class_windows:
                ax.plot(time, X[w, :, axis], alpha=0.8, linewidth=1.0)
            ax.grid(alpha=0.3)
            if class_idx == 0:
                ax.set_title(f"ось {['x', 'y', 'z'][axis]}")
            if axis == 0:
                ax.set_ylabel(class_name)
            if class_idx == len(CLASS_NAMES) - 1:
                ax.set_xlabel("время, с")

    fig.suptitle("Примеры синтетических окон акселерометра по классам")
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


# ----------------------------------------------------------------------
# Графики бутстрэпа
# ----------------------------------------------------------------------
def plot_bootstrap_boxplots(df: pd.DataFrame, path: Path) -> None:
    """Boxplot распределения accuracy и F1 по бутстрэп-итерациям."""
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    for ax, metric in zip(axes, ["accuracy", "f1"]):
        models = sorted(df["model_type"].unique())
        data = [df.loc[df["model_type"] == m, metric].values for m in models]
        ax.boxplot(data, tick_labels=models, showmeans=True)
        ax.set_title(f"Бутстрэп: {metric}")
        ax.set_ylabel(metric)
        ax.grid(alpha=0.3, axis="y")
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def plot_bootstrap_histograms(df: pd.DataFrame, path: Path) -> None:
    """Гистограммы распределения accuracy и F1 с отмеченными 95% CI."""
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    for ax, metric in zip(axes, ["accuracy", "f1"]):
        for m in sorted(df["model_type"].unique()):
            vals = df.loc[df["model_type"] == m, metric].values
            ax.hist(vals, bins=min(10, max(3, len(vals) // 3)), alpha=0.55, label=m)
            lo, hi = np.percentile(vals, [2.5, 97.5])
            ax.axvline(vals.mean(), linestyle="--", linewidth=1.5)
            ax.axvline(lo, linestyle=":", linewidth=1.0)
            ax.axvline(hi, linestyle=":", linewidth=1.0)
        ax.set_title(f"{metric} (пунктир -- mean, точки -- 95% CI)")
        ax.set_xlabel(metric)
        ax.set_ylabel("частота")
        ax.legend()
        ax.grid(alpha=0.3, axis="y")
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


# ----------------------------------------------------------------------
# Сводка и статистика
# ----------------------------------------------------------------------
def summarize(df: pd.DataFrame) -> None:
    """Печатает mean ± std и 95% CI (перцентили) по каждой модели и метрике."""
    print("\n=== Сводка по бутстрэпу ===")
    for model_type in sorted(df["model_type"].unique()):
        sub = df[df["model_type"] == model_type]
        print(f"\n{model_type} (n={len(sub)}):")
        for metric in ["accuracy", "f1"]:
            vals = sub[metric].values
            lo, hi = np.percentile(vals, [2.5, 97.5])
            print(
                f"  {metric:>8}: {vals.mean():.4f} ± {vals.std(ddof=1):.4f}  "
                f"95% CI [{lo:.4f}, {hi:.4f}]"
            )


def compare_models_wilcoxon(df: pd.DataFrame) -> None:
    """Попарно сравнивает модели через Wilcoxon signed-rank по бутстрэп-итерациям."""
    model_types = sorted(df["model_type"].unique())
    if len(model_types) < 2:
        print("\nWilcoxon: только одна модель -- сравнение пропущено.")
        return

    print("\n=== Wilcoxon signed-rank (попарное сравнение по итерациям) ===")
    for i in range(len(model_types)):
        for j in range(i + 1, len(model_types)):
            m1, m2 = model_types[i], model_types[j]
            a = df[df["model_type"] == m1].sort_values("bootstrap_id")
            b = df[df["model_type"] == m2].sort_values("bootstrap_id")
            # Пары сопоставляются по bootstrap_id (наборы train-субъектов совпадают)
            merged = a.merge(b, on="bootstrap_id", suffixes=("_1", "_2"))
            for metric in ["accuracy", "f1"]:
                x = merged[f"{metric}_1"].values
                xx = merged[f"{metric}_2"].values
                if np.allclose(x, xx):
                    print(f"  {m1} vs {m2} [{metric}]: различия отсутствуют, тест не применим")
                    continue
                stat, p = wilcoxon(x, xx)
                print(
                    f"  {m1} vs {m2} [{metric}]: W={stat:.1f}, p={p:.4f} "
                    f"(median diff={np.median(xx - x):+.4f})"
                )


# ----------------------------------------------------------------------
# main
# ----------------------------------------------------------------------
def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Эксперимент: синтетика + бутстрэп-оценка.")
    parser.add_argument("--config", type=str, default=str(DEFAULT_PARAMS_PATH),
                        help="Путь к JSON с параметрами генератора.")
    parser.add_argument("--n-per-class", type=int, default=500, help="Окон на класс.")
    parser.add_argument("--n-subjects", type=int, default=20, help="Число субъектов.")
    parser.add_argument("--duration-sec", type=float, default=2.56, help="Длительность окна, с.")
    parser.add_argument("--n-bootstrap", type=int, default=30, help="Число бутстрэп-итераций.")
    parser.add_argument("--test-frac", type=float, default=0.3, help="Доля test-субъектов.")
    parser.add_argument("--models", nargs="+", default=["baseline", "deep"],
                        help="Список моделей: baseline deep.")
    parser.add_argument("--seed", type=int, default=42, help="Seed.")
    return parser.parse_args()


def main() -> None:
    # Гарантируем корректный вывод кириллицы в консоль (Windows cp1251 -> UTF-8)
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except (ValueError, OSError):  # pragma: no cover
            pass

    args = parse_args()
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Параметры генератора
    with Path(args.config).open("r", encoding="utf-8") as f:
        params = json.load(f)
    print(f"Параметры генератора загружены из {args.config}")

    # 2. Датасет (только через data_loader)
    X, y, subject_ids = load_synthetic(
        params=params,
        n_per_class=args.n_per_class,
        duration_sec=args.duration_sec,
        n_subjects=args.n_subjects,
        seed=args.seed,
    )
    print(
        f"Датасет: X={X.shape}, y={y.shape} (классов: {len(CLASS_NAMES)}), "
        f"субъектов: {len(np.unique(subject_ids))}"
    )

    # 3. Примеры сигналов
    plot_signal_examples(X, y, FIGURES_DIR / "signal_examples.png", fs=int(params.get("fs", 50)))
    print(f"Примеры сигналов сохранены: {FIGURES_DIR / 'signal_examples.png'}")

    # 4. Бутстрэп по каждой модели (одинаковый seed -> одинаковые ресемплы)
    all_results = []
    for model_name in args.models:
        print(f"\n--- Бутстрэп: {model_name} ---")
        df = bootstrap_evaluation(
            model_factory=lambda m=model_name: get_model(m),
            X=X,
            y=y,
            subject_ids=subject_ids,
            n_bootstrap=args.n_bootstrap,
            test_frac=args.test_frac,
            seed=args.seed,
        )
        all_results.append(df)

    metrics_df = pd.concat(all_results, ignore_index=True)

    # 5. Сохранение метрик и графиков
    metrics_path = RESULTS_DIR / "metrics.csv"
    metrics_df.to_csv(metrics_path, index=False)
    print(f"\nМетрики сохранены: {metrics_path}")
    plot_bootstrap_boxplots(metrics_df, FIGURES_DIR / "bootstrap_boxplot.png")
    plot_bootstrap_histograms(metrics_df, FIGURES_DIR / "bootstrap_histogram.png")
    print(f"Графики сохранены в {FIGURES_DIR}")

    # 6. Сводка
    summarize(metrics_df)

    # 7. Сравнение моделей
    compare_models_wilcoxon(metrics_df)


if __name__ == "__main__":
    main()
