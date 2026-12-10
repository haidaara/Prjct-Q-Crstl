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
this one does a quarter of the work. Pins and stored arrows are not part of the name.
"""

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
    """A hashable name of the state: the shift class on a periodic cell, the sorted faces of
    the tiles that are present otherwise (a fixed outline cannot be shifted)."""
    if state.periods is not None:
        return shift_class_key(state)
    return tuple(sorted(state.faces))


def state_from_key(key, like):
    """A fresh periodic state with the faces of ``key`` and the periods, offset and index rule
    of ``like``. Serial numbers follow the sorted order of the key; pins are not carried."""
    if like.periods is None:
        raise ValueError("state_from_key is for periodic cells.")
    lowest, faces = key
    new = TilingState(list(faces), periods=like.periods, index_offset=like.index_offset)
    new.index_range = like.index_range
    return new


__all__ = ["shift_class_key", "state_key", "state_from_key"]
