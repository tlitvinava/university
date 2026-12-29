"""Лабораторная работа №3, задание 2.

Двумерная дискретная случайная величина (ДСВ).

Установка зависимостей:
    pip install matplotlib numpy scipy pandas

Пользователь задаёт матрицу вероятностей P (3x3 или 4x4). Программа:
  - генерирует выборку методом накопленных сумм;
  - проверяет независимость (сравнивает P_ij и p_i * q_j);
  - строит условные распределения P(X|Y) и P(Y|X);
  - считает характеристики и доверительные интервалы.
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

try:
    import pandas as pd
    _HAS_PANDAS = True
except ImportError:
    pd = None
    _HAS_PANDAS = False

from math_core import (
    GAMMA, SEED,
    validate_P, marginals, generate_discrete,
    discrete_theoretical, sample_stats_2d, conf_mean,
    check_independence, conditional_tables,
)

# Примеры валидных матриц (сумма всех вероятностей равна 1, величины зависимы).
EXAMPLES = {
    3: [[0.15, 0.10, 0.05],
        [0.05, 0.20, 0.15],
        [0.10, 0.10, 0.10]],
    4: [[0.08, 0.07, 0.05, 0.05],
        [0.05, 0.09, 0.06, 0.05],
        [0.06, 0.05, 0.08, 0.06],
        [0.06, 0.04, 0.06, 0.09]],
}


def print_report(report):
    """Вывести отчёт в консоль (UTF-8, чтобы не падать на кириллице в cp1251)."""
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    print(report)


def _table_str(data, index, columns):
    """Сформировать текстовую таблицу (через pandas либо вручную)."""
    if _HAS_PANDAS:
        return pd.DataFrame(data, index=index, columns=columns).to_string()
    header = "".rjust(8) + "".join(c.rjust(10) for c in columns)
    lines = [header]
    for r, name in enumerate(index):
        lines.append(name.rjust(8) + "".join(f"{v:.4f}".rjust(10) for v in data[r]))
    return "\n".join(lines)


def build_bar_figure(x_sample, y_sample, px, qy):
    """Столбчатые диаграммы маргинальных распределений X и Y."""
    k = len(px)
    cats = [str(i + 1) for i in range(k)]
    xpos = np.arange(k)
    width = 0.35

    fig = Figure(figsize=(9, 4.2), dpi=100)

    ax1 = fig.add_subplot(121)
    freq_x = np.array([np.mean(x_sample == i + 1) for i in range(k)])
    ax1.bar(xpos - width / 2, px, width, label="Теория", color="#e8833a")
    ax1.bar(xpos + width / 2, freq_x, width, label="Выборка", color="#4a90d9")
    ax1.set_xticks(xpos)
    ax1.set_xticklabels(cats)
    ax1.set_xlabel("Значения X")
    ax1.set_ylabel("Вероятность / Частота")
    ax1.set_title("Маргинальное распределение X")
    ax1.legend()

    ax2 = fig.add_subplot(122)
    freq_y = np.array([np.mean(y_sample == j + 1) for j in range(k)])
    ax2.bar(xpos - width / 2, qy, width, label="Теория", color="#e8833a")
    ax2.bar(xpos + width / 2, freq_y, width, label="Выборка", color="#4a90d9")
    ax2.set_xticks(xpos)
    ax2.set_xticklabels(cats)
    ax2.set_xlabel("Значения Y")
    ax2.set_ylabel("Вероятность / Частота")
    ax2.set_title("Маргинальное распределение Y")
    ax2.legend()

    fig.tight_layout()
    return fig


def format_report(n, P, theo, est, indep, diff, px, qy, p_xgy, p_ygx,
                  ci_x, ci_y):
    """Сформировать текстовый отчёт по результатам исследования ДСВ."""
    k = P.shape[0]
    df_P = _table_str(P,
                      [f"X={i + 1}" for i in range(k)],
                      [f"Y={j + 1}" for j in range(k)])
    df_xgy = _table_str(p_xgy,
                        [f"X={i + 1}" for i in range(k)],
                        [f"Y={j + 1}" for j in range(k)])
    df_ygx = _table_str(p_ygx.T,
                        [f"Y={j + 1}" for j in range(k)],
                        [f"X={i + 1}" for i in range(k)])

    lines = [
        f"=== ЗАДАНИЕ 2: Двумерная дискретная СВ ({k}x{k}) ===",
        f"N = {n}",
        "",
        "--- Матрица вероятностей P ---",
        df_P,
        "",
        "--- Маргинальные распределения ---",
        f"p_X = {np.round(px, 4)}",
        f"q_Y = {np.round(qy, 4)}",
        "",
        "--- Проверка независимости ---",
        f"max|P_ij - p_i*q_j| = {diff:.6f}",
        "Вывод: " + ("НЕЗАВИСИМЫ" if indep else "ЗАВИСИМЫ"),
        "",
        "--- Условные распределения P(X|Y) ---",
        df_xgy,
        "",
        "--- Условные распределения P(Y|X) ---",
        df_ygx,
        "",
        "--- Точечные оценки и теория ---",
        f"E[X]:      {est['mean_x']:.4f}   (теория: {theo['mean_x']:.4f})",
        f"Var(X):    {est['var_x']:.4f}   (теория: {theo['var_x']:.4f})",
        f"E[Y]:      {est['mean_y']:.4f}   (теория: {theo['mean_y']:.4f})",
        f"Var(Y):    {est['var_y']:.4f}   (теория: {theo['var_y']:.4f})",
        f"Cov(X,Y):  {est['cov']:.4f}   (теория: {theo['cov']:.4f})",
        f"r_xy:      {est['corr']:.4f}   (теория: {theo['corr']:.4f})",
        "",
        f"--- ДИ для мат. ожиданий (уровень доверия {GAMMA}) ---",
        f"E[X]:  [{ci_x[0]:.4f}, {ci_x[1]:.4f}]",
        f"E[Y]:  [{ci_y[0]:.4f}, {ci_y[1]:.4f}]",
        "",
    ]
    return "\n".join(lines)


def save_artifacts(report, fig, base_dir=None):
    """Сохранить отчёт task2_report.txt и диаграмму PNG в каталог скрипта."""
    if base_dir is None:
        base_dir = os.path.dirname(os.path.abspath(__file__))
    report_path = os.path.join(base_dir, "task2_report.txt")
    image_path = os.path.join(base_dir, "hist_discrete_2d.png")
    with open(report_path, "w", encoding="utf-8") as fh:
        fh.write(report)
    fig.savefig(image_path, dpi=120, bbox_inches="tight")
    return report_path, image_path


class Task2Window(tk.Toplevel):
    """Окно задания 2: генерация ДСВ и статистическое исследование."""

    def __init__(self, master=None):
        super().__init__(master)
        self.title("Задание 2 — Дискретная двумерная СВ")
        self.geometry("980x860")

        self.matrix_size = 3
        self.entries = []
        self.last_fig = None
        self.last_report = None

        # --- строка управления ---
        frame = ttk.Frame(self, padding=10)
        frame.pack(fill=tk.X)

        ttk.Label(frame, text="Размер:").pack(side=tk.LEFT)
        self.size_var = tk.StringVar(value="3x3")
        size_box = ttk.Combobox(frame, textvariable=self.size_var,
                                values=["3x3", "4x4"], state="readonly", width=6)
        size_box.pack(side=tk.LEFT, padx=5)
        size_box.bind("<<ComboboxSelected>>", self._on_size_change)

        ttk.Label(frame, text="N:").pack(side=tk.LEFT, padx=(10, 2))
        self.n_entry = ttk.Entry(frame, width=8)
        self.n_entry.insert(0, "1000")
        self.n_entry.pack(side=tk.LEFT)

        ttk.Button(frame, text="Заполнить примером",
                   command=self._fill_example).pack(side=tk.LEFT, padx=10)
        ttk.Button(frame, text="Сгенерировать и рассчитать",
                   command=self.run).pack(side=tk.LEFT, padx=5)
        self.save_btn = ttk.Button(frame, text="Сохранить отчёт",
                                   command=self.save, state=tk.DISABLED)
        self.save_btn.pack(side=tk.LEFT, padx=5)

        # --- матрица вероятностей ---
        self.matrix_frame = ttk.LabelFrame(self, text="Матрица вероятностей P",
                                           padding=10)
        self.matrix_frame.pack(fill=tk.X, padx=10, pady=5)
        self._rebuild_matrix(self.matrix_size)

        # --- вывод о независимости ---
        self.indep_var = tk.StringVar(value="")
        ttk.Label(self, textvariable=self.indep_var,
                  font=("Arial", 11, "bold")).pack(anchor="w", padx=15)

        # --- условные распределения ---
        self.cond_frame = ttk.Frame(self)
        self.cond_frame.pack(fill=tk.X, padx=10, pady=5)

        # --- таблица характеристик ---
        table_frame = ttk.LabelFrame(self, text="Характеристики", padding=5)
        table_frame.pack(fill=tk.X, padx=10, pady=5)
        self.table = self._build_table(table_frame)
        self.table.pack(fill=tk.X)

        # --- график ---
        self.chart_frame = ttk.Frame(self)
        self.chart_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 5))

        # --- текстовый отчёт ---
        self.text = scrolledtext.ScrolledText(self, height=12, wrap=tk.WORD,
                                              font=("Consolas", 10))
        self.text.pack(fill=tk.X, padx=10, pady=(0, 10))
        self.text.insert(tk.END, "Заполните матрицу и нажмите «Сгенерировать и рассчитать»")
        self.text.config(state=tk.DISABLED)

    # ------------------------------------------------------------------ #
    # Работа с матрицей ввода
    # ------------------------------------------------------------------ #
    def _on_size_change(self, event=None):
        """Перестроить матрицу при смене размера."""
        size = int(self.size_var.get()[0])
        self._rebuild_matrix(size)

    def _rebuild_matrix(self, size, fill_example=True):
        """Создать сетку полей ввода нужного размера."""
        self.matrix_size = size
        for w in self.matrix_frame.winfo_children():
            w.destroy()
        example = EXAMPLES[size]
        self.entries = []

        for j in range(size):
            ttk.Label(self.matrix_frame, text=f"Y={j + 1}",
                      font=("Arial", 9, "bold")).grid(row=0, column=j + 1, padx=2)
        for i in range(size):
            ttk.Label(self.matrix_frame, text=f"X={i + 1}",
                      font=("Arial", 9, "bold")).grid(row=i + 1, column=0, padx=2)
            row_entries = []
            for j in range(size):
                e = ttk.Entry(self.matrix_frame, width=8, justify="center")
                e.grid(row=i + 1, column=j + 1, padx=2, pady=2)
                if fill_example:
                    e.insert(0, f"{example[i][j]:.3f}")
                row_entries.append(e)
            self.entries.append(row_entries)

    def _fill_example(self):
        """Заполнить матрицу валидным примером."""
        self._rebuild_matrix(self.matrix_size, fill_example=True)

    def _read_matrix(self):
        """Считать матрицу вероятностей из полей ввода."""
        k = self.matrix_size
        P = np.zeros((k, k))
        for i in range(k):
            for j in range(k):
                text = self.entries[i][j].get().strip().replace(",", ".")
                if text == "":
                    raise ValueError(f"Пустая ячейка (строка {i + 1}, столбец {j + 1})")
                try:
                    P[i, j] = float(text)
                except ValueError:
                    raise ValueError(f"Некорректное число (строка {i + 1}, столбец {j + 1})")
        return P

    # ------------------------------------------------------------------ #
    # Таблицы
    # ------------------------------------------------------------------ #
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

    def _fill_table(self, theo, est, ci_x, ci_y):
        """Заполнить таблицу характеристик рассчитанными значениями."""
        for item in self.table.get_children():
            self.table.delete(item)
        rows = [
            ("E[X]", f"{theo['mean_x']:.4f}", f"{est['mean_x']:.4f}",
             f"[{ci_x[0]:.4f}; {ci_x[1]:.4f}]"),
            ("Var(X)", f"{theo['var_x']:.4f}", f"{est['var_x']:.4f}", "—"),
            ("E[Y]", f"{theo['mean_y']:.4f}", f"{est['mean_y']:.4f}",
             f"[{ci_y[0]:.4f}; {ci_y[1]:.4f}]"),
            ("Var(Y)", f"{theo['var_y']:.4f}", f"{est['var_y']:.4f}", "—"),
            ("Cov(X,Y)", f"{theo['cov']:.4f}", f"{est['cov']:.4f}", "—"),
            ("r_xy", f"{theo['corr']:.4f}", f"{est['corr']:.4f}", "—"),
        ]
        for row in rows:
            self.table.insert("", "end", values=row)

    def _make_labeled_tree(self, parent, row_names, col_names, data):
        """Создать таблицу с подписями строк и столбцов по 2D-массиву data."""
        cols = ["row"] + [f"c{i}" for i in range(len(col_names))]
        tree = ttk.Treeview(parent, columns=cols, show="headings",
                            height=len(row_names))
        tree.heading("row", text="")
        tree.column("row", width=70, anchor="w")
        for i, name in enumerate(col_names):
            tree.heading(f"c{i}", text=name)
            tree.column(f"c{i}", width=70, anchor="center")
        for r, rname in enumerate(row_names):
            values = [rname] + [f"{data[r, c]:.4f}" for c in range(len(col_names))]
            tree.insert("", "end", values=values)
        return tree

    def _fill_cond_tables(self, p_xgy, p_ygx):
        """Показать таблицы условных распределений P(X|Y) и P(Y|X)."""
        k = p_xgy.shape[0]
        for w in self.cond_frame.winfo_children():
            w.destroy()

        lf1 = ttk.LabelFrame(self.cond_frame, text="Условное распределение P(X|Y)",
                             padding=5)
        lf1.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))
        self._make_labeled_tree(lf1,
                                [f"X={i + 1}" for i in range(k)],
                                [f"Y={j + 1}" for j in range(k)],
                                p_xgy).pack(fill=tk.BOTH, expand=True)

        lf2 = ttk.LabelFrame(self.cond_frame, text="Условное распределение P(Y|X)",
                             padding=5)
        lf2.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(5, 0))
        self._make_labeled_tree(lf2,
                                [f"Y={j + 1}" for j in range(k)],
                                [f"X={i + 1}" for i in range(k)],
                                p_ygx.T).pack(fill=tk.BOTH, expand=True)

    # ------------------------------------------------------------------ #
    # Запуск расчёта
    # ------------------------------------------------------------------ #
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
            P = validate_P(self._read_matrix())
        except ValueError as exc:
            self._show_error(f"Ошибка ввода: {exc}")
            return

        k = P.shape[0]
        x_sample, y_sample = generate_discrete(P, n, seed=SEED)
        theo = discrete_theoretical(P)
        est = sample_stats_2d(x_sample, y_sample)
        indep, diff = check_independence(P)

        px, qy = marginals(P)
        p_xgy, p_ygx = conditional_tables(P)
        ci_x = conf_mean(x_sample, GAMMA)
        ci_y = conf_mean(y_sample, GAMMA)

        report = format_report(n, P, theo, est, indep, diff,
                               px, qy, p_xgy, p_ygx, ci_x, ci_y)

        self.last_report = report
        self.last_fig = build_bar_figure(x_sample, y_sample, px, qy)
        self.save_btn.config(state=tk.NORMAL)

        print_report(report)

        self.indep_var.set("Вывод: " + ("НЕЗАВИСИМЫ" if indep else "ЗАВИСИМЫ"))

        self._fill_table(theo, est, ci_x, ci_y)
        self._fill_cond_tables(p_xgy, p_ygx)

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
        report_path, image_path = save_artifacts(self.last_report, self.last_fig)
        self.text.config(state=tk.NORMAL)
        self.text.insert(tk.END, f"\nСохранено: {report_path}\n{image_path}\n")
        self.text.config(state=tk.DISABLED)


if __name__ == "__main__":
    root = tk.Tk()
    root.withdraw()
    Task2Window(root)
    root.mainloop()
