"""Figures of chapters 2 to 6, drawn from the project's own code and stored results.

  python thesis/figures/make_figures.py            all figures
  python thesis/figures/make_figures.py flips      one figure (names: see FIGURES at the end)

Geometry comes from src/ (the same code the simulations use). Data points come from
docs/m5/logs/exit_test.json and from the published values in scripts/m5/targets.py. Nothing is
typed in by hand except the constants marked with the record they come from.
Each figure is written as a PDF beside this script.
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
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts" / "m5")]

import targets  # noqa: E402
from src.energy.matching_rules import MatchingRuleEnergy, arrow, worm_family  # noqa: E402
from src.lattice.approximant import fibonacci_cell, make_approximant  # noqa: E402
from src.lattice.state import FlipStatus, is_thick, project, step  # noqa: E402
from src.measures.perp import perp_map, resolve_strain, window_polygons  # noqa: E402
from src.measures.violations import violation_census  # noqa: E402
from src.sampler.fast import FastSampler  # noqa: E402

BLUE, ORANGE, GREEN = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
THICK, THIN, EDGE = "#dbe8f8", "#f6ead9", "#8c8c8c"
BAD = "#d0021b"

plt.rcParams.update({
    "font.family": "serif", "font.serif": ["STIXGeneral"],
    "mathtext.fontset": "stix", "font.size": 9, "axes.edgecolor": INK2, "axes.labelcolor": INK,
    "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.5, "lines.linewidth": 1.4,
    "lines.markersize": 5, "savefig.bbox": "tight", "axes.titlesize": 9.5, "axes.titlecolor": INK,
    "axes.titlelocation": "left", "legend.frameon": False, "legend.fontsize": 8.5, "pdf.fonttype": 42})


def save(fig, name):
    fig.savefig(OUT / f"{name}.pdf", metadata={"CreationDate": None})
    plt.close(fig)
    print(f"{name}.pdf")


# ------------------------------------------------------------------ drawing tilings
def bare(ax):
    ax.set_aspect("equal")
    ax.axis("off")


def corner_points(state, serial):
    """Corners base, +i, +j, top as plane points of one image of the tile."""
    base, i, j = state.tile_base[serial], state.tile_i[serial], state.tile_j[serial]
    return [np.array(project(n)) for n in (base, step(base, i, 1), step(base, j, 1), step(step(base, i, 1), j, 1))]


def ring(points):
    return np.array([points[0], points[1], points[3], points[2]])


def patch_faces(cell, half):
    """All images of the cell's tiles whose centre falls in the square |x|, |y| < half."""
    u, v = (np.array(project(p)) for p in cell.periods)
    out = []
    centre = 0.5 * (u + v)
    reach = 2 + int(2 * half / min(np.linalg.norm(u), np.linalg.norm(v)))
    for serial in range(cell.n_tiles):
        pts = corner_points(cell, serial)
        for a in range(-reach, reach + 1):
            for b in range(-reach, reach + 1):
                shift = a * u + b * v - centre
                mid = 0.5 * (pts[0] + pts[3]) + shift
                if abs(mid[0]) < half and abs(mid[1]) < half:
                    out.append((serial, [p + shift for p in pts]))
    return out


def draw_tiles(ax, polygons, thick, lw=0.5, alpha=1.0):
    colours = [THICK if t else THIN for t in thick]
    ax.add_collection(PolyCollection(polygons, facecolors=colours, edgecolors=EDGE, linewidths=lw, alpha=alpha))


def draw_arrow(ax, low, high, kind, head, inner, size=0.16, colour=INK):
    """One arrow (single or double) on the edge, set slightly inside its tile."""
    tail, tip = (low, high) if head > 0 else (high, low)
    along = tip - tail
    along = along / np.linalg.norm(along)
    normal = np.array([-along[1], along[0]])
    middle = 0.5 * (tail + tip)
    if normal @ (inner - middle) < 0:
        normal = -normal
    middle = middle + 0.07 * normal
    for offset in ((0.0,) if kind == "S" else (-0.09, 0.09)):
        point = middle + (offset + size / 2) * along
        wing = np.array([point - size * along + 0.42 * size * normal, point, point - size * along - 0.42 * size * normal])
        ax.plot(*wing.T, color=colour, lw=0.9, solid_capstyle="round", solid_joinstyle="round")


