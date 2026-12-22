"""Door fixes 1, 2, 3 and 9: no overlapping, empty or damaged tiling gets in."""

import json

import numpy as np
import pytest

from src.lattice.approximant import approximant_faces, make_approximant, period_vectors
from src.lattice.checks import full_check


# ---- 1. the generator
@pytest.mark.parametrize("p, q", [(1, 2), (2, 3), (0, 1), (3, 5), (3, -1), (-2, 1), (0, 0)])
def test_the_generator_refuses_cells_that_are_no_tiling(p, q):
    with pytest.raises(ValueError):
        make_approximant(p, q)
    with pytest.raises(ValueError):
        approximant_faces(*period_vectors(p, q))


def test_the_generator_keeps_every_good_cell():
    for p in range(1, 7):
        for q in range(p + 1):
            full_check(make_approximant(p, q))
    assert make_approximant(np.int64(2), np.int64(1)).faces == make_approximant(2, 1).faces


@pytest.mark.parametrize("p, q", [(2.0, 1), (2, 1.0), ("2", 1), (True, 1), (2.5, 1)])
def test_the_generator_refuses_numbers_that_are_not_integers(p, q):
    with pytest.raises(TypeError):
        make_approximant(p, q)
