"""M4: every four-level tiling of a small system, listed WITHOUT flips.

A listing that follows flips from one tiling finds only the group that flips connect. This
census does not use flips, the flip rules or the energy: it fills the plane round each vertex
with rhombi, one 36-degree sector after another, and backtracks. Comparing its list with the
flip listing answers the question "do flips reach every state?" for the system at hand.

Two cases, one search:

* ``torus_census(p, q)``: the periodic cell of Tang and Jaric with periods from (P, Q). Method
  and first version: the Independent review of M2 (10 December 2026,
  /mnt/project-files/independent-review/m2/census_without_flips.py), which found 20 and 13,888
  states on the cells of 11 and 29 tiles. Adapted here to take the cell as an argument.
* ``region_census(state)``: new in M4. A region with a fixed outline: the tiles of ``state``
  that are present and not pinned. Pores and pinned tiles are simply not part of the region,
  so the region may have holes. Every tiling of the same region by rhombi with vertex index
  1 to 4 is listed.

Why the region census is complete and lists nothing wrong.
- Round every vertex there are ten sectors of 36 degrees. On the rim of the region the sectors
  outside it are marked as taken before the search starts.
- A step takes the vertex with the most sectors taken that is not full, the first empty
  sector d whose neighbour d-1 is taken, and tries the four rhombi (width 1 to 4 sectors)
  that have an edge along direction d and cover sector d. In any tiling exactly one of them is
  there, so every tiling is found once.
- A candidate is dropped if it covers a sector that is taken, reuses a face, has a base index
  other than 1 or 2 (corner indices must stay within 1..4), puts a new vertex outside the
  region, or exceeds the number of thick or of thin tiles of the region.
- A list of tiles is accepted when every vertex is full and the numbers of thick and thin
  tiles equal those of the region. Then the tiles cover the region exactly once: they fit
  edge to edge round every vertex, their rim is the rim of the region, and their total area
  equals the area of the region (the two tile areas, sin 72 and sin 36, have an irrational
  ratio, so equal area means equal numbers of each shape).
- Two lattice points with the same position in the plane differ by a multiple of (1,1,1,1,1),
  so by a multiple of 5 in index; with all indices in 1..4 a position is one lattice point.

Run:  python scripts/m4/census.py            (cells of 11 and 29 tiles, and the test patches)
"""
import sys
import time
from math import cos, pi, sin
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

FULL = (1 << 10) - 1


def direction(family, sign):
    """Direction of sign * e_family in units of 36 degrees; e_a lies at -72a degrees."""
    return (-2 * family + (0 if sign > 0 else 5)) % 10


DIR = {direction(f, s): (f, s) for f in range(5) for s in (1, -1)}


def corners_with_sectors(base, i, j):
    """[(corner, sector mask)] for the four corners of the face (base, i, j)."""
    out = []
    for si, sj in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
        c = list(base)
        if si < 0:
            c[i] += 1
        if sj < 0:
            c[j] += 1
        d1, d2 = direction(i, si), direction(j, sj)
        w = (d2 - d1) % 10
        start, width = (d1, w) if w <= 4 else (d2, 10 - w)
        mask = 0
        for k in range(width):
            mask |= 1 << ((start + k) % 10)
        out.append((tuple(c), mask))
    return out


def _thick(i, j):
    return (j - i) % 5 in (1, 4)


def _search(cover, reduce, n_total, cap, cap_key, base_ok, vertex_ok, first_options=None):
    """Backtracking fill. ``cover``: {vertex: mask of taken sectors} to start from.
    ``cap``: {cap_key(i, j): highest number of tiles}. Returns a list of frozensets of faces."""
    faces = set()
    count = dict.fromkeys(cap, 0)
    found = []
    nodes = [0]

    def rec():
        nodes[0] += 1
        best = None
        for v, m in cover.items():
            if m != FULL:
                c = m.bit_count()
                if best is None or c > best[0]:
                    best = (c, v)
        if best is None:
            if len(faces) == n_total:
                found.append(frozenset(faces))
            return
        if len(faces) == n_total:
            return
        v, m = best[1], cover[best[1]]
        if m == 0:
            options = first_options
        else:
            d = next(d for d in range(10) if not (m >> d) & 1 and (m >> ((d - 1) % 10)) & 1)
            options = [(d, w) for w in range(1, 5)]
        for d, w in options:
            fa, sa = DIR[d]
            fb, sb = DIR[(d + w) % 10]
            if fb == fa:
                continue
            i, j = min(fa, fb), max(fa, fb)
            kind = cap_key(i, j)
            if count[kind] >= cap[kind]:
                continue
            base = list(v)
            if sa < 0:
                base[fa] -= 1
            if sb < 0:
                base[fb] -= 1
            if not base_ok(base):
                continue
            base = reduce(tuple(base))
            key = (base, i, j)
            if key in faces:
                continue
            merged, ok = {}, True
            for c, mk in corners_with_sectors(base, i, j):
                c = reduce(c)
                if merged.get(c, 0) & mk:
                    ok = False
                    break
                merged[c] = merged.get(c, 0) | mk
            if not ok or any(cover.get(c, 0) & mk for c, mk in merged.items()):
                continue
            new = [c for c in merged if c not in cover]
            if not all(vertex_ok(c) for c in new):
                continue
            for c, mk in merged.items():
                cover[c] = cover.get(c, 0) | mk
            faces.add(key)
            count[kind] += 1
            rec()
            count[kind] -= 1
            faces.discard(key)
            for c, mk in merged.items():
                cover[c] ^= mk
            for c in new:
                del cover[c]

    rec()
    return found, nodes[0]


