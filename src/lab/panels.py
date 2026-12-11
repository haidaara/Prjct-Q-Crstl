"""What the L2 panels of the lab draw: arrows, perpendicular space, diffraction.

Stage L2 of the lab studio (master plan, section "The lab studio"). The page only draws; every
number of these panels is computed here, and every one is an M2 measure or read straight
from one (``src.measures``). Nothing here is new physics.

Arrows
    Each tile carries two double arrows and two single arrows (Tang and Jaric 1990, Fig. 1a;
    de Bruijn 1981, Fig. 1). The kind of arrow on each edge and the end a DOUBLE arrow points
    to (the apex) come from M2's ``violations.arrow_on_edge``. A SINGLE arrow points to the end
    of its edge where its own tile is OBTUSE, as in the figures of the 1990 papers (Tang-Jaric
    Fig. 1(a), Strandburg-Dressel Fig. 2(a), de Bruijn 1981 Fig. 1; References notes 01, 14,
    15). Since the M2 corrections of 10 December (commit f36c5f1) ``arrow_on_edge`` points it
    there too. The lab still finds that end independently, from the corner angles, and
    ``tests/lab/test_panels.py`` checks that the two agree on every arrow, so a later change in
    either one is caught before it is drawn.

Perpendicular space
    Every vertex is drawn at its window coordinate relative to the window placement:
    h~(n) - origin, with h~ = T n (strain of the cell removed, Tang and Jaric Eq. 2.21) and the
    origin of M2's ``window_report`` (default: minimax placement, unchanged by a shift of the
    whole tiling). The four windows are M2's ``window_polygons``. Inside / outside and the
    excess of each vertex are M2's, not recomputed.

Diffraction
    I(Q) = |sum_r exp(i Q.r)|^2 / N^2 from M2's ``structure_factor`` (1 = every vertex in
    phase). On a periodic cell the only wave vectors with information are the reciprocal
    vectors of the cell, and all of them up to |Q| <= qmax are computed: Bragg peaks and the
    diffuse scattering between them. On an open patch there is no such grid: the spots are
    evaluated at the Bragg positions Q = (4 pi / 5) sum m_a e_par_a of Tang and Jaric
    (Eq. 2.17) with |Q_perp| below a cut, so diffuse scattering between them is not shown
    (said on the panel). Four tracked peaks are M2's ``DEFAULT_PEAKS`` with M2's
    ``peak_height``, the same numbers as ``measure_all``. One state's pattern is noisy; the
    books average over independent samples (Baake and Grimm pp. 476-477, brain map 07).
"""

from __future__ import annotations

from math import ceil, pi

from ..lattice.state import E_PAR, E_PERP, project, step
from ..measures.violations import arrow_on_edge, tile_bit

PANEL_FORMAT = "qlab-panel/1"

# Edges of a tile in the page's polygon order. The page draws a tile as the polygon
# (base, base + e_i, base + e_i + e_j, base + e_j); the core keeps its corners as
# (base, base + e_i, base + e_j, top). Each entry: (corner of the core's list at the low end,
# family "i" or "j", polygon index of the low end, polygon index of the high end).
POLY_EDGES = ((0, "i", 0, 1), (1, "j", 1, 2), (2, "i", 3, 2), (0, "j", 0, 3))


# ---------------------------------------------------------------------- arrows
def _corner_points(state, serial):
    """Plane positions of the corners in polygon order, from the base and the two steps (not
    from the stored corners, which a periodic cell keeps as reduced images)."""
    base, i, j = state.face(serial)
    bi, bj = step(base, i, 1), step(base, j, 1)
    return [project(base), project(bi), project(step(bi, j, 1)), project(bj)]


def obtuse_end(state, serial, k):
    """'low' or 'high': the end of polygon edge k at which the tile's angle exceeds 90
    degrees, found from the positions of the corners."""
    pts = _corner_points(state, serial)
    _, _, lo, hi = POLY_EDGES[k]

    def angle_is_obtuse(p):
        a, b, c = pts[(p - 1) % 4], pts[p], pts[(p + 1) % 4]
        return (a[0] - b[0]) * (c[0] - b[0]) + (a[1] - b[1]) * (c[1] - b[1]) < 0

    ob_lo, ob_hi = angle_is_obtuse(lo), angle_is_obtuse(hi)
    if ob_lo == ob_hi:
        raise RuntimeError(f"Tile {serial}: edge {k} has no single obtuse end.")
    return "low" if ob_lo else "high"


