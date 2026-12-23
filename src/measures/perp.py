"""Perpendicular-space measures of a TilingState: strain, width, window.

Conventions (Tang and Jaric, PRB 41, 4524 (1990), Sec. II B-D, tile edge a = 1):

* r(n) = sum n_a e_par_a (Eq. 2.8), h(n) = sum n_a e_perp_a (Eq. 2.9), both with unit basis
  vectors (Eqs. 2.3 and 2.10; the M1 core mirrors both in y, which changes no scalar below).
* Phason strain E is the 2 x 2 matrix with h = h0 + E r on average (Eq. 2.11). On a periodic
  cell it follows exactly from the two integer period vectors: E = H R^-1 with
  R = (r(u), r(v)) and H = (h(u), h(v)) as columns. It is NOT taken from the printed Eq. 6.6,
  whose sign is opposite to Eqs. 6.4-6.5 (brain-map/11).
* The fluctuating coordinate is h~(n) = h(n) - E r(n) (Eq. 2.21). It is a linear map T of the
  integer label, T e_a = e_perp_a - E e_par_a, with T u = T v = 0, so it has one value per
  vertex of a periodic cell whichever periodic image is stored.
* Width: W2 = (1/N) sum |h~ - mean|^2 (Eq. 2.30). It is a mean square, not a length.
* Window coordinate: w(n) = T n + phase, where the phase comes from the grid shifts that made
  the tiling. A vertex of index k of an ideal tiling lies in the window
  W_k = T({lambda in [0,1]^5 : sum lambda = k}), a pentagon (de Bruijn 1981, Theorem 8.1;
  strained on a periodic cell, Tang and Jaric, Appendix).

A flip sequence can shift a whole periodic tiling by an integer vector that is not a period
(found in the review of M1). Such a shift adds one constant to every h~. W2, the strain, and
the two window counts with ``placement="mean"`` or ``"minimax"`` do not change under it; the
constant itself is reported as ``mean`` (the drift). ``placement="stored"`` uses the stored
shifts and is meant for fixed outlines, where the tiling cannot shift.
"""

from fractions import Fraction
from itertools import combinations
from math import pi, sin

from ..lattice.state import E_PAR, E_PERP, is_thick, project

EPS = 1e-9
TAU = (1 + 5 ** 0.5) / 2
ZERO_STRAIN = ((0.0, 0.0), (0.0, 0.0))


# ---------------------------------------------------------------------- small 2 x 2 algebra
def _inverse(m):
    (a, b), (c, d) = m
    det = a * d - b * c
    if abs(det) < 1e-14:
        raise ValueError("Singular 2 x 2 matrix.")
    return ((d / det, -b / det), (-c / det, a / det))


def _matmul(m, n):
    return tuple(tuple(sum(m[r][k] * n[k][c] for k in range(2)) for c in range(2)) for r in range(2))


def _apply(m, v):
    return (m[0][0] * v[0] + m[0][1] * v[1], m[1][0] * v[0] + m[1][1] * v[1])


def _columns(c0, c1):
    return ((c0[0], c1[0]), (c0[1], c1[1]))


# ---------------------------------------------------------------------- strain
def cell_matrix(periods):
    """R = (r(u), r(v)) as columns: the two period vectors of the cell in the plane."""
    return _columns(project(periods[0], E_PAR), project(periods[1], E_PAR))


def strain_from_periods(periods):
    """Exact phason strain E = H R^-1 of a periodic cell from its integer period vectors."""
    h = _columns(project(periods[0], E_PERP), project(periods[1], E_PERP))
    return _matmul(h, _inverse(cell_matrix(periods)))


def tile_gradient(i, j):
    """Gradient of h over one tile with edge families (i, j): the matrix G with
    G e_par_i = e_perp_i and G e_par_j = e_perp_j. h is affine on a tile, so this is exact."""
    return _matmul(_columns(E_PERP[i], E_PERP[j]), _inverse(_columns(E_PAR[i], E_PAR[j])))


