"""Unit tests of the M3 matching-rule energy (src/energy/matching_rules.py).

Run: python -m pytest tests/m3 -q     (about a minute)
The long versions of these checks (10,000 states, all seven cells, the 29-tile listing) are in
scripts/m3/exit_test.py.
"""
import random
import sys
from collections import Counter
from math import inf
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "m3"))

from common import (DONE, PORE_FILE, cut_round_pore, drawn_census, list_states,  # noqa: E402
                    load_reference, random_flips)
from src.energy.matching_rules import (CONVENTION, MatchingRuleEnergy, OutsideModel,  # noqa: E402
                                       four_level_delta, open_edge_census, toggled_edges,
                                       worm_family)
from src.lattice import checks  # noqa: E402
from src.lattice.approximant import make_approximant  # noqa: E402
from src.lattice.state import TilingState, is_thick  # noqa: E402
from src.measures import violations  # noqa: E402

FOUR = MatchingRuleEnergy.four_level()
CELLS = ((1, 1), (2, 1), (3, 2), (5, 3), (8, 5))


@pytest.fixture(scope="module")
def reference():
    return load_reference()


# ------------------------------------------------------------------ the perfect tiling
def test_reference_has_energy_zero_and_says_what_it_counts(reference):
    census = FOUR.census(reference)
    assert census["counts"] == {"single": 0, "double": 0, "mixed": 0}
    assert FOUR.total(reference) == 0
    assert census["shared_edges"] == 8637 and census["open_edges"] == 350
    assert census["convention"] == CONVENTION == FOUR.convention


def test_every_single_flip_from_the_reference_raises_the_energy(reference):
    costs = Counter()
    for vertex in reference.slot_vert:
        cost = FOUR.flip_cost(reference, vertex)
        if cost.status is DONE:
            costs[cost.delta] += 1
            assert cost.delta > 0 and not cost.healed and not cost.changed
            assert cost.counts == {"single": cost.delta, "double": 0, "mixed": 0}
    # 2 in the bulk, 1 where one of the two edges lies on the rim (counted on 9 December)
    assert costs == {2: 2205, 1: 53}


def test_flip_cost_does_not_change_the_state(reference):
    before = reference.signature()
    for vertex in reference.slot_vert[:300]:
        FOUR.flip_cost(reference, vertex)
    assert reference.signature() == before and reference.flip_count == 0


def test_a_refused_flip_still_gets_its_cost():
    state = load_reference(pins=True)
    seen = Counter()
    for vertex in state.slot_vert:
        cost = FOUR.flip_cost(state, vertex)
        seen[cost.status.name, cost.delta] += 1
    assert seen["DONE", 2] == 2142 and seen["PINNED", 2] == 63 and seen["PINNED", 1] == 53
    assert all(delta is None for (name, delta) in seen if name in ("NOT_THREEFOLD", "OPEN"))


# ------------------------------------------------------------------ three counts of one thing
def three_counts(state):
    mine = FOUR.census(state)
    arrow_free = sorted(checks.single_arrow_violations(state))
    m2 = violations.violation_census(state, "index")
    drawn = drawn_census(state)
    return mine, arrow_free, m2, drawn


@pytest.mark.parametrize("p,q", CELLS[:4])
def test_energy_equals_arrow_free_m2_and_drawn_counts_across_the_seam(p, q):
    state = make_approximant(p, q)
    rng = random.Random(100 * p + q)
    for _ in range(25):
        random_flips(state, 3 * state.n_vertices, rng)
        mine, arrow_free, m2, drawn = three_counts(state)
        assert sorted(mine["single"]) == arrow_free == sorted(m2["single"]) == sorted(drawn["single"])
        assert not mine["double"] and not mine["mixed"] and not drawn["double"] and not drawn["mixed"]
        assert FOUR.total(state) == violations.weighted_violations(state, 1, 5, 7) == len(arrow_free)


