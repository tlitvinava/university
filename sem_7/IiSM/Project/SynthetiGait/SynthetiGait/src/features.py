"""
Извлечение статистических признаков из окна акселерометра (128, 3).
Простая, но рабочая связка: mean, std, min, max, energy по каждой оси,
плюс длина вектора ускорения и её статистики.
"""
import numpy as np

def _axis_stats(sig: np.ndarray) -> list[float]:
    """Статистики по одному одномерному сигналу."""
    return [
        float(np.mean(sig)),
        float(np.std(sig)),
        float(np.min(sig)),
        float(np.max(sig)),
        float(np.mean(sig ** 2)),                      # energy
        float(np.mean(np.abs(np.diff(sig)))),          # средняя скорость изменения
    ]

def extract_features(window: np.ndarray) -> np.ndarray:
    """
    window: (T, 3) — показания по X, Y, Z.
    Возвращает 1D вектор признаков.
    """
    feats = []
    for axis in range(3):
        feats += _axis_stats(window[:, axis])

    mag = np.linalg.norm(window, axis=1)
    feats += _axis_stats(mag)
    return np.array(feats, dtype=np.float32)

def extract_features_batch(X: np.ndarray) -> np.ndarray:
    """X: (N, T, 3) -> (N, F)."""
    return np.stack([extract_features(w) for w in X])