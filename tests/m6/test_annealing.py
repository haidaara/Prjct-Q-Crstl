"""M6 unit tests: the general run of the compiled sampler (stop at a target, heat-bath rule,
zones), the schedule library, the annealing run, the statistics, and the torus position."""
import math
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from src.annealing import schedules as S  # noqa: E402
from src.annealing.runner import WindowCounter, anneal, disc_zone, make_sampler  # noqa: E402
from src.annealing.survival import kaplan_meier, mean_with_error, quantile_time, wilson  # noqa: E402
from src.energy.matching_rules import MatchingRuleEnergy  # noqa: E402
from src.lattice.approximant import make_approximant  # noqa: E402
from src.lattice.shift import half_turn, state_key  # noqa: E402
from src.measures.perp import window_report  # noqa: E402
from src.measures.torus import Torus  # noqa: E402
from src.sampler import fast  # noqa: E402
from src.sampler.exact import list_states  # noqa: E402
from src.sampler.fast import FastSampler, acceptance_table  # noqa: E402

pytestmark = pytest.mark.skipif(not fast.available(), reason="no C compiler")
ENERGY = MatchingRuleEnergy.four_level()
CELL = {11: (1, 1), 29: (2, 1), 76: (3, 2), 199: (5, 3)}


def cell(tiles):
    return make_approximant(*CELL[tiles])


def same(a, b):
    return ((a.nb == b.nb).all() and (a.idx == b.idx).all() and (a.coord == b.coord).all()
            and (a.pick == b.pick).all() and (a.accept == b.accept).all() and a.energy == b.energy
            and a.attempts == b.attempts and a.counts == b.counts
            and a.accepted_by_delta == b.accepted_by_delta)


def next_picks(sampler, count):
    """The next ``count`` picks of the sampler, read from a copy of its stream."""
    out = np.zeros(count, dtype=np.int32)
    fast.library().qc_draw(sampler.n, sampler.pick.copy(), sampler.accept.copy(), count, out, 0,
                           np.zeros(1))
    return out


# ---------------------------------------------------------------- the general run
@pytest.mark.parametrize("beta", [0.0, 1.0, 3.0, math.inf])
def test_general_run_with_defaults_repeats_the_plain_run(beta):
    a, b = FastSampler(cell(76), beta, seed=11), FastSampler(cell(76), beta, seed=11)
    for attempts in (1, 7, 76 * 40, 5):
        a.run_attempts(attempts)
        b.run_general(attempts)
        assert same(a, b)
    a.verify()


def test_run_until_stops_at_the_flip_that_reaches_the_target():
    for seed in range(12):
        a = make_sampler(cell(76), seed, hot_sweeps=50)
        b = make_sampler(cell(76), seed, hot_sweeps=50)
        assert a.energy > 2
        a.set_beta(3.0)
        b.set_beta(3.0)
        assert a.run_until(2, 10 ** 7)
        assert a.energy == 2
        t = a.attempts
        b.run_attempts(t - 1)
        assert b.energy > 2              # one attempt earlier it was not there
        b.run_attempts(1)
        assert same(a, b)                # and the cut run is the uncut run


def test_run_until_never_exceeds_the_cap_and_starts_done_if_already_there():
    a = make_sampler(cell(76), 3, hot_sweeps=50)
    a.set_beta(0.0)
    assert not a.run_until(-5, 1234)
    assert a.attempts == 1234
    b = FastSampler(cell(76), 3.0, seed=1)
    assert b.energy == 2 and b.run_until(2, 1000) and b.attempts == 0


def test_acceptance_tables():
    m = acceptance_table(1.5)
    assert m[12] == 1.0 and m[10] == 1.0 and m[14] == pytest.approx(math.exp(-3.0))
    h = acceptance_table(1.5, "heat_bath")
    assert h[12] == 0.5 and h[14] == pytest.approx(1 / (1 + math.exp(3.0)))
    assert h[10] + h[14] == pytest.approx(1.0)            # p(-d) + p(d) = 1
    assert h[10] / h[14] == pytest.approx(math.exp(3.0))  # detailed balance
    cold = acceptance_table(math.inf, "heat_bath")
    assert cold[10] == 1.0 and cold[12] == 0.5 and cold[14] == 0.0
    assert acceptance_table(math.inf)[14] == 0.0
    with pytest.raises(ValueError):
        acceptance_table(1.0, "kawasaki")


