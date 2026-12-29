"""
Первичный просмотр реальных сигналов MotionSense по четырём классам.
Сохраняет примеры окон в reports/figures/explore_real_signals.png.
"""
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent))
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from src.data_loader import LABELS, load_motionsense

FIG = Path(__file__).resolve().parent.parent / "reports" / "figures"
FIG.mkdir(parents=True, exist_ok=True)

X, y, subjects = load_motionsense()
print("Окна:", X.shape, "Испытуемых:", len(np.unique(subjects)))
print("Классы:", {c: int((y == c).sum()) for c in LABELS})

fig, axes = plt.subplots(4, 1, figsize=(10, 8), sharex=True)
for ax, cls in zip(axes, LABELS):
    i = np.where(y == cls)[0][0]
    ax.plot(X[i, :, 0], label="X")
    ax.plot(X[i, :, 1], label="Y")
    ax.plot(X[i, :, 2], label="Z")
    ax.set_title(f"real {cls} (subject {subjects[i]})")
    ax.legend(loc="upper right")
plt.tight_layout()
out = FIG / "explore_real_signals.png"
plt.savefig(out, dpi=150)
print(f"Figure saved -> {out}")