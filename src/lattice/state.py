"""M1 geometry core: a rhombus tiling stored as unit faces of the five-dimensional integer lattice.

Conventions (fixed here, see docs/m1/research-note.md):

* A vertex is a point n = (n0, ..., n4) of Z^5. Nothing else about a vertex is stored.
* A tile is a unit square face of Z^5: its lowest corner ``base`` and two edge families i < j.
  Its corners are base, base + e_i, base + e_j, base + e_i + e_j. The triple (base, i, j) is the
  tile's *face key*. It changes when the tile flips.
* A tile also has a *serial number* (its position in the tile lists), given once and never
  changed. Pins, pores, arrow states and tracking refer to the serial number.
* The vertex index is ``sum(n) + index_offset``. The offset is chosen once when a tiling is
  loaded or generated, so that a four-level tiling has indices 1, 2, 3, 4 (de Bruijn 1981,
  Sec. 5; Tang and Jaric 1990, Sec. III A). Labels are never refitted from positions.
* ``flip_count`` counts the moves carried out. A flip that is undone by its inverse counts as two.
  The order of the serials inside ``vert_tiles`` and ``edge_tiles`` entries has no meaning and is not
  restored by an inverse flip; no sampler may depend on it (it picks through ``slot_vert``).
* Positions are computed by projection (``project``), never stored.
* With periodic boundaries the two integer period vectors are part of the state. Vertices that
  differ by a period are one vertex, stored under one canonical representative.

A flip (de Bruijn's hexagon, the "simpleton" flip): a vertex c where exactly three tiles meet
and close up is the corner of a unit 3-cube spanned by three families i, j, k. The three tiles
are the three faces of the cube at c. The flip replaces them by the three opposite faces:
each tile moves by one lattice step along the family it does not contain, and c moves to the
opposite corner c' = c + s_i e_i + s_j e_j + s_k e_k, where s_a = +1 or -1 is the direction
of the edge that leaves c along family a.
"""

from __future__ import annotations

from copy import deepcopy
from enum import IntEnum
from math import cos, pi, sin

N_FAMILIES = 5

# Physical (parallel) space: same convention as the stored tilings (data/sample_example), edge length 1.
E_PAR = tuple((cos(2 * pi * a / 5), -sin(2 * pi * a / 5)) for a in range(5))
# Perpendicular space: Tang and Jaric Eq. 2.9 (unit vectors, no prefactor), mirrored in y in
# the same way as E_PAR so that the pair has the handedness of their Eqs. 2.5-2.7.
E_PERP = tuple((cos(4 * pi * a / 5), -sin(4 * pi * a / 5)) for a in range(5))


class FlipStatus(IntEnum):
    """Outcome of a flip request. The first value is the only one that changes the state."""

    DONE = 0
    NOT_THREEFOLD = 1  # the vertex does not have exactly three tiles
    OPEN = 2           # three tiles, but they do not close up (outline or pore edge)
    PINNED = 3         # one of the three tiles is frozen
    FORBIDDEN = 4      # a hard rule refuses the move (four-level rule or the rule hook)


def step(n, family, sign):
    """n + sign * e_family as a new tuple."""
    out = list(n)
    out[family] += sign
    return tuple(out)


def project(n, basis=E_PAR):
    """Project an integer point with one of the two bases above."""
    x = y = 0.0
    for value, (bx, by) in zip(n, basis):
        x += value * bx
        y += value * by
    return x, y


def is_thick(i, j):
    """Thick rhombus (72 degrees) when the two families are neighbours on the five-fold star."""
    return (j - i) % 5 in (1, 4)