def tile_arrows(ax, energy, state, serial, points, size=0.16, only=None):
    tile = energy.tile(state, serial)
    c = tile.corners
    names = {c[k]: k for k in range(4)}
    inner = sum(points) / 4
    for low, family in ((c[0], tile.i), (c[0], tile.j), (c[2], tile.i), (c[1], tile.j)):
        kind, head = arrow(tile, (low, family))
        if only and kind != only:
            continue
        a = names[low]
        b = {(0, tile.i): 1, (0, tile.j): 2, (2, tile.i): 3, (1, tile.j): 3}[(a, family)]
        draw_arrow(ax, points[a], points[b], kind, head, inner, size)


# ------------------------------------------------------------------ figures
def fig_tiles():
    """The two decorated rhombi and a piece of a Penrose tiling."""
    energy = MatchingRuleEnergy.four_level()
    cell = make_approximant(*fibonacci_cell(7))
    fig, axes = plt.subplots(1, 2, figsize=(5.9, 2.6), width_ratios=(1, 2.05))
    ax = axes[0]
    for thick, y in ((True, 1.25), (False, -0.35)):
        for serial in range(cell.n_tiles):
            i, j = cell.tile_i[serial], cell.tile_j[serial]
            if is_thick(i, j) == thick and energy.tile(cell, serial).bit == 0:
                break
        pts = corner_points(cell, serial)
        long_axis = pts[3] - pts[0] if np.linalg.norm(pts[3] - pts[0]) > np.linalg.norm(pts[1] - pts[2]) else pts[1] - pts[2]
        turn = -math.atan2(long_axis[1], long_axis[0])
        r = np.array([[math.cos(turn), -math.sin(turn)], [math.sin(turn), math.cos(turn)]])
        mid = sum(pts) / 4
        pts = [r @ (p - mid) + np.array([0, y]) for p in pts]
        draw_tiles(ax, [ring(pts)], [thick], lw=0.9)
        tile_arrows(ax, energy, cell, serial, pts, size=0.13)
        ax.text(0, y - (0.95 if thick else 0.62), "thick (72°, 108°)" if thick else "thin (36°, 144°)", ha="center", color=INK)
    ax.set_xlim(-1.1, 1.1)
    ax.set_ylim(-1.15, 1.9)
    ax.set_title("(a) tiles and arrows")
    ax = axes[1]
    faces = patch_faces(cell, 5.2)
    draw_tiles(ax, [ring(p) for _, p in faces], [is_thick(cell.tile_i[s], cell.tile_j[s]) for s, _ in faces], lw=0.7)
    ax.set_xlim(-5.4, 5.4)
    ax.set_ylim(-4.2, 4.2)
    ax.set_title("(b) a piece of a Penrose tiling")
    for a in axes:
        bare(a)
    save(fig, "tiles")


def _perp_points(state):
    columns = perp_map(resolve_strain(state, "auto"))
    points = {k: [] for k in (1, 2, 3, 4)}
    for v in state.slot_vert:
        points[state.index(v)].append(project(v, columns))
    everything = np.array([p for k in points for p in points[k]])
    mean = everything.mean(axis=0)
    return {k: np.array(p) - mean for k, p in points.items()}, columns


def fig_perp():
    """Vertices in perpendicular space: a lowest-energy cell and the same cell at infinite temperature."""
    cell = make_approximant(*fibonacci_cell(7))
    hot = FastSampler(cell.copy(), beta=0.0, seed=20261225)
    hot.run(3000)
    fig, axes = plt.subplots(2, 4, figsize=(6.0, 3.25), sharex=True, sharey=True)
    for row, (state, name) in enumerate(((cell, "lowest energy"), (hot.to_state(), "infinite temperature"))):
        points, columns = _perp_points(state)
        windows = window_polygons(columns)
        for k in (1, 2, 3, 4):
            ax = axes[row, k - 1]
            polygon = np.array(windows[k])
            ax.fill(*polygon.T, facecolor="none", edgecolor=ORANGE, lw=1.3, zorder=3)
            ax.plot(*points[k].T, ".", ms=1.5, color=BLUE, alpha=0.75, zorder=2, rasterized=True)
            ax.set_aspect("equal")
            ax.grid(False)
            ax.set_xticks([])
            ax.set_yticks([])
            for side in ax.spines.values():
                side.set_visible(True)
                side.set_color(GRID)
            if row == 0:
                ax.set_title(f"index {k}", loc="center")
        axes[row, 0].set_ylabel(name)
    axes[0, 0].set_xlim(-3.6, 3.6)
    axes[0, 0].set_ylim(-3.6, 3.6)
    fig.tight_layout(pad=0.4)
    save(fig, "perp")


