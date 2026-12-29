"""Лабораторная работа №2, задание 2.

Имитация дискретной случайной величины методом разбиения единичного
интервала: генерация выборки, статистическое исследование, проверка
гипотезы о соответствии распределения (критерий Пирсона).
"""

import os
import sys
import tkinter as tk
from tkinter import ttk, scrolledtext

import numpy as np
from scipy import stats

import matplotlib
matplotlib.use("TkAgg")
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

SEED = 42          # фиксированное зерно для воспроизводимости
ALPHA = 0.05       # уровень значимости
GAMMA = 0.95       # уровень доверия


# ---------------------------------------------------------------------------
# Генерация (метод разбиения единичного интервала)
# ---------------------------------------------------------------------------

def generate_discrete(y, p, n):
    """Сгенерировать n значений дискретной СВ методом интервалов.

    Строится кумулятивная сумма вероятностей cdf, для каждого x ~ U(0, 1)
    находится индекс i: cdf[i-1] <= x < cdf[i] (np.searchsorted).

    Параметры:
        y -- массив значений;
        p -- массив вероятностей (сумма должна быть равна 1);
        n -- объём выборки.

    Перед вызовом задать np.random.seed(...).
    """
    p = np.asarray(p, dtype=float)
    if np.any(p < 0):
        raise ValueError("Вероятности не могут быть отрицательными")
    if abs(p.sum() - 1.0) > 1e-6:
        raise ValueError(f"Сумма вероятностей = {p.sum():.6f}, должна быть 1")
    y = np.asarray(y)
    cdf = np.cumsum(p)
    cdf[-1] = 1.0
    x = np.random.uniform(0.0, 1.0, n)
    idx = np.searchsorted(cdf, x, side="right")
    idx = np.clip(idx, 0, len(y) - 1)
    return y[idx]


def generate_binomial(n_trials, p_success, n):
    """Сгенерировать выборку биномиального распределения своим методом.

    Используется той же метод интервалов: значения 0..n_trials с
    вероятностями бинома. Перед вызовом задать np.random.seed(...).
    """
    y = np.arange(n_trials + 1)
    probs = stats.binom.pmf(y, n_trials, p_success)
    return generate_discrete(y, probs, n), y, probs / probs.sum()


def theoretical_discrete(y, p):
    """Теоретические характеристики дискретной СВ: E[Y], D[Y], мода."""
    y = np.asarray(y, dtype=float)
    p = np.asarray(p, dtype=float)
    mean = float(np.sum(y * p))
    var = float(np.sum(y ** 2 * p) - mean ** 2)
    mode = float(y[int(np.argmax(p))])
    return {"mean": mean, "var": var, "std": np.sqrt(var), "mode": mode}


# ---------------------------------------------------------------------------
# Статистическое исследование
# ---------------------------------------------------------------------------

def point_estimates(sample, y, p):
    """Точечные оценки выборки и теоретические значения.

    Возвращает пару словарей (оценки, теоретические значения):
    среднее, дисперсия (несмещённая), мода.
    """
    values, counts = np.unique(sample, return_counts=True)
    est = {
        "mean": float(np.mean(sample)),
        "var": float(np.var(sample, ddof=1)),
        "std": float(np.std(sample, ddof=1)),
        "mode": float(values[int(np.argmax(counts))]),
    }
    return est, theoretical_discrete(y, p)


def confidence_intervals(sample, y, ci_value, gamma=GAMMA):
    """Интервальные оценки.

    ДИ для мат. ожидания -- нормальное приближение;
    ДИ для доли (значение ci_value) -- интервал Вальда.
    """
    n = len(sample)
    mean = np.mean(sample)
    var = np.var(sample, ddof=1)
    z = stats.norm.ppf(0.5 + gamma / 2.0)
    half = z * np.sqrt(var / n)
    p_hat = float(np.mean(sample == ci_value))
    half_prop = z * np.sqrt(p_hat * (1.0 - p_hat) / n)
    return {
        "mean_ci": (float(mean - half), float(mean + half)),
        "prop_ci": (max(0.0, p_hat - half_prop), min(1.0, p_hat + half_prop)),
        "p_hat": p_hat,
        "gamma": gamma,
    }


