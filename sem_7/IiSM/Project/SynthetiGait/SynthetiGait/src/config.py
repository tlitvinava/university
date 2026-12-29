"""
Единый конфиг эксперимента: загрузка, значения по умолчанию и валидация.

Конфиг хранится в ``configs/experiment.json`` и управляет разбиением,
сидами, генерацией синтетики, bootstrap и повторными разбиениями.
Скрипты читают его через: func:`load_config`, поэтому параметры не нужно
дублировать в коде.
"""
from copy import deepcopy
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PATH = ROOT / "configs" / "experiment.json"

KNOWN_STEPS = (
    "download",
    "explore",
    "calibrate",
    "validate",
    "generate",
    "baseline",
    "experiment",
    "bootstrap",
    "repeated_splits",
    "figures",
    "train_model",
    "notebook",
)

DEFAULTS = {
    "dataset": "motionsense",
    "seed": 0,
    "model_seed": 42,
    "split": {
        "train_subjects": list(range(1, 17)),
        "test_subjects": list(range(17, 25)),
    },
    "synthetic": {
        "n_per_class": None,
        "dataset_seed": 42,
        "validation_n_per_class": 600,
        "validation_seed": 0,
    },
    "experiment": {
        "seeds": [0, 1, 2],
    },
    "shift": {
        "amplitude_range": [0.7, 1.3],
        "stretch_range": [0.9, 1.1],
    },
    "bootstrap": {
        "n_boot": 2000,
        "n_shift": 5,
        "alpha": 0.05,
        "noise_mode": "relative",
        "noise_scale": 0.2,
        "noise_sensitivity_scales": [0.1, 0.2, 0.3],
    },
    "repeated_splits": {
        "n_splits": 6,
        "n_shift": 5,
        "noise_mode": "relative",
        "noise_scale": 0.2,
    },
    "model": {
        "augment": False,
        "output": "models/motionsense_rf.joblib",
    },
    "run_all": {
        "steps": list(KNOWN_STEPS),
        "continue_on_error": False,
    },
}

def _deep_merge(base: dict, override: dict) -> dict:
    """Рекурсивно накладывает override на base, не меняя исходные словари."""
    result = deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = deepcopy(value)
    return result

def _check_int_list(value, name: str) -> None:
    """Проверяет, что значение — непустой список целых чисел."""
    if not isinstance(value, list) or not value:
        raise ValueError(f"{name}: ожидался непустой список")
    if not all(isinstance(item, int) for item in value):
        raise ValueError(f"{name}: все элементы должны быть целыми числами")

def _check_range(value, name: str) -> None:
    """Проверяет пару [low, high] с low <= high."""
    if not isinstance(value, list) or len(value) != 2:
        raise ValueError(f"{name}: ожидался список [low, high]")
    low, high = value
    if not (isinstance(low, (int, float)) and isinstance(high, (int, float))):
        raise ValueError(f"{name}: границы должны быть числами")
    if low > high:
        raise ValueError(f"{name}: low не может быть больше high")

def validate_config(config: dict) -> None:
    """Проверяет обязательные поля и их согласованность."""
    train = config["split"]["train_subjects"]
    test = config["split"]["test_subjects"]
    _check_int_list(train, "split.train_subjects")
    _check_int_list(test, "split.test_subjects")
    if set(train) & set(test):
        raise ValueError("split: train и test не должны пересекаться")
    if min(train + test) < 1:
        raise ValueError("split: номера испытуемых должны быть положительными")

    synthetic = config["synthetic"]
    if synthetic["n_per_class"] is not None:
        if not isinstance(synthetic["n_per_class"], int) or synthetic["n_per_class"] <= 0:
            raise ValueError("synthetic.n_per_class: ожидалось положительное целое или null")
    if synthetic["validation_n_per_class"] <= 0:
        raise ValueError("synthetic.validation_n_per_class: ожидалось > 0")

    _check_int_list(config["experiment"]["seeds"], "experiment.seeds")

    _check_range(config["shift"]["amplitude_range"], "shift.amplitude_range")
    _check_range(config["shift"]["stretch_range"], "shift.stretch_range")

    for section in ("bootstrap", "repeated_splits"):
        block = config[section]
        if block["n_shift"] <= 0:
            raise ValueError(f"{section}.n_shift: ожидалось > 0")
        if block["noise_mode"] not in ("relative", "absolute"):
            raise ValueError(f"{section}.noise_mode: relative или absolute")
        if block["noise_scale"] < 0:
            raise ValueError(f"{section}.noise_scale: ожидалось >= 0")

    bootstrap = config["bootstrap"]
    if bootstrap["n_boot"] <= 0:
        raise ValueError("bootstrap.n_boot: ожидалось > 0")
    if not 0 < bootstrap["alpha"] < 1:
        raise ValueError("bootstrap.alpha: ожидалось в интервале (0, 1)")
    if not bootstrap["noise_sensitivity_scales"]:
        raise ValueError("bootstrap.noise_sensitivity_scales: пустой список")
    if any(scale < 0 for scale in bootstrap["noise_sensitivity_scales"]):
        raise ValueError("bootstrap.noise_sensitivity_scales: масштабы должны быть >= 0")

    subjects = len(set(train) | set(test))
    n_splits = config["repeated_splits"]["n_splits"]
    if not 2 <= n_splits <= subjects:
        raise ValueError(
            f"repeated_splits.n_splits: ожидалось 2..{subjects}, получено {n_splits}"
        )

    model = config["model"]
    if not isinstance(model["output"], str) or not model["output"]:
        raise ValueError("model.output: ожидался непустой путь")

    steps = config["run_all"]["steps"]
    if not isinstance(steps, list) or not steps:
        raise ValueError("run_all.steps: ожидался непустой список шагов")
    unknown = [step for step in steps if step not in KNOWN_STEPS]
    if unknown:
        raise ValueError(f"run_all.steps: неизвестные шаги {unknown}")

def load_config(path=None) -> dict:
    """
    Читает конфиг и дополняет его значениями по умолчанию.

    path=None использует ``configs/experiment.json``. Относительный путь
    разрешается от текущего каталога.
    """
    if path is None:
        config_path = DEFAULT_PATH
    else:
        config_path = Path(path)
        if not config_path.is_absolute():
            config_path = (Path.cwd() / config_path).resolve()

    if not config_path.exists():
        raise FileNotFoundError(
            f"Не найден конфиг: {config_path}. "
            "Используйте configs/experiment.json или укажите --config."
        )

    raw = json.loads(config_path.read_text(encoding="utf-8"))
    config = _deep_merge(DEFAULTS, raw)
    validate_config(config)
    return config

def resolve_path(value, root: Path = ROOT) -> Path:
    """Разрешает относительный путь от корня проекта."""
    path = Path(value)
    return path if path.is_absolute() else (root / path).resolve()