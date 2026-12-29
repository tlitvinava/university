"""Проверки классификатора и метрик предсказаний."""
import numpy as np
from src.model import (
    build_model,
    evaluate_predictions,
    load_model,
    save_model,
)

def test_build_model_has_expected_configuration():
    model = build_model(random_state=7)

    assert model.n_estimators == 200
    assert model.random_state == 7
    assert model.n_jobs == -1

def test_evaluate_predictions_on_perfect_classifier():
    y_true = np.array(["walking", "running", "sitting", "stairs"] * 5)
    metrics = evaluate_predictions(y_true, y_true)

    assert metrics["accuracy"] == 1.0
    assert metrics["balanced_accuracy"] == 1.0
    assert metrics["f1_macro"] == 1.0
    assert set(metrics["recall_per_class"]) == set(y_true)

def test_evaluate_predictions_counts_errors_per_class():
    y_true = np.array(["walking", "walking", "running", "running"])
    y_pred = np.array(["walking", "running", "running", "running"])

    metrics = evaluate_predictions(y_true, y_pred)

    assert metrics["accuracy"] == 0.75
    assert metrics["recall_per_class"]["walking"] == 0.5
    assert metrics["recall_per_class"]["running"] == 1.0
    assert metrics["support"]["walking"] == 2

def test_model_fits_and_predicts_on_small_dataset():
    rng = np.random.default_rng(0)
    X = rng.normal(size=(40, 5))
    y = np.array([0, 1] * 20)

    model = build_model(random_state=0)
    model.fit(X, y)
    predictions = model.predict(X)

    assert predictions.shape == (40,)
    assert set(predictions).issubset({0, 1})

def test_save_and_load_model_roundtrip(tmp_path):
    rng = np.random.default_rng(0)
    X = rng.normal(size=(20, 4))
    y = np.array([0, 1] * 10)
    model = build_model(random_state=0).fit(X, y)
    metadata = {"dataset": "motionsense", "n_features": 4}

    path = save_model(model, tmp_path / "model.joblib", metadata=metadata)
    loaded, loaded_metadata = load_model(path)

    assert path.exists()
    assert loaded_metadata == metadata
    assert np.array_equal(loaded.predict(X), model.predict(X))

def test_load_model_rejects_unexpected_payload(tmp_path):
    import joblib

    path = tmp_path / "broken.joblib"
    joblib.dump([1, 2, 3], path)

    try:
        load_model(path)
    except ValueError as error:
        assert "model" in str(error)
    else:  # pragma: no cover - защита от регрессии
        raise AssertionError("ожидался ValueError для чужого формата")