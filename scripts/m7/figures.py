"""M7 figures from docs/m7/logs/results.json (written by exit_test.py).

  python scripts/m7/figures.py          ->  docs/m7/figures/*.png
  python scripts/m7/figures.py --dry    the same from results_dry.json (to test this script)

Colours as in M6: categorical hues in a fixed order, every series with its own marker and a
direct label or a legend. One y-axis per panel.
"""
import json
import math
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.collections import LineCollection, PolyCollection  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
LOGS = ROOT / "docs" / "m7" / "logs"
OUT = ROOT / "docs" / "m7" / "figures"
BLUE, ORANGE, GREEN, YELLOW, PINK = "#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
KIND_COLOR = {"none": INK2, "pore": BLUE, "pin": ORANGE}
KIND_WORD = {"none": "no obstacle", "pore": "pore", "pin": "pinned region"}
NAMES = {
    "clean": "clean cell, 1,364 tiles", "pore_s": "pore, radius 3", "pore_m": "pore, radius 6",
    "pore_l": "pore, radius 10", "pin_s": "pinned, radius 3", "pin_m": "pinned, radius 6",
    "pin_l": "pinned, radius 10", "pore_4s": "four pores, radius 3", "pin_4s": "four pinned, radius 3",
    "pore_ell": "elliptical pore", "clean_521": "clean cell, 521 tiles", "pore_521": "pore, 521 tiles",
    "pin_521": "pinned, 521 tiles", "patch": "open patch", "patch_pore": "open patch with pore",
    "patch_pin": "open patch with pinned region",
}

plt.rcParams.update({"font.size": 9, "axes.edgecolor": INK2, "axes.labelcolor": INK2, "xtick.color": INK2,
                     "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "lines.linewidth": 2,
                     "lines.markersize": 6, "figure.dpi": 200, "savefig.bbox": "tight", "axes.titlesize": 10,
                     "axes.titlecolor": INK, "axes.titlelocation": "left"})


def wilson(k, n, z=1.959963984540054):
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return p, max(0, c - h), min(1, c + h)


def fig_table(r):
    """Share of cooled runs that end at the lowest energy seen, every layout, two schedules."""
    names = list(NAMES)
    fig, ax = plt.subplots(figsize=(6.4, 5.0))
    for row, name in enumerate(names):
        d = r["p3"][name]
        for schedule, marker, dy, face in (("fast", "o", 0.16, "white"), ("slow", "s", -0.16, None)):
            k, n = d[schedule]["at_ref"]
            p, lo, hi = wilson(k, n)
            color = KIND_COLOR[d["kind"]]
            ax.errorbar([p], [row + dy], xerr=[[max(0.0, p - lo)], [max(0.0, hi - p)]], color=color, marker=marker, capsize=2,
                        markerfacecolor=face or color, linewidth=1.2)
    ax.set_yticks(range(len(names)), [f"{NAMES[n]}  (lowest {r['p3'][n]['E_ref']})" for n in names])
    ax.invert_yaxis()
    ax.set_xlim(-0.03, 1.03)
    ax.set_xlabel("share of runs that end at the lowest energy seen for the layout")
    ax.set_title("Cooling from a hot start: how often the lowest energy is reached\n"
                 "open circle: N sweeps, filled square: 4 N sweeps (95% intervals)")
    handles = [plt.Line2D([], [], color=c, marker="s", linestyle="", label=KIND_WORD[k]) for k, c in KIND_COLOR.items()]
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=3, frameon=False, fontsize=8)
    fig.savefig(OUT / "share_at_lowest_energy.png")
    plt.close(fig)


