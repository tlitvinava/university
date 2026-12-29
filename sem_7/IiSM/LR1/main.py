import tkinter as tk
from tkinter import ttk

from task1_simple import Task1Window
from task2_complex import Task2Window
from task3_dependent import Task3Window
from task4_complete import Task4Window


class MainWindow(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("ЛР1 — Случайные события и их имитация")
        self.geometry("500x300")

        ttk.Label(self, text="Лабораторная работа №1\nСлучайные события и их имитация",
                  font=("Arial", 14), padding=20).pack()

        btn_frame = ttk.Frame(self, padding=10)
        btn_frame.pack(fill=tk.BOTH, expand=True)

        ttk.Button(btn_frame, text="Задание 1 — Простое событие",
                   command=lambda: Task1Window(self)).pack(fill=tk.X, pady=3)
        ttk.Button(btn_frame, text="Задание 2 — Независимые события",
                   command=lambda: Task2Window(self)).pack(fill=tk.X, pady=3)
        ttk.Button(btn_frame, text="Задание 3 — Зависимые события A и B",
                   command=lambda: Task3Window(self)).pack(fill=tk.X, pady=3)
        ttk.Button(btn_frame, text="Задание 4 — Полная группа событий",
                   command=lambda: Task4Window(self)).pack(fill=tk.X, pady=3)


if __name__ == "__main__":
    app = MainWindow()
    app.mainloop()
