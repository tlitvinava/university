"""Единая точка доступа к данным для эксперимента.

Основной пайплайн (``experiment.py``) получает данные только через функции этого
модуля. На текущем этапе используются синтетические данные
(:func:`load_synthetic`); реальные данные (UCI HAR / MotionSense) будут
подключены на следующем этапе через :func:`load_real_data` без изменения
основного кода -- формат возврата ``(X, y, subject_ids)`` зафиксирован.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np

from .generator import SyntheticAccelerometerGenerator


def load_real_data(
    data_dir: str | Path | None = None,
    duration_sec: float = 2.56,
    fs: int = 50,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Загружает реальные данные акселерометра (следующий этап проекта).

    Сигнатура и формат возврата зафиксированы, чтобы ``experiment.py`` не менялся
    при подключении реальных датасетов (UCI HAR / MotionSense).

    Parameters
    ----------
    data_dir : str or Path or None
        Каталог с реальными данными (сейчас -- ``data/``, пуст).
    duration_sec : float
        Длительность окна, с.
    fs : int
        Целевая частота дискретизации, Гц.

    Returns
    -------
    tuple[np.ndarray, np.ndarray, np.ndarray]
        ``X (n, window_len, 3)``, ``y (n,)``, ``subject_ids (n,)``.

    Raises
    ------
    NotImplementedError
        Всегда на данном этапе.
    """
    raise NotImplementedError("Реальные данные будут подключены на следующем этапе")


def load_synthetic(
    params: dict[str, Any] | None = None,
    params_path: str | Path | None = None,
    n_per_class: int = 500,
    duration_sec: float = 2.56,
    n_subjects: int | None = None,
    seed: int | None = 42,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Генерирует синтетический датасет через :class:`SyntheticAccelerometerGenerator`.

    Parameters
    ----------
    params : dict or None
        Словарь параметров генератора. Если None -- берётся из ``params_path``
        или из конфига по умолчанию.
    params_path : str or Path or None
        Путь к JSON с параметрами (например ``configs/generator_params.json``).
    n_per_class : int
        Число окон на класс.
    duration_sec : float
        Длительность окна, с.
    n_subjects : int or None
        Переопределяет число субъектов из конфига.
    seed : int or None
        Seed генератора.

    Returns
    -------
    tuple[np.ndarray, np.ndarray, np.ndarray]
        ``X (n, window_len, 3)``, ``y (n,)``, ``subject_ids (n,)``.
    """
    if params is None:
        if params_path is None:
            from .generator import DEFAULT_PARAMS_PATH

            params_path = DEFAULT_PARAMS_PATH
        with Path(params_path).open("r", encoding="utf-8") as f:
            params = json.load(f)

    if n_subjects is not None:
        params = {**params, "n_subjects": n_subjects}

    generator = SyntheticAccelerometerGenerator(params=params, seed=seed)
    return generator.generate_dataset(n_per_class=n_per_class, duration_sec=duration_sec)
