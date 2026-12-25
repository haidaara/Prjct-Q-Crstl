"""M8 unit tests: the sampler with a temperature that depends on place and time, its pinned
strip, and the long cells."""
import math
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from exact_profile import E, Listing, beta_formula  # noqa: E402
from src.energy.matching_rules import MatchingRuleEnergy  # noqa: E402
from src.lattice.approximant import make_approximant  # noqa: E402
from src.lattice.long_cells import long_cell, long_periods  # noqa: E402
from src.measures import ribbons as R  # noqa: E402
from src.sampler import fast  # noqa: E402
from src.sampler.fast import FastSampler, stream_seed  # noqa: E402

pytestmark = pytest.mark.skipif(not fast.available(), reason="no C compiler")
if fast.available():
    from src.sampler.fast.front import FrontSampler, flat, moving_front, uniform_ramp  # noqa: E402

ENERGY = MatchingRuleEnergy.four_level()


def small():
    return make_approximant(2, 1)


def cell199():
    return make_approximant(5, 3)


def same_state(a, b):
    return (a.energy == b.energy and np.array_equal(a.nb, b.nb) and np.array_equal(a.idx, b.idx)
            and np.array_equal(a.coord, b.coord) and np.array_equal(a.pick, b.pick)
            and np.array_equal(a.accept, b.accept))


# ---------------------------------------------------------------- against the older kernel
@pytest.mark.parametrize("rule", ["metropolis", "heat_bath"])
def test_flat_profile_repeats_run_general_move_for_move(rule):
    old = FastSampler(cell199(), 0.0, seed="flat")
    new = FrontSampler(cell199(), 0.0, seed="flat", rule=rule)
    for beta in (0.0, 0.7, 2.0, math.inf):
        old.run_general(199 * 30, betas=[beta], rule=rule)
        new.run_profile(199 * 30, flat(beta))
        assert same_state(old, new)
        assert list(old._counts[:29]) == list(new._counts[:29])


def test_front_far_away_or_long_past_is_a_flat_temperature():
    # the whole cell ahead of the front is hot; the whole cell behind it is cold
    a, b, c = (FrontSampler(cell199(), 0.0, seed="limits") for _ in range(3))
    a.run_profile(199 * 20, moving_front(3.0, 0.0, 2.0, start=-50.0, hot=0.5))
    b.run_profile(199 * 20, flat(0.5))
    c.run_profile(199 * 20, uniform_ramp(3.0, 1e9, hot=0.5))
    assert same_state(a, b)
    assert abs(c.energy - b.energy) <= 4
    a.run_profile(199 * 20, moving_front(3.0, 0.0, 2.0, start=50.0, hot=0.5))
    b.run_profile(199 * 20, flat(3.0))
    assert same_state(a, b)


def test_an_endlessly_wide_front_is_its_matched_uniform_cooling():
    # ramp w and speed w / theta: every place is cooled over theta sweeps; for huge w at once
    theta, w = 40.0, 1e12
    a, b = (FrontSampler(cell199(), 0.0, seed="wide") for _ in range(2))
    for f in (a, b):
        f.run_attempts(199 * 20)
        f.begin()
    front, control = moving_front(4.0, w / theta, w, start=-w), uniform_ramp(4.0, theta)
    for t in (10.0, 30.0, 39.0, 60.0):
        a.run_to(t, front)
        b.run_to(t, control)
        assert same_state(a, b)


# ---------------------------------------------------------------- temperature of a flip
def test_a_flip_and_its_reverse_read_the_same_temperature():
    f = FrontSampler(cell199(), 0.0, seed="reverse")
    p = moving_front(3.0, 0.0, 7.0, start=0.5)
    tried, values = 0, set()
    for _ in range(30):
        f.run_attempts(199)
        for slot in range(f.n):
            before = f.flip_beta(slot, p)
            if before is None:
                continue
            f.flip(slot)
            after = f.flip_beta(slot, p)
            f.flip(slot)
            assert after == pytest.approx(before, abs=1e-9)
            tried += 1
            values.add(round(before, 6))
    assert tried > 1000 and len(values) > 20 and f.verify() == f.energy


