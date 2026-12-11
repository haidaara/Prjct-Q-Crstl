"""M3: the matching-rule energy of the Penrose rhombus tiling (Tang and Jaric 1990, Eqs. 2.1-2.2).

The energy is a weighted count of bad edges. Every rhombus puts one arrow on each of its four
edges: two double arrows and two single arrows (Tang and Jaric, Fig. 1a; de Bruijn 1981,
Fig. 1). On an edge shared by two tiles the pair of arrows is one of

    matched   (SS)+ or (DD)+   same kind, same direction        energy 0
    single    (SS)-            two single arrows, opposite      energy e_single
    double    (DD)-            two double arrows, opposite      energy e_double
    mixed     (SD)+ or (SD)-   one single, one double           energy e_mixed

and E = e_single n_single + e_double n_double + e_mixed n_mixed (their Eq. 2.2). A weight may
be infinite: a state with such an edge is outside the model, and a move that would make one is
refused, never repaired.

Decoration of one tile. A tile with corners base, base + e_i, base + e_j, top = base + e_i + e_j
has one free bit: the corner where its two double arrows meet (its *apex*) is the base (bit 0)
or the top (bit 1). The double arrows point to the apex. The two single arrows lie on the two
edges at the opposite corner and point to the end of their edge where their own tile has an
obtuse angle (Tang and Jaric Fig. 1a as read at 900 dpi by the References thread, brain-map/14:
away from that corner in a thick tile, into it in a thin tile). Turning every single arrow
round changes no count.

Two sources of the bit:

* ``source="index"``: the bit is read from the vertex index after every move. Corner indices
  of a tile are s, s+1, s+1, s+2; s = 1 gives bit 0 and s = 2 gives bit 1, which puts the double
  arrows on the edges that end at a vertex of index 1 or 4, pointing to it (de Bruijn 1981,
  Sec. 5; Tang and Jaric Sec. III A). Double and mixed violations then cannot occur, and with
  e_single = 1 this is the four-level ("four-vertex") model of Tang and Jaric, the benchmark of
  this project. It is defined only when every vertex index is 1, 2, 3 or 4; for any other
  state the counter refuses (``OutsideModel``) and returns no number.
* ``source="stored"``: the bit kept in ``state.tile_arrow`` travels with the tile through a
  flip (the "transported arrows" of the 9 December prototype; Bodini, Fernique and Regnault).
  All three kinds of bad edge occur.

Open edges. An edge with one tile (outer rim of a fixed outline, or the wall of a pore) carries
one arrow and no pair. It costs nothing: every number of this module counts shared edges only,
and every result says so (``CONVENTION``). No published source gives an open edge an energy
(docs/m3/research-note.md, Sec. 5). An obstacle that does impose the rule on its neighbours is
a set of pinned tiles, not a pore.

Nothing here changes a state. ``flip_cost`` works out the tiles after the flip on paper and
compares the twelve edges of the small cube: three inner edges before, three after, and the
six outline edges where a tile that moves meets a tile that stays.
"""

from __future__ import annotations

import math
from collections import namedtuple

from ..lattice.state import FlipStatus, is_thick, step

INF = math.inf
KINDS = ("single", "double", "mixed")
CONVENTION = "shared edges only; open edges (rim, pore) cost nothing"

# One tile as the energy sees it: corners in the order base, +e_i, +e_j, top; families; bit.
Tile = namedtuple("Tile", "corners i j bit")

FlipCost = namedtuple("FlipCost", "status delta counts created healed changed new_centre")
FlipCost.__doc__ = """Result of ``MatchingRuleEnergy.flip_cost``.

status      FlipStatus of the geometric move (DONE, PINNED, FORBIDDEN, NOT_THREEFOLD, OPEN)
delta       energy after minus energy before; +inf when the move would leave the model;
            None when there is no hexagon at the vertex
counts      {"single": d, "double": d, "mixed": d}: change of each count
created     [(edge, kind)] bad after the flip and not bad (or not there) before
healed      [(edge, kind)] bad before the flip and not bad (or gone) after
changed     [(edge, kind before, kind after)] bad before and after, with another kind
new_centre  the vertex that replaces the flipped one
An edge is (low endpoint, family), the key of ``state.edge_tiles``.
"""


class OutsideModel(ValueError):
    """The state is not a state of the energy model: the counter gives no number for it."""


# ---------------------------------------------------------------------------- one tile, one edge
def tile_edges(tile):
    c = tile.corners
    return ((c[0], tile.i), (c[0], tile.j), (c[2], tile.i), (c[1], tile.j))


def index_bit(state, base):
    """Bit of a tile from the index of its lowest corner, or None outside the four levels."""
    s = sum(base) + state.index_offset
    return 0 if s == 1 else 1 if s == 2 else None