def fig_energy(r):
    """Mean final energy above the lowest seen, slow schedule."""
    names = list(NAMES)
    fig, ax = plt.subplots(figsize=(6.4, 4.6))
    for row, name in enumerate(names):
        d = r["p3"][name]
        for schedule, marker, dy, face in (("fast", "o", 0.16, "white"), ("slow", "s", -0.16, None)):
            m, e = d[schedule]["E"]
            color = KIND_COLOR[d["kind"]]
            ax.errorbar([m - d["E_ref"]], [row + dy], xerr=[e], color=color, marker=marker, capsize=2,
                        markerfacecolor=face or color, linewidth=1.2)
    ax.set_yticks(range(len(names)), [NAMES[n] for n in names])
    ax.invert_yaxis()
    ax.set_xlabel("mean final energy above the lowest energy seen (mismatches)")
    ax.set_title("Cooling from a hot start: mismatches left over\n"
                 "open circle: N sweeps, filled square: 4 N sweeps (standard errors)")
    fig.savefig(OUT / "energy_left_after_cooling.png")
    plt.close(fig)


def fig_density(r):
    """Equilibrium mismatches per shared edge against distance from the wall, divided by the
    same bin of the clean cell (like for like: the bins hold the same edges of the start)."""
    fig, axes = plt.subplots(1, 3, figsize=(9.6, 3.3), sharey=True, constrained_layout=True)
    series = (("pore_m", BLUE, "s", "pore"), ("pin_m", ORANGE, "^", "pinned region"))
    for ax, beta in zip(axes, ("2.0", "3.0", "4.0")):
        base = r["p4"]["clean"][beta]
        b0, e0 = np.array(base["by_bin"][:10]), np.array(base["by_bin_err"][:10])
        ax.axhline(1.0, color=INK2, linewidth=1)
        for name, color, marker, word in series:
            d = r["p4"][name][beta]
            edges = np.array(r["p3"][name]["edges_by_bin"][:10])
            keep = (edges > 0) & (b0 > 0)
            y, e = np.array(d["by_bin"][:10]), np.array(d["by_bin_err"][:10])
            ratio = y[keep] / b0[keep]
            err = ratio * np.hypot(e[keep] / np.maximum(y[keep], 1e-12), e0[keep] / b0[keep])
            ax.errorbar((np.arange(10) + 0.5)[keep], ratio, yerr=err, color=color, marker=marker, capsize=2,
                        linewidth=1.4, label=word)
        ax.set_title(f"beta = {beta[0]}")
        ax.set_xlabel("distance from the wall (edge lengths)")
        ax.set_ylim(0, 1.8)
    axes[0].set_ylabel("mismatches per edge, relative to\nthe same place without obstacle")
    axes[0].legend(frameon=False, fontsize=8, loc="lower right")
    fig.suptitle("Equilibrium: mismatches against distance from the wall (radius 6 on 1,364 tiles; standard errors)",
                 x=0.01, ha="left", fontsize=10, color=INK)
    fig.savefig(OUT / "mismatches_by_distance.png")
    plt.close(fig)


def fig_left(r):
    """After slow cooling: where the mismatches that are left sit."""
    fig, ax = plt.subplots(figsize=(5.4, 3.4))
    for name, color, marker in (("clean", INK2, "o"), ("pore_m", BLUE, "s"), ("pin_m", ORANGE, "^"),
                                ("pore_s", GREEN, "D"), ("pin_s", PINK, "v")):
        d = r["p3"][name]
        edges = np.array(d["edges_by_bin"], dtype=float)
        keep = edges[:10] > 0
        x = (np.arange(10) + 0.5)[keep]
        y = (np.array(d["fast"]["by_bin"][:10]) / np.maximum(edges[:10], 1))[keep]
        err = (np.array(d["fast"]["by_bin_err"][:10]) / np.maximum(edges[:10], 1))[keep]
        ax.errorbar(x, y, yerr=err, color=color, marker=marker, capsize=2, linewidth=1.4, label=NAMES[name])
    ax.set_xlabel("distance from the wall (edge lengths)")
    ax.set_ylabel("mismatches left per shared edge")
    ax.set_ylim(bottom=0)
    ax.legend(frameon=False, fontsize=8)
    ax.set_title("After cooling over N sweeps: where the remaining mismatches sit\n(standard errors over 100 runs)")
    fig.savefig(OUT / "mismatches_left_by_distance.png")
    plt.close(fig)


