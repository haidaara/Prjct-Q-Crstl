"""M7 unit tests: the ribbon measure, the compiled sampler with pores and pins, the layouts,
the listing of small rings and the local order map."""
import math
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from src.energy.matching_rules import MatchingRuleEnergy  # noqa: E402
from src.lattice import obstacles as O  # noqa: E402
from src.lattice.approximant import make_approximant  # noqa: E402
from src.measures import ribbons as R  # noqa: E402
from src.measures.local_order import local_order, penrose_peaks  # noqa: E402
from src.sampler import fast  # noqa: E402
from src.sampler.exact import list_states  # noqa: E402
from src.sampler.fast import FastSampler  # noqa: E402
from src.sampler.fast.open import OpenSampler  # noqa: E402

pytestmark = pytest.mark.skipif(not fast.available(), reason="no C compiler")
ENERGY = MatchingRuleEnergy.four_level()
CELL = {11: (1, 1), 29: (2, 1), 76: (3, 2), 199: (5, 3), 521: (8, 5)}


def cell(tiles):
    return make_approximant(*CELL[tiles])


def with_obstacle(tiles, radius, kind, at=(0.5, 0.5)):
    """A cell with the tiles inside a disc removed ("pore") or pinned ("pin")."""
    state = cell(tiles)
    chosen = O.tidy_tiles(state, O.obstacle_tiles(state, [("disc", at[0], at[1], radius)])[0])
    for t in chosen:
        if kind == "pore":
            state.remove_tile(t)
        else:
            state.pin(t)
    O.check_layout(state)
    return state, chosen


def table_of(sampler):
    return R.ribbons(sampler.faces(), sampler.periods, sampler.index_offset)


# ---------------------------------------------------------------- the ribbon measure
def test_lean_depends_only_on_the_two_families():
    # every tile of a large cell, grouped by (ribbon family, other family): one lean each
    sampler = OpenSampler(cell(199), 0.0, seed="lean")
    sampler.advance(199 * 50)
    seen = {}
    for a in range(5):
        for r in R.ribbons(sampler.faces(), sampler.periods, sampler.index_offset, families=[a]):
            assert sum(r.crossings) == len(r.tiles)
    for a in range(5):
        for b in range(5):
            if a != b:
                seen[(a, b)] = R.lean(a, b)
                assert seen[(a, b)] in (-1, 1)
    # the ribbon function itself asserts, tile by tile, that the lean found in the state
    # equals lean(a, b); reaching this line means it held for all 5 * 199 tile visits
    assert len(seen) == 20


@pytest.mark.parametrize("tiles", [11, 29, 76, 199])
def test_periodic_cell_net_side_is_half_the_lean_sum_in_every_state(tiles):
    sampler = OpenSampler(cell(tiles), 0.0, seed=("periodic", tiles))
    first = None
    for step in range(12):
        table = table_of(sampler)
        assert all(r.closed for r in table)
        assert all(2 * r.net == r.lean_sum for r in table)
        assert sum(r.plus + r.minus for r in table) == sampler.energy
        assert R.lower_bound(table) == 2
        inv = R.invariants(table)
        first = first or inv
        assert inv == first
        sampler.set_beta(0.0 if step < 6 else 3.0)
        sampler.advance(tiles * 20)


def test_ribbon_count_per_family_equals_the_census_of_m3():
    sampler = OpenSampler(cell(76), 1.0, seed="census")
    sampler.advance(76 * 30)
    state = sampler.to_state()
    by_family = [0] * 5
    for low, family in ENERGY.census(state)["single"]:
        by_family[family] += 1
    mine = [0] * 5
    for r in table_of(sampler):
        mine[r.family] += r.plus + r.minus
    assert mine == by_family and sum(mine) == sampler.energy == ENERGY.total(state)