def test_counts_agree_at_open_edges_of_a_rim_and_a_pore():
    state = load_reference()
    removed = cut_round_pore(state, 6.0)
    assert len(removed) > 100
    rng = random.Random(7)
    for _ in range(4):
        random_flips(state, 2 * state.n_vertices, rng)
        mine, arrow_free, m2, drawn = three_counts(state)
        assert sorted(mine["single"]) == arrow_free == sorted(m2["single"]) == sorted(drawn["single"])
        assert mine["open_edges"] == sum(open_edge_census(state).values())
    assert FOUR.total(state) > 50


def test_stored_arrows_agree_with_m2_edge_by_edge():
    state = make_approximant(3, 2)
    rng = random.Random(5)
    weights = (1.0, 2.5, 0.75)
    energy = MatchingRuleEnergy(*weights, source="stored")
    for round_ in range(20):
        if round_ == 0:
            violations.decorate_from_index(state)
        else:
            state.tile_arrow = [rng.randrange(2) for _ in state.tile_arrow]
        random_flips(state, 200, rng)
        mine, m2 = energy.census(state), violations.violation_census(state, "stored")
        for kind in ("single", "double", "mixed"):
            assert sorted(mine[kind]) == sorted(m2[kind])
        assert energy.total(state) == pytest.approx(violations.weighted_violations(state, *weights, source="stored"))


# ------------------------------------------------------------------ local change = recount
def walk_and_compare(state, energy, attempts, rng):
    total = energy.total(state)
    steps = Counter()
    for _ in range(attempts):
        vertex = state.slot_vert[rng.randrange(len(state.slot_vert))]
        cost = energy.flip_cost(state, vertex)
        status, _ = state.flip(vertex)
        assert status is cost.status
        if status is not DONE:
            continue
        new_total = energy.total(state)
        assert new_total - total == pytest.approx(cost.delta)
        total = new_total
        steps[cost.delta] += 1
    return steps


@pytest.mark.parametrize("p,q", CELLS[:3])
def test_local_change_equals_recount_on_periodic_cells(p, q):
    steps = walk_and_compare(make_approximant(p, q), FOUR, 1500, random.Random(p))
    assert set(steps) <= {-2, 0, 2}


def test_local_change_equals_recount_next_to_a_pore_and_a_rim():
    state = load_reference()
    cut_round_pore(state, 5.0)
    steps = walk_and_compare(state, FOUR, 250, random.Random(2))
    assert set(steps) <= {-2, -1, 0, 1, 2}


def test_local_change_equals_recount_for_transported_arrows():
    state = make_approximant(3, 2)
    violations.decorate_from_index(state)
    energy = MatchingRuleEnergy(1.0, 2.5, 0.75, source="stored")
    walk_and_compare(state, energy, 1500, random.Random(11))


def test_turning_a_tile_equals_recount():
    state = make_approximant(3, 2)
    violations.decorate_from_index(state)
    energy = MatchingRuleEnergy(1.0, 2.5, 0.75, source="stored")
    rng = random.Random(3)
    total = energy.total(state)
    for _ in range(300):
        serial = rng.randrange(len(state.tile_base))
        delta = energy.turn_delta(state, serial)
        state.tile_arrow[serial] = 1 - state.tile_arrow[serial]
        new_total = energy.total(state)
        assert new_total - total == pytest.approx(delta)
        total = new_total
    with pytest.raises(ValueError):
        FOUR.turn_delta(state, 0)
    with pytest.raises(ValueError):      # the two-edge rule is not for stored arrows
        four_level_delta(energy, state, state.flip_plan(state.flippable_vertices()[0])[1])


# ------------------------------------------------------------------ periodic cells
@pytest.mark.parametrize("p,q", CELLS)
def test_generated_cell_starts_at_energy_two_with_the_proven_parities(p, q):
    state = make_approximant(p, q)
    census = FOUR.census(state)
    assert FOUR.total(state) == 2
    assert tuple(n % 2 for n in census["single_by_family"]) == (0, 0, 1, 0, 1)
    assert census["open_edges"] == 0 and census["shared_edges"] == 2 * state.n_tiles