def fig_flips():
    """The two hexagon moves, with the two edges whose match changes."""
    cell = make_approximant(*fibonacci_cell(7))
    fig, axes = plt.subplots(1, 4, figsize=(6.1, 1.95))
    found = {}
    for centre in list(cell.slot_vert):
        status, plan = cell.flip_plan(centre)
        if status is not FlipStatus.DONE:
            continue
        found.setdefault(sum(is_thick(cell.tile_i[s], cell.tile_j[s]) for s in plan[0]), plan)
        if len(found) == 2:
            break
    for panel, (thick_count, name) in enumerate(((2, "long"), (1, "short"))):
        plan = found[thick_count]
        signs, centre = plan[1], plan[3]
        m = worm_family(cell, plan)      # the family of the two edges whose match changes
        families = sorted(signs)
        c = np.array(centre)
        unit = {a: signs[a] * np.eye(5, dtype=int)[a] for a in families}
        outline = []
        a, b, d = families
        for combo in ((a,), (a, b), (b,), (b, d), (d,), (d, a)):
            outline.append(c + sum(unit[x] for x in combo))
        far = c + sum(unit.values())
        def pos(n):
            return np.array(project(tuple(int(x) for x in n)))
        middle = (pos(c) + pos(far)) / 2
        axis = pos(far) - pos(c)
        turn = -math.atan2(axis[1], axis[0]) + math.pi / 2
        r = np.array([[math.cos(turn), -math.sin(turn)], [math.sin(turn), math.cos(turn)]])
        place = lambda n: r @ (pos(n) - middle)  # noqa: E731
        for step_, origin, sign in ((0, c, 1), (1, far, -1)):
            ax = axes[2 * panel + step_]
            polygons, thick = [], []
            for x, y in ((a, b), (b, d), (a, d)):
                q = [origin, origin + sign * unit[x], origin + sign * unit[x] + sign * unit[y], origin + sign * unit[y]]
                polygons.append([place(n) for n in q])
                thick.append(is_thick(min(x, y), max(x, y)))
            draw_tiles(ax, polygons, thick, lw=0.9)
            for x in families:
                if x == m:
                    continue
                p, q = c + unit[x], c + unit[x] + unit[m]
                ax.plot(*np.array([place(p), place(q)]).T, color=BLUE, lw=3.2, solid_capstyle="round")
            for n in outline + [origin]:
                index = int(sum(n)) + cell.index_offset
                x, y = place(n)
                ax.text(x, y, str(index), ha="center", va="center", fontsize=8, color=INK,
                        bbox=dict(boxstyle="circle,pad=0.12", fc="white", ec=EDGE, lw=0.6))
            ax.set_title(f"{name} hexagon, {'before' if step_ == 0 else 'after'}", loc="center", fontsize=9)
            ax.set_xlim(-1.75, 1.75)
            ax.set_ylim(-1.75, 1.75)
            bare(ax)
    fig.tight_layout(pad=0.3)
    save(fig, "flips")