def tile_area(i, j):
    return sin(2 * pi / 5) if is_thick(i, j) else sin(pi / 5)


_GRADIENTS = {(i, j): tile_gradient(i, j) for i in range(5) for j in range(i + 1, 5)}
_AREAS = {(i, j): tile_area(i, j) for i in range(5) for j in range(i + 1, 5)}


def mean_tile_strain(state, serials=None):
    """Area-weighted mean of the tile gradients: the average slope of the de Bruijn surface.

    Returns (E, area). Over a whole periodic cell it equals ``strain_from_periods`` exactly
    (the integral of a gradient over a torus depends on the periods only); over an open patch
    it is the strain seen through the tile counts (Tang and Jaric Eq. 2.14 read backwards).
    """
    if serials is None:
        serials = [t for t in range(len(state.tile_base)) if state.tile_present[t]]
    total = [[0.0, 0.0], [0.0, 0.0]]
    area = 0.0
    for serial in serials:
        key = (state.tile_i[serial], state.tile_j[serial])
        g, a = _GRADIENTS[key], _AREAS[key]
        area += a
        for r in range(2):
            for c in range(2):
                total[r][c] += a * g[r][c]
    if area == 0:
        return None, 0.0
    return tuple(tuple(x / area for x in row) for row in total), area


def fitted_strain(state):
    """Least-squares plane through h against r over the vertices (Tang and Jaric Eq. 2.11).

    Open patches only: on a periodic cell r is defined up to a period, the fit would depend on
    the stored images, and the exact value is ``strain_from_periods``. Returns (E, h0) with
    h = h0 + E r the fitted plane.
    """
    if state.periods is not None:
        raise ValueError("Use strain_from_periods on a periodic cell; a plane fit depends on "
                         "which periodic images are stored.")
    pts = [(project(v, E_PAR), project(v, E_PERP)) for v in state.slot_vert]
    n = len(pts)
    rm = (sum(p[0][0] for p in pts) / n, sum(p[0][1] for p in pts) / n)
    hm = (sum(p[1][0] for p in pts) / n, sum(p[1][1] for p in pts) / n)
    rr = [[0.0, 0.0], [0.0, 0.0]]
    hr = [[0.0, 0.0], [0.0, 0.0]]
    for r, h in pts:
        dr = (r[0] - rm[0], r[1] - rm[1])
        dh = (h[0] - hm[0], h[1] - hm[1])
        for a in range(2):
            for b in range(2):
                rr[a][b] += dr[a] * dr[b]
                hr[a][b] += dh[a] * dr[b]
    strain = _matmul(tuple(map(tuple, hr)), _inverse(tuple(map(tuple, rr))))
    h0 = (hm[0] - _apply(strain, rm)[0], hm[1] - _apply(strain, rm)[1])
    return strain, h0


def strain_norm(strain):
    """Frobenius norm, the single number used for 'how strained'."""
    return sum(x * x for row in strain for x in row) ** 0.5


def resolve_strain(state, strain="auto"):
    """'auto': exact value on a periodic cell, zero on an open patch. 'fit': plane fit
    (open patches). A 2 x 2 matrix is used as given."""
    if strain == "auto":
        return ZERO_STRAIN if state.periods is None else strain_from_periods(state.periods)
    if strain == "fit":
        return fitted_strain(state)[0]
    if strain is None:
        return ZERO_STRAIN
    return tuple(tuple(float(x) for x in row) for row in strain)


# ---------------------------------------------------------------------- the map T and h~
def perp_map(strain):
    """The five columns T e_a = e_perp_a - E e_par_a."""
    return tuple((E_PERP[a][0] - _apply(strain, E_PAR[a])[0],
                  E_PERP[a][1] - _apply(strain, E_PAR[a])[1]) for a in range(5))


def perp_coordinates(state, strain="auto"):
    """{vertex: h~} for every stored vertex. One value per vertex on a periodic cell."""
    columns = perp_map(resolve_strain(state, strain))
    return {v: project(v, columns) for v in state.slot_vert}


