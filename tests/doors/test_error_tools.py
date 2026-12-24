"""Door fixes 6 and 7: the error and survival tools refuse input that has no answer."""

import math
import threading

import pytest

from src.annealing import survival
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


SERIES = [float(k % 7) for k in range(200)]
TOOLS = {
    "blocking": lambda x: errors.blocking([*SERIES, x]),
    "blocking_table": lambda x: errors.blocking_table([*SERIES, x]),
    "autocovariance": lambda x: errors.autocovariance([*SERIES, x], 5),
    "tau_int": lambda x: errors.tau_int([*SERIES, x]),
    "mean_with_error": lambda x: errors.mean_with_error([*SERIES, x]),
    "block_sums": lambda x: errors.block_sums([[*SERIES, x]], 4),
    "jackknife": lambda x: errors.jackknife([[1.0], [x], [2.0]], lambda t: t[0]),
    "specific_heat": lambda x: errors.specific_heat([*SERIES, x], 1.0, 10),
    "specific_heat, beta": lambda x: errors.specific_heat(SERIES, x, 10),
    "weighted_mean": lambda x: errors.weighted_mean([*SERIES, x], [1.0] * 201),
    "weighted_mean, weights": lambda x: errors.weighted_mean([1.0] * 201, [*SERIES, x]),
    "gamma_q": lambda x: errors.gamma_q(2.0, x),
    "chi2_probability": lambda x: errors.chi2_probability(x, 3),
    "combine_runs": lambda x: errors.combine_runs([1.0, x]),
    "combine_runs, errors": lambda x: errors.combine_runs([1.0, 2.0], [0.1, x]),
    "pooled_chi2": lambda x: errors.pooled_chi2([10, 10], [10.0, x]),
    "grouped_chi2": lambda x: errors.grouped_chi2([([10, x], [10.0, 10.0])]),
    "kaplan_meier": lambda x: survival.kaplan_meier([1.0, x], [True, True]),
    "quantile_time": lambda x: survival.quantile_time([1.0, x], [True, True], resamples=5),
    "survival.mean_with_error": lambda x: survival.mean_with_error([1.0, x]),
}


@pytest.mark.parametrize("bad", [math.nan, math.inf, -math.inf])
@pytest.mark.parametrize("name", list(TOOLS))
def test_no_tool_takes_nan_or_infinity(name, bad):
    # in a thread: without the refusal the scan of the times never ends on NaN, and that must be
    # a failure, not a hang (Windows has no SIGALRM)
    raised = []

    def call():
        try:
            TOOLS[name](bad)
        except Exception as error:  # noqa: BLE001 - the kind of error is the result
            raised.append(error)

    worker = threading.Thread(target=call, daemon=True)
    worker.start()
    worker.join(30)
    assert not worker.is_alive(), "hangs"
    assert raised and isinstance(raised[0], ValueError), raised


def test_combine_runs_needs_positive_errors():
    for bad in ([0.1, 0.0], [0.1, -0.1], [0.1]):
        with pytest.raises(ValueError):
            errors.combine_runs([1.0, 2.0], bad)


def test_wilson_counts():
    for k, n in ((3, 2), (-1, 2), (0, 0), (1, -5)):
        with pytest.raises(ValueError):
            survival.wilson(k, n)
    for k, n in ((2.5, 4), (1.0, 2), (1, 2.0), (True, 2)):
        with pytest.raises(TypeError):
            survival.wilson(k, n)


def test_survival_lists():
    for tool in (survival.kaplan_meier, survival.quantile_time):
        for times, finished in (([1.0, 2.0], [True]), ([], []), ([-1.0, 2.0], [True, True])):
            with pytest.raises(ValueError):
                tool(times, finished)
    with pytest.raises(ValueError):
        survival.quantile_time([1.0, 2.0], [True, True], q=1.5)


def test_unequal_columns_and_weights():
    with pytest.raises(ValueError):
        errors.weighted_mean(SERIES, [1.0] * 10)
    with pytest.raises(ValueError):
        errors.specific_heat(SERIES, 1.0, 10, weights=[1.0] * 10)
    with pytest.raises(ValueError):
        errors.pooled_chi2([1, 2, 3], [3.0, 3.0])
