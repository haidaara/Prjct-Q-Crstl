"""What the L3 microscope and movie mode of the lab show, computed with M3's energy.

Stage L3 of the lab studio (master plan, section "The lab studio", and the lab leftovers added
on 10 December). Nothing here decides a move: the M4 sampler (``src.sampler.metropolis``)
picks, draws and flips. This module only describes a flip that the core plans, in the terms
of M3 (``src.energy.matching_rules``), so that the page can draw why it cost what it cost.

The twelve edges of a flip
    A flip moves three tiles. The hexagon they cover has six outline edges, where a moving
    tile meets a tile that stays (or nothing, on an outline or at a pore), and three inner
    edges between the moving tiles. After the flip the outline is the same six edges, but the
    three inner edges are three OTHER edges (they now meet at the new centre). So the energy
    change is counted over twelve edges: six outline edges before and after, three inner edges
    before, three after. ``hexagon_edges`` lists them with the kind of each edge (matched,
    single = a mismatch, open) and the arrows the tiles put on it, worked out on paper as M3's
    ``flip_cost`` does: the state is not changed.

    The strip is also a check of M3's two-edge rule (docs/m3/research-note.md, Sec. 4): only
    the two outline edges named by ``toggled_edges`` may change, each one that is shared turns
    over (matched <-> mismatch), and no inner edge is ever a mismatch. ``check_strip`` raises
    if any of this fails, and the energy change summed over the strip must equal the
    sampler's own (``four_level_delta``).

Mismatches by name
    With the two-edge rule the bookkeeping of the mismatches is exact. When one changing edge
    goes bad and the other good, the mismatch has moved (it keeps its name). When both go bad,
    a pair is born (two new names). When both go good, a pair is gone. Next to an open edge only
    one edge can change: a mismatch is born or lost at the outline. ``MismatchNames`` keeps the
    names; every changing flip reports ``[[name, edge, +1 born or arrived / -1 gone or left]]``.

Movie rows
    In movie mode only accepted flips change the screen. One row per accepted flip:
    ``[attempt, slot, new centre, dE, [[serial, new lowest corner] x 3], [arrow codes x 3],
    [[name, low corner, family, +1/-1], ...], [[slot, status, tiles meeting], ...]]``.
    The page applies the given changes and computes nothing (format in docs/lab/design-L3.md).
"""

from __future__ import annotations

from ..energy.matching_rules import (Tile, arrow, index_bit, pair_kind, tile_edges,
                                     toggled_edges)
from ..lattice.state import FlipStatus, step
from .panels import POLY_EDGES

DONE = FlipStatus.DONE


def _code(tile, edge):
    """Arrow on an edge as the page's code: +-1 double, +-2 single, sign + = head at the high
    end (low + e_family)."""
    kind, head = arrow(tile, edge)
    return (1 if kind == "D" else 2) * head


def paper_arrows(tile):
    """The page's four arrow codes of a tile (polygon edge order of ``panels.POLY_EDGES``),
    from M3's ``arrow``: +-1 double, +-2 single, sign + = head at the high end. The lab's
    angle-based ``panels.tile_arrows`` gives the same codes (tested on every flip)."""
    fam = {"i": tile.i, "j": tile.j}
    return [_code(tile, (tile.corners[corner], fam[f])) for corner, f, _, _ in POLY_EDGES]


def _ej(edge):
    return [list(edge[0]), edge[1]]


def tiles_after(state, energy, plan):
    """The three moving tiles after the flip, worked out on paper (as M3's ``flip_cost``)."""
    moving, signs, _, _ = plan
    reduce = state._reduce
    out = {}
    for serial in moving:
        tile = energy.tile(state, serial)
        base = state.tile_base[serial]
        k = next(f for f in signs if f != tile.i and f != tile.j)
        new_base = step(base, k, signs[k])
        if reduce:
            new_base = reduce(new_base)
        out[serial] = Tile(state.corners_of(new_base, tile.i, tile.j), tile.i, tile.j,
                           index_bit(state, new_base))
    return out


def _kind(first, second, edge):
    return pair_kind(first, second, edge) or "ok"


