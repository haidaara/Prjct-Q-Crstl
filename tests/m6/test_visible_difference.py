"""The smallest visible difference (scripts/visible_difference.py) against direct trials: a line
with a true difference of the printed size must fail in the printed share of the trials."""
import numpy as np
import pytest
from scipy import stats

from scripts import visible_difference as V

TRIALS = 40000


@pytest.mark.parametrize("limit,power", ((3.0, 0.8), (3.0, 0.5), (4.0, 0.8), (1.0, 0.8)))
def test_limit_on_a_difference(limit, power):
    d = V.seen_normal(limit, 1.0, power)
    measured = np.random.default_rng(1).normal(d, 1.0, TRIALS)
    assert (np.abs(measured) > limit).mean() == pytest.approx(power, abs=0.01)


def test_count_against_a_fixed_share():
    """The 20 quenches of M5 against the share 0.12: no smaller share can fail the line."""
    rejects = np.array([stats.binomtest(k, 20, 0.12).pvalue <= 0.01 for k in range(21)])
    low, high = V.seen_share(rejects, 20, start=0.12)
    assert low is None and not rejects[0]
    counts = np.random.default_rng(2).binomial(20, high, TRIALS)
    assert rejects[counts].mean() == pytest.approx(0.8, abs=0.01)


def test_two_shares():
    low, high = V.seen_two_shares(0.41, 400, 400, 3.0)
    assert low < 0.41 < high
    rng = np.random.default_rng(3)
    for q in (low, high):
        a, b = rng.binomial(400, 0.41, TRIALS), rng.binomial(400, q, TRIALS)
        pool = (a + b) / 800
        z = (b - a) / 400 / np.sqrt(pool * (1 - pool) * 2 / 400)
        assert (np.abs(z) >= 3).mean() == pytest.approx(0.8, abs=0.01)


def test_rank_test_on_times():
    rng = np.random.default_rng(4)
    a, b = rng.exponential(100, 200), rng.exponential(100, 200)
    ratio = V.seen_ratio(a, b, 0.0027)
    x, y = rng.exponential(100, (4000, 200)), rng.exponential(100 * ratio, (4000, 200))
    p = stats.mannwhitneyu(x, y, axis=1, alternative="two-sided").pvalue
    assert (p <= 0.0027).mean() == pytest.approx(0.8, abs=0.07)       # steps of 2% in the ratio, drawn samples


def test_a_verdict_is_read_from_exactly_one_line():
    log = "  [PASS] 1.2 the share agrees :: p = 0.7\n  [FAIL] 1.5 76 tiles: equal :: A 1, B 9\n"
    assert V.verdict_m5m6(log, "1.5 76") == ("FAIL", "A 1, B 9")
    with pytest.raises(ValueError):
        V.verdict_m5m6(log, "1.")
    with pytest.raises(ValueError):
        V.verdict_m7(log, "1.2")
