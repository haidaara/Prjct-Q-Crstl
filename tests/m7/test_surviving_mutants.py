"""Door fix 12: tests for the three broken copies that passed the M7 tests (acceptance gate G44:
K5, O2 and O3)."""

import math
from types import SimpleNamespace

import pytest

from src.lattice import obstacles
from src.lattice.approximant import make_approximant
from src.measures.ribbons import lower_bound
from src.sampler import fast
from src.sampler.fast.open import OpenSampler


@pytest.mark.skipif(not fast.available(), reason="needs a C compiler")
def test_a_wait_is_one_attempt_or_more():
    """K5. One attempt makes at most one move, and makes one with probability Q."""
    sampler = OpenSampler(make_approximant(3, 2), 0.0, seed="k5")
    expected = variance = 0.0
    for _ in range(4000):
        q = sum(sampler.class_counts().values()) / sampler.n          # beta = 0: every allowed flip is made
        before = sampler.moves
        sampler.advance(1)
        assert sampler.moves - before <= 1
        expected += q
        variance += q * (1 - q)
    assert abs(sampler.moves - expected) < 4 * math.sqrt(variance)


def test_a_tile_belongs_to_one_shape_only():
    """O2. A tile inside two shapes belongs to the first."""
    state = make_approximant(8, 5)
    a, b = ("disc", 0.5, 0.5, 3.0), ("disc", 0.55, 0.5, 3.0)
    alone_a, alone_b = obstacles.obstacle_tiles(state, [a])[0], obstacles.obstacle_tiles(state, [b])[0]
    assert set(alone_a) & set(alone_b)
    first, second = obstacles.obstacle_tiles(state, [a, b])
    assert first == alone_a and set(second) == set(alone_b) - set(alone_a)


def test_the_lower_bound_rounds_up():
    """O3. |net| >= (|D| - s) / 2 with an odd right side needs the next whole number."""
    def ribbon(lean, closed=True, entry=0, exit=0):
        return SimpleNamespace(lean_sum=lean, closed=closed, entry=entry, exit=exit)

    for table, bound in (([ribbon(4)], 2), ([ribbon(-4)], 2), ([ribbon(0)], 0), ([ribbon(1, False)], 1),
                         ([ribbon(2, False, entry=1)], 1), ([ribbon(-4, False, exit=-1)], 2),
                         ([ribbon(2, False, 1, -1)], 0), ([ribbon(3, False), ribbon(3, False, 1)], 3)):
        assert lower_bound(table) == bound
