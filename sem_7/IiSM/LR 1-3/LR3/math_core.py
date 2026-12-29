"""Лабораторная работа №3 — модуль математики (без GUI).

Установка зависимостей:
    pip install matplotlib numpy scipy pandas

Содержит вычислительную логику для двух заданий:
  Часть 1 — двумерная непрерывная случайная величина (НСВ), вариант 9;
  Часть 2 — двумерная дискретная случайная величина (ДСВ).
"""

import numpy as np
from scipy import stats

# ---------------------------------------------------------------------------
# Общие константы
# ---------------------------------------------------------------------------
SEED = 42          # фиксированное зерно для воспроизводимости результатов
GAMMA = 0.95       # уровень доверия для интервальных оценок


# ---------------------------------------------------------------------------
# Часть 1. Двумерная непрерывная СВ (вариант 9)
# ---------------------------------------------------------------------------
# f(x, y) = (16/9) * (x + y^3/4), область D = {0 <= x <= 1, 0 <= y <= 1}.
F_MAX = 20.0 / 9.0  # максимум плотности на D: (16/9) * (1 + 1/4)


def density(x, y):
    """Совместная плотность f(x, y) = (16/9)(x + y^3/4)."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    return (16.0 / 9.0) * (x + y ** 3 / 4.0)


def marginal_x(x):
    """Маргинальная плотность X: f_X(x) = (16/9)x + 1/9."""
    x = np.asarray(x, dtype=float)
    return (16.0 / 9.0) * x + 1.0 / 9.0


def marginal_y(y):
    """Маргинальная плотность Y: f_Y(y) = 8/9 + (4/9)y^3."""
    y = np.asarray(y, dtype=float)
    return 8.0 / 9.0 + (4.0 / 9.0) * y ** 3


def continuous_theoretical():
    """Теоретические характеристики НСВ (точные дроби из условия)."""
    var_x = 179.0 / 2916.0
    var_y = 58.0 / 675.0
    cov = -2.0 / 405.0
    return {
        "mean_x": 35.0 / 54.0,
        "var_x": var_x,
        "mean_y": 8.0 / 15.0,
        "var_y": var_y,
        "cov": cov,
        "corr": cov / np.sqrt(var_x * var_y),
    }


def generate_continuous(n, seed=None):
    """Сгенерировать выборку (X, Y) объёма n методом фон Неймана.

    Точки генерируются равномерно в прямоугольнике [0,1]x[0,1]x[0,F_MAX],
    принимаются те, для которых u <= f(x, y) (т.е. лежащие под поверхностью).
    """
    rng = np.random.default_rng(seed)
    xs = np.empty(n, dtype=float)
    ys = np.empty(n, dtype=float)
    filled = 0
    while filled < n:
        # доля приёма ~ E[f]/F_MAX = 1 / (20/9) = 0.45, берём "с запасом"
        batch = int((n - filled) / 0.45) + 20
        x = rng.uniform(0.0, 1.0, batch)
        y = rng.uniform(0.0, 1.0, batch)
        u = rng.uniform(0.0, F_MAX, batch)
        mask = u <= density(x, y)
        ax = x[mask]
        ay = y[mask]
        take = min(ax.size, n - filled)
        xs[filled:filled + take] = ax[:take]
        ys[filled:filled + take] = ay[:take]
        filled += take
    return xs, ys


def sample_stats_2d(x, y):
    """Выборочные характеристики двумерной выборки (дисперсия несмещённая)."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    return {
        "mean_x": float(np.mean(x)),
        "var_x": float(np.var(x, ddof=1)),
        "mean_y": float(np.mean(y)),
        "var_y": float(np.var(y, ddof=1)),
        "cov": float(np.cov(x, y, ddof=1)[0, 1]),
        "corr": float(np.corrcoef(x, y)[0, 1]),
    }


def conf_mean(sample, gamma=GAMMA):
    """Доверительный интервал для мат. ожидания (t-распределение)."""
    sample = np.asarray(sample, dtype=float)
    n = len(sample)
    mean = float(np.mean(sample))
    var = float(np.var(sample, ddof=1))
    t_crit = stats.t.ppf(0.5 + gamma / 2.0, n - 1)
    half = t_crit * np.sqrt(var / n)
    return float(mean - half), float(mean + half)


