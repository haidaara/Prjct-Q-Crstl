"""M7: every rhombus tiling of a small ring (a patch with a hole), listed by computer.

The plan asks that small rings of tiles around a hole be classified by listing every tiling,
so that what flips can and cannot reach is known exactly on small cases (Kenyon 1993: flips
join all tilings of a region without holes, and can fail to do so with a hole, his Fig. 8).

For each ring the listing uses no flips and no vertex labels: a vertex is a place in the
plane (a lattice point modulo (1,1,1,1,1)), and the search of scripts/m4/census.py fills the
region sector by sector. So it also finds tilings that are not four-level, and tilings whose
lift winds differently round the hole. Then, for every tiling found:

* lift: labels are carried from the outer rim through the tiles. The labels of the hole's
  wall then differ from those of the tiling the ring was cut from by h * (1,1,1,1,1); h is
  the *height* of the hole (the only freedom a hole has: two lattice points over the same
  place differ by a multiple of (1,1,1,1,1));
* ribbons: the pairs of open rungs each ribbon joins, and its crossings;
* flips: which other listed tilings one flip leads to; groups joined by flips.

Reported per ring: tilings, heights, flip groups, whether the ribbon data separate the
groups, and the same for the four-level tilings (index 1..4 everywhere; these need h = 0).

Run:  python scripts/m7/rings.py      (log: docs/m7/logs/rings.log)
"""
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

from scripts.m4.census import FULL, _project, _search, _thick, corners_with_sectors  # noqa: E402
from src.lattice import obstacles as O  # noqa: E402
from src.lattice.approximant import make_approximant  # noqa: E402
from src.lattice.state import FlipStatus, TilingState  # noqa: E402
from src.measures import ribbons as R  # noqa: E402

ONES = (1, 1, 1, 1, 1)


def place(n):
    """Name of the place of a lattice point: the point moved along (1,1,1,1,1) until its last
    coordinate is zero."""
    return tuple(x - n[4] for x in n)


def unrestricted_census(faces, limit=2_000_000):
    """Every tiling of the region covered by ``faces`` (a list of lattice faces) by rhombi,
    edge to edge, whatever the vertex indices. Returns (list of frozensets of placed faces,
    nodes). A placed face is (place of the base, i, j)."""
    required, polygons, cap = {}, [], {True: 0, False: 0}
    for base, i, j in faces:
        cap[_thick(i, j)] += 1
        ring = []
        for c, mask in corners_with_sectors(base, i, j):
            c = place(c)
            required[c] = required.get(c, 0) | mask
            ring.append(_project(c))
        polygons.append((ring[0], ring[1], ring[3], ring[2]))
    cover = {v: FULL ^ m for v, m in required.items() if m != FULL}
    cache = {}

    def inside(c):
        hit = cache.get(c)
        if hit is None:
            x, y = _project(c)
            hit = False
            for poly in polygons:
                sign = 0
                for k in range(4):
                    (x1, y1), (x2, y2) = poly[k], poly[(k + 1) % 4]
                    cross = (x2 - x1) * (y - y1) - (y2 - y1) * (x - x1)
                    if abs(cross) < 1e-9:
                        continue
                    s = 1 if cross > 0 else -1
                    if sign == 0:
                        sign = s
                    elif s != sign:
                        break
                else:
                    hit = True
                    break
            cache[c] = hit
        return hit

    found, nodes = _search(cover, place, len(faces), cap, _thick, lambda base: True, inside)
    return found, nodes


def lift(placed, anchor):
    """Lattice faces of a placed tiling, labels carried from ``anchor`` = {place: label} of
    one vertex. Raises if the labels do not close (a winding round the hole)."""
    label = dict(anchor)
    todo = list(placed)
    out = []
    while todo:
        rest = []
        for base, i, j in todo:
            corners = []
            for di in (0, 1):
                for dj in (0, 1):
                    c = list(base)
                    c[i] += di
                    c[j] += dj
                    corners.append(tuple(c))
            known = next((c for c in corners if place(c) in label), None)
            if known is None:
                rest.append((base, i, j))
                continue
            shift = tuple(a - b for a, b in zip(label[place(known)], known))
            for c in corners:
                value = tuple(a + b for a, b in zip(c, shift))
                if label.setdefault(place(c), value) != value:
                    raise ValueError("The labels do not close round the hole.")
            out.append((tuple(a + b for a, b in zip(base, shift)), i, j))
        if len(rest) == len(todo):
            raise ValueError("The tiling is not in one piece.")
        todo = rest
    return out, label


def classify(name, ring_state, wall_vertex, rim_vertex, log):
    """List and classify the tilings of the ring made of the present tiles of ``ring_state``."""
    faces, _ = R.faces_of(ring_state)
    t0 = time.time()
    found, nodes = unrestricted_census(faces)
    return classify_found(name, found, nodes, wall_vertex, rim_vertex, ring_state.index_offset,
                          len(faces), time.time() - t0, log)


