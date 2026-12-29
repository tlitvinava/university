"""
Классификатор активности по признакам окна.
RandomForest — быстрый, устойчивый, не требует масштабирования.
"""
from pathlib import Path
import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    classification_report,
    precision_recall_fscore_support,
)

def build_model(random_state: int = 42) -> RandomForestClassifier:
    """Создаёт необученный классификатор."""
    return RandomForestClassifier(
        n_estimators=200,
        max_depth=None,
        n_jobs=-1,
        random_state=random_state,
    )

def evaluate_predictions(y_true, y_pred) -> dict:
    """
    Считает основные метрики и F1 по каждому классу.

    Возвращает словарь, готовый к сохранению в JSON:
    accuracy, balanced_accuracy, macro-F1, а также precision/recall/F1
    и support по каждому классу.
    """
    labels = sorted(np.unique(y_true))
    precision, recall, f1, support = precision_recall_fscore_support(
        y_true, y_pred, labels=labels, zero_division=0
    )
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "balanced_accuracy": float(balanced_accuracy_score(y_true, y_pred)),
        "f1_macro": float(np.mean(f1)),
        "precision_per_class": {
            str(label): float(value) for label, value in zip(labels, precision)
        },
        "recall_per_class": {
            str(label): float(value) for label, value in zip(labels, recall)
        },
        "f1_per_class": {
            str(label): float(value) for label, value in zip(labels, f1)
        },
        "support": {
            str(label): int(value) for label, value in zip(labels, support)
        },
    }

def train_and_evaluate(X_tr, y_tr, X_te, y_te, verbose: bool = True,
                       random_state: int = 42):
    """Обучает и возвращает (model, метрики-словарь)."""
    model = build_model(random_state=random_state)
    model.fit(X_tr, y_tr)
    y_pred = model.predict(X_te)
    metrics = evaluate_predictions(y_te, y_pred)
    if verbose:
        print(classification_report(y_te, y_pred))
        print(metrics)
    return model, metrics

def save_model(model, path, metadata: dict | None = None) -> Path:
    """
    Сохраняет обученную модель и её метаданные в один ``.joblib``.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"model": model, "metadata": metadata or {}}, path)
    return path

def load_model(path):
    """Загружает модель и метаданные; возвращает ``(model, metadata)``."""
    payload = joblib.load(Path(path))
    if not isinstance(payload, dict) or "model" not in payload:
        raise ValueError(
            f"{path} не похож на модель проекта: ожидался словарь с ключом 'model'"
        )
    return payload["model"], payload.get("metadata", {})