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
    angles = 2 * np.pi * np.arange(5) / 5                        # the convention of the stored tilings
    assert np.allclose(par, np.column_stack([np.cos(angles), -np.sin(angles)]))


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
    """What "a flip and its inverse restore the state exactly" covers: the face of every serial
    number, the present, pinned and arrow lists, the periods, offset and rule, the vertex slot
    order (all in ``signature()``), and the three tables as sets. Not covered, on purpose: the
    order of serials inside a table entry, and ``flip_count``, which counts both moves."""
    state = reference
    vertex = state.flippable_vertices()[0]
    count = state.flip_count
    tables = checks.rebuilt_tables(state)
    state.flip(state.flip(vertex)[1])
    assert state.flip_count == count + 2 and checks.rebuilt_tables(state) == tables
    checks.check_tables(state)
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
    with pytest.raises(ValueError, match="not a vertex"):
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
    for key in ("format", "version", "periods", "index_offset", "rule", "provenance"):
        assert key in stored
    assert stored["index_offset"] == 6 and stored["periods"] is None
    assert stored["rule"] == {"name": "index_range", "range": [1, 4]}
    # the generator's grid offsets stay with the state (needed for the window coordinate in M2)
    assert stored["metadata"]["legacy_metadata"]["offsets"] == [0.0625, 0.1875, 0.34375, 0.15625, 0.25]
    loaded, _ = from_native(json.loads(json.dumps(stored)))
    assert loaded.metadata["provenance"]["seeds"] == {"walk": 5}
    cell = to_native(make_approximant(5, 3))
    assert cell["periods"] == [list(v) for v in period_vectors(5, 3)]
    # the rule in force is part of a checkpoint: unknown rules and unnamed hooks are refused
    unknown = dict(stored, rule={"name": "something_else"})
    with pytest.raises(ValueError, match="does not know"):
        from_native(unknown)
    off, _ = from_native(json.loads(json.dumps(to_native(from_legacy(to_legacy(reference), four_level=False)))))
    assert off.index_range is None
    reference.rule = lambda s, c, c_new, tiles: True
    with pytest.raises(ValueError, match="unnamed rule"):
        to_native(reference)
    reference.rule = None
    stored["version"] = 99
    with pytest.raises(ValueError):
        from_native(stored)


# ------------------------------------------------------------------ fixes from the review of M1
def cut_out(data, keep):
    out = {"metadata": data["metadata"], "tiles": [copy.deepcopy(data["tiles"][t]) for t in keep]}
    return out


def test_index_offset_is_not_guessed(reference, reference_data):
    full = {reference.face(t): [reference.index(c) for c in reference.tile_corners[t]]
            for t in range(4406)}
    # tile 1 alone shows three index values; it must keep the ones it has in the full file
    for keep in ([1], [0], [5], list(range(300, 700))):
        part = from_legacy(cut_out(reference_data, keep))
        assert part.index_offset == 6 and part.metadata["index_offset_source"] == "file"
        for t in range(len(keep)):
            assert [part.index(c) for c in part.tile_corners[t]] == full[part.face(t)]
    # without a record of how the labels were made a small piece is refused ...
    bare = cut_out(reference_data, [1])
    bare["metadata"] = {}
    with pytest.raises(ValueError, match="cannot be known"):
        from_legacy(bare)
    assert from_legacy(bare, index_offset=6).index_offset == 6
    # ... a piece spanning exactly four values is accepted, and a wrong offset is refused
    whole = copy.deepcopy(reference_data)
    whole["metadata"] = {}
    assert from_legacy(whole).metadata["index_offset_source"] == "four consecutive sums"
    with pytest.raises(ValueError, match="wrong offset"):
        from_legacy(whole, index_offset=5)
    # a state that did not come from a file writes its offset down and reads it back
    cell = make_approximant(2, 1, four_level=False)
    cell_legacy = to_legacy(TilingState(cell.signature()["faces"], index_offset=0))
    assert cell_legacy["metadata"]["lattice_index_offset"] == 0


