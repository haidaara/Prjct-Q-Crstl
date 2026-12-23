"""Revision of the error tool, 22 December 2026 (gates/protocols/error-tool-revision.md, E1 to E8)."""

import math
import random
from fractions import Fraction

import pytest

from src.energy.matching_rules import MatchingRuleEnergy
from src.lattice.approximant import approximant_faces
from src.lattice.shift import self_shifts
from src.lattice.state import TilingState
from src.sampler import errors
from src.sampler.exact import detailed_balance_violations, list_states, metropolis_table, stationarity_defect

NEW_KEYS = {"frozen", "skew_of_mean", "length_in_slow_times", "long_enough"}
OLD_KEYS = {"mean", "error", "error_blocking", "error_window", "naive", "tau_int", "tau_error", "n_eff",
            "plateau", "window_found", "trusted", "n"}


def ar1(n, phi, seed, mean=0.0):
    rng = random.Random(seed)
    x, out, scale = rng.gauss(0, 1), [], math.sqrt(1 - phi * phi)
    for _ in range(n):
        x = phi * x + scale * rng.gauss(0, 1)
        out.append(mean + x)
    return out


# E1
def test_the_window_error_uses_the_corrected_variance():
    series = ar1(400, 0.8, 1)
    n, t, g0 = len(series), errors.tau_int(series), errors.autocovariance(series, 0)[0]
    tau = t["tau_int"]
    c = 2 * tau * g0 / (1 + (2 * t["window"] + 1 - 2 * tau) / n)          # Wolff Eq. 49 solved for C
    assert t["error"] == pytest.approx(math.sqrt(2 * tau * (g0 + c / n) / n), rel=1e-12)
    assert t["error"] > math.sqrt(2 * tau * g0 / n) * (1 + 0.5 * tau / n)


# E2
@pytest.mark.parametrize("value", [0.0, 1.0, 2 / 29, -0.1])
def test_a_series_that_never_changed_is_frozen_and_not_trusted(value):
    series = [value] * 2000
    b, t, m = errors.blocking(series), errors.tau_int(series), errors.mean_with_error(series)
    assert (b["error"], b["plateau"], b["frozen"]) == (0.0, False, True)
    assert (t["error"], t["ok"], t["frozen"]) == (0.0, False, True)
    assert (m["error"], m["plateau"], m["trusted"], m["frozen"]) == (0.0, False, False, True)
    assert m["skew_of_mean"] is None and m["mean"] == pytest.approx(value, rel=1e-12)


def test_a_single_change_is_not_frozen():
    m = errors.mean_with_error([0.0] * 1000 + [1.0] + [0.0] * 1000)
    assert not m["frozen"] and m["error"] > 0


def test_old_keys_are_all_there_and_the_new_ones_are_added():
    assert set(errors.mean_with_error(ar1(2000, 0.5, 2))) == OLD_KEYS | NEW_KEYS


