# -*- coding: utf-8 -*-
"""Лабораторная работа №5 — главный файл запуска.

Лаунчер графического интерфейса (по образцу лабораторных работ №1–№4):
открывает окна анализа левой и правой сетей Петри и окно их сравнения.

Запуск:
    python main.py

Консольный вариант без графики доступен в файле cli.py:
    python cli.py
"""

import tkinter as tk
from tkinter import ttk

from net_window import ComparisonWindow, NetWindow


class MainWindow(tk.Tk):
    """Главное окно выбора задания."""

    def __init__(self):
        super().__init__()
        self.title("ЛР5 — Сети Петри")
        self.geometry("560x300")

        ttk.Label(self,
                  text="Лабораторная работа №5\nСети Петри",
                  font=("Arial", 14), padding=20, justify=tk.CENTER).pack()

        btn_frame = ttk.Frame(self, padding=10)
        btn_frame.pack(fill=tk.BOTH, expand=True)

        ttk.Button(btn_frame,
                   text="Левая сеть (p1..p5, переходы a, b, c, d) — анализ",
                   command=lambda: NetWindow(self, "left")).pack(fill=tk.X, pady=3)

        ttk.Button(btn_frame,
                   text="Правая сеть (p1..p6, переходы t1..t4) — анализ",
                   command=lambda: NetWindow(self, "right")).pack(fill=tk.X, pady=3)

        ttk.Button(btn_frame,
                   text="Сравнение двух сетей",
                   command=lambda: ComparisonWindow(self)).pack(fill=tk.X, pady=3)


if __name__ == "__main__":
    app = MainWindow()
    app.mainloop()
