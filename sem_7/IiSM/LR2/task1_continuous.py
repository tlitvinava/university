"""Лабораторная работа №2, задание 1.

Имитация непрерывной случайной величины методом обратных функций:
генерация выборки, статистическое исследование (точечные и интервальные
оценки), проверка гипотез о соответствии распределения (χ² и Колмогорова-Смирнова).
"""

import os
import sys
import tkinter as tk
from tkinter import ttk, scrolledtext

import numpy as np
from scipy import stats
from scipy.special import gamma

import matplotlib
matplotlib.use("TkAgg")
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

SEED = 42          # фиксированное зерно для воспроизводимости
ALPHA = 0.05       # уровень значимости
GAMMA = 0.95       # уровень доверия

DIST_CONFIG = {
    "Экспоненциальное": {
        "key": "expon",
        "params": [("λ (lambda)", "lam", "1.5")],
    },
    "Вейбулла": {
        "key": "weibull",
        "params": [("λ (lambda)", "lam", "1.5"), ("k (форма)", "k", "2.0")],
    },
    "Релея": {
        "key": "rayleigh",
        "params": [("σ (sigma)", "sigma", "1.0")],
    },
}


# ---------------------------------------------------------------------------
# Генерация (метод обратных функций)
# ---------------------------------------------------------------------------

def make_distribution(name, params):
    """Создать описание непрерывного распределения.

    Параметры:
        name -- название распределения (ключ словаря DIST_CONFIG);
        params -- словарь числовых параметров, например {"lam": 1.5}.

    Возвращает словарь с функциями cdf/pdf/ppf (обратная функция
    распределения G^{-1}) и теоретическими характеристиками.
    """
    if name == "Экспоненциальное":
        lam = params["lam"]
        theo = {
            "mean": 1.0 / lam,
            "var": 1.0 / lam ** 2,
            "std": 1.0 / lam,
            "median": np.log(2.0) / lam,
            "mode": 0.0,
            "skew": 2.0,
            "kurt": 6.0,
        }
        return {
            "name": name,
            "key": "expon",
            "params_str": f"lambda = {lam:g}, N = {{n}}",
            "cdf": lambda y: np.where(y >= 0, 1.0 - np.exp(-lam * y), 0.0),
            "pdf": lambda y: np.where(y >= 0, lam * np.exp(-lam * y), 0.0),
            "ppf": lambda x: -np.log(1.0 - x) / lam,
            "theo": theo,
        }

    if name == "Вейбулла":
        lam, k = params["lam"], params["k"]
        skew, kurt = stats.weibull_min.stats(
            c=k, loc=0, scale=lam, moments="sk")
        theo = {
            "mean": lam * gamma(1.0 + 1.0 / k),
            "var": lam ** 2 * (gamma(1.0 + 2.0 / k) - gamma(1.0 + 1.0 / k) ** 2),
            "std": np.sqrt(lam ** 2 * (gamma(1.0 + 2.0 / k)
                                       - gamma(1.0 + 1.0 / k) ** 2)),
            "median": lam * np.log(2.0) ** (1.0 / k),
            "mode": lam * ((k - 1.0) / k) ** (1.0 / k) if k >= 1.0 else 0.0,
            "skew": float(skew),
            "kurt": float(kurt),
        }
        return {
            "name": name,
            "key": "weibull",
            "params_str": f"lambda = {lam:g}, k = {k:g}, N = {{n}}",
            "cdf": lambda y: np.where(
                y >= 0, 1.0 - np.exp(-(np.maximum(y, 0) / lam) ** k), 0.0),
            "pdf": lambda y: np.where(
                y >= 0,
                (k / lam) * (np.maximum(y, 0) / lam) ** (k - 1.0)
                * np.exp(-(np.maximum(y, 0) / lam) ** k),
                0.0),
            "ppf": lambda x: lam * (-np.log(1.0 - x)) ** (1.0 / k),
            "theo": theo,
        }

    if name == "Релея":
        sigma = params["sigma"]
        skew, kurt = stats.rayleigh.stats(loc=0, scale=sigma, moments="sk")
        theo = {
            "mean": sigma * np.sqrt(np.pi / 2.0),
            "var": (4.0 - np.pi) / 2.0 * sigma ** 2,
            "std": np.sqrt((4.0 - np.pi) / 2.0) * sigma,
            "median": sigma * np.sqrt(2.0 * np.log(2.0)),
            "mode": sigma,
            "skew": float(skew),
            "kurt": float(kurt),
        }
        return {
            "name": name,
            "key": "rayleigh",
            "params_str": f"sigma = {sigma:g}, N = {{n}}",
            "cdf": lambda y: np.where(
                y >= 0, 1.0 - np.exp(-(np.maximum(y, 0) ** 2)
                                     / (2.0 * sigma ** 2)), 0.0),
            "pdf": lambda y: np.where(
                y >= 0,
                (np.maximum(y, 0) / sigma ** 2)
                * np.exp(-(np.maximum(y, 0) ** 2) / (2.0 * sigma ** 2)),
                0.0),
            "ppf": lambda x: sigma * np.sqrt(-2.0 * np.log(1.0 - x)),
            "theo": theo,
        }

    raise ValueError(f"Неизвестное распределение: {name}")