# ---------------------------------------------------------------------------- periodic cell
def torus_census(p, q):
    """Set of shift-class keys (src/lattice/shift.py) of every four-level tiling of the (P, Q)
    cell, and the number of rooted tilings found. No flips are used."""
    from src.lattice.approximant import period_vectors
    from src.lattice.shift import shift_class_key
    from src.lattice.state import PeriodReducer, TilingState

    u, v = period_vectors(p, q)
    reduce = PeriodReducer(u, v)
    types = {(a, b): abs(u[a] * v[b] - u[b] * v[a]) for a in range(5) for b in range(a + 1, 5)}
    n_total = sum(types.values())
    first = [((-o) % 10, w) for o in range(4) for w in range(o + 1, 5)]
    keys, rooted = set(), 0
    for k0 in (1, 2, 3, 4):
        start = reduce((k0, 0, 0, 0, 0))
        found, _ = _search({start: 0}, reduce, n_total, types, lambda i, j: (i, j),
                           lambda base: 1 <= sum(base) <= 2, lambda c: True, first)
        rooted += len(found)
        for faces in found:
            state = TilingState(sorted(faces), periods=(u, v), index_offset=0, four_level=True)
            if state.n_vertices != n_total:
                raise AssertionError("A census tiling does not have one vertex per tile.")
            keys.add(shift_class_key(state))
    return keys, rooted


# ---------------------------------------------------------------------------- fixed outline
E_PAR = tuple((cos(2 * pi * a / 5), -sin(2 * pi * a / 5)) for a in range(5))


def _project(n):
    return (sum(n[a] * E_PAR[a][0] for a in range(5)), sum(n[a] * E_PAR[a][1] for a in range(5)))


def region_census(state):
    """Every four-level tiling of the region made of the free tiles of ``state`` (present and
    not pinned). Returns (set of keys, nodes searched); a key is the sorted tuple of ALL
    present faces (the free ones found, plus the pinned ones as they stand), the same name
    as ``src.lattice.shift.state_key`` gives."""
    if state.periods is not None:
        raise ValueError("region_census is for a fixed outline; use torus_census for a cell.")
    offset = state.index_offset
    free = [t for t in range(len(state.tile_base)) if state.tile_present[t] and not state.tile_pinned[t]]
    fixed = [state.face(t) for t in range(len(state.tile_base))
             if state.tile_present[t] and state.tile_pinned[t]]
    required = {}
    polygons = []
    cap = {True: 0, False: 0}
    for t in free:
        base, i, j = state.face(t)
        cap[_thick(i, j)] += 1
        ring = []
        for c, mask in corners_with_sectors(base, i, j):
            required[c] = required.get(c, 0) | mask
            ring.append(_project(c))
        # corners come as (0,0), (1,0), (0,1), (1,1): put them in cyclic order
        polygons.append((ring[0], ring[1], ring[3], ring[2]))
    cover = {v: FULL ^ m for v, m in required.items() if m != FULL}
    if not cover:
        raise ValueError("The region has no rim.")
    inside_cache = {}

    def inside(c):
        hit = inside_cache.get(c)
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
            inside_cache[c] = hit
        return hit

    found, nodes = _search(cover, lambda n: n, len(free), cap, _thick,
                           lambda base: 1 <= sum(base) + offset <= 2, inside)
    keys = {tuple(sorted(list(faces) + fixed)) for faces in found}
    return keys, nodes


def main():
    from src.energy.matching_rules import MatchingRuleEnergy
    from src.lattice.approximant import make_approximant
    from src.sampler.exact import list_states

    energy = MatchingRuleEnergy.four_level()
    for p, q in ((1, 1), (2, 1)):
        t0 = time.time()
        keys, rooted = torus_census(p, q)
        listing = list_states(make_approximant(p, q), energy)
        print(f"cell ({p},{q}): census without flips {len(keys)} states ({rooted} rooted tilings), "
              f"flip listing {len(listing)} states, same set: {keys == set(listing.keys)}  "
              f"({time.time() - t0:.0f} s)", flush=True)


if __name__ == "__main__":
    main()
