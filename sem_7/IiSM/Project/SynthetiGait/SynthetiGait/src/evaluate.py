"""
Статистические инструменты: bootstrap, аугментация теста,
сравнение распределений метрик.
"""
import numpy as np
from scipy import stats as scipy_stats

def bootstrap_indices(n: int, n_iter: int, rng: np.random.Generator) -> np.ndarray:
    """Возвращает (n_iter, n) индексов — выборки с возвращением."""
    return rng.integers(0, n, size=(n_iter, n))

def bootstrap_indices_stratified(y, n_iter: int,
                                 rng: np.random.Generator) -> np.ndarray:
    """
    Стратифицированный бутстрэп: внутри каждого класса индексы берутся
    с возвращением, затем классы объединяются. Размер выборки сохраняется.
    """
    y = np.asarray(y)
    parts = []
    for label in np.unique(y):
        idx = np.flatnonzero(y == label)
        parts.append(rng.choice(idx, size=(n_iter, idx.size), replace=True))
    return np.concatenate(parts, axis=1)

def percentile_interval(samples, alpha: float = 0.05) -> tuple[float, float]:
    """Двусторонний интервал по перцентилям (по умолчанию 95 %)."""
    samples = np.asarray(samples)
    low = np.percentile(samples, 100 * alpha / 2)
    high = np.percentile(samples, 100 * (1 - alpha / 2))
    return float(low), float(high)

def bootstrap_p_value(diff_scores) -> float:
    """
    Двусторонний p-value по бутстрэп-распределению разницы.
    Используется сглаживание (count + 1) / (B + 1).
    """
    diff_scores = np.asarray(diff_scores)
    n = diff_scores.size
    p_le = (np.sum(diff_scores <= 0) + 1) / (n + 1)
    p_ge = (np.sum(diff_scores >= 0) + 1) / (n + 1)
    return float(min(1.0, 2 * min(p_le, p_ge)))

def paired_bootstrap_accuracy(y_true, predictions: dict,
                              n_iter: int = 2000, seed: int = 0,
                              alpha: float = 0.05,
                              stratified: bool = True,
                              groups=None) -> dict:
    """
    Парный бутстрэп accuracy для нескольких моделей.

    predictions: словарь {имя: предсказания}. Первая модель считается
    базовой, для неё строятся разницы с остальными. Для всех моделей
    используются одни и те же бутстрэп-индексы тестовых объектов.

    groups: необязательные идентификаторы кластеров (например, номера
    испытуемых). Если переданы, ресэмплируются целые кластеры, а не
    отдельные окна: это корректно учитывает зависимость окон одного
    человека и предотвращает искусственное сужение интервалов.

    Возвращает распределения accuracy, доверительные интервалы и разницы.
    """
    y_true = np.asarray(y_true)
    names = list(predictions)
    preds = {name: np.asarray(predictions[name]) for name in names}
    correct = np.column_stack([y_true == preds[name] for name in names])

    rng = np.random.default_rng(seed)
    grouped = groups is not None
    n_groups = None
    if grouped:
        groups = np.asarray(groups)
        _, group_idx = np.unique(groups, return_inverse=True)
        n_groups = int(group_idx.max()) + 1
        counts = np.bincount(group_idx, minlength=n_groups).astype(np.float64)
        sums = np.zeros((n_groups, len(names)), dtype=np.float64)
        np.add.at(sums, group_idx, correct)

        chosen = rng.integers(0, n_groups, size=(n_iter, n_groups))
        boot_counts = counts[chosen].sum(axis=1)
        boot_sums = sums[chosen].sum(axis=1)
        acc = boot_sums / np.maximum(boot_counts[:, None], 1.0)
    else:
        if stratified:
            idx = bootstrap_indices_stratified(y_true, n_iter, rng)
        else:
            idx = bootstrap_indices(len(y_true), n_iter, rng)

        acc = np.empty((n_iter, len(names)), dtype=np.float64)
        for i in range(n_iter):
            acc[i] = correct[idx[i]].mean(axis=0)

    models = {}
    for j, name in enumerate(names):
        scores = acc[:, j]
        low, high = percentile_interval(scores, alpha)
        models[name] = {
            "mean": float(scores.mean()),
            "std": float(scores.std()),
            "ci_low": low,
            "ci_high": high,
            "scores": [float(v) for v in scores],
        }

    base = acc[:, 0]
    differences = {}
    for j, name in enumerate(names[1:], start=1):
        diff = acc[:, j] - base
        low, high = percentile_interval(diff, alpha)
        relative = np.divide(
            diff, base, out=np.zeros_like(diff), where=base > 0
        ) * 100
        rel_low, rel_high = percentile_interval(relative, alpha)
        differences[f"{name}_minus_{names[0]}"] = {
            "mean": float(diff.mean()),
            "std": float(diff.std()),
            "ci_low": low,
            "ci_high": high,
            "relative_mean": float(relative.mean()),
            "relative_ci_low": rel_low,
            "relative_ci_high": rel_high,
            "p_value": bootstrap_p_value(diff),
            "scores": [float(v) for v in diff],
            "relative_scores": [float(v) for v in relative],
        }

    result = {
        "n_iter": int(n_iter),
        "n_test": int(len(y_true)),
        "alpha": float(alpha),
        "stratified": bool(stratified) if not grouped else False,
        "grouped": bool(grouped),
        "models": models,
        "differences": differences,
    }
    if grouped:
        result["n_groups"] = int(n_groups)
    return result

