"""Классификаторы активности с единым интерфейсом ``fit(X, y)`` / ``predict(X)``.

Реализованы две модели:

* :class:`BaselineModel` -- RandomForest на статистических признаках
  (mean, std, min, max, energy, zero-crossing rate по каждой оси);
* :class:`DeepModel` -- 1D-CNN + LSTM (PyTorch): две свёртки с BatchNorm и
  MaxPool, затем LSTM, Dropout и линейный слой.

Обе модели принимают на вход сырые окна формы ``(n, window_len, 3)`` и работают
через фабрику :func:`get_model`, поэтому ``bootstrap.py`` не зависит от конкретного
класса модели.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import joblib
import numpy as np

try:  # scikit-learn обязателен для baseline
    from sklearn.ensemble import RandomForestClassifier

    _HAS_SKLEARN = True
except ImportError:  # pragma: no cover
    _HAS_SKLEARN = False

try:  # torch нужен только для DeepModel
    import torch
    import torch.nn as nn

    _HAS_TORCH = True
except ImportError:  # pragma: no cover
    _HAS_TORCH = False

N_CLASSES = 4


# ----------------------------------------------------------------------
# Признаки для baseline
# ----------------------------------------------------------------------
def compute_statistical_features(X: np.ndarray) -> np.ndarray:
    """Считает статистические признаки по каждой оси окна.

    Признаки: mean, std, min, max, energy (сумма квадратов), zero-crossing rate.

    Parameters
    ----------
    X : np.ndarray
        Окна формы ``(n, window_len, 3)``.

    Returns
    -------
    np.ndarray
        Матрица признаков формы ``(n, 18)`` (6 признаков * 3 оси).
    """
    X = np.asarray(X, dtype=np.float64)
    mean = X.mean(axis=1)              # (n, 3)
    std = X.std(axis=1)               # (n, 3)
    vmin = X.min(axis=1)              # (n, 3)
    vmax = X.max(axis=1)              # (n, 3)
    energy = np.sum(X ** 2, axis=1)   # (n, 3)

    # Zero-crossing rate: доля смен знака относительно среднего по оси
    centered = X - mean[:, None, :]
    sign = np.sign(centered)
    sign[sign == 0] = 1.0
    zcr = np.mean(np.abs(np.diff(sign, axis=1)) > 0, axis=1)  # (n, 3)

    feats = np.concatenate([mean, std, vmin, vmax, energy, zcr], axis=1)  # (n, 18)
    return feats


# ----------------------------------------------------------------------
# Baseline: RandomForest на статистических признаках
# ----------------------------------------------------------------------
class BaselineModel:
    """RandomForest на статистических признаках окна.

    Parameters
    ----------
    n_estimators : int
        Число деревьев.
    random_state : int
        Seed для воспроизводимости.
    """

    name: str = "baseline"

    def __init__(self, n_estimators: int = 200, random_state: int = 42) -> None:
        if not _HAS_SKLEARN:
            raise ImportError("scikit-learn не установлен: pip install scikit-learn")
        self.model = RandomForestClassifier(
            n_estimators=n_estimators,
            random_state=random_state,
            n_jobs=-1,
            class_weight="balanced",
        )

    def fit(self, X: np.ndarray, y: np.ndarray) -> "BaselineModel":
        """Обучает классификатор на окнах ``(n, window_len, 3)``."""
        self.model.fit(compute_statistical_features(X), y)
        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        """Возвращает предсказанные метки классов формы ``(n,)``."""
        return self.model.predict(compute_statistical_features(X))

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        """Возвращает вероятности классов формы ``(n, 4)``."""
        return self.model.predict_proba(compute_statistical_features(X))

    def save(self, path: str | Path) -> None:
        """Сохраняет обученную модель на диск через joblib."""
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump({"name": self.name, "model": self.model}, p)

    @classmethod
    def load(cls, path: str | Path) -> "BaselineModel":
        """Загружает модель, сохранённую :meth:`save`."""
        payload = joblib.load(path)
        obj = cls()
        obj.model = payload["model"]
        return obj


# ----------------------------------------------------------------------
# Deep: 1D-CNN + LSTM (PyTorch)
# ----------------------------------------------------------------------
if _HAS_TORCH:

    class _CNN_LSTM(nn.Module):
        """Архитектура 1D-CNN + LSTM по ТЗ."""

        def __init__(self, n_classes: int = N_CLASSES, dropout: float = 0.3) -> None:
            super().__init__()
            self.conv1 = nn.Conv1d(3, 64, kernel_size=5, padding="same")
            self.bn1 = nn.BatchNorm1d(64)
            self.pool1 = nn.MaxPool1d(2)
            self.conv2 = nn.Conv1d(64, 128, kernel_size=5, padding="same")
            self.bn2 = nn.BatchNorm1d(128)
            self.pool2 = nn.MaxPool1d(2)
            self.lstm = nn.LSTM(input_size=128, hidden_size=128, batch_first=True)
            self.dropout = nn.Dropout(dropout)
            self.fc = nn.Linear(128, n_classes)

        def forward(self, x: "torch.Tensor") -> "torch.Tensor":
            # x: (batch, window_len, 3) -> (batch, 3, window_len)
            x = x.transpose(1, 2)
            x = torch.relu(self.bn1(self.conv1(x)))
            x = self.pool1(x)
            x = torch.relu(self.bn2(self.conv2(x)))
            x = self.pool2(x)
            # (batch, channels, time) -> (batch, time, channels) для LSTM
            x = x.transpose(1, 2)
            out, _ = self.lstm(x)
            last = out[:, -1, :]  # последнее состояние по времени
            return self.fc(self.dropout(last))


class DeepModel:
    """1D-CNN + LSTM классификатор с интерфейсом ``fit`` / ``predict``.

    Внутри используется early stopping по ``val_loss`` (patience) и разбиение
    обучающей выборки на train/val.

    Parameters
    ----------
    epochs : int
        Максимальное число эпох.
    batch_size : int
        Размер батча.
    lr : float
        Learning rate для Adam.
    patience : int
        Терпение early stopping по val_loss.
    val_frac : float
        Доля обучающих окон, откладываемая на валидацию.
    random_state : int
        Seed для воспроизводимости.
    """

    name: str = "deep"

    def __init__(
        self,
        epochs: int = 100,
        batch_size: int = 64,
        lr: float = 1e-3,
        patience: int = 10,
        val_frac: float = 0.15,
        random_state: int = 42,
        device: str | None = None,
    ) -> None:
        if not _HAS_TORCH:
            raise ImportError("torch не установлен: pip install torch")
        self.epochs = epochs
        self.batch_size = batch_size
        self.lr = lr
        self.patience = patience
        self.val_frac = val_frac
        self.random_state = random_state
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.net: "_CNN_LSTM | None" = None
        self._norm: tuple["torch.Tensor", "torch.Tensor"] | None = None

    def fit(self, X: np.ndarray, y: np.ndarray) -> "DeepModel":
        """Обучает сеть с early stopping по val_loss."""
        torch.manual_seed(self.random_state)
        np.random.seed(self.random_state)

        X = np.asarray(X, dtype=np.float32)
        y = np.asarray(y, dtype=np.int64)

        # Разбиение на train/val
        n = len(X)
        idx = np.random.permutation(n)
        n_val = max(1, int(n * self.val_frac))
        val_idx, train_idx = idx[:n_val], idx[n_val:]

        X_train = torch.as_tensor(X[train_idx], device=self.device)
        y_train = torch.as_tensor(y[train_idx], device=self.device)
        X_val = torch.as_tensor(X[val_idx], device=self.device)
        y_val = torch.as_tensor(y[val_idx], device=self.device)

        # Нормализация по каналам (устойчивость обучения)
        mean = X_train.mean(dim=(0, 1), keepdim=True)
        std = X_train.std(dim=(0, 1), keepdim=True).clamp_min(1e-6)
        X_train = (X_train - mean) / std
        X_val = (X_val - mean) / std
        self._norm = (mean.cpu(), std.cpu())

        self.net = _CNN_LSTM(n_classes=N_CLASSES).to(self.device)
        optimizer = torch.optim.Adam(self.net.parameters(), lr=self.lr)
        criterion = nn.CrossEntropyLoss()

        train_ds = torch.utils.data.TensorDataset(X_train, y_train)
        train_loader = torch.utils.data.DataLoader(
            train_ds, batch_size=self.batch_size, shuffle=True
        )

        best_val = float("inf")
        best_state: dict[str, Any] | None = None
        epochs_no_improve = 0

        for _ in range(self.epochs):
            self.net.train()
            for xb, yb in train_loader:
                optimizer.zero_grad()
                loss = criterion(self.net(xb), yb)
                loss.backward()
                optimizer.step()

            self.net.eval()
            with torch.no_grad():
                val_loss = criterion(self.net(X_val), y_val).item()

            if val_loss < best_val - 1e-5:
                best_val = val_loss
                best_state = {k: v.detach().clone() for k, v in self.net.state_dict().items()}
                epochs_no_improve = 0
            else:
                epochs_no_improve += 1
                if epochs_no_improve >= self.patience:
                    break

        if best_state is not None:
            self.net.load_state_dict(best_state)
        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        """Возвращает предсказанные метки классов формы ``(n,)``."""
        probs = self.predict_proba(X)
        return np.argmax(probs, axis=1)

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        """Возвращает вероятности классов формы ``(n, 4)``."""
        assert self.net is not None, "Сначала вызовите fit() или load()"
        assert self._norm is not None, "Нормировка не задана: вызовите fit() или load()"
        X = np.asarray(X, dtype=np.float32)
        mean, std = self._norm
        xt = torch.as_tensor(X, device=self.device)
        xt = (xt - mean.to(self.device)) / std.to(self.device)
        self.net.eval()
        with torch.no_grad():
            logits = self.net(xt)
            probs = torch.softmax(logits, dim=1)
        return probs.cpu().numpy()

    def save(self, path: str | Path) -> None:
        """Сохраняет сеть (state_dict) и нормировку на диск."""
        assert self.net is not None, "Сначала вызовите fit()"
        assert self._norm is not None, "Нормировка не задана"
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        mean, std = self._norm
        torch.save(
            {
                "name": self.name,
                "state_dict": self.net.state_dict(),
                "norm_mean": mean,
                "norm_std": std,
            },
            p,
        )

    @classmethod
    def load(cls, path: str | Path) -> "DeepModel":
        """Загружает сеть, сохранённую :meth:`save`."""
        payload = torch.load(path, map_location="cpu", weights_only=True)
        obj = cls()
        obj.net = _CNN_LSTM(n_classes=N_CLASSES).to(obj.device)
        obj.net.load_state_dict(payload["state_dict"])
        obj.net.eval()
        obj._norm = (payload["norm_mean"].cpu(), payload["norm_std"].cpu())
        return obj


# ----------------------------------------------------------------------
# Фабрика моделей
# ----------------------------------------------------------------------
_REGISTRY = {
    "baseline": BaselineModel,
    "deep": DeepModel,
}


def get_model(name: str, **kwargs: Any):
    """Возвращает новый экземпляр модели по имени.

    Parameters
    ----------
    name : str
        ``"baseline"`` (RandomForest) или ``"deep"`` (CNN+LSTM).
    **kwargs
        Дополнительные аргументы конструктора модели.

    Returns
    -------
    object
        Объект с интерфейсом ``fit(X, y)`` / ``predict(X)`` и атрибутом ``name``.
    """
    if name not in _REGISTRY:
        raise ValueError(f"Неизвестная модель '{name}', доступны: {list(_REGISTRY)}")
    return _REGISTRY[name](**kwargs)


def load_model(path: str | Path):
    """Загружает сохранённую модель, определяя тип по расширению файла.

    Parameters
    ----------
    path : str or Path
        ``*.joblib`` -- baseline (RandomForest), ``*.pt`` / ``*.pth`` -- deep.

    Returns
    -------
    object
        Модель с интерфейсом ``predict(X)`` / ``predict_proba(X)``.
    """
    suffix = Path(path).suffix.lower()
    if suffix == ".joblib":
        return BaselineModel.load(path)
    if suffix in (".pt", ".pth"):
        return DeepModel.load(path)
    raise ValueError(
        f"Неизвестное расширение модели '{suffix}', ожидается .joblib (baseline) или .pt (deep)"
    )
