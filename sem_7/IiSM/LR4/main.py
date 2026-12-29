"""Лабораторная работа №4 — главный файл запуска.

Лаунчер графического интерфейса: открывает окно задачи 18
(по образцу лабораторных работ №1–№3).

Запуск:
    python main.py

Консольный вариант без графики доступен в файле cli.py:
    python cli.py
"""

import tkinter as tk
from tkinter import ttk

from task18_window import Task18Window


class MainWindow(tk.Tk):
    """Главное окно выбора задания."""

    def __init__(self):
        super().__init__()
        self.title("ЛР4 — Системы массового обслуживания")
        self.geometry("560x280")

        ttk.Label(self,
                  text="Лабораторная работа №4\nСистемы массового обслуживания "
                       "(СМО)",
                  font=("Arial", 13), padding=20, justify=tk.CENTER).pack()

        btn_frame = ttk.Frame(self, padding=10)
        btn_frame.pack(fill=tk.BOTH, expand=True)

        ttk.Button(btn_frame,
                   text="Задача 18 — Сравнение M/M/c и объединённой M/M/1",
                   command=lambda: Task18Window(self)).pack(fill=tk.X, pady=3)


if __name__ == "__main__":
    app = MainWindow()
    app.mainloop()