def tile_arrows(state, serial, source="index"):
    """The four arrows of a tile in polygon edge order, as codes the page draws:
    +1 / -1 double arrow pointing to the high / low end of the edge, +2 / -2 single arrow
    pointing to the high / low end (the obtuse end, as in the 1990 figures). None when the
    tile has no decoration."""
    bit = tile_bit(state, serial, source)
    if bit is None:
        return None
    corners, fam = state.tile_corners[serial], {"i": state.tile_i[serial], "j": state.tile_j[serial]}
    out = []
    for k, (corner, f, _, _) in enumerate(POLY_EDGES):
        kind, head = arrow_on_edge(state, serial, (corners[corner], fam[f]), bit)
        if kind == "S":
            head = obtuse_end(state, serial, k)
        out.append((1 if kind == "D" else 2) * (1 if head == "high" else -1))
    return out


def all_arrows(state, source="index"):
    return [tile_arrows(state, s, source) if state.tile_present[s] else None
            for s in range(len(state.tile_base))]


# ---------------------------------------------------------------------- perpendicular space
def _r(x, nd=6):
    return round(float(x), nd)


def run_placement(state):
    """The window placement for the count of points outside DURING A RUN (stage L3, rule of
    M6): the stored grid shifts on a fixed outline (the tiling cannot shift as a whole there),
    the mean of all points otherwise. The minimax count can jump by hundreds after one flip,
    because the best placement itself jumps; the minimax EXCESS stays the yes-or-no test of an
    ideal cut (stage L2)."""
    if state.periods is None:
        from ..measures.perp import perp_map, resolve_strain, stored_phase

        if stored_phase(state, perp_map(resolve_strain(state, "auto"))) is not None:
            return "stored"
    return "mean"


def perp_panel(state, placement="minimax"):
    """Window coordinates of every vertex and the four windows, from M2's measures.

    Points are given relative to the minimax placement, as in stage L2 (``origin``), with
    each point's minimax excess. Stage L3 adds the run placement (``run_placement``): its
    origin, its count of points outside and each point's excess there (sixth entry of a
    point), so the page can draw either and the run count does not jump."""
    from ..measures.perp import (ideal_width, perp_map, perp_width, resolve_strain,
                                 strain_norm, window_polygons, window_report)

    strain = resolve_strain(state, "auto")
    columns = perp_map(strain)
    report = window_report(state, placement)
    run_name = run_placement(state)
    run = window_report(state, run_name)
    ox, oy = report["origin"]
    width = perp_width(state)
    excess, run_excess = report["excess_by_vertex"], run["excess_by_vertex"]
    points = []
    for v in state.slot_vert:
        x, y = project(v, columns)
        e, r = excess[v], run_excess[v]
        points.append([list(v), state.index(v), _r(x - ox), _r(y - oy), None if e is None else _r(e, 9),
                       None if r is None else _r(r, 9)])
    return {
        "placement": report["placement"],
        "origin": [_r(ox), _r(oy)],
        "windows": {str(k): [[_r(x), _r(y)] for x, y in poly] for k, poly in window_polygons(columns).items()},
        "points": points,
        "W2": width["W2"],
        "drift": [width["mean"][0], width["mean"][1]],
        "ideal_W2": ideal_width(strain),
        "strain": [list(row) for row in strain],
        "strain_norm": strain_norm(strain),
        "outside": report["outside"],
        "on_edge": report["on_edge"],
        "no_window": report["no_window"],
        "fraction": report["fraction"],
        "excess": report["excess"],
        "run_placement": run_name,
        "run_origin": [_r(run["origin"][0]), _r(run["origin"][1])],
        "run_outside": run["outside"],
        "run_fraction": run["fraction"],
        "run_excess": run["excess"],
    }


