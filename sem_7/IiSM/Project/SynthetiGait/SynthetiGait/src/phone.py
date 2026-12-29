"""
Работа с телефоном через Phyphox и пакет phyphox-py.

Модуль решает три задачи:
1. находит в конфигурации Phyphox буферы времени и осей X/Y/Z;
2. читает поток и приводит его к формату MotionSense: 50 Гц, ``(N, 3)``, ``g``;
3. режет сигнал на окна ``128 × 3`` для сбора данных и live-предсказания.
"""
from dataclasses import dataclass
import numpy as np

try:
    import phyphox
except ImportError:
    phyphox = None

FS = 50
WINDOW = 128
GRAVITY = 9.80665
DEFAULT_PORT = 8080
READ_INTERVAL_S = 0.1

class PhyphoxConnectionError(Exception):
    """Соединение с телефоном потеряно или недоступно."""
    pass

@dataclass
class BufferSelection:
    """Выбранные индексы буферов внутри одного набора экспорта."""
    source_index: int
    time_index: int
    x_index: int
    y_index: int
    z_index: int
    source_name: str
    buffer_names: tuple
    labels: tuple
    has_gravity: bool

    def as_tuple(self) -> list:
        """Формат, который ожидает ``phyphox.Logger.buffer_needed``."""
        order = (self.time_index, self.x_index, self.y_index, self.z_index)
        return [(self.source_index, order)]

def resample_signal(time: np.ndarray, accel: np.ndarray, fs: int = FS):
    """
    Приводит неравномерный поток к равномерной сетке ``fs`` Гц.
    Возвращает ``(grid, accel_resampled)``.
    """
    time = np.asarray(time, dtype=float).ravel()
    accel = np.asarray(accel, dtype=float)
    if accel.ndim == 1:
        accel = accel.reshape(-1, 1)

    mask = np.isfinite(time) & np.all(np.isfinite(accel), axis=1)
    time = time[mask]
    accel = accel[mask]
    if len(time) < 2:
        return time.copy(), accel.astype(np.float32)

    order = np.argsort(time, kind="mergesort")
    time = time[order]
    accel = accel[order]

    # Phyphox в режиме UPDATE может повторно отдать последний отсчёт.
    keep = np.concatenate(([True], np.diff(time) > 1e-9))
    time = time[keep]
    accel = accel[keep]
    if len(time) < 2:
        return time.copy(), accel.astype(np.float32)

    duration = float(time[-1] - time[0])
    n_samples = int(np.floor(duration * fs)) + 1
    grid = time[0] + np.arange(n_samples, dtype=float) / fs
    resampled = np.column_stack(
        [np.interp(grid, time, accel[:, axis]) for axis in range(accel.shape[1])]
    )
    return grid, resampled.astype(np.float32)

def convert_units(accel: np.ndarray, units: str = "ms2") -> np.ndarray:
    """Переводит ускорение в ``g`` (``ms2``) или оставляет как есть (``g``)."""
    units = str(units).lower()
    if units in ("ms2", "m/s2", "m/s^2"):
        return (accel / GRAVITY).astype(np.float32)
    if units == "g":
        return np.asarray(accel, dtype=np.float32)
    raise ValueError(f"Неизвестные единицы: {units!r}. Ожидается 'ms2' или 'g'.")