def test_heat_bath_samples_the_boltzmann_weights_of_the_11_tile_cell():
    listing = list_states(cell(11), ENERGY)
    beta = 1.0
    exact = listing.level_probabilities(beta)
    s = FastSampler(cell(11), beta, seed=5)
    s.run_general(11 * 500, rule="heat_bath")
    counts, samples = {e: 0 for e in exact}, 20000
    for _ in range(samples):
        s.run_general(11 * 20, rule="heat_bath")      # 20 sweeps apart: far more than tau
        counts[s.energy] += 1
    chi2 = sum((counts[e] - samples * p) ** 2 / (samples * p) for e, p in exact.items())
    assert chi2 < 13.8                                # 2 degrees of freedom, p = 0.001
    s.verify()


def test_heat_bath_refuses_half_of_the_free_moves_at_zero_temperature():
    s = FastSampler(cell(199), math.inf, seed=2)
    free, taken = 0, 0
    for _ in range(30000):
        c = int(next_picks(s, 1)[0])
        cost = s.flip_cost(c)
        accepted = s.counts["ACCEPTED"]
        s.run_general(1, rule="heat_bath")
        if cost == 0:
            free += 1
            taken += s.counts["ACCEPTED"] - accepted
        else:
            assert s.counts["ACCEPTED"] == accepted      # from the lowest level every other move costs
    assert s.energy == 2 and set(s.accepted_by_delta) == {0}
    assert free > 300 and abs(taken / free - 0.5) < 4 * 0.5 / math.sqrt(free)


def test_two_zones_at_one_temperature_are_one_zone():
    a, b = FastSampler(cell(76), 1.0, seed=4), FastSampler(cell(76), 1.0, seed=4)
    zone = (np.arange(76) % 2).astype(np.int32)
    a.run_general(76 * 30)
    b.run_general(76 * 30, betas=[1.0, 1.0], zone=zone)
    assert same(a, b)


def test_zone_decides_the_temperature_of_each_move():
    s = make_sampler(cell(76), 9, hot_sweeps=20)
    zone = (np.arange(76) < 30).astype(np.int32)       # zone 1 hot (beta 0), zone 0 at zero temperature
    seen = {(z, kind): 0 for z in (0, 1) for kind in ("up_taken", "up_refused")}
    for _ in range(6000):
        c = int(next_picks(s, 1)[0])
        cost = s.flip_cost(c)
        before = s.energy
        s.run_general(1, betas=[math.inf, 0.0], zone=zone)
        if isinstance(cost, str):
            assert s.energy == before
        elif cost <= 0:
            assert s.energy == before + cost
        else:
            taken = s.energy == before + cost
            assert taken == (zone[c] == 1)
            seen[(int(zone[c]), "up_taken" if taken else "up_refused")] += 1
    assert seen[(1, "up_taken")] > 20 and seen[(0, "up_refused")] > 20
    s.verify()
    with pytest.raises(ValueError):
        s.run_general(1, betas=[1.0], zone=zone)


