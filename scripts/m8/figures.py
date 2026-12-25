"""M8 figures from docs/m8/logs/results.json (written by exit_test.py).

  python scripts/m8/figures.py          ->  docs/m8/figures/*.png
  python scripts/m8/figures.py --dry    the same from results_dry.json (to test this script)

Colours as in M6 and M7: hues in a fixed order, every series with its own marker and a legend.
One y-axis per panel. The numbers behind every figure are in docs/m8/logs/exit_test.log.
"""
import json
import math
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.collections import PolyCollection  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.m8 import common as C  # noqa: E402
from scripts.m8 import parts as P  # noqa: E402
from src.lattice.state import is_thick  # noqa: E402

LOGS = ROOT / "docs" / "m8" / "logs"
OUT = ROOT / "docs" / "m8" / "figures"
BLUE, ORANGE, GREEN = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
SERIES = {"front": (BLUE, "o", "moving front"), "uniform": (ORANGE, "s", "same cooling, whole cell at once"),
          "quench": (GREEN, "^", "instant quench")}
ZONE_WORD = {"near": "0 to 10 edge lengths behind", "mid": "10 to 30 behind", "far": "30 to 55 behind"}

plt.rcParams.update({"font.size": 9, "axes.edgecolor": INK2, "axes.labelcolor": INK2, "xtick.color": INK2,
                     "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "lines.linewidth": 2,
                     "lines.markersize": 6, "figure.dpi": 200, "savefig.bbox": "tight", "axes.titlesize": 10,
                     "axes.titlecolor": INK, "axes.titlelocation": "left"})


def mean_err(values):
    a = np.asarray(values, dtype=float)
    return a.mean(), a.std(ddof=1) / math.sqrt(len(a))


def line(ax, x, values, kind, **kw):
    color, marker, word = SERIES[kind]
    m, e = np.array([mean_err(v) for v in values]).T
    ax.errorbar(x, m, yerr=e, color=color, marker=marker, capsize=2, label=word, markeredgecolor="white",
                markeredgewidth=0.8, **kw)


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / f"{name}.png")
    plt.close(fig)


def fig_speed(r):
    """The plan's exit test: density behind the front against its speed, with both controls."""
    fig, axes = plt.subplots(2, 3, figsize=(9.2, 5.6), sharex=True, sharey=True)
    for row, cold in zip(axes, P.COLD):
        for ax, z in zip(row, ZONE_WORD):
            for kind in SERIES:
                line(ax, P.SPEEDS, [r["speed"][f"{cold:g}/{v:g}"][z][kind] for v in P.SPEEDS], kind)
            ax.set_xscale("log")
            ax.set_yscale("log")
            if cold == P.COLD[0]:
                ax.set_title(ZONE_WORD[z])
        row[0].set_ylabel(f"mismatches per 1,000 tiles\ncold side at beta {cold:g}")
    axes[1, 1].set_xlabel("speed of the front (edge lengths per sweep)")
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=3, frameon=False, bbox_to_anchor=(0.5, -0.04))
    fig.suptitle("Mismatches behind the front, compared at equal time since the cold arrived", x=0.07, ha="left", color=INK, fontsize=11)
    save(fig, "density_against_speed")