def arrow(tile, edge):
    """(kind, head) the tile puts on one of its edges: kind "S" or "D"; head +1 when the arrow
    points to the high end of the edge (low + e_family), -1 when it points to the low end."""
    low, family = edge
    c = tile.corners
    if family == tile.i and low == c[0] or family == tile.j and low == c[0]:
        at_base = True
    elif family == tile.i and low == c[2] or family == tile.j and low == c[1]:
        at_base = False
    else:
        raise ValueError(f"The tile does not lie on edge {edge}.")
    if (tile.bit == 0) == at_base:
        # The edge touches the apex: double arrow pointing to it.
        return "D", (-1 if at_base else 1)
    # The edge touches the corner opposite the apex, at its low end when the apex is the top.
    # A thick tile is acute there, so its single arrow points away; a thin tile is obtuse there.
    toward_corner = -1 if at_base else 1
    return "S", (-toward_corner if is_thick(tile.i, tile.j) else toward_corner)


def pair_kind(first, second, edge):
    """None (matched), "single", "double" or "mixed" for two decorated tiles on an edge."""
    kind_a, head_a = arrow(first, edge)
    kind_b, head_b = arrow(second, edge)
    if kind_a != kind_b:
        return "mixed"
    if head_a != head_b:
        return "single" if kind_a == "S" else "double"
    return None