@pytest.mark.parametrize("p,q", CELLS[:4])
def test_a_flip_turns_over_exactly_the_two_predicted_edges(p, q):
    """The two-edge rule (research note Sec. 4): energy steps -2, 0, +2 in one family."""
    state = make_approximant(p, q)
    rng = random.Random(q)
    total = FOUR.total(state)
    steps = Counter()
    for _ in range(3000):
        vertex = state.slot_vert[rng.randrange(state.n_vertices)]
        status, plan = state.flip_plan(vertex)
        if status is not DONE:
            continue
        cost = FOUR.flip_cost(state, vertex)
        pair = toggled_edges(state, plan)
        family = worm_family(state, plan)
        assert len(set(pair)) == 2 and all(edge[1] == family for edge in pair)
        assert {edge for edge, _ in cost.created + cost.healed} == set(pair)
        assert all(kind == "single" for _, kind in cost.created + cost.healed) and not cost.changed
        assert four_level_delta(FOUR, state, plan) == cost.delta
        like = [s for s in plan[0] if family in (state.tile_i[s], state.tile_j[s])]
        assert len(like) == 2 and is_thick(state.tile_i[like[0]], state.tile_j[like[0]]) == \
            is_thick(state.tile_i[like[1]], state.tile_j[like[1]])
        state.flip(vertex)
        total += cost.delta
        steps[cost.delta] += 1
        assert total >= 2 and total % 2 == 0
    assert set(steps) == {-2, 0, 2}
    census = FOUR.census(state)
    assert FOUR.energy_of_counts(census["counts"]) == total
    assert tuple(n % 2 for n in census["single_by_family"]) == (0, 0, 1, 0, 1)


def test_all_twenty_states_of_the_11_tile_cell():
    found = list_states(make_approximant(1, 1), FOUR)
    assert Counter(found.values()) == {2: 8, 4: 10, 6: 2}


# ------------------------------------------------------------------ refusals
def test_a_state_outside_the_four_levels_gets_no_number():
    state = make_approximant(3, 2, four_level=False)
    rng = random.Random(1)
    while not checks.outside_four_levels(state):
        random_flips(state, 50, rng)
    with pytest.raises(OutsideModel):
        FOUR.total(state)
    with pytest.raises(OutsideModel):
        FOUR.census(state)


def test_a_move_out_of_the_four_levels_costs_infinity_and_is_refused_by_the_core():
    state = make_approximant(3, 2)          # four-level rule on
    loose = make_approximant(3, 2, four_level=False)
    rng = random.Random(4)
    seen = 0
    for _ in range(40):
        for vertex in state.slot_vert:
            status = state.can_flip(vertex)
            if status.name == "FORBIDDEN":
                seen += 1
                assert FOUR.flip_cost(state, vertex).delta == inf
                assert four_level_delta(FOUR, state, state.flip_plan(vertex)[1]) == inf
                assert loose.can_flip(vertex) is DONE and FOUR.flip_delta(loose, vertex) == inf
        for _ in range(60):
            vertex = state.slot_vert[rng.randrange(state.n_vertices)]
            if state.flip(vertex)[0] is DONE:
                assert loose.flip(vertex)[0] is DONE
    assert seen > 20


