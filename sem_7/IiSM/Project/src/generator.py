"""Генератор синтетических данных акселерометра на основе сигнальных (ОДУ-подобных) моделей.

Каждое окно сигнала описывается параметрической моделью:

* ``sitting``  -- проекция гравитации + гауссов шум;
* ``walking`` / ``running`` -- гравитация + основная гармоника + вторая гармоника
  (задаёт несинусоидальность реальной походки) + шум;
* ``stairs``   -- гравитация + сумма синуса и пилообразной компоненты
  (асимметричная волна) + шум.

Частота дискретизации 50 Гц (как у смартфонов), окно по умолчанию 2.56 с (128 отсчётов).

Реализовано два уровня вариативности:

1. **Профили субъектов** -- при создании генератора формируется пул из
   ``n_subjects`` профилей, каждый со своими *средними* частотой, амплитудой,
   фазой и уровнем шума. Окна одного субъекта варьируются вокруг его профиля,
   поэтому бутстрэп по субъектам не вырождается в бутстрэп по окнам.
2. **Вариативность окон** -- на каждом окне частота, амплитуды, фазы и шум
   сэмплируются из нормальных распределений с обрезкой снизу (не менее 0.1),
   что даёт естественный разброс походки.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
from scipy.signal import sawtooth

# Порядок классов фиксирован -- соответствует integer-меткам 0..3
CLASS_NAMES: list[str] = ["sitting", "walking", "running", "stairs"]

# Путь к конфигу по умолчанию (configs/generator_params.json)
DEFAULT_PARAMS_PATH: Path = Path(__file__).resolve().parents[1] / "configs" / "generator_params.json"

# Соответствие осей компонентам вектора гравитации
_AXIS_INDEX: dict[str, int] = {"x": 0, "y": 1, "z": 2}


@dataclass
class SubjectProfile:
    """Профиль одного «субъекта» (синтетического пользователя).

    Хранит средние параметры походки для каждого класса: частоту, амплитуды по
    трём осям, смещение фаз и уровень шума, а также среднее направление вектора
    гравитации (ориентация телефона). Окна субъекта генерируются вокруг этих
    средних значений.
    """

    subject_id: int
    freq_mean: dict[str, float]                  # средняя частота шага по классам, Гц
    amp_mean: dict[str, np.ndarray]              # средние амплитуды (3,) по классам, м/с^2
    phase_bias: dict[str, np.ndarray]            # смещение фаз (3,) по классам, рад
    noise_mean: dict[str, float]                 # средний уровень шума по классам, м/с^2
    gravity_dir: np.ndarray = field(default_factory=lambda: np.array([0.0, 0.0, 1.0]))


class SyntheticAccelerometerGenerator:
    """Генератор синтетических окон акселерометра для 4 классов активности.

    Parameters
    ----------
    params : dict
        Словарь параметров (обычно загружается из ``configs/generator_params.json``).
    fs : int, optional
        Частота дискретизации, Гц. По умолчанию 50. Если в ``params`` есть ключ
        ``fs``, имеет приоритет аргумент ``fs``.
    seed : int or None, optional
        Seed генератора случайных чисел для воспроизводимости.
    """

    def __init__(self, params: dict[str, Any], fs: int = 50, seed: int | None = None) -> None:
        self.params: dict[str, Any] = params
        self.fs: int = int(params.get("fs", fs))
        self.seed: int | None = seed
        self.rng: np.random.Generator = np.random.default_rng(seed)

        self.gravity: float = float(params.get("gravity", 9.81))
        self.min_param: float = float(params.get("min_param_value", 0.1))
        self.n_subjects: int = int(params.get("n_subjects", 20))
        self.window_jitter: dict[str, float] = params.get(
            "window_jitter", {"phase_std": 0.5, "gravity_jitter": 0.02}
        )
        self.profile_jitter: dict[str, float] = params.get("subject_profile_jitter", {})

        self.class_params: dict[str, dict[str, Any]] = params["classes"]

        # Пул профилей субъектов создаётся один раз при инициализации
        self.subjects: list[SubjectProfile] = [self._make_profile(i) for i in range(self.n_subjects)]

    # ------------------------------------------------------------------
    # Профили субъектов
    # ------------------------------------------------------------------
    def _make_profile(self, subject_id: int) -> SubjectProfile:
        """Создаёт профиль субъекта: средние параметры походки со случайными отклонениями."""
        pj = self.profile_jitter
        freq_mean: dict[str, float] = {}
        amp_mean: dict[str, np.ndarray] = {}
        phase_bias: dict[str, np.ndarray] = {}
        noise_mean: dict[str, float] = {}

        for cls, cfg in self.class_params.items():
            # Средняя частота субъекта = классовая средняя * (1 + N(0, scale))
            f_scale = pj.get("freq_std_scale", 0.15)
            freq_mean[cls] = float(
                np.maximum(cfg["freq_mean"] * (1.0 + self.rng.normal(0.0, f_scale)), 0.0)
            )
            # Средние амплитуды по осям с тем же относительным разбросом
            a_scale = pj.get("amp_std_scale", 0.2)
            amp_mean[cls] = np.maximum(
                np.asarray(cfg["amp_mean"], dtype=float)
                * (1.0 + self.rng.normal(0.0, a_scale, size=3)),
                0.0,
            )
            # Смещение фаз -- своя у каждого субъекта (разная «фаза шага»)
            p_scale = pj.get("phase_std_scale", 0.5)
            phase_bias[cls] = self.rng.normal(0.0, p_scale * np.pi, size=3)
            # Средний уровень шума
            n_scale = pj.get("noise_std_scale", 0.1)
            noise_mean[cls] = float(
                np.maximum(cfg["noise_mean"] * (1.0 + self.rng.normal(0.0, n_scale)), 0.01)
            )

        # Направление гравитации: базовая ось + случайное отклонение (ориентация телефона)
        axis = cfg.get("gravity_axis", "z")
        base = np.zeros(3)
        base[_AXIS_INDEX[axis]] = 1.0
        g_jitter = pj.get("gravity_dir_jitter", 0.08)
        gravity_dir = base + self.rng.normal(0.0, g_jitter, size=3)
        gravity_dir /= np.linalg.norm(gravity_dir)

        return SubjectProfile(
            subject_id=subject_id,
            freq_mean=freq_mean,
            amp_mean=amp_mean,
            phase_bias=phase_bias,
            noise_mean=noise_mean,
            gravity_dir=gravity_dir,
        )

    # ------------------------------------------------------------------
    # Сэмплирование параметров окна
    # ------------------------------------------------------------------
    def _sample_window_params(
        self, class_name: str, subject: SubjectProfile
    ) -> tuple[float, np.ndarray, np.ndarray, float]:
        """Сэмплирует параметры одного окна вокруг профиля субъекта.

        Returns
        -------
        freq : float
            Частота основной гармоники, Гц (для sitting = 0).
        amp : np.ndarray
            Амплитуды трёх осей, м/с^2 (для sitting = 0).
        phase : np.ndarray
            Фазы трёх осей, рад (обрезаны снизу min_param).
        noise_std : float
            Стд. отклонение шума окна, м/с^2.
        """
        cfg = self.class_params[class_name]

        # Частота: N(среднее субъекта, std класса), обрезка не ниже min_param (кроме sitting)
        if class_name == "sitting":
            freq = 0.0
            amp = np.zeros(3)
        else:
            freq = float(np.maximum(self.rng.normal(subject.freq_mean[class_name], cfg["freq_std"]), self.min_param))
            amp = np.maximum(
                self.rng.normal(subject.amp_mean[class_name], cfg["amp_std"]), self.min_param
            )

        # Фазы: N(смещение субъекта, std окна), обрезка не ниже min_param (по ТЗ)
        phase = np.maximum(
            self.rng.normal(subject.phase_bias[class_name], self.window_jitter.get("phase_std", 0.5), size=3),
            self.min_param,
        )

        # Шум: N(среднее субъекта, std класса), не ниже noise_floor
        noise_floor = float(cfg.get("noise_floor", self.min_param))
        noise_std = float(
            np.maximum(self.rng.normal(subject.noise_mean[class_name], cfg["noise_std"]), noise_floor)
        )
        return freq, amp, phase, noise_std

    def _gravity_vector(self, subject: SubjectProfile, class_name: str) -> np.ndarray:
        """Вектор проекции гравитации ``g_proj`` (3,) для окна данного субъекта.

        Направление берётся из профиля субъекта с небольшим джиттером на окно,
        модуль -- ``gravity * gravity_amp_scale``.
        """
        cfg = self.class_params[class_name]
        g_jitter = self.window_jitter.get("gravity_jitter", 0.02)
        direction = subject.gravity_dir + self.rng.normal(0.0, g_jitter, size=3)
        direction /= np.linalg.norm(direction)
        return direction * self.gravity * float(cfg.get("gravity_amp_scale", 1.0))

    # ------------------------------------------------------------------
    # Генерация окна
    # ------------------------------------------------------------------
    def generate_window(
        self, class_name: str, duration_sec: float = 2.56, subject_id: int | None = None
    ) -> np.ndarray:
        """Генерирует одно окно сигнала заданного класса.

        Parameters
        ----------
        class_name : str
            Один из ``sitting`` / ``walking`` / ``running`` / ``stairs``.
        duration_sec : float
            Длительность окна в секундах (2.56 с при fs=50 -> 128 отсчётов).
        subject_id : int or None
            Id субъекта; если None -- выбирается случайный профиль.

        Returns
        -------
        np.ndarray
            Массив формы ``(window_len, 3)`` -- сигнал по осям x, y, z.
        """
        if class_name not in CLASS_NAMES:
            raise ValueError(f"Неизвестный класс '{class_name}', ожидается один из {CLASS_NAMES}")

        subject = (
            self.subjects[subject_id]
            if subject_id is not None
            else self.subjects[int(self.rng.integers(0, self.n_subjects))]
        )

        n_samples = int(round(duration_sec * self.fs))
        t = np.arange(n_samples) / self.fs  # (n,)

        freq, amp, phase, noise_std = self._sample_window_params(class_name, subject)
        g_proj = self._gravity_vector(subject, class_name)

        if class_name == "sitting":
            # a(t) = g_proj + eps(t)
            signal = np.tile(g_proj, (n_samples, 1))

        elif class_name in ("walking", "running"):
            # a_i(t) = g_proj_i + A_i sin(2 pi f t + phi_i) + B_i sin(4 pi f t + psi_i) + eps
            cfg = self.class_params[class_name]
            b_amp = float(cfg.get("harmonic2_ratio", 0.35)) * amp
            # psi_i = 2*phi_i + дельта (случайный сдвиг, чтобы 2-я гармоника не была строго когерентна)
            psi = 2.0 * phase + self.rng.normal(
                0.0, cfg.get("harmonic2_phase_jitter", 0.7), size=3
            )
            tt = t[:, None]  # (n, 1)
            osc = amp * np.sin(2.0 * np.pi * freq * tt + phase)  # (n, 3)
            osc += b_amp * np.sin(4.0 * np.pi * freq * tt + psi)
            signal = g_proj + osc

        else:  # stairs -- асимметричная волна: синус + пила
            cfg = self.class_params[class_name]
            depth = float(cfg.get("sawtooth_depth", 0.3))
            ratio = float(cfg.get("sawtooth_amp_ratio", 0.3))
            tt = t[:, None]  # (n, 1)
            arg = 2.0 * np.pi * freq * tt + phase  # (n, 3)
            saw = sawtooth(arg, width=depth)  # (n, 3), асимметричная пила
            osc = amp * (np.sin(arg) + ratio * saw)
            signal = g_proj + osc

        noise = self.rng.normal(0.0, noise_std, size=signal.shape)
        return signal + noise

    # ------------------------------------------------------------------
    # Генерация датасета
    # ------------------------------------------------------------------
    def generate_dataset(
        self, n_per_class: int, duration_sec: float = 2.56
    ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Генерирует сбалансированный датасет окон.

        Каждому окну назначается случайный ``subject_id`` из фиксированного пула
        (окна распределяются по субъектам равномерно в пределах класса, чтобы
        каждый субъект имел представительство во всех классах).

        Returns
        -------
        X : np.ndarray
            Форма ``(n, window_len, 3)``.
        y : np.ndarray
            Integer-метки классов, форма ``(n,)``.
        subject_ids : np.ndarray
            Id субъектов, форма ``(n,)``.
        """
        window_len = int(round(duration_sec * self.fs))
        n_total = n_per_class * len(CLASS_NAMES)

        X = np.empty((n_total, window_len, 3), dtype=np.float64)
        y = np.empty(n_total, dtype=np.int64)
        subject_ids = np.empty(n_total, dtype=np.int64)

        # Окна класса распределяются по субъектам равномерно (со случайной перестановкой)
        subject_order = self.rng.permutation(self.n_subjects)

        idx = 0
        for class_idx, class_name in enumerate(CLASS_NAMES):
            for k in range(n_per_class):
                sid = int(subject_order[k % self.n_subjects])
                X[idx] = self.generate_window(class_name, duration_sec, subject_id=sid)
                y[idx] = class_idx
                subject_ids[idx] = sid
                idx += 1

        # Перемешиваем датасет, чтобы порядок классов не влиял на разбиения
        perm = self.rng.permutation(n_total)
        return X[perm], y[perm], subject_ids[perm]

    # ------------------------------------------------------------------
    # Сериализация параметров
    # ------------------------------------------------------------------
    def save_params(self, path: str) -> None:
        """Сохраняет параметры генератора (конфиг + fs + seed) в JSON."""
        payload = {"params": self.params, "fs": self.fs, "seed": self.seed}
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)

    @classmethod
    def load_params(cls, path: str) -> "SyntheticAccelerometerGenerator":
        """Загружает генератор из JSON, сохранённого :meth:`save_params`."""
        with Path(path).open("r", encoding="utf-8") as f:
            payload = json.load(f)
        return cls(params=payload["params"], fs=payload.get("fs", 50), seed=payload.get("seed"))