def generate_inverse(dist, n):
    """Сгенерировать n значений Y методом обратных функций.

    X ~ U(0, 1), Y = G^{-1}(X), где G^{-1} -- аналитически заданная
    обратная функция распределения. Перед вызовом задать np.random.seed.
    """
    x = np.random.uniform(0.0, 1.0, n)
    return dist["ppf"](x)


def n_bins_sturges(n):
    """Число интервалов гистограммы по правилу Стёрджесса: k = 1 + floor(log2 N)."""
    return 1 + int(np.floor(np.log2(n)))


# ---------------------------------------------------------------------------
# Статистическое исследование
# ---------------------------------------------------------------------------

def point_estimates(sample, dist, n_bins):
    """Вычислить точечные оценки выборки и их теоретические значения.

    Возвращает пару словарей (оценки, теоретические значения):
    среднее, дисперсия (несмещённая), СКО, медиана, мода (по гистограмме),
    асимметрия, избыточный эксцесс.
    """
    counts, edges = np.histogram(sample, bins=n_bins)
    mode_idx = int(np.argmax(counts))
    est = {
        "mean": float(np.mean(sample)),
        "var": float(np.var(sample, ddof=1)),
        "std": float(np.std(sample, ddof=1)),
        "median": float(np.median(sample)),
        "mode": 0.5 * (edges[mode_idx] + edges[mode_idx + 1]),
        "skew": float(stats.skew(sample)),
        "kurt": float(stats.kurtosis(sample)),
    }
    return est, dist["theo"]


def confidence_intervals(sample, gamma=GAMMA):
    """Интервальные оценки с уровнем доверия gamma.

    ДИ для мат. ожидания -- по t-распределению (дисперсия неизвестна),
    ДИ для дисперсии -- по χ²-распределению.
    """
    n = len(sample)
    mean = np.mean(sample)
    var = np.var(sample, ddof=1)
    t_crit = stats.t.ppf(0.5 + gamma / 2.0, n - 1)
    half = t_crit * np.sqrt(var / n)
    chi_lo = stats.chi2.ppf((1.0 - gamma) / 2.0, n - 1)
    chi_hi = stats.chi2.ppf(0.5 + gamma / 2.0, n - 1)
    return {
        "mean_ci": (float(mean - half), float(mean + half)),
        "var_ci": (float((n - 1) * var / chi_hi),
                   float((n - 1) * var / chi_lo)),
        "gamma": gamma,
    }


def pearson_test(sample, dist, n_bins):
    """Критерий согласия Пирсона (χ²) для непрерывного распределения.

    Диапазон разбивается на интервалы по правилу Стёрджесса, крайние
    интервалы объединяются, пока ожидаемая частота в группе < 5.

    Возвращает (статистика, число степеней свободы, p-value).
    """
    n = len(sample)
    lo = 0.0
    hi = max(float(np.max(sample)), float(dist["ppf"](1.0 - 1e-6)))
    edges = np.linspace(lo, hi, n_bins + 1)
    observed, _ = np.histogram(sample, bins=edges)
    expected = n * (dist["cdf"](edges[1:]) - dist["cdf"](edges[:-1]))

    # объединение соседних интервалов с ожидаемой частотой < 5
    groups_obs, groups_exp = [], []
    acc_o, acc_e = 0, 0
    for o, e in zip(observed, expected):
        acc_o += o
        acc_e += e
        if acc_e >= 5.0:
            groups_obs.append(acc_o)
            groups_exp.append(acc_e)
            acc_o, acc_e = 0, 0
    if acc_e > 0 or acc_o > 0:      # остаток дописываем в последнюю группу
        if groups_obs:
            groups_obs[-1] += acc_o
            groups_exp[-1] += acc_e
        else:
            groups_obs.append(acc_o)
            groups_exp.append(acc_e)

    stat = float(np.sum((np.array(groups_obs) - np.array(groups_exp)) ** 2
                        / np.array(groups_exp)))
    df = len(groups_exp) - 1
    p_value = float(stats.chi2.sf(stat, df))
    return stat, df, p_value


def ks_test(sample, dist):
    """Критерий Колмогорова-Смирнова с теоретической CDF распределения.

    Возвращает (статистика, p-value).
    """
    stat, p_value = stats.kstest(sample, dist["cdf"])
    return float(stat), float(p_value)