def fig_hold(r):
    """Share of runs that have reached energy 2 against time, holding at beta 3.5."""
    fig, ax = plt.subplots(figsize=(5.6, 3.6))
    styles = (("clean", INK2, "-"), ("pore_s", BLUE, ":"), ("pore_m", BLUE, "--"), ("pore_l", BLUE, "-"),
              ("pin_s", ORANGE, ":"), ("pin_m", ORANGE, "--"), ("pin_l", ORANGE, "-"))
    for name, color, style in styles:
        d = r["p6"][name].get("2")
        if d is None:
            continue
        t = np.array(d["times"])
        done = np.array(d["done"], dtype=bool)
        ts = np.sort(t[done])
        share = np.arange(1, len(ts) + 1) / len(t)
        ax.step(np.maximum(ts, 1.0), share, where="post", color=color, linestyle=style, linewidth=1.6,
                label=NAMES[name])
    ax.set_xscale("log")
    ax.set_ylim(0, 1.02)
    ax.set_xlabel("sweeps at beta = 3.5 from a hot start")
    ax.set_ylabel("share of runs that have reached energy 2")
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    ax.set_title("Holding at one temperature: time to come down to two mismatches\n(1,364 tiles, 100 runs each)")
    fig.savefig(OUT / "time_to_energy_2.png")
    plt.close(fig)


def fig_picture():
    """One cooled open patch with a pore: tiles, wall, and the mismatches that are left."""
    from scripts.m7 import common as C
    from scripts.m7 import parts as P
    from src.lattice.state import E_PAR
    e = np.array(E_PAR)
    fig, axes = plt.subplots(1, 2, figsize=(9.0, 4.6))
    for ax, name in zip(axes, ("patch_pore", "patch_pin")):
        lay = C.layout(name)
        spec = {"layout": name, "seed": f"m7/picture/{name}/0", "stages": P.cooling(name, "fast")}
        sampler = C.rebuild(spec)
        polys, colors = [], []
        frozen = sampler.frozen
        slot = {tuple(int(x) for x in c): k for k, c in enumerate(sampler.coord)}
        for base, i, j in sampler.faces():
            p0 = np.array(base) @ e
            polys.append([p0, p0 + e[i], p0 + e[i] + e[j], p0 + e[j]])
            corners = []
            for di, dj in ((0, 0), (1, 0), (1, 1), (0, 1)):
                v = list(base)
                v[i] += di
                v[j] += dj
                corners.append(slot[tuple(v)])
            pinned = all(frozen[c] for c in corners)
            thick = (i - j) % 5 in (1, 4)
            colors.append("#f6c9a8" if pinned else ("#eef3fa" if thick else "#dbe6f4"))
        ax.add_collection(PolyCollection(polys, facecolors=colors, edgecolors="#9aa7b5", linewidths=0.3))
        bad = sampler.bad_edges()
        if len(bad):
            starts = sampler.coord[bad[:, 0]] @ e
            segs = [[s, s + e[f]] for s, f in zip(starts, bad[:, 1])]
            ax.add_collection(LineCollection(segs, colors="#d62728", linewidths=2.2))
        ax.set_aspect("equal")
        ax.autoscale_view()
        ax.axis("off")
        ax.set_title(f"{NAMES[name]}: {sampler.energy} mismatch(es) left (red)", fontsize=9)
    fig.suptitle("Two cooled patches (N sweeps from a hot start). Orange: pinned tiles.", x=0.01, ha="left",
                 fontsize=10, color=INK)
    fig.savefig(OUT / "cooled_patches.png")
    plt.close(fig)


def main(argv):
    r = json.loads((LOGS / ("results_dry.json" if "--dry" in argv else "results.json")).read_text())
    OUT.mkdir(parents=True, exist_ok=True)
    fig_table(r)
    fig_energy(r)
    fig_density(r)
    fig_left(r)
    fig_hold(r)
    if "--dry" not in argv:
        fig_picture()


if __name__ == "__main__":
    main(sys.argv[1:])
