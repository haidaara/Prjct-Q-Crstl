"""Name of a state that does not change when the whole tiling is shifted (added in M4).

On a periodic cell, flips can carry a tiling into a copy of itself moved by a lattice vector
that is not a period (six flips do it on the 11-tile cell), so the stored positions of a run
never repeat. The energy, the flip rules and every order measure are blind to such a shift.
Two stored states are the same state of the model when one is the other moved by an integer
vector whose five components add to zero: such a shift keeps every vertex index, and with it
the arrows and the energy. A shift that changes the index gives a different state.

``shift_class_key`` returns the same value for all stored forms of one state. Rule: move a
vertex of the lowest index present to (index, 0, 0, 0, 0), reduce every face by the periods and
sort the faces; do this for every vertex of that lowest index and keep the smallest list. The
lowest index present is itself unchanged by a zero-sum shift, so a tiling and its shifted copy
offer the same candidates. (No fixed index value can be the anchor: the 11-tile cell has states
that use only three of the four values.)

The earlier helpers (``scripts/model_choice/small_cells.key_of`` and
``scripts/m3/common.shift_class_key``) try every vertex as anchor. They name the same classes;
this one does a quarter of the work. Pins and stored arrows are not part of the name, so with
a pinned or a missing tile ``state_key`` uses the absolute faces instead.
"""

import math

from .state import TilingState


def shift_class_key(state):
    """Sorted faces of a periodic state in the standard position described above."""
    reduce = state._reduce
    if reduce is None:
        raise ValueError("Only a periodic cell can be shifted as a whole; use state_key.")
    offset = state.index_offset
    lowest = min(sum(v) for v in state.slot_vert)
    faces = list(state.faces)
    best = None
    for vertex in state.slot_vert:
        if sum(vertex) != lowest:
            continue
        d0 = sum(vertex) - vertex[0]
        d1, d2, d3, d4 = -vertex[1], -vertex[2], -vertex[3], -vertex[4]
        moved = sorted((reduce((b[0] + d0, b[1] + d1, b[2] + d2, b[3] + d3, b[4] + d4)), i, j)
                       for b, i, j in faces)
        if best is None or moved < best:
            best = moved
    return (lowest + offset, tuple(best))


def state_key(state):
    """A hashable name of the state: the shift class on a clean periodic cell, otherwise the
    sorted faces of the tiles that are present. A fixed outline cannot be shifted, and a pinned
    or a missing tile fixes the frame of a periodic cell: its tilings that are shifted copies of
    each other are different states (door fix 13, 23 December 2026; before, the listing of the
    pinned 29-tile cell merged them)."""
    if state.periods is not None and all(state.tile_present) and not any(state.tile_pinned):
        return shift_class_key(state)
    return tuple(sorted(state.faces))


def has_finer_lattice(periods):
    """True if the period lattice is a proper part of the integer vectors in its own plane: the
    greatest common divisor of the 2 x 2 minors of the two periods is above 1 (a supercell).
    Only then can a shift that is not a period carry a tiling onto itself."""
    a, b = periods
    return math.gcd(*(a[i] * b[j] - a[j] * b[i] for i in range(5) for j in range(i + 1, 5))) > 1


def self_shifts(state):
    """Number k of whole-tiling shifts, counted modulo the periods, that carry the state onto
    itself (pins and missing tiles included); 1 for a fixed outline. The k = 1 shift is the
    zero shift. More than one is possible only on a supercell (``has_finer_lattice``). A class
    of shift-equivalent states then has 1/k as many stored forms."""
    if state.periods is None or not has_finer_lattice(state.periods):
        return 1
    reduce = state._reduce
    tiles = [(*state.face(t), state.tile_present[t], state.tile_pinned[t]) for t in range(len(state.tile_base))]
    own = {(reduce(tuple(base)), *rest) for base, *rest in tiles}
    lowest = min(sum(v) for v in state.slot_vert)
    anchors = [v for v in state.slot_vert if sum(v) == lowest]
    count = 0
    for anchor in anchors:                 # a shift is fixed by where it sends the first anchor
        d = [x - y for x, y in zip(anchor, anchors[0])]
        count += {(reduce(tuple(x + y for x, y in zip(base, d))), *rest) for base, *rest in tiles} == own
    return count


def state_from_key(key, like):
    """A fresh periodic state with the faces of ``key`` and the periods, offset and index rule
    of ``like``. Serial numbers follow the sorted order of the key; pins are not carried."""
    if like.periods is None:
        raise ValueError("state_from_key is for periodic cells.")
    lowest, faces = key
    new = TilingState(list(faces), periods=like.periods, index_offset=like.index_offset)
    new.index_range = like.index_range
    return new


def half_turn(state):
    """The same tiling turned by 180 degrees in the plane.

    Every lattice point n goes to c - n, with c chosen so that the vertex index k becomes
    5 - k: the four levels 1, 2, 3, 4 are exchanged as 4, 3, 2, 1. Tile shapes, the periods and
    the four-level rule are kept, and the matching-rule energy is unchanged (single arrows sit
    on the edges between index 2 and 3, which go into each other). On a periodic cell the turned
    tiling is another state of the same cell, in general a different one, so the states come in
    pairs of equal energy. A quantity that changes sign under the turn, such as the mean vertex
    index minus 2.5, has the exact average zero at every temperature.

    Serial numbers, pins and pores are carried over tile by tile; stored arrows are dropped.
    """
    total = 5 - 2 * state.index_offset
    faces = []
    for serial in range(len(state.tile_base)):
        base, i, j = state.face(serial)
        top = [-x for x in base]
        top[0] += total
        top[i] -= 1
        top[j] -= 1
        faces.append((tuple(top), i, j))
    new = TilingState(faces, periods=state.periods, index_offset=state.index_offset,
                      present=state.tile_present, pinned=state.tile_pinned)
    new.index_range = state.index_range
    return new


def mean_index(state):
    """Mean vertex index. 2.5 on average for a periodic four-level cell, by the half turn."""
    return (sum(sum(v) for v in state.slot_vert) / len(state.slot_vert)) + state.index_offset


__all__ = ["half_turn", "has_finer_lattice", "mean_index", "self_shifts", "shift_class_key", "state_from_key", "state_key"]
