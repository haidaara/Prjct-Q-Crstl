"""Tests for the broken copies that passed every unit test in acceptance gate G23 (B05, B08, B35)."""

import cmath
import math

import pytest

from scripts.m5.exit_test import extrapolate
from src.energy.matching_rules import MatchingRuleEnergy, Tile, arrow, tile_edges
from src.lattice.approximant import make_approximant
from src.lattice.shift import half_turn, mean_index, state_key
from src.lattice.state import TilingState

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
