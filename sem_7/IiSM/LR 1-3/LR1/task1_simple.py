import random
import tkinter as tk
from tkinter import ttk
from generator import N, run_experiment


class Task1Window(tk.Toplevel):
    def __init__(self, master=None):
        super().__init__(master)
        self.title("Задание 1 — Простое случайное событие")
        self.geometry("700x550")

        frame = ttk.Frame(self, padding=10)
        frame.pack(fill=tk.X)

        ttk.Label(frame, text="Вероятность p:").pack(side=tk.LEFT)
        self.p_var = tk.DoubleVar(value=0.5)
        self.p_scale = ttk.Scale(frame, from_=0.0, to=1.0, variable=self.p_var, orient=tk.HORIZONTAL, length=300)
        self.p_scale.pack(side=tk.LEFT, padx=5)
        self.p_label = ttk.Label(frame, textvariable=self.p_var, width=6)
        self.p_label.pack(side=tk.LEFT)

        ttk.Button(frame, text="Запустить", command=self.run).pack(side=tk.LEFT, padx=10)

        self.result_var = tk.StringVar(value="Нажмите «Запустить»")
        ttk.Label(self, textvariable=self.result_var, padding=10).pack(fill=tk.X)

        self.chart_frame = ttk.Frame(self)
        self.chart_frame.pack(fill=tk.BOTH, expand=True)

    def run(self):
        p = self.p_var.get()

        def sampler():
            return "True" if random.random() < p else "False"

        categories = ["True", "False"]
        theoretical = [p, 1 - p]

        for w in self.chart_frame.winfo_children():
            w.destroy()

        emp, _ = run_experiment(self.chart_frame, N, sampler, categories, theoretical,
                                f"Задание 1: p = {p:.3f}")

        self.result_var.set(
            f"Частота True: {emp[0]:.5f}  |  Теория: {p:.5f}   "
            f"Частота False: {emp[1]:.5f}  |  Теория: {1 - p:.5f}"
        )
