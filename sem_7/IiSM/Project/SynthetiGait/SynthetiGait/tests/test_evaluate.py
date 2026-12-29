"""Проверки статистических функций: bootstrap, тесты, сдвиг теста."""
import numpy as np
import pytest
from src.evaluate import (
    bootstrap_indices,
    bootstrap_indices_stratified,
    bootstrap_p_value,
    make_shifted_test,
    mcnemar_test,
    paired_bootstrap_accuracy,
    paired_permutation_test,
    per_subject_accuracy,
    percentile_interval,
    perturb_window,
    sign_flip_test,
)

def test_bootstrap_indices_shape_and_range():
    idx = bootstrap_indices(n=10, n_iter=7, rng=np.random.default_rng(0))

    assert idx.shape == (7, 10)
    assert idx.min() >= 0
    assert idx.max() < 10

def test_stratified_bootstrap_preserves_class_counts():
    y = np.array([0] * 3 + [1] * 2 + [2] * 4)
    idx = bootstrap_indices_stratified(y, n_iter=5, rng=np.random.default_rng(0))

    assert idx.shape == (5, len(y))
    for row in idx:
        sampled = y[row]
        assert np.bincount(sampled, minlength=3).tolist() == [3, 2, 4]

def test_percentile_interval_matches_numpy_percentiles():
    low, high = percentile_interval(np.arange(101), alpha=0.05)

    assert np.isclose(low, 2.5)
    assert np.isclose(high, 97.5)

def test_bootstrap_p_value_is_capped_and_two_sided():
    all_positive = bootstrap_p_value(np.full(100, 0.01))
    all_zero = bootstrap_p_value(np.zeros(100))

    assert np.isclose(all_positive, 2 / 101)
    assert np.isclose(all_zero, 1.0)

def test_paired_bootstrap_reports_all_models_and_differences():
    y_true = np.array([0, 1] * 20)
    predictions = {
        "baseline": y_true.copy(),
        "better": y_true.copy(),
        "worse": np.zeros_like(y_true),
    }

    result = paired_bootstrap_accuracy(
        y_true, predictions, n_iter=50, seed=3, stratified=True
    )

    assert result["n_iter"] == 50
    assert result["n_test"] == len(y_true)
    assert set(result["models"]) == set(predictions)
    assert set(result["differences"]) == {
        "better_minus_baseline",
        "worse_minus_baseline",
    }
    for metrics in result["models"].values():
        assert metrics["ci_low"] <= metrics["ci_high"]
    assert result["models"]["baseline"]["mean"] == pytest.approx(1.0)
    assert result["differences"]["better_minus_baseline"]["mean"] == pytest.approx(0.0)

def test_paired_bootstrap_is_deterministic_for_same_seed():
    y_true = np.array([0, 1] * 20)
    predictions = {"baseline": y_true, "other": np.roll(y_true, 3)}

    first = paired_bootstrap_accuracy(y_true, predictions, n_iter=30, seed=5)
    second = paired_bootstrap_accuracy(y_true, predictions, n_iter=30, seed=5)

    assert first["models"]["baseline"]["mean"] == second["models"]["baseline"]["mean"]
    assert first["differences"] == second["differences"]

def test_mcnemar_without_discordant_pairs():
    y_true = np.array([0, 1, 1, 0])
    result = mcnemar_test(y_true, y_true, y_true)

    assert result["n_discordant"] == 0
    assert result["p_value"] == 1.0
    assert result["method"] == "none"

def test_mcnemar_uses_exact_binomial_for_small_samples():
    y_true = np.array([0, 0, 1, 1])
    pred_a = np.array([0, 1, 1, 1])  # верно всюду, кроме индекса 1
    pred_b = np.array([0, 0, 1, 0])  # верно всюду, кроме индекса 3

    result = mcnemar_test(y_true, pred_a, pred_b)

    assert result["b"] == 1
    assert result["c"] == 1
    assert result["n_discordant"] == 2
    assert result["method"] == "exact_binomial"
    assert result["p_value"] == pytest.approx(1.0)

def test_mcnemar_uses_chi2_for_many_discordant_pairs():
    y_true = np.zeros(30, dtype=int)
    pred_a = np.zeros(30, dtype=int)
    pred_b = np.ones(30, dtype=int)

    result = mcnemar_test(y_true, pred_a, pred_b)

    assert result["b"] == 30
    assert result["c"] == 0
    assert result["method"] == "chi2_continuity"
    assert result["p_value"] < 0.001

def test_permutation_test_without_discordant_pairs():
    y_true = np.array([0, 1, 0, 1])
    result = paired_permutation_test(y_true, y_true, y_true, n_iter=100)

    assert result["n_discordant"] == 0
    assert result["observed_delta"] == 0.0
    assert result["p_value"] == 1.0

