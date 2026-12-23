"""M7: the ribbon measure. Mismatches counted ribbon by ribbon, with their sides.

A *ribbon* of family a (de Bruijn's row; Kenyon's chain of parallelograms; the "trail" of
Jeong and Steinhardt) is a chain of tiles in which neighbours share an edge parallel to e_a.
Those shared edges are its *rungs*. A flip moves the crossing of three ribbons past one
another and does nothing else (Kenyon 1993, Sec. 3), so for every ribbon the following never
change under flips, whatever the boundary:

* the two rungs at which it ends on a rim or a pore wall (or the fact that it closes on
  itself in a periodic cell), and
* the set of ribbons it crosses, hence the list of its tiles by shape and orientation.

This module is written from the tile list alone (faces, periods, index offset). It shares no
code with the energy of M3, the compiled kernels or the References thread's scripts, so that
agreement with them is a test.

Four-level decoration (Tang and Jaric 1990, Sec. III A, Fig. 1a). A rung whose ends have
index 2 and 3 carries single arrows; every other rung carries double arrows and is always
matched. A tile puts its single arrow on such a rung pointing to the end where the tile has
its obtuse angle. ``sigma`` = +1 when that is the index-3 end, -1 when it is the index-2 end.
The rung is mismatched when its two tiles disagree.

Direction and side. A ribbon of family a is walked in the direction of e_a turned by +90
degrees in the stored (mirrored) coordinates. Each tile has a back rung and a front rung. The *side* of a mismatch is the
sigma of the tile behind it. The *lean* of a tile is q = +sigma if its single-arrow rung is
its front rung and -sigma if it is its back rung. q depends only on the two edge families of
the tile (docs/m7/research-note.md, Sec. 3), not on where the tile stands, so

    D = sum of q over the tiles of a ribbon

is fixed by the crossings and never changes under flips. The *balance* of a ribbon,

    2 * net + exit - entry = D,        net = (mismatches of side +1) - (those of side -1),

holds in every state: ``entry`` (``exit``) is the sigma of the first (last) tile on the open
rung where the ribbon starts (ends), or 0 when that rung carries a double arrow or the
ribbon is closed. On a periodic cell net = D / 2 for every ribbon, which is the conserved
sign found by the References thread and proven by the Master plan thread (plan rev 273). At
a rim or a pore wall the net side can change by one, exactly when the single arrow on the
open rung turns over: a mismatch has left or entered there.
"""

from __future__ import annotations

from collections import namedtuple
from math import cos, pi, sin

from ..lattice.state import PeriodReducer

_E = tuple((cos(2 * pi * a / 5), -sin(2 * pi * a / 5)) for a in range(5))

Ribbon = namedtuple("Ribbon", "family closed tiles rungs entry exit lean_sum net plus minus "
                              "mismatches crossings")
Ribbon.__doc__ = """One ribbon.

family      edge family a of its rungs
closed      True when it closes on itself (periodic cell)
tiles       indices into the face list, in walking order
rungs       rung keys (low vertex, a) in walking order; for an open ribbon the first and the
            last are its two open rungs, for a closed one every rung is shared
entry/exit  sigma on the open rung at the start / at the end; 0 for a double-arrow rung or a
            closed ribbon
lean_sum    D, the sum of the leans of its tiles (never changes under flips)
net         mismatches of side +1 minus mismatches of side -1
plus/minus  the two counts
mismatches  [(position of the rung in ``rungs``, side)]
crossings   (n0, .., n4): how many of its tiles cross each other family (never changes)
"""


def _front_is_high(a, b):
    """True when the rung on the +e_b side of a tile (a, b) is its front rung."""
    ea, eb = _E[a], _E[b]
    return ea[0] * eb[1] - ea[1] * eb[0] > 0      # e_b . (e_a turned by +90 degrees) > 0


def _wide(a, b):
    """True when the angle between +e_a and +e_b is 144 degrees (72 otherwise)."""
    return (b - a) % 5 in (2, 3)


def sigma(a, b, rung_at_base):
    """Sign of the single arrow a tile (a, b) puts on a 2-3 rung of family a: +1 to the
    index-3 end. ``rung_at_base``: the rung is base -> base + e_a (else base + e_b -> top)."""
    obtuse_at_low = _wide(a, b) if rung_at_base else not _wide(a, b)
    return -1 if obtuse_at_low else 1


def lean(a, b):
    """q of a tile with families a (the ribbon's) and b; the same for both index bits."""
    # bit 0 (base index 1): the single rung is the high one, base + e_b -> top.
    s = sigma(a, b, rung_at_base=False)
    return s if _front_is_high(a, b) else -s


