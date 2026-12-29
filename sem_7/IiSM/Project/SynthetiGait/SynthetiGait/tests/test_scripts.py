"""Проверки оркестратора и вспомогательных функций скриптов."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"

def load_script(name: str):
    """Импортирует скрипт из каталога scripts по имени файла."""
    path = SCRIPTS / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"script_{name}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def test_baseline_step_points_to_an_existing_script():
    module = load_script("run_all")

    command = module.build_command(
        "baseline", ROOT / "configs" / "experiment.json"
    )

    script = Path(command[1])
    assert script.name == "run_baseline.py"
    assert script.exists()

def test_experiment_loads_data_and_trains_baseline_once(monkeypatch):
    import numpy as np

    module = load_script("run_experiment")
    config = {"experiment": {"seeds": [0, 1, 2]}, "model_seed": 42}
    calls = {"load": 0, "baseline": 0, "seeds": []}

    def fake_load_features(_config):
        calls["load"] += 1
        return {
            "F_tr": np.zeros((10, 4)),
            "F_te": np.zeros((5, 4)),
            "y_tr": np.zeros(10),
            "y_te": np.zeros(5),
            "n_per_class": 5,
        }

    def fake_train_baseline(_data, _model_seed):
        calls["baseline"] += 1
        return {"accuracy": 0.8}

    def fake_run_synthetic_seed(seed, _data, _model_seed):
        calls["seeds"].append(seed)
        return {"accuracy": 0.8 + seed / 100}

    monkeypatch.setattr(module, "load_features", fake_load_features)
    monkeypatch.setattr(module, "train_baseline", fake_train_baseline)
    monkeypatch.setattr(module, "run_synthetic_seed", fake_run_synthetic_seed)

    runs = module.run(config)

    assert calls == {"load": 1, "baseline": 1, "seeds": [0, 1, 2]}
    assert [run["seed"] for run in runs] == [0, 1, 2]
    assert all(run["baseline"] == {"accuracy": 0.8} for run in runs)
    assert runs[0]["synthetic_per_class"] == 5

def test_source_split_is_built_from_config_subject_lists():
    module = load_script("generate_synthetic")

    assert module.build_source_split([1, 2, 3, 4], [17, 18]) == (
        "subjects 1-4 train, 17-18 test"
    )
    assert module.build_source_split([1, 2, 4], [17, 19]) == (
        "subjects 1,2,4 train, 17,19 test"
    )

def test_synthetic_metadata_contains_exact_subject_lists():
    module = load_script("generate_synthetic")
    config = {
        "split": {
            "train_subjects": [1, 2, 3],
            "test_subjects": [7, 9],
        },
    }

    metadata = module.build_metadata(
        config, n_per_class=2, seed=0, npz_name="x.npz", calibration=None
    )

    assert metadata["source_split"] == "subjects 1-3 train, 7,9 test"
    assert metadata["train_subjects"] == [1, 2, 3]
    assert metadata["test_subjects"] == [7, 9]