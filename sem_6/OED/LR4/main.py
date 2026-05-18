import matplotlib
matplotlib. use('Agg')

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy import stats

df = pd.read_csv("data.csv")

print(f"Размер выборки n = {len(df)}")

if len(df) < 40:
    raise ValueError("Ошибка: выборка должна содержать n >= 40 наблюдений.")
df = df.drop(columns=['Country'])

Y_col = "Salary_Wage"
X_cols = [col for col in df.columns if col != Y_col]

print(f"\nЭндогенная переменная (Y): {Y_col}")
print(f"Экзогенные переменные (X): {X_cols}")

n = len(df)

def partial_correlation(df, x_col, y_col, control_cols):
    if not control_cols:
        return df[x_col].corr(df[y_col])
    
    from numpy.linalg import lstsq
    
    X_control = df[control_cols].values
    ones = np.ones((len(X_control), 1))
    X_design = np.hstack([ones, X_control])
    
    y_vals = df[y_col].values
    beta_y, _, _, _ = lstsq(X_design, y_vals, rcond=None)
    residuals_y = y_vals - X_design @ beta_y
    
    x_vals = df[x_col].values
    beta_x, _, _, _ = lstsq(X_design, x_vals, rcond=None)
    residuals_x = x_vals - X_design @ beta_x
    
    return np.corrcoef(residuals_x, residuals_y)[0, 1]

print("ЭТАП 1: Расчет частных коэффициентов корреляции")

partial_corrs = {}
for x_col in X_cols:
    other_cols = [c for c in X_cols if c != x_col]
    pc = partial_correlation(df, x_col, Y_col, other_cols)
    partial_corrs[x_col] = pc
    print(f"{x_col}: r_xy.others = {pc:.4f}")

sorted_pc = sorted(partial_corrs.items(), key=lambda x: abs(x[1]), reverse=True)
print("\n--- Ранжирование по |частная корреляция| ---")
for col, val in sorted_pc:
    print(f"{col}: |r| = {abs(val):.4f}")

best_x = sorted_pc[0][0]
best_pc = sorted_pc[0][1]
print(f"\n>>> Фактор с макс частной корреляцией: {best_x} (r = {best_pc:.4f})")

print("ЭТАП 2: Парная линейная регрессия")

X = df[best_x].values
Y = df[Y_col].values

X_mean = np.mean(X)
Y_mean = np.mean(Y)

b = np.sum((X - X_mean) * (Y - Y_mean)) / np.sum((X - X_mean)**2)
a = Y_mean - b * X_mean

print(f"\nУравнение регрессии:")
print(f"Y = {a:.4f} + {b:.4f} * {best_x}")

SST = np.sum((Y - Y_mean)**2)
SSR = np.sum((a + b * X - Y_mean)**2)
SSE = np.sum((Y - (a + b * X))**2)

R2 = SSR / SST
R = np.sqrt(R2)

print(f"\nКоэффициент детерминации: R^2 = {R2:.4f}")
print(f"Коэффициент корреляции: R = {R:.4f}")

n_par = 2
dof = n - n_par
MSR = SSR / (n_par - 1)
MSE = SSE / dof
F = MSR / MSE

print(f"\nF-критерий: F = {F:.4f}")
print(f"p-value: {1 - stats.f.cdf(F, n_par - 1, dof):.4e}")

s_err = np.sqrt(MSE)
print(f"Стандартная ошибка: S = {s_err:.4f}")

X_mean_arr = np.array([X.mean()])
X_dev = X - X.mean()
SE_b = s_err / np.sqrt(np.sum(X_dev**2))
SE_a = s_err * np.sqrt(1/n + X_mean**2 / np.sum(X_dev**2))

t_b = b / SE_b
t_a = a / SE_a

p_b = 2 * (1 - stats.t.cdf(abs(t_b), dof))
p_a = 2 * (1 - stats.t.cdf(abs(t_a), dof))

print(f"\nКоэффициенты:")
print(f"  a = {a:.4f} (SE = {SE_a:.4f}, t = {t_a:.4f}, p = {p_a:.4e})")
print(f"  b = {b:.4f} (SE = {SE_b:.4f}, t = {t_b:.4f}, p = {p_b:.4e})")

print("ЭТАП 3: Графики")

fig, axes = plt.subplots(2, 2, figsize=(12, 10))

ax1 = axes[0, 0]
ax1.scatter(X, Y, alpha=0.6, label='Data')
X_line = np.linspace(X.min(), X.max(), 100)
Y_line = a + b * X_line
ax1.plot(X_line, Y_line, 'r-', linewidth=2, label='Regression')
ax1.set_xlabel(best_x)
ax1.set_ylabel(Y_col)
ax1.set_title(f'Pair regression: Y = {a:.2f} + {b:.4f}*X')
ax1.legend()
ax1.grid(True, alpha=0.3)

ax2 = axes[0, 1]
residuals = Y - (a + b * X)
ax2.scatter(X, residuals, alpha=0.6)
ax2.axhline(y=0, color='r', linestyle='--')
ax2.set_xlabel(best_x)
ax2.set_ylabel('Residuals')
ax2.set_title('Residuals vs X')
ax2.grid(True, alpha=0.3)

ax3 = axes[1, 0]
ax3.hist(residuals, bins=20, edgecolor='black', alpha=0.7)
ax3.axvline(x=0, color='r', linestyle='--')
ax3.set_xlabel('Residuals')
ax3.set_ylabel('Frequency')
ax3.set_title('Histogram of residuals')
ax3.grid(True, alpha=0.3)

ax4 = axes[1, 1]
stats.probplot(residuals, dist="norm", plot=ax4)
ax4.set_title('Q-Q plot of residuals')
ax4.grid(True, alpha=0.3)

plt.tight_layout()
# plt.show()
plt.savefig('regression_plots.png', dpi=150)


print("РЕЗУЛЬТАТЫ")
print(f"1. Выбрана переменная X: {best_x}")
print(f"2. Частный коэффициент корреляции: {best_pc:.4f}")
print(f"3. Уравнение регрессии: Y = {a:.4f} + {b:.4f}*{best_x}")
print(f"4. R^2 = {R2:.4f} ({R2*100:.1f}% объясненной дисперсии)")
print(f"5. F = {F:.2f}, p = {1 - stats.f.cdf(F, n_par - 1, dof):.4e}")