def fig_cell():
    """The 199-tile cell: its two mismatches, and the ribbons that must carry them."""
    from src.measures.ribbons import state_ribbons
    cell = make_approximant(*fibonacci_cell(5))
    census = violation_census(cell)
    table = [r for r in state_ribbons(cell) if r.lean_sum != 0]
    on = {}
    for colour, r in zip((BLUE, ORANGE), table):
        for s in r.tiles:
            on.setdefault(s, []).append(colour)
    fig, ax = plt.subplots(figsize=(4.6, 3.6))
    u, v = (np.array(project(p)) for p in cell.periods)
    polygons, colours = [], []
    bad_lines = []
    bad = {(e[0], e[1]) for e in census["single"]}
    for serial in range(cell.n_tiles):
        pts = corner_points(cell, serial)
        # bring the tile's centre into the cell
        m = np.linalg.solve(np.column_stack([u, v]), 0.5 * (pts[0] + pts[3]))
        shift = -np.floor(m[0]) * u - np.floor(m[1]) * v
        pts = [p + shift for p in pts]
        polygons.append(ring(pts))
        colours.append({BLUE: "#9cc3f2", ORANGE: "#f9bd9d"}[on[serial][0]] if len(on.get(serial, [])) == 1
                       else "#c9b6d6" if serial in on else (THICK if is_thick(cell.tile_i[serial], cell.tile_j[serial]) else THIN))
        i, j = cell.tile_i[serial], cell.tile_j[serial]
        c = cell.tile_corners[serial]
        for low, family, a, b in ((c[0], i, 0, 1), (c[0], j, 0, 2), (c[2], i, 2, 3), (c[1], j, 1, 3)):
            if (low, family) in bad:
                bad_lines.append([pts[a], pts[b]])
    ax.add_collection(PolyCollection(polygons, facecolors=colours, edgecolors=EDGE, linewidths=0.5))
    ax.add_collection(LineCollection(bad_lines, colors=BAD, linewidths=3.2, capstyle="round", zorder=4))
    ax.autoscale_view()
    ax.legend(handles=[Patch(fc="#9cc3f2", ec=EDGE, label=f"ribbon of direction {table[0].family}, D = {table[0].lean_sum:+d}"),
                       Patch(fc="#f9bd9d", ec=EDGE, label=f"ribbon of direction {table[1].family}, D = {table[1].lean_sum:+d}"),
                       Line2D([], [], color=BAD, lw=3.2, label="mismatched edge")],
              loc="upper center", bbox_to_anchor=(0.5, 0.02), ncols=3, handlelength=1.3, columnspacing=1.2)
    bare(ax)
    print("  ribbons with D != 0:", [(r.family, r.lean_sum, len(r.tiles)) for r in table], "mismatches", len(bad))
    save(fig, "cell")


def _results():
    return json.loads((ROOT / "docs" / "m5" / "logs" / "exit_test.json").read_text())


def fig_exact():
    """29-tile cell: sampled energy and specific heat against exact enumeration."""
    rows = _results()["part3"]["rows"]
    b = np.array([r["beta"] for r in rows])
    fig, axes = plt.subplots(1, 2, figsize=(6.0, 2.5))
    for ax, key, name in ((axes[0], "e", "energy per tile $e$"), (axes[1], "c", "specific heat per tile $c$")):
        z = np.array([(r[key] - r[f"{key}_exact"]) / r[f"{key}_error"] if r[f"{key}_error"] > 1e-9 else np.nan for r in rows])
        ax.axhspan(-1, 1, color=GRID, lw=0)
        ax.axhline(0, color=INK2, lw=0.8)
        ax.plot(b, z, "o", color=BLUE)
        ax.set_ylim(-3.2, 3.2)
        ax.set_xlabel(r"inverse temperature $\beta$")
        ax.set_title(name)
        print("  rms z", key, round(float(np.sqrt(np.nanmean(z ** 2))), 2))
    axes[0].set_ylabel("(measured $-$ exact) / error")
    fig.tight_layout()
    save(fig, "exact")