def ribbons(faces, periods=None, index_offset=0, families=range(5), decorate=True, reduce=None):
    """Every ribbon of a tiling given as a list of faces (base, i, j).

    Raises ValueError when a vertex index is outside 1..4 (no four-level decoration).
    ``decorate=False`` reads the geometry only (tiles, rungs, crossings; all arrow fields are
    zero), for tilings outside the four-level model. ``reduce`` replaces the reduction by
    the periods (used by the ring listing, which names a vertex by its place in the plane).
    """
    if reduce is None:
        reduce = PeriodReducer(*periods) if periods is not None else (lambda v: v)
    out = []
    for a in families:
        back, front, other = {}, {}, {}
        on_rung = {}
        for t, (base, i, j) in enumerate(faces):
            if a != i and a != j:
                continue
            b = j if a == i else i
            base = tuple(base)
            high = list(base)
            high[b] += 1
            low_rung, high_rung = (reduce(base), a), (reduce(tuple(high)), a)
            s = sum(base) + index_offset
            if decorate and s not in (1, 2):
                raise ValueError(f"Tile {t} has a base of index {s}: outside the four levels.")
            # index of the low end of each rung: s (low rung), s + 1 (high rung)
            single_low = s == 2
            other[t] = (b, single_low)
            if _front_is_high(a, b):
                back[t], front[t] = low_rung, high_rung
            else:
                back[t], front[t] = high_rung, low_rung
            on_rung.setdefault(low_rung, []).append(t)
            on_rung.setdefault(high_rung, []).append(t)
        ahead, behind = {}, {}
        for t in back:
            for u in on_rung[front[t]]:
                if u != t:
                    if back[u] != front[t]:
                        raise ValueError("Two tiles face each other across a rung: no ribbon.")
                    ahead[t], behind[u] = u, t
        seen = set()
        starts = sorted(t for t in back if t not in behind)
        for start in starts + sorted(back):
            if start in seen:
                continue
            chain, t = [], start
            while t is not None and t not in seen:
                seen.add(t)
                chain.append(t)
                t = ahead.get(t)
            closed = t is not None        # we came back to the start
            if closed and t != start:
                raise ValueError("A ribbon runs into its own middle.")
            if decorate:
                out.append(_measure(a, chain, closed, back, front, other))
            else:
                crossings = [0] * 5
                for t in chain:
                    crossings[other[t][0]] += 1
                rungs = ([] if closed else [back[chain[0]]]) + [front[t] for t in chain]
                out.append(Ribbon(a, closed, tuple(chain), tuple(rungs), 0, 0, 0, 0, 0, 0, (),
                                  tuple(crossings)))
    return out


def _measure(a, chain, closed, back, front, other):
    def single_rung_is_front(t):
        b, single_low = other[t]
        return _front_is_high(a, b) != single_low     # high rung single iff not single_low

    def sig(t):
        b, single_low = other[t]
        return sigma(a, b, rung_at_base=single_low)

    rungs = ([] if closed else [back[chain[0]]]) + [front[t] for t in chain]
    crossings = [0] * 5
    lean_sum = 0
    for t in chain:
        b = other[t][0]
        crossings[b] += 1
        lean_sum += lean(a, b)
        q = sig(t) if single_rung_is_front(t) else -sig(t)
        if q != lean(a, b):
            raise AssertionError("The lean of a tile depends on its place: the proof is wrong.")
    mismatches, plus, minus = [], 0, 0
    count = len(chain)
    pairs = range(count) if closed else range(count - 1)
    for k in pairs:
        t, u = chain[k], chain[(k + 1) % count]
        front_single, back_single = single_rung_is_front(t), not single_rung_is_front(u)
        if front_single != back_single:
            raise AssertionError("A rung is single for one tile and double for the other.")
        if front_single and sig(t) != sig(u):
            side = sig(t)
            mismatches.append((k if closed else k + 1, side))
            plus += side > 0
            minus += side < 0
    entry = exit_ = 0
    if not closed:
        first, last = chain[0], chain[-1]
        if not single_rung_is_front(first):
            entry = sig(first)
        if single_rung_is_front(last):
            exit_ = sig(last)
    net = plus - minus
    if 2 * net + exit_ - entry != lean_sum:
        raise AssertionError(f"Ribbon balance broken: 2*{net} + {exit_} - {entry} != {lean_sum}.")
    return Ribbon(a, closed, tuple(chain), tuple(rungs), entry, exit_, lean_sum, net, plus, minus,
                  tuple(mismatches), tuple(crossings))


def invariants(table):
    """What flips cannot change, as a sorted list: for each ribbon its family, whether it is
    closed, its two end rungs (open ribbons), its crossings and its lean sum. A closed ribbon
    has no fixed rung, so closed ribbons of a family are told apart by their crossings only."""
    rows = []
    for r in table:
        ends = () if r.closed else (r.rungs[0], r.rungs[-1])
        rows.append((r.family, r.closed, ends, r.crossings, r.lean_sum))
    return sorted(rows)


def summary(table):
    """Totals for a record: mismatches, per family, ribbons with a mismatch, largest count."""
    by_family = [0] * 5
    net_by_family = [0] * 5
    for r in table:
        by_family[r.family] += r.plus + r.minus
        net_by_family[r.family] += r.net
    return {"mismatches": sum(by_family), "by_family": tuple(by_family),
            "net_by_family": tuple(net_by_family),
            "ribbons": len(table),
            "ribbons_with_mismatch": sum(1 for r in table if r.mismatches),
            "ribbons_with_pair": sum(1 for r in table if r.plus and r.minus),
            "open_ribbons": sum(1 for r in table if not r.closed)}


def lower_bound(table):
    """Least number of mismatches any state reachable by flips can have, from the balance
    alone: a ribbon with lean sum D needs |net| >= (|D| - s) / 2 mismatches, s the number of
    its open rungs that carry a single arrow (each can take up one unit). Not always reached."""
    total = 0
    for r in table:
        d = abs(r.lean_sum)
        if not r.closed:
            # an open rung helps only if it is a single-arrow rung; its present sigma is +-1
            d -= (r.entry != 0) + (r.exit != 0)
        if d > 0:
            total += (d + 1) // 2
    return total


def faces_of(state):
    """Face list of the present tiles of a TilingState, and the serial of each."""
    serials = [t for t in range(len(state.tile_base)) if state.tile_present[t]]
    return [state.face(t) for t in serials], serials


def state_ribbons(state):
    faces, _ = faces_of(state)
    return ribbons(faces, state.periods, state.index_offset)


__all__ = ["Ribbon", "faces_of", "invariants", "lean", "lower_bound", "ribbons", "sigma",
           "state_ribbons", "summary"]
