"""M4 tests: state names up to a shift, random streams, the two samplers, the old rule and its
cures, exact tables, the census without flips, and the error tools.

Statistical tests use fixed seeds, so they are deterministic; their thresholds are set where
a correct sampler fails about once in ten thousand choices of seed.
"""
import json
import math
import random
import sys
from collections import Counter
from fractions import Fraction
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.m3.common import random_flips, shift_class_key as m3_key  # noqa: E402
from scripts.m4.census import region_census, torus_census  # noqa: E402
from scripts.m4.common import reference_patch, with_pins, with_pore  # noqa: E402
from src.energy.matching_rules import INF, MatchingRuleEnergy, four_level_delta  # noqa: E402
from src.lattice.approximant import make_approximant  # noqa: E402
from src.lattice.shift import half_turn, mean_index, shift_class_key, state_from_key, state_key  # noqa: E402
from src.lattice.state import FlipStatus, TilingState  # noqa: E402
from src.measures.perp import perp_width  # noqa: E402
from src.sampler import errors  # noqa: E402
from src.sampler.classes import FlipClasses  # noqa: E402
from src.sampler.exact import (detailed_balance_violations, exact_tau_int, flippable_table,  # noqa: E402
                               list_states, metropolis_table, row_sum_defect, stationarity_defect)
from src.sampler.metropolis import MetropolisSampler, acceptance, validate_beta  # noqa: E402
from src.sampler.rejection_free import RejectionFreeSampler  # noqa: E402
from src.sampler.streams import BLOCK, Stream  # noqa: E402
from src.sampler.variants import FlippablePickSampler  # noqa: E402

ENERGY = MatchingRuleEnergy.four_level()
DONE = FlipStatus.DONE


@pytest.fixture(scope="module")
def cell11():
    return list_states(make_approximant(1, 1), ENERGY)


@pytest.fixture(scope="module")
def patch27():
    return list_states(reference_patch(2.6), ENERGY)


def evolve(rows, start, steps):
    """Row vector e_start P^steps for a table given as rows of {target: probability}."""
    p = [0.0] * len(rows)
    p[start] = 1.0
    for _ in range(steps):
        new = [0.0] * len(rows)
        for i, pi in enumerate(p):
            if pi:
                for j, pij in rows[i].items():
                    new[j] += pi * pij
        p = new
    return p


def z_score(value, error, exact):
    return (value - exact) / error


# ---------------------------------------------------------------------------- state names
def test_shift_key_names_the_same_classes_as_the_m3_helper():
    rng = random.Random(5)
    for p, q in ((1, 1), (2, 1)):
        state = make_approximant(p, q)
        seen = {}
        for _ in range(150):
            random_flips(state, 7, rng)
            new, old = shift_class_key(state), m3_key(state)
            assert seen.setdefault(new, old) == old            # one new name, one old name
        assert len(set(seen.values())) == len(seen)            # and the other way round


def test_shift_key_ignores_zero_sum_shifts_and_sees_index_shifts():
    state = make_approximant(2, 1)
    random_flips(state, 60, random.Random(2))
    key = shift_class_key(state)
    for d in ((0, 0, 1, 0, -1), (3, -1, 0, -2, 0), (0, 5, -5, 0, 0)):
        faces = [(tuple(a + b for a, b in zip(base, d)), i, j) for base, i, j in state.faces]
        moved = TilingState(faces, periods=state.periods, index_offset=0, four_level=True)
        assert shift_class_key(moved) == key
    rebuilt = state_from_key(key, state)
    assert shift_class_key(rebuilt) == key and ENERGY.total(rebuilt) == ENERGY.total(state)
    assert rebuilt.four_level


def test_state_key_of_a_fixed_outline_is_its_faces():
    patch = reference_patch(2.2)
    assert state_key(patch) == tuple(sorted(patch.faces))
    with pytest.raises(ValueError):
        shift_class_key(patch)


def test_half_turn_keeps_the_energy_and_reverses_the_index(cell11):
    rng = random.Random(3)
    for p, q in ((1, 1), (2, 1), (3, 2)):
        state = make_approximant(p, q)
        for _ in range(6):
            random_flips(state, 300, rng)
            turned = half_turn(state)
            assert ENERGY.total(turned) == ENERGY.total(state)
            assert mean_index(turned) + mean_index(state) == pytest.approx(5.0)
            assert shift_class_key(half_turn(turned)) == shift_class_key(state)
            assert turned.four_level and turned.n_tiles == state.n_tiles
    index = [mean_index(cell11.state(i)) for i in range(len(cell11))]
    image = [cell11.index[state_key(half_turn(cell11.state(i)))] for i in range(len(cell11))]
    assert sorted(image) == list(range(len(cell11)))
    assert all(cell11.energies[i] == cell11.energies[j] for i, j in enumerate(image))
    for beta in (0.0, 0.7, 3.0):
        assert cell11.mean(index, beta) == pytest.approx(2.5, abs=1e-12)


