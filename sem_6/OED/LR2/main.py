# -*- coding: utf-8 -*-
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

df = pd.read_csv("data.csv")
print("Columns in data:", df.columns.tolist())

y = df["value"]
X = df[["gdp_pc", "unemployment", "education", "services_share", "inflation"]]

print(f"Sample size n = {len(df)}")

if len(df) < 40:
    raise ValueError("Error: sample must contain n >= 40 observations.")

data_full = pd.concat([y, X], axis=1)
data_full.columns = [
    "value",
    "gdp_pc",
    "unemployment",
    "education",
    "services_share",
    "inflation"
]

corr_full = data_full.corr()

print("\n--- Correlation matrix (full set of factors) ---")
print(corr_full)

plt.figure(figsize=(8, 6))
plt.imshow(corr_full, cmap="coolwarm", vmin=-1, vmax=1)
plt.colorbar(label="Correlation coefficient")
plt.xticks(range(len(corr_full.columns)), corr_full.columns, rotation=45, ha="right")
plt.yticks(range(len(corr_full.columns)), corr_full.columns)
plt.title("Correlation matrix (full model)")
plt.tight_layout()
plt.savefig("corr_full.png")
plt.close()

corr_with_y = corr_full["value"].drop("value")
print("\n--- Correlations of salary with factors ---")
print(corr_with_y)

selected_factors = corr_with_y[abs(corr_with_y) >= 0.4].index.tolist()

print("\nFactors selected by condition |r| >= 0.4:")
print(selected_factors)

if len(selected_factors) == 0:
    print("\nNo factors with |r| >= 0.4. Either relax the threshold or reconsider the model.")
else:
    data_reduced = pd.concat([y, df[selected_factors]], axis=1)

    corr_reduced = data_reduced.corr()

    print("\n--- Correlation matrix (after factor selection) ---")
    print(corr_reduced)

    plt.figure(figsize=(6, 5))
    plt.imshow(corr_reduced, cmap="coolwarm", vmin=-1, vmax=1)
    plt.colorbar(label="Correlation coefficient")
    plt.xticks(range(len(corr_reduced.columns)), corr_reduced.columns, rotation=45, ha="right")
    plt.yticks(range(len(corr_reduced.columns)), corr_reduced.columns)
    plt.title("Correlation matrix (after factor selection)")
    plt.tight_layout()
    plt.savefig("corr_reduced.png")
    plt.close()

print("\nDone! Images saved as corr_full.png and corr_reduced.png")