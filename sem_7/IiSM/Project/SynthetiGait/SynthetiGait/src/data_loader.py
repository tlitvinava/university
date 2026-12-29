"""
Загрузка реального датасета MotionSense (4 класса, включая бег).

MotionSense собран на iPhone 6s, который лежал в переднем кармане брюк.
Частота дискретизации — 50 Гц, длина окна — 128 отсчётов (2.56 с).
Используются шесть исходных активностей:

* walking -> walking;
* jogging -> running;
* sitting, standing -> sitting;
* upstairs, downstairs -> stairs.

Для классификации берётся ``userAcceleration`` — ускорение без гравитации,
поэтому сигнал, как и в UCI HAR, близок к нулю в покое. Разбиение идёт
по номерам испытуемых: тест — люди, которых модель не видела.
"""
from pathlib import Path
import numpy as np
import pandas as pd

FS = 50
WINDOW = 128
ROOT = (
    Path(__file__).resolve().parent.parent
    / "data" / "raw" / "MotionSense" / "A_DeviceMotion_data"
)

LABELS = ["walking", "running", "sitting", "stairs"]

FOLDER_MAP = {
    "wlk": "walking",
    "jog": "running",
    "sit": "sitting",
    "std": "sitting",
    "ups": "stairs",
    "dws": "stairs",
}

USER_ACC = (
    "userAcceleration.x",
    "userAcceleration.y",
    "userAcceleration.z",
)

TRAIN_SUBJECTS = tuple(range(1, 17))
TEST_SUBJECTS = tuple(range(17, 25))

def _read_signal(path: Path, to_ms2: bool = False) -> np.ndarray:
    """Читает один CSV и возвращает (N, 3) ускорения без гравитации."""
    frame = pd.read_csv(path)
    missing = [column for column in USER_ACC if column not in frame.columns]
    if missing:
        raise ValueError(f"В {path} нет колонок {missing}")

    signal = frame.loc[:, USER_ACC].to_numpy(dtype=float)
    if to_ms2:
        signal *= 9.81
    return signal

def _window_signal(signal: np.ndarray, window: int = WINDOW,
                   stride: int = WINDOW) -> np.ndarray:
    """Нарезает сигнал (N, 3) на окна (n, window, 3)."""
    if len(signal) < window:
        return np.empty((0, window, 3), dtype=np.float32)
    starts = np.arange(0, len(signal) - window + 1, stride)
    return np.stack(
        [signal[start:start + window] for start in starts]
    ).astype(np.float32)

def load_motionsense(subjects=None, root: Path = ROOT,
                     window: int = WINDOW, stride: int = WINDOW,
                     to_ms2: bool = False
                     ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Загружает окна MotionSense.

    subjects: какие номера испытуемых брать (None — все).
    Возвращает X (n, 128, 3), y (n,) строковых меток и subject (n,).
    """
    root = Path(root)
    if not root.is_dir():
        raise FileNotFoundError(
            f"Не найден каталог MotionSense: {root}. "
            "Сначала запустите python scripts/download_data.py"
        )

    subject_filter = set(subjects) if subjects is not None else None
    xs, ys, subjects_out = [], [], []

    for folder in sorted(root.iterdir()):
        if not folder.is_dir():
            continue
        label = FOLDER_MAP.get(folder.name.split("_")[0])
        if label is None:
            continue

        for csv_path in sorted(folder.glob("sub_*.csv")):
            try:
                subject = int(csv_path.stem.split("_")[1])
            except (IndexError, ValueError) as exc:
                raise ValueError(
                    f"Не удалось определить испытуемого из {csv_path}"
                ) from exc
            if subject_filter is not None and subject not in subject_filter:
                continue

            windows = _window_signal(
                _read_signal(csv_path, to_ms2=to_ms2),
                window=window,
                stride=stride,
            )
            if len(windows) == 0:
                continue
            xs.append(windows)
            ys.append(np.full(len(windows), label))
            subjects_out.append(np.full(len(windows), subject, dtype=int))

    if not xs:
        raise ValueError(
            f"В {root} не найдено окон MotionSense. "
            "Проверьте структуру каталога или список испытуемых."
        )

    return (
        np.concatenate(xs, axis=0),
        np.concatenate(ys),
        np.concatenate(subjects_out),
    )

def load_motionsense_split(root: Path = ROOT,
                           train_subjects=TRAIN_SUBJECTS,
                           test_subjects=TEST_SUBJECTS,
                           **kwargs
                           ) -> tuple[np.ndarray, np.ndarray,
                                      np.ndarray, np.ndarray]:
    """
    Возвращает X_train, y_train, X_test, y_test.
    По умолчанию train — испытуемые 1–16, test — 17–24.
    """
    X_tr, y_tr, _ = load_motionsense(
        subjects=train_subjects, root=root, **kwargs
    )
    X_te, y_te, _ = load_motionsense(
        subjects=test_subjects, root=root, **kwargs
    )
    return X_tr, y_tr, X_te, y_te