@pytest.mark.parametrize("tiles,radius", [(76, 1.6), (199, 2.5), (521, 3.7)])
def test_balance_and_fixed_data_with_a_pore(tiles, radius):
    state, chosen = with_obstacle(tiles, radius, "pore")
    assert chosen
    sampler = OpenSampler(state, 0.0, seed=("pore", tiles))
    start = table_of(sampler)
    assert any(not r.closed for r in start)
    inv = R.invariants(start)
    nets = set()
    for beta in (0.0, 0.0, 1.0, 2.0, 3.0, 4.0, math.inf, 0.0, math.inf):
        sampler.set_beta(beta)
        sampler.advance(sampler.n * 40)
        table = table_of(sampler)          # asserts 2 net + exit - entry = D for every ribbon
        assert R.invariants(table) == inv
        assert sum(r.plus + r.minus for r in table) == sampler.energy
        assert all(2 * r.net == r.lean_sum for r in table if r.closed)
        assert sampler.energy >= R.lower_bound(table)
        nets.add(tuple(r.net for r in table if not r.closed))
    assert len(nets) > 1                   # at a pore wall the net side is NOT conserved


def test_pins_keep_every_ribbon_closed_and_the_periodic_rule():
    state, chosen = with_obstacle(199, 2.5, "pin")
    sampler = OpenSampler(state, 0.0, seed="pin")
    held = sampler.frozen == 1
    assert 0 < held.sum() < sampler.n
    nb0, coord0, sect0 = sampler.nb.copy(), sampler.coord.copy(), sampler.sect.copy()
    # vertices inside the pinned region: every tile round them is pinned
    deep = np.array([all(state.tile_pinned[t] for t in state.vert_tiles[v]) for v in state.slot_vert])
    assert deep.sum() > 0
    for beta in (0.0, 2.0, math.inf):
        sampler.set_beta(beta)
        sampler.advance(sampler.n * 60)
        table = table_of(sampler)
        assert all(r.closed and 2 * r.net == r.lean_sum for r in table)
        assert (sampler.coord[held] == coord0[held]).all()
        assert (sampler.nb[deep] == nb0[deep]).all() and (sampler.sect[deep] == sect0[deep]).all()
    assert not (sampler.coord == coord0).all()
    sampler.set_beta(0.0)
    sampler.run_plain(sampler.n * 20)
    assert sampler.counts["PINNED"] > 0
    assert (sampler.coord[held] == coord0[held]).all() and (sampler.nb[deep] == nb0[deep]).all()


# ---------------------------------------------------------------- the sampler
@pytest.mark.parametrize("beta", [0.0, 1.0, 3.0, math.inf])
def test_plain_run_without_obstacle_repeats_the_m6_sampler(beta):
    a, b = FastSampler(cell(76), beta, seed=7), OpenSampler(cell(76), beta, seed=7)
    for attempts in (1, 9, 76 * 60, 3):
        a.run_general(attempts)
        b.run_plain(attempts)
        assert a.energy == b.energy
        assert (a.nb == b.nb).all() and (a.coord == b.coord).all() and (a.idx == b.idx).all()
    c = b.counts
    assert a.counts["ACCEPTED"] == c["ACCEPTED"] and c["OPEN"] == 0 and c["PINNED"] == 0
    b.verify()


def test_energy_and_every_flip_cost_agree_with_m3_with_pore_and_pins():
    state, _ = with_obstacle(199, 2.2, "pore", at=(0.3, 0.3))
    for t in O.tidy_tiles(state, O.obstacle_tiles(state, [("disc", 0.75, 0.7, 2.2)])[0]):
        state.pin(t)
    sampler = OpenSampler(state, 0.0, seed="m3")
    rng = np.random.default_rng(5)
    slot_of = {v: k for k, v in enumerate(state.slot_vert)}
    moved = 0
    for step in range(1500):
        assert sampler.energy == ENERGY.total(state)
        if step % 100 == 0:
            for v, k in slot_of.items():
                mine = sampler.flip_cost(k)
                status = state.can_flip(v)
                if status != 0:
                    assert isinstance(mine, str)
                else:
                    cost = ENERGY.flip_delta(state, v)
                    assert (mine == "FORBIDDEN") if cost == math.inf else (mine == cost)
        v = state.slot_vert[int(rng.integers(len(state.slot_vert)))]
        k = slot_of[v]
        mine = sampler.flip_cost(k)
        if isinstance(mine, str):
            continue
        status, new = state.flip(v)
        assert status == 0
        sampler.flip(k)
        del slot_of[v]
        slot_of[new] = k
        moved += 1
    assert moved > 100
    sampler.verify()


