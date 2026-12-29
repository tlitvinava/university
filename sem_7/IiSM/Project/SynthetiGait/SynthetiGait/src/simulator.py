"""
Имитатор сигналов акселерометра для четырёх классов:
walking, running, stairs — периодические активности;
sitting — почти покой.

Периодический сигнал строится так:
1. скалярная форма шага решается численно из ОДУ затухающего осциллятора
   с внешней периодической силой (метод Рунге–Кутты 4-го порядка);
2. к ней добавляются гармоника и импульсы ударов стопы;
3. скаляр умножается на медленно поворачивающийся единичный вектор
   направления — так получается трёхосевой сигнал с реалистичной
   корреляцией осей и вариацией модуля ускорения;
4. сигнал масштабируется под среднее std осей, добавляются шум и
   небольшое смещение.

Параметры (частота, амплитуда, шум, соотношение осей) читаются из
reports/simulator_params.json, который создаёт
scripts/calibrate_simulator.py. Если файла нет, используются значения
по умолчанию.
"""
from dataclasses import dataclass
from pathlib import Path
import json

import numpy as np

FS = 50          # частота дискретизации, Гц
WINDOW = 128     # длина окна
PARAMS_PATH = Path(__file__).resolve().parent.parent / "reports" / "simulator_params.json"

DIRECTION_SPREAD = 2.0   # насколько сильно поворачивается вектор за окно
ELEVATION_STD = 0.5      # разброс наклона вектора по третьей оси

# Вторая гармоника возбуждается со своей фазой: 1.7 * phase + 0.4.
# Те же константы используются и в начальных условиях, и в правой части ОДУ,
# иначе численное решение стартует не с установившегося режима.
HARMONIC_PHASE_SCALE = 1.7
HARMONIC_PHASE_OFFSET = 0.4

@dataclass
class PeriodicParams:
    """Параметры периодической активности."""
    freq_range: tuple[float, float]
    amp_range: tuple[float, float]
    noise_std: float
    harmonic_ratio: float = 0.2
    impact_ratio: float = 0.0
    damping_range: tuple[float, float] = (0.08, 0.20)
    axis_ratio: tuple[float, float, float] = (1.0, 1.0, 1.0)
    offset_std: float = 0.05
    noise_axis: tuple[float, float, float] | None = None
    mean_bias: tuple[float, float, float] = (0.0, 0.0, 0.0)

@dataclass
class SittingParams:
    """Параметры почти неподвижного сигнала."""
    noise_std: float = 0.004
    drift_std: float = 0.008
    breath_std: float = 0.002
    mean_std: float = 0.010
    noise_axis: tuple[float, float, float] | None = None
    mean_bias: tuple[float, float, float] = (0.0, 0.0, 0.0)

DEFAULT_PARAMS = {
    "walking": PeriodicParams(
        freq_range=(0.78, 2.34),
        amp_range=(0.28, 0.60),
        noise_std=0.13,
        harmonic_ratio=0.25,
        impact_ratio=0.05,
        axis_ratio=(0.77, 1.28, 0.94),
        noise_axis=(0.09, 0.17, 0.13),
        mean_bias=(-0.001, 0.088, 0.119),
    ),
    "running": PeriodicParams(
        freq_range=(1.17, 3.91),
        amp_range=(0.58, 1.21),
        noise_std=0.32,
        harmonic_ratio=0.35,
        impact_ratio=0.25,
        axis_ratio=(0.78, 1.42, 0.81),
        noise_axis=(0.25, 0.40, 0.35),
        mean_bias=(0.017, 0.121, 0.011),
    ),
    "stairs": PeriodicParams(
        freq_range=(0.78, 3.91),
        amp_range=(0.18, 0.58),
        noise_std=0.09,
        harmonic_ratio=0.30,
        impact_ratio=0.15,
        axis_ratio=(0.83, 1.30, 0.87),
        noise_axis=(0.08, 0.12, 0.10),
        mean_bias=(0.008, 0.040, 0.017),
    ),
    "sitting": SittingParams(),
}

def _make_periodic(name: str, values: dict) -> PeriodicParams:
    """Собирает PeriodicParams из словаря, подставляя значения по умолчанию."""
    base = DEFAULT_PARAMS[name]
    return PeriodicParams(
        freq_range=tuple(values.get("freq_range", base.freq_range)),
        amp_range=tuple(values.get("amp_range", base.amp_range)),
        noise_std=float(values.get("noise_std", base.noise_std)),
        harmonic_ratio=float(values.get("harmonic_ratio", base.harmonic_ratio)),
        impact_ratio=float(values.get("impact_ratio", base.impact_ratio)),
        damping_range=tuple(values.get("damping_range", base.damping_range)),
        axis_ratio=tuple(values.get("axis_ratio", base.axis_ratio)),
        offset_std=float(values.get("offset_std", base.offset_std)),
        noise_axis=(
            tuple(values["noise_axis"])
            if values.get("noise_axis") is not None
            else base.noise_axis
        ),
        mean_bias=tuple(values.get("mean_bias", base.mean_bias)),
    )