def per_subject_accuracy(y_true, y_pred, groups) -> dict:
    """Accuracy каждого кластера (испытуемого) и число его окон."""
    y_true = np.asarray(y_true)
    y_pred = np.asarray(y_pred)
    groups = np.asarray(groups)
    result = {}
    for group in np.unique(groups):
        mask = groups == group
        result[str(int(group))] = {
            "accuracy": float((y_pred[mask] == y_true[mask]).mean()),
            "n_windows": int(mask.sum()),
        }
    return result

def sign_flip_test(values, n_iter: int = 10000, seed: int = 0,
                   max_exact: int = 16) -> dict:
    """
    Тест знаковых перестановок для среднего парных разниц.

    ``values`` — по одному значению на независимую единицу (например, на
    испытуемого). Под нулевой гипотезой знак каждой разницы равновероятен
    и симметричен относительно нуля. Наблюдаемая статистика — среднее.

    При числе единиц ``<= max_exact`` перебираются все 2^n комбинаций
    знаков (точный тест); иначе используется Монте-Карло.

    В отличие от бутстрэп-доли ``|diff| > 0``, это формальный тест
    рандомизации на уровне независимых единиц, а не окон.
    """
    values = np.asarray(values, dtype=np.float64)
    n = int(values.size)
    if n == 0:
        return {
            "n_subjects": 0,
            "observed_mean": 0.0,
            "p_value": 1.0,
            "n_permutations": 0,
            "method": "none",
        }

    observed = float(values.mean())
    if n <= max_exact:
        total = 1 << n
        codes = np.arange(total, dtype=np.int64)[:, None]
        bits = (codes >> np.arange(n)) & 1
        signs = 1.0 - 2.0 * bits
        stats = (signs * values).mean(axis=1)
        p_value = float(np.mean(np.abs(stats) >= abs(observed) - 1e-12))
        method = "exact_sign_flip"
        n_permutations = int(total)
    else:
        rng = np.random.default_rng(seed)
        signs = rng.choice(np.array([-1.0, 1.0]), size=(n_iter, n))
        stats = (signs * values).mean(axis=1)
        p_value = float(
            (np.sum(np.abs(stats) >= abs(observed) - 1e-12) + 1)
            / (n_iter + 1)
        )
        method = "monte_carlo_sign_flip"
        n_permutations = int(n_iter)

    return {
        "n_subjects": n,
        "observed_mean": observed,
        "p_value": p_value,
        "n_permutations": n_permutations,
        "method": method,
    }

def mcnemar_test(y_true, y_pred_a, y_pred_b) -> dict:
    """
    Тест Мак-Немара для двух классификаторов на одних и тех же объектах.

    b — объектов, где правильна только модель A;
    c — объектов, где правильна только модель B.
    При малом числе несогласованных пар используется точный биномиальный
    тест, иначе — хи-квадрат с поправкой на непрерывность.
    """
    y_true = np.asarray(y_true)
    correct_a = np.asarray(y_pred_a) == y_true
    correct_b = np.asarray(y_pred_b) == y_true

    b = int(np.sum(correct_a & ~correct_b))
    c = int(np.sum(~correct_a & correct_b))
    n_disc = b + c

    if n_disc == 0:
        return {
            "b": b,
            "c": c,
            "n_discordant": 0,
            "statistic": 0.0,
            "p_value": 1.0,
            "method": "none",
        }

    if n_disc < 25:
        p_value = float(scipy_stats.binomtest(b, n_disc, 0.5).pvalue)
        statistic = float(min(b, c))
        method = "exact_binomial"
    else:
        statistic = float((abs(b - c) - 1) ** 2 / n_disc)
        p_value = float(scipy_stats.chi2.sf(statistic, df=1))
        method = "chi2_continuity"

    return {
        "b": b,
        "c": c,
        "n_discordant": n_disc,
        "statistic": statistic,
        "p_value": p_value,
        "method": method,
    }

