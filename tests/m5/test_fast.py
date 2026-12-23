"""M5 unit tests: the compiled sampler against the M1 core and the M3 energy, its measures
against the M2 functions, and the repaired error tools."""
import math
import random
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from src.energy.matching_rules import MatchingRuleEnergy  # noqa: E402
from src.lattice.approximant import make_approximant  # noqa: E402
from src.lattice.checks import full_check  # noqa: E402
from src.lattice.shift import half_turn, mean_index, state_key  # noqa: E402
from src.measures.fourier import phason_spectrum  # noqa: E402
from src.measures.perp import perp_width  # noqa: E402
from src.sampler import fast  # noqa: E402
from src.sampler.errors import blocking, tau_int  # noqa: E402
from src.sampler.exact import list_states  # noqa: E402

pytestmark = pytest.mark.skipif(not fast.available(), reason="no C compiler")
ENERGY = MatchingRuleEnergy.four_level()


@pytest.fixture(scope="module")
def listing29():
    return list_states(make_approximant(2, 1), ENERGY)


def moves_of(sampler, listing):
    """Counter of (target state, energy change) over all vertex slots, by the compiled code."""
    got = Counter()
    for slot in range(sampler.n):
        delta = sampler.flip_cost(slot)
        if isinstance(delta, str):
            continue
        snap = sampler.snapshot()
        assert sampler.flip(slot) == delta
        target = listing.index[state_key(sampler.to_state())]
        assert sampler.energy == listing.energies[target]
        got[(target, delta)] += 1
        sampler.restore(snap)
    return got


def test_every_move_of_every_state_of_the_11_tile_cell():
    listing = list_states(make_approximant(1, 1), ENERGY)
    assert len(listing) == 20
    for i in range(len(listing)):
        sampler = fast.FastSampler(listing.state(i), 1.0)
        assert sampler.energy == listing.energies[i]
        assert moves_of(sampler, listing) == Counter(listing.moves[i])


def test_moves_of_500_states_of_the_29_tile_cell(listing29):
    """All 13,888 states are done in the exit test; here every 28th."""
    assert len(listing29) == 13888
    for i in range(0, len(listing29), 28):
        sampler = fast.FastSampler(listing29.state(i), 1.0)
        assert sampler.energy == listing29.energies[i]
        assert sampler.flippable() == len(listing29.moves[i])
        assert moves_of(sampler, listing29) == Counter(listing29.moves[i])


@pytest.mark.parametrize("pq", [(3, 2), (5, 3), (6, 4)])
def test_run_agrees_with_core_energy_and_measures(pq):
    state = make_approximant(*pq)
    sampler = fast.FastSampler(state, 1.0, seed=3)
    assert sampler.energy == ENERGY.total(state) == (8 if pq == (6, 4) else 2)
    for beta in (1.0, 0.0, 2.5):
        sampler.set_beta(beta)
        sampler.run(300)
        assert sampler.verify() == sampler.energy
        out = sampler.to_state()
        assert full_check(out) is None or True      # raises on an invalid tiling
        assert ENERGY.total(out) == sampler.energy
        assert out.count_flippable() == sampler.flippable()
        assert math.isclose(perp_width(out)["W2"], sampler.width(), rel_tol=1e-10)
        assert math.isclose(mean_index(out), sampler.mean_index(), rel_tol=1e-12)
        spectrum = phason_spectrum(out, 2, method="surface")
        modes = sampler.wavevectors(2)
        powers = sampler.surface_powers([q for _, q in modes])
        for row, (m, q), power in zip(spectrum, modes, powers):
            assert row["m"] == m
            assert math.isclose(row["power"], power, rel_tol=1e-9)
    c = sampler.counts
    assert sum(c.values()) == sampler.attempts == 900 * sampler.n
    assert sum(sampler.accepted_by_delta.values()) == c["ACCEPTED"]
    assert set(sampler.accepted_by_delta) <= {-2, 0, 2}      # a flip on a periodic cell costs -2, 0 or 2


def test_flip_is_undone_by_flipping_the_same_slot():
    sampler = fast.FastSampler(make_approximant(3, 2), 1.0, seed=1)
    sampler.run(50)
    before = sampler.snapshot()
    key = state_key(sampler.to_state())
    done = 0
    for slot in range(sampler.n):
        delta = sampler.flip(slot)
        if isinstance(delta, str):
            continue
        assert sampler.flip(slot) == -delta
        done += 1
        assert (sampler.nb == before["nb"]).all() and (sampler.idx == before["idx"]).all()
        assert (sampler.coord == before["coord"]).all()
    assert done > 10 and state_key(sampler.to_state()) == key


def test_zero_temperature_never_raises_the_energy_and_beta_zero_accepts_all():
    cold = fast.FastSampler(make_approximant(3, 2), math.inf, seed=2)
    cold.run(200)
    assert cold.energy == 2 and cold.counts["ACCEPTED"] > 0       # free moves of the two mismatches
    assert all(d <= 0 for d in cold.accepted_by_delta)
    hot = fast.FastSampler(make_approximant(3, 2), 0.0, seed=2)
    hot.run(200)
    assert hot.counts["THERMAL"] == 0