def fig_size():
    """Energy per tile at beta = 1 for the eight cells, with the published points."""
    d = _results()["part4"]
    fig, ax = plt.subplots(figsize=(4.9, 2.9))
    for sizes, colour, marker, name in (((76, 304, 684), ORANGE, "s", "76-tile cell and its supercells"),
                                        ((199, 796), GREEN, "^", "199-tile cell and its supercell"),
                                        ((521, 1364, 3571), BLUE, "o", "the next three cells")):
        x = np.array(sizes, float)
        ours = np.array([d["e"][str(n)] for n in sizes])
        ax.errorbar(x * 1.045, [targets.FIG17[n] for n in sizes], targets.FIG17_ERROR, fmt=marker, mfc="white", color=INK2,
                    ms=5, lw=0.9, zorder=3)
        ax.errorbar(x, ours[:, 0], ours[:, 1], fmt=marker, color=colour, ms=5, zorder=4, label=name)
        for n, y in zip(sizes, ours[:, 0]):
            above = n in (304, 684)
            ax.annotate(f"{n:,}", (n, y), xytext=(0, 9 if above else -15), textcoords="offset points", ha="center",
                        fontsize=8, color=INK2)
    value, _ = targets.published_energy(1.0), None
    ax.axhline(value, color=INK2, lw=0.8, ls=(0, (4, 3)))
    ax.text(4700, value + 0.0004, "Eq. (6.11)", ha="right", fontsize=8, color=INK2)
    ax.errorbar([], [], fmt="o", mfc="white", color=INK2, ms=5, lw=0.9, label="Tang and Jarić, Fig. 17 (shifted right)")
    ax.set_xscale("log")
    ax.set_xticks([100, 300, 1000, 3000], ["100", "300", "1,000", "3,000"])
    ax.minorticks_off()
    ax.set_xlabel("number of tiles $N$")
    ax.set_ylabel(r"energy per tile at $\beta = 1$")
    ax.legend(loc="lower right", fontsize=8)
    ax.set_xlim(62, 5000)
    ax.set_ylim(0.1405, 0.1665)
    save(fig, "size")


# Difference between the two forms of the size extrapolation, docs/m5/exit-test.md, Section 4 (the error to
# quote from beta 1.5 on), and the energy of the 9,349-tile cell, docs/m5/addendum-9349.md, Section 2.
TWO_FORMS = {1.5: (0.09286, 0.09298), 1.75: (0.06867, 0.06883), 2.0: (0.04970, 0.04991), 2.25: (0.03523, 0.03547)}
LARGEST_CELL = {2.5: (0.024842, 0.000011), 3.0: (0.011618, 0.000009), 3.5: (0.005159, 0.000006)}


def fig_energy():
    """Energy at infinite size minus the published fit, and the specific heat."""
    rows = _results()["part5"]["rows"]
    fig, axes = plt.subplots(1, 2, figsize=(5.9, 2.6))
    ax = axes[0]
    ax.axhspan(-0.5, 0.5, color=GRID, lw=0)
    ax.axhline(0, color=INK2, lw=0.8)
    low = [(r["beta"], r["e_inf"], r["e_err"]) for r in rows if r["beta"] < 1.5]
    middle = [(b, (x + y) / 2, abs(y - x) / 2) for b, (x, y) in TWO_FORMS.items()]
    for points, marker, colour, name in ((low + middle, "o", BLUE, "infinite size"),
                                         ([(b, *v) for b, v in LARGEST_CELL.items()], "D", GREEN, "9,349-tile cell")):
        b, e, d = np.array(points).T
        diff = 1e3 * (e - np.array([targets.published_energy(x) for x in b]))
        ax.errorbar(b, diff, 1e3 * d, fmt=marker, color=colour, ms=4.5, label=name)
        print("  largest difference x 1000", name, round(float(np.abs(diff).max()), 2))
    ax.text(3.95, 0.52, "published error", ha="right", va="bottom", fontsize=8, color=INK2)
    ax.set_ylim(-1.1, 1.1)
    ax.set_xlim(-0.15, 4.1)
    ax.set_xlabel(r"inverse temperature $\beta$")
    ax.set_title(r"(a) $10^3 \times$ (energy $-$ published fit)")
    ax.legend(loc="lower left", fontsize=8)
    ax = axes[1]
    fine = np.linspace(0, 4, 400)
    ax.plot(fine, [targets.published_specific_heat(x) for x in fine], color=INK2, lw=1.0, label="Tang and Jarić, fit")
    f = targets.FIG19
    ax.errorbar(list(f), [y for y, _ in f.values()], [e for _, e in f.values()], fmt="s", mfc="white", color=INK2, ms=5, lw=0.9,
                label="Tang and Jarić, Fig. 19")
    ax.errorbar([r["beta"] for r in rows], [r["c"] for r in rows], [r["c_err"] for r in rows], fmt="o", color=BLUE, ms=3.6,
                label="this work, largest cell")
    ax.set_xlabel(r"inverse temperature $\beta$")
    ax.set_title("(b) specific heat per tile")
    ax.legend(loc="lower center", fontsize=8)
    ax.set_ylim(0, 0.31)
    fig.tight_layout()
    save(fig, "energy")