def pearson_test_discrete(sample, y, p):
    """Критерий согласия Пирсона для дискретного распределения.

    Категории с ожидаемой частотой < 5 объединяются с соседними.
    Параметры распределения заданы пользователем (не оценивались),
    поэтому df = k - 1, где k -- число групп после объединения.

    Возвращает (статистика, число степеней свободы, p-value).
    """
    y = np.asarray(y)
    p = np.asarray(p, dtype=float)
    counts = np.array([np.sum(sample == value) for value in y])
    expected = len(sample) * p

    groups_obs, groups_exp = [], []
    acc_o, acc_e = 0, 0
    for o, e in zip(counts, expected):
        acc_o += o
        acc_e += e
        if acc_e >= 5.0:
            groups_obs.append(acc_o)
            groups_exp.append(acc_e)
            acc_o, acc_e = 0, 0
    if acc_e > 0 or acc_o > 0:
        if groups_obs:
            groups_obs[-1] += acc_o
            groups_exp[-1] += acc_e
        else:
            groups_obs.append(acc_o)
            groups_exp.append(acc_e)

    groups_obs = np.array(groups_obs, dtype=float)
    groups_exp = np.array(groups_exp, dtype=float)
    stat = float(np.sum((groups_obs - groups_exp) ** 2 / groups_exp))
    df = len(groups_exp) - 1
    p_value = float(stats.chi2.sf(stat, df))
    return stat, df, p_value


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

def build_bar_figure(y, empirical, theoretical, title):
    """Столбчатая диаграмма эмпирических частот с теоретическими p_i."""
    fig = Figure(figsize=(7, 4.5), dpi=100)
    ax = fig.add_subplot(111)

    x = np.arange(len(y))
    ax.bar(x, empirical, width=0.55, color="#4a90d9", alpha=0.75,
           edgecolor="white", label="Эмпирические частоты")
    ax.plot(x, theoretical, linestyle="none", marker="D", ms=7,
            color="#e8833a", label="Теоретические вероятности pᵢ")

    ax.set_xticks(x)
    ax.set_xticklabels([f"{value:g}" for value in y])
    ax.set_xlabel("Значения yᵢ")
    ax.set_ylabel("Вероятность / Частота")
    ax.set_title(title)
    ax.legend()
    fig.tight_layout()
    return fig


def format_report(title, n, est, theo, ci, chi_res, extra=""):
    """Сформировать текстовый отчёт по результатам исследования."""
    chi_stat, chi_df, chi_p = chi_res
    lines = [
        f"=== ЗАДАНИЕ 2: Дискретная СВ ({title}) ===",
        f"Параметры: N = {n}",
        "",
        "--- Точечные оценки ---",
        f"Выборочное среднее:      {est['mean']:.4f}  "
        f"(теоретическое: {theo['mean']:.4f})",
        f"Выборочная дисперсия:    {est['var']:.4f}  "
        f"(теоретическая: {theo['var']:.4f})",
        f"Выборочное СКО:          {est['std']:.4f}  "
        f"(теоретическое: {theo['std']:.4f})",
        f"Мода:                    {est['mode']:.4f}  "
        f"(теоретическая: {theo['mode']:.4f})",
        "",
        f"--- Интервальные оценки (gamma = {ci['gamma']}) ---",
        f"ДИ для мат. ожидания:   [{ci['mean_ci'][0]:.4f}, "
        f"{ci['mean_ci'][1]:.4f}]  (нормальное приближение)",
        f"ДИ для доли (частота попадания): "
        f"[{ci['prop_ci'][0]:.4f}, {ci['prop_ci'][1]:.4f}]  "
        f"(Вальд, p_hat = {ci['p_hat']:.4f})",
        "",
        f"--- Проверка гипотез (alpha = {ALPHA}) ---",
        f"χ²-критерий:  stat = {chi_stat:.4f}, df = {chi_df}, "
        f"p-value = {chi_p:.4f} → {verdict(chi_p)}",
    ]
    if extra:
        lines += ["", "--- Сравнение генераторов ---", extra]
    lines.append("")
    return "\n".join(lines)


