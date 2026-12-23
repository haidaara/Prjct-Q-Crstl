"""Independent checks and censuses of a TilingState. Everything here recounts from the tiles.

Nothing in this module is used by the flip itself; it exists so that the fast local updates
of ``state.py`` can be compared with a slow recount at any time.
"""

from collections import Counter
from math import pi, sin

from .state import E_PAR, FlipStatus, TilingState, is_thick, project, step

# Vertex types of the Penrose rhombus tiling by (number of edges, number of double arrows),
# with their frequencies per vertex of the infinite tiling (Steurer and Deloudi, Fig. 1.7,
# as read by the References thread, brain-map/07; names of de Bruijn 1981, Fig. 7).
TAU = (1 + 5 ** 0.5) / 2
VERTEX_TYPES = {
    (3, 1): ("D", TAU ** -2),
    (5, 2): ("J", TAU ** -3),
    (3, 3): ("Q", TAU ** -4),
    (4, 4): ("K", TAU ** -5),
    (5, 5): ("S", TAU ** -5 / 5 ** 0.5),
    (7, 2): ("S3", TAU ** -6),
    (6, 1): ("S4", TAU ** -7),
    (5, 0): ("S5", TAU ** -7 / 5 ** 0.5),
}


def rebuilt_tables(state):
    """Vertex, edge and face tables recomputed from the tile list, as comparable sets."""
    faces, vert_tiles, edge_tiles = {}, {}, {}
    for serial in range(len(state.tile_base)):
        if not state.tile_present[serial]:
            continue
        base, i, j = state.face(serial)
        faces[(base, i, j)] = serial
        corners = state.corners_of(base, i, j)
        for vertex in corners:
            vert_tiles.setdefault(vertex, set()).add(serial)
        for edge in ((corners[0], i), (corners[0], j), (corners[2], i), (corners[1], j)):
            edge_tiles.setdefault(edge, set()).add(serial)
    return faces, vert_tiles, edge_tiles


def check_tables(state):
    """Raise AssertionError unless the incrementally kept tables equal a full recount."""
    faces, vert_tiles, edge_tiles = rebuilt_tables(state)
    assert faces == state.faces, "face table differs from recount"
    assert {v: set(t) for v, t in state.vert_tiles.items()} == vert_tiles, "vertex table differs"
    assert all(len(t) == len(set(t)) for t in state.vert_tiles.values()), "repeated tile at a vertex"
    assert {e: set(t) for e, t in state.edge_tiles.items()} == edge_tiles, "edge table differs"
    assert set(state.slot_vert) == set(vert_tiles) and len(state.slot_vert) == len(vert_tiles), "slots"
    assert all(state.vert_slot[v] == s for s, v in enumerate(state.slot_vert)), "slot index"
    for serial in range(len(state.tile_base)):
        if state.tile_present[serial]:
            assert state.tile_corners[serial] == state.corners_of(*state.face(serial)), "corner cache"


def corner_angle(i, j, si, sj):
    """Angle between the edges si*e_i and sj*e_j in units of 36 degrees (1, 2, 3 or 4)."""
    d = (j - i) % 5
    units = 2 * min(d, 5 - d)
    return units if si * sj > 0 else 5 - units


def angle_sum(state, vertex):
    """Sum of the tile angles at a vertex in units of 36 degrees (10 = closed, no overlap)."""
    total = 0
    for serial in state.vert_tiles[vertex]:
        k = state.tile_corners[serial].index(vertex)
        total += corner_angle(state.tile_i[serial], state.tile_j[serial], 1 - 2 * (k & 1), 1 - (k & 2))
    return total


def is_closed(state, vertex):
    """True when every edge at the vertex has a tile on both sides."""
    for family, sign in state.edges_at(vertex):
        low = vertex if sign > 0 else step(vertex, family, -1)
        if state._reduce:
            low = state._reduce(low)
        if len(state.edge_tiles[(low, family)]) != 2:
            return False
    return True


def side_of_edge(state, serial, edge):
    """+1 or -1: on which side of the edge (low, family) the tile lies, from integers alone.

    The tile with families (a, b) on an edge of family a extends from it along +e_b or -e_b.
    The side is the sign of the cross product of e_a with that direction; the sign of
    e_a x e_b is + when (b - a) mod 5 is 1 or 2 (a mirror of the picture flips every sign).
    """
    low, family = edge
    i, j = state.tile_i[serial], state.tile_j[serial]
    other = j if family == i else i
    corner = state.tile_corners[serial].index(low)
    bit = (corner & 1) if other == i else (corner >> 1)
    direction = 1 - 2 * bit
    return direction if (other - family) % 5 in (1, 2) else -direction