# ---------------------------------------------------------------------------- streams
@pytest.mark.parametrize("generator", ["mt19937", "pcg64"])
def test_stream_rewind_and_checkpoint(generator):
    a = Stream(7, "pick", generator)
    for _ in range(BLOCK - 3):
        a.uniform()
    a.mark()
    first = [a.uniform() for _ in range(10)]        # crosses the end of a block
    a.rewind()
    assert [a.uniform() for _ in range(10)] == first
    saved = json.loads(json.dumps(a.save()))
    tail = [a.uniform() for _ in range(3 * BLOCK)]
    b = Stream.load(saved)
    assert [b.uniform() for _ in range(3 * BLOCK)] == tail
    assert b.drawn == a.drawn
    fresh = Stream(7, "pick", generator)
    assert [fresh.uniform() for _ in range(10)] != [Stream(7, "accept", generator).uniform() for _ in range(10)]
    assert all(0 <= fresh.below(13) < 13 for _ in range(1000))


def test_two_generators_are_different_and_uniform():
    for generator in ("mt19937", "pcg64"):
        s = Stream(11, "x", generator)
        values = [s.uniform() for _ in range(20000)]
        assert abs(sum(values) / len(values) - 0.5) < 0.01
        assert min(values) >= 0.0 and max(values) < 1.0
    assert Stream(1, "x", "mt19937").uniform() != Stream(1, "x", "pcg64").uniform()
    with pytest.raises(ValueError):
        Stream(1, "x", "lcg")


# ---------------------------------------------------------------------------- temperature
def test_temperature_validation():
    for bad in (-0.1, float("nan"), "warm", None):
        with pytest.raises(ValueError):
            validate_beta(bad)
    assert validate_beta(0) == 0.0 and validate_beta(math.inf) == math.inf
    assert acceptance(1.0, -2) == 1.0 and acceptance(1.0, 0) == 1.0
    assert acceptance(1.0, 2) == pytest.approx(math.exp(-2))
    assert acceptance(math.inf, 2) == 0.0 and acceptance(0.0, 2) == 1.0
    with pytest.raises(ValueError):
        MetropolisSampler(make_approximant(1, 1), ENERGY, -1.0)
    with pytest.raises(ValueError):
        RejectionFreeSampler(make_approximant(1, 1), ENERGY, 1.0, clock="exponential")


# ---------------------------------------------------------------------------- plain sampler
def test_seeded_repeatability():
    runs = []
    for seed in (3, 3, 4):
        s = MetropolisSampler(make_approximant(2, 1), ENERGY, 1.0, seed=seed)
        runs.append((s.run(200), s.state.signature(), dict(s.counts)))
    assert runs[0] == runs[1]
    assert runs[0][0] != runs[2][0]


def test_refused_moves_leave_no_trace_and_counters_add_up():
    state = make_approximant(3, 2)
    s = MetropolisSampler(state, ENERGY, 1.5, seed=8)
    refused = 0
    for _ in range(4000):
        before = state.signature()
        flips = state.flip_count
        outcome = s.step()
        if outcome == "ACCEPTED":
            assert state.flip_count == flips + 1
            c, _, delta, _, new_centre = s.last
            assert new_centre in state.vert_tiles and c not in state.vert_tiles
        else:
            refused += 1
            assert state.signature() == before and state.flip_count == flips
    assert refused > 1000
    assert sum(s.counts.values()) == s.attempts == 4000
    assert state.flip_count == s.counts["ACCEPTED"]            # no trial flips: nothing is undone
    assert sum(s.accepted_by_delta.values()) == s.counts["ACCEPTED"]
    assert set(s.accepted_by_delta) <= {-2, 0, 2}
    assert s.counts["FORBIDDEN"] > 0 and s.counts["THERMAL"] > 0
    s.verify()


def test_a_number_is_drawn_only_when_the_energy_would_rise():
    s = MetropolisSampler(make_approximant(3, 2), ENERGY, 1.0, seed=1)
    uphill = 0
    for _ in range(3000):
        s.step()
        _, outcome, delta, u, _ = s.last
        if delta is not None and delta != INF and delta > 0:
            uphill += 1
            assert u is not None
        else:
            assert u is None
    assert s.accept_stream.drawn == uphill and s.pick_stream.drawn == 3000