def test_transported_arrows_first_flip_and_infinite_weights(reference):
    state = load_reference()
    assert violations.decorate_from_index(state) == 0
    unit = MatchingRuleEnergy.transported()
    hard = MatchingRuleEnergy(1, inf, inf, source="stored")
    assert unit.total(state) == 0 == hard.total(state)
    kinds = Counter()
    for vertex in state.slot_vert:
        cost = unit.flip_cost(state, vertex)
        if cost.status is not DONE:
            continue
        kinds[cost.delta, cost.counts["single"], cost.counts["mixed"], cost.counts["double"]] += 1
        assert hard.flip_delta(state, vertex) == inf
    # Bulk: 6 mixed edges and 2 reversed pairs, double in a long hexagon and single in a short
    # one (M2 research note); at the rim up to three of the mixed edges are open. Totals as
    # counted on 9 December: 8 x 2,142, 7 x 51, 6 x 43, 5 x 22.
    assert kinds[8, 2, 6, 0] == 593 and kinds[8, 0, 6, 2] == 1549
    by_cost = Counter()
    for (delta, single, mixed, double), n in kinds.items():
        by_cost[delta] += n
        assert single + double == 2 and single * double == 0 and mixed == delta - 2
    assert by_cost == {8: 2142, 7: 51, 6: 43, 5: 22}
    del state.tile_arrow[:]
    state.tile_arrow.extend([None] * len(state.tile_base))
    with pytest.raises(OutsideModel):
        unit.total(state)


def test_weights_must_not_be_negative():
    with pytest.raises(ValueError):
        MatchingRuleEnergy(-1)
    with pytest.raises(ValueError):
        MatchingRuleEnergy(source="guess")
    assert MatchingRuleEnergy(0, 0, 0, "stored").energy_of_counts({"single": 3, "double": 1, "mixed": 2}) == 0
    assert FOUR.energy_of_counts({"single": 3, "double": 0, "mixed": 0}) == 3
    assert FOUR.energy_of_counts({"single": 3, "double": 1, "mixed": 0}) == inf


# ------------------------------------------------------------------ pores
def test_pore_edges_cost_nothing_and_a_flip_on_the_wall_costs_less():
    state = load_reference()
    removed = cut_round_pore(state, 8.0)
    assert len(removed) == 245
    assert FOUR.total(state) == 0
    walls = open_edge_census(state)
    assert walls["rim", "S"] == 150 and walls["rim", "D"] == 200
    assert walls["pore", "S"] + walls["pore", "D"] == 72
    kinds = checks.edge_kinds(state)
    costs = Counter()
    for vertex in state.slot_vert:
        status, plan = state.flip_plan(vertex)
        if status is not DONE:
            continue
        where = tuple(sorted(kinds[edge] for edge in toggled_edges(state, plan)))
        delta = FOUR.flip_delta(state, vertex)
        assert delta == where.count("shared") == four_level_delta(FOUR, state, plan)
        costs[delta, "pore" in where] += 1
    assert costs[1, True] == 13 and costs[0, True] == 1 and costs[2, True] == 0


def test_the_stored_pore_file_has_energy_zero():
    state = load_reference(path=PORE_FILE)
    assert sum(state.tile_present) == 3925
    assert FOUR.total(state) == 0
    walls = open_edge_census(state)
    assert walls["pore", "S"] == 106 and walls["pore", "D"] == 116


# ------------------------------------------------------------------ the retired energy
def test_legacy_energy_through_the_adapter(reference):
    from src.energy.legacy_adapter import LegacyEnergy
    assert LegacyEnergy().total(reference) == pytest.approx(705.18727857, abs=1e-6)


def test_star_of_five_thick_tiles_by_hand():
    """Five thick rhombi round a vertex of index 1: ten open edges, five shared double-arrow
    edges, all matched. Turning one tile's arrows by hand makes two mixed edges."""
    faces = [((0, 0, 0, 0, 0), min(a, (a + 1) % 5), max(a, (a + 1) % 5)) for a in range(5)]
    state = TilingState(faces, index_offset=1, four_level=True)
    census = FOUR.census(state)
    assert census["shared_edges"] == 5 and census["open_edges"] == 10 and FOUR.total(state) == 0
    assert open_edge_census(state) == {("rim", "S"): 10, ("rim", "D"): 0, ("pore", "S"): 0, ("pore", "D"): 0}
    violations.decorate_from_index(state)
    unit = MatchingRuleEnergy.transported()
    assert unit.total(state) == 0 and unit.turn_delta(state, 0) == 2
    state.tile_arrow[0] = 1
    assert unit.census(state)["counts"] == {"single": 0, "double": 0, "mixed": 2}