def perp_width(state, strain="auto"):
    """W2 = (1/N) sum |h~ - mean|^2 and the mean itself.

    Returns {"W2", "mean", "n", "W2_by_index"}. ``mean`` is the q = 0 phason coordinate: its
    change between two states of one run is the drift of the tiling in perpendicular space.
    W2 grows with the size of a disordered tiling (as ln N / (2 pi K), Eq. 2.30), so compare
    it between patches of equal size only.
    """
    coords = perp_coordinates(state, strain)
    n = len(coords)
    mx = sum(c[0] for c in coords.values()) / n
    my = sum(c[1] for c in coords.values()) / n
    total = 0.0
    by_index = {}
    for v, (x, y) in coords.items():
        d2 = (x - mx) ** 2 + (y - my) ** 2
        total += d2
        entry = by_index.setdefault(state.index(v), [0, 0.0])
        entry[0] += 1
        entry[1] += d2
    return {"W2": total / n, "mean": (mx, my), "n": n,
            "W2_by_index": {k: s / c for k, (c, s) in sorted(by_index.items())}}


# ---------------------------------------------------------------------- strain field
def _tile_centre(state, serial):
    base, i, j = state.face(serial)
    x, y = project(base, E_PAR)
    return (x + 0.5 * (E_PAR[i][0] + E_PAR[j][0]), y + 0.5 * (E_PAR[i][1] + E_PAR[j][1]))


def local_strain(state, centres, radius, min_cover=0.5):
    """Coarse-grained strain at each centre: area-weighted mean tile gradient over the present
    tiles whose centre lies within ``radius`` (nearest periodic image on a cell).

    Returns a list of (centre, E or None, cover), cover = tile area found / (pi radius^2).
    Next to a pore or the rim fewer tiles are found. The mean runs over the tiles that are
    there and no value is invented for the hole; where less than ``min_cover`` of the disc is
    tiled the strain is reported as None. (This answers the plan's question for M2; it is a
    definition of this project, not one taken from a paper; so is the limit of one half.)
    On a periodic cell the exact uniform strain is subtracted, so the field is the deviation
    from the cell's own strain and its average over the cell is zero. One image per tile is
    used there, so a radius above half the shortest cell side is refused (ValueError).
    """
    tiles = [(t, _tile_centre(state, t)) for t in range(len(state.tile_base)) if state.tile_present[t]]
    wrap = None
    offset = ZERO_STRAIN
    if state.periods is not None:
        r = cell_matrix(state.periods)
        wrap = (r, _inverse(r))
        offset = strain_from_periods(state.periods)
        shortest = min((r[0][k] ** 2 + r[1][k] ** 2) ** 0.5 for k in range(2))
        if radius > 0.5 * shortest:
            raise ValueError(
                f"radius {radius:.3f} is above half the shortest cell side ({shortest:.3f}): "
                "one image per tile is used, so a wider disc would miss tiles.")
    out = []
    disc = pi * radius * radius
    for centre in centres:
        chosen = []
        for serial, (x, y) in tiles:
            dx, dy = x - centre[0], y - centre[1]
            if wrap:
                s, t = _apply(wrap[1], (dx, dy))
                dx, dy = _apply(wrap[0], (s - round(s), t - round(t)))
            if dx * dx + dy * dy <= radius * radius:
                chosen.append(serial)
        strain, area = mean_tile_strain(state, chosen)
        cover = area / disc
        if strain is None or cover < min_cover:
            out.append((centre, None, cover))
        else:
            out.append((centre, tuple(tuple(strain[a][b] - offset[a][b] for b in range(2))
                                      for a in range(2)), cover))
    return out


