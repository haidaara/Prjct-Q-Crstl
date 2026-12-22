"""M6: statistics of yes-or-no outcomes and of times that some runs never reach.

A run that has not healed when it ends is kept as *unfinished* (censored at its last
attempt), never dropped: dropping them would make healing look faster and surer than it is.

* ``wilson``: 95% interval of a success rate from k successes in n runs (Wilson's score
  interval; it behaves at k = 0 and k = n, where the usual +- formula gives zero width).
* ``kaplan_meier``: the share of runs not yet healed against time, with unfinished runs
  leaving the count at the time they end (Kaplan and Meier 1958).
* ``quantile_time``: the time by which a given share has healed, read from that curve, with
  an interval from resampling the runs. ``inf`` means: not reached within the runs.

Refused with an error: counts that are not whole numbers with 0 <= k <= n, times that are
negative, infinite or NaN (an unfinished run has the time it ended), lists of unequal length
and empty lists.
"""

from __future__ import annotations

import math

import numpy as np

from ..lattice.arguments import WrongType, finite, whole

Z95 = 1.959963984540054


def wilson(k, n, z=Z95):
    """(rate, low, high) for k successes of n."""
    n = whole(n, "n (runs)", low=1)
    k = whole(k, "k (successes)", high=n + 1)
    if not (0 < z < math.inf):
        raise ValueError(f"z = {z} is not a number of standard deviations.")
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return p, max(0.0, centre - half), min(1.0, centre + half)


def _runs(times, finished):
    """The two lists as arrays, checked."""
    times = np.array(finite(times, "times"))
    finished = np.asarray(finished)
    if times.shape != finished.shape:
        raise ValueError(f"{len(times)} times for {finished.size} entries of finished.")
    if not len(times):
        raise ValueError("No runs.")
    if finished.dtype != bool and not (finished.dtype.kind in "iu" and np.isin(finished, (0, 1)).all()):
        raise WrongType("finished must hold True or False for every run.")
    if times.min() < 0:
        raise ValueError(f"times holds a negative time, {times.min()}.")
    return times, finished.astype(bool)


def kaplan_meier(times, finished):
    """Survival curve. ``times``: time of healing, or the time the run ended for unfinished
    runs; ``finished``: True where the run healed. Returns (t, S): S[i] is the share not yet
    healed just after t[i], t the distinct healing times in rising order."""
    return _curve(*_runs(times, finished))


def _curve(times, finished):
    order = np.argsort(times, kind="stable")
    times, finished = times[order], finished[order]
    n = len(times)
    t_out, s_out, s = [], [], 1.0
    i = 0
    while i < n:
        j = i
        while j < n and times[j] == times[i]:
            j += 1
        events = int(finished[i:j].sum())
        if events:
            s *= 1.0 - events / (n - i)
            t_out.append(times[i])
            s_out.append(s)
        i = j
    return np.array(t_out), np.array(s_out)


def _quantile(times, finished, q):
    t, s = _curve(times, finished)
    hit = np.nonzero(s <= 1.0 - q + 1e-12)[0]
    return float(t[hit[0]]) if len(hit) else math.inf


def quantile_time(times, finished, q=0.5, resamples=2000, seed=0):
    """(value, low, high): the time by which the share q has healed, with a 95% interval
    from ``resamples`` resamplings of the runs (percentile bootstrap). inf = not reached."""
    times, finished = _runs(times, finished)
    if not 0 < q <= 1:
        raise ValueError(f"q = {q} is not a share of the runs.")
    resamples = whole(resamples, "resamples", low=1)
    value = _quantile(times, finished, q)
    rng = np.random.default_rng(seed)
    n = len(times)
    draws = np.empty(resamples)
    for r in range(resamples):
        pick = rng.integers(0, n, n)
        draws[r] = _quantile(times[pick], finished[pick], q)
    low = np.quantile(draws, 0.025, method="lower")
    high = np.quantile(draws, 0.975, method="higher")
    return value, float(low), float(high)


def mean_with_error(values):
    """(mean, standard error) of independent runs."""
    v = np.array(finite(values, "values"))
    if len(v) < 2:
        raise ValueError("Two runs or more.")
    return float(v.mean()), float(v.std(ddof=1) / math.sqrt(len(v)))


__all__ = ["kaplan_meier", "mean_with_error", "quantile_time", "wilson"]