def test_refused_flips_cost_infinity_and_are_never_made():
    state = make_approximant(3, 2)
    random_flips(state, 3000, random.Random(1))
    forbidden = [v for v in state.slot_vert if state.flip_plan(v)[0] is FlipStatus.FORBIDDEN]
    assert forbidden
    for v in forbidden:
        plan = state.flip_plan(v)[1]
        assert four_level_delta(ENERGY, state, plan) == INF       # called on a refused flip on purpose
        assert ENERGY.flip_delta(state, v) == INF
    classes = FlipClasses(state, ENERGY)
    assert not set(forbidden) & set(classes.where)
    with pytest.raises(KeyError):
        classes.flip(forbidden[0])


def test_failed_step_is_retried_on_the_same_numbers(monkeypatch):
    a = MetropolisSampler(make_approximant(2, 1), ENERGY, 0.0, seed=21)
    b = MetropolisSampler(make_approximant(2, 1), ENERGY, 0.0, seed=21)
    real_flip = a.state.flip
    calls = {"n": 0}

    def failing(c):
        calls["n"] += 1
        if calls["n"] == 3:
            raise RuntimeError("simulated failure")
        return real_flip(c)

    monkeypatch.setattr(a.state, "flip", failing)
    failures = 0
    for _ in range(200):
        before = (a.attempts, dict(a.counts), a.energy, a.pick_stream.drawn, a.accept_stream.drawn,
                  a.state.signature())
        try:
            a.step()
        except RuntimeError:
            failures += 1
            assert before == (a.attempts, dict(a.counts), a.energy, a.pick_stream.drawn,
                              a.accept_stream.drawn, a.state.signature())
            a.step()                                   # the retry
        b.step()
        assert a.last == b.last
    assert failures == 1 and a.state.signature() == b.state.signature() and a.energy == b.energy


@pytest.mark.parametrize("generator", ["mt19937", "pcg64"])
def test_checkpoint_and_restart_metropolis(generator):
    s = MetropolisSampler(make_approximant(2, 1), ENERGY, 1.0, seed=5, generator=generator)
    s.run(40)
    saved = json.loads(json.dumps(s.checkpoint()))
    rest = s.run(60)
    t = MetropolisSampler.restore(saved, ENERGY)
    assert t.run(60) == rest
    assert t.state.signature() == s.state.signature()
    assert t.counts == s.counts and t.attempts == s.attempts and t.energy == s.energy
    with pytest.raises(ValueError):
        MetropolisSampler.restore(saved, MatchingRuleEnergy(e_single=2))
    with pytest.raises(ValueError):
        RejectionFreeSampler.restore(saved, ENERGY)


def test_pinned_tiles_never_move():
    state = reference_patch(3.0)
    pinned = with_pins(state, 1.2)
    faces = {t: state.face(t) for t in pinned}
    s = MetropolisSampler(state, ENERGY, 0.3, seed=2)
    s.run(300)
    assert s.counts["PINNED"] > 0 and s.counts["OPEN"] > 0
    assert all(state.face(t) == faces[t] for t in pinned)
    s.verify()
    r = RejectionFreeSampler(reference_patch(3.0), ENERGY, 0.3, seed=2)
    with_pins(r.state, 1.2)
    r.classes.rebuild()
    for _ in range(300):
        r.step()
    assert all(r.state.face(t) == faces[t] for t in pinned)
    r.verify()


def test_zero_temperature_accepts_no_uphill_move():
    s = MetropolisSampler(make_approximant(3, 2), ENERGY, 0.0, seed=4)
    s.run(30)
    s.set_beta(math.inf)
    start = s.energy
    series = s.run(60)
    assert all(b <= a for a, b in zip([start] + series, series))
    assert not any(d > 0 for d in MetropolisSampler(make_approximant(1, 1), ENERGY, math.inf).accepted_by_delta)
    assert s.energy == 2                         # a 76-tile cell quenches to its two forced mismatches


# ---------------------------------------------------------------------------- exact tables
def test_listing_of_the_11_tile_cell(cell11):
    assert len(cell11) == 20 and cell11.levels() == {2: 8, 4: 10, 6: 2}
    for beta, exact in ((0.5, 2.706330), (1.0, 2.303859), (2.0, 2.045088)):
        assert cell11.mean_energy(beta) == pytest.approx(exact, abs=5e-7)
    assert cell11.energy_variance(1.0) / 11 == pytest.approx(0.04969, abs=1e-5)
    for i in range(len(cell11)):
        state = cell11.state(i)
        assert ENERGY.total(state) == cell11.energies[i] and state_key(state) == cell11.keys[i]
        assert len(cell11.moves[i]) + sum(cell11.blocked[i].values()) == cell11.n_vertices == 11


