"""Review R4 of the error tool: a specific heat without an error, its group rule, and frozen M5 points."""
import random

import pytest

from scripts.m5 import analysis
from src.sampler import errors


def noise(seed, n=6400):
    rng = random.Random(seed)
    return [rng.gauss(10.0, 1.0) for _ in range(n)]


def test_a_specific_heat_without_scatter_of_the_blocks_has_no_error():
    value, error = errors.specific_heat([0.0, 1.0] * 320, 1.0, 1)
    assert value == pytest.approx(0.25) and error is None
    assert errors.specific_heat([2.0] * 640, 1.0, 1) == (0.0, None)
    assert errors.specific_heat(noise(1), 0.0, 1) == (0.0, 0.0)              # exact by its factor
    assert errors.specific_heat(noise(1), 1.0, 1)[1] > 0


def test_group_of_specific_heats():
    chains = [noise(k) for k in range(8)]
    c, energy = errors.combine_specific_heat(chains, 2.0, 4, slow_time=1.0), errors.combine_series(chains, slow_time=1.0)
    own = [errors.specific_heat(x, 2.0, 4) for x in chains]
    assert c["value"] == pytest.approx(sum(v for v, _ in own) / 8) and c["value"] == pytest.approx(1.0, abs=0.05)
    assert c["error_internal"] == pytest.approx(sum(e * e for _, e in own) ** 0.5 / 8)
    assert c["error"] == max(c["error_scatter"], c["error_internal"]) and c["dof"] == 7
    assert energy["certified"] and c["certified"] and c["flags"] == []


def test_a_specific_heat_can_be_rare_where_the_energy_is_not():
    chains = []
    for k in range(8):                                       # steps up and down in turn: the mean stays symmetric
        x = noise(k)
        for j in range(4):
            start = 300 + 1500 * j + 97 * k
            x[start:start + 40] = [v + (8.0 if j % 2 else -8.0) for v in x[start:start + 40]]
        chains.append(x)
    assert "rare" not in errors.combine_series(chains, slow_time=1.0)["flags"]
    c = errors.combine_specific_heat(chains, 1.0, 1, slow_time=1.0)
    assert "rare" in c["flags"] and not c["certified"]


def test_a_chain_without_an_error_freezes_the_group():
    chains = [noise(k) for k in range(7)] + [[10.0] * 6400]
    c = errors.combine_specific_heat(chains, 1.0, 1)
    assert c["flags"].count("frozen") == 1 and c["error"] == c["error_scatter"] and c["error_internal"] is None and c["Q"] is None
    assert "frozen" in errors.combine_specific_heat([[0.0, 1.0] * 640] * 8, 1.0, 1)["flags"]


def test_constant_chains_are_not_trusted_in_m5():
    point = analysis.combine([[2.0] * 640] * 8)
    assert point["error"] == 0 and point["trusted"] is False and point["n_trusted"] == 0
