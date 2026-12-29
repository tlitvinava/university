import random
import tkinter as tk
from tkinter import ttk
import matplotlib
matplotlib.use("TkAgg")
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from generator import N


class Task2Window(tk.Toplevel):
    def __init__(self, master=None):
        super().__init__(master)
        self.title("Задание 2 — Сложное событие (независимые)")
        self.geometry("800x600")

        frame = ttk.Frame(self, padding=10)
        frame.pack(fill=tk.X)

        ttk.Label(frame, text="Вероятности (через запятую):").pack(side=tk.LEFT)
        self.entry = ttk.Entry(frame, width=40)
        self.entry.insert(0, "0.3, 0.5, 0.8")
        self.entry.pack(side=tk.LEFT, padx=5)

        ttk.Button(frame, text="Запустить", command=self.run).pack(side=tk.LEFT, padx=10)

        self.result_var = tk.StringVar(value="Нажмите «Запустить»")
        ttk.Label(self, textvariable=self.result_var, padding=10, wraplength=750).pack(fill=tk.X)

        self.chart_frame = ttk.Frame(self)
        self.chart_frame.pack(fill=tk.BOTH, expand=True)

    def run(self):
        probs = [float(x.strip()) for x in self.entry.get().split(",") if x.strip()]
        k = len(probs)

        true_counts = [0] * k
        for _ in range(N):
            for i in range(k):
                if random.random() < probs[i]:
                    true_counts[i] += 1

        emp_true = [true_counts[i] / N for i in range(k)]
        emp_false = [1 - t for t in emp_true]

        for w in self.chart_frame.winfo_children():
            w.destroy()

        fig = Figure(figsize=(max(6, k * 1.5), 4), dpi=100)
        ax = fig.add_subplot(111)

        x = list(range(k))
        width = 0.35

        ax.bar([i - width / 2 for i in x], emp_true, width, label="Практика (True)", color="#4a90d9")
        ax.bar([i + width / 2 for i in x], probs, width, label="Теория (True)", color="#e8833a")

        ax.set_xticks(x)
        ax.set_xticklabels([f"E{i}\np={probs[i]}" for i in range(k)])
        ax.set_ylabel("Вероятность / Частота")
        ax.set_title(f"Задание 2: {k} независимых событий")
        ax.legend()
        fig.tight_layout()

        canvas = FigureCanvasTkAgg(fig, master=self.chart_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        lines = []
        for i in range(k):
            lines.append(f"E{i}: True частота={emp_true[i]:.5f}, теория={probs[i]:.5f}")
        self.result_var.set("   ".join(lines))