# ---------------------------------------------------------------------------- the energy
class MatchingRuleEnergy:
    """Weighted count of bad shared edges. Default: the four-level model of Tang and Jaric."""

    def __init__(self, e_single=1, e_double=INF, e_mixed=INF, source="index", name=None):
        if source not in ("index", "stored"):
            raise ValueError(f"Unknown decoration source {source!r}.")
        for label, value in (("e_single", e_single), ("e_double", e_double), ("e_mixed", e_mixed)):
            if not value >= 0:
                raise ValueError(f"{label} must be zero or positive (Tang and Jaric Eq. 2.1).")
        self.weights = {"single": e_single, "double": e_double, "mixed": e_mixed}
        self.source = source
        self.name = name or ("four-level (Tang and Jaric 1990, Sec. III A)" if source == "index"
                             else "transported arrows")
        self.convention = CONVENTION

    # -- presets
    @classmethod
    def four_level(cls):
        """Tang and Jaric's four-vertex model: e_SS = 1, e_DD = e_SD = infinity, index arrows."""
        return cls(1, INF, INF, "index")

    @classmethod
    def transported(cls, e_single=1, e_double=1, e_mixed=1):
        """Arrows carried by the tiles; unit weights reproduce the 9 December prototype."""
        return cls(e_single, e_double, e_mixed, "stored")

    # -- tiles
    def tile(self, state, serial):
        base = state.tile_base[serial]
        if self.source == "index":
            bit = index_bit(state, base)
        else:
            bit = state.tile_arrow[serial]
            bit = bit if bit in (0, 1) else None
        return Tile(state.tile_corners[serial], state.tile_i[serial], state.tile_j[serial], bit)

    def check_state(self, state):
        """Raise OutsideModel unless every present tile has a decoration.

        Index arrows: every vertex index must be 1, 2, 3 or 4, read with the stored offset.
        Stored arrows: every present tile must carry bit 0 or 1.
        """
        if self.source == "index":
            outside = sum(1 for v in state.slot_vert if not 1 <= sum(v) + state.index_offset <= 4)
            if outside:
                raise OutsideModel(f"{outside} vertices have an index outside 1..4: not a state "
                                   "of the four-level model, no energy is returned.")
            if state.periods is not None and (sum(state.periods[0]) or sum(state.periods[1])):
                raise OutsideModel("The period vectors change the index: no four-level state.")
        else:
            missing = sum(1 for t in range(len(state.tile_base))
                          if state.tile_present[t] and state.tile_arrow[t] not in (0, 1))
            if missing:
                raise OutsideModel(f"{missing} present tiles carry no arrow bit.")

    # -- full recount
    def census(self, state):
        """Every bad shared edge by kind, and what was counted.

        Returns {"single": [edges], "double": [...], "mixed": [...], "counts": {...},
        "single_by_family": (5 numbers), "shared_edges": n, "open_edges": n,
        "convention": CONVENTION}. Raises OutsideModel for a state outside the model.
        """
        self.check_state(state)
        tiles = {}
        out = {kind: [] for kind in KINDS}
        shared = open_edges = 0
        for edge, on_edge in state.edge_tiles.items():
            if len(on_edge) != 2:
                open_edges += 1
                continue
            shared += 1
            pair = []
            for serial in on_edge:
                tile = tiles.get(serial)
                if tile is None:
                    tile = tiles[serial] = self.tile(state, serial)
                pair.append(tile)
            kind = pair_kind(pair[0], pair[1], edge)
            if kind:
                out[kind].append(edge)
        by_family = [0] * 5
        for _, family in out["single"]:
            by_family[family] += 1
        out["counts"] = {kind: len(out[kind]) for kind in KINDS}
        out["single_by_family"] = tuple(by_family)
        out["shared_edges"] = shared
        out["open_edges"] = open_edges
        out["convention"] = self.convention
        return out

    def energy_of_counts(self, counts):
        """Eq. 2.2. A kind with infinite weight contributes infinity as soon as it occurs."""
        total = 0
        for kind in KINDS:
            if counts[kind]:
                total += self.weights[kind] * counts[kind]
        return total

    def total(self, state):
        """Energy of the state by a full recount over its shared edges."""
        return self.energy_of_counts(self.census(state)["counts"])

    # -- local change of a flip
    def flip_cost(self, state, c):
        """What the flip at vertex c would cost. The state is not changed, and the answer is
        given for a refused move too (PINNED, FORBIDDEN), so that a display can show it.

        The caller answers for the state being inside the model (``check_state``); only the
        three tiles that move are examined here. If one of them would have no decoration after
        the move, delta is +inf.
        """
        status, plan = state.flip_plan(c)
        if plan is None:
            return FlipCost(status, None, None, [], [], [], None)
        moving, signs, c_new, _ = plan
        reduce = state._reduce
        before, after = {}, {}
        for serial in moving:
            tile = self.tile(state, serial)
            before[serial] = tile
            base = state.tile_base[serial]
            k = next(f for f in signs if f != tile.i and f != tile.j)
            new_base = step(base, k, signs[k])
            if reduce:
                new_base = reduce(new_base)
            bit = index_bit(state, new_base) if self.source == "index" else tile.bit
            after[serial] = Tile(state.corners_of(new_base, tile.i, tile.j), tile.i, tile.j, bit)
        d_counts = {kind: 0 for kind in KINDS}
        if any(t.bit is None for t in after.values()) or any(t.bit is None for t in before.values()):
            return FlipCost(status, INF, d_counts, [], [], [], c_new)
        old_edges = {e: s for s, t in before.items() for e in tile_edges(t)}
        new_edges = {}
        for serial, tile in after.items():
            for edge in tile_edges(tile):
                new_edges.setdefault(edge, []).append(tile)
        created, healed, changed = [], [], []
        for edge in set(old_edges) | set(new_edges):
            now = state.edge_tiles.get(edge, ())
            staying = [self.tile(state, s) for s in now if s not in before]
            kind_before = None
            if len(now) == 2:
                first, second = (before.get(s) or self.tile(state, s) for s in now)
                if first.bit is None or second.bit is None:
                    return FlipCost(status, INF, d_counts, [], [], [], c_new)
                kind_before = pair_kind(first, second, edge)
            pair = staying + new_edges.get(edge, [])
            kind_after = None
            if len(pair) == 2:
                if pair[0].bit is None or pair[1].bit is None:
                    return FlipCost(status, INF, d_counts, [], [], [], c_new)
                kind_after = pair_kind(pair[0], pair[1], edge)
            if kind_before == kind_after:
                continue
            if kind_before:
                d_counts[kind_before] -= 1
            if kind_after:
                d_counts[kind_after] += 1
            if kind_before and kind_after:
                changed.append((edge, kind_before, kind_after))
            elif kind_after:
                created.append((edge, kind_after))
            else:
                healed.append((edge, kind_before))
        delta = 0
        for kind in KINDS:
            weight, d = self.weights[kind], d_counts[kind]
            if weight == INF:
                if any(k == kind for _, k in created) or any(k == kind for _, _, k in changed):
                    delta = INF
                    break
            elif d:
                delta += weight * d
        return FlipCost(status, delta, d_counts, created, healed, changed, c_new)

    def flip_delta(self, state, c):
        """Energy change of the flip at c, or None when there is no hexagon there."""
        return self.flip_cost(state, c).delta

    # -- the tile-turning move of the full decorated model
    def turn_delta(self, state, serial):
        """Energy change of turning the arrows of one tile (bit 0 <-> 1), stored arrows only.

        Tang and Jaric p. 4537: when the energy depends on the arrow state of the tiles, "single
        rhombus flips should be included in addition to the hexagon flips". Only the four edges
        of the tile can change. The state is not changed.
        """
        if self.source != "stored":
            raise ValueError("Index-derived arrows cannot be turned: they are read from the tiling.")
        tile = self.tile(state, serial)
        if tile.bit is None or not state.tile_present[serial]:
            raise OutsideModel(f"Tile {serial} has no arrow bit or is not present.")
        turned = tile._replace(bit=1 - tile.bit)
        d_counts = {kind: 0 for kind in KINDS}
        for edge in tile_edges(tile):
            on_edge = state.edge_tiles[edge]
            if len(on_edge) != 2:
                continue
            other = self.tile(state, on_edge[0] if on_edge[1] == serial else on_edge[1])
            if other.bit is None:
                raise OutsideModel("A neighbour carries no arrow bit.")
            kind_before, kind_after = pair_kind(tile, other, edge), pair_kind(turned, other, edge)
            if kind_before:
                d_counts[kind_before] -= 1
            if kind_after:
                d_counts[kind_after] += 1
        delta = 0
        for kind in KINDS:
            weight, d = self.weights[kind], d_counts[kind]
            if weight == INF:
                if d > 0:
                    return INF
            elif d:
                delta += weight * d
        return delta