@pytest.mark.parametrize("kind", ["pore", "pin"])
def test_rejection_free_run_keeps_its_class_lists(kind):
    state, _ = with_obstacle(199, 2.5, kind)
    sampler = OpenSampler(state, 0.0, seed=("classes", kind))
    for beta in (0.0, 1.0, 2.5, 4.0, math.inf, 0.5):
        sampler.set_beta(beta)
        sampler.advance(sampler.n * 25)
        assert sampler.verify() == sampler.energy
        assert sum(sampler.class_counts().values()) <= sampler.n
    assert sampler.time == 6 * 25 * sampler.n


def test_rejection_free_and_plain_runs_have_the_same_law():
    # mean energy at beta = 1.5 on a cell with a pore: two independent estimates
    state, _ = with_obstacle(76, 1.6, "pore")
    means = []
    for mode in ("plain", "free"):
        values = []
        for seed in range(24):
            s = OpenSampler(state, 1.5, seed=(mode, seed))
            run = s.run_plain if mode == "plain" else s.advance
            run(s.n * 100)
            for _ in range(40):
                run(s.n * 10)
                values.append(s.energy)
        v = np.array(values, dtype=float).reshape(24, 40).mean(axis=1)
        means.append((v.mean(), v.std(ddof=1) / math.sqrt(len(v))))
    (a, ea), (b, eb) = means
    assert abs(a - b) < 4 * math.hypot(ea, eb)


def test_rejection_free_law_against_the_exact_listing_with_a_pore():
    # the 29-tile cell with the seven tiles round one vertex removed: 202 states
    state = cell(29)
    v = max(state.slot_vert, key=lambda v: (len(state.vert_tiles[v]), v))
    for t in list(state.vert_tiles[v]):
        state.remove_tile(t)
    listing = list_states(state, ENERGY)
    assert len(listing) == 202 and min(listing.energies) == 0
    beta = 1.0
    exact = listing.mean_energy(beta)
    runs = []
    for seed in range(32):
        s = OpenSampler(state, beta, seed=("exact", seed))
        s.advance(s.n * 100)
        total = 0
        for _ in range(200):
            s.advance(s.n * 5)
            total += s.energy
        runs.append(total / 200)
    runs = np.array(runs)
    assert abs(runs.mean() - exact) < 4 * runs.std(ddof=1) / math.sqrt(len(runs))


def test_first_passage_stop_and_time_grid():
    state, _ = with_obstacle(76, 1.6, "pore")
    s = OpenSampler(state, 0.0, seed="stop")
    s.advance(s.n * 50)
    s.set_beta(3.0)
    target = max(0, s.energy - 3)
    before = s.time
    hit = s.run_until(target, s.n * 5000)
    assert hit and s.energy <= target and before < s.time <= before + s.n * 5000
    s.set_beta(math.inf)
    t = s.time
    s.advance(1000)
    assert s.time == t + 1000              # the clock ends exactly on the grid, moves or not