def strain_field(state, radius, spacing=None, min_cover=0.5):
    """``local_strain`` on a regular grid: over the bounding box of an open patch, or over
    the cell (in fractional coordinates of the periods) when periodic."""
    spacing = radius if spacing is None else spacing
    if state.periods is not None:
        r = cell_matrix(state.periods)
        nu = max(1, round((r[0][0] ** 2 + r[1][0] ** 2) ** 0.5 / spacing))
        nv = max(1, round((r[0][1] ** 2 + r[1][1] ** 2) ** 0.5 / spacing))
        centres = [_apply(r, ((a + 0.5) / nu, (b + 0.5) / nv)) for a in range(nu) for b in range(nv)]
    else:
        pts = [project(v, E_PAR) for v in state.slot_vert]
        x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts)
        y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts)
        nx, ny = max(1, round((x1 - x0) / spacing)), max(1, round((y1 - y0) / spacing))
        centres = [(x0 + (a + 0.5) * (x1 - x0) / nx, y0 + (b + 0.5) * (y1 - y0) / ny)
                   for a in range(nx) for b in range(ny)]
    return local_strain(state, centres, radius, min_cover)


# ---------------------------------------------------------------------- windows
def _hull(points):
    pts = sorted(set((round(x, 12), round(y, 12)) for x, y in points))

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 1e-12:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 1e-12:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]            # counter-clockwise


def window_polygons(columns):
    """{k: corners} of the four windows: hull of the sums of k different columns of T."""
    return {k: _hull([(sum(columns[a][0] for a in c), sum(columns[a][1] for a in c))
                      for c in combinations(range(5), k)]) for k in range(1, 5)}


def _half_planes(polygon):
    """[(nx, ny, c)] with unit outward normals: inside means nx*x + ny*y <= c for all."""
    out = []
    for k in range(len(polygon)):
        (ax, ay), (bx, by) = polygon[k], polygon[(k + 1) % len(polygon)]
        nx, ny = by - ay, ax - bx
        length = (nx * nx + ny * ny) ** 0.5
        nx, ny = nx / length, ny / length
        out.append((nx, ny, nx * ax + ny * ay))
    return out


def polygon_area_and_moment(polygon):
    """(area, centroid, mean of |x - centroid|^2 over the area) of a convex polygon."""
    area = cx = cy = 0.0
    for k in range(len(polygon)):
        (ax, ay), (bx, by) = polygon[k], polygon[(k + 1) % len(polygon)]
        w = ax * by - bx * ay
        area += w
        cx += (ax + bx) * w
        cy += (ay + by) * w
    area /= 2
    cx, cy = cx / (6 * area), cy / (6 * area)
    second = 0.0
    for k in range(len(polygon)):
        ax, ay = polygon[k][0] - cx, polygon[k][1] - cy
        bx, by = polygon[(k + 1) % len(polygon)][0] - cx, polygon[(k + 1) % len(polygon)][1] - cy
        w = ax * by - bx * ay
        second += w * (ax * ax + ax * bx + bx * bx + ay * ay + ay * by + by * by) / 12
    return area, (cx, cy), second / area


def ideal_width(strain=ZERO_STRAIN):
    """W2 of an ideal tiling whose vertices fill the four windows uniformly.

    Zero strain: (2 + cos 72)/6 * (1 + tau^4)/(1 + tau^2), the area-weighted mean over pentagons
    of circumradius 1 and tau, = 0.8354 (computed here from the polygons, no reference file).
    A finite patch or cell samples the windows with N points, so it differs at order 1/N.
    """
    polygons = window_polygons(perp_map(strain))
    total = weight = 0.0
    for polygon in polygons.values():
        area, centroid, second = polygon_area_and_moment(polygon)
        total += area * (second + centroid[0] ** 2 + centroid[1] ** 2)
        weight += area
    return total / weight


