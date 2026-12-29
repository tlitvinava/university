import random
import tkinter as tk
from tkinter import ttk
from generator import N, run_experiment


class Task3Window(tk.Toplevel):
    def __init__(self, master=None):
        super().__init__(master)
        self.title("Задание 3 — Сложное событие (зависимые A и B)")
        self.geometry("800x600")

        frame = ttk.Frame(self, padding=10)
        frame.pack(fill=tk.X)

        ttk.Label(frame, text="P(A):").pack(side=tk.LEFT)
        self.pa_var = tk.DoubleVar(value=0.5)
        ttk.Entry(frame, textvariable=self.pa_var, width=8).pack(side=tk.LEFT, padx=5)

        ttk.Label(frame, text="P(B|A):").pack(side=tk.LEFT)
        self.pba_var = tk.DoubleVar(value=0.5)
        ttk.Entry(frame, textvariable=self.pba_var, width=8).pack(side=tk.LEFT, padx=5)

        ttk.Button(frame, text="Запустить", command=self.run).pack(side=tk.LEFT, padx=10)

        self.result_var = tk.StringVar(value="Нажмите «Запустить»")
        ttk.Label(self, textvariable=self.result_var, padding=10, wraplength=750).pack(fill=tk.X)

        self.chart_frame = ttk.Frame(self)
        self.chart_frame.pack(fill=tk.BOTH, expand=True)

    def run(self):
        pa = self.pa_var.get()
        pba = self.pba_var.get()

        pAB = pa * pba
        pA_notB = pa * (1 - pba)
        p_notAB = (1 - pa) * (1 - pba)
        p_notA_notB = (1 - pa) * pba

        probs = [pAB, pA_notB, p_notAB, p_notA_notB]
        labels = ["AB", "A¬B", "¬AB", "¬A¬B"]

        cumulative = []
        s = 0
        for p in probs:
            cumulative.append(s)
            s += p

        def sampler():
            r = random.random()
            for idx in range(4):
                if r < cumulative[idx] + probs[idx]:
                    return labels[idx]
            return labels[3]

        for w in self.chart_frame.winfo_children():
            w.destroy()

        emp, _ = run_experiment(self.chart_frame, N, sampler, labels, probs,
                                f"Задание 3: P(A)={pa:.3f}, P(B|A)={pba:.3f}")

        lines = [f"{labels[i]}: частота={emp[i]:.5f}, теория={probs[i]:.5f}" for i in range(4)]
        self.result_var.set("   ".join(lines))
