"""Figuras compactas para o relatório e os slides, a partir de results/FULL/tables.

Não executa experimentos: apenas relê os CSVs já produzidos pelo modo FULL.
Uso: python entrega/make_figures.py
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "results" / "FULL" / "tables"
OUT = ROOT / "entrega" / "figs"
OUT.mkdir(parents=True, exist_ok=True)

COLORS = {"batch": "#1b9e77", "own": "#2a6fdb", "river": "#d95f02"}
NAMES = {"batch": "K-means por janela", "own": "CluStream próprio", "river": "CluStream River"}
DRIFTS = [14352, 19500, 33240, 38682, 39510]

plt.rcParams.update({"font.size": 8, "axes.titlesize": 9, "axes.spines.top": False,
                     "axes.spines.right": False, "figure.dpi": 150})

windows = pd.read_csv(TABLES / "windows.csv")

# Figura 1 — Insects, validação (política batch, m=50): ARI e razão SSE por janela.
val = windows[(windows.dataset == "insects") & (windows.experiment == "validation")
              & (windows.policy == "batch")]
fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.3), constrained_layout=True)
for method in ["batch", "own", "river"]:
    g = val[val.method == method].groupby("end")
    for ax, col in zip(axes, ["ari", "sse_ratio"]):
        mean, std = g[col].mean(), g[col].std().fillna(0)
        ax.plot(mean.index, mean.values, color=COLORS[method], lw=1.1, label=NAMES[method])
        ax.fill_between(mean.index, mean - std, mean + std, color=COLORS[method], alpha=.15, lw=0)
for ax, title in zip(axes, ["ARI externo por janela", "SSE / SSE do K-means (mesma janela)"]):
    for d in DRIFTS:
        ax.axvline(d, color="0.5", ls=":", lw=.8)
    ax.set_title(title)
    ax.set_xlabel("Objetos processados")
    ax.grid(alpha=.25)
axes[0].legend(frameon=False, fontsize=7, loc="upper left")
fig.savefig(OUT / "fig1_insects_validacao.png", dpi=300)
plt.close(fig)

# Figura 2 — Sensibilidade a m (Insects e abrupto), média entre 5 sementes ± desvio.
per_seed = pd.read_csv(TABLES / "per_seed.csv")
sens = per_seed[(per_seed.experiment == "sensitivity") & (per_seed.method == "own")]
sens = sens.assign(peak_mib=sens.peak_bytes / 2**20)
panels = [("ari", "ARI"), ("sse_ratio", "Razão SSE"), ("peak_mib", "Pico tracemalloc (MiB)"),
          ("throughput", "Objetos/s (treino)")]
fig, axes = plt.subplots(1, 4, figsize=(7.2, 1.9), constrained_layout=True)
for dataset, color in [("insects", "#7570b3"), ("abrupt", "#e7298a")]:
    g = sens[sens.dataset == dataset].groupby("m")
    for ax, (col, title) in zip(axes, panels):
        ax.errorbar(range(5), g[col].mean().values, yerr=g[col].std().values,
                    marker="o", ms=3, lw=1, color=color, label=dataset, capsize=2)
        ax.set_title(title)
        ax.set_xticks(range(5), ["10", "20", "50", "100", "200"])
        ax.set_xlabel("m (micro-clusters)")
        ax.grid(alpha=.25)
axes[0].legend(frameon=False, fontsize=7)
fig.savefig(OUT / "fig2_sensibilidade.png", dpi=300)
plt.close(fig)
print("Figuras salvas em", OUT)
