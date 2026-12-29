"""
Калибровка имитатора по реальным окнам MotionSense.

Модуль вынесен отдельно от скрипта, чтобы калибровку можно было пересчитывать
на произвольном train-наборе — это нужно для повторных разбиений по людям.

Считаются:
* диапазон доминирующей частоты (5–95-й перцентили);
* диапазон амплитуды (среднее std осей, 5–95-й перцентили);
* соотношение осей, шум по каждой оси и среднее смещение;
* для sitting — дрейф, дыхание и разброс средних.
"""
import warnings

import numpy as np

FREQ_BAND = (0.5, 4.5)
HARMONIC_RATIO = {"walking": 0.25, "running": 0.35, "stairs": 0.30}
IMPACT_RATIO = {"walking": 0.05, "running": 0.25, "stairs": 0.15}
DAMPING_RANGE = (0.08, 0.20)

# Вторая разность реального сигнала содержит не только шум сенсора,
# но и высокочастотную составляющую движения, поэтому шум домножается.
NOISE_SCALE = {"walking": 0.7, "running": 0.7, "stairs": 0.7, "sitting": 2.5}
SITTING_DRIFT_SCALE = 1.8

def dominant_freq(window: np.ndarray, fs: int = 50) -> float:
    """
    Доминирующая частота модуля ускорения в диапазоне 0.5–4.5 Гц.

    Для очень коротких окон полоса может не содержать ни одного бина:
    тогда берётся максимум спектра вне нулевой частоты, чтобы функция
    оставалась определённой и не падала с IndexError.
    """
    mag = np.linalg.norm(window, axis=1)
    mag = mag - mag.mean()
    spec = np.abs(np.fft.rfft(mag))
    freqs = np.fft.rfftfreq(len(mag), 1 / fs)
    band = (freqs >= FREQ_BAND[0]) & (freqs <= FREQ_BAND[1])
    idx = np.flatnonzero(band)
    if idx.size == 0:
        idx = np.flatnonzero(freqs > 0)
        if idx.size == 0:
            return 0.0
    return float(freqs[idx[np.argmax(spec[idx])]])

def mean_axis_std(window: np.ndarray) -> float:
    """Среднее std трёх осей — целевая амплитуда имитатора."""
    return float(np.mean(np.std(window, axis=0)))

def axis_ratios(window: np.ndarray) -> np.ndarray:
    """Соотношение std осей, нормированное на среднее."""
    std = np.std(window, axis=0)
    return std / max(float(std.mean()), 1e-9)

def noise_per_axis(window: np.ndarray) -> np.ndarray:
    """
    Оценка шума по второй разности: var(Δ²x) = 6σ² для белого шума.
    Возвращает массив из трёх значений — по одному на ось.
    """
    second_diff = np.diff(window, n=2, axis=0)
    return np.std(second_diff, axis=0) / np.sqrt(6)

def calibrate_periodic(X: np.ndarray, label: str, fs: int = 50) -> dict:
    """Параметры для walking / running / stairs."""
    freqs = np.array([dominant_freq(w, fs=fs) for w in X])
    amps = np.array([mean_axis_std(w) for w in X])
    noises = np.array([noise_per_axis(w) for w in X])
    noise_axis = np.median(noises, axis=0) * NOISE_SCALE[label]
    ratios = np.array([axis_ratios(w) for w in X]).mean(axis=0)
    window_means = np.array([w.mean(axis=0) for w in X])
    return {
        "freq_range": [
            float(np.percentile(freqs, 5)),
            float(np.percentile(freqs, 95)),
        ],
        "amp_range": [
            float(np.percentile(amps, 5)),
            float(np.percentile(amps, 95)),
        ],
        "noise_std": float(np.mean(noise_axis)),
        "noise_axis": [float(value) for value in noise_axis],
        "harmonic_ratio": HARMONIC_RATIO[label],
        "impact_ratio": IMPACT_RATIO[label],
        "damping_range": list(DAMPING_RANGE),
        "axis_ratio": [float(value) for value in ratios],
        "offset_std": float(np.mean(np.std(window_means, axis=0))),
        "mean_bias": [float(value) for value in window_means.mean(axis=0)],
    }

def calibrate_sitting(X: np.ndarray) -> dict:
    """Параметры для sitting: без заметного DC-смещения."""
    noises = np.array([noise_per_axis(w) for w in X])
    noise_axis = np.median(noises, axis=0) * NOISE_SCALE["sitting"]
    axis_std = np.array([np.mean(np.std(w, axis=0)) for w in X])
    noise = float(np.mean(noise_axis))
    drift = np.sqrt(np.maximum(axis_std ** 2 - noise ** 2, 0))
    drift = float(np.median(drift) * SITTING_DRIFT_SCALE)
    window_means = np.array([w.mean(axis=0) for w in X])
    mean_std = float(np.median(np.std(window_means, axis=0)))
    return {
        "noise_std": noise,
        "noise_axis": [float(value) for value in noise_axis],
        "drift_std": drift,
        "breath_std": float(0.3 * drift),
        "mean_std": mean_std,
        "mean_bias": [float(value) for value in window_means.mean(axis=0)],
    }

def calibrate_classes(X: np.ndarray, y: np.ndarray, labels: list[str],
                      fs: int = 50, strict: bool = False) -> dict:
    """
    Калибрует все классы по произвольному набору окон.

    Если какого-то класса нет в выборке, поведение зависит от ``strict``:
    * ``strict=False`` (по умолчанию) — класс пропускается с предупреждением,
      а имитатор позже подставит для него параметры по умолчанию;
    * ``strict=True`` — выбрасывается ``ValueError``.

    Это позволяет запускать повторные разбиения даже на фолдах, где
    какой-то класс не встретился.
    """
    classes = {}
    missing = []
    for label in labels:
        windows = X[y == label]
        if len(windows) == 0:
            missing.append(label)
            continue
        if label == "sitting":
            classes[label] = calibrate_sitting(windows)
        else:
            classes[label] = calibrate_periodic(windows, label, fs=fs)

    if missing:
        message = f"Нет окон классов для калибровки: {', '.join(missing)}"
        if strict:
            raise ValueError(message)
        warnings.warn(
            message + ". Используются параметры по умолчанию.",
            RuntimeWarning,
            stacklevel=2,
        )
    return classes

def round_floats(value, digits: int = 6):
    """Округляет числа до digits значащих цифр, чтобы JSON не разрастался."""
    if isinstance(value, float):
        return float(f"{value:.{digits}g}")
    if isinstance(value, dict):
        return {key: round_floats(item, digits) for key, item in value.items()}
    if isinstance(value, list):
        return [round_floats(item, digits) for item in value]
    return value