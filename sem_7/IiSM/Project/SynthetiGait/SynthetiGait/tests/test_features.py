"""Проверки признаков: форма, порядок, точные значения."""
import numpy as np
from src.features import extract_features, extract_features_batch

def test_feature_vector_has_24_values():
    window = np.zeros((128, 3), dtype=np.float32)
    features = extract_features(window)

    assert features.shape == (24,)
    assert features.dtype == np.float32

def test_zero_window_gives_zero_features():
    features = extract_features(np.zeros((128, 3)))

    assert np.allclose(features, 0.0)

def test_axis_statistics_are_computed_in_documented_order():
    # 4 отсчёта, чтобы значения легко проверить вручную.
    window = np.zeros((4, 3), dtype=np.float64)
    window[:, 0] = [0.0, 1.0, 2.0, 3.0]
    window[:, 1] = [1.0, 1.0, 1.0, 1.0]
    window[:, 2] = [0.0, 0.0, 0.0, 0.0]

    x_stats = extract_features(window)[:6]

    # mean, std (ddof=0), min, max, mean(sig^2), mean(|diff|)
    expected = [1.5, np.sqrt(1.25), 0.0, 3.0, 3.5, 1.0]
    assert np.allclose(x_stats, expected)

def test_magnitude_features_follow_axis_features():
    window = np.zeros((4, 3), dtype=np.float64)
    window[:, 0] = [0.0, 1.0, 2.0, 3.0]
    window[:, 1] = [1.0, 1.0, 1.0, 1.0]

    magnitude = np.linalg.norm(window, axis=1)
    features = extract_features(window)

    assert np.allclose(features[18:], [
        magnitude.mean(),
        magnitude.std(),
        magnitude.min(),
        magnitude.max(),
        np.mean(magnitude ** 2),
        np.mean(np.abs(np.diff(magnitude))),
    ])

def test_batch_matches_single_window_extraction():
    rng = np.random.default_rng(0)
    windows = rng.normal(size=(5, 128, 3)).astype(np.float32)

    batch = extract_features_batch(windows)

    assert batch.shape == (5, 24)
    for index, window in enumerate(windows):
        assert np.allclose(batch[index], extract_features(window))

def test_features_do_not_depend_on_absolute_scale_only():
    # Признаки не нормируются, поэтому масштаб должен отражаться в std/energy.
    window = np.random.default_rng(1).normal(size=(128, 3))
    doubled = extract_features(window * 2.0)
    original = extract_features(window)

    for offset in (1, 6, 12, 18):  # std каждой оси и модуля
        assert np.isclose(doubled[offset], 2.0 * original[offset])