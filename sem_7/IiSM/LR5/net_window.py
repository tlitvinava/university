# -*- coding: utf-8 -*-
"""
net_window.py — графические окна лабораторной работы №5 «Сети Петри».

Содержит окна (по образцу графических оболочек ЛР1–ЛР4, только стандартная
библиотека tkinter):

  * NetWindow      — анализ одной сети (левой или правой): отрисовка структуры
                     сети и графа достижимости, таблица характеристик с
                     сравнением с теорией, текстовый отчёт, сохранение в файл.
  * ComparisonWindow — сводная таблица сравнения двух сетей.
"""
from __future__ import annotations

import os
import tkinter as tk
from tkinter import ttk, scrolledtext
from typing import Dict, Optional

import analysis
import canvas_draw
import networks
from petri_net import PetriNet


# --------------------------------------------------------------------- #
#  Вспомогательные функции
# --------------------------------------------------------------------- #
def parse_target(s: str) -> Dict[str, int]:
    """Разбор строки "p5=1,p1=2" в словарь маркировки."""
    result: Dict[str, int] = {}
    for part in s.split(","):
        part = part.strip()
        if not part:
            continue
        if "=" not in part:
            raise ValueError(f"Неверный формат: {part!r} (нужно место=число)")
        k, v = part.split("=", 1)
        result[k.strip()] = int(v.strip())
    return result


def format_target(d: Dict[str, int]) -> str:
    return ",".join(f"{k}={v}" for k, v in d.items())


def fmt(v) -> str:
    """Краткое текстовое представление значения для таблицы."""
    if isinstance(v, bool):
        return "да" if v else "нет"
    if v is None:
        return "—"
    return str(v)