def save_artifacts(report, fig, image_key, base_dir=None):
    """Сохранить отчёт task2_report.txt и диаграмму PNG в каталог скрипта.

    Возвращает кортеж сохранённых путей.
    """
    if base_dir is None:
        base_dir = os.path.dirname(os.path.abspath(__file__))
    report_path = os.path.join(base_dir, "task2_report.txt")
    image_path = os.path.join(base_dir, f"hist_discrete_{image_key}.png")
    with open(report_path, "w", encoding="utf-8") as fh:
        fh.write(report)
    fig.savefig(image_path, dpi=120, bbox_inches="tight")
    return report_path, image_path


# ---------------------------------------------------------------------------
# Графический интерфейс (в стиле ЛР1: tkinter + ttk + FigureCanvasTkAgg)
# ---------------------------------------------------------------------------

class Task2Window(tk.Toplevel):
    """Окно задания 2: генерация дискретной СВ и статистическое исследование."""

    def __init__(self, master=None):
        super().__init__(master)
        self.title("Задание 2 — Дискретные СВ (метод интервалов)")
        self.geometry("880x700")

        self.last_fig = None
        self.last_report = None
        self.last_key = "custom"

        # режим и параметры
        frame = ttk.Frame(self, padding=10)
        frame.pack(fill=tk.X)

        ttk.Label(frame, text="Режим:").pack(side=tk.LEFT)
        self.mode_var = tk.StringVar(value="Произвольное")
        mode_box = ttk.Combobox(frame, textvariable=self.mode_var,
                                values=["Произвольное", "Биномиальное"],
                                state="readonly", width=14)
        mode_box.pack(side=tk.LEFT, padx=5)
        mode_box.bind("<<ComboboxSelected>>", self._switch_mode)

        self.custom_frame = ttk.Frame(frame)
        ttk.Label(self.custom_frame, text="Значения:").pack(side=tk.LEFT)
        self.values_entry = ttk.Entry(self.custom_frame, width=22)
        self.values_entry.insert(0, "1, 2, 3, 4, 5")
        self.values_entry.pack(side=tk.LEFT, padx=(2, 8))
        ttk.Label(self.custom_frame, text="Вероятности:").pack(side=tk.LEFT)
        self.probs_entry = ttk.Entry(self.custom_frame, width=26)
        self.probs_entry.insert(0, "0.10, 0.15, 0.25, 0.30, 0.20")
        self.probs_entry.pack(side=tk.LEFT, padx=(2, 8))
        ttk.Label(self.custom_frame, text="yᵢ для доли:").pack(side=tk.LEFT)
        self.ci_entry = ttk.Entry(self.custom_frame, width=5)
        self.ci_entry.insert(0, "1")
        self.ci_entry.pack(side=tk.LEFT, padx=(2, 0))

        self.binom_frame = ttk.Frame(frame)
        ttk.Label(self.binom_frame, text="n (число испытаний):").pack(
            side=tk.LEFT)
        self.bn_entry = ttk.Entry(self.binom_frame, width=6)
        self.bn_entry.insert(0, "10")
        self.bn_entry.pack(side=tk.LEFT, padx=(2, 8))
        ttk.Label(self.binom_frame, text="p (успех):").pack(side=tk.LEFT)
        self.bp_entry = ttk.Entry(self.binom_frame, width=6)
        self.bp_entry.insert(0, "0.5")
        self.bp_entry.pack(side=tk.LEFT, padx=(2, 8))
        ttk.Label(self.binom_frame, text="yᵢ для доли:").pack(side=tk.LEFT)
        self.bci_entry = ttk.Entry(self.binom_frame, width=5)
        self.bci_entry.insert(0, "3")
        self.bci_entry.pack(side=tk.LEFT, padx=(2, 0))

        self.custom_frame.pack(side=tk.LEFT)

        ttk.Label(frame, text="N:").pack(side=tk.LEFT, padx=(12, 2))
        self.n_entry = ttk.Entry(frame, width=7)
        self.n_entry.insert(0, "10000")
        self.n_entry.pack(side=tk.LEFT)

        ttk.Button(frame, text="Запустить", command=self.run).pack(
            side=tk.LEFT, padx=8)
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

    def _switch_mode(self, event=None):
        """Показать поля выбранного режима."""
        self.custom_frame.pack_forget()
        self.binom_frame.pack_forget()
        if self.mode_var.get() == "Произвольное":
            self.custom_frame.pack(side=tk.LEFT)
        else:
            self.binom_frame.pack(side=tk.LEFT)

    def run(self):
        """Сгенерировать выборку, выполнить оценки и тесты, показать результат."""
        try:
            n = int(self.n_entry.get())
            if n < 50:
                raise ValueError("N должно быть не меньше 50")
            mode = self.mode_var.get()
            np.random.seed(SEED)

            if mode == "Произвольное":
                y = np.array([float(v) for v in self.values_entry.get().split(",")])
                p = np.array([float(v) for v in self.probs_entry.get().split(",")])
                if len(y) != len(p):
                    raise ValueError("Число значений и вероятностей не совпадает")
                sample = generate_discrete(y, p, n)
                y = np.asarray(y, dtype=float)
                p = np.asarray(p, dtype=float)
                ci_value = float(self.ci_entry.get())
                if ci_value not in y:
                    ci_value = y[0]
                extra = ""
                image_key = "custom"
                title = f"произвольное распределение из {len(y)} значений"
            else:
                n_trials = int(self.bn_entry.get())
                p_success = float(self.bp_entry.get())
                if not 0.0 < p_success < 1.0 or n_trials < 1:
                    raise ValueError("Нужно: n >= 1 и 0 < p < 1")
                sample, y, p = generate_binomial(n_trials, p_success, n)
                ci_value = float(self.bci_entry.get())
                if ci_value not in y:
                    ci_value = y[0]
                np.random.seed(SEED)
                np_sample = np.random.binomial(n_trials, p_success, n)
                extra = (f"np.random.binomial: mean = {np_sample.mean():.4f}, "
                         f"var = {np_sample.var(ddof=1):.4f}; "
                         f"свой метод: mean = {sample.mean():.4f}, "
                         f"var = {sample.var(ddof=1):.4f} "
                         f"(теория: E = {n_trials * p_success:.4f}, "
                         f"D = {n_trials * p_success * (1 - p_success):.4f})")
                image_key = "binomial"
                title = f"биномиальное Bin({n_trials}, {p_success:g})"
        except ValueError as exc:
            self.text.config(state=tk.NORMAL)
            self.text.delete("1.0", tk.END)
            self.text.insert(tk.END, f"Ошибка ввода: {exc}")
            self.text.config(state=tk.DISABLED)
            return

        est, theo = point_estimates(sample, y, p)
        ci = confidence_intervals(sample, y, ci_value, GAMMA)
        chi_res = pearson_test_discrete(sample, y, p)
        report = format_report(title, n, est, theo, ci, chi_res, extra)

        self.last_report = report
        self.last_key = image_key
        self.last_fig = build_bar_figure(
            y, [float(np.mean(sample == value)) for value in y], p,
            f"Задание 2: {title}")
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
        """Сохранить отчёт и диаграмму на диск."""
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
    Task2Window(root)
    root.mainloop()
