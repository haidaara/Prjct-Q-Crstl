"""Unit tests of the M1 geometry core (src/lattice). Run: python -m pytest tests/m1 -q"""
import copy
import json
import random
import sys
from collections import Counter
from fractions import Fraction
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from src.lattice import checks  # noqa: E402
from src.lattice.approximant import (SingularGrid, approximant_faces, expected_tile_count,  # noqa: E402
                                     fibonacci_cell, make_approximant, period_vectors)
from src.lattice.json_io import (LEGACY_TOLERANCE, from_legacy, from_native, provenance,  # noqa: E402
                                 to_legacy, to_native)
from src.lattice.state import (E_PAR, E_PERP, FlipStatus, PeriodReducer, TilingState,  # noqa: E402
                               project, step)

REFERENCE = ROOT / "data/sample_example/processed/penrose_tiling_energy_initialized.json"


@pytest.fixture(scope="module")
def reference_data():
    return json.loads(REFERENCE.read_text(encoding="utf-8"))


@pytest.fixture()
def reference(reference_data):
    return from_legacy(reference_data)


def random_walk(state, rng, picks):
    """Uniform picks over the vertex slots, as in Tang and Jaric Sec. VI A. Returns the counts."""
    counts = Counter()
    slots = state.slot_vert
    for _ in range(picks):
        status, _ = state.flip(slots[rng.randrange(len(slots))])
        counts[status.name] += 1
    return counts


# ------------------------------------------------------------------ worked example by hand
def hand_hexagon():
    """Long hexagon round the origin: edges +e0, -e1, -e4 leave the centre (research note, 3.1)."""
    return TilingState([((0, -1, 0, 0, 0), 0, 1), ((0, 0, 0, 0, -1), 0, 4), ((0, -1, 0, 0, -1), 1, 4)],
                       index_offset=3)


def test_hand_example_flip_and_inverse():
    state = hand_hexagon()
    origin = (0, 0, 0, 0, 0)
    before = state.signature()
    assert checks.angle_sum(state, origin) == 10 and state.edges_at(origin) == {(0, 1), (1, -1), (4, -1)}
    status, centre = state.flip(origin)
    assert status is FlipStatus.DONE and centre == (1, -1, 0, 0, -1)
    assert [state.face(t) for t in range(3)] == [
        ((0, -1, 0, 0, -1), 0, 1), ((0, -1, 0, 0, -1), 0, 4), ((1, -1, 0, 0, -1), 1, 4)]
    assert state.index(centre) == state.index(origin) - 1 == 2
    assert origin not in state.vert_tiles and state.slot_vert[state.vert_slot[centre]] == centre
    checks.full_check(state)
    status, back = state.flip(centre)
    assert status is FlipStatus.DONE and back == origin and state.signature() == before
    checks.full_check(state)


def test_hand_example_outline_is_unchanged():
    state = hand_hexagon()
    outline = set(state.slot_vert) - {(0, 0, 0, 0, 0)}
    state.flip((0, 0, 0, 0, 0))
    assert set(state.slot_vert) - {(1, -1, 0, 0, -1)} == outline
    assert all(state.can_flip(v) in (FlipStatus.NOT_THREEFOLD, FlipStatus.OPEN) for v in outline)


def test_projection_conventions():
    assert np.allclose(np.sum(E_PAR, axis=0), 0) and np.allclose(np.sum(E_PERP, axis=0), 0)
    assert np.allclose(project((1, 1, 1, 1, 1)), (0, 0))        # the invisible shift
    par, perp = np.array(E_PAR), np.array(E_PERP)
    assert np.allclose(par.T @ perp, 0)                           # the two planes are orthogonal
    assert np.allclose(par.T @ par, 2.5 * np.eye(2)) and np.allclose(perp.T @ perp, 2.5 * np.eye(2))
    from src.tilings.penrose_lift import PENROSE_PROJECTION
    assert np.allclose(PENROSE_PROJECTION.T, par)


