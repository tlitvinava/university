"""Проверки метрик сравнения реальных и синтетических распределений."""
import numpy as np
from src.validation import (
    compare_distributions,
    energy_distance,
    feature_names,
    ks_table,
    mmd_rbf,
    smd_table,
    standardize_like,
)

def test_feature_names_cover_24_features_in_order():
    names = feature_names()

    assert len(names) == 24
    assert names[:6] == [
        "x_mean", "x_std", "x_min", "x_max", "x_energy", "x_abs_diff",
    ]
    assert names[18:] == [
        "mag_mean", "mag_std", "mag_min", "mag_max", "mag_energy", "mag_abs_diff",
    ]

def test_standardize_like_handles_zero_std():
    features = np.array([[1.0, 2.0], [3.0, 4.0]])
    mean = np.array([2.0, 3.0])
    std = np.array([0.0, 1.0])

    standardized = standardize_like(features, mean, std)

    assert np.allclose(standardized[:, 0], [-1.0, 1.0])
    assert np.allclose(standardized[:, 1], [-1.0, 1.0])

def test_ks_table_on_identical_samples_is_zero():
    features = np.random.default_rng(0).normal(size=(200, 24))

    result = ks_table(features, features)

    assert result["median_statistic"] == 0.0
    assert result["max_statistic"] == 0.0
    assert result["share_p_below_005"] == 0.0
    assert len(result["per_feature"]) == 24

def test_ks_table_detects_a_shift():
    real = np.random.default_rng(0).normal(size=(200, 24))
    synthetic = real + 3.0

    result = ks_table(real, synthetic)

    assert result["median_statistic"] > 0.8
    assert result["share_p_below_005"] == 1.0

def test_smd_is_zero_for_identical_distributions():
    features = np.random.default_rng(0).normal(size=(100, 24))

    result = smd_table(features, features)

    assert result["mean_abs_smd"] == 0.0
    assert result["max_abs_smd"] == 0.0

def test_smd_has_expected_sign_for_positive_shift():
    real = np.random.default_rng(0).normal(size=(100, 24))
    synthetic = real + 1.0

    result = smd_table(real, synthetic)

    assert result["mean_abs_smd"] > 0
    assert all(value > 0 for value in result["per_feature"].values())

def test_mmd_is_near_zero_for_identical_distributions():
    features = np.random.default_rng(0).normal(size=(100, 24))

    assert abs(mmd_rbf(features, features)) < 1e-10

def test_energy_distance_is_zero_for_identical_distributions():
    features = np.random.default_rng(0).normal(size=(100, 24))

    assert energy_distance(features, features) == 0.0

def test_mmd_and_energy_grow_with_a_shift():
    real = np.random.default_rng(0).normal(size=(100, 24))
    synthetic = real + 2.0

    assert mmd_rbf(real, synthetic) > mmd_rbf(real, real)
    assert energy_distance(real, synthetic) > energy_distance(real, real)

def test_compare_distributions_returns_full_report():
    real = np.random.default_rng(0).normal(size=(120, 24))
    synthetic = np.random.default_rng(1).normal(size=(80, 24))

    result = compare_distributions(real, synthetic, seed=0)

    assert result["n_real"] == 120
    assert result["n_synthetic"] == 80
    assert set(result) == {
        "n_real", "n_synthetic", "ks", "smd", "mmd2_rbf", "energy_distance",
    }
    assert result["mmd2_rbf"] >= -1e-9
    assert result["energy_distance"] >= 0