def stored_phase(state, columns):
    """Window phase from the grid shifts stored with the state, or None when there are none.

    Periodic cells of ``make_approximant`` (labels by ceil, shifts gamma adding to zero):
    phase = -T gamma. Legacy files of the project's generator (labels by floor, offsets in
    the file's metadata): phase = +T gamma, as found in the review of M1 (all 4,582 vertices
    of the reference inside; 629 outside without it).
    """
    meta = state.metadata or {}
    if "shifts" in meta:
        gamma = [float(Fraction(x)) for x in meta["shifts"]]
        x, y = project(gamma, columns)
        return (-x, -y)
    legacy = meta.get("legacy_metadata") or {}
    offsets = legacy.get("offsets")
    if isinstance(offsets, list) and len(offsets) == 5:
        return project(offsets, columns)
    return None


def _excess(coords, index_of, planes, origin):
    """For each vertex: the largest of n.(w - origin) - c over the edges of its window
    (positive = outside by that distance). Vertices whose index has no window get None."""
    out = {}
    ox, oy = origin
    for v, (x, y) in coords.items():
        edges = planes.get(index_of(v))
        if edges is None:
            out[v] = None
            continue
        x0, y0 = x - ox, y - oy
        out[v] = max(nx * x0 + ny * y0 - c for nx, ny, c in edges)
    return out


def _minimax_origin(coords, index_of, planes):
    """Window position that makes the worst vertex stick out least (exact, small linear
    programme: minimise t subject to n.(w - o) - c <= t for every vertex and window edge).

    Only the extreme vertex of each window edge matters, so there are at most 20 constraints
    in the three unknowns (o_x, o_y, t); the optimum lies where three of them are tight.
    Returns (origin, t). t < 0 exactly when some window position holds every vertex strictly.

    The best t is unique, the position need not be: when the tight constraints leave a segment
    or a polygon of equally good positions, the mean of its corners is taken. That choice
    depends on the set of positions alone, so it moves with the tiling under a shift, a
    rotation or a mirror, and the counts made with it are functions of the state (until 22
    December 2026 the corner met first was taken, and ``outside`` depended on the order in
    which the vertices are stored; acceptance gate G16). A unique position is returned
    exactly as before.
    """
    support = {}
    for v, (x, y) in coords.items():
        edges = planes.get(index_of(v))
        if edges is None:
            continue
        for e, (nx, ny, c) in enumerate(edges):
            key = (index_of(v), e)
            value = nx * x + ny * y - c
            if key not in support or value > support[key][2]:
                support[key] = (nx, ny, value)
    cons = list(support.values())           # n.o + t >= m
    best, corners = None, []
    for a, b, c in combinations(range(len(cons)), 3):
        rows = (cons[a], cons[b], cons[c])
        # solve n_k.o + t = m_k for k = 1, 2, 3 (Cramer)
        m = [[r[0], r[1], 1.0] for r in rows]
        rhs = [r[2] for r in rows]
        det = (m[0][0] * (m[1][1] - m[2][1]) - m[0][1] * (m[1][0] - m[2][0])
               + (m[1][0] * m[2][1] - m[1][1] * m[2][0]))
        if abs(det) < 1e-12:
            continue

        def solve(col):
            mm = [row[:] for row in m]
            for k in range(3):
                mm[k][col] = rhs[k]
            return (mm[0][0] * (mm[1][1] * mm[2][2] - mm[1][2] * mm[2][1])
                    - mm[0][1] * (mm[1][0] * mm[2][2] - mm[1][2] * mm[2][0])
                    + mm[0][2] * (mm[1][0] * mm[2][1] - mm[1][1] * mm[2][0])) / det

        ox, oy, t = solve(0), solve(1), solve(2)
        if best is not None and t >= best[1] + EPS:
            continue
        if all(nx * ox + ny * oy + t >= value - EPS for nx, ny, value in cons):
            corners.append((ox, oy, t))
            if best is None or t < best[1]:
                best = ((ox, oy), t)
    if best is None:
        raise ValueError("No vertex has an index with a window (1..4).")
    distinct = []
    for ox, oy, t in corners:
        if t < best[1] + EPS and all(abs(ox - x) + abs(oy - y) > 1e-7 for x, y in distinct):
            distinct.append((ox, oy))
    if len(distinct) > 1:
        distinct.sort()          # so the rounding of the sums does not depend on the order found
        return (sum(x for x, _ in distinct) / len(distinct), sum(y for _, y in distinct) / len(distinct)), best[1]
    return best