def test_flippable_false_is_a_pin(reference_data):
    data = copy.deepcopy(reference_data)
    free = from_legacy(data)
    vertex = free.flippable_vertices()[40]
    serial = free.vert_tiles[vertex][0]
    data["tiles"][serial]["flippable"] = False           # not immobile
    state = from_legacy(data)
    assert state.can_flip(vertex) is FlipStatus.PINNED
    assert state.metadata["legacy_pinned_by"][str(serial)] == ["flippable"]
    assert sum(state.tile_pinned) == 224
    out = to_legacy(state)
    assert out["tiles"][serial]["flippable"] is False and out["tiles"][serial]["immobile"] is False
    assert from_legacy(out).tile_pinned == state.tile_pinned


def test_raw_file_round_trip_adds_no_field_and_marks_snapshots(reference_data):
    raw_path = ROOT / "data/sample_example/raw/penrose_tiling.json"
    raw = json.loads(raw_path.read_text(encoding="utf-8"))
    assert "immobile" not in raw["tiles"][0]
    state = from_legacy(raw)
    out = to_legacy(state)
    assert all(set(new) == set(old) for old, new in zip(raw["tiles"], out["tiles"]))
    assert out["metadata"] == raw["metadata"]
    assert out["lattice_export"]["derived_fields_stale"] is False
    assert "local_energy" in out["lattice_export"]["snapshot_fields"]
    state.flip(state.flippable_vertices()[0])
    out = to_legacy(state)
    assert out["lattice_export"] == dict(out["lattice_export"], flips_since_load=1, derived_fields_stale=True)
    assert "lattice_export" not in from_legacy(out).metadata["legacy_extra"]


def test_overlapping_tiles_are_refused():
    faces = [((0, 0, 0, 0, 0), 0, 1), ((0, 0, 0, 0, 0), 0, 2)]      # both on the same side of edge e0
    state = TilingState(faces)
    with pytest.raises(AssertionError, match="same side"):
        checks.full_check(state)
    with pytest.raises(ValueError, match="same side"):
        checks.validate_import(state)
    record = to_native(state)
    with pytest.raises(ValueError):
        from_native(record)
    # opposite sides: fine
    checks.full_check(TilingState([((0, 0, 0, 0, 0), 0, 1), ((0, 0, -1, 0, 0), 0, 2)]))


def test_four_level_rule_on_stars_written_by_hand():
    """Stars chosen on paper, not found by the code (research note, 3.6)."""
    zero = (0, 0, 0, 0, 0)
    # long hexagon, centre 3 -> 2 and back 2 -> 3: always allowed
    long_star = hand_hexagon()
    long_star.four_level = True
    assert long_star.index(zero) == 3
    _, centre = long_star.flip(zero)
    assert long_star.index(centre) == 2 and long_star.flip(centre) == (FlipStatus.DONE, zero)
    # short hexagon: edges +e0, +e2, +e4 (144 + 144 + 72 degrees), centre moves by 3
    short = [(zero, 0, 2), (zero, 2, 4), (zero, 0, 4)]
    ok = TilingState(short, index_offset=1, four_level=True)       # centre 1 -> 4
    checks.full_check(ok)
    assert checks.angle_sum(ok, zero) == 10
    assert ok.flip(zero) == (FlipStatus.DONE, (1, 0, 1, 0, 1)) and ok.index((1, 0, 1, 0, 1)) == 4
    bad = TilingState(short, index_offset=2, four_level=True)      # centre 2 -> 5
    before = bad.signature()
    assert bad.flip(zero) == (FlipStatus.FORBIDDEN, None) and bad.signature() == before
    bad.four_level = False
    assert bad.flip(zero)[0] is FlipStatus.DONE and checks.outside_four_levels(bad) == 1
    # three tiles at a vertex that are not a hexagon: a fan of three thick tiles
    fan = TilingState([(zero, 0, 1), (zero, 1, 2), (zero, 2, 3)], index_offset=1, four_level=True)
    checks.full_check(fan)
    assert fan.can_flip(zero) is FlipStatus.OPEN