# --------------------------------------------------------------------- #
#  Окно анализа одной сети
# --------------------------------------------------------------------- #
class NetWindow(tk.Toplevel):
    """Окно анализа сети Петри (левой или правой)."""

    def __init__(self, master=None, net_key: str = "left"):
        super().__init__(master)
        self.net_key = net_key
        self.net: PetriNet = networks.NETS[net_key]
        self.title(f"Сети Петри — {self.net.name}")
        self.geometry("1040x800")

        self.last_report = None

        self._build_inputs()
        self._build_body()
        self._build_report()

        self.run()  # сразу выполнить анализ с целевой маркировкой по умолчанию

    # ------------------------------------------------------------------ #
    #  Построение интерфейса
    # ------------------------------------------------------------------ #
    def _build_inputs(self):
        frame = ttk.LabelFrame(self, text="Исходные данные", padding=10)
        frame.pack(fill=tk.X, padx=10, pady=8)

        ttk.Label(frame, text="Целевая маркировка:").grid(row=0, column=0, sticky="e", padx=5)
        self.target_var = tk.StringVar(
            value=format_target(networks.DEFAULT_TARGETS[self.net_key]))
        self.target_entry = ttk.Entry(frame, textvariable=self.target_var, width=22)
        self.target_entry.grid(row=0, column=1, sticky="w", padx=5)

        ttk.Label(frame, text="(пример: p5=1  или  p6=2)").grid(
            row=0, column=2, sticky="w", padx=5)

        ttk.Button(frame, text="Рассчитать", command=self.run).grid(row=0, column=3, padx=12)
        self.save_btn = ttk.Button(frame, text="Сохранить отчёт", command=self.save,
                                   state=tk.DISABLED)
        self.save_btn.grid(row=0, column=4, padx=5)

    def _build_body(self):
        body = ttk.Frame(self)
        body.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        # слева — вкладки с рисунками (структура сети и граф достижимости)
        self.notebook = ttk.Notebook(body)
        self.notebook.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.net_tab = ttk.Frame(self.notebook)
        self.graph_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.net_tab, text="Структура сети")
        self.notebook.add(self.graph_tab, text="Граф достижимости")

        self.net_frame, self.net_canvas = self._scrolled_canvas(self.net_tab)
        self.net_frame.pack(fill=tk.BOTH, expand=True)
        self.graph_frame, self.graph_canvas = self._scrolled_canvas(self.graph_tab)
        self.graph_frame.pack(fill=tk.BOTH, expand=True)

        # справа — таблица характеристик
        table_frame = ttk.LabelFrame(body, text="Характеристики (получено / теория)",
                                     padding=5)
        table_frame.pack(side=tk.RIGHT, fill=tk.BOTH, padx=(5, 0))

        cols = ("prop", "computed", "expected", "match")
        self.tree = ttk.Treeview(table_frame, columns=cols, show="headings", height=22)
        self.tree.heading("prop", text="Показатель")
        self.tree.heading("computed", text="Получено")
        self.tree.heading("expected", text="Теория")
        self.tree.heading("match", text="Совпадение")
        self.tree.column("prop", width=200, anchor="w")
        self.tree.column("computed", width=110, anchor="center")
        self.tree.column("expected", width=110, anchor="center")
        self.tree.column("match", width=90, anchor="center")
        self.tree.pack(fill=tk.BOTH, expand=True)

    @staticmethod
    def _scrolled_canvas(parent):
        frame = ttk.Frame(parent)
        canvas = tk.Canvas(frame, bg="white")
        hbar = ttk.Scrollbar(frame, orient=tk.HORIZONTAL, command=canvas.xview)
        vbar = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=canvas.yview)
        canvas.config(xscrollcommand=hbar.set, yscrollcommand=vbar.set)
        canvas.grid(row=0, column=0, sticky="nsew")
        vbar.grid(row=0, column=1, sticky="ns")
        hbar.grid(row=1, column=0, sticky="ew")
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)
        return frame, canvas

    def _build_report(self):
        self.text = scrolledtext.ScrolledText(self, height=16, wrap=tk.WORD,
                                              font=("Consolas", 10))
        self.text.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))
        self.text.insert(tk.END, "Выполняется анализ…")
        self.text.config(state=tk.DISABLED)

    # ------------------------------------------------------------------ #
    #  Логика
    # ------------------------------------------------------------------ #
    def _set_report(self, msg: str):
        self.text.config(state=tk.NORMAL)
        self.text.delete("1.0", tk.END)
        self.text.insert(tk.END, msg)
        self.text.config(state=tk.DISABLED)

    def _fill_table(self, result):
        for item in self.tree.get_children():
            self.tree.delete(item)
        exp = self.net.expected

        def row(prop, computed, expected):
            if expected is None:
                match = "—"
            else:
                match = "✓" if computed == expected else "✗"
            self.tree.insert("", "end", values=(prop, fmt(computed), fmt(expected), match))

        row("Число мест", self.net.n_places, None)
        row("Число переходов", self.net.n_transitions, None)
        row("Число дуг", self.net.n_arcs, None)
        row("Достижимых маркировок", len(result.graph.nodes), exp.get("n_reachable"))
        row("Ограниченность", result.bounded, exp.get("bounded"))
        row("k-ограниченность", result.bound_k, exp.get("k"))
        row("Безопасность", result.safe, exp.get("safe"))
        row("Живость", result.live, exp.get("live"))
        row("Обратимость", result.reversible, exp.get("reversible"))
        row("Число тупиков", len(result.deadlock_markings), exp.get("n_deadlocks"))

    def run(self):
        """Прочитать целевую маркировку, выполнить анализ и обновить окно."""
        try:
            tgt = parse_target(self.target_var.get())
            unknown = [p for p in tgt if p not in self.net.places]
            if unknown:
                raise ValueError(f"неизвестные места: {', '.join(unknown)}")
            tgt = self.net.normalize(tgt)
        except ValueError as exc:
            self._set_report(f"Ошибка ввода целевой маркировки: {exc}")
            self.save_btn.config(state=tk.DISABLED)
            return

        result = analysis.analyze(self.net)
        self.result = result

        canvas_draw.draw_net(self.net_canvas, self.net, self.net_key)
        canvas_draw.draw_reachability_graph(self.graph_canvas, self.net, result.graph)
        self._fill_table(result)

        report = analysis.format_report(self.net, result, tgt, show_graph=False)
        self.last_report = report
        self.save_btn.config(state=tk.NORMAL)
        self._set_report(report)

    def save(self):
        """Сохранить отчёт в файл {left|right}_net_report.txt рядом со скриптом."""
        if self.last_report is None:
            return
        base_dir = os.path.dirname(os.path.abspath(__file__))
        path = os.path.join(base_dir, f"{self.net_key}_net_report.txt")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(self.last_report)
        self.text.config(state=tk.NORMAL)
        self.text.insert(tk.END, f"\nСохранено: {path}\n")
        self.text.config(state=tk.DISABLED)


