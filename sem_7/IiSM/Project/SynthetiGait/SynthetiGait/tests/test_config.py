"""Проверки конфигурации: валидация, слияние, разрешение путей."""
from copy import deepcopy
from pathlib import Path
import pytest
from src.config import (
    DEFAULT_PATH,
    DEFAULTS,
    ROOT,
    _deep_merge,
    load_config,
    resolve_path,
    validate_config,
)

def test_default_config_is_valid():
    validate_config(deepcopy(DEFAULTS))

def test_project_config_loads_and_is_valid():
    config = load_config(DEFAULT_PATH)

    assert config["split"]["train_subjects"]
    assert config["split"]["test_subjects"]
    assert set(config["split"]["train_subjects"]).isdisjoint(
        config["split"]["test_subjects"]
    )

def test_train_and_test_must_not_overlap():
    config = deepcopy(DEFAULTS)
    config["split"]["test_subjects"][0] = config["split"]["train_subjects"][0]

    with pytest.raises(ValueError, match="не должны пересекаться"):
        validate_config(config)

def test_subject_numbers_must_be_positive():
    config = deepcopy(DEFAULTS)
    config["split"]["train_subjects"][0] = 0

    with pytest.raises(ValueError, match="положительными"):
        validate_config(config)

def test_n_per_class_must_be_positive_or_null():
    config = deepcopy(DEFAULTS)
    config["synthetic"]["n_per_class"] = 0

    with pytest.raises(ValueError, match="положительное целое"):
        validate_config(config)

def test_alpha_must_be_inside_open_interval():
    config = deepcopy(DEFAULTS)
    config["bootstrap"]["alpha"] = 1.0

    with pytest.raises(ValueError, match="alpha"):
        validate_config(config)

def test_noise_mode_must_be_known():
    config = deepcopy(DEFAULTS)
    config["bootstrap"]["noise_mode"] = "gaussian"

    with pytest.raises(ValueError, match="noise_mode"):
        validate_config(config)

def test_unknown_step_is_rejected():
    config = deepcopy(DEFAULTS)
    config["run_all"]["steps"].append("train_llm")

    with pytest.raises(ValueError, match="неизвестные шаги"):
        validate_config(config)

def test_n_splits_cannot_exceed_number_of_subjects():
    config = deepcopy(DEFAULTS)
    n_subjects = len(set(config["split"]["train_subjects"])
                     | set(config["split"]["test_subjects"]))
    config["repeated_splits"]["n_splits"] = n_subjects + 1

    with pytest.raises(ValueError, match="n_splits"):
        validate_config(config)

def test_range_must_be_ordered():
    config = deepcopy(DEFAULTS)
    config["shift"]["amplitude_range"] = [1.3, 0.7]

    with pytest.raises(ValueError, match="low"):
        validate_config(config)

def test_deep_merge_is_recursive_and_does_not_mutate_inputs():
    base = {"a": {"b": 1, "c": 2}, "keep": 3}
    override = {"a": {"b": 10}}

    merged = _deep_merge(base, override)

    assert merged == {"a": {"b": 10, "c": 2}, "keep": 3}
    assert base == {"a": {"b": 1, "c": 2}, "keep": 3}
    assert override == {"a": {"b": 10}}

def test_missing_config_raises_file_not_found(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_config(tmp_path / "missing.json")

def test_resolve_path_uses_project_root_for_relative_paths():
    resolved = resolve_path("models/model.joblib")

    assert resolved == (ROOT / "models" / "model.joblib").resolve()

def test_resolve_path_keeps_absolute_paths():
    absolute = Path("C:/tmp/model.joblib")

    assert resolve_path(absolute) == absolute