# ---------------------------------------------------------------- schedules
def test_schedules():
    lin = S.linear_beta(0.0, 4.0, 9, 1000)
    assert [st.beta for st in lin.stages] == [0.5 * k for k in range(9)]
    assert lin.sweeps == 1000 and [st.sweeps for st in lin.stages] == [112] + [111] * 8
    assert lin.boundaries(76)[-1] == 76000 and lin.boundaries(76)[0] == 112 * 76
    geo = S.geometric_temperature(2.0, 0.25, 4, 400)
    temps = [1 / st.beta for st in geo.stages]
    assert temps[0] == pytest.approx(2.0) and temps[-1] == pytest.approx(0.25)
    assert temps[1] / temps[0] == pytest.approx(temps[2] / temps[1]) == pytest.approx(0.5)
    lt = S.linear_temperature(2.0, 0.5, 4, 40)
    assert [1 / st.beta for st in lt.stages] == pytest.approx([2.0, 1.5, 1.0, 0.5])
    tj = S.tang_jaric_cooling(2000)
    assert [st.beta for st in tj.stages] == [0, .25, .5, .75, 1, 1.25, 1.5, 1.75, 2, 2.25, 2.5, 3, 3.5, 4]
    assert tj.sweeps == 28000
    both = S.hold(3.0, 10).then(S.quench(5))
    assert both.stages[-1].beta == math.inf and both.sweeps == 15
    region = S.damage(0.0, 50, beta_rest=4.0)
    assert region.stages[0].hot_beta == 0.0 and region.stages[0].beta == 4.0
    with pytest.raises(ValueError):
        S.Stage(-1.0, 5)
    with pytest.raises(ValueError):
        S.Stage(1.0, 2.5)


# ---------------------------------------------------------------- the annealing run
def test_anneal_is_the_uncut_run_and_reads_at_the_set_attempts():
    schedule = S.linear_beta(0.0, 4.0, 5, 200).then(S.quench(40))
    a = make_sampler(cell(76), 21, hot_sweeps=30)
    b = make_sampler(cell(76), 21, hot_sweeps=30)
    energies = []
    out = anneal(a, schedule, readings=[0, 100, 76 * 40, 76 * 41, 76 * 240], observe=lambda s: (s.attempts, s.energy))
    assert [t for t, _ in out["observed"]] == [0, 100, 76 * 40, 76 * 41, 76 * 240]
    first, t = None, 0
    for stage in schedule.stages:                      # the same schedule one attempt at a time
        b.set_beta(stage.beta)
        for _ in range(stage.sweeps * 76):
            b.run_attempts(1)
            t += 1
            if first is None and b.energy <= 2:
                first = t
        energies.append(b.energy)
    assert same(a, b)
    assert out["first_passage"] == first and out["stage_energy"] == energies
    assert out["final_energy"] == b.energy and out["attempts"] == 76 * 240


def test_anneal_with_a_heated_disc_damages_only_the_disc_at_first():
    s = FastSampler(cell(199), 4.0, seed=8)
    zone = disc_zone(s, 0.2)
    assert zone.sum() == 40
    before = s.coord.copy()
    out = anneal(s, S.damage(0.0, 30, beta_rest=math.inf), zone=zone, target=None)
    moved = np.nonzero((s.coord != before).any(axis=1))[0]
    assert out["final_energy"] > 2 and out["first_passage"] is None
    assert zone[moved].mean() > 0.6                    # free moves outside can follow, the damage starts inside
    with pytest.raises(ValueError):
        anneal(s, S.damage(0.0, 3, beta_rest=4.0))


def test_disc_zone_is_the_nearest_vertices():
    s = FastSampler(cell(199), 1.0, seed=0)
    for fraction in (0.0, 0.1, 0.5, 1.0):
        assert disc_zone(s, fraction).sum() == round(fraction * 199)
    zone = disc_zone(s, 0.3, centre_slot=17)
    assert zone[17] == 1


def test_zero_temperature_always_heals_the_29_tile_cell():
    # exact fact from the full listing: no state of the 29-tile cell is a trap (M6 research)
    for seed in range(40):
        s = make_sampler(cell(29), seed, hot_sweeps=40)
        out = anneal(s, S.quench(3000))
        assert out["final_energy"] == 2 and out["first_passage"] is not None


def test_window_counter_is_the_m2_count():
    s = make_sampler(cell(76), 2, hot_sweeps=30)
    counter = WindowCounter(s)
    for _ in range(6):
        assert counter.outside(s) == window_report(s.to_state(), "mean")["outside"]
        s.set_beta(2.0)
        s.run(3)