def hexagon_edges(state, energy, plan):
    """The twelve edges of the flip planned at a hexagon (state unchanged).

    Returns a list of records ``{"edge": [low, family], "place": "outline" | "inner-before" |
    "inner-after", "before": kind or None, "after": kind or None, "arrows_before": [codes],
    "arrows_after": [codes]}``. A kind is "ok" (matched), "single" (a mismatch, costs 1),
    "double" / "mixed" (outside the four-level model, never expected) or "open" (one tile
    only). ``None`` = the edge is not there at that time (an inner edge). An inner edge is one
    that ends at the old centre (before) or at the new centre (after). Every pair is formed as
    in M3's ``flip_cost``, so a small periodic cell, where a tile can meet itself or another
    moving tile across the cell, is counted the same way."""
    moving, _, c_new, c = plan
    before = {s: energy.tile(state, s) for s in moving}
    after = tiles_after(state, energy, plan)
    if any(t.bit is None for t in list(before.values()) + list(after.values())):
        raise ValueError("A tile of the flip has no decoration: outside the four-level model.")
    reduce = state._reduce
    canon = (lambda v: reduce(v)) if reduce else (lambda v: v)
    c, c_new = canon(tuple(c)), canon(tuple(c_new))
    order, new_owners = [], {}
    for s in moving:
        for e in tile_edges(before[s]):
            if e not in order:
                order.append(e)
    for s in moving:
        for e in tile_edges(after[s]):
            new_owners.setdefault(e, []).append(after[s])
            if e not in order:
                order.append(e)

    def ends(e):
        low, fam = e
        return {canon(tuple(low)), canon(step(low, fam, 1))}

    records = []
    for e in order:
        now = state.edge_tiles.get(e, ())
        old_pair = [before.get(s) or energy.tile(state, s) for s in now]
        new_pair = [energy.tile(state, s) for s in now if s not in before] + new_owners.get(e, [])
        if c in ends(e):
            place = "inner-before"
        elif c_new in ends(e):
            place = "inner-after"
        else:
            place = "outline"
        rec = {"edge": _ej(e), "place": place}
        if place == "inner-after":
            rec["before"], rec["arrows_before"] = None, []
        else:
            rec["before"] = _kind(*old_pair, e) if len(old_pair) == 2 else "open"
            rec["arrows_before"] = [_code(t, e) for t in old_pair]
        if place == "inner-before":
            rec["after"], rec["arrows_after"] = None, []
        else:
            rec["after"] = _kind(*new_pair, e) if len(new_pair) == 2 else "open"
            rec["arrows_after"] = [_code(t, e) for t in new_pair]
        records.append(rec)
    places = [r["place"] for r in records]
    if (places.count("outline"), places.count("inner-before"), places.count("inner-after")) != (6, 3, 3):
        raise RuntimeError(f"Not a hexagon flip: {places.count('outline')} outline edges, "
                           f"{places.count('inner-before')} inner before, {places.count('inner-after')} after.")
    records.sort(key=lambda r: ("outline", "inner-before", "inner-after").index(r["place"]))
    return records


def strip_delta(records):
    """Energy change summed over the twelve edges (unit e_single = 1): mismatches after minus
    mismatches before."""
    return (sum(r["after"] == "single" for r in records)
            - sum(r["before"] == "single" for r in records))


def check_strip(state, plan, records):
    """The two-edge rule read off the strip. Returns the two edges M3 names (as lists); raises
    AssertionError if the strip disagrees with the rule."""
    toggled = {(tuple(low), fam) for low, fam in (_ej(e) for e in toggled_edges(state, plan))}
    for r in records:
        e = (tuple(r["edge"][0]), r["edge"][1])
        bad = {"double", "mixed"} & {r["before"], r["after"]}
        if bad:
            raise AssertionError(f"Edge {e} is {bad}: outside the four-level model.")
        if r["place"] != "outline":
            if "single" in (r["before"], r["after"]):
                raise AssertionError(f"Inner edge {e} is a mismatch: the two-edge rule fails.")
            continue
        changed = r["before"] != r["after"]
        if changed and e not in toggled:
            raise AssertionError(f"Outline edge {e} changed but is not one of the two edges of M3.")
        if e in toggled and r["before"] != "open" and not changed:
            raise AssertionError(f"Edge {e} should turn over (two-edge rule) but does not.")
    return sorted([list(low), fam] for low, fam in toggled)