def test_flip_temperature_is_the_formula_at_the_hexagon_centre():
    f = FrontSampler(cell199(), 0.0, seed="formula")
    f.run_attempts(199 * 40)
    state = f.to_state()
    slot = {state.canonical(tuple(int(x) for x in c)): k for k, c in enumerate(f.coord)}
    u = np.array(f.periods[0]) @ E
    normal = np.array([-u[1], u[0]]) / np.hypot(*u)
    profiles = [(moving_front(3.0, 0.05, 2.5, start=1.0, hot=0.25), t) for t in (0.0, 17.0, 60.0)]
    profiles += [(moving_front(3.0, 0.05, 0.0, start=1.0), 20.0), (uniform_ramp(4.0, 30.0), 12.0), (flat(1.5), 3.0)]
    from exact_profile import hexagon_centre
    seen = 0
    for c in list(state.vert_tiles):
        k = slot[c]
        if f.flip_beta(k, flat(1.0)) is None:
            continue
        s = float(hexagon_centre(state, c, sorted(state.vert_tiles[c])) @ normal)
        y = abs(s - f.height * math.floor(s / f.height + 0.5))
        for p, t in profiles:
            assert f.flip_beta(k, p, t) == pytest.approx(beta_formula(p, f.height, y, t), abs=1e-9)
        seen += 1
    assert seen > 20


# ---------------------------------------------------------------- an exact calculation
@pytest.fixture(scope="module")
def listing():
    f = FrontSampler(small(), 0.0, seed=0, seed_strip=0.4)
    state = small()
    frozen = {state.canonical(tuple(int(x) for x in f.coord[k])) for k in np.nonzero(f.frozen)[0]}
    u = np.array(state.periods[0]) @ E
    return Listing(state, frozen, np.array([-u[1], u[0]]) / np.hypot(*u), f.height)