# --------------------------------------------------------------------- #
#  Окно сравнения двух сетей
# --------------------------------------------------------------------- #
class ComparisonWindow(tk.Toplevel):
    """Сводная таблица сравнения левой и правой сетей."""

    def __init__(self, master=None):
        super().__init__(master)
        self.title("Сети Петри — сравнение двух сетей")
        self.geometry("820x620")

        ttk.Label(self, text="Сравнение характеристик левой и правой сетей",
                  font=("Arial", 12, "bold"), padding=10).pack()

        cols = ("prop", "left", "right")
        self.tree = ttk.Treeview(self, columns=cols, show="headings")
        self.tree.heading("prop", text="Характеристика")
        self.tree.heading("left", text="Левая сеть")
        self.tree.heading("right", text="Правая сеть")
        self.tree.column("prop", width=250, anchor="w")
        self.tree.column("left", width=230, anchor="center")
        self.tree.column("right", width=230, anchor="center")
        self.tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        self.text = scrolledtext.ScrolledText(self, height=12, wrap=tk.WORD,
                                              font=("Consolas", 10))
        self.text.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

        self._fill()

    @staticmethod
    def _parallel_str(result):
        if not result.commuting_pairs:
            return "нет"
        return ", ".join(f"{a}∥{b}" for a, b in sorted(result.commuting_pairs))

    def _fill(self):
        L = analysis.analyze(networks.LEFT_NET)
        R = analysis.analyze(networks.RIGHT_NET)
        ln, rn = networks.LEFT_NET, networks.RIGHT_NET

        rows = [
            ("Число мест", ln.n_places, rn.n_places),
            ("Число переходов", ln.n_transitions, rn.n_transitions),
            ("Число дуг", ln.n_arcs, rn.n_arcs),
            ("Достижимых маркировок", len(L.graph.nodes), len(R.graph.nodes)),
            ("Ограниченность", fmt(L.bounded), fmt(R.bounded)),
            ("k-ограниченность", fmt(L.bound_k), fmt(R.bound_k)),
            ("Безопасность", fmt(L.safe), fmt(R.safe)),
            ("Живость", fmt(L.live), fmt(R.live)),
            ("Обратимость", fmt(L.reversible), fmt(R.reversible)),
            ("Число тупиков", len(L.deadlock_markings), len(R.deadlock_markings)),
            ("Обыкновенная", fmt(ln.is_ordinary()), fmt(rn.is_ordinary())),
            ("Чистая", fmt(ln.is_pure()), fmt(rn.is_pure())),
            ("State machine", fmt(ln.is_state_machine()), fmt(rn.is_state_machine())),
            ("Marked graph", fmt(ln.is_marked_graph()), fmt(rn.is_marked_graph())),
            ("Свободного выбора", fmt(ln.is_free_choice()), fmt(rn.is_free_choice())),
            ("Параллельные пары", self._parallel_str(L), self._parallel_str(R)),
        ]
        for row in rows:
            self.tree.insert("", "end", values=row)

        lines = [
            "Выводы:",
            "",
            "• Левая сеть — marked graph (T-граф): безопасная, ограниченная, живая, "
            "обратимая, без тупиков; переходы a и b срабатывают параллельно.",
            "",
            "• Правая сеть — свободного выбора, но НЕ marked graph: 2-ограниченная, "
            "не безопасная, не живая, не обратимая; есть тупик {p6=2}; параллельны t2 и t3.",
            "",
            "• Обе сети обыкновенные и чистые; структурных конфликтов нет.",
        ]
        self.text.insert(tk.END, "\n".join(lines))
        self.text.config(state=tk.DISABLED)


if __name__ == "__main__":
    root = tk.Tk()
    root.withdraw()
    NetWindow(root, "left")
    root.mainloop()
