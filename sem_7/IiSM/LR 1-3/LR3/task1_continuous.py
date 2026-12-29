"""Лабораторная работа №3, задание 1.

Двумерная непрерывная случайная величина (НСВ), вариант 9.

Установка зависимостей:
    pip install matplotlib numpy scipy pandas

Плотность:
    f(x, y) = (16/9) * (x + y^3/4),  D = {0 <= x <= 1, 0 <= y <= 1}.

Выполняется генерация выборки методом фон Неймана (отбраковки), строятся
гистограммы маргинальных распределений с наложенными теоретическими
плотностями, считаются точечные и интервальные оценки.
"""

import os
import sys
import tkinter as tk
from tkinter import ttk, scrolledtext

import numpy as np

import matplotlib
matplotlib.use("TkAgg")
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from math_core import (
    GAMMA, SEED,
    marginal_x, marginal_y,
    generate_continuous, continuous_theoretical,
    sample_stats_2d, conf_mean, conf_var,
)


def n_bins_sturges(n):
    """Число интервалов гистограммы по правилу Стёрджесса: k = 1 + floor(log2 N)."""
    return 1 + int(np.floor(np.log2(n)))


def print_report(report):
    """Вывести отчёт в консоль (UTF-8, чтобы не падать на кириллице в cp1251)."""
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    print(report)


def build_hist_figure(x, y):
    """Гистограммы X и Y с наложенными теоретическими плотностями."""
    fig = Figure(figsize=(9, 4.2), dpi=100)
    n_bins = n_bins_sturges(len(x))

    ax1 = fig.add_subplot(121)
    ax1.hist(x, bins=n_bins, density=True, color="#4a90d9", alpha=0.65,
             edgecolor="white", label="Гистограмма X")
    xx = np.linspace(0.0, 1.0, 300)
    ax1.plot(xx, marginal_x(xx), color="#e8833a", lw=2.0,
             label="Теоретическая f_X(x)")
    ax1.set_xlabel("x")
    ax1.set_ylabel("Плотность")
    ax1.set_title("Маргинальное распределение X")
    ax1.legend()

    ax2 = fig.add_subplot(122)
    ax2.hist(y, bins=n_bins, density=True, color="#4a90d9", alpha=0.65,
             edgecolor="white", label="Гистограмма Y")
    yy = np.linspace(0.0, 1.0, 300)
    ax2.plot(yy, marginal_y(yy), color="#e8833a", lw=2.0,
             label="Теоретическая f_Y(y)")
    ax2.set_xlabel("y")
    ax2.set_ylabel("Плотность")
    ax2.set_title("Маргинальное распределение Y")
    ax2.legend()

    fig.tight_layout()
    return fig


def format_report(n, est, theo, ci):
    """Сформировать текстовый отчёт по результатам исследования НСВ."""
    lines = [
        "=== ЗАДАНИЕ 1: Двумерная непрерывная СВ (вариант 9) ===",
        f"f(x,y) = (16/9)*(x + y^3/4),  D = [0,1]x[0,1],  N = {n}",
        "",
        "--- Точечные оценки и теоретические значения ---",
        f"E[X]:      {est['mean_x']:.4f}   (теория: {theo['mean_x']:.4f})",
        f"Var(X):    {est['var_x']:.4f}   (теория: {theo['var_x']:.4f})",
        f"E[Y]:      {est['mean_y']:.4f}   (теория: {theo['mean_y']:.4f})",
        f"Var(Y):    {est['var_y']:.4f}   (теория: {theo['var_y']:.4f})",
        f"Cov(X,Y):  {est['cov']:.4f}   (теория: {theo['cov']:.4f})",
        f"r_xy:      {est['corr']:.4f}   (теория: {theo['corr']:.4f})",
        "",
        f"--- Доверительные интервалы (уровень доверия {GAMMA}) ---",
        f"E[X]:    [{ci['mean_x'][0]:.4f}, {ci['mean_x'][1]:.4f}]  (t-распределение)",
        f"Var(X):  [{ci['var_x'][0]:.4f}, {ci['var_x'][1]:.4f}]  (хи-квадрат)",
        f"E[Y]:    [{ci['mean_y'][0]:.4f}, {ci['mean_y'][1]:.4f}]  (t-распределение)",
        f"Var(Y):  [{ci['var_y'][0]:.4f}, {ci['var_y'][1]:.4f}]  (хи-квадрат)",
        "",
        "--- Зависимость ---",
        "f(x,y) != f_X(x) * f_Y(y)  =>  величины ЗАВИСИМЫ",
        "",
    ]
    return "\n".join(lines)


def save_artifacts(report, fig, base_dir=None):
    """Сохранить отчёт task1_report.txt и гистограмму PNG в каталог скрипта."""
    if base_dir is None:
        base_dir = os.path.dirname(os.path.abspath(__file__))
    report_path = os.path.join(base_dir, "task1_report.txt")
    image_path = os.path.join(base_dir, "hist_continuous_2d.png")
    with open(report_path, "w", encoding="utf-8") as fh:
        fh.write(report)
    fig.savefig(image_path, dpi=120, bbox_inches="tight")
    return report_path, image_path


