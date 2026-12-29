import random
import tkinter as tk
from tkinter import ttk
from generator import N, run_experiment


class Task4Window(tk.Toplevel):
    def __init__(self, master=None):
        super().__init__(master)
        self.title("Задание 4 — Полная группа событий")
        self.geometry("800x600")

        frame = ttk.Frame(self, padding=10)
        frame.pack(fill=tk.X)

        ttk.Label(frame, text="Вероятности (через запятую, сумма = 1):").pack(side=tk.LEFT)
        self.entry = ttk.Entry(frame, width=40)
        self.entry.insert(0, "0.2, 0.3, 0.5")
        self.entry.pack(side=tk.LEFT, padx=5)

        ttk.Button(frame, text="Запустить", command=self.run).pack(side=tk.LEFT, padx=10)

        self.result_var = tk.StringVar(value="Нажмите «Запустить»")
        ttk.Label(self, textvariable=self.result_var, padding=10, wraplength=750).pack(fill=tk.X)

        self.chart_frame = ttk.Frame(self)
        self.chart_frame.pack(fill=tk.BOTH, expand=True)

    def run(self):
        probs = [float(x.strip()) for x in self.entry.get().split(",") if x.strip()]
        k = len(probs)

        total = sum(probs)
        if abs(total - 1.0) > 1e-6:
            self.result_var.set(f"Ошибка: сумма вероятностей = {total:.6f}, должна быть 1.0")
            return

        cumulative = []
        s = 0
        for p in probs:
            cumulative.append(s)
            s += p

        def sampler():
            r = random.random()
            for idx in range(k):
                if r < cumulative[idx] + probs[idx]:
                    return idx
            return k - 1

        categories = list(range(k))
        theoretical = list(probs)

        for w in self.chart_frame.winfo_children():
            w.destroy()

        emp, _ = run_experiment(self.chart_frame, N, sampler, categories, theoretical,
                                f"Задание 4: полная группа из {k} событий")

        lines = [f"E{i}: частота={emp[i]:.5f}, теория={probs[i]:.5f}" for i in range(k)]
        self.result_var.set("   ".join(lines))