def fig_ratio(r):
    """Front over matched uniform cooling: the control as in the exit test (above) and read at the place of the front (below)."""
    place = json.loads((LOGS / "same_place.json").read_text())
    fig, axes = plt.subplots(2, 2, figsize=(8.2, 6.0), sharex=True, sharey=True)
    for col, cold in enumerate(P.COLD):
        for z, color, marker in (("near", BLUE, "o"), ("mid", ORANGE, "s"), ("far", GREEN, "^")):
            name = lambda v: f"uniform_w55_v{v:g}_w10_c{cold:g}"      # noqa: E731
            here = {v: place[f"far/{name(v)}"] if z == "far" else place[name(v)][z] for v in (P.SPEEDS[1:] if z == "far" else P.SPEEDS)}
            for ax, points in ((axes[0, col], {v: r["speed"][f"{cold:g}/{v:g}"][z]["ratio"] for v in P.SPEEDS}), (axes[1, col], {v: q["ratio_place"] for v, q in here.items()})):
                m, e = np.array(list(points.values())).T
                ax.errorbar(list(points), m, yerr=e, color=color, marker=marker, capsize=2, label=ZONE_WORD[z], markeredgecolor="white", markeredgewidth=0.8)
        for ax in axes[:, col]:
            ax.axhline(1.0, color=INK2, linewidth=1, linestyle="--")
            ax.set_xscale("log")
        axes[0, col].set_title(f"cold side at beta {cold:g}")
        axes[1, col].set_xlabel("speed of the front (edge lengths per sweep)")
    axes[0, 0].set_ylabel("front / uniform cooling\ncooling read in the whole cell")
    axes[1, 0].set_ylabel("front / uniform cooling\nboth read at the same place")
    axes[0, 0].legend(frameon=False, fontsize=8)
    save(fig, "front_over_uniform")


def fig_finished(r):
    """The finished cell after the hold and the zero-temperature stretch."""
    fig, axes = plt.subplots(1, 2, figsize=(8.2, 3.3), sharey=True)
    for ax, cold in zip(axes, P.COLD):
        for kind in ("front", "uniform"):
            line(ax, P.SPEEDS, [r["order"][f"{cold:g}/{v:g}/settled"][kind] for v in P.SPEEDS], kind)
        ax.set_xscale("log")
        ax.set_title(f"cold side at beta {cold:g}")
        ax.set_xlabel("speed of the front (edge lengths per sweep)")
    axes[0].set_ylabel("mismatches per 1,000 tiles\nleft in the finished cell")
    axes[0].legend(frameon=False, fontsize=8)
    axes[0].set_ylim(bottom=0)
    save(fig, "finished_cell")


def fig_drift(r):
    """Drift from the seed against distance, three speeds, with the linear wave theory."""
    theory = json.loads((LOGS / "wave_theory.json").read_text()) if (LOGS / "wave_theory.json").exists() else {}
    fig, axes = plt.subplots(1, 2, figsize=(8.2, 3.5), sharey=True)
    x = C.STRIP + C.ROW * (np.arange(C.cell("w55").rows) + 0.5)
    for ax, cold in zip(axes, P.COLD):
        for v, color, marker in ((1.0, BLUE, "o"), (0.03, ORANGE, "s"), (0.003, GREEN, "^")):
            m, e = np.array(r["order"][f"{cold:g}/{v:g}/front"]["profile"]).T
            ax.errorbar(x, m, yerr=e, color=color, marker=marker, capsize=2, label=f"v = {v:g}", markeredgecolor="white", markeredgewidth=0.8)
            if theory:
                ax.plot(x, theory[f"{cold:g}/{v:g}"], color=color, linestyle=":", linewidth=1.4)
        ax.set_title(f"cold side at beta {cold:g}")
        ax.set_xlabel("distance from the seed line (edge lengths)")
    axes[0].set_ylabel("mean square drift from the seed")
    axes[0].legend(frameon=False, fontsize=8, title="points: runs; dotted: wave theory" if theory else None, title_fontsize=8)
    save(fig, "drift_from_the_seed")


def fig_cold(r):
    """Which cold temperature leaves the best tiling."""
    colds = sorted(set(P.COLD_SCAN) | set(P.COLD))
    fig, axes = plt.subplots(1, 2, figsize=(8.2, 3.3), sharey=True)
    for ax, v in zip(axes, P.COLD_SPEEDS):
        for kind in ("front", "uniform"):
            line(ax, colds, [1000 * np.array(r["cold"][f"{v:g}/{kind}/{c:g}"]["settled"]) / C.cell("w55").n for c in colds], kind)
        ax.set_title(f"speed {v:g} edge lengths per sweep")
        ax.set_xlabel("inverse temperature of the cold side")
    axes[0].set_ylabel("mismatches per 1,000 tiles\nleft in the finished cell")
    axes[1].legend(frameon=False, fontsize=8)
    axes[0].set_ylim(bottom=0)
    save(fig, "cold_side_temperature")


