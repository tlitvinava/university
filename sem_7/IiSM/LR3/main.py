"""Лабораторная работа №3 — главный файл запуска.

Установка зависимостей:
    pip install matplotlib numpy scipy pandas

Лаунчер графического интерфейса: открывает окна заданий 1 и 2
(по образцу лабораторных работ №1 и №2).
"""

import tkinter as tk
from tkinter import ttk

from task1_continuous import Task1Window
from task2_discrete import Task2Window


class MainWindow(tk.Tk):
    """Главное окно выбора задания."""

    def __init__(self):
        super().__init__()
        self.title("ЛР3 — Двумерные случайные величины")
        self.geometry("520x280")

        ttk.Label(self,
                  text="Лабораторная работа №3\nДвумерные случайные величины "
                       "(непрерывная и дискретная)",
                  font=("Arial", 13), padding=20, justify=tk.CENTER).pack()

        btn_frame = ttk.Frame(self, padding=10)
        btn_frame.pack(fill=tk.BOTH, expand=True)

        ttk.Button(btn_frame,
                   text="Задание 1 — Непрерывная двумерная СВ",
                   command=lambda: Task1Window(self)).pack(fill=tk.X, pady=3)
        ttk.Button(btn_frame,
                   text="Задание 2 — Дискретная двумерная СВ",
                   command=lambda: Task2Window(self)).pack(fill=tk.X, pady=3)


if __name__ == "__main__":
    app = MainWindow()
    app.mainloop()