def classify_found(name, found, nodes, wall_vertex, rim_vertex, offset, n_faces, seconds, log):
    """``offset``: index offset of the tiling the ring was cut from, or None for a ring drawn
    by hand; a tiling then counts as four-level when its indices span at most four values."""
    faces = [None] * n_faces
    t0 = time.time() - seconds
    index = {key: k for k, key in enumerate(found)}
    heights, four, invariants, states = [], [], [], []
    for placed in found:
        lifted, label = lift(sorted(placed), {place(rim_vertex): rim_vertex})
        diff = tuple(a - b for a, b in zip(label[place(wall_vertex)], wall_vertex))
        if len(set(diff)) != 1:
            raise AssertionError("The wall labels moved by something else than a multiple of (1,..,1).")
        heights.append(diff[0])
        sums = [sum(v) for v in label.values()]
        if offset is None:
            ok = max(sums) - min(sums) <= 3
        else:
            ok = diff[0] == 0 and min(sums) + offset >= 1 and max(sums) + offset <= 4
        four.append(ok)
        table = R.ribbons(sorted(placed), decorate=False, reduce=place)
        invariants.append(tuple(R.invariants(table)))
        states.append(lifted)
    # flips between listed tilings
    parent = list(range(len(found)))
    parent4 = list(range(len(found)))

    def find(p, x):
        while p[x] != x:
            p[x] = p[p[x]]
            x = p[x]
        return x

    flips = 0
    for k, lifted in enumerate(states):
        state = TilingState(lifted, index_offset=offset or 0)
        for v in list(state.slot_vert):
            status, new = state.flip(v)
            if status is not FlipStatus.DONE:
                continue
            key = frozenset((place(state.tile_base[t]), state.tile_i[t], state.tile_j[t])
                            for t in range(len(lifted)))
            other = index.get(key)
            if other is None:
                raise AssertionError("A flip leads to a tiling the listing does not have.")
            flips += 1
            parent[find(parent, k)] = find(parent, other)
            if four[k] and four[other]:
                parent4[find(parent4, k)] = find(parent4, other)
            state.flip(new)
    groups = {}
    for k in range(len(found)):
        groups.setdefault(find(parent, k), []).append(k)
    groups4 = {}
    for k in range(len(found)):
        if four[k]:
            groups4.setdefault(find(parent4, k), []).append(k)
    # do the ribbon data name the groups?
    by_inv = {}
    for k in range(len(found)):
        by_inv.setdefault((heights[k], invariants[k]), set()).add(find(parent, k))
    same_inside = all(len({(heights[k], invariants[k]) for k in members}) == 1 for members in groups.values())
    separates = all(len(g) == 1 for g in by_inv.values())
    by_height = {}
    for k in range(len(found)):
        by_height.setdefault(heights[k], set()).add(find(parent, k))
    log(f"{name}: {n_faces} tiles; {len(found)} tilings ({nodes} nodes, {time.time() - t0:.1f} s)")
    log(f"   heights of the hole: {dict(sorted(Counter(heights).items()))}")
    log(f"   flip groups: {len(groups)}, sizes {sorted((len(g) for g in groups.values()), reverse=True)[:8]}; "
        f"groups per height {dict((h, len(g)) for h, g in sorted(by_height.items()))}")
    log(f"   height and ribbon data constant inside every group: {same_inside}; "
        f"they tell all groups apart: {separates}")
    log(f"   four-level tilings: {sum(four)}, in {len(groups4)} flip group(s)")
    if offset is None:
        log(f"   four-level tilings by height: "
            f"{dict(sorted(Counter(h for h, ok in zip(heights, four) if ok).items()))}")
    return {"tilings": len(found), "heights": dict(Counter(heights)), "groups": len(groups),
            "constant": same_inside, "separates": separates, "four_level": sum(four),
            "four_level_groups": len(groups4), "flips": flips}


def ring_from_patch(tiles, centre, radius, hole):
    """A ring: the round patch of ``radius`` about ``centre`` (cell fractions) of the ideal
    cell with ``tiles`` tiles, with the tiles inside ``hole`` (a shape) removed.
    Returns (state, a wall vertex, a rim vertex)."""
    from scripts.m5.common import CELLS
    cell = make_approximant(*CELLS[tiles])
    patch = O.round_patch(cell, centre, radius)
    # the hole is placed in the patch's own coordinates: the centre of the patch
    a = O.cell_vectors(cell.periods)
    c = centre[0] * a[0] + centre[1] * a[1]
    centres = O.tile_centres(patch) - c
    if hole[0] == "disc":
        hit = (centres ** 2).sum(axis=1) < hole[1] ** 2
    elif hole[0] == "star":            # all tiles at the vertex nearest the centre
        pos = np.array([np.array(v) @ np.array(O.E_PAR) for v in patch.slot_vert])
        v = patch.slot_vert[int(((pos - c) ** 2).sum(axis=1).argmin())]
        hit = np.zeros(len(centres), dtype=bool)
        hit[list(patch.vert_tiles[v])] = True
    else:
        raise ValueError(hole)
    rim_before = {e for e, t in patch.edge_tiles.items() if len(t) == 1}
    chosen = O.tidy_tiles(patch, [int(t) for t in np.nonzero(hit)[0]])
    for t in chosen:
        patch.remove_tile(t)
    O.check_layout(patch)
    wall = [e for e, t in patch.edge_tiles.items() if len(t) == 1 and e not in rim_before]
    if not wall or not rim_before:
        raise ValueError("No hole or no rim.")
    return patch, wall[0][0], next(iter(rim_before))[0], len(chosen)