def conf_var(sample, gamma=GAMMA):
    """Доверительный интервал для дисперсии (хи-квадрат распределение)."""
    sample = np.asarray(sample, dtype=float)
    n = len(sample)
    var = float(np.var(sample, ddof=1))
    chi_lo = stats.chi2.ppf((1.0 - gamma) / 2.0, n - 1)
    chi_hi = stats.chi2.ppf(0.5 + gamma / 2.0, n - 1)
    return float((n - 1) * var / chi_hi), float((n - 1) * var / chi_lo)


# ---------------------------------------------------------------------------
# Часть 2. Двумерная дискретная СВ
# ---------------------------------------------------------------------------

def validate_P(P):
    """Проверить матрицу вероятностей: квадратная, неотрицательная, сумма = 1."""
    P = np.asarray(P, dtype=float)
    if P.ndim != 2 or P.shape[0] != P.shape[1]:
        raise ValueError("Матрица вероятностей должна быть квадратной")
    if np.any(P < 0):
        raise ValueError("Вероятности не могут быть отрицательными")
    if abs(P.sum() - 1.0) > 1e-6:
        raise ValueError(f"Сумма вероятностей = {P.sum():.6f}, должна быть равна 1")
    return P


def marginals(P):
    """Маргинальные распределения: p_X (суммы по строкам) и q_Y (суммы по столбцам)."""
    P = np.asarray(P, dtype=float)
    return P.sum(axis=1), P.sum(axis=0)


def generate_discrete(P, n, seed=None):
    """Сгенерировать выборку (X, Y) по матрице P методом накопленных сумм.

    Значения СВ нумеруются от 1 до k (номер строки/столбца + 1).
    """
    P = validate_P(P)
    k = P.shape[0]
    rng = np.random.default_rng(seed)
    flat = P.ravel()
    idx = rng.choice(k * k, size=n, p=flat)
    rows, cols = np.divmod(idx, k)
    return rows + 1, cols + 1


def discrete_theoretical(P):
    """Теоретические характеристики ДСВ по матрице P (значения 1..k)."""
    P = np.asarray(P, dtype=float)
    k = P.shape[0]
    vals = np.arange(1, k + 1, dtype=float)
    px, qy = marginals(P)
    mean_x = float(np.dot(vals, px))
    mean_y = float(np.dot(vals, qy))
    var_x = float(np.dot(vals ** 2, px) - mean_x ** 2)
    var_y = float(np.dot(vals ** 2, qy) - mean_y ** 2)
    exy = float(vals @ P @ vals)          # E[X*Y] = sum_ij x_i * P_ij * y_j
    cov = exy - mean_x * mean_y
    denom = np.sqrt(var_x * var_y)
    corr = cov / denom if denom > 1e-12 else 0.0
    return {
        "mean_x": mean_x,
        "var_x": var_x,
        "mean_y": mean_y,
        "var_y": var_y,
        "cov": cov,
        "corr": corr,
    }


def check_independence(P, tol=1e-12):
    """Проверить независимость: сравнивает P_ij и p_X(i) * q_Y(j).

    Возвращает (независимы?, max|P_ij - p_i*q_j|).
    """
    P = np.asarray(P, dtype=float)
    px, qy = marginals(P)
    prod = np.outer(px, qy)
    diff = float(np.max(np.abs(P - prod)))
    return diff < tol, diff


def conditional_tables(P):
    """Условные распределения.

    Возвращает (P(X|Y), P(Y|X)):
      P(X|Y)[i, j] = P(X=x_i | Y=y_j) = P_ij / q_j;
      P(Y|X)[i, j] = P(Y=y_j | X=x_i) = P_ij / p_i.
    """
    P = np.asarray(P, dtype=float)
    px, qy = marginals(P)
    p_x_given_y = P / qy[None, :]
    p_y_given_x = P / px[:, None]
    return p_x_given_y, p_y_given_x