def test_public_calls_accept_any_periodic_image():
    state = make_approximant(3, 2)
    u, v = state.periods
    c = state.flippable_vertices()[3]
    images = [tuple(a + b for a, b in zip(c, u)), tuple(a + b for a, b in zip(c, v)),
              tuple(a - b - d for a, b, d in zip(c, u, v))]
    for image in images:
        assert image not in state.vert_tiles
        assert state.can_flip(image) is FlipStatus.DONE
        assert state.index(image) == state.index(c) and state.edges_at(image) == state.edges_at(c)
        assert state.canonical(image) == c
    status, centre = state.flip(images[0])
    assert status is FlipStatus.DONE
    back = tuple(a + 2 * b - d for a, b, d in zip(centre, u, v))
    assert state.flip_counted(back)[:2] == (FlipStatus.DONE, c)
    checks.full_check(state)
    for call in (state.can_flip, state.flip, state.flip_counted, state.edges_at, state.canonical):
        with pytest.raises(ValueError, match="not a vertex"):
            call((50, 50, 50, 50, 50))
    # periods that change the index cannot carry the four-level promise
    faces = state.signature()["faces"]
    with pytest.raises(ValueError, match="add to zero"):
        TilingState(faces, periods=((3, 0, -3, -2, 3), v), four_level=True)


def test_no_public_way_to_carry_out_a_stale_plan(reference):
    state = reference
    vertex = state.flippable_vertices()[7]
    status, plan = state.flip_plan(vertex)
    assert status is FlipStatus.DONE and not hasattr(state, "apply_plan")
    state.pin(plan[0][0])
    before = state.signature()
    assert state.flip(vertex) == (FlipStatus.PINNED, None) and state.signature() == before
    # a move that cannot be completed is refused before anything changes
    state.pin(plan[0][0], False)
    before = state.signature()
    planted = None                                   # plant a collision on the last new face
    for serial in plan[0]:
        base, i, j = state.face(serial)
        k = next(f for f in plan[1] if f not in (i, j))
        planted = (step(base, k, plan[1][k]), i, j)
    state.faces[planted] = 10 ** 6
    with pytest.raises(RuntimeError, match="nothing was changed"):
        state.flip(vertex)
    del state.faces[planted]
    assert state.signature() == before
    checks.full_check(state)


# ------------------------------------------------------------------ fixes from the independent review
def test_tiles_overlapping_at_a_corner_are_refused():
    """F1: two tiles that share one corner and no edge, with overlapping corner sectors."""
    pair = TilingState([((0, 0, 0, 0, 0), 0, 1), ((-1, 0, 0, -1, 0), 0, 3)])
    with pytest.raises(AssertionError, match="overlap at vertex"):
        checks.full_check(pair)
    with pytest.raises(ValueError, match="overlap at vertex"):
        checks.validate_import(pair)
    with pytest.raises(ValueError):
        from_native(to_native(pair))


def own_corner_overlap(face_a, face_b, corner):
    """Independent of checks.py: do the two corner wedges at the shared point overlap? (floats)"""
    import math

    def wedge(face):
        base, i, j = face
        rays = []
        for family in (i, j):
            sign = 1 if base[family] == corner[family] else -1
            rays.append(math.atan2(sign * E_PAR[family][1], sign * E_PAR[family][0]))
        return rays

    def inside(angle, rays):
        d = [(angle - r + math.pi) % (2 * math.pi) - math.pi for r in rays]
        span = (rays[1] - rays[0] + math.pi) % (2 * math.pi) - math.pi
        return (0 < d[0] < span) if span > 0 else (span < d[0] < 0)

    def probes(rays):
        span = (rays[1] - rays[0] + math.pi) % (2 * math.pi) - math.pi
        return [rays[0] + span * (k + 0.5) / 20 for k in range(20)]      # never on a 36-degree line

    wa, wb = wedge(face_a), wedge(face_b)
    return any(inside(p, wb) for p in probes(wa)) or any(inside(p, wa) for p in probes(wb))