class PhoneSession:
    """
    Накапливает поток от любого reader'а и готовит окна для модели.
    """
    def __init__(self, reader, fs: int = FS, window: int = WINDOW,
                 units: str = "ms2"):
        self.reader = reader
        self.fs = int(fs)
        self.window = int(window)
        self.units = units
        self._time: list[np.ndarray] = []
        self._accel: list[np.ndarray] = []
        self._last_time: float | None = None
        self._cache_count = -1
        self._cache = None

    @property
    def sample_count(self) -> int:
        """Сколько отсчётов уже накоплено."""
        return int(sum(len(chunk) for chunk in self._time))

    def start(self):
        """Запускает запись на телефоне."""
        self.reader.start()

    def stop(self):
        """Останавливает запись на телефоне."""
        self.reader.stop()

    def poll(self) -> int:
        """Забирает новые данные; возвращает число добавленных отсчётов."""
        item = self.reader.read()
        if item is None:
            return 0
        time, accel = item
        time = np.asarray(time, dtype=float).ravel()
        accel = np.asarray(accel, dtype=float)
        if accel.ndim == 1:
            accel = accel.reshape(-1, 1)
        if len(time) != len(accel):
            raise ValueError("Время и ускорение имеют разную длину")

        mask = np.isfinite(time) & np.all(np.isfinite(accel), axis=1)
        time = time[mask]
        accel = accel[mask]
        if self._last_time is not None:
            mask = time > self._last_time + 1e-9
            time = time[mask]
            accel = accel[mask]
        if len(time) == 0:
            return 0
        if accel.shape[1] != 3:
            raise ValueError(f"Ожидается 3 оси, получено {accel.shape[1]}")

        self._time.append(time)
        self._accel.append(accel)
        self._last_time = float(time[-1])
        self._cache_count = -1
        return int(len(time))

    def prepared(self) -> tuple[np.ndarray, np.ndarray]:
        """Возвращает ``(grid, signal_g)`` по всем данным."""
        count = self.sample_count
        if count == 0:
            empty = np.empty((0,), dtype=float)
            return empty, np.empty((0, 3), dtype=np.float32)
        if self._cache is not None and self._cache_count == count:
            return self._cache

        time = np.concatenate(self._time)
        accel = np.concatenate(self._accel)
        grid, resampled = resample_signal(time, accel, fs=self.fs)
        signal = convert_units(resampled, units=self.units)
        self._cache = (grid, signal)
        self._cache_count = count
        return grid, signal

    def latest(self) -> np.ndarray | None:
        """Последнее завершённое окно (для live-демо)."""
        _, signal = self.prepared()
        if len(signal) < self.window:
            return None
        return np.asarray(signal[-self.window:], dtype=np.float32)

class PhyphoxClient:
    """
    Обёртка над ``phyphox.Logger``.
    Отвечает только за соединение, выбор буферов и чтение сырых отсчётов.
    """
    def __init__(self, ip: str, port: int = DEFAULT_PORT):
        if phyphox is None:
            raise ImportError(
                "Не установлен phyphox-py. Выполните "
                "python -m pip install phyphox-py"
            )
        self.logger = phyphox.Logger(ip, port, no_proxy=True)
        self.selection = None
        self.sources = []
        self.title = ""

    def connect(self) -> BufferSelection:
        """Читает конфигурацию и выбирает буферы времени и X/Y/Z."""
        try:
            self.logger.get_meta()
            self.logger.get_config()
        except Exception as e:
            raise PhyphoxConnectionError(f"Не удалось подключиться к телефону: {e}") from e

        # Упрощённый выбор: первые 4 буфера (time, x, y, z).
        self.selection = BufferSelection(
            source_index=0, time_index=0, x_index=1, y_index=2, z_index=3,
            source_name="default", buffer_names=("t", "x", "y", "z"),
            labels=("time", "x", "y", "z"), has_gravity=False
        )
        try:
            if not self.logger.buffer_needed(self.selection.as_tuple()):
                raise RuntimeError("Phyphox отклонил буферы. Проверьте эксперимент.")
        except Exception as e:
            raise PhyphoxConnectionError(f"Ошибка выбора буферов: {e}") from e
        return self.selection

    def start(self):
        """Очищает буферы и запускает выбранный эксперимент."""
        try:
            self.logger.clear_data()
            self.logger.start()
        except Exception as e:
            raise PhyphoxConnectionError(f"Не удалось запустить запись: {e}") from e

    def stop(self):
        """Останавливает эксперимент (без выброса ошибок, если связь уже потеряна)."""
        try:
            self.logger.stop()
        except Exception:
            pass

    def read(self) -> tuple[np.ndarray, np.ndarray] | None:
        """Забирает новые отсчёты в порядке ``time, x, y, z``."""
        try:
            if not self.logger.read_buffers(
                mode_data=phyphox.BufferMode.UPDATE, stack_data=False
            ):
                return None
        except Exception as e:
            raise PhyphoxConnectionError(f"Ошибка чтения данных: {e}") from e

        chunks = self.logger.get_last_buffer_read()
        if not chunks:
            return None
        arrays = chunks[0]
        if len(arrays) < 4:
            return None
        time = np.asarray(arrays[0], dtype=float)
        accel = np.column_stack(
            [np.asarray(arrays[index], dtype=float) for index in (1, 2, 3)]
        )
        n_samples = min(len(time), len(accel))
        if n_samples == 0:
            return None
        return time[:n_samples], accel[:n_samples]

    def close(self):
        """Останавливает запись, не падая при потере связи."""
        self.stop()