class PeriodReducer:
    """Canonical representative of a point of Z^5 modulo the lattice spanned by u and v."""

    def __init__(self, u, v):
        u, v = tuple(int(x) for x in u), tuple(int(x) for x in v)
        if len(u) != 5 or len(v) != 5:
            raise ValueError("Period vectors need five integer components.")
        self.u, self.v = u, v
        c1 = next((c for c in range(5) if u[c] or v[c]), None)
        if c1 is None:
            raise ValueError("Period vectors are zero.")
        g, x, y = _extended_gcd(u[c1], v[c1])
        b1 = tuple(x * a + y * b for a, b in zip(u, v))            # b1[c1] = g > 0
        b2 = tuple((v[c1] // g) * a - (u[c1] // g) * b for a, b in zip(u, v))  # b2[c1] = 0
        c2 = next((c for c in range(5) if b2[c]), None)
        if c2 is None:
            raise ValueError("Period vectors are parallel.")
        if b2[c2] < 0:
            b2 = tuple(-a for a in b2)
        self.c1, self.c2, self.b1, self.b2 = c1, c2, b1, b2
        self.cell_index = b1[c1] * b2[c2]

    def __call__(self, n):
        b1, b2 = self.b1, self.b2
        q = n[self.c1] // b1[self.c1]
        if q:
            n = tuple(a - q * b for a, b in zip(n, b1))
        q = n[self.c2] // b2[self.c2]
        if q:
            n = tuple(a - q * b for a, b in zip(n, b2))
        return tuple(n)


def _extended_gcd(a, b):
    """g, x, y with x*a + y*b = g = gcd(a, b) > 0."""
    old_r, r, old_x, x, old_y, y = a, b, 1, 0, 0, 1
    while r:
        q = old_r // r
        old_r, r = r, old_r - q * r
        old_x, x = x, old_x - q * x
        old_y, y = y, old_y - q * y
    if old_r < 0:
        old_r, old_x, old_y = -old_r, -old_x, -old_y
    return old_r, old_x, old_y


class TilingState:
    """Integer state of a rhombus tiling with local flip updates."""

    def __init__(self, faces, periods=None, index_offset=0, four_level=False,
                 present=None, pinned=None, arrows=None, vertex_order=None, metadata=None):
        """``faces``: one (base, i, j) per serial number, base a 5-tuple of ints, i < j."""
        self.periods = None if periods is None else (tuple(periods[0]), tuple(periods[1]))
        self._reduce = None if periods is None else PeriodReducer(*self.periods)
        self.index_offset = int(index_offset)
        # Allowed index values (low, high), or None for no restriction. (1, 4) is the
        # four-level model; (1, 3) would be the binary tiling of Tang and Jaric Sec. VI C.
        self.index_range = None
        self.four_level = four_level
        self.rule = None          # optional hook: rule(state, c, c_new, tiles) -> bool
        self.metadata = dict(metadata or {})
        self.flip_count = 0

        count = len(faces)
        self.tile_base, self.tile_i, self.tile_j = [None] * count, [0] * count, [0] * count
        self.tile_present = [True] * count if present is None else [bool(x) for x in present]
        self.tile_pinned = [False] * count if pinned is None else [bool(x) for x in pinned]
        self.tile_arrow = [None] * count if arrows is None else list(arrows)
        if not (len(self.tile_present) == len(self.tile_pinned) == len(self.tile_arrow) == count):
            raise ValueError("Per-tile lists differ in length.")
        self.tile_corners = [None] * count

        self.faces = {}        # face key -> serial (present tiles only)
        self.vert_tiles = {}   # vertex -> serials of the present tiles that touch it
        self.edge_tiles = {}   # (lower endpoint, family) -> serials of the present tiles on it
        self.slot_vert = []    # vertex slots: the list a sampler picks from
        self.vert_slot = {}

        reduce = self._reduce
        for serial, (base, i, j) in enumerate(faces):
            base = tuple(int(x) for x in base)
            if len(base) != 5 or not 0 <= i < j < 5:
                raise ValueError(f"Tile {serial}: bad face {(base, i, j)}.")
            self.tile_base[serial] = reduce(base) if reduce else base
            self.tile_i[serial], self.tile_j[serial] = int(i), int(j)
            if self.tile_present[serial]:
                self._insert(serial)
        if vertex_order is not None:
            order = [tuple(v) for v in vertex_order]
            if len(order) != len(self.slot_vert) or set(order) != set(self.slot_vert):
                raise ValueError("vertex_order does not list the vertices of the tiling.")
            self.slot_vert = order
            self.vert_slot = {v: s for s, v in enumerate(order)}

    @property
    def four_level(self):
        return self.index_range == (1, 4)

    @four_level.setter
    def four_level(self, value):
        if value and self.periods is not None and (sum(self.periods[0]) or sum(self.periods[1])):
            raise ValueError("Period vectors whose components do not add to zero change the index "
                             "from one image to the next: four levels cannot be promised.")
        self.index_range = (1, 4) if value else None

    def canonical(self, vertex):
        """The stored name of a vertex given by any of its periodic images.

        Raises ValueError when the point is not a vertex of the tiling.
        """
        vertex = tuple(vertex)
        if vertex not in self.vert_tiles:
            if self._reduce:
                vertex = self._reduce(vertex)
            if vertex not in self.vert_tiles:
                raise ValueError(f"{vertex} is not a vertex of this tiling.")
        return vertex

    # ------------------------------------------------------------------ geometry of one tile
    def corners_of(self, base, i, j):
        """Canonical corners in the order (0,0), (1,0), (0,1), (1,1) of (step i, step j)."""
        bi = step(base, i, 1)
        bj = step(base, j, 1)
        bij = step(bi, j, 1)
        reduce = self._reduce
        if reduce:
            return (base, reduce(bi), reduce(bj), reduce(bij))
        return (base, bi, bj, bij)

    def face(self, serial):
        return self.tile_base[serial], self.tile_i[serial], self.tile_j[serial]

    def index(self, vertex):
        return sum(vertex) + self.index_offset

    # ------------------------------------------------------------------ table maintenance
    def _insert(self, serial):
        base, i, j = self.face(serial)
        key = (base, i, j)
        if key in self.faces:
            raise ValueError(f"Face {key} is used twice (tiles {self.faces[key]} and {serial}).")
        self.faces[key] = serial
        corners = self.corners_of(base, i, j)
        self.tile_corners[serial] = corners
        for vertex in corners:
            tiles = self.vert_tiles.get(vertex)
            if tiles is None:
                self.vert_tiles[vertex] = [serial]
                self.vert_slot[vertex] = len(self.slot_vert)
                self.slot_vert.append(vertex)
            else:
                tiles.append(serial)
        for edge in ((corners[0], i), (corners[0], j), (corners[2], i), (corners[1], j)):
            self.edge_tiles.setdefault(edge, []).append(serial)

    def _remove(self, serial):
        base, i, j = self.face(serial)
        del self.faces[(base, i, j)]
        corners = self.tile_corners[serial]
        for vertex in corners:
            tiles = self.vert_tiles[vertex]
            tiles.remove(serial)
            if not tiles:
                del self.vert_tiles[vertex]
                slot = self.vert_slot.pop(vertex)
                last = self.slot_vert.pop()
                if last != vertex:
                    self.slot_vert[slot] = last
                    self.vert_slot[last] = slot
        for edge in ((corners[0], i), (corners[0], j), (corners[2], i), (corners[1], j)):
            tiles = self.edge_tiles[edge]
            tiles.remove(serial)
            if not tiles:
                del self.edge_tiles[edge]

    # ------------------------------------------------------------------ pores and pins
    def remove_tile(self, serial):
        """Make a tile part of a pore. It keeps its serial number and its last face key."""
        if self.tile_present[serial]:
            self._remove(serial)
            self.tile_present[serial] = False

    def restore_tile(self, serial):
        if not self.tile_present[serial]:
            self.tile_present[serial] = True
            self._insert(serial)

    def pin(self, serial, pinned=True):
        self.tile_pinned[serial] = bool(pinned)

    # ------------------------------------------------------------------ the flip
    def flip_plan(self, c):
        """Decide whether the vertex c can flip, without changing anything.

        c may be given by any periodic image. Returns (status, plan). plan is None for
        NOT_THREEFOLD and OPEN; otherwise (tiles, signs, c_new, c) with signs =
        {family: +1 or -1} and c, c_new in their stored form. A plan is a description, not a
        permit: only ``flip`` and ``flip_counted`` change the state, and they decide afresh.
        """
        tiles = self.vert_tiles.get(c)
        if tiles is None:
            c = self.canonical(c)
            tiles = self.vert_tiles[c]
        if len(tiles) != 3:
            return FlipStatus.NOT_THREEFOLD, None
        signs = {}
        for serial in tiles:
            k = self.tile_corners[serial].index(c)
            si, sj = 1 - 2 * (k & 1), 1 - (k & 2)
            i, j = self.tile_i[serial], self.tile_j[serial]
            if signs.setdefault(i, si) != si or signs.setdefault(j, sj) != sj:
                return FlipStatus.OPEN, None
        if len(signs) != 3:
            return FlipStatus.OPEN, None
        c_new = list(c)
        for family, sign in signs.items():
            c_new[family] += sign
        c_new = tuple(c_new)
        if self._reduce:
            c_new = self._reduce(c_new)
        plan = (tuple(tiles), signs, c_new, c)
        pinned = self.tile_pinned
        if pinned[tiles[0]] or pinned[tiles[1]] or pinned[tiles[2]]:
            return FlipStatus.PINNED, plan
        allowed = self.index_range
        if allowed is not None and not allowed[0] <= sum(c_new) + self.index_offset <= allowed[1]:
            return FlipStatus.FORBIDDEN, plan
        if self.rule is not None and not self.rule(self, c, c_new, plan[0]):
            return FlipStatus.FORBIDDEN, plan
        return FlipStatus.DONE, plan

    def can_flip(self, c):
        return self.flip_plan(c)[0]

    def flip(self, c):
        """Flip the hexagon centred on vertex c. Returns (status, new centre or None).

        A refused move leaves the state untouched. The new centre takes the vertex slot of
        the old one, and flipping the new centre is the inverse move.
        """
        status, plan = self.flip_plan(c)
        if status is not FlipStatus.DONE:
            return status, None
        self._apply_plan(plan)
        return status, plan[2]

    def _apply_plan(self, plan):
        """Carry out a plan made by ``flip_plan`` in this same call. Not for outside use:
        a plan kept across other changes may no longer be valid."""
        tiles, signs, c_new, c = plan
        faces, vert_tiles, edge_tiles = self.faces, self.vert_tiles, self.edge_tiles
        reduce = self._reduce
        # Everything is decided before the first change, so a refused move leaves no trace.
        moved = []
        for serial in tiles:
            base, i, j = self.tile_base[serial], self.tile_i[serial], self.tile_j[serial]
            k = next(f for f in signs if f != i and f != j)
            new_base = step(base, k, signs[k])
            if reduce:
                new_base = reduce(new_base)
            if (new_base, i, j) in faces:
                raise RuntimeError(f"Flip at {c} would put two tiles on face {(new_base, i, j)}; "
                                   "nothing was changed.")
            moved.append((serial, base, new_base, i, j))
        if c_new in vert_tiles:
            raise RuntimeError(f"Flip at {c} would land on the existing vertex {c_new}; "
                               "nothing was changed.")
        for serial, base, new_base, i, j in moved:
            del faces[(base, i, j)]
            corners = self.tile_corners[serial]
            for vertex in corners:
                vert_tiles[vertex].remove(serial)
            for edge in ((corners[0], i), (corners[0], j), (corners[2], i), (corners[1], j)):
                on_edge = edge_tiles[edge]
                on_edge.remove(serial)
                if not on_edge:
                    del edge_tiles[edge]
        for serial, base, new_base, i, j in moved:
            faces[(new_base, i, j)] = serial
            self.tile_base[serial] = new_base
            corners = self.corners_of(new_base, i, j)
            self.tile_corners[serial] = corners
            for vertex in corners:
                at_vertex = vert_tiles.get(vertex)
                if at_vertex is None:
                    vert_tiles[vertex] = [serial]
                else:
                    at_vertex.append(serial)
            for edge in ((corners[0], i), (corners[0], j), (corners[2], i), (corners[1], j)):
                on_edge = edge_tiles.get(edge)
                if on_edge is None:
                    edge_tiles[edge] = [serial]
                else:
                    on_edge.append(serial)
        del vert_tiles[c]
        slot = self.vert_slot.pop(c)
        self.slot_vert[slot] = c_new
        self.vert_slot[c_new] = slot
        self.flip_count += 1

    def flip_counted(self, c):
        """Flip c and report how the number of places that can flip changed.

        Returns (status, new centre or None, change). Only the centre and the six outline
        vertices of the hexagon can change their answer, so the change is counted there.
        A sampler that picks from the list of flippable places needs n_old / n_new
        (Newman and Barkema Sec. 2.3); n_new = n_old + change.
        """
        status, plan = self.flip_plan(c)
        if status is not FlipStatus.DONE:
            return status, None, 0
        outline = set()
        for serial in plan[0]:
            outline.update(self.tile_corners[serial])
        outline.discard(plan[3])
        done = FlipStatus.DONE
        before = 1 + sum(1 for v in outline if self.flip_plan(v)[0] is done)
        self._apply_plan(plan)
        after = sum(1 for v in outline if self.flip_plan(v)[0] is done)
        after += self.flip_plan(plan[2])[0] is done
        return status, plan[2], after - before

    def count_flippable(self):
        done = FlipStatus.DONE
        return sum(1 for v in self.slot_vert if self.flip_plan(v)[0] is done)

    # ------------------------------------------------------------------ queries
    @property
    def n_tiles(self):
        return len(self.faces)

    @property
    def n_vertices(self):
        return len(self.slot_vert)

    def flippable_vertices(self):
        """All vertices whose flip would be carried out now (slot order)."""
        return [v for v in self.slot_vert if self.flip_plan(v)[0] is FlipStatus.DONE]

    def neighbours(self, serial):
        """Tiles sharing an edge with this tile, in the order of its four edges."""
        corners, i, j = self.tile_corners[serial], self.tile_i[serial], self.tile_j[serial]
        out = []
        for edge in ((corners[0], i), (corners[0], j), (corners[2], i), (corners[1], j)):
            out.extend(t for t in self.edge_tiles[edge] if t != serial)
        return out

    def edges_at(self, vertex):
        """{(family, sign)} of the edges that leave a vertex (any periodic image)."""
        vertex = self.canonical(vertex)
        out = set()
        for serial in self.vert_tiles[vertex]:
            k = self.tile_corners[serial].index(vertex)
            out.add((self.tile_i[serial], 1 - 2 * (k & 1)))
            out.add((self.tile_j[serial], 1 - (k & 2)))
        return out

    def tile_polygon(self, serial):
        """Corner positions in cyclic order, computed from the integers (not reduced)."""
        base, i, j = self.face(serial)
        bi = step(base, i, 1)
        return [project(base), project(bi), project(step(bi, j, 1)), project(step(base, j, 1))]

    def signature(self):
        """Everything that defines the state, as plain comparable data."""
        return {
            "periods": self.periods,
            "index_offset": self.index_offset,
            "index_range": self.index_range,
            "faces": [self.face(t) for t in range(len(self.tile_base))],
            "present": list(self.tile_present),
            "pinned": list(self.tile_pinned),
            "arrows": list(self.tile_arrow),
            "vertex_order": list(self.slot_vert),
        }

    def face_set(self):
        return set(self.faces)

    def copy(self):
        sig = self.signature()
        new = TilingState(sig["faces"], periods=sig["periods"], index_offset=sig["index_offset"],
                          present=sig["present"], pinned=sig["pinned"],
                          arrows=sig["arrows"], vertex_order=sig["vertex_order"],
                          metadata=deepcopy(self.metadata))
        new.index_range = self.index_range
        new.rule = self.rule
        new.flip_count = self.flip_count
        return new