# ---------------------------------------------------------------- statistics
def test_wilson_interval():
    p, low, high = wilson(9, 10)
    assert p == 0.9 and low == pytest.approx(0.596, abs=0.002) and high == pytest.approx(0.982, abs=0.002)
    assert wilson(0, 20)[1] == 0.0 and wilson(0, 20)[2] == pytest.approx(0.161, abs=0.002)
    assert wilson(20, 20)[2] == 1.0 and wilson(20, 20)[1] == pytest.approx(0.839, abs=0.002)


def test_kaplan_meier_keeps_unfinished_runs():
    # textbook example: times 1, 2+, 3, 4+, 5 ('+' = unfinished)
    t, s = kaplan_meier([1, 2, 3, 4, 5], [True, False, True, False, True])
    assert list(t) == [1, 3, 5]
    assert s == pytest.approx([0.8, 0.8 * (2 / 3), 0.0])
    # all finished: the curve is the plain share
    t, s = kaplan_meier([3, 1, 2, 2], [True] * 4)
    assert list(t) == [1, 2, 3] and s == pytest.approx([0.75, 0.25, 0.0])


def test_quantile_time():
    times = np.arange(1.0, 102.0)
    value, low, high = quantile_time(times, np.ones(101, bool), 0.5)
    assert value == 51 and low < 51 < high and 35 < low and high < 67
    # more than half unfinished: the median is not reached
    value, low, high = quantile_time([1, 2, 9, 9, 9, 9], [True, True, False, False, False, False], 0.5)
    assert value == math.inf and high == math.inf
    assert mean_with_error([1.0, 3.0]) == (2.0, pytest.approx(1.0))


# ---------------------------------------------------------------- torus position
def test_torus_odd_quantity_changes_sign_under_the_half_turn_and_ignores_shifts():
    start = cell(29)
    torus = Torus(start)
    s = make_sampler(start, 3, hot_sweeps=20)
    s.set_beta(1.0)
    for _ in range(8):
        s.run(5)
        state = s.to_state()
        x = s.perp().mean(axis=0)
        xt = FastSampler(half_turn(state), 1.0).perp().mean(axis=0)
        for m in ((1, 0), (0, 1), (1, 2)):
            assert torus.odd(x, m) == pytest.approx(-torus.odd(xt, m), abs=1e-9)
            assert torus.even(x, m) == pytest.approx(torus.even(xt, m), abs=1e-9)


def test_torus_position_is_a_function_of_the_state():
    start = cell(11)
    torus = Torus(start)
    s = FastSampler(start, 0.0, seed=1)
    seen = {}
    for _ in range(3000):                               # the 20 states are met in many shifted copies
        s.run_attempts(3)
        key = state_key(s.to_state())
        value = tuple(round(float(torus.odd(s.perp().mean(axis=0), m)), 8) for m in ((1, 0), (0, 1)))
        assert seen.setdefault(key, value) == value
    assert len(seen) == 20


# ---------------------------------------------------------------- helpers of the scripts
def test_quick_key_names_the_same_classes_as_the_core():
    from scripts.m6.common import quick_key
    for tiles, steps in ((11, 1500), (29, 1500)):
        s = FastSampler(cell(tiles), 0.5, seed=3)
        forward, back = {}, {}
        for _ in range(steps):
            s.run_attempts(2)
            a, b = state_key(s.to_state()), quick_key(s)
            assert forward.setdefault(a, b) == b and back.setdefault(b, a) == a
        assert len(forward) == len(back) and (tiles != 11 or len(forward) == 20)


def test_free_plateau_and_way_down_on_the_29_tile_cell():
    from scripts.m6.common import free_plateau, way_down
    listing = list_states(cell(29), ENERGY)
    s = FastSampler(cell(29), 1.0, seed=0)
    states, lowering, complete = free_plateau(s)
    assert len(states) == 16 and lowering == 0 and complete      # one of the two sets of 16 (M4)
    assert s.energy == 2
    found, seen, complete = way_down(s, 2)
    assert not found and complete and seen > 16                  # nothing lies below the lowest level
    assert min(listing.energies) == 2