def test_exact_width_fixtures_of_the_11_tile_cell(cell11):
    widths = [perp_width(cell11.state(i))["W2"] for i in range(len(cell11))]
    assert cell11.mean(widths, 0.0) == pytest.approx(0.794306, abs=5e-7)
    assert cell11.mean(widths, 1.0) == pytest.approx(0.767195, abs=5e-7)


@pytest.mark.parametrize("x", [Fraction(1, 2), Fraction(1, 3), Fraction(2, 7), Fraction(1)])
def test_detailed_balance_of_the_move_rule_by_arithmetic(cell11, patch27, x):
    for listing in (cell11, patch27):
        rows = metropolis_table(listing, x)
        weights = listing.weights(x)
        assert row_sum_defect(rows) == 0
        assert all(p >= 0 for row in rows for p in row.values())
        assert detailed_balance_violations(rows, weights) == []
        assert stationarity_defect(rows, weights) == 0
        # the number of picks from mu to nu equals the number from nu to mu
        for i in range(len(listing)):
            for j, (k, delta) in listing.targets(i).items():
                assert listing.targets(j)[i] == (k, -delta)


def test_old_rule_is_biased_by_the_number_of_flippable_places(patch27):
    x = Fraction(1, 3)
    boltzmann = patch27.weights(x)
    biased = [w * patch27.flippable(i) for i, w in enumerate(boltzmann)]
    old = flippable_table(patch27, x)
    assert row_sum_defect(old) == 0
    assert detailed_balance_violations(old, biased) == []        # reversible for F exp(-beta E)
    assert stationarity_defect(old, biased) == 0
    assert detailed_balance_violations(old, boltzmann)           # and not for exp(-beta E)
    assert stationarity_defect(old, boltzmann) != 0
    cured = flippable_table(patch27, x, hastings=True)
    assert row_sum_defect(cured) == 0
    assert detailed_balance_violations(cured, boltzmann) == []
    assert len({patch27.flippable(i) for i in range(len(patch27))}) > 3


def test_a_wrong_rule_fails_the_arithmetic_check(cell11):
    x = Fraction(1, 2)
    rows = metropolis_table(cell11, x)
    i = next(i for i in range(len(cell11)) if any(d > 0 for _, d in cell11.moves[i]))
    j = next(j for j, d in cell11.moves[i] if d > 0)
    rows[i][i] -= rows[i][j]
    rows[i][j] *= 2                                              # uphill moves accepted twice too often
    assert detailed_balance_violations(rows, cell11.weights(x)) == [(min(i, j), max(i, j))]


# ---------------------------------------------------------------------------- census without flips
def test_census_without_flips_finds_exactly_the_flip_listing(cell11):
    keys, rooted = torus_census(1, 1)
    assert keys == set(cell11.keys) and rooted == 20 * 11
    for build in (lambda: reference_patch(2.2), lambda: reference_patch(2.6)):
        state = build()
        assert region_census(state)[0] == set(list_states(state, ENERGY).keys)
    for change, radius in ((with_pore, 0.9), (with_pins, 0.9), (with_pore, 1.2)):
        state = reference_patch(3.0)
        assert change(state, radius)
        listing = list_states(state, ENERGY)
        assert region_census(state)[0] == set(listing.keys) and len(listing) > 100


# ---------------------------------------------------------------------------- the program follows the rule
def kernel_chi2(listing, start, beta, attempts, seed, sampler_class=MetropolisSampler):
    """Chi-square of next-state counts against the exact table. Given the present state the
    next step is an independent trial, so no correction for correlations is needed."""
    rows = metropolis_table(listing, math.exp(-beta))
    s = sampler_class(start, ENERGY, beta, seed=seed)
    seen = Counter()
    here = listing.index[state_key(s.state)]
    for _ in range(attempts):
        outcome = s.step()
        there = listing.index[state_key(s.state)] if outcome == "ACCEPTED" else here
        seen[(here, there)] += 1
        here = there
    visits = Counter()
    for (i, _), n in seen.items():
        visits[i] += n
    groups = []
    for i, n in visits.items():
        groups.append(([seen.get((i, j), 0) for j in rows[i]], [n * p for p in rows[i].values()]))
        assert all(j in rows[i] for (a, j) in seen if a == i)
    return errors.grouped_chi2(groups)