# ------------------------------------------------------------------ reference tiling
def test_reference_counts(reference, reference_data):
    state = reference
    checks.full_check(state)
    offsets = reference_data["metadata"]["offsets"]
    assert abs(sum(offsets) - round(sum(offsets))) < 1e-12      # Penrose class (Socolar-Steinhardt Thm 4.1)
    assert (state.n_tiles, state.n_vertices, len(state.edge_tiles)) == (4406, 4582, 8987)
    assert checks.shape_counts(state) == {"thick": 2718, "thin": 1688}
    assert state.index_offset == 6 and state.four_level
    assert list(checks.index_histogram(state)) == [1, 2, 3, 4] and checks.outside_four_levels(state) == 0
    shared = Counter(state.index(low) for (low, _), tiles in state.edge_tiles.items() if len(tiles) == 2)
    assert (shared[1], shared[2], shared[3]) == (2165, 4331, 2141)
    assert checks.single_arrow_violations(state) == []
    census = checks.hexagon_census(state)
    assert (census["long"], census["short"], census["tiles_in_no_hexagon"]) == (1634, 624, 77)
    assert census["PINNED"] == 116 and len(state.flippable_vertices()) == 2142
    # long hexagons have centre index 2 or 3, short ones 1 or 4 (de Bruijn D and Q vertices)
    assert census["centre_index_2"] + census["centre_index_3"] == 1634


def test_reference_vertex_types(reference):
    census = checks.vertex_type_census(reference)
    closed = sum(n for name, n in census.items() if name != "open")
    assert not [name for name in census if name.startswith("other")]
    assert census["D"] == 1634 and census["Q"] == 624
    for name, frequency in checks.VERTEX_TYPES.values():
        expected = frequency * closed
        assert abs(census[name] - expected) < 4 * expected ** 0.5 + 0.02 * expected, name


def test_single_flip_costs(reference):
    state = reference
    state.tile_pinned = [False] * len(state.tile_pinned)
    flippable = state.flippable_vertices()
    assert len(flippable) == 2258
    costs = Counter()
    for vertex in flippable:
        _, centre = state.flip(vertex)
        costs[len(checks.single_arrow_violations(state))] += 1
        state.flip(centre)
    assert costs == {2: 2205, 1: 53}
    assert checks.single_arrow_violations(state) == []


def test_legacy_round_trip(reference, reference_data):
    out = to_legacy(reference)
    assert out["metadata"] == reference_data["metadata"]
    assert len(out["tiles"]) == len(reference_data["tiles"])
    worst = 0.0
    for old, new in zip(reference_data["tiles"], out["tiles"]):
        assert new["lattice_coords"] == old["lattice_coords"] and new["strips"] == old["strips"]
        assert set(new) == set(old)
        for key in old:
            if key in ("vertices", "center", "neighbors"):
                continue
            assert new[key] == old[key], key
        assert sorted(new["neighbors"]) == sorted(old["neighbors"])
        a, b = np.array(old["vertices"]), np.array(new["vertices"])
        distance = np.linalg.norm(a[:, None] - b[None], axis=2).min(axis=1).max()
        worst = max(worst, distance, np.linalg.norm(np.array(old["center"]) - new["center"]))
    assert worst <= LEGACY_TOLERANCE
    assert {k: sorted(v) for k, v in out["adjacency_graph"].items()} == \
           {k: sorted(v) for k, v in reference_data["adjacency_graph"].items()}
    again = from_legacy(out)
    assert again.signature() == reference.signature()


def test_flip_inverse_and_invariants(reference):
    state = reference
    rng = random.Random(7)
    orientations, area = checks.orientation_counts(state), checks.total_area(state)
    outline = {e for e, tiles in state.edge_tiles.items() if len(tiles) == 1}
    for _ in range(300):
        vertex = rng.choice(state.flippable_vertices()) if _ % 50 == 0 else None
        if vertex is None:
            continue
        before = state.signature()
        _, centre = state.flip(vertex)
        assert state.signature() != before
        state.flip(centre)
        assert state.signature() == before
    counts = random_walk(state, rng, 60000)
    assert counts["DONE"] > 10000
    checks.full_check(state)
    assert checks.orientation_counts(state) == orientations and checks.total_area(state) == area
    assert {e for e, tiles in state.edge_tiles.items() if len(tiles) == 1} == outline
    assert (state.n_tiles, state.n_vertices, len(state.edge_tiles)) == (4406, 4582, 8987)
    assert checks.outside_four_levels(state) == 0


def test_refused_moves_change_nothing(reference):
    state = reference
    by_status = {}
    for vertex in state.slot_vert:
        by_status.setdefault(state.can_flip(vertex), vertex)
    assert {FlipStatus.NOT_THREEFOLD, FlipStatus.OPEN, FlipStatus.PINNED} <= set(by_status)
    before = copy.deepcopy(state.signature())
    for status, vertex in by_status.items():
        if status is not FlipStatus.DONE:
            assert state.flip(vertex) == (status, None)
    assert state.signature() == before and state.flip_count == 0
    with pytest.raises(KeyError):
        state.flip((99, 99, 99, 99, 99))