def decagon_ring(hole_start=(0, -1, -1, 0, 0)):
    """A ring drawn by hand, not cut from a tiling: the regular decagon of side 2 (start
    vertex at the origin of the lattice) with a regular decagon of side 1 taken out, whose
    start vertex stands at ``hole_start``. The counterpart, in the ten Penrose edge
    directions, of Kenyon's Fig. 8. Returns (cover, inside test, outer vertices, hole vertices)."""
    import math

    from scripts.m4.census import DIR

    def walk(start, side):
        points, p = [tuple(start)], list(start)
        for d in range(10):
            family, sign = DIR[d]
            for _ in range(side):
                p[family] += sign
                points.append(tuple(p))
        if points[-1] != points[0]:
            raise AssertionError("The decagon does not close.")
        return points[:-1]

    def contains(poly, x, y, strict):
        for k in range(len(poly)):
            (x1, y1), (x2, y2) = poly[k], poly[(k + 1) % len(poly)]
            c = (x2 - x1) * (y - y1) - (y2 - y1) * (x - x1)
            if (c <= 1e-9) if strict else (c < -1e-9):
                return False
        return True

    outer, hole = walk((0, 0, 0, 0, 0), 2), walk(hole_start, 1)
    po, ph = [_project(p) for p in outer], [_project(p) for p in hole]
    if not all(contains(po, x, y, True) for x, y in ph):
        raise ValueError("The hole is not inside the decagon.")
    cover = {}
    for p in outer + hole:
        x, y = _project(p)
        mask = 0
        for d in range(10):
            angle = math.radians(36 * d + 18)
            px, py = x + 1e-4 * math.cos(angle), y + 1e-4 * math.sin(angle)
            if not (contains(po, px, py, True) and not contains(ph, px, py, False)):
                mask |= 1 << d
        cover[place(p)] = mask

    def inside(c):
        x, y = _project(c)
        return contains(po, x, y, False) and not contains(ph, x, y, True)

    return cover, inside, outer, hole


def classify_decagon(log):
    cover, inside, outer, hole = decagon_ring()
    t0 = time.time()
    found, nodes = _search(dict(cover), place, 30, {True: 15, False: 15}, _thick, lambda b: True, inside)
    return classify_found("ring K: decagon of side 2 with a decagonal hole of side 1 (drawn by hand; "
                          "Kenyon's Fig. 8 in the Penrose directions)", found, nodes, hole[0], outer[0],
                          None, 30, time.time() - t0, log)


RINGS = (
    ("ring A: 199-tile cell, patch radius 3.0 at (0.50, 0.50), hole = star of one vertex", 199, (0.5, 0.5), 3.0, ("star",)),
    ("ring B: 199-tile cell, patch radius 3.3 at (0.20, 0.70), hole = star of one vertex", 199, (0.2, 0.7), 3.3, ("star",)),
    ("ring C: 199-tile cell, patch radius 3.6 at (0.50, 0.50), hole radius 1.3", 199, (0.5, 0.5), 3.6, ("disc", 1.3)),
    ("ring D: 521-tile cell, patch radius 3.6 at (0.30, 0.40), hole radius 1.6", 521, (0.3, 0.4), 3.6, ("disc", 1.6)),
    ("ring E: 521-tile cell, patch radius 4.0 at (0.70, 0.20), hole radius 2.0", 521, (0.7, 0.2), 4.0, ("disc", 2.0)),
)


def main():
    out = ROOT / "docs" / "m7" / "logs" / "rings.log"
    lines = []

    def log(text):
        print(text, flush=True)
        lines.append(text)

    log("M7: every rhombus tiling of five small rings, listed without flips (scripts/m7/rings.py)")
    results = []
    only = sys.argv[1:]
    if not only or "K" in only:
        k = classify_decagon(log)
        log(f"ring K has two heights that flips do not join: {len(k['heights']) == 2 and k['groups'] >= 2}")
    for name, tiles, centre, radius, hole in RINGS:
        if only and name[5] not in only:
            continue
        state, wall_vertex, rim_vertex, removed = ring_from_patch(tiles, centre, radius, hole)
        log(f"-- hole of {removed} tiles")
        results.append(classify(name, state, wall_vertex, rim_vertex, log))
    ok = all(r["constant"] for r in results)
    log(f"height and ribbon data constant inside every flip group, all rings: {ok}")
    log(f"four-level tilings joined by flips in every ring: {all(r['four_level_groups'] == 1 for r in results)}")
    if not only:
        out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return results


if __name__ == "__main__":
    main()
