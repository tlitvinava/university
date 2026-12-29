import tkinter as tk
import matplotlib
matplotlib.use("TkAgg")
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

N = 10 ** 6


def bar_chart(parent, categories, empirical, theoretical, title=""):
    fig = Figure(figsize=(max(6, len(categories) * 1.5), 4), dpi=100)
    ax = fig.add_subplot(111)

    x = list(range(len(categories)))
    width = 0.35

    ax.bar([i - width / 2 for i in x], empirical, width, label="Практика", color="#4a90d9")
    ax.bar([i + width / 2 for i in x], theoretical, width, label="Теория", color="#e8833a")

    ax.set_xticks(x)
    ax.set_xticklabels(categories, rotation=45 if len(categories) > 6 else 0, ha="right", fontsize=9)
    ax.set_ylabel("Вероятность / Частота")
    ax.set_title(title)
    ax.legend()
    fig.tight_layout()

    canvas = FigureCanvasTkAgg(fig, master=parent)
    canvas.draw()
    canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
    return canvas


def run_experiment(parent, n, sampler, categories, theoretical, title=""):
    counts = {c: 0 for c in categories}
    for _ in range(n):
        result = sampler()
        counts[result] += 1
    empirical = [counts[c] / n for c in categories]
    bar_chart(parent, categories, empirical, theoretical, title)
    return empirical, theoretical
