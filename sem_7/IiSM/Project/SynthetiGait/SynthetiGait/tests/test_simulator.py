"""Проверки имитатора: форма, детерминизм, физические свойства."""
import numpy as np
import pytest
from src.simulator import (
    DEFAULT_PARAMS,
    FS,
    HARMONIC_PHASE_OFFSET,
    HARMONIC_PHASE_SCALE,
    WINDOW,
    _steady_state,
    build_params,
    driven_oscillator,
    load_params,
    simulate_dataset,
    simulate_window,
)

LABELS = ["walking", "running", "sitting", "stairs"]

@pytest.mark.parametrize("label", LABELS)
def test_simulate_window_shape_and_dtype(label):
    rng = np.random.default_rng(0)

    window = simulate_window(label, rng)

    assert window.shape == (WINDOW, 3)
    assert window.dtype == np.float32
    assert np.all(np.isfinite(window))

def test_all_classes_are_present_in_default_params():
    assert set(DEFAULT_PARAMS) == set(LABELS)

def test_same_seed_reproduces_the_same_window():
    first = simulate_window("walking", np.random.default_rng(42))
    second = simulate_window("walking", np.random.default_rng(42))

    assert np.array_equal(first, second)

def test_different_seeds_produce_different_windows():
    first = simulate_window("walking", np.random.default_rng(0))
    second = simulate_window("walking", np.random.default_rng(1))

    assert not np.array_equal(first, second)

def test_sitting_has_much_lower_amplitude_than_running():
    rng = np.random.default_rng(0)
    sitting = simulate_window("sitting", rng)
    running = simulate_window("running", rng)

    sitting_std = float(np.mean(sitting.std(axis=0)))
    running_std = float(np.mean(running.std(axis=0)))

    assert sitting_std < 0.05
    assert running_std > sitting_std * 5

def test_unknown_label_raises():
    with pytest.raises(ValueError, match="Unknown label"):
        simulate_window("dancing", np.random.default_rng(0))

def test_simulate_dataset_is_balanced_and_reproducible():
    X_first, y_first = simulate_dataset(LABELS, n_per_class=3, seed=7)
    X_second, y_second = simulate_dataset(LABELS, n_per_class=3, seed=7)

    assert X_first.shape == (12, WINDOW, 3)
    assert np.array_equal(y_first, np.repeat(LABELS, 3))
    assert np.array_equal(X_first, X_second)
    assert np.array_equal(y_first, y_second)

def test_oscillator_is_finite_and_has_requested_length():
    signal = driven_oscillator(freq=2.0, damping=0.1, phase=0.3,
                               harmonic_ratio=0.25, window=64, fs=FS)

    assert signal.shape == (64,)
    assert np.all(np.isfinite(signal))
    assert np.ptp(signal) > 0

def test_steady_state_uses_the_same_harmonic_phase_as_the_force():
    freq, damping, phase, ratio = 1.5, 0.1, 0.7, 0.3
    omega = 2 * np.pi * freq

    def response(drive_omega, force_amp, drive_phase):
        denom = np.hypot(
            omega ** 2 - drive_omega ** 2,
            2 * damping * omega * drive_omega,
        )
        amp = force_amp / denom
        lag = np.arctan2(
            2 * damping * omega * drive_omega,
            omega ** 2 - drive_omega ** 2,
        )
        return (
            amp * np.sin(drive_phase - lag),
            amp * drive_omega * np.cos(drive_phase - lag),
        )

    x1, v1 = response(omega, 1.0, phase)
    x2, v2 = response(
        2 * omega, ratio,
        HARMONIC_PHASE_SCALE * phase + HARMONIC_PHASE_OFFSET,
    )
    x, v = _steady_state(freq, damping, phase, ratio)

    assert np.isclose(x, x1 + x2)
    assert np.isclose(v, v1 + v2)

    # Ошибочное использование фазы первой гармоники дало бы другой старт.
    wrong_x, _ = response(2 * omega, ratio, phase)
    assert not np.isclose(x, x1 + wrong_x)

def test_build_params_without_overrides_returns_defaults():
    params = build_params({})

    assert set(params) == set(LABELS)
    assert params["walking"].freq_range == DEFAULT_PARAMS["walking"].freq_range
    assert params["sitting"].noise_std == DEFAULT_PARAMS["sitting"].noise_std

def test_custom_params_override_selected_fields():
    params = build_params({
        "walking": {"freq_range": [1.0, 1.2], "amp_range": [0.4, 0.5]},
    })

    assert params["walking"].freq_range == (1.0, 1.2)
    assert params["walking"].amp_range == (0.4, 0.5)
    # Остальные поля остаются по умолчанию.
    assert params["walking"].harmonic_ratio == DEFAULT_PARAMS["walking"].harmonic_ratio

def test_load_params_reads_the_calibration_file():
    params = load_params()

    assert set(params) == set(LABELS)
    for name, values in params.items():
        if name == "sitting":
            assert values.noise_std >= 0
        else:
            assert values.freq_range[0] <= values.freq_range[1]
            assert values.amp_range[0] <= values.amp_range[1]