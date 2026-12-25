"""M9: the mismatches that the fixed parts of a tiling make unavoidable, piece by piece.

Fixed parts are everything a flip cannot move: the walls of a pore, a rim, and pinned tiles. They
cut every ribbon (``ribbons.py``) into *pieces* of free tiles. A piece keeps its two end rungs and
its crossings for ever, because a flip only changes the order of crossings and never carries one
across a tile that cannot move. So the balance law of M7 holds for the piece alone:

    2 net + exit - entry = D,

D the sum of the leans of its free tiles, ``entry`` and ``exit`` the arrow signs its first and last
tile put on the two end rungs (0 on a double-arrow rung). What entry and exit can be depends on
the end:

* wall or rim: the rung is open and costs nothing, so any tile that fits may stand there. Which
  tiles fit is decided by the angle the fixed edges leave at the two corners of the rung
  (References note 21; Independent review of M7);
* pinned tile: the rung is shared, and a sign that differs from the pinned tile's costs one.

The least number of mismatches of the piece is the minimum of |D - exit + entry| / 2 plus these
costs, over the end tiles that fit. ``pieces`` returns it for every piece, ``least`` the sum: no
sequence of flips can bring the energy below it. It is a lower bound: pieces of different ribbons
may not be able to reach their least values together.

**Doors.** On a wall end with a single arrow the sign of the end tile is +1 or -1 and nothing else. In
the law above D is fixed, so ``net`` can only change when ``entry`` or ``exit`` turns over, by one each
time, and the next change at the same end goes back. A wall end is a turnstile: mismatches pass it
alone, but with alternating sides, and net never takes more than (number of doors + 1) values. An end
with a double arrow, or on which only one sign fits, lets nothing through.
"""

from __future__ import annotations

from collections import Counter, namedtuple

from ..lattice.state import PeriodReducer
from .ribbons import _front_is_high, lean, ribbons, sigma

Piece = namedtuple("Piece", "family start end tiles lean_sum entry exit net least ends free sides")
Piece.__doc__ = """One free piece of a ribbon.

start, end   "wall", "pin" or "closed" (a ribbon without fixed tiles that closes on itself)
tiles        its free tiles in walking order (indices into the face list)
lean_sum     D
entry, exit  present arrow signs of its first and last tile on the end rungs
net          present sum of the sides of its mismatches, end rungs shared with pinned tiles included
least        the least number of mismatches it can ever have
ends         its two end rungs (None for a closed ribbon): with ``family`` its name for ever
free         for each end, True if it is a wall rung on which tiles of both signs fit: a *door*. (Not on
             a neck of two tiles between two walls: its two ends can turn together, and nothing passes.) The
             angle of the wall decides it, so no other end can turn; an end that fits both may still
             never turn, when the rest of the tiling does not allow it
sides        the side (+1, -1, 0 for matched) of every single-arrow rung in walking order that lies
             between two tiles. Rungs with and without a single arrow alternate along a ribbon, so
             neighbours in this row are two tiles apart. Its sum is ``net``.
"""


def _corner_angle(i, j, corner):
    """Angle of the tile (i, j) at corner base (0), +e_i (1), +e_j (2), top (3), in steps of 36
    degrees: 72 or 144 at base and top."""
    at_base = 4 if (j - i) % 5 in (2, 3) else 2
    return at_base if corner in (0, 3) else 5 - at_base


class _Sectors:
    """How much room the fixed edges leave at the ends of a rung, on the side of a free tile."""

    def __init__(self, faces, pinned, reduce):
        self.faces, self.reduce = faces, reduce
        self.on_edge = {}
        for t, face in enumerate(faces):
            for edge in self._edges(face):
                self.on_edge.setdefault(edge, []).append(t)
        self.free = [not p for p in pinned]
        self.fixed = {e for e, ts in self.on_edge.items() if sum(self.free[t] for t in ts) == 1}

    def _corners(self, face):
        base, i, j = face
        out = []
        for di, dj in ((0, 0), (1, 0), (0, 1), (1, 1)):
            v = list(base)
            v[i] += di
            v[j] += dj
            out.append(self.reduce(tuple(v)))
        return out

    def _edges(self, face):
        _, i, j = face
        c = self._corners(face)
        return (c[0], i), (c[2], i), (c[0], j), (c[1], j)

    def _sides(self, face, vertex, edge):
        """Corner of the face at ``vertex`` that ``edge`` touches, and its other edge there."""
        c, e = self._corners(face), self._edges(face)
        touching = {0: (e[0], e[2]), 1: (e[0], e[3]), 2: (e[1], e[2]), 3: (e[1], e[3])}
        for corner, pair in touching.items():
            if c[corner] == vertex and edge in pair:
                return corner, pair[0] if pair[1] == edge else pair[1]
        raise AssertionError("The edge does not touch the tile at this vertex.")

    def room(self, tile, vertex, rung):
        """Free angle at ``vertex`` from ``rung`` through ``tile`` to the next fixed edge."""
        total, edge = 0, rung
        while True:
            corner, other = self._sides(self.faces[tile], vertex, edge)
            total += _corner_angle(*self.faces[tile][1:], corner)
            if other in self.fixed:
                return total
            ahead = [t for t in self.on_edge[other] if t != tile]
            if total > 10 or len(ahead) != 1:
                raise AssertionError("A free corner without an end.")
            tile, edge = ahead[0], other

    def fitting(self, tile, a, rung, start):
        """Families b of the tiles (a, b) that fit on the end rung, on the side of ``tile``."""
        low = rung[0]
        high = list(low)
        high[a] += 1
        room = self.room(tile, low, rung), self.room(tile, self.reduce(tuple(high)), rung)
        out = []
        for b in range(5):
            if b == a:
                continue
            # the tile ahead of a rung lies on it with its low corner when e_b points forward
            at_low = 4 if (b - a) % 5 in (2, 3) else 2
            if _front_is_high(a, b) != start:
                at_low = 5 - at_low
            if at_low <= room[0] and 5 - at_low <= room[1]:
                out.append(b)
        return out