def test_every_pair_of_tiles_at_one_corner():
    """Regression over all pairs of faces that share the origin: accepted exactly when their
    corner wedges do not overlap. (The review found 180 overlapping pairs accepted.)"""
    zero = (0, 0, 0, 0, 0)
    faces = []
    for i in range(5):
        for j in range(i + 1, 5):
            for di in (0, 1):
                for dj in (0, 1):
                    base = [0] * 5
                    base[i], base[j] = -di, -dj
                    faces.append((tuple(base), i, j))
    assert len(faces) == 40
    accepted_overlaps = refused = accepted = 0
    for a in range(40):
        for b in range(a + 1, 40):
            overlap = own_corner_overlap(faces[a], faces[b], zero)
            try:
                checks.validate_import(TilingState([faces[a], faces[b]]))
                accepted += 1
                accepted_overlaps += overlap
            except ValueError:
                refused += 1
                assert overlap, (faces[a], faces[b])
    assert accepted_overlaps == 0 and refused > 180 and accepted > 0


def test_plane_overlap_between_tiles_without_a_common_vertex():
    """F2: two sheets over the same place, no shared vertex: only the plane test can see it."""
    # e1 + e4 projects onto 0.618 e0: the second tile is the first one moved by 0.618 of an
    # edge, with different integer corners and no common vertex.
    sheets = TilingState([((0, 0, 0, 0, 0), 0, 1), ((0, 1, 0, 0, 1), 0, 1)])
    checks.check_single_lift(sheets)
    checks.check_edge_to_edge(sheets)                    # every local integer check passes
    with pytest.raises(AssertionError, match="overlap in the plane"):
        checks.check_plane_overlap(sheets)
    with pytest.raises(ValueError, match="overlap in the plane"):
        checks.validate_import(sheets)


def test_copy_does_not_share_metadata():
    cell = make_approximant(3, 2)
    twin = cell.copy()
    twin.metadata["shifts"].append("extra")
    assert "extra" not in cell.metadata["shifts"] and twin.signature() == cell.signature()


def test_legacy_file_is_not_a_checkpoint(reference):
    reference.tile_arrow[5] = 3
    reference.flip(reference.flippable_vertices()[0])
    again = from_legacy(to_legacy(reference))
    assert again.face_set() == reference.face_set() and again.tile_arrow[5] is None
    assert "not a checkpoint" in to_legacy.__doc__


def test_doubled_periodic_cell_is_refused():
    """Two full copies of the 11-tile cell, the second shifted by d = (3,-3,3,-3,0): no common
    vertex, every local test passes, V = T and E = 2T still hold. The orientation count sees it."""
    for p, q in [(1, 1), (2, 1), (3, 2)]:
        cell = make_approximant(p, q)
        faces = cell.signature()["faces"]
        d = (3, -3, 3, -3, 0)
        doubled = faces + [(tuple(a + b for a, b in zip(base, d)), i, j) for base, i, j in faces]
        state = TilingState(doubled, periods=cell.periods, four_level=True)
        assert state.n_vertices == state.n_tiles == 2 * cell.n_tiles
        with pytest.raises(ValueError, match="orientation"):
            checks.validate_import(state)
        with pytest.raises(AssertionError, match="orientation"):
            checks.full_check(state)
    # a cell with pores still passes: pore tiles count towards the area
    cell = make_approximant(3, 2)
    cell.remove_tile(10)
    cell.remove_tile(11)
    checks.validate_import(cell)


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
    tiles, signs = plan[0], plan[1]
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
        signs = state.flip_plan(vertex)[1][1]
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