def corner_sector(i, j, si, sj):
    """The 36-degree slots (numbers 0..9 round the vertex) that a tile corner covers.

    The ray +e_a lies at slot boundary 2a, the ray -e_a at 2a + 5 (the mirror of the picture
    reverses the sense of rotation for every tile alike). The corner covers the slots between
    its two rays, the short way round.
    """
    a = (2 * i + (0 if si > 0 else 5)) % 10
    b = (2 * j + (0 if sj > 0 else 5)) % 10
    width = (b - a) % 10
    if width > 5:
        a, width = b, 10 - width
    return frozenset((a + k) % 10 for k in range(width))


def vertex_sectors(state, vertex):
    """Slots covered at a vertex, or AssertionError when two tile corners overlap there."""
    covered = {}
    for serial in state.vert_tiles[vertex]:
        k = state.tile_corners[serial].index(vertex)
        sector = corner_sector(state.tile_i[serial], state.tile_j[serial], 1 - 2 * (k & 1), 1 - (k & 2))
        for slot in sector:
            other = covered.setdefault(slot, serial)
            assert other == serial, f"tiles {other} and {serial} overlap at vertex {vertex}"
    return covered


def check_plane_overlap(state, tolerance=1e-9):
    """Overlap test in the plane, for tilings with an open rim (not periodic cells).

    The integer checks are local: they look at one edge or one vertex. Two tiles that share
    no vertex can still lie on top of each other when a patch wraps round (for example round
    a pore). This test projects the tiles and compares every pair whose centres are closer
    than two edges and that share no vertex, with the separating-axis test for convex
    polygons. Pairs that share a vertex are covered by the sector test.
    """
    cells, polygons = {}, {}
    for serial in range(len(state.tile_base)):
        if not state.tile_present[serial]:
            continue
        base, i, j = state.face(serial)
        x0, y0 = project(base)
        (ax, ay), (bx, by) = E_PAR[i], E_PAR[j]
        polygon = ((x0, y0), (x0 + ax, y0 + ay), (x0 + ax + bx, y0 + ay + by), (x0 + bx, y0 + by))
        cx, cy = x0 + (ax + bx) / 2, y0 + (ay + by) / 2
        polygons[serial] = (polygon, (i, j), cx, cy)
        cells.setdefault((int(cx // 2), int(cy // 2)), []).append(serial)
    for (gx, gy), members in cells.items():
        nearby = [t for dx in (-1, 0, 1) for dy in (-1, 0, 1) for t in cells.get((gx + dx, gy + dy), ())]
        for first in members:
            polygon_a, families_a, ax, ay = polygons[first]
            corners_a = set(state.tile_corners[first])
            for second in nearby:
                if second <= first:
                    continue
                polygon_b, families_b, bx, by = polygons[second]
                if (ax - bx) ** 2 + (ay - by) ** 2 >= 4 or corners_a & set(state.tile_corners[second]):
                    continue
                separated = False
                for family in set(families_a + families_b):
                    nx, ny = -E_PAR[family][1], E_PAR[family][0]
                    pa = [x * nx + y * ny for x, y in polygon_a]
                    pb = [x * nx + y * ny for x, y in polygon_b]
                    if max(pa) <= min(pb) + tolerance or max(pb) <= min(pa) + tolerance:
                        separated = True
                        break
                assert separated, f"tiles {first} and {second} overlap in the plane"


def check_fan(state, vertex):
    """At a closed vertex the tiles form one ring: each ray is shared by two tiles, and walking
    from tile to tile across the rays visits every tile once."""
    rays = {}
    for serial in state.vert_tiles[vertex]:
        k = state.tile_corners[serial].index(vertex)
        for ray in ((state.tile_i[serial], 1 - 2 * (k & 1)), (state.tile_j[serial], 1 - (k & 2))):
            rays.setdefault(ray, []).append(serial)
    assert all(len(t) == 2 for t in rays.values()), f"vertex {vertex}: a ray without two tiles"
    tiles = state.vert_tiles[vertex]
    seen, frontier = {tiles[0]}, [tiles[0]]
    while frontier:
        current = frontier.pop()
        for pair in rays.values():
            if current in pair:
                for other in pair:
                    if other not in seen:
                        seen.add(other)
                        frontier.append(other)
    assert len(seen) == len(tiles) == len(rays), f"vertex {vertex}: the tiles do not form one ring"


def check_edge_to_edge(state):
    """Edge-to-edge contact without overlap, checked locally, from the integers alone.

    "Locally": one edge or one vertex at a time. Tiles that share no vertex are not compared
    here; for open patches ``check_plane_overlap`` does that in the plane.

    Every edge carries one or two tiles, and two tiles on an edge lie on opposite sides of
    it. At every vertex the corners of its tiles cover pairwise different 36-degree slots
    (no two tiles overlap there, whether or not they share an edge). A vertex whose edges all
    carry two tiles has all ten slots covered and its tiles form one ring. In a periodic cell
    without pores every edge carries two tiles and vertices = tiles, edges = 2 x tiles
    (Euler on the torus), and no tile meets its own image. A periodic cell also holds exactly
    |u_i v_j - u_j v_i| tiles of each orientation (pores counted), which rules out a second
    layer of tiles over the first.
    """
    whole = state.periods is not None and all(state.tile_present)
    for edge, tiles in state.edge_tiles.items():
        assert 1 <= len(tiles) <= 2, f"edge {edge} carries {len(tiles)} tiles"
        if len(tiles) == 2:
            assert side_of_edge(state, tiles[0], edge) != side_of_edge(state, tiles[1], edge), \
                f"tiles {tiles} lie on the same side of edge {edge} (overlap)"
        elif whole:
            raise AssertionError(f"open edge {edge} in a periodic cell")
    if state.periods is not None:
        for serial in range(len(state.tile_base)):
            if state.tile_present[serial]:
                assert len(set(state.tile_corners[serial])) == 4, "a tile meets its own image"
        # One layer only. The cell's area fixes how many tiles of each orientation it holds:
        # |u_i v_j - u_j v_i| for the pair (i, j), pores counted. A second sheet lying over
        # the first shares no vertex with it and passes every local test; this count does not.
        u, v = state.periods
        counted = {}
        for serial in range(len(state.tile_base)):
            pair = (state.tile_i[serial], state.tile_j[serial])
            counted[pair] = counted.get(pair, 0) + 1
        for i in range(5):
            for j in range(i + 1, 5):
                expected = abs(u[i] * v[j] - u[j] * v[i])
                assert counted.get((i, j), 0) == expected, \
                    f"{counted.get((i, j), 0)} tiles of orientation {(i, j)}, the cell holds {expected}"
    for vertex in state.slot_vert:
        covered = len(vertex_sectors(state, vertex))
        if is_closed(state, vertex):
            assert covered == 10, f"closed vertex {vertex} covers {covered} x 36 degrees"
            check_fan(state, vertex)
        else:
            assert covered < 10, f"open vertex {vertex} is covered all round"
    if whole:
        assert state.n_vertices == state.n_tiles, "vertices != tiles in a periodic cell"
        assert len(state.edge_tiles) == 2 * state.n_tiles, "edges != 2 x tiles in a periodic cell"


def validate_import(state):
    """What a loader runs before it hands out a state. Raises ValueError.

    One lift (no two vertices differing by a multiple of (1,1,1,1,1)), edge-to-edge contact
    without overlap at every edge and vertex, and, for a tiling with an open rim, no overlap
    in the plane between tiles that share no vertex. A file that fails is refused, not repaired.
    """
    check_single_lift(state)
    try:
        check_edge_to_edge(state)
        if state.periods is None:
            check_plane_overlap(state)
    except AssertionError as error:
        raise ValueError(f"Not a valid tiling: {error}") from None


def check_start(state):
    """What a sampler runs on its start state. Raises ValueError for an empty state and for
    one that fails ``full_check`` (tiles that overlap, tables that do not belong to the
    tiles): from such a start every number of a run would be wrong without a sign of it."""
    if not state.faces:
        raise ValueError("The start state has no tiles.")
    try:
        full_check(state)
    except AssertionError as error:
        raise ValueError(f"The start state is not a valid tiling: {error}") from None


def orientation_counts(state):
    """Number of present tiles for each of the ten family pairs (i, j)."""
    counts = Counter((i, j) for (_, i, j) in state.faces)
    return {(i, j): counts.get((i, j), 0) for i in range(5) for j in range(i + 1, 5)}


def shape_counts(state):
    thick = sum(1 for (_, i, j) in state.faces if is_thick(i, j))
    return {"thick": thick, "thin": state.n_tiles - thick}


def total_area(state):
    """Area in units of the squared edge: thick sin 72, thin sin 36."""
    shapes = shape_counts(state)
    return shapes["thick"] * sin(2 * pi / 5) + shapes["thin"] * sin(pi / 5)


def index_histogram(state):
    return dict(sorted(Counter(state.index(v) for v in state.slot_vert).items()))


def outside_four_levels(state):
    """Vertices whose index is not 1, 2, 3 or 4 (a flip that left the four-level ensemble)."""
    return sum(1 for v in state.slot_vert if not 1 <= state.index(v) <= 4)


def hexagon_census(state):
    """Three-fold closed vertices by hexagon shape, flips refused by each cause, tiles in none."""
    out = Counter()
    in_hexagon = set()
    for vertex in state.slot_vert:
        status, plan = state.flip_plan(vertex)
        if plan is None:
            out[status.name] += 1
            continue
        tiles = plan[0]
        thick = sum(1 for t in tiles if is_thick(state.tile_i[t], state.tile_j[t]))
        out["long" if thick == 2 else "short" if thick == 1 else f"thick{thick}"] += 1
        out[f"centre_index_{state.index(vertex)}"] += 1
        in_hexagon.update(tiles)
        if status is not FlipStatus.DONE:
            out[status.name] += 1
    out["hexagons"] = out["long"] + out["short"]
    out["tiles_in_no_hexagon"] = state.n_tiles - len(in_hexagon)
    return dict(out)


def vertex_type_census(state):
    """Closed vertices by (edges, double arrows). Needs a four-level tiling.

    A vertex is named by these two numbers only. Different rings of tiles with the same two
    numbers get the same name, so this census cannot tell a Penrose star from a foreign star
    that happens to share them. The census by full rings belongs to M2.

    A double arrow sits on every edge that ends at a vertex of index 1 or 4 (de Bruijn 1981,
    Sec. 5; Baake and Grimm pp. 298-299).
    """
    counts = Counter()
    for vertex in state.slot_vert:
        if not is_closed(state, vertex):
            counts["open"] += 1
            continue
        edges = state.edges_at(vertex)
        if state.index(vertex) in (1, 4):
            doubles = len(edges)
        else:
            doubles = sum(1 for family, sign in edges if state.index(vertex) + sign in (1, 4))
        name = VERTEX_TYPES.get((len(edges), doubles), (f"other{(len(edges), doubles)}", 0))[0]
        counts[name] += 1
    return dict(counts)


def single_arrow_violations(state):
    """Edges between an index-2 and an index-3 vertex whose two tiles disagree.

    Arrow-free form of the four-level energy of Tang and Jaric (their Sec. III A), from the
    lemma before Theorem 5.1 of de Bruijn 1981: at a single-arrow edge the two rhombi must
    both be acute or both obtuse at the same end. Returns the list of violated edges.
    Only meaningful when every index is 1..4. Kept here as a counting tool for the M1 tests;
    the energy model itself is M3.
    """
    bad = []
    for (low, family), tiles in state.edge_tiles.items():
        if len(tiles) != 2 or state.index(low) != 2:
            continue
        acute = []
        for serial in tiles:
            k = state.tile_corners[serial].index(low)
            angle = corner_angle(state.tile_i[serial], state.tile_j[serial], 1 - 2 * (k & 1), 1 - (k & 2))
            acute.append(angle < 2.5)
        if acute[0] != acute[1]:
            bad.append((low, family))
    return bad


def check_single_lift(state):
    """Refuse a tiling whose tiles do not agree on their shared corners as integers.

    Adding (1,1,1,1,1) to the label of one tile leaves the picture unchanged, because that
    vector projects to zero, but the tile then no longer shares its corners with its
    neighbours. Two different stored vertices that differ by a multiple of (1,1,1,1,1) would
    be drawn on the same point: that is the signature, and it needs no positions.
    In a periodic cell the same fault leaves open edges, which ``check_edge_to_edge`` refuses.
    """
    if state.periods is not None:
        return
    seen = {}
    for vertex in state.slot_vert:
        key = tuple(x - vertex[0] for x in vertex)
        other = seen.setdefault(key, vertex)
        if other != vertex:
            raise ValueError(
                f"Vertices {other} and {vertex} differ by a multiple of (1,1,1,1,1): "
                "the tiles do not lie in one lift. The file is refused, not repaired.")


def edge_kinds(state):
    """Every edge as 'shared', 'pore' or 'rim', from the tables alone.

    A pore tile keeps its serial number and its face, and no flip can move the outline of a
    pore (a hexagon that flips consists of present tiles and keeps its own outline). An edge
    with one tile is a pore edge when an absent tile's face has it, otherwise it is on the
    outer rim. Edges between two absent tiles are not listed.
    """
    pore_edges = set()
    for serial in range(len(state.tile_base)):
        if not state.tile_present[serial]:
            base, i, j = state.face(serial)
            corners = state.corners_of(base, i, j)
            pore_edges.update(((corners[0], i), (corners[0], j), (corners[2], i), (corners[1], j)))
    kinds = {}
    for edge, tiles in state.edge_tiles.items():
        kinds[edge] = "shared" if len(tiles) == 2 else "pore" if edge in pore_edges else "rim"
    return kinds


def full_check(state):
    check_tables(state)
    check_single_lift(state)
    check_edge_to_edge(state)
    if state.periods is None:
        check_plane_overlap(state)
