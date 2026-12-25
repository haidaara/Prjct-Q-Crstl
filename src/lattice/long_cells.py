"""M8: periodic cells of the Penrose tiling that are longer in one direction.

The cells of Tang and Jaric (M1, ``approximant.make_approximant``) use one pair of Fibonacci
numbers for both periods and are nearly as high as they are wide. A front needs room to
travel, so here each period has its own pair:

    u = (P, 0, -P, -Q, Q)          along the front, from ``along = (P, Q)``
    v = (0, P', Q', -Q', -P')      from ``across = (P', Q')``

With equal pairs this is the cell of M1. Which cells are tilings with the index window 1 to 4
and what their lowest energy is, is checked where they are used (tests/m8).
"""

from __future__ import annotations

from .approximant import approximant_faces
from .arguments import whole
from .state import TilingState


def long_periods(along, across):
    (p, q), (r, s) = ((whole(x, "a Fibonacci number", low=1) for x in pair) for pair in (along, across))
    return (p, 0, -p, -q, q), (0, r, s, -s, -r)


def long_cell(along, across, shifts=None):
    """The ideal tiling of the cell as a four-level ``TilingState``."""
    u, v = long_periods(along, across)
    return TilingState(approximant_faces(u, v, shifts), periods=(u, v), index_offset=0, four_level=True)


__all__ = ["long_cell", "long_periods"]
