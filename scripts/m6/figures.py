"""M6 figures from docs/m6/logs/results.json (written by exit_test.py).

  python scripts/m6/figures.py        ->  docs/m6/figures/*.png

Colours: five categorical hues in a fixed order, one per cell size, checked with the
palette validator of the plotting guide (colour-blind separation passes; contrast with the
white surface is low for four of them, so every series also has its own marker and a direct
label). One y-axis per panel.
"""
import json
import math
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
LOGS = ROOT / "docs" / "m6" / "logs"
OUT = ROOT / "docs" / "m6" / "figures"
SIZES = (76, 199, 521, 1364, 3571)
COLOR = dict(zip(SIZES, ("#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac")))
MARK = dict(zip(SIZES, ("o", "s", "^", "D", "v")))
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"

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


def label_end(ax, x, y, text, color):
    ax.annotate(text, (x, y), xytext=(5, 0), textcoords="offset points", color=INK, fontsize=8, va="center")


def fig_traps(r):
    fig, ax = plt.subplots(figsize=(4.6, 3.2))
    xs, ps, lo, hi = [], [], [], []
    for n in (29,) + SIZES:
        d = r["p1"][str(n)]
        p, a, b = wilson(d["stuck"], d["runs"])
        xs.append(n), ps.append(p), lo.append(max(0.0, p - a)), hi.append(max(0.0, b - p))
    ax.errorbar(xs, ps, yerr=[lo, hi], color="#257de0", marker="o", capsize=3)
    for x, p in zip(xs, ps):
        ax.annotate(f"{p:.2f}", (x, p), xytext=(0, 9), textcoords="offset points", ha="center", fontsize=8, color=INK)
    ax.set_xscale("log")
    ax.set_xticks(xs, [f"{x:,}" for x in xs])
    ax.minorticks_off()
    ax.set_ylim(-0.03, 1)
    ax.set_xlabel("tiles in the cell")
    ax.set_ylabel("share of quenches stuck above energy 2")
    ax.set_title("Zero-temperature quench: share of runs that end in a trap\n(95% intervals)")
    fig.savefig(OUT / "traps_by_size.png")
    plt.close(fig)


def fig_hold(r):
    fig, ax = plt.subplots(figsize=(5.4, 3.6))
    for n in SIZES:
        row = r["p3"][str(n)]
        pts = [(float(b), v["median"]) for b, v in row.items() if v["median"][0] != math.inf and v["median"][0] is not None
               and str(v["median"][0]) != "inf"]
        pts = [(b, m) for b, m in pts if isinstance(m[0], (int, float)) and math.isfinite(m[0])]
        if not pts:
            continue
        xs = [b for b, _ in pts]
        ys = [m[0] / n for _, m in pts]
        lo = [(m[0] - m[1]) / n for _, m in pts]
        hi = [((m[2] if math.isfinite(m[2]) else m[0]) - m[0]) / n for _, m in pts]
        ax.errorbar(xs, ys, yerr=[lo, hi], color=COLOR[n], marker=MARK[n], capsize=2, label=f"{n:,} tiles")
        label_end(ax, xs[-1], ys[-1], f"{n:,}", COLOR[n])
    ax.set_yscale("log")
    ax.set_xlim(1.9, 5.5)
    ax.set_xlabel("holding temperature, beta = 1/T")
    ax.set_ylabel("median time to energy 2, in units of N sweeps")
    ax.set_title("Healing at one temperature from a hot start\n(points missing on the left: the median run never heals)")
    ax.set_yticks([0.125, 0.25, 0.5, 1.0], ["1/8", "1/4", "1/2", "1"])
    ax.minorticks_off()
    ax.annotate("tiles in the cell", (5.05, 0.62), fontsize=8, color=INK2)
    fig.savefig(OUT / "hold_time_by_temperature.png")
    plt.close(fig)