class Task1Window(tk.Toplevel):
    """Окно задания 1: генерация НСВ и статистическое исследование."""

    def __init__(self, master=None):
        super().__init__(master)
        self.title("Задание 1 — Непрерывная двумерная СВ")
        self.geometry("940x820")

        self.last_fig = None
        self.last_report = None

        # --- строка управления ---
        frame = ttk.Frame(self, padding=10)
        frame.pack(fill=tk.X)

        ttk.Label(frame, text="N:").pack(side=tk.LEFT)
        self.n_entry = ttk.Entry(frame, width=8)
        self.n_entry.insert(0, "1000")
        self.n_entry.pack(side=tk.LEFT, padx=(2, 8))

        ttk.Button(frame, text="Сгенерировать и рассчитать",
                   command=self.run).pack(side=tk.LEFT, padx=5)
        self.save_btn = ttk.Button(frame, text="Сохранить отчёт",
                                   command=self.save, state=tk.DISABLED)
        self.save_btn.pack(side=tk.LEFT, padx=5)

        # --- график ---
        self.chart_frame = ttk.Frame(self)
        self.chart_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 5))

        # --- таблица характеристик ---
        table_frame = ttk.LabelFrame(self, text="Характеристики", padding=5)
        table_frame.pack(fill=tk.X, padx=10, pady=5)
        self.table = self._build_table(table_frame)
        self.table.pack(fill=tk.X)

        # --- текстовый отчёт ---
        self.text = scrolledtext.ScrolledText(self, height=12, wrap=tk.WORD,
                                              font=("Consolas", 10))
        self.text.pack(fill=tk.X, padx=10, pady=(0, 10))
        self.text.insert(tk.END, "Нажмите «Сгенерировать и рассчитать»")
        self.text.config(state=tk.DISABLED)

    def _build_table(self, parent):
        """Создать таблицу характеристик (показатель / теория / выборка / ДИ)."""
        cols = ("param", "theo", "sample", "ci")
        tree = ttk.Treeview(parent, columns=cols, show="headings", height=7)
        tree.heading("param", text="Показатель")
        tree.heading("theo", text="Теоретическое")
        tree.heading("sample", text="Выборочное")
        tree.heading("ci", text="ДИ (95%)")
        tree.column("param", width=160, anchor="w")
        tree.column("theo", width=160, anchor="center")
        tree.column("sample", width=160, anchor="center")
        tree.column("ci", width=300, anchor="center")
        return tree

    def _fill_table(self, theo, est, ci):
        """Заполнить таблицу характеристик рассчитанными значениями."""
        for item in self.table.get_children():
            self.table.delete(item)
        rows = [
            ("E[X]", f"{theo['mean_x']:.4f}", f"{est['mean_x']:.4f}",
             f"[{ci['mean_x'][0]:.4f}; {ci['mean_x'][1]:.4f}]"),
            ("Var(X)", f"{theo['var_x']:.4f}", f"{est['var_x']:.4f}",
             f"[{ci['var_x'][0]:.4f}; {ci['var_x'][1]:.4f}]"),
            ("E[Y]", f"{theo['mean_y']:.4f}", f"{est['mean_y']:.4f}",
             f"[{ci['mean_y'][0]:.4f}; {ci['mean_y'][1]:.4f}]"),
            ("Var(Y)", f"{theo['var_y']:.4f}", f"{est['var_y']:.4f}",
             f"[{ci['var_y'][0]:.4f}; {ci['var_y'][1]:.4f}]"),
            ("Cov(X,Y)", f"{theo['cov']:.4f}", f"{est['cov']:.4f}", "—"),
            ("r_xy", f"{theo['corr']:.4f}", f"{est['corr']:.4f}", "—"),
        ]
        for row in rows:
            self.table.insert("", "end", values=row)

    def _show_error(self, msg):
        """Показать сообщение об ошибке в области отчёта."""
        self.text.config(state=tk.NORMAL)
        self.text.delete("1.0", tk.END)
        self.text.insert(tk.END, msg)
        self.text.config(state=tk.DISABLED)

    def run(self):
        """Сгенерировать выборку, выполнить оценки и показать результат."""
        try:
            n = int(self.n_entry.get())
            if n < 50:
                raise ValueError("N должно быть не меньше 50")
        except ValueError as exc:
            self._show_error(f"Ошибка ввода: {exc}")
            return

        x, y = generate_continuous(n, seed=SEED)
        est = sample_stats_2d(x, y)
        theo = continuous_theoretical()
        ci = {
            "mean_x": conf_mean(x, GAMMA),
            "var_x": conf_var(x, GAMMA),
            "mean_y": conf_mean(y, GAMMA),
            "var_y": conf_var(y, GAMMA),
        }
        report = format_report(n, est, theo, ci)

        self.last_report = report
        self.last_fig = build_hist_figure(x, y)
        self.save_btn.config(state=tk.NORMAL)

        print_report(report)

        self._fill_table(theo, est, ci)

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
        report_path, image_path = save_artifacts(self.last_report, self.last_fig)
        self.text.config(state=tk.NORMAL)
        self.text.insert(tk.END, f"\nСохранено: {report_path}\n{image_path}\n")
        self.text.config(state=tk.DISABLED)


if __name__ == "__main__":
    root = tk.Tk()
    root.withdraw()
    Task1Window(root)
    root.mainloop()