def pieces(faces, pinned=None, periods=None, index_offset=0):
    """Every free piece of every ribbon. ``pinned``: one flag per face."""
    pinned = [False] * len(faces) if pinned is None else [bool(p) for p in pinned]
    if len(pinned) != len(faces):
        raise ValueError("One flag per face is needed.")
    reduce = PeriodReducer(*periods) if periods is not None else (lambda v: v)
    sectors = _Sectors(faces, pinned, reduce)

    def partner(t, a):
        _, i, j = faces[t]
        return j if i == a else i

    def signs(t, a):
        """Signs the tile puts on its back and its front rung."""
        b = partner(t, a)
        single_low = sum(faces[t][0]) + index_offset == 2
        s = sigma(a, b, rung_at_base=single_low)
        return (0, s) if _front_is_high(a, b) != single_low else (s, 0)

    def row_of_sides(chain, a):
        ends = [signs(t, a) for t in chain]
        return tuple((front - back) // 2 for (_, front), (back, _) in zip(ends, ends[1:]) if front)

    out = []
    for r in ribbons(faces, periods, index_offset, reduce=reduce):
        a, chain, m = r.family, list(r.tiles), len(r.tiles)
        ahead = list(r.rungs[1:]) if not r.closed else list(r.rungs)      # front rung of every tile
        back = list(r.rungs[:-1]) if not r.closed else [ahead[-1]] + ahead[:-1]
        if r.closed and not any(pinned[t] for t in chain):
            out.append(Piece(a, "closed", "closed", tuple(chain), r.lean_sum, 0, 0, r.net, abs(r.lean_sum) // 2,
                             None, (False, False), row_of_sides(chain + chain[:1], a)))
            continue
        if r.closed:                                  # begin just behind a pinned tile
            k0 = next(k for k in range(m) if pinned[chain[k]])
            chain, ahead, back = (x[k0:] + x[:k0] for x in (chain, ahead, back))
        k = 0
        while k < m:
            if pinned[chain[k]]:
                k += 1
                continue
            first = k
            while k < m and not pinned[chain[k]]:
                k += 1
            part = chain[first:k]
            before = chain[first - 1] if first > 0 else (chain[-1] if r.closed else None)
            after = chain[k] if k < m else (chain[0] if r.closed else None)
            d = sum(lean(a, partner(t, a)) for t in part)
            entry, exit_ = signs(part[0], a)[0], signs(part[-1], a)[1]
            s_in = signs(before, a)[1] if before is not None else None
            s_out = signs(after, a)[0] if after is not None else None
            crossed = Counter(partner(t, a) for t in part)
            starts = _options(sectors, crossed, part[0], a, back[first], True, entry, s_in)
            stops = _options(sectors, crossed, part[-1], a, ahead[k - 1], False, exit_, s_out)
            best = min(abs(d - x + e) // 2 + ce + cx for b1, e, ce in starts for b2, x, cx in stops
                       if b1 is None or b2 is None or b1 != b2 or crossed[b1] > 1)
            sides = row_of_sides(part, a)
            if s_in:                                  # an end rung shared with a pinned tile can be mismatched
                sides = ((s_in - entry) // 2, *sides)
            if s_out:
                sides = (*sides, (exit_ - s_out) // 2)
            # without a single-arrow rung between its tiles a piece never holds a mismatch: nothing can pass
            free = tuple(bool(sides) and sign is None and len({x for _, x, _ in options}) == 2
                         for sign, options in ((s_in, starts), (s_out, stops)))
            out.append(Piece(a, "wall" if before is None else "pin", "wall" if after is None else "pin",
                             tuple(part), d, entry, exit_, sum(sides), best, (back[first], ahead[k - 1]), free, sides))
    return out


def _options(sectors, crossed, tile, a, rung, start, now, fixed_sign):
    """[(family of the end tile, its sign on the end rung, cost there)]."""
    if now == 0:
        return [(None, 0, 0)]
    out = []
    for b in sectors.fitting(tile, a, rung, start):
        if crossed[b]:
            s = -lean(a, b) if start else lean(a, b)
            out.append((b, s, 0 if fixed_sign is None else int(s != fixed_sign)))
    if not out:
        raise AssertionError("No tile fits on an end rung that has one.")
    return out


def least(faces, pinned=None, periods=None, index_offset=0):
    """No sequence of flips brings the number of mismatches that flips can change below this."""
    return sum(p.least for p in pieces(faces, pinned, periods, index_offset))


def state_pieces(state):
    """``pieces`` of a TilingState with its pores (absent tiles) and pins."""
    serials = [t for t in range(len(state.tile_base)) if state.tile_present[t]]
    return pieces([state.face(t) for t in serials], [state.tile_pinned[t] for t in serials],
                  state.periods, state.index_offset)


__all__ = ["Piece", "least", "pieces", "state_pieces"]
