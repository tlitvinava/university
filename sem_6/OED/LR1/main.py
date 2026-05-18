# -*- coding: utf-8 -*-
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy import stats
import math

df = pd.read_csv("data.csv", decimal=",")
x = df.iloc[:, 0].dropna().to_numpy(dtype=float)

n = len(x)
print(f"Размер выборки n = {n}")

if n < 40:
    raise ValueError("Ошибка: выборка должна содержать n >= 40 наблюдений.")

mode_res = stats.mode(x, keepdims=True)
mode_value = mode_res.mode[0]
mode_count = mode_res.count[0]

median_value = np.median(x)
mean_value = np.mean(x)
var_value = np.var(x, ddof=1)
std_value = np.sqrt(var_value)
cv = std_value / mean_value

print("\n--- Базовые статистики ---")
print(f"Мода: {mode_value} (частота {mode_count})")
print(f"Медиана: {median_value}")
print(f"Среднее: {mean_value}")
print(f"Дисперсия: {var_value}")
print(f"Стандартное отклонение: {std_value}")
print(f"Коэффициент вариации: {cv}")

if cv < 0.1:
    print("Выборка очень однородная.")
elif cv <= 0.33:
    print("Выборка относительно однородная.")
else:
    print("Выборка неоднородная.")

median = np.median(x)
mad = np.median(np.abs(x - median))
k = 3
if mad == 0:
    x_clean = x.copy()
else:
    threshold = k * 1.4826 * mad
    x_clean = x[np.abs(x - median) <= threshold]

print(f"\nРазмер после удаления выбросов (по медиане и MAD): {len(x_clean)}")

x = x_clean
n = len(x)

s_sturges = 1 + int(math.log2(n))
print(f"\nКоличество интервалов по Стерджесу: {s_sturges}")

x_min, x_max = np.min(x), np.max(x)
bins = np.linspace(x_min, x_max, s_sturges + 1)

freq, edges = np.histogram(x, bins=bins)
centers = 0.5 * (edges[:-1] + edges[1:])

print("\nЧастоты по интервалам (s):", freq)

plt.figure(figsize=(10, 4))
plt.subplot(1, 2, 1)
plt.hist(x, bins=bins, edgecolor='black')
plt.title("Гистограмма")
plt.subplot(1, 2, 2)
plt.plot(centers, freq, marker='o')
plt.title("Полигон частот")
plt.tight_layout()
plt.show()

mean_x = np.mean(x)
var_x = np.var(x, ddof=1)
std_x = np.sqrt(var_x)

print("\n--- Характеристики очищенной выборки ---")
print(f"Среднее: {mean_x}")
print(f"Дисперсия: {var_x}")
print(f"Стандартное отклонение: {std_x}")


def group_stats_and_variances(x, s):
    x_min, x_max = np.min(x), np.max(x)
    bins = np.linspace(x_min, x_max, s + 1)
    n = len(x)
    k = s
    group_counts = []
    group_means = []
    group_vars = []
    for i in range(k):
        left = bins[i]
        right = bins[i + 1]
        if i < k - 1:
            group = x[(x >= left) & (x < right)]
        else:
            group = x[(x >= left) & (x <= right)]
        n_i = len(group)
        if n_i > 1:
            mean_i = np.mean(group)
            var_i = np.var(group, ddof=1)
        elif n_i == 1:
            mean_i = group[0]
            var_i = 0.0
        else:
            mean_i = np.nan
            var_i = np.nan
        group_counts.append(n_i)
        group_means.append(mean_i)
        group_vars.append(var_i)
    group_counts = np.array(group_counts)
    group_means = np.array(group_means)
    group_vars = np.array(group_vars)
    mean_x = np.mean(x)
    var_x = np.var(x, ddof=1)
    mask_valid = group_counts > 0
    group_counts_v = group_counts[mask_valid]
    group_means_v = group_means[mask_valid]
    group_vars_v = group_vars[mask_valid]
    k_eff = len(group_counts_v)
    within_num = np.sum((group_counts_v - 1) * group_vars_v)
    within_den = n - k_eff
    within_var = within_num / within_den if within_den > 0 else np.nan
    between_num = np.sum(group_counts_v * (group_means_v - mean_x) ** 2)
    between_den = k_eff - 1
    between_var = between_num / between_den if between_den > 0 else np.nan
    total_from_groups = ((n - k_eff) * within_var + (k_eff - 1) * between_var) / (n - 1)
    share_between = ((k_eff - 1) * between_var) / ((n - 1) * var_x) if var_x > 0 else np.nan
    return {
        "bins": bins,
        "group_counts": group_counts,
        "group_means": group_means,
        "group_vars": group_vars,
        "within_var": within_var,
        "between_var": between_var,
        "total_from_groups": total_from_groups,
        "total_var": var_x,
        "share_between": share_between,
        "k_eff": k_eff
    }


print("\n--- Разбиение на s интервалов ---")
res_s = group_stats_and_variances(x, s_sturges)
#print("Численности групп:", res_s["group_counts"])
#print("Средние групп:", res_s["group_means"])
#print("Дисперсии групп:", res_s["group_vars"])
print(f"Внутригрупповая дисперсия: {res_s['within_var']}")
print(f"Межгрупповая дисперсия: {res_s['between_var']}")
print(f"Комбинация по правилу сложения: {res_s['total_from_groups']}")
print(f"Общая дисперсия: {res_s['total_var']}")
print(f"Доля межгрупповой дисперсии в общей: {res_s['share_between']}")

print("\n--- Разбиение на s-1 и s+1 интервалов ---")
for s_alt_val in [s_sturges - 1, s_sturges + 1]:
    if s_alt_val < 2:
        continue
    print(f"\nРазбиение на {s_alt_val} интервалов")
    res_alt = group_stats_and_variances(x, s_alt_val)
    #print("Численности групп:", res_alt["group_counts"])
    #print("Средние групп:", res_alt["group_means"])
    #print("Дисперсии групп:", res_alt["group_vars"])
    print(f"Внутригрупповая дисперсия: {res_alt['within_var']}")
    print(f"Межгрупповая дисперсия: {res_alt['between_var']}")
    print(f"Комбинация по правилу сложения: {res_alt['total_from_groups']}")
    print(f"Общая дисперсия: {res_alt['total_var']}")
    print(f"Доля межгрупповой дисперсии в общей: {res_alt['share_between']}")

lambda_hat = 1 / mean_x
scale_hat = 1 / lambda_hat

ks_stat_exp, p_value_exp = stats.kstest(x, 'expon', args=(0, scale_hat))

print("\n--- Критерий Колмогорова для экспоненциального закона ---")
print(f"D = {ks_stat_exp}")
print(f"p-value = {p_value_exp}")

if p_value_exp > 0.05:
    print("Гипотеза об экспоненциальном распределении НЕ отвергается.")
else:
    print("Гипотеза об экспоненциальном распределении отвергается.")