def fig_picture():
    """Three moments of one run (a picture, with a seed of its own; not a result)."""
    c = C.cell("w55")
    v, w = 0.03, P.RAMP
    f = C.FrontSampler(c.state, 0.0, seed="m8/picture", seed_strip=C.STRIP)
    f.run(5000)
    f.begin()
    profile = C.moving_front(6.0, v, w, start=C.STRIP - w)
    fig, axes = plt.subplots(1, 3, figsize=(8.6, 6.6))
    for ax, y_front in zip(axes, (8.0, 30.0, 60.0)):
        f.run_to((y_front - C.STRIP + w) / v, profile)
        t = f.tiles()
        s = f.signed_across()
        u = np.array(f.periods[0], dtype=float) @ f._epar / f.breadth
        frame = np.array([u, [-u[1], u[0]]])
        base = f.coord[t[:, 0]] @ f._epar @ frame.T
        ei, ej = f._epar[t[:, 1]] @ frame.T, f._epar[t[:, 2]] @ frame.T
        shift = s[t[:, 0]] - base[:, 1]
        x_v = (np.array(f.periods[1], dtype=float) @ f._epar @ frame.T)
        base = base + np.round(shift / x_v[1])[:, None] * x_v
        base[:, 0] -= f.breadth * np.floor(base[:, 0] / f.breadth)
        quads = np.stack([base, base + ei, base + ei + ej, base + ej], axis=1)
        fill = ["#dfeaf8" if is_thick(int(i), int(j)) else "#ffffff" for i, j in t[:, 1:]]
        ax.add_collection(PolyCollection(quads, facecolors=fill, edgecolors="#b9c4d0", linewidths=0.15))
        e = f.bad_edges()
        p = (f.coord[e[:, 0]] @ f._epar + 0.5 * f._epar[e[:, 1]]) @ frame.T
        p = p + np.round((s[e[:, 0]] - (f.coord[e[:, 0]] @ f._epar @ frame.T)[:, 1]) / x_v[1])[:, None] * x_v
        p[:, 0] -= f.breadth * np.floor(p[:, 0] / f.breadth)
        ax.plot(p[:, 0], p[:, 1], ".", color=ORANGE, markersize=2.6, markeredgewidth=0)
        for sign in (1, -1):
            ax.axhline(sign * y_front, color=BLUE, linewidth=1.2)
            ax.axhline(sign * (y_front + w), color=BLUE, linewidth=0.8, linestyle="--")
        ax.set_xlim(0, f.breadth)
        ax.set_ylim(-f.height / 2, f.height / 2)
        ax.set_aspect("equal")
        ax.grid(False)
        ax.set_xticks([])
        ax.set_yticks([-50, 0, 50] if y_front == 8.0 else [])
        ax.set_title(f"cold up to {y_front:.0f}, {f.energy:,} mismatches", fontsize=9)
    axes[0].set_ylabel("distance from the seed line (edge lengths)")
    fig.text(0.13, 0.05, "orange: mismatches; between the solid lines cold, beyond the dashed lines hot", color=INK2, fontsize=9)
    save(fig, "front_picture")


def main(argv):
    global OUT
    name = "results.json"
    if "--dry" in argv:
        name, P.DRY = "results_dry.json", True
        OUT = Path("/tmp/m8_figures_dry")
    r = json.loads((LOGS / name).read_text())
    for make in (fig_speed, fig_ratio, fig_finished, fig_drift, fig_cold):
        make(r)
    fig_picture()
    print("figures in", OUT)


if __name__ == "__main__":
    main(sys.argv[1:])