def test_same_seed_same_run_and_snapshot_continues():
    a = fast.FastSampler(make_approximant(3, 2), 1.0, seed=9)
    b = fast.FastSampler(make_approximant(3, 2), 1.0, seed=9)
    a.run(100)
    b.run(40)
    snap = b.snapshot()
    b.run(60)
    assert a.energy == b.energy and (a.coord == b.coord).all() and a.counts == b.counts
    c = fast.FastSampler(make_approximant(3, 2), 2.0, seed=0)
    c.restore(snap)
    c.run(60)
    assert c.energy == a.energy and (c.coord == a.coord).all() and c.counts == a.counts
    d = fast.FastSampler(make_approximant(3, 2), 1.0, seed=10)
    d.run(100)
    assert not (d.coord == a.coord).all()


def test_streams_are_uniform():
    sampler = fast.FastSampler(make_approximant(2, 1), 1.0, seed=4)
    picks = np.zeros(290_000, dtype=np.int32)
    numbers = np.zeros(100_000)
    sampler._lib.qc_draw(29, sampler.pick, sampler.accept, len(picks), picks, len(numbers), numbers)
    counts = np.bincount(picks, minlength=29)
    chi2 = float(((counts - 10_000) ** 2 / 10_000).sum())
    assert chi2 < 58.3                       # 28 degrees of freedom, p = 0.001
    assert 0 <= numbers.min() and numbers.max() < 1
    assert abs(numbers.mean() - 0.5) < 4 / math.sqrt(12 * len(numbers))
    assert abs(np.corrcoef(numbers[:-1], numbers[1:])[0, 1]) < 4 / math.sqrt(len(numbers))


def test_refuses_what_it_does_not_know():
    state = make_approximant(2, 1)
    state.pin(0)
    with pytest.raises(ValueError):
        fast.FastSampler(state, 1.0)
    with pytest.raises(ValueError):
        fast.FastSampler(make_approximant(2, 1, four_level=False), 1.0)
    with pytest.raises(ValueError):
        fast.FastSampler(make_approximant(2, 1), -1.0)


def test_half_turn_image_has_the_same_energy_and_mirrored_index():
    state = make_approximant(3, 2)
    a, b = fast.FastSampler(state, 1.0), fast.FastSampler(half_turn(state), 1.0)
    assert a.energy == b.energy
    assert math.isclose(a.mean_index() + b.mean_index(), 5.0)


# ------------------------------------------------------------------ error tools
def two_time_series(n, seed, slow=200.0, amplitude=0.3):
    """Sum of a fast and a slow AR(1) process: tau_int = 1/2 + sum of the weighted times."""
    rng = random.Random(seed)
    out, a, b = [], 0.0, 0.0
    fa, fb = math.exp(-1 / 2.0), math.exp(-1 / slow)
    sa, sb = math.sqrt(1 - fa * fa), math.sqrt(1 - fb * fb)
    wa, wb = math.sqrt(1 - amplitude), math.sqrt(amplitude)
    for _ in range(n):
        a = fa * a + sa * rng.gauss(0, 1)
        b = fb * b + sb * rng.gauss(0, 1)
        out.append(wa * a + wb * b)
    exact = 0.5 + (1 - amplitude) * fa / (1 - fa) + amplitude * fb / (1 - fb)
    return out, exact


def test_tail_step_finds_a_slow_mode_that_wolffs_window_cuts():
    x, exact = two_time_series(200_000, 1)
    old, new = tau_int(x, tail=False), tau_int(x)
    assert old["tau_int"] < exact - 3 * old["tau_error"]          # the failure found in M4
    assert abs(new["tau_int"] - exact) < 3 * new["tau_error"]
    assert new["window"] > new["wolff_window"] and new["tail_time"] > 50


def test_tail_step_leaves_a_single_time_alone():
    """With one decay time the step may widen the window now and then (noise taken for a
    tail); the value stays right, only its error grows."""
    f = math.exp(-1 / 5.0)
    exact = 0.5 + f / (1 - f)
    unchanged = 0
    for seed in range(8):
        rng, x, out = random.Random(seed), 0.0, []
        for _ in range(100_000):
            x = f * x + rng.gauss(0, 1)
            out.append(x)
        new = tau_int(out)
        assert abs(new["tau_int"] - exact) < 3.5 * new["tau_error"]
        unchanged += new["window"] == new["wolff_window"]
    assert unchanged >= 6


def test_fallback_of_blocking_uses_levels_of_32_blocks_or_more():
    x, _ = two_time_series(3000, 2, slow=400.0, amplitude=0.8)     # far too short: no plateau
    b = blocking(x)
    if not b["plateau"]:
        assert b["error"] == max(row[1] for row in b["table"] if row[0] >= 32)
    short = blocking([float(k % 3) for k in range(20)])
    assert not short["plateau"] and short["error"] == short["naive"]
