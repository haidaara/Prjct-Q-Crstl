"""Door fixes 6 and 7: the error and survival tools refuse input that has no answer."""

import math

import pytest

from src.sampler import errors


def test_a_count_where_none_is_possible_refutes_the_law():
    for observed, expected in (([5, 5], [0, 10]), ([10, 5], [10, 0]), ([1, 50, 50], [0.0, 50.5, 50.5])):
        chi2, dof, p = errors.pooled_chi2(observed, expected)
        assert (chi2, p) == (math.inf, 0.0) and dof >= 0
    good = ([50, 50], [50.0, 50.0])
    chi2, dof, p = errors.grouped_chi2([good, ([5, 40, 60], [0.0, 50.0, 50.0]), good])
    assert (chi2, dof, p) == (math.inf, 3, 0.0)
    assert errors.grouped_chi2([([3], [0.0])])[2] == 0.0


def test_empty_cells_of_zero_expectation_change_nothing():
    assert errors.pooled_chi2([48, 0, 52], [50.0, 0.0, 50.0]) == errors.pooled_chi2([48, 52], [50.0, 50.0])
    assert errors.grouped_chi2([([48, 0, 52], [50.0, 0.0, 50.0])]) == errors.grouped_chi2([([48, 52], [50.0, 50.0])])