def test_four_level_rule_and_hook(reference):
    """Forbidden = short hexagon whose centre has index 2 or 3 (inference of 9 December, tested here)."""
    state = reference
    state.tile_pinned = [False] * len(state.tile_pinned)
    rng = random.Random(11)
    counts = random_walk(state, rng, 80000)
    assert counts["FORBIDDEN"] > 0 and checks.outside_four_levels(state) == 0
    seen = Counter()
    for vertex in state.slot_vert:
        status, plan = state.flip_plan(vertex)
        if plan is None:
            continue
        thick = sum(1 for t in plan[0] if (state.tile_j[t] - state.tile_i[t]) % 5 in (1, 4))
        short_inner = thick == 1 and state.index(vertex) in (2, 3)
        assert (status is FlipStatus.FORBIDDEN) == short_inner
        seen[(thick, state.index(vertex), status.name)] += 1
    assert any(key[2] == "FORBIDDEN" for key in seen)
    # with the rule switched off the same move is carried out and leaves the four levels
    vertex = next(v for v in state.slot_vert if state.can_flip(v) is FlipStatus.FORBIDDEN)
    before = state.signature()
    assert state.flip(vertex) == (FlipStatus.FORBIDDEN, None) and state.signature() == before
    state.four_level = False
    status, centre = state.flip(vertex)
    assert status is FlipStatus.DONE and checks.outside_four_levels(state) == 1
    assert state.index(centre) in (0, 5)
    state.flip(centre)
    # any other range of index values can be imposed the same way (three levels: binary tiling)
    state.four_level = True
    state.index_range = (1, 3)
    assert state.can_flip(next(v for v in state.slot_vert
                               if state.index(v) == 1 and len(state.vert_tiles[v]) == 3
                               and state.flip_plan(v)[1] is not None)) is FlipStatus.FORBIDDEN
    # the general hook: forbid everything
    state.rule = lambda s, c, c_new, tiles: False
    assert all(state.can_flip(v) is not FlipStatus.DONE for v in state.slot_vert)


def test_pins_pores_and_arrows(reference):
    state = reference
    state.tile_pinned = [False] * len(state.tile_pinned)
    vertex = state.flippable_vertices()[100]
    tiles = list(state.vert_tiles[vertex])
    # arrows and serial numbers travel with the tile, the shape is kept
    for serial in range(len(state.tile_arrow)):
        state.tile_arrow[serial] = serial % 4
    shapes = [(state.tile_i[t], state.tile_j[t]) for t in tiles]
    state.pin(tiles[0])
    assert state.flip(vertex) == (FlipStatus.PINNED, None)
    state.pin(tiles[0], False)
    _, centre = state.flip(vertex)
    assert sorted(state.vert_tiles[centre]) == sorted(tiles)
    assert [(state.tile_i[t], state.tile_j[t]) for t in tiles] == shapes
    assert [state.tile_arrow[t] for t in tiles] == [t % 4 for t in tiles]
    state.flip(centre)
    # a pore: the hexagon is no longer closed, the tile keeps its serial and comes back exactly
    before = state.signature()
    state.remove_tile(tiles[1])
    checks.full_check(state)
    assert state.n_tiles == 4405 and state.can_flip(vertex) is FlipStatus.NOT_THREEFOLD
    legacy = to_legacy(state)
    assert legacy["tiles"][tiles[1]]["removed"] is True and legacy["tiles"][tiles[1]]["neighbors"] == []
    reloaded = from_legacy(legacy)
    assert not reloaded.tile_present[tiles[1]] and reloaded.face_set() == state.face_set()
    state.restore_tile(tiles[1])
    checks.full_check(state)
    after = state.signature()
    assert after["faces"] == before["faces"] and after["present"] == before["present"]
    assert set(after["vertex_order"]) == set(before["vertex_order"])
    assert state.can_flip(vertex) is FlipStatus.DONE