def paired_permutation_test(y_true, y_pred_a, y_pred_b,
                            n_iter: int = 2000, seed: int = 0) -> dict:
    """
    Парный перестановочный тест на разницу accuracy.

    Под нулевой гипотезой на объектах, где модели разошлись, правильный
    ответ случайно «перекидывается» между моделями. Это эквивалентно
    биномиальному распределению числа верных ответов модели A.
    """
    y_true = np.asarray(y_true)
    correct_a = np.asarray(y_pred_a) == y_true
    correct_b = np.asarray(y_pred_b) == y_true
    discordant = correct_a != correct_b
    n_disc = int(discordant.sum())

    if n_disc == 0:
        return {
            "n_iter": int(n_iter),
            "n_discordant": 0,
            "observed_delta": 0.0,
            "p_value": 1.0,
        }

    k_observed = int(np.sum(correct_a & discordant))
    observed_stat = abs(2 * k_observed - n_disc)

    rng = np.random.default_rng(seed)
    k_null = rng.binomial(n_disc, 0.5, size=n_iter)
    null_stat = np.abs(2 * k_null - n_disc)

    p_value = float((np.sum(null_stat >= observed_stat) + 1) / (n_iter + 1))
    return {
        "n_iter": int(n_iter),
        "n_discordant": n_disc,
        "observed_delta": float(correct_a.mean() - correct_b.mean()),
        "p_value": p_value,
    }

def perturb_window(w: np.ndarray, rng: np.random.Generator,
                   noise_scale: float = 0.2,
                   noise_mode: str = "relative",
                   amplitude_range: tuple[float, float] = (0.7, 1.3),
                   stretch_range: tuple[float, float] = (0.9, 1.1)) -> np.ndarray:
    """
    Имитирует "другого человека": масштаб амплитуды, растяжение по времени
    и шум сенсора.

    noise_mode="relative" — шум по каждой оси пропорционален std этой оси
    после масштабирования: sigma_i = noise_scale * std_i. Так уровень шума
    одинаков по SNR для всех классов, включая почти неподвижный sitting.
    noise_mode="absolute" — старое поведение с абсолютным шумом (в g).
    """
    scale = rng.uniform(*amplitude_range)
    stretch = rng.uniform(*stretch_range)
    T = w.shape[0]
    new_T = int(T * stretch)
    idx = np.linspace(0, T - 1, new_T)
    stretched = np.stack(
        [np.interp(idx, np.arange(T), w[:, a]) for a in range(w.shape[1])],
        axis=1,
    )

    if new_T >= T:
        out = stretched[:T]
    else:
        # Дополняем отражением, чтобы не появлялся искусственный плоский хвост.
        out = np.pad(stretched, ((0, T - new_T), (0, 0)), mode="reflect")

    out = out * scale
    if noise_mode == "relative":
        sigma = noise_scale * out.std(axis=0)
        out = out + rng.normal(0, sigma, size=out.shape)
    elif noise_mode == "absolute":
        out = out + rng.normal(0, noise_scale, size=out.shape)
    else:
        raise ValueError(f"Unknown noise_mode: {noise_mode}")
    return out.astype(np.float32)

def make_shifted_test(X: np.ndarray, y: np.ndarray,
                      rng: np.random.Generator,
                      noise_scale: float = 0.2,
                      noise_mode: str = "relative",
                      amplitude_range: tuple[float, float] = (0.7, 1.3),
                      stretch_range: tuple[float, float] = (0.9, 1.1)):
    """Тест, где каждое окно искажено (другой человек/условия)."""
    X_shift = np.stack([
        perturb_window(
            w, rng,
            noise_scale=noise_scale,
            noise_mode=noise_mode,
            amplitude_range=amplitude_range,
            stretch_range=stretch_range,
        )
        for w in X
    ])
    return X_shift, y