"""Бутстрэп-оценка устойчивости классификатора с ресемплированием по субъектам.

Схема (по ТЗ):

1. Субъекты делятся на train/test один раз и фиксированно (по умолчанию 70/30).
2. Для каждой из ``n_bootstrap`` итераций train-субъекты ресемплируются с
   возвращением, модель обучается на окнах этих субъектов и оценивается на
   неизменном test-наборе (субъекты, не попавшие в train).
3. Возвращается DataFrame с метриками (accuracy, macro-F1) по итерациям.

Важно: последовательность бутстрэп-ресемплирований детерминирована seed'ом,
поэтому для одной и той же выборки разные модели получают *одинаковые* наборы
train-субъектов -- это нужно для попарного сравнения (Wilcoxon signed-rank).
"""

from __future__ import annotations

from typing import Callable

import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, f1_score

ModelFactory = Callable[[], object]


def _split_subjects(
    subject_ids: np.ndarray, test_frac: float, rng: np.random.Generator
) -> tuple[np.ndarray, np.ndarray]:
    """Делит уникальные id субъектов на train/test."""
    unique = np.unique(subject_ids)
    shuffled = rng.permutation(unique)
    n_test = max(1, int(round(len(unique) * test_frac)))
    test_subjects = shuffled[:n_test]
    train_subjects = shuffled[n_test:]
    return train_subjects, test_subjects


def bootstrap_evaluation(
    model_factory: ModelFactory,
    X: np.ndarray,
    y: np.ndarray,
    subject_ids: np.ndarray,
    n_bootstrap: int = 30,
    test_frac: float = 0.3,
    seed: int = 42,
    verbose: bool = True,
) -> pd.DataFrame:
    """Бутстрэп-оценка метрик модели по субъектам.

    Parameters
    ----------
    model_factory : Callable[[], object]
        Фабрика моделей без аргументов: каждый вызов возвращает новую модель с
        интерфейсом ``fit(X, y)`` / ``predict(X)`` и атрибутом ``name``.
    X : np.ndarray
        Окна формы ``(n, window_len, 3)``.
    y : np.ndarray
        Метки классов формы ``(n,)``.
    subject_ids : np.ndarray
        Id субъектов формы ``(n,)``.
    n_bootstrap : int
        Число бутстрэп-итераций.
    test_frac : float
        Доля субъектов, откладываемых в фиксированный test.
    seed : int
        Seed для разбиения субъектов и ресемплирования.
    verbose : bool
        Печатать ли прогресс по итерациям.

    Returns
    -------
    pd.DataFrame
        Колонки: ``bootstrap_id, model_type, accuracy, f1``.
    """
    X = np.asarray(X)
    y = np.asarray(y)
    subject_ids = np.asarray(subject_ids)

    rng = np.random.default_rng(seed)
    train_subjects, test_subjects = _split_subjects(subject_ids, test_frac, rng)

    test_mask = np.isin(subject_ids, test_subjects)
    train_mask = np.isin(subject_ids, train_subjects)
    X_test, y_test = X[test_mask], y[test_mask]

    if verbose:
        print(
            f"[bootstrap] train-субъектов: {len(train_subjects)}, "
            f"test-субъектов: {len(test_subjects)}, "
            f"test-окон: {len(y_test)}, итераций: {n_bootstrap}"
        )

    # Индексы окон каждого train-субъекта (для быстрого ресемплирования)
    train_idx_by_subject = {
        s: np.where(subject_ids == s)[0] for s in train_subjects
    }

    records: list[dict[str, object]] = []
    model_type = getattr(model_factory(), "name", "model")

    for b in range(n_bootstrap):
        # Ресемплирование train-субъектов с возвращением
        sampled = rng.choice(train_subjects, size=len(train_subjects), replace=True)
        idx = np.concatenate([train_idx_by_subject[s] for s in sampled])
        # Дубли внутри выбранных окон допустимы и являются частью бутстрэпа

        model = model_factory()
        model.fit(X[idx], y[idx])  # type: ignore[attr-defined]
        y_pred = model.predict(X_test)  # type: ignore[attr-defined]

        acc = float(accuracy_score(y_test, y_pred))
        f1 = float(f1_score(y_test, y_pred, average="macro"))
        records.append(
            {"bootstrap_id": b, "model_type": model_type, "accuracy": acc, "f1": f1}
        )
        if verbose:
            print(f"[bootstrap] {model_type}: итерация {b + 1}/{n_bootstrap} -> acc={acc:.4f}, f1={f1:.4f}")

    return pd.DataFrame.from_records(
        records, columns=["bootstrap_id", "model_type", "accuracy", "f1"]
    )