def test_native_save_load_continues_identically(reference, tmp_path):
    state = reference
    for serial in range(0, len(state.tile_arrow), 3):
        state.tile_arrow[serial] = serial % 5
    state.remove_tile(1234)
    generator = np.random.default_rng(2026)

    def run(target, gen, picks):
        for _ in range(picks):
            target.flip(target.slot_vert[int(gen.integers(len(target.slot_vert)))])

    run(state, generator, 20000)
    stored = json.loads(json.dumps(to_native(state, rng_state=generator.bit_generator.state)))
    loaded, rng_state = from_native(stored)
    assert loaded.signature() == state.signature() and loaded.flip_count == state.flip_count
    checks.full_check(loaded)
    resumed = np.random.default_rng()
    resumed.bit_generator.state = rng_state
    run(state, generator, 20000)
    run(loaded, resumed, 20000)
    assert loaded.signature() == state.signature()
    assert generator.bit_generator.state == resumed.bit_generator.state
    assert not loaded.tile_present[1234] and loaded.tile_pinned == state.tile_pinned


# ------------------------------------------------------------------ requirements from the M0 review
def test_corrupted_lift_is_refused(reference_data):
    """One tile shifted by (1,1,1,1,1): same picture, different integers. Must be refused."""
    data = copy.deepcopy(reference_data)
    tile = data["tiles"][2000]
    before = [project(tuple(tile["lattice_coords"]))]
    tile["lattice_coords"] = [x + 1 for x in tile["lattice_coords"]]
    for strip in tile["strips"]:
        strip["multiple"] += 1
    assert np.allclose(project(tuple(tile["lattice_coords"])), before[0])   # the picture is the same
    with pytest.raises(ValueError, match="one lift"):
        from_legacy(data)
    # missing or inconsistent labels are refused too, never rebuilt
    for damage in ("missing", "float", "strips"):
        data = copy.deepcopy(reference_data)
        if damage == "missing":
            del data["tiles"][17]["lattice_coords"]
        elif damage == "float":
            data["tiles"][17]["lattice_coords"][0] = 1.0
        else:
            data["tiles"][17]["strips"][0]["multiple"] += 1
        with pytest.raises(ValueError):
            from_legacy(data)
    # the same fault in a periodic cell and in the native format
    cell = to_native(make_approximant(3, 2))
    cell["tiles"][5][:5] = [x + 1 for x in cell["tiles"][5][:5]]
    with pytest.raises(ValueError):
        from_native(cell)


def test_files_with_index_outside_four_levels(reference):
    state = reference
    state.tile_pinned = [False] * len(state.tile_pinned)
    state.four_level = False
    random_walk(state, random.Random(21), 60000)
    outside = checks.outside_four_levels(state)
    assert outside > 0 and state.index_offset == 6
    legacy = to_legacy(state)
    loaded = from_legacy(legacy)                      # rule decided by the content: off
    assert not loaded.four_level and loaded.index_offset == 6
    assert checks.outside_four_levels(loaded) == outside
    assert checks.index_histogram(loaded) == checks.index_histogram(state)
    assert from_legacy(legacy, four_level=False).face_set() == state.face_set()
    with pytest.raises(ValueError, match="outside the four index levels"):
        from_legacy(legacy, four_level=True)


def test_edge_kinds_and_flips_beside_a_pore(reference):
    state = reference
    state.tile_pinned = [False] * len(state.tile_pinned)
    kinds = Counter(checks.edge_kinds(state).values())
    assert kinds == {"shared": 8637, "rim": 350}
    pore = [1500] + state.neighbours(1500)[:2]
    for serial in pore:
        state.remove_tile(serial)
    kinds = checks.edge_kinds(state)
    pore_edges = {e for e, kind in kinds.items() if kind == "pore"}
    assert pore_edges and Counter(kinds.values())["rim"] == 350
    beside = {v for (low, family) in pore_edges for v in (low, step(low, family, 1))}
    flipped_beside = 0
    rng = random.Random(4)
    for _ in range(40000):
        vertex = state.slot_vert[rng.randrange(state.n_vertices)]
        status, plan = state.flip_plan(vertex)
        touches = plan is not None and any(c in beside for t in plan[0] for c in state.tile_corners[t])
        if state.flip(vertex)[0] is FlipStatus.DONE and touches:
            flipped_beside += 1
            checks.check_tables(state)
    assert flipped_beside > 20
    checks.full_check(state)
    assert {e for e, kind in checks.edge_kinds(state).items() if kind == "pore"} == pore_edges
    assert all(not state.tile_present[s] for s in pore) and state.n_tiles == 4403


def test_flippable_count_before_and_after(reference):
    state = reference
    assert state.count_flippable() == 2142
    rng = random.Random(8)
    total, changes = 2142, Counter()
    for _ in range(3000):
        status, _, change = state.flip_counted(state.slot_vert[rng.randrange(state.n_vertices)])
        total += change
        if status is FlipStatus.DONE:
            changes[change] += 1
    assert total == state.count_flippable() and len(changes) > 1
    cell = make_approximant(3, 2)
    total = cell.count_flippable()
    for _ in range(3000):
        total += cell.flip_counted(cell.slot_vert[rng.randrange(76)])[2]
    assert total == cell.count_flippable()


