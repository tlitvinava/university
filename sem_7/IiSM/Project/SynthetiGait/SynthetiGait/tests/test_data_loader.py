"""Проверки нарезки сигнала на окна (без чтения реальных данных)."""
import numpy as np
from src.data_loader import _window_signal

def test_signal_shorter_than_window_gives_empty_array():
    windows = _window_signal(np.zeros((127, 3)), window=128)

    assert windows.shape == (0, 128, 3)
    assert windows.dtype == np.float32

def test_signal_equal_to_window_gives_one_window():
    signal = np.arange(128 * 3, dtype=float).reshape(128, 3)

    windows = _window_signal(signal, window=128, stride=128)

    assert windows.shape == (1, 128, 3)
    assert np.allclose(windows[0], signal)

def test_non_overlapping_windows_cover_signal_exactly():
    signal = np.arange(300 * 3, dtype=float).reshape(300, 3)

    windows = _window_signal(signal, window=128, stride=128)

    # starts = 0, 128 -> 2 окна; хвост из 44 отсчётов отбрасывается.
    assert windows.shape == (2, 128, 3)
    assert np.allclose(windows[0], signal[0:128])
    assert np.allclose(windows[1], signal[128:256])

def test_stride_controls_number_of_windows():
    signal = np.zeros((512, 3), dtype=float)

    windows = _window_signal(signal, window=128, stride=64)

    # floor((512 - 128) / 64) + 1 = 7
    assert windows.shape == (7, 128, 3)

def test_window_values_are_preserved_and_dtype_is_float32():
    signal = np.random.default_rng(0).normal(size=(256, 3))

    windows = _window_signal(signal, window=128, stride=128)

    assert windows.dtype == np.float32
    assert np.allclose(windows[1], signal[128:256], atol=1e-6)