def fig_cooling(r):
    fig, axes = plt.subplots(1, 2, figsize=(8.6, 3.4))
    for n in (76, 521, 1364, 3571):
        curve = r["p4"][f"linear_beta_{n}"]
        xs = [c["total"] for c in curve]
        axes[0].errorbar(xs, [c["left"][0] for c in curve], yerr=[c["left"][1] for c in curve], color=COLOR[n],
                         marker=MARK[n], capsize=2, label=f"{n:,} tiles")
        rate = [wilson(c["healed"], c["runs"]) for c in curve]
        axes[1].errorbar(xs, [1 - p for p, _, _ in rate], yerr=[[max(0.0, b - p) for p, _, b in rate], [max(0.0, p - a) for p, a, _ in rate]],
                         color=COLOR[n], marker=MARK[n], capsize=2, label=f"{n:,} tiles")
        label_end(axes[0], xs[0] * 0.5, curve[0]["left"][0], "", COLOR[n])
    for ax, title, ylabel in ((axes[0], "Mismatches left above the lowest 2\n(mean over runs, standard error)", "mismatches left"),
                              (axes[1], "Share of runs not healed\n(95% intervals)", "share not healed")):
        ax.set_xscale("log", base=2)
        ax.set_xticks([1 / 16, 1 / 4, 1, 4, 16], ["1/16", "1/4", "1", "4", "16"])
        ax.set_xlabel("length of the cooling schedule, in units of N sweeps")
        ax.set_ylabel(ylabel)
        ax.set_title(title)
        ax.set_ylim(bottom=-0.02)
    axes[0].legend(frameon=False, fontsize=8, title="cell", title_fontsize=8)
    fig.suptitle("Cooling linear in beta from 0 to 4, then zero temperature", x=0.01, y=1.08, ha="left", fontsize=10, color=INK)
    fig.savefig(OUT / "cooling_rate.png")
    plt.close(fig)


def fig_healing(r):
    fig, ax = plt.subplots(figsize=(4.8, 3.4))
    xs, ys, lo, hi = [], [], [], []
    for n in SIZES:
        m = r["p6"][f"p6_whole_{n}_0.0"]["median"]
        xs.append(n), ys.append(m[0]), lo.append(m[0] - m[1]), hi.append(m[2] - m[0])
    ax.errorbar(xs, ys, yerr=[lo, hi], color="#257de0", marker="o", capsize=3, linestyle="none")
    if "exponent" in r["p6"]:
        z = r["p6"]["exponent"][0]
        c = math.exp(sum(math.log(y) - z * math.log(x) for x, y in zip(xs, ys)) / len(xs))
        ax.plot(xs, [c * x ** z for x in xs], color=INK2, linewidth=1, label=f"N^{z:.2f}")
        ax.legend(frameon=False, fontsize=8)
    for x, y in zip(xs, ys):
        ax.annotate(f"{y:,.0f}", (x, y), xytext=(-4, 7), textcoords="offset points", ha="right", fontsize=8, color=INK)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xticks(xs, [f"{x:,}" for x in xs])
    ax.minorticks_off()
    ax.set_xlabel("tiles in the cell")
    ax.set_ylabel("median healing time, sweeps")
    ax.set_title("Healing time after full damage, at the holding temperature\nof each size (95% intervals)")
    fig.savefig(OUT / "healing_time_by_size.png")
    plt.close(fig)


def fig_order(r):
    fig, axes = plt.subplots(1, 3, figsize=(10.5, 3.2))
    names = {"p8_quench": ("zero temperature", "#257de0", "o"), "p8_hold": ("held at beta 3.5", "#f47230", "s"),
             "p8_cool": ("cooled, linear in beta", "#00b894", "^")}
    panels = (("E", "E_err", "mismatches above the lowest 2"), ("W", "W_err", "width above its zero-temperature average"),
              ("outside", "outside_err", "vertices outside their window"))
    for ax, (key, err, title) in zip(axes, panels):
        for name, (label, color, mark) in names.items():
            d = r["p8"][name]
            t = d["times"][1:]
            ax.errorbar(t, d[key][1:], yerr=d[err][1:], color=color, marker=mark, markersize=3, linewidth=1.5, label=label)
        ax.set_xscale("log")
        thresh = 1 if key != "W" else 1e-3
        ax.set_yscale("symlog", linthresh=thresh)
        ax.set_ylim(bottom=-0.3 * thresh)
        ax.set_xlabel("sweeps")
        ax.set_title(title)
    axes[0].legend(frameon=False, fontsize=8)
    fig.suptitle("Order coming back on 1,364 tiles (mean of 200 runs)", x=0.01, y=1.06, ha="left", fontsize=10, color=INK)
    fig.savefig(OUT / "order_against_time.png")
    plt.close(fig)


def main():
    suffix = sys.argv[1] if len(sys.argv) > 1 else ""
    r = json.loads((LOGS / f"results{suffix}.json").read_text().replace("Infinity", "1e999"))
    OUT.mkdir(parents=True, exist_ok=True)
    for f in (fig_traps, fig_hold, fig_cooling, fig_healing, fig_order):
        if all(k in r for k in {"fig_traps": ["p1"], "fig_hold": ["p3"], "fig_cooling": ["p4"], "fig_healing": ["p6"],
                                "fig_order": ["p8"]}[f.__name__]):
            f(r)
            print("drawn", f.__name__)


if __name__ == "__main__":
    main()
