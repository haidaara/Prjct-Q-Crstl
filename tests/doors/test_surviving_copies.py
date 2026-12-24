"""Tests for the broken copies that passed every unit test in acceptance gate G23 (B05, B08, B33 to B35)."""

import cmath
import math

import numpy as np
import pytest

from scripts.m5.analysis import point, stiffness_and_slope, thermal_width, zero_width
from scripts.m5.common import start_state
from scripts.m5.exit_test import extrapolate
from src.energy.matching_rules import MatchingRuleEnergy, Tile, arrow, tile_edges
from src.lattice.approximant import make_approximant
from src.lattice.shift import half_turn, mean_index, state_key
from src.lattice.state import TilingState
from src.sampler import fast
from src.sampler.fast import FastSampler

STAR = [cmath.exp(2j * math.pi * k / 5) for k in range(5)]


@pytest.mark.parametrize("offset", [1, 3, -2])
def test_half_turn_of_a_tiling_with_an_index_offset(offset):
    """B05. The stored sums may start anywhere: the index is sum(n) + offset, and k becomes 5 - k."""
    plain = make_approximant(2, 1)
    faces = [((b[0] - offset, *b[1:]), i, j) for b, i, j in plain.faces]
    state = TilingState(faces, periods=plain.periods, index_offset=offset, four_level=True)
    turned = half_turn(state)
    indices = lambda s: sorted(sum(v) + s.index_offset for v in s.slot_vert)  # noqa: E731
    assert indices(state) == indices(plain) and set(indices(state)) <= {1, 2, 3, 4}
    assert indices(turned) == sorted(5 - k for k in indices(state))
    assert mean_index(turned) == pytest.approx(5 - mean_index(state), rel=1e-12)
    energy = MatchingRuleEnergy.four_level()
    assert energy.total(turned) == energy.total(state)
    assert state_key(half_turn(turned)) == state_key(state)


@pytest.mark.parametrize("i, j", [(i, j) for i in range(5) for j in range(i + 1, 5)])
@pytest.mark.parametrize("bit", [0, 1])
def test_arrows_of_every_tile_against_its_angles(i, j, bit):
    """B08. Turning the single arrow of one edge family round in every tile leaves all energies as
    they are, so the arrow itself is tested: on every tile the two single arrows point to the obtuse
    corner between them and the corner of the double arrows, for each pair of families alike."""
    def corner(*families):
        return tuple(1 if k in families else 0 for k in range(5))

    tile = Tile((corner(), corner(i), corner(j), corner(i, j)), i, j, bit)
    around = [corner(), corner(i), corner(i, j), corner(j)]
    place = {c: sum(x * s for x, s in zip(c, STAR)) for c in around}

    def angle(k):
        here, a, b = (place[around[m % 4]] for m in (k, k - 1, k + 1))
        return math.degrees(abs(cmath.phase((a - here) / (b - here))))

    apex = tile.corners[0 if bit == 0 else 3]
    for low, family in tile_edges(tile):
        high = tuple(x + (k == family) for k, x in enumerate(low))
        kind, head = arrow(tile, (low, family))
        end = high if head == 1 else low
        if apex in (low, high):
            assert kind == "D" and end == apex
        else:
            assert kind == "S" and angle(around.index(end)) > 90


def test_the_size_extrapolation_is_a_line_in_one_over_n():
    """B35. Energies made as a + b/N give back a and b, and points that are missing are left out."""
    a, b = 0.16, -0.99
    cells = (76, 199, 521, 1364, 3571)
    scan = {(n, 1.0): {"e": {"mean": a + b / n, "error": 1e-5 * (1 + n / 1000)}} for n in cells}
    fit, used = extrapolate(scan, 1.0)
    assert used == [199, 521, 1364, 3571]
    assert fit[0][0] == pytest.approx(a, abs=1e-10) and fit[0][1] == pytest.approx(b, abs=1e-7)
    del scan[(3571, 1.0)]
    fit, used = extrapolate(scan, 1.0, cells=cells)
    assert used == [76, 199, 521, 1364] and fit[0][0] == pytest.approx(a, abs=1e-10)


@pytest.mark.parametrize("stiffness", [0.74, 2.5])
def test_stiffness_and_slope_against_a_sum_over_waves(stiffness):
    """B33. A wave q of a surface with two height components and stiffness K has the mean square
    2 / (K q^2 area) (equipartition, the relation that gives K of the longest waves in ``point``). The sum
    over the waves of an L x L net, no formula with a logarithm, must grow with ln N at the slope returned."""
    def width(side):
        k = 2 * np.pi * np.arange(side) / side
        q2 = 4 - 2 * np.cos(k)[:, None] - 2 * np.cos(k)[None, :]
        q2[0, 0] = np.inf
        return float((2 / (stiffness * q2)).sum()) / side ** 2

    slope = (width(256) - width(64)) / math.log(16)
    assert stiffness_and_slope(stiffness) == pytest.approx(slope, rel=1e-3)
    assert stiffness_and_slope(slope) == pytest.approx(stiffness, rel=1e-3)


@pytest.mark.skipif(not fast.available(), reason="needs a C compiler")
def test_the_subtracted_width_is_the_average_over_the_lowest_states():
    """B34. Cold chains on 76 tiles stay in the lowest level and move there; W0 is their average, which
    is not the width of the ideal tiling (0.8309 against 0.8226 in docs/m5/logs/zero_temperature.log)."""
    settings = [dict(tiles=76, beta=60.0, seed=f"zero width {k}", samples=1000, every=20, discard=2000,
                     turned=k % 2 == 1, hot_start=0, store=False) for k in range(4)]
    cold = point(settings)
    value, error = zero_width(cold)
    ideal = FastSampler(start_state(76), 1.0).width()
    assert cold["e"]["mean"] * 76 == pytest.approx(2)
    assert value == pytest.approx(np.mean(cold["W2"]["chain_means"]), abs=1e-12)
    assert value == pytest.approx(0.83088, abs=0.002) and value - ideal > 10 * error


def test_thermal_width_takes_out_value_and_error():
    assert thermal_width((1.25, 0.03), (0.75, 0.04)) == pytest.approx((0.5, 0.05))