def test_zones_freeze_the_cold_part():
    state, _ = with_obstacle(199, 2.5, "pore")
    s = OpenSampler(state, 0.0, seed="zones")
    pos = s.positions()
    zone = (np.hypot(*(pos - pos.mean(axis=0)).T) < 4.0).astype(np.int32)
    start_idx, start_coord = s.idx.copy(), s.coord.copy()
    s.set_zones(zone, [math.inf, 0.0])
    start_energy = s.energy
    s.advance(s.n * 20)
    moved = np.nonzero((s.coord != start_coord).any(axis=1))[0]
    assert len(moved) > 0
    # a vertex of the cold zone moves only by flips that do not raise the energy; the hot
    # zone alone can raise it, so energy above the start proves the hot zone was at work
    assert s.energy > start_energy
    assert (start_idx[zone == 0] == s.idx[zone == 0]).mean() > 0.8
    s.verify()


# ---------------------------------------------------------------- layouts
def test_check_layout_counts_and_refuses_a_hanging_tile():
    state, chosen = with_obstacle(199, 2.5, "pore")
    counts = O.check_layout(state)
    assert counts["tiles"] == 199 - len(chosen) and counts["euler"] == -1
    patch = O.round_patch(cell(521), (0.5, 0.5), 6.0)
    assert O.check_layout(patch)["euler"] == 1
    # cut the patch nearly in two: a tile left hanging by one edge must be refused
    centres = O.tile_centres(patch)
    order = np.argsort(np.hypot(*(centres - centres.mean(axis=0)).T))[::-1]
    broken = patch.copy()
    removed = 0
    with pytest.raises((ValueError, AssertionError)):
        for t in order:
            # remove outer tiles in an order that ignores the rule, checking after each
            if abs(centres[t, 1] - centres[:, 1].mean()) < 1.0:
                continue
            broken.remove_tile(int(t))
            removed += 1
            O.check_layout(broken)
    assert removed >= 1


def test_walls_and_rim_are_open_edges():
    state = cell(199)
    chosen = O.tidy_tiles(state, O.obstacle_tiles(state, [("disc", 0.5, 0.5, 2.5)])[0])
    wall = O.walls(state, [chosen])[0]
    for t in chosen:
        state.remove_tile(t)
    assert len(wall["edges"]) == len(wall["midpoints"]) > 0
    for low, family in wall["edges"]:
        assert len(state.edge_tiles[(state.canonical(low), family)]) == 1


# ---------------------------------------------------------------- small rings
def test_decagon_ring_has_two_heights_that_flips_do_not_join():
    from scripts.m7.rings import classify_decagon
    out = classify_decagon(lambda text: None)
    assert out["tilings"] == 786
    assert sorted(out["heights"].values()) == [393, 393]
    assert out["groups"] == 2 and out["four_level"] == 0


def test_ring_cut_from_a_cell_has_one_height_and_one_flip_group():
    from scripts.m7.rings import RINGS, classify, ring_from_patch
    name, tiles, centre, radius, hole = RINGS[0]
    state, wall_vertex, rim_vertex, removed = ring_from_patch(tiles, centre, radius, hole)
    out = classify(name, state, wall_vertex, rim_vertex, lambda text: None)
    assert out["tilings"] == 600 and out["four_level"] == 456
    assert list(out["heights"]) == [0] and out["groups"] == 1 and out["four_level_groups"] == 1
    assert out["constant"]


# ---------------------------------------------------------------- local order map
def test_local_order_is_high_on_the_ideal_tiling_and_low_on_a_random_one():
    state = cell(521)
    peaks = penrose_peaks(state)
    assert peaks.shape == (10, 2)
    lengths = np.hypot(*peaks.T)
    assert np.allclose(np.sort(lengths)[:5], 7.73, atol=0.03)       # the cell is an approximant
    assert np.allclose(np.sort(lengths)[5:], 12.51, atol=0.03)
    ideal = OpenSampler(state, 0.0, seed="order")
    pos = ideal.positions()
    high = local_order(pos, peaks, at=pos[::25], periods=state.periods).mean()
    ideal.advance(ideal.n * 300)
    pos = ideal.positions()
    low = local_order(pos, peaks, at=pos[::25], periods=state.periods).mean()
    assert high > 0.3 and low < 0.75 * high