def window_report(state, placement="minimax"):
    """How the vertices sit in the ideal windows.

    placement:
      "stored"   the window stands where the stored grid shifts put it. For a state that has
                 not shifted as a whole: fixed outlines, or a cell as generated.
      "mean"     the window is centred on the mean of h~ over all vertices. (On a strained
                 cell the four window centroids differ, but W_k and W_(5-k) are point mirrors
                 of equal area, so the area-weighted mean is still the common origin.) Unchanged by a shift of the tiling.
                 A finite ideal tiling samples its windows unevenly, so a few vertices near a
                 window edge can count as outside even in a ground state.
      (x, y)     the window centre is put at this point of the h~ plane.
      "minimax"  the window is put where the worst vertex sticks out least. Unchanged by a
                 shift, and exact. ``excess`` < 0: one window position holds every vertex
                 strictly inside, so the state is the tiling of a regular grid (an ideal
                 cut). ``excess`` = 0: vertices sit on the window edge on opposite sides, the
                 mark of a singular grid, which also resolves into tilings that no grid gives
                 (on the 29-tile cell 24 of the 32 lowest tilings are strictly inside, 4 are
                 on the edge, and so are 1,284 tilings of higher energy; exit test, part 4).
                 It is not the position with the fewest vertices outside: in a disordered
                 state "mean" usually leaves fewer.

    Returns {"placement", "origin", "outside", "on_edge", "fraction", "no_window", "excess",
    "excess_by_vertex"}: ``outside`` counts vertices beyond their window by more than 1e-9,
    ``on_edge`` those within 1e-9 of its edge, ``no_window`` vertices whose index is not 1..4
    (counted as outside too), ``excess`` the largest distance by which a vertex sticks out
    (negative = margin inside).

    Note (10 December 2026): under "minimax" only ``excess`` is a sound gauge, as the yes/no
    test of one window holding every vertex. Its ``outside`` count is not local: one vertex
    that cannot be fitted drags the window so that hundreds of good vertices are split (one
    flip at a pore wall of the 4,406-tile reference: 680 outside under minimax, 1 under
    "mean" or "stored"). To count misplaced vertices use "mean", or "stored" on a fixed
    outline; those counts can read a few on a state that is ideal but sits in a shifted
    window (8 on a 24-tile rearrangement of the reference that minimax passes).
    """
    columns = perp_map(resolve_strain(state, "auto"))
    coords = {v: project(v, columns) for v in state.slot_vert}
    planes = {k: _half_planes(p) for k, p in window_polygons(columns).items()}
    if placement == "stored":
        phase = stored_phase(state, columns)
        if phase is None:
            raise ValueError("This state carries no grid shifts; use placement='minimax' or 'mean'.")
        origin = (-phase[0], -phase[1])
    elif placement == "mean":
        n = len(coords)
        origin = (sum(c[0] for c in coords.values()) / n, sum(c[1] for c in coords.values()) / n)
    elif placement == "minimax":
        origin, _ = _minimax_origin(coords, state.index, planes)
    elif isinstance(placement, (tuple, list)) and len(placement) == 2:
        origin = (float(placement[0]), float(placement[1]))
        placement = "given"
    else:
        raise ValueError(f"Unknown placement {placement!r}.")
    excess = _excess(coords, state.index, planes, origin)
    no_window = sum(1 for e in excess.values() if e is None)
    outside = no_window + sum(1 for e in excess.values() if e is not None and e > EPS)
    worst = max((e for e in excess.values() if e is not None), default=None)
    on_edge = sum(1 for e in excess.values() if e is not None and abs(e) <= EPS)
    return {"placement": placement, "origin": origin, "outside": outside, "on_edge": on_edge,
            "fraction": outside / len(coords), "no_window": no_window, "excess": worst,
            "excess_by_vertex": excess}
