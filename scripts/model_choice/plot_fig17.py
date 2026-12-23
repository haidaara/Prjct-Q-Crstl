"""Figure: energy per tile at beta = 1 against 100/N, our runs beside Tang and Jaric's Fig. 17."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
LOGS = ROOT / "docs/model-choice/logs"
cells = {s["tiles"]: s for s in json.loads((LOGS / "pilot_cells.json").read_text())["summary"]
         if s["name"] in ("cell_76", "cell_199")}
published = {76: 0.1462, 199: 0.1542}   # read off Fig. 17, reading uncertainty about 0.001

fig, ax = plt.subplots(figsize=(6.4, 4.2), dpi=200)
for n, e in published.items():
    ax.errorbar(100 / n - 0.012, e, yerr=0.001, fmt="s", ms=7, color="#f47230", capsize=3, lw=1.5,
                label="Tang and Jaric 1990, read off Fig. 17 (about ±0.001)" if n == 76 else None)
for n, s in cells.items():
    ax.errorbar(100 / n + 0.012, s["e"], yerr=s["error_blocking"], fmt="o", ms=7, color="#257de0",
                capsize=3, lw=1.5, label="This pilot, 8 runs of 65,536 sweeps" if n == 76 else None)
    ax.annotate(f"N = {n}\nours {s['e']:.4f} ± {s['error_blocking']:.4f}\npublished {published[n]:.4f}",
                (100 / n, s["e"]), textcoords="offset points", xytext=(18, -8), fontsize=8.5, color="#333333")
ax.axhline(0.1600, color="#9c9c9c", lw=1, ls="--")
ax.text(1.33, 0.1603, "infinite cell, their Eq. 6.11: 0.1600", fontsize=8, color="#666666", ha="right")
ax.set_xlim(0, 1.95)
ax.set_ylim(0.143, 0.162)
ax.set_xlabel("100 / N  (N = tiles in the periodic cell)")
ax.set_ylabel("energy per tile at β = 1")
ax.set_title("Four-level model at β = 1: pilot against the published values", fontsize=10.5, loc="left")
ax.grid(color="#e6e6e6", lw=0.6)
for side in ("top", "right"):
    ax.spines[side].set_visible(False)
ax.legend(frameon=False, fontsize=8.5, loc="lower left")
fig.tight_layout()
fig.savefig(ROOT / "docs/model-choice/pilot_vs_fig17.png")