# ---------------------------------------------------------------------- diffraction
def _reciprocal_grid(state, qmax):
    import numpy as np
    from ..measures.fourier import reciprocal_basis

    b = reciprocal_basis(state)                       # rows b1, b2
    smallest = np.linalg.svd(b, compute_uv=False).min()
    m = int(ceil(qmax / smallest)) + 1
    m1, m2 = np.meshgrid(np.arange(-m, m + 1), np.arange(-m, m + 1), indexing="ij")
    m1, m2 = m1.ravel(), m2.ravel()
    keep = (m1 > 0) | ((m1 == 0) & (m2 > 0))          # one of each pair Q, -Q (same intensity)
    q = np.stack([m1, m2], axis=1)[keep] @ b
    norm = np.hypot(q[:, 0], q[:, 1])
    return q[norm <= qmax], None


def _bragg_positions(qmax, qperp_max):
    import numpy as np

    epar, eperp = np.array(E_PAR), np.array(E_PERP)
    r = int(ceil(qmax / (4 * pi / 5))) + 3
    axis = np.arange(-r, r + 1)
    grid = np.stack(np.meshgrid(axis, axis, axis, axis, indexing="ij"), axis=-1).reshape(-1, 4)
    m = np.concatenate([grid, np.zeros((len(grid), 1), dtype=int)], axis=1)  # m_4 = 0: sum e = 0
    q = (4 * pi / 5) * (m @ epar)
    qp = (4 * pi / 5) * (m @ eperp)
    nq, nqp = np.hypot(q[:, 0], q[:, 1]), np.hypot(qp[:, 0], qp[:, 1])
    keep = (nq <= qmax) & (nq > 1e-9) & (nqp <= qperp_max)
    q, qp = q[keep], qp[keep]
    # one of each pair Q, -Q
    half = (q[:, 0] > 1e-9) | ((abs(q[:, 0]) <= 1e-9) & (q[:, 1] > 0))
    return q[half], qp[half]


def diffraction_panel(state, qmax=None, qperp_max=6.0, floor=1e-5, chunk=1500):
    """Spots [qx, qy, I] (I = |S|^2 / N^2, spots below ``floor`` left out) and the four
    tracked peaks of M2 with their heights."""
    import numpy as np
    from ..measures.fourier import peak_height, peak_vector, structure_factor
    from ..measures.summary import DEFAULT_PEAKS

    periodic = state.periods is not None
    if qmax is None:
        # out to the brightest peak (|Q| = 20.3, m = (3, 2, -2, -3, 0)) where it is cheap;
        # on the largest cells to |Q| = 14 (all reciprocal vectors there: 8,637 on 1,364 tiles)
        qmax = 21.0 if (not periodic or state.n_vertices <= 600) else 14.0
    if periodic:
        qs, qperp = _reciprocal_grid(state, qmax)
    else:
        qs, qperp = _bragg_positions(qmax, qperp_max)
    values = np.concatenate([structure_factor(state, qs[k:k + chunk]) for k in range(0, len(qs), chunk)]) \
        if len(qs) else np.zeros(0)
    spots = []
    for k in np.nonzero(values >= floor)[0]:
        row = [_r(qs[k, 0], 4), _r(qs[k, 1], 4), _r(values[k], 7)]
        if qperp is not None:
            row.append(_r(np.hypot(*qperp[k]), 3))
        spots.append(row)
    tracked = []
    for m in DEFAULT_PEAKS:
        q = peak_vector(state, m)
        tracked.append({"m": list(m), "name": "peak_" + "_".join(str(x) for x in m),
                        "Q": [_r(q[0], 4), _r(q[1], 4)], "height": peak_height(state, m)})
    return {
        "grid": "reciprocal vectors of the cell" if periodic else "Bragg positions only (|Q_perp| <= %g)" % qperp_max,
        "qmax": qmax,
        "computed": int(len(qs)),
        "floor": floor,
        "spots": spots,
        "tracked": tracked,
        "friedel": "each spot stands for Q and -Q (equal intensity); the page draws both",
    }


# ---------------------------------------------------------------------- both
def panels(state, n, parts=("perp", "diffraction")):
    """The panel record the page shows as of event ``n`` (-1 = before any event)."""
    out = {"format": PANEL_FORMAT, "n": n, "n_vertices": state.n_vertices}
    if "perp" in parts:
        out["perp"] = perp_panel(state)
    if "diffraction" in parts:
        out["diffraction"] = diffraction_panel(state)
    return out