def test_metropolis_follows_the_exact_table(cell11, patch27):
    chi2, dof, prob = kernel_chi2(cell11, make_approximant(1, 1), 1.0, 60000, seed=1)
    assert dof > 60 and prob > 1e-4 and 0.6 < chi2 / dof < 1.5
    chi2, dof, prob = kernel_chi2(patch27, reference_patch(2.6), 0.7, 60000, seed=2)
    assert dof > 150 and prob > 1e-4 and 0.7 < chi2 / dof < 1.3


def test_a_wrong_acceptance_is_caught_by_the_kernel_test(cell11, monkeypatch):
    import src.sampler.metropolis as module

    monkeypatch.setattr(module, "acceptance", lambda beta, delta: 1.0 if delta <= 0 else math.exp(-0.9 * beta * delta))
    chi2, dof, prob = kernel_chi2(cell11, make_approximant(1, 1), 1.0, 60000, seed=1)
    assert prob < 1e-6


# ---------------------------------------------------------------------------- rejection-free sampler
@pytest.mark.parametrize("build", [lambda: make_approximant(1, 1), lambda: make_approximant(2, 1),
                                   lambda: make_approximant(3, 2), lambda: reference_patch(3.0)])
def test_class_lists_equal_a_rescan_after_every_flip(build):
    for beta in (0.0, 1.5):
        r = RejectionFreeSampler(build(), ENERGY, beta, seed=6)
        for _ in range(250):
            assert r.step() is not None
            r.classes.check()
        r.verify()
        assert sum(r.moves_by_delta.values()) == r.moves == 250


def test_class_lists_with_a_pore_and_with_pins():
    for change in (with_pore, with_pins):
        state = reference_patch(3.3)
        change(state, 1.0)
        r = RejectionFreeSampler(state, ENERGY, 0.5, seed=3)
        for _ in range(250):
            r.step()
            r.classes.check()
        assert set(r.moves_by_delta) & {-1, 1}                   # open edges give odd steps
        r.verify()


def test_geometric_wait_has_the_right_law():
    r = RejectionFreeSampler(make_approximant(1, 1), ENERGY, 1.0, seed=9)
    for q in (0.03, 0.4, 1.0):
        waits = [r._draw_wait(q) for _ in range(40000)]
        assert min(waits) >= 1
        assert sum(waits) / len(waits) == pytest.approx(1 / q, rel=0.03)
        assert sum(1 for w in waits if w == 1) / len(waits) == pytest.approx(q, abs=0.01)


def distribution_after(listing, make_sampler, attempts, replicas):
    counts = Counter()
    for seed in range(replicas):
        s = make_sampler(seed)
        if isinstance(s, RejectionFreeSampler):
            s.advance(attempts)
        else:
            for _ in range(attempts):
                s.step()
        counts[listing.index[state_key(s.state)]] += 1
    return [counts.get(i, 0) for i in range(len(listing))]


def test_both_samplers_have_the_exact_law_at_a_given_attempt_number(cell11):
    """Start from one state, stop after exactly 30 attempts, many times over: the state found
    must follow row 0 of the 30th power of the exact table. The replicas are independent, so
    the chi-square is exact. This tests the geometric clock, not only the equilibrium."""
    beta, attempts, replicas = 1.2, 30, 5000
    target = evolve(metropolis_table(cell11, math.exp(-beta)), 0, attempts)
    assert 0.02 < target[0] < 0.9                     # far from equilibrium: the start still shows
    expected = [replicas * p for p in target]
    for kind in (MetropolisSampler, RejectionFreeSampler):
        observed = distribution_after(cell11, lambda seed: kind(make_approximant(1, 1), ENERGY, beta, seed=seed),
                                      attempts, replicas)
        chi2, dof, prob = errors.pooled_chi2(observed, expected)
        assert dof >= 10 and prob > 1e-4, (kind.__name__, chi2, dof)


def test_a_temperature_change_cuts_the_wait_exactly(cell11):
    b1, b2, replicas = 3.0, 0.2, 5000
    rows1 = metropolis_table(cell11, math.exp(-b1))
    rows2 = metropolis_table(cell11, math.exp(-b2))
    p = evolve(rows1, 0, 25)
    target = [0.0] * len(p)
    for i, pi in enumerate(p):
        for j, v in enumerate(evolve(rows2, i, 12)):
            target[j] += pi * v
    counts = Counter()
    for seed in range(replicas):
        r = RejectionFreeSampler(make_approximant(1, 1), ENERGY, b1, seed=seed)
        r.advance(25)
        r.set_beta(b2)
        r.advance(12)
        assert r.time == 37
        counts[cell11.index[state_key(r.state)]] += 1
    chi2, dof, prob = errors.pooled_chi2([counts.get(i, 0) for i in range(len(p))], [replicas * v for v in target])
    assert prob > 1e-4, (chi2, dof)


