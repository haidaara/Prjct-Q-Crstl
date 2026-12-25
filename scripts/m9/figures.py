"""M9 figures from the runs in data/m9/runs, with the errors of exit_test.py.

  python scripts/m9/figures.py          ->  docs/m9/figures/*.png
  python scripts/m9/figures.py --dry    the same from the trial runs, to /tmp/m9_figures_dry (to test this script)

Colours as in M6 to M8: hues in a fixed order, every series with its own marker and a legend. One y-axis per panel. Error bars
are one standard error over the hot starts. Every number drawn is in docs/m9/logs/exit_test.log or figures.log.
"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.collections import PolyCollection  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.m9 import common as C  # noqa: E402
from scripts.m9 import exit_test as X  # noqa: E402
from scripts.m9 import parts as P  # noqa: E402
from src.lattice import obstacles as O  # noqa: E402
from src.lattice.state import is_thick  # noqa: E402

OUT = C.ROOT / "docs" / "m9" / "figures"
BLUE, ORANGE, GREEN = "#257de0", "#f47230", "#00b894"
BLUES = ("#0d366b", "#256abf", "#6da7ec", "#9ec5f4")                         # one hue, dark to light: an ordered series
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
KINDS = {"pore": (BLUE, "o", "pore"), "pin": (ORANGE, "s", "pinned region"), "ghost": (GREEN, "^", "no obstacle, same front")}

plt.rcParams.update({"font.size": 9, "axes.edgecolor": INK2, "axes.labelcolor": INK2, "xtick.color": INK2,
                     "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "lines.linewidth": 2,
                     "lines.markersize": 6, "figure.dpi": 200, "savefig.bbox": "tight", "axes.titlesize": 10,
                     "axes.titlecolor": INK, "axes.titlelocation": "left"})


def curve(ax, x, runs, label, color, marker, **kw):
    """Mean over the runs (first axis) with the jackknife error over the hot starts."""
    runs = np.asarray(runs, float)
    m, e = np.array([X.jack(np.mean, runs[:, i]) for i in range(runs.shape[1])]).T
    ax.errorbar(x, m, yerr=e, color=color, marker=marker, capsize=2, label=label, markeredgecolor="white", markeredgewidth=0.8, **kw)
    print(f"   {label:32s}" + " ".join(f"{v:8.3f}({u:.3f})" for v, u in zip(m, e)))
    return m, e


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / f"{name}.png")
    plt.close(fig)


def fig_scar(a):
    """What a wall forces, against its length, for walls cut from tilings of four temperatures."""
    print("scar: forced mismatches (floor - 4), by perimeter")
    fig, ax = plt.subplots(figsize=(6.2, 3.8))
    order = sorted(range(len(P.WALL_FORMS)), key=lambda i: C.perimeter(P.WALL_FORMS[i]))
    x = [C.perimeter(P.WALL_FORMS[i]) for i in order]
    for beta, color, marker in zip(P.WALL_BETAS, BLUES, "osD^"):
        forced = [[sum(v[0] for v in r["walls"][i]["classes"].values()) - X.CLEAN_FLOOR for i in order] for r in a[f"walls_b{beta:g}"]]
        curve(ax, [u + 0.5 * beta for u in x], forced, "hot tiling (beta 0)" if not beta else f"tiling cooled to beta {beta:g}", color, marker, linestyle="none")
    ax.plot([0, 92], [0, 0.6 * 92], color=INK2, linewidth=1, linestyle="--", label="0.60 per edge length (protocol, for beta 0)")
    ax.set_xlabel("length of the wall (edge lengths)")
    ax.set_ylabel("mismatches the wall forces")
    ax.set_title("What a pore forces is fixed when its wall is cut")
    ax.legend(frameon=False, fontsize=8, title="wall cut from a", title_fontsize=8, alignment="left")
    ax.set_ylim(bottom=min(0, ax.get_ylim()[0]))
    save(fig, "forced_by_the_wall")


def fig_healing(c):
    """All mismatches and the unpaired ones after the front, for pore, pin and ghost."""
    fig, axes = plt.subplots(1, 2, figsize=(8.6, 3.5))
    t = np.array(C.HOLD, float)
    t[0] = 30                                                                    # the reading at 0 has no place on a log axis
    for ax, i, word in zip(axes, (0, 2), ("all mismatches", "mismatches without a partner on their ribbon")):
        print(f"healing: {word}, at {C.HOLD}")
        for kind, (color, marker, label) in KINDS.items():
            curve(ax, t, [X.class_table(r)[:, i] for r in c[kind]], label, color, marker)
            if i == 0:
                ax.axhline(np.mean([X.class_table(r)[0, 1] for r in c[kind]]), color=color, linewidth=1, linestyle=":")
        ax.set_xscale("log")
        ax.set_xticks([30, 100, 1000, 10000], ["0", "100", "1,000", "10,000"])
        ax.set_title(word)
        ax.set_xlabel("sweeps after the front has passed")
        ax.set_ylim(bottom=0)
    axes[0].set_ylabel("per cell, settled copies")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncol=3, frameon=False, fontsize=8, bbox_to_anchor=(0.5, -0.2),
               title="dotted: the floor, no layout can have fewer", title_fontsize=8)
    save(fig, "healing")


def fig_doors(b):
    """Share of the losses that go alone through a door, tiling and walk model."""
    print("doors: share alone through a door, quench, v 0.3, v 0.03")
    fig, ax = plt.subplots(figsize=(5.4, 3.5))
    tags = ("quench", "v0.3", "v0.03")
    tab = {tag: [x + y for x, y in zip(X.losses(b[f"doors_r6_{tag}"]), X.losses(b[f"doors_r10_{tag}"]))] for tag in tags}
    for shift, label, color, marker, f, take in ((-0.06, "tilings", BLUE, "o", X.share, (0, 1)),
                                                 (0.06, "walk model at the same loss", ORANGE, "s", X.model_share, (0, 2))):
        m, e = np.array([X.jack(f, *(tab[tag][i] for i in take)) for tag in tags]).T
        ax.errorbar(np.arange(3) + shift, m, yerr=e, color=color, marker=marker, linestyle="none", capsize=2, label=label, markeredgecolor="white", markeredgewidth=0.8)
        print(f"   {label:32s}" + " ".join(f"{v:8.3f}({u:.3f})" for v, u in zip(m, e)))
    ax.set_xticks(range(3), ["quench", "front, speed 0.3", "front, speed 0.03"])
    ax.set_xlim(-0.5, 2.5)
    ax.set_ylim(0, None)
    ax.set_ylabel("share lost alone, through a door")
    ax.set_title("Even at an open door most mismatches leave in pairs")
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    save(fig, "by_which_door")


def fig_where(c):
    """Mismatches per area against the distance from the wall, at the end of the hold, with the ghost at the same places."""
    fig, axes = plt.subplots(1, 3, figsize=(9.2, 3.3), sharey=True)
    for ax, (name, radius) in zip(axes, (("pore_r3", 3.0), ("pore", 6.0), ("pore_r10", 10.0))):
        edges = np.arange(0, 33, 4.0)
        area = np.pi * ((radius + edges[1:]) ** 2 - (radius + edges[:-1]) ** 2)
        print(f"where: mismatches per 1,000 square edge lengths, radius {radius:g}, by distance from the wall in steps of 4")
        for run, kind in ((name, "pore"), ("ghost", "ghost")):
            color, marker, label = KINDS[kind]
            got = [1000 * np.histogram(np.hypot(*np.array(r["hold"][-1]["points"], float).reshape(-1, 2).T) - radius, edges)[0] / area
                   for r in c[run][:len(c[name])]]
            curve(ax, (edges[1:] + edges[:-1]) / 2, got, label, color, marker)
        ax.set_title(f"radius {radius:g}")
        ax.set_xlabel("distance from the wall (edge lengths)")
    axes[0].set_ylabel("mismatches per 1,000 square\nedge lengths, end of the hold")
    axes[0].set_ylim(bottom=0)
    axes[2].legend(frameon=False, fontsize=8)
    save(fig, "where_they_stay")


def fig_picture():
    """Three moments of one run past a pore (a picture, with a seed of its own; not a result)."""
    hot = C.ArrivalSampler(C.pin_strip(C.BASE.copy()), 0.0, seed="m9/picture/hot")
    hot.run_plain(3000 * hot.n)                                                  # a picture needs no production hot start
    state, shape = C.place_obstacle(hot.to_state(), ("disc", 6.0), "pore", C.number("m9/picture"))
    s = C.ArrivalSampler(state, 0.0, seed="m9/picture", arrival=C.A.arrival_map(C.BASE.periods, "bent", shape))
    v, middle = 0.1, np.array(O.shape_centre(shape, C.BASE.periods))
    s.begin()
    fig, axes = plt.subplots(1, 3, figsize=(9.2, 4.2))
    for ax, far in zip(axes, (18.0, 36.0, 62.0)):
        s.run_to((far - C.STRIP + C.RAMP) / v, C.moving_front(4.0, v, C.RAMP, start=C.STRIP - C.RAMP))
        t = s.tiles()
        frame = np.stack([C.E_ALONG, C.E_ACROSS])
        e = O._E @ frame.T
        half = (O._E[t[:, 1]] + O._E[t[:, 2]]) / 2
        base = (O.wrap(s.coord[t[:, 0]] @ O._E + half - middle, C.BASE.periods) - half) @ frame.T
        quads = np.stack([base, base + e[t[:, 1]], base + e[t[:, 1]] + e[t[:, 2]], base + e[t[:, 2]]], axis=1)
        ax.add_collection(PolyCollection(quads, facecolors=["#dfeaf8" if is_thick(int(i), int(j)) else "#ffffff" for i, j in t[:, 1:]],
                                         edgecolors="#b9c4d0", linewidths=0.2))
        p = O.wrap(s.bad_edge_points() - middle, C.BASE.periods) @ frame.T
        ax.plot(p[:, 0], p[:, 1], "o", color=ORANGE, markersize=2.8, markeredgewidth=0)
        x, y = np.meshgrid(np.linspace(-26, 26, 160), np.linspace(-27, 33, 180))
        reach = s.arrival_of((np.stack([x.ravel(), y.ravel()], axis=1) @ frame + middle) @ O._E.T * 0.4).reshape(x.shape)      # E^T E = 2.5
        reach[np.hypot(x, y) < 6] = np.nan
        ax.contour(x, y, reach, levels=[far], colors=BLUE, linewidths=1.6)
        ax.set(xlim=(-26, 26), ylim=(-27, 33), aspect="equal", xticks=[], yticks=[])
        ax.grid(False)
        ax.set_title(f"cold as far as {far:.0f} from the seed", fontsize=9)
    fig.text(0.13, 0.1, "orange: mismatches; blue line: edge of the cold region, bent around the pore; seed line below the picture. Speed 0.1.", color=INK2, fontsize=8)
    save(fig, "front_past_a_pore")


def main(argv):
    global OUT
    if "--dry" in argv:
        P.DRY, C.STORE_PREFIX, OUT = True, "dry_", Path("/tmp/m9_figures_dry")
    a, b, c = (X.load(part) for part in "abc")
    fig_scar(a)
    fig_healing(c)
    fig_doors(b)
    fig_where(c)
    fig_picture()
    print("figures in", OUT)


if __name__ == "__main__":
    main(sys.argv[1:])