def test_saved_state_carries_its_conventions(reference, tmp_path):
    record = provenance(inputs=[REFERENCE], seeds={"walk": 5}, model="geometry only")
    assert len(record["commit"]) >= 7 and len(record["input_sha256"][str(REFERENCE)]) == 64
    stored = to_native(reference, provenance=record)
    for key in ("format", "version", "periods", "index_offset", "index_range", "provenance"):
        assert key in stored
    assert stored["index_offset"] == 6 and stored["index_range"] == [1, 4] and stored["periods"] is None
    loaded, _ = from_native(json.loads(json.dumps(stored)))
    assert loaded.metadata["provenance"]["seeds"] == {"walk": 5}
    cell = to_native(make_approximant(5, 3))
    assert cell["periods"] == [list(v) for v in period_vectors(5, 3)]
    stored["version"] = 99
    with pytest.raises(ValueError):
        from_native(stored)


# ------------------------------------------------------------------ periodic cells
def test_period_reducer():
    rng = random.Random(3)
    for u, v in [period_vectors(3, 2), period_vectors(1, 1), ((2, -2, 4, -3, -1), (6, 1, -3, -5, 1))]:
        reduce = PeriodReducer(u, v)
        for _ in range(200):
            n = tuple(rng.randrange(-40, 40) for _ in range(5))
            a, b = rng.randrange(-9, 9), rng.randrange(-9, 9)
            shifted = tuple(x + a * p + b * q for x, p, q in zip(n, u, v))
            assert reduce(n) == reduce(shifted) == reduce(reduce(n))
            assert sum(reduce(n)) == sum(n)
    with pytest.raises(ValueError):
        PeriodReducer((1, 0, -1, 0, 0), (2, 0, -2, 0, 0))


@pytest.mark.parametrize("k,tiles", [(2, 11), (3, 29), (4, 76), (5, 199), (6, 521), (7, 1364), (8, 3571)])
def test_cells_of_tang_and_jaric(k, tiles):
    p, q = fibonacci_cell(k)
    state = make_approximant(p, q)
    checks.full_check(state)
    assert state.n_tiles == state.n_vertices == tiles == expected_tile_count(*state.periods)
    assert len(state.edge_tiles) == 2 * tiles
    assert list(checks.index_histogram(state)) == [1, 2, 3, 4]
    shapes = checks.shape_counts(state)
    assert shapes["thick"] == 3 * p * p + 2 * p * q + 2 * q * q
    u, v = state.periods
    assert checks.orientation_counts(state) == {
        (a, b): abs(u[a] * v[b] - u[b] * v[a]) for a in range(5) for b in range(a + 1, 5)}
    assert len(checks.single_arrow_violations(state)) == 2      # Tang and Jaric Eq. 3.3 with Eq. 6.6
    assert checks.hexagon_census(state).get("FORBIDDEN", 0) == 0


def test_76_tile_cell_details():
    state = make_approximant(3, 2)
    assert checks.shape_counts(state) == {"thick": 47, "thin": 29}
    # other regular shifts give a cell with the same counts and the same two mismatches
    for shifts in [(Fraction(1, 11), Fraction(2, 13), Fraction(-5, 17), Fraction(3, 19)),
                   (Fraction(-7, 23), Fraction(1, 29), Fraction(9, 31), Fraction(-2, 37))]:
        other = make_approximant(3, 2, shifts)
        checks.full_check(other)
        assert checks.orientation_counts(other) == checks.orientation_counts(state)
        assert len(checks.single_arrow_violations(other)) == 2
    with pytest.raises(SingularGrid):
        approximant_faces(*period_vectors(3, 2), shifts=(0, 0, 0, 0))
    with pytest.raises(ValueError):
        approximant_faces(*period_vectors(3, 2), shifts=(Fraction(1, 2), 0, 0, 0, 0))


def crosses_seam(state, vertex):
    """True when the flip at this vertex needs a period vector to name one of its new objects."""
    _, plan = state.flip_plan(vertex)
    tiles, signs, _ = plan
    raw = list(vertex)
    for family, sign in signs.items():
        raw[family] += sign
    if tuple(raw) != plan[2]:
        return True
    for serial in tiles:
        base, i, j = state.face(serial)
        k = next(f for f in signs if f not in (i, j))
        moved = step(base, k, signs[k])
        if state._reduce(moved) != moved:
            return True
        for corner in ((0, 0), (1, 0), (0, 1), (1, 1)):
            point = step(step(moved, i, corner[0]), j, corner[1])
            if state._reduce(point) != point:
                return True
    return False