def test_rejection_free_time_averages_match_the_exact_values(cell11):
    for beta in (0.5, 2.0):
        exact = cell11.mean_energy(beta)
        for clock in ("geometric", "mean"):
            r = RejectionFreeSampler(make_approximant(1, 1), ENERGY, beta, seed=12, clock=clock)
            r.run_moves(500)
            values, weights = r.run_moves(40000)
            mean, error = errors.weighted_mean(values, weights, n_blocks=40)
            assert abs(z_score(mean, error, exact)) < 4, (beta, clock, mean, error, exact)
            assert error < 0.02
        g = RejectionFreeSampler(make_approximant(1, 1), ENERGY, beta, seed=13)
        g.run(200)
        result = errors.mean_with_error(g.run(8192))
        assert result["trusted"] and abs(z_score(result["mean"], result["error"], exact)) < 4


def test_both_clocks_visit_the_same_states():
    a = RejectionFreeSampler(make_approximant(2, 1), ENERGY, 1.0, seed=3, clock="geometric")
    b = RejectionFreeSampler(make_approximant(2, 1), ENERGY, 1.0, seed=3, clock="mean")
    va, wa = a.run_moves(500)
    vb, wb = b.run_moves(500)
    assert va == vb and a.state.signature() == b.state.signature()
    assert all(isinstance(w, int) and w >= 1 for w in wa)
    assert sum(wa) == a.time and sum(wb) == pytest.approx(b.time)
    assert sum(wa) / sum(wb) == pytest.approx(1.0, abs=0.15)
    with pytest.raises(ValueError):
        b.advance(10)


def test_frozen_state():
    """No move is possible: the chain stays for ever, and the clock still runs."""
    state = reference_patch(2.2)
    pinned = with_pins(state, 1.2)
    free_patch = RejectionFreeSampler(reference_patch(2.2), ENERGY, math.inf, seed=1)
    assert free_patch.energy == 0 and free_patch.move_probability() > 0   # a rim flip costs nothing
    r = RejectionFreeSampler(state, ENERGY, 1.0, seed=1)
    for serial in range(len(state.tile_base)):
        state.pin(serial)
    r.classes.rebuild()
    assert r.move_probability() == 0.0 and r.step() is None
    assert r.advance(1000) == 0 and r.time == 1000 and r.moves == 0
    for serial in range(len(state.tile_base)):
        state.pin(serial, serial in pinned)
    r.classes.rebuild()
    assert r.step() is not None
    r.verify()


@pytest.mark.parametrize("clock", ["geometric", "mean"])
def test_checkpoint_and_restart_rejection_free(clock):
    r = RejectionFreeSampler(make_approximant(2, 1), ENERGY, 1.3, seed=5, clock=clock)
    r.run_moves(150)
    if clock == "geometric":
        r.advance(7)                                   # leaves a wait pending
    saved = json.loads(json.dumps(r.checkpoint()))
    rest = r.run_moves(200)
    t = RejectionFreeSampler.restore(saved, ENERGY)
    assert t.run_moves(200) == rest
    assert t.state.signature() == r.state.signature() and t.time == r.time and t.moves == r.moves


def test_failed_move_of_the_rejection_free_sampler_is_retried_on_the_same_numbers(monkeypatch):
    a = RejectionFreeSampler(make_approximant(2, 1), ENERGY, 1.0, seed=2)
    b = RejectionFreeSampler(make_approximant(2, 1), ENERGY, 1.0, seed=2)
    real = a.classes.flip
    calls = {"n": 0}

    def failing(vertex):
        calls["n"] += 1
        if calls["n"] == 5:
            raise RuntimeError("simulated failure")
        return real(vertex)

    monkeypatch.setattr(a.classes, "flip", failing)
    for _ in range(40):
        try:
            got = a.step()
        except RuntimeError:
            got = a.step()
        assert got == b.step()
    assert a.time == b.time and a.state.signature() == b.state.signature()


