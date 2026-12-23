"""Lists of the flips that are possible now, sorted by what they cost (M4).

A rejection-free sampler needs, in every state, the set of vertices whose flip would be carried
out and the energy change of each (Bortz, Kalos and Lebowitz 1975; Newman and Barkema
Sec. 10.3.2). ``FlipClasses`` keeps one list per energy change and repairs the lists after a
flip instead of rescanning the tiling.

Which entries can change. Whether a vertex can flip, and at what cost, is decided by the three
tiles of its hexagon and by the tiles across the six outline edges of that hexagon. A flip
moves three tiles and leaves its own outline where it was. So an answer can change only at a
vertex that is a corner of one of the three moved tiles (before or after the move) or of one of
the tiles that share an edge with them. ``flip`` re-examines exactly those vertices, about
twenty. ``check`` compares the lists with a full rescan; the tests call it after every flip.

A rule hook on the state (``state.rule``) can depend on anything, so the lists cannot be kept
for such a state and the constructor refuses it. Pins are read when a vertex is examined: after
pinning or unpinning tiles by hand, call ``rebuild``.
"""

from __future__ import annotations

import math

from ..energy.matching_rules import four_level_delta
from ..lattice.arguments import need
from ..lattice.state import FlipStatus

DONE = FlipStatus.DONE
INF = math.inf


def delta_function(energy):
    """delta(state, c, plan) for an allowed flip: the fast two-edge count for index arrows,
    the general twelve-edge count of the energy object otherwise."""
    if getattr(energy, "source", None) == "index" and hasattr(energy, "weights"):
        return lambda state, c, plan: four_level_delta(energy, state, plan)
    return lambda state, c, plan: energy.flip_delta(state, c)


class FlipClasses:
    """{energy change: [vertices]} for every flip that would be carried out now."""

    def __init__(self, state, energy):
        if state.rule is not None:
            raise ValueError("A state with a rule hook cannot keep class lists: the hook may "
                             "depend on tiles far from the flip.")
        self.state = state
        self.energy = energy
        self._delta = delta_function(energy)
        self.members = {}     # delta -> list of vertices
        self.where = {}       # vertex -> (delta, position in its list)
        self.rebuild()

    # -- examining one vertex
    def classify(self, vertex):
        """Energy change of the flip at this vertex, or None when no flip would happen."""
        status, plan = self.state.flip_plan(vertex)
        if status is not DONE:
            return None
        delta = self._delta(self.state, vertex, plan)
        return None if delta is None or delta == INF else delta

    def rebuild(self):
        self.members.clear()
        self.where.clear()
        for vertex in self.state.slot_vert:
            delta = self.classify(vertex)
            if delta is not None:
                self._add(vertex, delta)

    def _add(self, vertex, delta):
        members = self.members.get(delta)
        if members is None:
            members = self.members[delta] = []
        self.where[vertex] = (delta, len(members))
        members.append(vertex)

    def _discard(self, vertex):
        entry = self.where.pop(vertex, None)
        if entry is None:
            return
        delta, position = entry
        members = self.members[delta]
        last = members.pop()
        if last != vertex:
            members[position] = last
            self.where[last] = (delta, position)

    # -- the move
    def flip(self, vertex):
        """Carry out the flip at a listed vertex and repair the lists.

        Returns (delta, new centre). Raises KeyError for a vertex that is not listed and
        RuntimeError if the core refuses the move; in both cases nothing has changed.
        """
        state = self.state
        delta, _ = self.where[vertex]
        status, plan = state.flip_plan(vertex)
        if status is not DONE:
            raise RuntimeError(f"Listed vertex {vertex} cannot flip ({status.name}); lists are stale.")
        tiles = plan[0]
        corners = state.tile_corners
        touched = set()
        around = set(tiles)
        for serial in tiles:
            around.update(state.neighbours(serial))
        for serial in around:
            touched.update(corners[serial])
        status, new_centre = state.flip(vertex)
        if status is not DONE:
            raise RuntimeError(f"Flip at {vertex} was refused ({status.name}).")
        for serial in tiles:
            touched.update(corners[serial])
        touched.discard(vertex)
        self._discard(vertex)
        classify = self.classify
        where = self.where
        for v in touched:
            new = classify(v)
            old = where.get(v)
            if old is not None:
                if old[0] == new:
                    continue
                self._discard(v)
            if new is not None:
                self._add(v, new)
        return delta, new_centre

    # -- reading the lists
    @property
    def total(self):
        """Number of flips that would be carried out now (F in the notes)."""
        return len(self.where)

    def counts(self):
        return {delta: len(m) for delta, m in sorted(self.members.items()) if m}

    def check(self):
        """Raise AssertionError unless the lists equal a full rescan of the state."""
        fresh = {}
        for vertex in self.state.slot_vert:
            delta = self.classify(vertex)
            if delta is not None:
                fresh[vertex] = delta
        kept = {v: d for v, (d, _) in self.where.items()}
        assert kept == fresh, "class lists differ from a rescan"
        for delta, members in self.members.items():
            for position, v in enumerate(members):
                assert self.where[v] == (delta, position), "position table is wrong"
        assert sum(len(m) for m in self.members.values()) == len(self.where)

    # The lists alone do not fix the path of a run. ``flip`` meets the vertices to re-examine in
    # an order that follows from the order of the tiles in the state's vertex and edge tables,
    # and that order (which depends on the flips made so far) decides where a vertex enters its
    # list. A state rebuilt from a file has the tables in serial order, so a restored run drew
    # other members after a while (acceptance gate G15). Both orders are therefore stored.
    def save_order(self):
        state = self.state
        return {"vertices": [list(state.vert_tiles[v]) for v in state.slot_vert],
                "edges": [[list(low), family, list(tiles)] for (low, family), tiles in state.edge_tiles.items()
                          if len(tiles) == 2]}

    def load_order(self, data):
        state = self.state
        need(data, ("vertices", "edges"), "The table order of the checkpoint")
        if len(data["vertices"]) != len(state.slot_vert):
            raise ValueError("The table order of the checkpoint does not belong to its state.")
        pairs = [(state.vert_tiles[v], tiles) for v, tiles in zip(state.slot_vert, data["vertices"])]
        pairs += [(state.edge_tiles.get((tuple(low), family), []), tiles) for low, family, tiles in data["edges"]]
        for present, stored in pairs:
            if sorted(present) != sorted(stored):
                raise ValueError("The table order of the checkpoint does not belong to its state.")
            present[:] = stored

    def save(self):
        return [[delta, [list(v) for v in members]] for delta, members in sorted(self.members.items())]

    def load(self, data):
        self.members.clear()
        self.where.clear()
        for delta, members in data:
            for v in members:
                self._add(tuple(v), delta)


__all__ = ["FlipClasses", "delta_function"]
