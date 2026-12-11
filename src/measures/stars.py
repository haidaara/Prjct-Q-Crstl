"""Vertex stars named by the full ring of tiles round the vertex.

The census of M1 names a vertex by two numbers (edges, double arrows). Different rings can
share them, and scrambled stars were still counted as J and S3 in the review of M1. Here a
closed vertex is named by its whole ring, taken in order:

    ring = cyclic sequence of (angle, role), one entry per tile,
           angle = the tile's corner angle at the vertex in units of 36 degrees (1, 2, 3, 4),
           role  = which corner of the decorated tile the vertex is:
                   'A' apex (the double arrows meet here), 'O' the opposite corner,
                   'S' one of the two side corners, 'X' tile without decoration.

Two rings are the same star when they agree after a rotation or a mirror image. The plain ring
(angles only) is the star of undecorated tiles.

``PENROSE_RINGS`` is the atlas of the eight stars of the Penrose tiling. It was produced by
running ``ring_census`` on the 4,406-tile reference (scripts/m2/exit_test.py prints it) and
the tests check that the reference contains these eight and no other, with the names and
frequencies of de Bruijn 1981 Fig. 7 / Steurer and Deloudi Fig. 1.7.
"""

from collections import Counter

from ..lattice.checks import corner_angle, is_closed
from .violations import tile_bit


def _ray_unit(family, sign):
    """Direction of the edge sign*e_family in units of 36 degrees, counter-clockwise in the
    core's picture (e_a at -72a degrees). A mirror convention would reverse every ring, and
    rings are compared up to mirror images anyway."""
    return (-2 * family + (0 if sign > 0 else 5)) % 10


def _canonical(seq):
    seq = list(seq)
    n = len(seq)
    best = None
    for s in (seq, seq[::-1]):
        for k in range(n):
            cand = tuple(s[k:] + s[:k])
            if best is None or cand < best:
                best = cand
    return best


def ring(state, vertex, source="index", decorated=True):
    """Canonical ring of a closed vertex (any periodic image), or None when it is open."""
    vertex = state.canonical(vertex)
    if not is_closed(state, vertex):
        return None
    entries = []
    for serial in state.vert_tiles[vertex]:
        k = state.tile_corners[serial].index(vertex)
        i, j = state.tile_i[serial], state.tile_j[serial]
        si, sj = 1 - 2 * (k & 1), 1 - (k & 2)
        angle = corner_angle(i, j, si, sj)
        di, dj = _ray_unit(i, si), _ray_unit(j, sj)
        start = di if (dj - di) % 10 == angle else dj
        if not decorated:
            entries.append((start, angle))
            continue
        bit = tile_bit(state, serial, source)
        if bit is None:
            role = "X"
        elif k in (1, 2):
            role = "S"
        else:
            role = "A" if (k == 0) == (bit == 0) else "O"
        entries.append((start, (angle, role)))
    entries.sort(key=lambda e: e[0])
    return _canonical(e[1] for e in entries)


# The eight Penrose stars (see the module text for where this table comes from).
PENROSE_RINGS = {
    ((3, "S"), (3, "S"), (4, "O")): "D",
    ((1, "S"), (2, "O"), (1, "S"), (3, "S"), (3, "S")): "J",
    ((2, "A"), (4, "A"), (4, "A")): "Q",
    ((2, "A"), (2, "A"), (2, "A"), (4, "A")): "K",
    ((2, "A"), (2, "A"), (2, "A"), (2, "A"), (2, "A")): "S",
    ((1, "S"), (1, "S"), (2, "O"), (1, "S"), (1, "S"), (2, "O"), (2, "O")): "S3",
    ((1, "S"), (1, "S"), (2, "O"), (2, "O"), (2, "O"), (2, "O")): "S4",
    ((2, "O"), (2, "O"), (2, "O"), (2, "O"), (2, "O")): "S5",
}


def ring_census(state, source="index"):
    """Closed vertices by ring. Returns {"names": Counter, "foreign": Counter of rings not in
    the atlas, "closed": n, "open": n, "foreign_fraction": share of closed vertices}."""
    names, foreign = Counter(), Counter()
    closed = open_ = 0
    for vertex in state.slot_vert:
        r = ring(state, vertex, source)
        if r is None:
            open_ += 1
            continue
        closed += 1
        name = PENROSE_RINGS.get(r)
        if name is None:
            foreign[r] += 1
        else:
            names[name] += 1
    return {"names": names, "foreign": foreign, "closed": closed, "open": open_,
            "foreign_fraction": (sum(foreign.values()) / closed) if closed else 0.0}