# ---------------------------------------------------------------------------- the two-edge rule
def worm_family(state, plan):
    """The edge family on which a flip can change single-arrow pairs in the four-level model.

    A hexagon has two tiles of one shape and one of the other (long: two thick and a thin;
    short: two thin and a thick). The family is the one the two like tiles share.
    """
    moving = plan[0]
    shapes = [is_thick(state.tile_i[s], state.tile_j[s]) for s in moving]
    if sum(shapes) not in (1, 2):
        raise ValueError("Three tiles of one shape do not make a hexagon.")
    odd = shapes.index(True) if sum(shapes) == 1 else shapes.index(False)
    families = set(plan[1])
    families.discard(state.tile_i[moving[odd]])
    families.discard(state.tile_j[moving[odd]])
    return families.pop()


def toggled_edges(state, plan):
    """The two outline edges whose single-arrow pair a four-level flip turns over.

    Proven in docs/m3/research-note.md, Sec. 4, by adding angles round the hexagon: with m the
    family of ``worm_family`` and a, b the other two families of the hexagon, the two edges run
    from c + s_a e_a and from c + s_b e_b along s_m e_m. They are opposite sides of the hexagon
    and lie on the ribbon of family m through it. Every other one of the twelve edges keeps
    its state: the inner edges are double arrows or matched single pairs, before and after.
    """
    _, signs, _, c = plan
    m = worm_family(state, plan)
    reduce = state._reduce
    edges = []
    for a in signs:
        if a == m:
            continue
        start = step(c, a, signs[a])
        low = start if signs[m] > 0 else step(start, m, -1)
        edges.append(((reduce(low) if reduce else low), m))
    return tuple(edges)


def four_level_delta(energy, state, plan):
    """Energy change of a four-level flip from the two-edge rule: each of the two edges that is
    shared by two tiles turns over; an open one counts nothing. Unit: e_single.

    Same number as ``flip_cost`` (tested on every flip of the exit test), at a sixth of the work.
    Only for index-derived arrows (ValueError otherwise). A plan whose new centre would leave
    the four index levels costs +inf, whatever status the core gave it.
    """
    if energy.source != "index":
        raise ValueError("The two-edge rule holds for index-derived arrows only.")
    if not 1 <= sum(plan[2]) + state.index_offset <= 4:
        return INF
    delta = 0
    for edge in toggled_edges(state, plan):
        on_edge = state.edge_tiles[edge]
        if len(on_edge) != 2:
            continue
        bad = pair_kind(energy.tile(state, on_edge[0]), energy.tile(state, on_edge[1]), edge)
        delta += -1 if bad else 1
    return delta * energy.weights["single"]


# ---------------------------------------------------------------------------- open edges
def open_edge_census(state, energy=None):
    """The open edges by place ("rim" or "pore") and by the arrow their one tile shows
    ("S" or "D"). They enter no energy; this is the list a surface term would have to use.
    """
    from ..lattice.checks import edge_kinds

    energy = energy or MatchingRuleEnergy.four_level()
    out = {("rim", "S"): 0, ("rim", "D"): 0, ("pore", "S"): 0, ("pore", "D"): 0}
    for edge, place in edge_kinds(state).items():
        if place == "shared":
            continue
        tile = energy.tile(state, state.edge_tiles[edge][0])
        if tile.bit is None:
            raise OutsideModel("An open edge belongs to a tile without decoration.")
        out[(place, arrow(tile, edge)[0])] += 1
    return out


__all__ = ["CONVENTION", "FlipCost", "FlipStatus", "INF", "KINDS", "MatchingRuleEnergy",
           "OutsideModel", "Tile", "arrow", "four_level_delta", "index_bit", "open_edge_census",
           "pair_kind", "tile_edges", "toggled_edges", "worm_family"]