def verdict(p_value, alpha=ALPHA):
    """Текстовый вывод по результату проверки гипотезы."""
    return ("гипотеза НЕ отвергается" if p_value >= alpha
            else "гипотеза ОТВЕРГАЕТСЯ")


def print_report(report):
    """Вывести отчёт в консоль (UTF-8, чтобы не падать на кириллице в cp1251)."""
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    print(report)


# ---------------------------------------------------------------------------
# График и отчёт
# ---------------------------------------------------------------------------

def build_hist_figure(sample, dist, n_bins):
    """Построить гистограмму выборки с наложенной теоретической плотностью."""
    fig = Figure(figsize=(7, 4.5), dpi=100)
    ax = fig.add_subplot(111)

    ax.hist(sample, bins=n_bins, density=True, color="#4a90d9",
            alpha=0.65, edgecolor="white", label="Эмпирическая плотность")
    yy = np.linspace(0.0, float(np.max(sample)), 500)
    ax.plot(yy, dist["pdf"](yy), color="#e8833a", lw=2.0,
            label="Теоретическая плотность g(y)")
    ax.set_xlabel("y")
    ax.set_ylabel("Плотность")
    ax.set_title(f"{dist['name']} распределение: гистограмма выборки")
    ax.legend()
    fig.tight_layout()
    return fig


def format_report(dist, n, est, theo, ci, pearson_res, ks_res):
    """Сформировать текстовый отчёт по результатам исследования."""
    chi_stat, chi_df, chi_p = pearson_res
    ks_stat, ks_p = ks_res
    lines = [
        f"=== ЗАДАНИЕ 1: Непрерывная СВ ({dist['name'].lower()} "
        f"распределение) ===",
        f"Параметры: {dist['params_str'].format(n=n)}",
        "",
        "--- Точечные оценки ---",
        f"Выборочное среднее:      {est['mean']:.4f}  "
        f"(теоретическое: {theo['mean']:.4f})",
        f"Выборочная дисперсия:    {est['var']:.4f}  "
        f"(теоретическая: {theo['var']:.4f})",
        f"Выборочное СКО:          {est['std']:.4f}  "
        f"(теоретическое: {theo['std']:.4f})",
        f"Медиана:                 {est['median']:.4f}  "
        f"(теоретическая: {theo['median']:.4f})",
        f"Мода (по гистограмме):   {est['mode']:.4f}  "
        f"(теоретическая: {theo['mode']:.4f})",
        f"Асимметрия (skew):       {est['skew']:.4f}  "
        f"(теоретическая: {theo['skew']:.4f})",
        f"Эксцесс (избыточный):    {est['kurt']:.4f}  "
        f"(теоретический: {theo['kurt']:.4f})",
        "",
        f"--- Интервальные оценки (gamma = {ci['gamma']}) ---",
        f"ДИ для мат. ожидания:   [{ci['mean_ci'][0]:.4f}, "
        f"{ci['mean_ci'][1]:.4f}]  (t-распределение, σ неизвестна)",
        f"ДИ для дисперсии:       [{ci['var_ci'][0]:.4f}, "
        f"{ci['var_ci'][1]:.4f}]  (χ²-распределение)",
        "",
        f"--- Проверка гипотез (alpha = {ALPHA}) ---",
        f"χ²-критерий:  stat = {chi_stat:.4f}, df = {chi_df}, "
        f"p-value = {chi_p:.4f} → {verdict(chi_p)}",
        f"KS-критерий:  stat = {ks_stat:.4f}, "
        f"p-value = {ks_p:.4f} → {verdict(ks_p)}",
        "",
    ]
    return "\n".join(lines)


def save_artifacts(report, fig, dist_key, base_dir=None):
    """Сохранить отчёт task1_report.txt и гистограмму PNG в каталог скрипта.

    Возвращает кортеж сохранённых путей.
    """
    if base_dir is None:
        base_dir = os.path.dirname(os.path.abspath(__file__))
    report_path = os.path.join(base_dir, "task1_report.txt")
    image_path = os.path.join(base_dir, f"hist_continuous_{dist_key}.png")
    with open(report_path, "w", encoding="utf-8") as fh:
        fh.write(report)
    fig.savefig(image_path, dpi=120, bbox_inches="tight")
    return report_path, image_path


# ---------------------------------------------------------------------------
# Графический интерфейс (в стиле ЛР1: tkinter + ttk + FigureCanvasTkAgg)
# ---------------------------------------------------------------------------