def _make_sitting(values: dict) -> SittingParams:
    """Собирает SittingParams из словаря."""
    base = SittingParams()
    return SittingParams(
        noise_std=float(values.get("noise_std", base.noise_std)),
        drift_std=float(values.get("drift_std", base.drift_std)),
        breath_std=float(values.get("breath_std", base.breath_std)),
        mean_std=float(values.get("mean_std", base.mean_std)),
        noise_axis=(
            tuple(values["noise_axis"])
            if values.get("noise_axis") is not None
            else base.noise_axis
        ),
        mean_bias=tuple(values.get("mean_bias", base.mean_bias)),
    )

def build_params(classes: dict) -> dict:
    """
    Превращает словарь калибровки (как в reports/simulator_params.json)
    в словарь dataclass-параметров. Недостающие классы берутся по умолчанию.
    """
    params = dict(DEFAULT_PARAMS)
    for name, values in classes.items():
        if name == "sitting":
            params[name] = _make_sitting(values)
        elif name in ("walking", "running", "stairs"):
            params[name] = _make_periodic(name, values)
    return params

def load_params(path: Path = PARAMS_PATH) -> dict:
    """Читает калибровку из JSON и добавляет недостающие значения."""
    if not path.exists():
        return dict(DEFAULT_PARAMS)
    raw = json.loads(path.read_text(encoding="utf-8"))
    return build_params(raw.get("classes", {}))

PARAMS = load_params()

def _steady_state(freq: float, damping: float, phase: float,
                  harmonic_ratio: float) -> tuple[float, float]:
    """Начальные условия вблизи установившегося режима осциллятора."""
    omega = 2 * np.pi * freq

    def response(drive_omega: float, force_amp: float,
                 drive_phase: float) -> tuple[float, float]:
        denom = np.hypot(omega ** 2 - drive_omega ** 2, 2 * damping * omega * drive_omega)
        amp = force_amp / max(denom, 1e-9)
        lag = np.arctan2(2 * damping * omega * drive_omega, omega ** 2 - drive_omega ** 2)
        x = amp * np.sin(drive_phase - lag)
        v = amp * drive_omega * np.cos(drive_phase - lag)
        return x, v

    x1, v1 = response(omega, 1.0, phase)
    harmonic_phase = HARMONIC_PHASE_SCALE * phase + HARMONIC_PHASE_OFFSET
    x2, v2 = response(2 * omega, harmonic_ratio, harmonic_phase)
    return x1 + x2, v1 + v2

def driven_oscillator(freq: float, damping: float, phase: float,
                      harmonic_ratio: float, window: int = WINDOW,
                      fs: int = FS) -> np.ndarray:
    """
    Численно решает ОДУ
        x'' + 2*zeta*omega*x' + omega^2*x = F(t),
        F(t) = sin(omega*t + phase) + h*sin(2*omega*t + 1.7*phase + 0.4)
    методом Рунге–Кутты 4-го порядка.
    """
    omega = 2 * np.pi * freq
    dt = 1.0 / fs
    x, v = _steady_state(freq, damping, phase, harmonic_ratio)
    out = np.empty(window, dtype=float)

    def force(t: float) -> float:
        return (
            np.sin(omega * t + phase)
            + harmonic_ratio * np.sin(
                2 * omega * t
                + HARMONIC_PHASE_SCALE * phase
                + HARMONIC_PHASE_OFFSET
            )
        )

    def accel(t: float, x: float, v: float) -> float:
        return -2 * damping * omega * v - omega ** 2 * x + force(t)

    for i in range(window):
        t = i * dt
        k1x, k1v = v, accel(t, x, v)
        k2x = v + 0.5 * dt * k1v
        k2v = accel(t + 0.5 * dt, x + 0.5 * dt * k1x, v + 0.5 * dt * k1v)
        k3x = v + 0.5 * dt * k2v
        k3v = accel(t + 0.5 * dt, x + 0.5 * dt * k2x, v + 0.5 * dt * k2v)
        k4x = v + dt * k3v
        k4v = accel(t + dt, x + dt * k3x, v + dt * k3v)
        x += dt * (k1x + 2 * k2x + 2 * k3x + k4x) / 6
        v += dt * (k1v + 2 * k2v + 2 * k3v + k4v) / 6
        out[i] = x

    return out

def _impact_train(t: np.ndarray, freq: float, amp: float,
                  rng: np.random.Generator) -> np.ndarray:
    """Сумма гауссовых импульсов от ударов стопы."""
    period = 1.0 / max(freq, 1e-6)
    times = np.arange(rng.uniform(0, period), t[-1] + period, period)
    times = times + rng.normal(0, 0.05 * period, size=times.size)
    width = 0.035
    out = np.zeros_like(t, dtype=float)
    for moment in times:
        out += rng.uniform(0.5, 1.5) * np.exp(-0.5 * ((t - moment) / width) ** 2)
    return out * amp