def changes_of(records):
    """(healed, created): outline edges whose mismatch goes away / appears, as edge tuples."""
    healed, created = [], []
    for r in records:
        if r["place"] != "outline" or r["before"] == r["after"]:
            continue
        e = (tuple(r["edge"][0]), r["edge"][1])
        if r["before"] == "single":
            healed.append(e)
        if r["after"] == "single":
            created.append(e)
    return healed, created


class MismatchNames:
    """A name (1, 2, ...) for every mismatch, kept as mismatches walk, are born and vanish."""

    def __init__(self, edges):
        self.names = {}
        self.next = 1
        for e in sorted(edges):
            self.names[e] = self.next
            self.next += 1

    def apply(self, healed, created):
        """Move, add or drop names for one flip. Returns ``[[name, low, family, sign]]``:
        sign -1 = the name leaves (or vanishes from) that edge, +1 = it arrives (or is born)."""
        out = []
        healed, created = list(healed), list(created)
        if len(healed) == 1 and len(created) == 1:          # the mismatch walks
            name = self.names.pop(healed[0])
            self.names[created[0]] = name
            return [[name, list(healed[0][0]), healed[0][1], -1], [name, list(created[0][0]), created[0][1], 1]]
        for e in healed:                                     # a pair is gone (or one lost at the rim)
            out.append([self.names.pop(e), list(e[0]), e[1], -1])
        for e in sorted(created):                            # a pair is born (or one at the rim)
            self.names[e] = self.next
            out.append([self.next, list(e[0]), e[1], 1])
            self.next += 1
        return out

    def as_list(self):
        return [[n, list(e[0]), e[1]] for e, n in sorted(self.names.items(), key=lambda x: x[1])]


def changes_after_flip(state, energy, new_centre):
    """(healed, created) for a flip just carried out, read from the state AFTER it: the two
    edges of the two-edge rule (from the plan of the flip back, which has the same outline and
    the same ribbon), and whether each shared one is a mismatch now. Used in movie mode, where
    the sampler has already flipped."""
    status, plan = state.flip_plan(new_centre)
    if plan is None:
        raise RuntimeError(f"No hexagon at the new centre {new_centre}: the flip cannot be read back.")
    healed, created = [], []
    for e in toggled_edges(state, plan):
        on_edge = state.edge_tiles.get(e, ())
        if len(on_edge) != 2:
            continue
        bad = pair_kind(energy.tile(state, on_edge[0]), energy.tile(state, on_edge[1]), e)
        (created if bad else healed).append(e)
    return healed, created


def outline_dots(state, tiles):
    """[[slot, status, tiles meeting]] for the corners of the given tiles (the seven vertices
    of a hexagon just flipped), by slot."""
    corners = set()
    for s in tiles:
        corners.update(state.tile_corners[s])
    out = []
    for v in sorted(corners):
        slot = state.vert_slot.get(v)
        if slot is None:
            continue
        out.append([slot, int(state.flip_plan(v)[0]), len(state.vert_tiles[v])])
    return out


def movie_row(state, energy, names, attempt, old_centre, new_centre, delta, slot):
    """The compact row of one accepted flip (state AFTER the flip)."""
    tiles = sorted(state.vert_tiles[new_centre])
    healed, created = changes_after_flip(state, energy, new_centre)
    if len(created) - len(healed) != delta:
        raise AssertionError(f"Flip at {old_centre}: the two edges give {len(created) - len(healed)}, "
                             f"the sampler {delta}.")
    return [attempt, slot, list(new_centre), delta,
            [[s, list(state.tile_base[s])] for s in tiles],
            [paper_arrows(energy.tile(state, s)) for s in tiles],
            names.apply(healed, created),
            outline_dots(state, tiles)]


__all__ = ["MismatchNames", "paper_arrows", "changes_after_flip", "changes_of", "check_strip", "hexagon_edges",
           "movie_row", "outline_dots", "strip_delta", "tiles_after"]