def test_both_samplers_run_the_transported_arrow_model():
    """The second model (arrows carried by the tiles, unit weights): the samplers use the general
    twelve-edge cost, the class lists hold more values, and running totals equal recounts."""
    from src.measures import violations

    unit = MatchingRuleEnergy.transported()
    for build in (lambda: make_approximant(3, 2, four_level=False), lambda: reference_patch(3.0)):
        state = build()
        state.four_level = False                       # the transported model has no index rule
        assert violations.decorate_from_index(state) == 0
        s = MetropolisSampler(state, unit, 0.4, seed=3)
        s.run(40)
        s.verify()
        assert s.counts["ACCEPTED"] > 50 and len(s.accepted_by_delta) > 3
        r = RejectionFreeSampler(state, unit, 0.4, seed=4)
        for _ in range(150):
            assert r.step() is not None
            r.classes.check()
        r.verify()
        saved = json.loads(json.dumps(r.checkpoint()))
        rest = r.run_moves(50)
        assert RejectionFreeSampler.restore(saved, unit).run_moves(50) == rest


def test_rule_hook_is_refused_by_the_class_lists():
    state = make_approximant(1, 1)
    state.rule = lambda *args: True
    with pytest.raises(ValueError):
        RejectionFreeSampler(state, ENERGY, 1.0)


# ---------------------------------------------------------------------------- the old rule, sampled
def test_old_rule_sampled_shows_the_predicted_bias_and_both_cures_remove_it(patch27):
    beta = 0.7
    boltzmann = patch27.mean_energy(beta)
    p = patch27.probabilities(beta)
    f = [patch27.flippable(i) for i in range(len(patch27))]
    z = math.fsum(a * b for a, b in zip(p, f))
    predicted = math.fsum(a * b * e for a, b, e in zip(p, f, patch27.energies)) / z
    assert abs(predicted - boltzmann) > 0.1
    results = {}
    for correction in ("none", "hastings", "weight"):
        s = FlippablePickSampler(reference_patch(2.6), ENERGY, beta, seed=17, correction=correction)
        for _ in range(2000):
            s.step()
        values, weights = [], []
        for _ in range(60000):
            values.append(s.energy)
            weights.append(s.step())
        results[correction] = errors.weighted_mean(values, weights, n_blocks=40)
    mean, error = results["none"]
    assert abs(z_score(mean, error, predicted)) < 4 and abs(z_score(mean, error, boltzmann)) > 8
    for correction in ("hastings", "weight"):
        mean, error = results[correction]
        assert abs(z_score(mean, error, boltzmann)) < 4, (correction, mean, error, boltzmann)


# ---------------------------------------------------------------------------- error tools
def ar1(n, phi, seed):
    rng = random.Random(seed)
    x, out = 0.0, []
    scale = math.sqrt(1 - phi * phi)
    for _ in range(n):
        x = phi * x + scale * rng.gauss(0, 1)
        out.append(x)
    return out


def test_blocking_and_window_on_a_series_with_known_correlation_time():
    phi = 0.9
    tau = (1 + phi) / (2 * (1 - phi))                       # 9.5
    series = ar1(2 ** 16, phi, 3)
    truth = math.sqrt(2 * tau / len(series))
    b = errors.blocking(series)
    assert b["plateau"] and b["error"] == pytest.approx(truth, rel=0.2)
    assert b["tau_int"] == pytest.approx(tau, rel=0.4)
    t = errors.tau_int(series)
    assert t["ok"] and abs(t["tau_int"] - tau) < 4 * t["tau_error"] and t["tau_error"] < 1.0
    assert t["error"] == pytest.approx(truth, rel=0.15)
    assert t["n_eff"] == pytest.approx(len(series) / (2 * tau), rel=0.25)
    both = errors.mean_with_error(series)
    assert both["trusted"] and both["error"] == max(b["error"], t["error"])
    assert abs(both["mean"]) < 4 * both["error"]


def test_independent_values_give_the_naive_error():
    series = ar1(2 ** 14, 0.0, 5)
    b = errors.blocking(series)
    assert b["plateau"] and b["level"] == 0 and b["error"] == pytest.approx(b["naive"], rel=0.1)
    t = errors.tau_int(series)
    assert t["tau_int"] == pytest.approx(0.5, abs=0.1)


def test_a_run_that_is_too_short_gets_no_error_bar():
    series = ar1(2 ** 11, 0.999, 2)                         # correlation time 1000, run 2048
    b = errors.blocking(series)
    assert not b["plateau"]
    assert not errors.mean_with_error(series)["trusted"]
    rising = [float(k) for k in range(4096)]                # a drift never levels off
    assert not errors.blocking(rising)["plateau"]


