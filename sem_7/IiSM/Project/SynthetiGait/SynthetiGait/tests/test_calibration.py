"""Проверки калибровки: доминирующая частота и устойчивость к пропускам."""
import numpy as np
import pytest
from src.calibration import calibrate_classes, dominant_freq

LABELS = ["walking", "running", "sitting", "stairs"]

def test_dominant_freq_finds_the_generated_frequency():
    fs = 50
    window = 128
    freq = 2.0
    t = np.arange(window) / fs
    signal = np.zeros((window, 3), dtype=float)
    signal[:, 0] = 1.0 + np.sin(2 * np.pi * freq * t)

    found = dominant_freq(signal, fs=fs)

    assert abs(found - freq) <= 0.5

def test_dominant_freq_does_not_crash_when_band_is_empty():
    # Два отсчёта: частотные бины только 0 и 25 Гц, полоса 0.5–4.5 пуста.
    window = np.zeros((2, 3), dtype=float)

    found = dominant_freq(window, fs=50)

    assert np.isfinite(found)

def test_calibrate_classes_skips_missing_class_with_warning():
    rng = np.random.default_rng(0)
    X = rng.normal(size=(8, 128, 3))
    y = np.array(["walking"] * 8)

    with pytest.warns(RuntimeWarning, match="Нет окон"):
        classes = calibrate_classes(X, y, LABELS)

    assert set(classes) == {"walking"}
    assert classes["walking"]["freq_range"][0] <= classes["walking"]["freq_range"][1]

def test_calibrate_classes_strict_mode_rejects_missing_class():
    rng = np.random.default_rng(0)
    X = rng.normal(size=(8, 128, 3))
    y = np.array(["walking"] * 8)

    with pytest.raises(ValueError, match="Нет окон"):
        calibrate_classes(X, y, LABELS, strict=True)

def test_calibrate_classes_returns_all_present_classes():
    rng = np.random.default_rng(1)
    X = rng.normal(size=(16, 128, 3))
    y = np.array(["walking", "running"] * 8)

    with pytest.warns(RuntimeWarning, match="Нет окон"):
        classes = calibrate_classes(X, y, LABELS)

    assert set(classes) == {"walking", "running"}