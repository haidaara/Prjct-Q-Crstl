"""Door fixes 4 and 5: a wrong argument is refused, never reinterpreted."""

import math

import numpy as np
import pytest

from src.annealing import schedules as S
from src.energy.matching_rules import MatchingRuleEnergy
from src.lattice.approximant import make_approximant
from src.lattice.arguments import temperature, whole
from src.sampler import fast
from src.sampler.fast.open import OpenSampler
from src.sampler.metropolis import MetropolisSampler
from src.sampler.rejection_free import RejectionFreeSampler
from src.sampler.streams import Stream

GOOD_SEEDS = {"m6/part/1": "text", 7: "int", ("m5-exit-1", 29, 0.5, 1): "tuple with a float"}
BAD_SEEDS = [True, 1.0, np.int64(1), np.float64(1.0), np.str_("a"), None, [1, 2], ("a", np.float64(0.5)),
             ("a", np.int64(3)), ("a", True)]

PICK = [2228703354566972515, 4335198228899140988, 7996076378069551262]
FIRST = [0.5207866078686085, 0.2368824499594031, 0.6733307715782529]


@pytest.mark.parametrize("seed", BAD_SEEDS, ids=repr)
def test_seeds_with_an_unsteady_repr_are_refused(seed):
    with pytest.raises(TypeError):
        fast.stream_seed(seed, "pick")
    with pytest.raises(TypeError):
        Stream(seed, "pick")


def test_the_hash_of_allowed_seeds_has_not_moved():
    """Values of the code before the fix: every stored run keeps its stream."""
    before = {("m6/part/1", "pick"): PICK[0], (7, "pick"): PICK[1], (("m5-exit-1", 29, 0.5, 1), "pick"): PICK[2]}
    for (seed, name), value in before.items():
        assert fast.stream_seed(seed, name) == value
    assert [Stream(seed, "pick").uniform() for seed in GOOD_SEEDS] == FIRST


NOT_BETA = ["1", b"1", True, np.True_, np.array(2.0), None, 1 + 1j, (1, 2)]
NOT_A_COUNT = ["1", True, np.True_, 1.0, 10.7, np.float64(3.0), None, np.array(2)]
TOO_LARGE = [1 << 62, 1 << 70, np.uint64(1 << 63)]


@pytest.fixture(scope="module", params=["fast", "open", "metropolis", "rejection_free"])
def sampler(request):
    state = make_approximant(2, 1)
    if request.param in ("fast", "open"):
        if not fast.available():
            pytest.skip("needs a C compiler")
        return (fast.FastSampler if request.param == "fast" else OpenSampler)(state, 1.0)
    return {"metropolis": MetropolisSampler, "rejection_free": RejectionFreeSampler}[request.param](
        state, MatchingRuleEnergy.four_level(), 1.0)


def _snapshot(s):
    return s.energy, getattr(s, "attempts", None), getattr(s, "time", None), s.sweeps


def test_beta(sampler):
    for bad in NOT_BETA:
        if isinstance(bad, tuple) and isinstance(sampler, OpenSampler):
            continue              # OpenSampler takes a list: one beta per zone
        with pytest.raises(TypeError):
            sampler.set_beta(bad)
    for bad in (-1, -0.1, math.nan, -math.inf):
        with pytest.raises(ValueError):
            sampler.set_beta(bad)
    for good in (0, 2, 0.5, np.float64(1.5), np.int64(1), math.inf, 1.0):
        sampler.set_beta(good)


def test_counts(sampler):
    calls = [getattr(sampler, name) for name in ("run", "run_attempts", "advance", "run_plain", "run_general", "run_moves")
             if hasattr(sampler, name)]
    if hasattr(sampler, "run_until"):
        calls.append(lambda n: sampler.run_until(0, n))
    before = _snapshot(sampler)
    for call in calls:
        for bad in NOT_A_COUNT:
            with pytest.raises(TypeError):
                call(bad)
        for bad in (-1, *TOO_LARGE):
            with pytest.raises(ValueError):
                call(bad)
    assert _snapshot(sampler) == before
    for call in calls:
        call(0)
        call(np.int64(2))
    sampler.verify()


def test_slots_and_zones(sampler):
    if not isinstance(sampler, (fast.FastSampler, OpenSampler)):
        pytest.skip("compiled samplers only")
    for bad in (0.0, 1.5, "1", True, None):
        with pytest.raises(TypeError):
            sampler.flip_cost(bad)
        with pytest.raises(TypeError):
            sampler.flip(bad)
    zone = np.zeros(sampler.n)
    zone[3] = 0.7
    use = (lambda z: sampler.run_general(1, [1.0], zone=z)) if isinstance(sampler, fast.FastSampler) \
        else (lambda z: sampler.set_zones(z, [1.0]))
    with pytest.raises(TypeError):
        use(zone)
    with pytest.raises(TypeError):
        use(zone > 0)
    use([0] * sampler.n)


def test_schedules():
    for bad in NOT_A_COUNT:
        for make in (lambda n: S.Stage(1.0, n), lambda n: S.hold(1.0, n), S.quench, S.tang_jaric_cooling,
                     lambda n: S.damage(0.0, n), lambda n: S.linear_beta(0.0, 1.0, 4, n),
                     lambda n: S.linear_beta(0.0, 1.0, n, 10), lambda n: S.linear_temperature(2.0, 1.0, 4, n),
                     lambda n: S.geometric_temperature(2.0, 1.0, n, 10)):
            with pytest.raises(TypeError):
                make(bad)
    for bad in (-1, *TOO_LARGE[1:]):
        with pytest.raises(ValueError):
            S.Stage(1.0, bad)
        with pytest.raises(ValueError):
            S.linear_beta(0.0, 1.0, 4, bad)
    with pytest.raises(TypeError):
        S.Stage("1", 3)
    with pytest.raises(ValueError):
        S.Stage(1.0, 3, hot_beta=-1.0)
    assert S.linear_beta(0, 1, 2, 11).sweeps == 11


def test_numpy_booleans_are_no_numbers():
    """By type, not by name: the name of NumPy's boolean changed between NumPy 1 and 2."""
    assert whole(np.int64(3), "count") == 3 and type(whole(np.int64(3), "count")) is int
    for bad in (np.True_, np.False_, True, np.array(3)):
        with pytest.raises(TypeError):
            whole(bad, "count")
    with pytest.raises(TypeError):
        temperature(np.True_)


def test_a_ramp_checks_its_length_before_it_is_built():
    for steps, total in ((1 << 31, 1.0), (1 << 31, None), (1 << 31, 10), (3, -math.inf)):
        for ramp in (S.linear_beta, S.linear_temperature, S.geometric_temperature):
            with pytest.raises((TypeError, ValueError)):
                ramp(2.0, 1.0, steps, total)
    assert S.Stage(0.0, 1 << 62).sweeps == 1 << 62          # longest stage