def test_permutation_test_is_deterministic_and_detects_difference():
    y_true = np.zeros(40, dtype=int)
    pred_a = np.zeros(40, dtype=int)
    pred_b = np.ones(40, dtype=int)

    first = paired_permutation_test(y_true, pred_a, pred_b, n_iter=200, seed=1)
    second = paired_permutation_test(y_true, pred_a, pred_b, n_iter=200, seed=1)

    assert first == second
    assert first["n_discordant"] == 40
    assert first["observed_delta"] == 1.0
    assert first["p_value"] < 0.01

def test_perturb_window_preserves_shape_and_dtype():
    window = np.random.default_rng(0).normal(size=(128, 3)).astype(np.float32)

    perturbed = perturb_window(window, np.random.default_rng(1))

    assert perturbed.shape == window.shape
    assert perturbed.dtype == np.float32

def test_perturb_window_is_identity_without_shift_or_noise():
    window = np.random.default_rng(0).normal(size=(16, 3)).astype(np.float32)

    perturbed = perturb_window(
        window,
        np.random.default_rng(1),
        noise_scale=0.0,
        amplitude_range=(1.0, 1.0),
        stretch_range=(1.0, 1.0),
    )

    assert np.allclose(perturbed, window, atol=1e-6)

def test_perturb_window_rejects_unknown_noise_mode():
    window = np.zeros((16, 3), dtype=np.float32)

    with pytest.raises(ValueError, match="Unknown noise_mode"):
        perturb_window(window, np.random.default_rng(0), noise_mode="magic")

def test_shifted_test_keeps_targets_and_shapes():
    X = np.random.default_rng(0).normal(size=(6, 128, 3)).astype(np.float32)
    y = np.array([0, 1, 0, 1, 0, 1])

    X_shift, y_shift = make_shifted_test(X, y, np.random.default_rng(2))

    assert X_shift.shape == X.shape
    assert X_shift.dtype == np.float32
    assert np.array_equal(y_shift, y)
    assert not np.array_equal(X_shift, X)

def test_grouped_bootstrap_resamples_whole_subjects():
    y_true = np.zeros(6, dtype=int)
    predictions = {
        "baseline": np.array([0, 0, 0, 1, 1, 1]),
        "other": np.zeros(6, dtype=int),
    }
    groups = np.array([1, 1, 1, 2, 2, 2])

    result = paired_bootstrap_accuracy(
        y_true, predictions, n_iter=50, seed=0, groups=groups
    )

    assert result["grouped"] is True
    assert result["stratified"] is False
    assert result["n_groups"] == 2

    scores = np.asarray(result["models"]["baseline"]["scores"])
    # При ресэмплинге целых испытуемых accuracy — доля верных людей:
    # 0.0, 0.5 или 1.0, а не произвольная доля окон.
    assert set(np.unique(scores)).issubset({0.0, 0.5, 1.0})
    assert np.allclose(result["models"]["other"]["scores"], 1.0)
    assert np.all(
        np.isin(
            np.asarray(result["differences"]["other_minus_baseline"]["scores"]),
            [0.0, 0.5, 1.0],
        )
    )

def test_per_subject_accuracy_reports_each_cluster():
    y_true = np.array([0, 0, 1, 1, 1, 1])
    y_pred = np.array([0, 0, 0, 0, 1, 1])
    groups = np.array([1, 1, 2, 2, 2, 2])

    result = per_subject_accuracy(y_true, y_pred, groups)

    assert result["1"] == {"accuracy": 1.0, "n_windows": 2}
    assert result["2"] == {"accuracy": 0.5, "n_windows": 4}

def test_sign_flip_exact_test_detects_consistent_positive_effect():
    values = np.arange(1, 9, dtype=float)  # 8 испытуемых, все разницы > 0

    result = sign_flip_test(values)

    assert result["method"] == "exact_sign_flip"
    assert result["n_subjects"] == 8
    assert result["n_permutations"] == 2 ** 8
    assert result["observed_mean"] == pytest.approx(values.mean())
    # Есть две крайние комбинации знаков (все + и все −) с |mean| = 4.5.
    assert result["p_value"] == pytest.approx(2 / 256)

def test_sign_flip_test_is_deterministic_for_same_seed():
    values = np.array([0.1, -0.2, 0.3, -0.1, 0.05, 0.2, 0.0, -0.05] * 3)

    first = sign_flip_test(values, n_iter=500, seed=7, max_exact=4)
    second = sign_flip_test(values, n_iter=500, seed=7, max_exact=4)

    assert first == second
    assert first["method"] == "monte_carlo_sign_flip"

def test_sign_flip_of_all_zero_differences_gives_p_one():
    result = sign_flip_test(np.zeros(5))

    assert result["observed_mean"] == 0.0
    assert result["p_value"] == 1.0

def test_sign_flip_of_empty_input_is_safe():
    result = sign_flip_test([])

    assert result == {
        "n_subjects": 0,
        "observed_mean": 0.0,
        "p_value": 1.0,
        "n_permutations": 0,
        "method": "none",
    }