class Task1Window(tk.Toplevel):
    """Окно задания 1: генерация непрерывной СВ и статистическое исследование."""

    def __init__(self, master=None):
        super().__init__(master)
        self.title("Задание 1 — Непрерывные СВ (метод обратных функций)")
        self.geometry("880x700")

        self.last_fig = None
        self.last_report = None
        self.last_key = "expon"

        # строка параметров
        frame = ttk.Frame(self, padding=10)
        frame.pack(fill=tk.X)

        ttk.Label(frame, text="Распределение:").pack(side=tk.LEFT)
        self.dist_var = tk.StringVar(value="Экспоненциальное")
        dist_box = ttk.Combobox(frame, textvariable=self.dist_var,
                                values=list(DIST_CONFIG), state="readonly",
                                width=20)
        dist_box.pack(side=tk.LEFT, padx=5)
        dist_box.bind("<<ComboboxSelected>>", self._rebuild_params)

        self.param_frame = ttk.Frame(frame)
        self.param_frame.pack(side=tk.LEFT)
        self.param_entries = {}
        self._rebuild_params()

        ttk.Label(frame, text="N:").pack(side=tk.LEFT, padx=(10, 2))
        self.n_entry = ttk.Entry(frame, width=8)
        self.n_entry.insert(0, "10000")
        self.n_entry.pack(side=tk.LEFT)

        ttk.Button(frame, text="Запустить", command=self.run).pack(
            side=tk.LEFT, padx=10)
        self.save_btn = ttk.Button(frame, text="Сохранить отчёт",
                                   command=self.save, state=tk.DISABLED)
        self.save_btn.pack(side=tk.LEFT, padx=5)

        # текстовый отчёт
        self.text = scrolledtext.ScrolledText(self, height=16, wrap=tk.WORD,
                                              font=("Consolas", 10))
        self.text.pack(fill=tk.X, padx=10, pady=(0, 5))
        self.text.insert(tk.END, "Нажмите «Запустить»")
        self.text.config(state=tk.DISABLED)

        # место под график
        self.chart_frame = ttk.Frame(self)
        self.chart_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

    def _rebuild_params(self, event=None):
        """Перестроить поля ввода параметров при смене распределения."""
        for widget in self.param_frame.winfo_children():
            widget.destroy()
        self.param_entries = {}
        config = DIST_CONFIG[self.dist_var.get()]
        for label, key, default in config["params"]:
            ttk.Label(self.param_frame, text=f"{label}:").pack(
                side=tk.LEFT, padx=(10, 2))
            entry = ttk.Entry(self.param_frame, width=8)
            entry.insert(0, default)
            entry.pack(side=tk.LEFT)
            self.param_entries[key] = entry

    def run(self):
        """Сгенерировать выборку, выполнить оценки и тесты, показать результат."""
        try:
            params = {key: float(entry.get())
                      for key, entry in self.param_entries.items()}
            n = int(self.n_entry.get())
            if n < 50:
                raise ValueError("N должно быть не меньше 50")
            if any(value <= 0 for value in params.values()):
                raise ValueError("Параметры должны быть положительными")
            name = self.dist_var.get()
            dist = make_distribution(name, params)
        except ValueError as exc:
            self.text.config(state=tk.NORMAL)
            self.text.delete("1.0", tk.END)
            self.text.insert(tk.END, f"Ошибка ввода: {exc}")
            self.text.config(state=tk.DISABLED)
            return

        np.random.seed(SEED)
        n_bins = n_bins_sturges(n)
        sample = generate_inverse(dist, n)

        est, theo = point_estimates(sample, dist, n_bins)
        ci = confidence_intervals(sample, GAMMA)
        pearson_res = pearson_test(sample, dist, n_bins)
        ks_res = ks_test(sample, dist)
        report = format_report(dist, n, est, theo, ci, pearson_res, ks_res)

        self.last_report = report
        self.last_key = dist["key"]
        self.last_fig = build_hist_figure(sample, dist, n_bins)
        self.save_btn.config(state=tk.NORMAL)

        print_report(report)

        self.text.config(state=tk.NORMAL)
        self.text.delete("1.0", tk.END)
        self.text.insert(tk.END, report)
        self.text.config(state=tk.DISABLED)

        for widget in self.chart_frame.winfo_children():
            widget.destroy()
        canvas = FigureCanvasTkAgg(self.last_fig, master=self.chart_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    def save(self):
        """Сохранить отчёт и гистограмму на диск."""
        if self.last_report is None:
            return
        report_path, image_path = save_artifacts(
            self.last_report, self.last_fig, self.last_key)
        self.text.config(state=tk.NORMAL)
        self.text.insert(tk.END, f"\nСохранено: {report_path}\n{image_path}\n")
        self.text.config(state=tk.DISABLED)


if __name__ == "__main__":
    root = tk.Tk()
    root.withdraw()
    Task1Window(root)
    root.mainloop()