@pytest.mark.parametrize("name, profile, rule", [
    ("front", moving_front(2.5, 0.05, 1.0, start=-0.5) if fast.available() else None, "metropolis"),
    ("ramp", uniform_ramp(2.5, 30.0) if fast.available() else None, "metropolis"),
    ("front_heat_bath", moving_front(2.5, 0.05, 1.0, start=-0.5) if fast.available() else None, "heat_bath"),
])
def test_runs_have_the_exact_distribution_of_a_small_cell(listing, name, profile, rule):
    """960 tilings of the 29-tile cell with a pinned strip, probabilities carried forward
    attempt by attempt; 6,000 runs of the kernel must have the same law of the energy at the
    end and halfway."""
    n, sweeps, runs = 29, 40, 6000
    p = np.zeros(listing.n_states)
    p[0] = 1.0
    exact = {}
    hot = listing.rates(flat(0.0), 0.0, n, rule == "heat_bath")
    for _ in range(20 * n):
        p = listing.step(p, hot)
    for t in range(sweeps * n):
        p = listing.step(p, listing.rates(profile, t / n, n, rule == "heat_bath"))
        if t + 1 in (sweeps * n // 2, sweeps * n):
            exact[t + 1] = p.copy()
    assert p.sum() == pytest.approx(1.0, abs=1e-9)
    f = FrontSampler(small(), 0.0, seed=0, seed_strip=0.4, rule=rule)
    clean = f.snapshot()
    seen = {t: [] for t in exact}
    for k in range(runs):
        f.restore(clean)
        f._lib.qc_seed(stream_seed(f"m8/test/{name}/{k}", "pick"), f.pick)
        f._lib.qc_seed(stream_seed(f"m8/test/{name}/{k}", "accept"), f.accept)
        f.run_profile(20 * n, flat(0.0))
        f.begin()
        for t in exact:
            f.run_to(t / n, profile)
            seen[t].append(f.energy)
    for t, law in exact.items():
        levels = np.unique(listing.energies)
        want = np.array([law[listing.energies == e].sum() for e in levels]) * runs
        got = np.array([np.sum(np.array(seen[t]) == e) for e in levels])
        keep = want > 5
        chi2 = float(((got - want)[keep] ** 2 / want[keep]).sum())
        assert chi2 < keep.sum() - 1 + 4 * math.sqrt(2 * (keep.sum() - 1)), (name, t, chi2, got, want)


# ---------------------------------------------------------------- the pinned strip, checks of a run
def test_pinned_strip_stays_and_ribbons_keep_their_net_side():
    f = FrontSampler(cell199(), 0.0, seed="strip", seed_strip=1.5)
    held = f.frozen == 1
    labels = f.coord[held].copy()
    table = R.ribbons(f.faces(), f.periods, 0)
    nets, invariants = sorted(r.net for r in table), R.invariants(table)
    assert 10 < held.sum() < f.n / 2
    f.run_attempts(199 * 100)
    f.begin()
    f.run_to(150.0, moving_front(4.0, 0.05, 3.0, start=-1.5))
    table = R.ribbons(f.faces(), f.periods, 0)
    assert np.array_equal(f.coord[held], labels)
    assert f.counts["PINNED"] > 0
    assert R.invariants(table) == invariants
    assert sorted(r.net for r in table) == nets
    assert sum(r.plus + r.minus for r in table) == f.energy == f.verify()
    k = int(np.nonzero(held)[0][0])
    assert f.flip_cost(k) == "PINNED" and f.flip(k) == "PINNED"


def test_a_run_cut_in_pieces_is_the_same_run():
    p = moving_front(4.0, 0.07, 2.0, start=-1.0)
    a, b = (FrontSampler(cell199(), 0.0, seed="cut", seed_strip=1.0) for _ in range(2))
    a.run_attempts(5000)
    b.run_attempts(5000)
    a.begin()
    b.begin()
    a.run_to(80.0, p)
    for t in (0.3, 11.0, 11.0, 47.77, 80.0):
        b.run_to(t, p)
    assert same_state(a, b) and a.attempts == b.attempts == 5000 + 80 * 199


def test_snapshot_and_restore_go_on_in_the_same_way():
    p = moving_front(4.0, 0.07, 2.0, start=-1.0)
    f = FrontSampler(cell199(), 0.0, seed="snap", seed_strip=1.0)
    f.begin()
    f.run_to(30.0, p)
    snap = f.snapshot()
    f.run_to(60.0, p)
    g = FrontSampler(cell199(), 0.0, seed="other", seed_strip=1.0)
    g.restore(snap)
    g.run_to(60.0, p)
    assert same_state(f, g)


def test_mismatch_places_agree_with_the_energy_of_m3():
    f = FrontSampler(cell199(), 0.0, seed="places")
    f.run_attempts(199 * 30)
    state = f.to_state()
    assert ENERGY.total(state) == f.energy
    ends = f.bad_edges()
    # every listed edge joins index 2 and 3; its two tiles disagree by M7's ribbon count
    index = f.idx[ends[:, 0]]
    assert set(index) == {2}
    table = R.ribbons(f.faces(), f.periods, 0)
    by_family = [sum(r.plus + r.minus for r in table if r.family == a) for a in range(5)]
    assert list(np.bincount(ends[:, 1], minlength=5)) == by_family
    y = f.mismatches_across()
    assert len(y) == f.energy and y.min() >= 0 and y.max() <= f.height / 2


# ---------------------------------------------------------------- long cells
@pytest.mark.parametrize("along, across, tiles, energy", [
    ((5, 3), (5, 3), 199, 2), ((5, 3), (13, 8), 521, 4), ((8, 5), (21, 13), 1364, 4), ((5, 3), (21, 13), None, 6)])
def test_long_cells_are_tilings_at_their_ribbon_bound(along, across, tiles, energy):
    state = long_cell(along, across)
    if tiles is not None:
        assert state.n_tiles == tiles
    assert {state.index(v) for v in state.slot_vert} <= {1, 2, 3, 4}
    f = FrontSampler(state, 0.0, seed=0)
    table = R.ribbons(f.faces(), f.periods, 0)
    assert f.energy == energy == R.lower_bound(table)
    assert f.breadth * f.height == pytest.approx(f.area, rel=1e-12)


def test_equal_pairs_give_the_cell_of_m1():
    assert make_approximant(5, 3).face_set() == long_cell((5, 3), (5, 3)).face_set()
    assert long_periods((5, 3), (5, 3)) == tuple(make_approximant(5, 3).periods)


# ---------------------------------------------------------------- refusals
def test_text_and_booleans_are_not_numbers():
    for call in (lambda: FrontSampler(cell199(), 0.0, seed_strip="4"), lambda: moving_front(6.0, "0.1", 10.0, 0.0),
                 lambda: moving_front(6.0, 0.1, True, 0.0), lambda: FrontSampler(cell199(), 0.0).run_to("2", flat(1.0))):
        with pytest.raises(TypeError):
            call()


def test_wrong_calls_are_refused():
    f = FrontSampler(cell199(), 0.0, seed="doors")
    with pytest.raises(NotImplementedError):
        f.run_general(10)
    with pytest.raises(ValueError):
        moving_front(math.inf, 0.1, 1.0, start=0.0)
    with pytest.raises(ValueError):
        moving_front(2.0, -0.1, 1.0, start=0.0)
    with pytest.raises(ValueError):
        uniform_ramp(2.0, float("nan"))
    with pytest.raises(ValueError):
        FrontSampler(cell199(), 0.0, seed=0, seed_strip=50.0)
    with pytest.raises(ValueError):
        FrontSampler(cell199(), 0.0, seed=0, rule="glauber")
    f.begin()
    f.run_to(3.0, flat(1.0))
    with pytest.raises(ValueError):
        f.run_to(2.0, flat(1.0))               # the clock does not run backwards


# ---------------------------------------------------------------- the reading of a run
def test_density_of_the_exit_test_on_made_up_runs():
    """A run with a known density in every bin must give that density back, for a front (also
    in a window of its way) and for a control."""
    from scripts.m8 import common as C
    from scripts.m8 import exit_test as X
    c = C.cell("w34")
    per_bin = 2 * c.breadth * c.density / 1000.0
    want = {k: 5.0 + k for k in range(64)}            # mismatches per 1,000 tiles at distance k + 1/2
    behind = [[want[k] * per_bin for k in range(j - 3)] + [1e9] * 3 for j in range(1, c.travel + 1)]
    free = c.height / 2 - C.STRIP - C.MARGIN
    inside = [want[k] * per_bin * free for k in range(c.travel)]
    for a, b in ((0, 10), (10, 30), (30, 55)):
        mean = np.mean([want[k] for k in range(a, b)])
        assert X.density({"behind": behind}, "w34", (a, b)) == pytest.approx(mean)
        assert X.density({"inside": inside}, "w34", (a, b)) == pytest.approx(mean)
    assert X.density({"behind": behind}, "w34", (0, 10), (38, 53)) == pytest.approx(9.5)


def test_charges_count_every_mismatch_of_the_region_once():
    from scripts.m8 import common as C
    f = FrontSampler(C.cell("w34").state, 0.0, seed="charges", seed_strip=C.STRIP)
    f.run(30)
    got = C.charges(f)
    y, families = f.mismatches_across(), f.bad_edges()[:, 1]
    region = y <= C.STRIP + C.HALFWAY
    assert got["count"] == np.bincount(families[region], minlength=5).tolist()
    assert all(0 <= u <= n and (n - u) % 2 == 0 for u, n in zip(got["unpaired"], got["count"]))
    # each cut piece: its net side is its drift along its own edges, times -2 / sqrt 5, within 1
    p = got["pieces"]
    assert 0.5 < p["worst"] <= 1 + 1e-9
    assert p["n"] > 50 and p["net2"] > 0 and p["net_x"] < 0
    assert p["forced"] <= sum(got["unpaired"])


@pytest.mark.parametrize("kind", ["front", "uniform", "quench"])
def test_a_run_is_read_at_the_right_times(kind, monkeypatch):
    """Runs with a clock but no moves. A front is read when its cold end stands at a whole distance from the
    strip; a control at the time (k + 1/2) / v after the END of its cooling, which stands for the bin
    k <= D < k + 1 of the front. All histories end at the same time, then hold, then settle."""
    from scripts.m8 import common as C
    v, w, cold = 0.5, 10.0, 6.0
    theta = {"front": None, "uniform": w / v, "quench": 0.0}[kind]
    readings, charges, legs = [], [], []

    class Clock(FrontSampler):
        def sweeps_now(self):
            return (self.attempts - self._begin) / self.n

        def run_profile(self, attempts, profile):
            legs.append((attempts / self.n, profile))
            self.attempts += attempts

        def mismatches_across(self):
            readings.append(self.sweeps_now())
            return super().mismatches_across()

    f = Clock(C.cell("w34").state, 0.0, seed="clock", seed_strip=C.STRIP)
    monkeypatch.setattr(C, "load_hot", lambda *args: f)
    monkeypatch.setattr(C, "charges", lambda g: charges.append(g.sweeps_now()) or {})
    C.one_run({"cell": "w34", "hot": 0, "seed": "clock", "kind": kind, "v": v, "w": w, "cold": cold})
    travel, half = C.cell("w34").travel, C.cell("w34").height / 2
    history, times = legs[0][1], np.array(readings[:travel])
    assert travel >= 60
    if kind == "front":
        assert history == moving_front(cold, v, w, start=C.STRIP - w)        # hot end at the strip at time 0
        cold_end = history.start + history.speed * times
        assert cold_end == pytest.approx(C.STRIP + np.arange(1, travel + 1), abs=1e-3)
        assert charges == [pytest.approx((C.HALFWAY + w) / v, abs=1e-3)]
    else:
        assert history == uniform_ramp(cold, theta)
        assert times == pytest.approx(theta + (np.arange(travel) + 0.5) / v, abs=1e-3)
        assert charges == [pytest.approx(theta + (C.HALFWAY / 2 + 0.5) / v, abs=1e-3)]
    end, held, settled = readings[travel:]
    assert end == pytest.approx((theta if kind == "quench" else w / v) + (half - C.STRIP) / v, abs=1e-3)
    assert held - end == pytest.approx(C.HOLD) and settled - held == pytest.approx(C.SETTLE)
    assert [p for _, p in legs[-2:]] == [flat(cold), flat(math.inf)]
    assert all(p == history for _, p in legs[:-2])
