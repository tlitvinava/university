"""
Сравнение распределений реальных и синтетических окон.

Метрики работают с матрицей признаков (24 статистики на окно):
* KS-тест по каждому признаку — насколько расходятся функции распределения;
* standardized mean difference (SMD) — сдвиг средних в единицах pooled std;
* MMD с RBF-ядром — интегральное расстояние между многомерными облаками;
* energy distance — ещё одно расстояние между многомерными распределениями.

MMD и energy distance считаются на подвыборке, чтобы не строить матрицы
размера «все окна × все окна».
"""
import numpy as np
from scipy import stats
from scipy.spatial.distance import cdist
from sklearn.metrics.pairwise import pairwise_distances, rbf_kernel

FEATURE_STATS = ("mean", "std", "min", "max", "energy", "abs_diff")
SIGNALS = ("x", "y", "z", "mag")

def feature_names() -> list[str]:
    """Имена 24 признаков в том же порядке, что и extract_features."""
    return [f"{signal}_{stat}" for signal in SIGNALS for stat in FEATURE_STATS]

def standardize_like(F: np.ndarray, mean: np.ndarray,
                     std: np.ndarray) -> np.ndarray:
    """Стандартизует матрицу признаков по заданным mean/std."""
    safe = np.where(std > 1e-9, std, 1.0)
    return (F - mean) / safe

def ks_table(F_real: np.ndarray, F_syn: np.ndarray) -> dict:
    """Двухвыборочный KS-тест по каждому признаку."""
    per_feature = {}
    statistics, p_values = [], []
    for name, real, syn in zip(feature_names(), F_real.T, F_syn.T):
        result = stats.ks_2samp(real, syn)
        per_feature[name] = {
            "statistic": float(result.statistic),
            "p_value": float(result.pvalue),
        }
        statistics.append(float(result.statistic))
        p_values.append(float(result.pvalue))

    statistics = np.asarray(statistics)
    p_values = np.asarray(p_values)
    return {
        "per_feature": per_feature,
        "median_statistic": float(np.median(statistics)),
        "max_statistic": float(statistics.max()),
        "share_p_below_005": float(np.mean(p_values < 0.05)),
    }

def smd_table(F_real: np.ndarray, F_syn: np.ndarray) -> dict:
    """Standardized mean difference по каждому признаку."""
    mean_real = F_real.mean(axis=0)
    mean_syn = F_syn.mean(axis=0)
    var_real = F_real.var(axis=0, ddof=1)
    var_syn = F_syn.var(axis=0, ddof=1)
    pooled = np.sqrt((var_real + var_syn) / 2)
    smd = np.divide(
        mean_syn - mean_real,
        pooled,
        out=np.zeros_like(mean_syn),
        where=pooled > 1e-9,
    )
    per_feature = {
        name: float(value) for name, value in zip(feature_names(), smd)
    }
    abs_smd = np.abs(smd)
    return {
        "per_feature": per_feature,
        "mean_abs_smd": float(abs_smd.mean()),
        "max_abs_smd": float(abs_smd.max()),
    }

def _subsample(F: np.ndarray, n: int,
               rng: np.random.Generator) -> np.ndarray:
    """Берёт не больше n строк без возвращения."""
    if len(F) <= n:
        return F
    idx = rng.choice(len(F), size=n, replace=False)
    return F[idx]

def mmd_rbf(F_real: np.ndarray, F_syn: np.ndarray,
            max_n: int = 600, seed: int = 0) -> float:
    """
    MMD² с RBF-ядром. Ширина ядра выбирается по медианному расстоянию.
    Чем ближе к 0, тем неразличимее распределения.
    """
    rng = np.random.default_rng(seed)
    X = _subsample(F_real, max_n, rng)
    Y = _subsample(F_syn, max_n, rng)

    combined = np.vstack([X, Y])
    sq_dist = pairwise_distances(combined, combined, squared=True)
    upper = sq_dist[np.triu_indices(len(combined), k=1)]
    median_sq = float(np.median(upper))
    gamma = 1.0 / (2.0 * median_sq) if median_sq > 1e-12 else 1.0 / X.shape[1]

    k_xx = rbf_kernel(X, X, gamma=gamma)
    k_yy = rbf_kernel(Y, Y, gamma=gamma)
    k_xy = rbf_kernel(X, Y, gamma=gamma)
    return float(k_xx.mean() + k_yy.mean() - 2.0 * k_xy.mean())

def energy_distance(F_real: np.ndarray, F_syn: np.ndarray,
                    max_n: int = 600, seed: int = 0) -> float:
    """Energy distance между двумя облаками признаков."""
    rng = np.random.default_rng(seed)
    X = _subsample(F_real, max_n, rng)
    Y = _subsample(F_syn, max_n, rng)
    xy = cdist(X, Y).mean()
    xx = cdist(X, X).mean()
    yy = cdist(Y, Y).mean()
    return float(max(2.0 * xy - xx - yy, 0.0))

def compare_distributions(F_real: np.ndarray, F_syn: np.ndarray,
                          seed: int = 0) -> dict:
    """Полный набор метрик для одной пары распределений."""
    return {
        "n_real": int(len(F_real)),
        "n_synthetic": int(len(F_syn)),
        "ks": ks_table(F_real, F_syn),
        "smd": smd_table(F_real, F_syn),
        "mmd2_rbf": mmd_rbf(F_real, F_syn, seed=seed),
        "energy_distance": energy_distance(F_real, F_syn, seed=seed),
    }