# E3
def test_skew_of_the_mean():
    blocks = [1.0 if k == 0 else 0.0 for k in range(64)]
    series = [blocks[k // 10] for k in range(640)]
    p = 1 / 64                                                # skewness of one hit in 64: (1 - 2p) / sqrt(p (1 - p))
    assert errors.skew_of_mean(series) == pytest.approx((1 - 2 * p) / math.sqrt(p * (1 - p)) / 8, rel=1e-12)
    assert errors.skew_of_mean([-v for v in series]) == pytest.approx(-errors.skew_of_mean(series), rel=1e-12)
    assert errors.skew_of_mean(series[:639]) is None
    assert abs(errors.skew_of_mean(ar1(6400, 0.5, 3))) < 0.15


# E4
def test_length_against_a_slow_time_known_from_elsewhere():
    series = ar1(5000, 0.5, 4)
    m = errors.mean_with_error(series)
    assert m["length_in_slow_times"] is None and m["long_enough"] is None
    edge = len(series) / errors.L_STAR
    long, short = errors.mean_with_error(series, slow_time=edge), errors.mean_with_error(series, slow_time=1.01 * edge)
    assert long["long_enough"] and not short["long_enough"]
    assert long["length_in_slow_times"] == pytest.approx(errors.L_STAR)
    assert long["trusted"] == short["trusted"] == m["trusted"] and long["error"] == m["error"]
    for bad in (0, -1.0, math.nan):
        with pytest.raises(ValueError):
            errors.mean_with_error(series, slow_time=bad)


# E5
def test_student_factor():
    for dof, coverage, value in ((31, 0.6827, 1.01641), (7, 0.6827, 1.07674), (31, 0.9545, 2.08393), (7, 0.9545, 2.42881),
                                 (1, 0.5, 1.0), (2, 0.95, 4.30265), (10, 0.95, 2.22814), (100000, 0.95, 1.95999)):
        assert errors.student_factor(dof, coverage) == pytest.approx(value, rel=1e-5)
    for bad in ((0, 0.5), (3, 0.0), (3, 1.0), (3, math.nan)):
        with pytest.raises(ValueError):
            errors.student_factor(*bad)


# E6
def test_combine_series_takes_every_chain_with_equal_weight():
    chains = [ar1(4096, 0.5, k, mean=2.0) for k in range(8)]
    c = errors.combine_series(chains, slow_time=2.0)
    means = [sum(x) / len(x) for x in chains]
    own = [errors.mean_with_error(x)["error"] for x in chains]
    assert c["value"] == pytest.approx(sum(means) / 8, rel=1e-12)
    assert c["error_scatter"] == pytest.approx(errors.combine_runs(means)["error"], rel=1e-9)
    assert c["error_internal"] == pytest.approx(math.sqrt(sum(e * e for e in own)) / 8, rel=1e-12)
    assert c["error"] == max(c["error_scatter"], c["error_internal"]) and c["dof"] == 7 and c["runs"] == 8
    chi2 = sum(((m - c["value"]) / e) ** 2 for m, e in zip(means, own))
    assert c["Q"] == pytest.approx(errors.chi2_probability(chi2, 7), rel=1e-6)
    assert c["flags"] == [] and c["certified"]


def test_combine_series_flags():
    good = [ar1(4096, 0.5, k) for k in range(8)]
    flags = lambda chains, slow=2.0: errors.combine_series(chains, slow_time=slow)["flags"]  # noqa: E731
    assert flags(good, None) == ["slow time not given"]
    assert flags(good, 4096 / errors.L_STAR * 1.01) == ["short"]
    frozen = errors.combine_series([*good[:7], [0.0] * 4096], slow_time=2.0)
    assert frozen["flags"] == ["frozen"] and frozen["Q"] is None and not frozen["certified"]
    assert frozen["value"] == pytest.approx(sum(sum(x) / 4096 for x in good[:7]) / 8, rel=1e-9)
    assert flags([*good[:7], [v + 1 for v in good[7]]]) == ["disagree"]
    assert "no plateau" in flags([ar1(2048, 0.999, k) for k in range(8)])
    rare = [[1.0 if (j * 7919 + 577 * k) % 4096 < 40 and j // 64 in (3, 40) else 0.0 for j in range(4096)] for k in range(8)]
    assert "rare" in flags(rare)
    assert "skew unknown" in flags([ar1(500, 0.0, k) for k in range(8)])
    with pytest.raises(ValueError):
        errors.combine_series(good[:1])


# E7
def test_combine_runs_states_its_degrees_of_freedom():
    assert errors.combine_runs([1.0, 2.0, 3.0])["dof"] == 2
    assert errors.combine_runs([1.0, 2.0, 3.0], [0.1] * 3)["dof"] == 2


# E8
def test_supercell_states_carry_one_over_k():
    u, v = (1, 0, -1, -1, 1), (0, 1, 1, -1, -1)
    periods = (tuple(2 * a for a in u), v)
    energy = MatchingRuleEnergy.four_level()
    listing = list_states(TilingState(approximant_faces(*periods), periods=periods, index_offset=0, four_level=True), energy)
    shifts = listing.shifts()
    assert listing.n_tiles == 22 and set(shifts) == {1, 2}
    x = Fraction(1, 3)
    rows, weights = metropolis_table(listing, x), listing.weights(x)
    assert detailed_balance_violations(rows, weights) == [] and stationarity_defect(rows, weights) == 0
    assert detailed_balance_violations(rows, [x ** e for e in listing.energies]) != []     # without 1/k
    p = listing.probabilities(math.log(3))
    total = sum(weights)
    assert p == pytest.approx([float(w / total) for w in weights], rel=1e-12)
    # the small cell itself: no shift but the periods, and the plain weights
    small = list_states(TilingState(approximant_faces(u, v), periods=(u, v), index_offset=0, four_level=True), energy)
    assert set(small.shifts()) == {1} and self_shifts(small.state(0)) == 1
    assert small.weights(x) == [x ** (e - min(small.energies)) for e in small.energies]