def test_plateau_rule_is_two_sided():
    table_like = [1.0] * 4096
    assert errors.blocking(table_like)["error"] == 0.0
    # a single late level that happens not to exceed an early one is not a plateau:
    series = ar1(2 ** 12, 0.98, 11)
    b = errors.blocking(series, min_blocks=32, window=3)
    usable = [row for row in b["table"] if row[0] >= 32]
    if b["plateau"]:
        k = b["level"]
        run = b["table"][k:k + 3]
        assert all(abs(x[1] - y[1]) <= x[2] + y[2] for x in run for y in run)


def test_jackknife_and_specific_heat():
    rng = random.Random(4)
    energies = [rng.gauss(10.0, 2.0) for _ in range(20000)]
    value, error = errors.specific_heat(energies, beta=1.5, n_tiles=8, n_blocks=40)
    assert abs(value - 1.5 ** 2 * 4.0 / 8) < 4 * error and error < 0.03
    blocks = errors.block_sums([[1.0] * len(energies), energies], 50)
    mean, err, full = errors.jackknife(blocks, lambda t: t[1] / t[0])
    assert mean == pytest.approx(full) and err == pytest.approx(2.0 / math.sqrt(20000), rel=0.25)
    weights = [rng.random() + 0.5 for _ in energies]
    wmean, werr = errors.weighted_mean(energies, weights, 40)
    assert abs(wmean - 10.0) < 4 * werr
    with pytest.raises(ValueError):
        errors.jackknife(blocks[:1], lambda t: t[1])


def test_chi_square_probability_and_agreement_of_runs():
    assert errors.chi2_probability(3.841, 1) == pytest.approx(0.05, abs=2e-4)
    assert errors.chi2_probability(18.307, 10) == pytest.approx(0.05, abs=2e-4)
    assert errors.chi2_probability(124.342, 100) == pytest.approx(0.05, abs=2e-4)
    assert errors.chi2_probability(0.0, 5) == 1.0 and errors.chi2_probability(400.0, 5) < 1e-60
    assert errors.gamma_q(1.0, 2.0) == pytest.approx(math.exp(-2.0))
    good = errors.combine_runs([1.00, 1.02, 0.98, 1.01], [0.02] * 4)
    assert good["Q"] > 0.3 and good["mean"] == pytest.approx(1.0025)
    assert good["error"] == pytest.approx(good["scatter"] / 2)
    bad = errors.combine_runs([1.00, 1.02, 0.98, 1.30], [0.02] * 4)
    assert bad["Q"] < 1e-6
    chi2, dof, prob = errors.pooled_chi2([50, 30, 18, 2, 0], [48.0, 32.0, 15.0, 3.0, 2.0])
    assert dof == 3 and 0.2 < prob < 1.0
    # a small remainder is merged into the smallest cell, never left with a tiny expectation
    chi2, dof, prob = errors.pooled_chi2([60, 36, 4], [60.0, 39.6, 0.4])
    assert dof == 1 and chi2 == pytest.approx(0.0, abs=1e-12)
    # many multinomials: pooled inside each group, cells - 1 degrees of freedom per group
    rng = random.Random(8)
    groups = []
    for _ in range(400):
        p = [0.8, 0.1, 0.06, 0.04]
        counts = Counter(rng.choices(range(4), p, k=300))
        groups.append(([counts.get(k, 0) for k in range(4)], [300 * v for v in p]))
    chi2, dof, prob = errors.grouped_chi2(groups)
    assert dof == 1200 and 0.9 < chi2 / dof < 1.1 and prob > 1e-3
    assert errors.grouped_chi2([([5, 0], [5.0, 0.0])])[1] == 0


def test_error_tools_recover_the_exact_correlation_time(cell11):
    beta = 1.0
    tau, variance, rho = exact_tau_int(cell11, beta, cell11.energies)
    assert variance == pytest.approx(cell11.energy_variance(beta))
    assert 0.5 < tau < 10 and rho[0] > 0
    s = MetropolisSampler(make_approximant(1, 1), ENERGY, beta, seed=31)
    s.run(500)
    series = s.run(2 ** 16)
    result = errors.mean_with_error(series)
    assert result["trusted"]
    assert abs(result["tau_int"] - tau) < 4 * result["tau_error"] + 0.02 * tau
    exact_error = math.sqrt(2 * tau * variance / len(series))
    assert result["error_window"] == pytest.approx(exact_error, rel=0.08)
    assert result["error_blocking"] == pytest.approx(exact_error, rel=0.25)
    assert abs(result["mean"] - cell11.mean_energy(beta)) < 4 * exact_error
    c, c_error = errors.specific_heat(series, beta, 11, n_blocks=64)
    assert abs(c - cell11.energy_variance(beta) / 11) < 4 * c_error