FLOOR = {76: 0.83088, 199: 0.83422, 521: 0.83509, 1364: 0.83531, 3571: 0.83538}   # docs/m5/exit-test.md, Section 3.8
THREE_LARGEST = {2.5: (0.994, 0.011), 3.0: (1.130, 0.009), 3.5: (1.150, 0.017)}      # docs/m5/addendum-9349.md, Section 2


def _slope(sizes, y, dy):
    x = np.log(sizes)
    w = 1 / np.asarray(dy) ** 2
    mean = (w * x).sum() / w.sum()
    s = (w * (x - mean) * y).sum() / (w * (x - mean) ** 2).sum()
    return s, 1 / math.sqrt((w * (x - mean) ** 2).sum())


def fig_stiffness():
    """Fig. 22 of Tang and Jaric with the two choices of the subtracted zero-temperature width."""
    d = _results()["part6"]
    fig, axes = plt.subplots(1, 2, figsize=(5.9, 2.9))
    ax = axes[0]
    f = targets.FIG22
    ax.errorbar(list(f), [y for y, _ in f.values()], [e for _, e in f.values()], fmt="s", mfc="white", color=INK2, ms=4.5, lw=0.9,
                label="Tang and Jarić, Fig. 22")
    good, bad = [], []
    for r in d["rows"]:
        sizes = [int(n) for n in r["W2"]]
        y = np.array([r["W2"][str(n)][0] - FLOOR[n] for n in sizes])
        dy = np.array([r["W2"][str(n)][1] for n in sizes])
        s, e = _slope(sizes, y, dy)
        k = math.exp(2 * r["beta"])
        good.append((r["beta"], s * k, e * k))
        bad.append((r["beta"], r["scaled"], r["scaled_err"]))
    good, bad = np.array(good), np.array(bad)
    keep = good[:, 0] <= 3.5
    ax.plot(bad[keep, 0], bad[keep, 1], "^", mfc="white", color=ORANGE, label="ideal width subtracted")
    ax.plot(good[keep, 0], good[keep, 1], "o", color=BLUE, label="$W_0$ subtracted, five cells")
    ax.errorbar(list(THREE_LARGEST), [y for y, _ in THREE_LARGEST.values()], [e for _, e in THREE_LARGEST.values()], fmt="D",
                color=GREEN, ms=4.5, label="$W_0$ subtracted, three largest cells")
    print("  corrected slope x exp(2 beta):", [(float(b), round(float(s), 3)) for b, s, _ in good[keep]])
    print("  as committed                 :", [(float(b), round(float(s), 3)) for b, s, _ in bad[keep]])
    ax.set_xlabel(r"inverse temperature $\beta$")
    ax.set_title(r"(a) slope of the width $\times\, e^{2\beta}$")
    ax.legend(loc="upper left", fontsize=8)
    ax.set_ylim(0, 2.35)
    ax = axes[1]
    betas, k_long, k_err = [], [], []
    for r in d["rows"]:
        if r["beta"] > 2:
            break
        modes = r["K_modes"]["3571"][:2]
        betas.append(r["beta"])
        k_long.append(np.mean([m[1] for m in modes]))
        k_err.append(math.sqrt(sum(m[2] ** 2 for m in modes)) / 2)
    ax.errorbar(betas, k_long, k_err, fmt="o", color=BLUE)
    ax.set_yscale("log")
    ax.set_yticks([1, 2, 5, 10], ["1", "2", "5", "10"])
    ax.minorticks_off()
    ax.set_xlabel(r"inverse temperature $\beta$")
    ax.set_title(r"(b) stiffness $K$, longest waves")
    print("  K longest two waves:", [(b, round(float(k), 3)) for b, k in zip(betas, k_long)])
    fig.tight_layout()
    save(fig, "stiffness")


FIGURES = {"tiles": fig_tiles, "perp": fig_perp, "flips": fig_flips, "cell": fig_cell, "exact": fig_exact,
           "size": fig_size, "energy": fig_energy, "stiffness": fig_stiffness}

if __name__ == "__main__":
    for name in sys.argv[1:] or FIGURES:
        FIGURES[name]()