@pytest.mark.parametrize("p,q", [(2, 1), (3, 2), (5, 3)])
def test_every_flip_and_its_reverse_seam_included(p, q):
    state = make_approximant(p, q, four_level=False)
    seam = 0
    wraps = set()
    reducer = state._reduce
    for vertex in state.flippable_vertices():
        before = state.signature()
        on_seam = crosses_seam(state, vertex)
        _, signs, _ = state.flip_plan(vertex)[1]
        raw = list(vertex)
        for family, sign in signs.items():
            raw[family] += sign
        q1 = raw[reducer.c1] // reducer.b1[reducer.c1]
        wraps.add((q1 != 0, 'first'))
        rest = [a - q1 * b for a, b in zip(raw, reducer.b1)]
        wraps.add((rest[reducer.c2] // reducer.b2[reducer.c2] != 0, 'second'))
        status, centre = state.flip(vertex)
        assert status is FlipStatus.DONE
        checks.full_check(state)
        seam += on_seam or crosses_seam(state, centre)
        assert state.flip(centre) == (FlipStatus.DONE, vertex)
        assert state.signature() == before
    assert seam > 0
    # the new centre itself wrapped round each of the two period directions at least once
    assert (True, 'first') in wraps and (True, 'second') in wraps


@pytest.mark.parametrize("p,q", [(2, 1), (3, 2), (5, 3)])
def test_seam_is_invisible(p, q):
    """The same flips on a copy whose seam lies elsewhere give the same tiling.

    Shifting every label by a fixed integer vector d with sum zero moves the whole tiling
    relative to the canonical representatives, so other tiles straddle the seam.
    """
    rng = random.Random(5)
    base_state = make_approximant(p, q)
    for trial in range(6):
        d = [rng.randrange(-7, 8) for _ in range(4)]
        d.append(-sum(d))
        shift = lambda n: tuple(a + b for a, b in zip(n, d))  # noqa: E731
        a = base_state.copy()
        b = TilingState([(shift(base), i, j) for base, i, j in a.signature()["faces"]],
                        periods=a.periods, index_offset=0, four_level=True)
        walk = random.Random(100 + trial)
        statuses = Counter()
        for _ in range(4000):
            vertex = a.slot_vert[walk.randrange(a.n_vertices)]
            sa, ca = a.flip(vertex)
            sb, cb = b.flip(b._reduce(shift(vertex)))
            assert sa == sb
            statuses[sa.name] += 1
            if sa is FlipStatus.DONE:
                assert cb == b._reduce(shift(ca))
        assert statuses["DONE"] > 300
        assert {(b._reduce(shift(base)), i, j) for base, i, j in a.face_set()} == b.face_set()
        assert [b._reduce(shift(base)) for base in a.tile_base] == b.tile_base
        checks.full_check(a)
        checks.full_check(b)
        assert len(checks.single_arrow_violations(a)) == len(checks.single_arrow_violations(b))


def test_periodic_invariants_and_save_load():
    state = make_approximant(3, 2)
    rng = random.Random(9)
    orientations = checks.orientation_counts(state)
    counts = random_walk(state, rng, 30000)
    assert counts["DONE"] > 3000
    checks.full_check(state)
    assert checks.orientation_counts(state) == orientations
    assert state.periods == period_vectors(3, 2) and checks.outside_four_levels(state) == 0
    assert len(checks.single_arrow_violations(state)) % 2 == 0
    # tiles on the seam: stored representative differs from at least one unreduced corner
    on_seam = [t for t in range(76) if any(
        state._reduce(c) != c for c in (step(state.tile_base[t], state.tile_i[t], 1),
                                        step(state.tile_base[t], state.tile_j[t], 1)))]
    assert on_seam
    loaded, _ = from_native(json.loads(json.dumps(to_native(state))))
    assert loaded.signature() == state.signature()
    checks.full_check(loaded)
    # every unit of the cell is one object whichever side of the seam it is named from
    u, v = state.periods
    for vertex in state.slot_vert[:20]:
        twin = tuple(a + 2 * b - 3 * c for a, b, c in zip(vertex, u, v))
        assert state._reduce(twin) == vertex