def _direction(t: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """
    Единичный вектор направления ускорения, медленно поворачивающийся
    за время окна. Даёт корреляцию осей и вариацию модуля.
    """
    theta0 = rng.uniform(0, 2 * np.pi)
    dtheta = rng.normal(0, DIRECTION_SPREAD)
    phi0 = rng.normal(0, ELEVATION_STD)
    dphi = rng.normal(0, 0.5 * DIRECTION_SPREAD)
    progress = np.linspace(0.0, 1.0, len(t))
    theta = theta0 + dtheta * progress
    phi = phi0 + dphi * progress

    direction = np.column_stack([
        np.cos(theta) * np.cos(phi),
        np.sin(theta) * np.cos(phi),
        np.sin(phi),
    ])
    norm = np.linalg.norm(direction, axis=1, keepdims=True)
    return direction / np.maximum(norm, 1e-9)

def simulate_periodic(params: PeriodicParams, rng: np.random.Generator,
                      window: int = WINDOW, fs: int = FS) -> np.ndarray:
    """Генерирует окно (window, 3) периодической активности."""
    t = np.arange(window) / fs
    freq = rng.uniform(*params.freq_range)
    amp = rng.uniform(*params.amp_range)
    damping = rng.uniform(*params.damping_range)
    phase = rng.uniform(0, 2 * np.pi)

    scalar = driven_oscillator(freq, damping, phase,
                               params.harmonic_ratio, window, fs)
    if params.impact_ratio > 0:
        scalar += _impact_train(t, freq, params.impact_ratio, rng)
    scalar -= scalar.mean()

    signal = scalar[:, None] * _direction(t, rng)
    signal *= np.asarray(params.axis_ratio, dtype=float)[None, :]

    noise_axis = np.asarray(
        params.noise_axis if params.noise_axis is not None
        else (params.noise_std,) * 3,
        dtype=float,
    )
    mean_bias = np.asarray(params.mean_bias, dtype=float)

    # Оставляем место шуму и смещению, чтобы итоговый std осей был ~ amp.
    target_signal = np.sqrt(max(
        amp ** 2 - float(np.mean(noise_axis ** 2))
        - params.offset_std ** 2 - float(np.mean(mean_bias ** 2)),
        (0.2 * amp) ** 2,
    ))
    current = float(signal.std(axis=0).mean())
    signal *= target_signal / max(current, 1e-9)
    signal -= signal.mean(axis=0)

    signal += mean_bias + rng.normal(0, params.offset_std, size=3)
    signal += rng.normal(0, noise_axis, size=signal.shape)
    return signal.astype(np.float32)

def simulate_sitting(params: SittingParams, rng: np.random.Generator,
                     window: int = WINDOW, fs: int = FS) -> np.ndarray:
    """
    Генерирует окно (window, 3) почти неподвижного сигнала:
    небольшое среднее смещение, медленный дрейф, дыхание и шум.
    """
    t = np.arange(window) / fs
    mean = np.asarray(params.mean_bias, dtype=float)
    mean = mean + rng.normal(0, params.mean_std, size=3)
    signal = np.tile(mean, (window, 1))

    drift = np.zeros((window, 3), dtype=float)
    for axis in range(3):
        for _ in range(2):
            freq = rng.uniform(0.04, 0.30)
            phase = rng.uniform(0, 2 * np.pi)
            drift[:, axis] += np.sin(2 * np.pi * freq * t + phase)
        drift[:, axis] -= drift[:, axis].mean()
        drift[:, axis] *= params.drift_std / max(float(drift[:, axis].std()), 1e-9)

    breath_phase = rng.uniform(0, 2 * np.pi)
    breath = params.breath_std * np.sin(2 * np.pi * 0.25 * t + breath_phase)
    signal += drift
    signal[:, 2] += breath
    noise_axis = np.asarray(
        params.noise_axis if params.noise_axis is not None
        else (params.noise_std,) * 3,
        dtype=float,
    )
    signal += rng.normal(0, noise_axis, size=signal.shape)
    return signal.astype(np.float32)

def simulate_window(label: str, rng: np.random.Generator,
                    params: dict | None = None) -> np.ndarray:
    """
    Универсальная точка входа: по метке класса отдаёт синтетическое окно.

    params: необязательный набор параметров (например, калибровка отдельного
    train-фолда). По умолчанию используются PARAMS из JSON.
    """
    active = PARAMS if params is None else params
    if label in ("walking", "running", "stairs"):
        return simulate_periodic(active[label], rng)
    if label == "sitting":
        return simulate_sitting(active["sitting"], rng)
    raise ValueError(f"Unknown label: {label}")

def simulate_dataset(labels: list[str], n_per_class: int,
                     seed: int = 0,
                     params: dict | None = None) -> tuple[np.ndarray, np.ndarray]:
    """
    Генерирует сбалансированный синтетический датасет.

    params: необязательный набор параметров имитатора. Нужен для повторных
    разбиений, где калибровка пересчитывается на каждом train-фолде.
    """
    rng = np.random.default_rng(seed)
    X, y = [], []
    for label in labels:
        for _ in range(n_per_class):
            X.append(simulate_window(label, rng, params=params))
            y.append(label)
    return np.stack(X), np.array(y)