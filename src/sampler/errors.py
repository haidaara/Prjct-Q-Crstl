"""M4: error bars for averages of correlated Monte Carlo data.

Two independent routes to the error of a mean, a jackknife for quantities that are not plain
means, and tests of agreement. Conventions:

* tau_int = 1/2 + sum over t >= 1 of rho(t), in units of the spacing of the series
  (Wolff 2004, Eq. 25; Newman and Barkema Eq. 3.20 integrates the same function). The error
  of the mean of n values is sqrt(2 tau_int variance / n) (Wolff Eq. 23; Newman and Barkema
  Eq. 3.40; Landau and Binder Eq. 4.48), and n / (2 tau_int) values are effectively independent.
* Blocking (Flyvbjerg and Petersen 1989, Sec. IV): neighbours are averaged in pairs again and
  again; sqrt(c0 / (n' - 1)) rises to a plateau, which is the error of the mean. Its own
  relative uncertainty is 1 / sqrt(2 (n' - 1)) (their Eq. 28).

Plateau rule of ``blocking`` (two-sided, asked for by the review of the pilot): among the
levels with at least ``min_blocks`` blocks, find the first run of ``window`` successive levels
that agree pairwise within their summed uncertainties, upward and downward, and after which no
level rises above the run by more than the summed uncertainties. The error reported is the
largest estimate of the run. Without such a run there is no error bar: the largest estimate is
returned as a lower bound and ``plateau`` is False. Successive levels are computed from the
same data, so their true scatter is smaller than the uncertainties used: the rule is lenient
on agreement and strict on a rising trend, which is the failure that matters.

NaN and infinite input is refused with a ValueError by every function (acceptance gates,
December 2026), as are columns or weights of unequal length.

Everything works on plain Python sequences; NumPy is used for the autocorrelation sums when it
is installed.
"""

from __future__ import annotations

import math

from ..lattice.arguments import finite, whole


# ---------------------------------------------------------------------------- blocking
def blocking_table(series):
    """[(blocks n', estimate sqrt(c0/(n'-1)), its uncertainty)] for every halving level."""
    x = finite(series, "series")
    table = []
    while len(x) >= 2:
        n = len(x)
        m = math.fsum(x) / n
        c0 = math.fsum((v - m) ** 2 for v in x) / n
        est = math.sqrt(c0 / (n - 1))
        table.append((n, est, est / math.sqrt(2 * (n - 1))))
        if n % 2:
            x = x[:-1]          # Flyvbjerg and Petersen, Sec. VIII: drop one value
        x = [(x[k] + x[k + 1]) / 2 for k in range(0, len(x), 2)]
    return table


def blocking(series, min_blocks=32, window=3):
    """Error of the mean of a correlated series by blocking.

    Returns {"mean", "error", "plateau" (bool), "level" (index of the first level of the
    plateau, or None), "naive" (error if the values were independent), "tau_int" (implied by
    error/naive, in units of the spacing), "table"}.
    """
    values = finite(series, "series")
    n = len(values)
    if n < 2:
        raise ValueError("Blocking needs at least two values.")
    mean = math.fsum(values) / n
    table = blocking_table(values)
    naive = table[0][1]
    usable = [k for k, row in enumerate(table) if row[0] >= min_blocks]
    found = None
    for start in range(len(usable) - window + 1):
        run = [table[k] for k in usable[start:start + window]]
        if any(abs(a[1] - b[1]) > a[2] + b[2] for i, a in enumerate(run) for b in run[i + 1:]):
            continue
        top = max(run, key=lambda row: row[1])
        later = [table[k] for k in usable[start + window:]]
        if any(row[1] > top[1] + top[2] + row[2] for row in later):
            continue
        found = (usable[start], top[1])
        break
    if found is None:
        # No plateau: a lower bound only. It is taken over the levels with at least
        # ``min_blocks`` blocks (changed in M5; before, levels of three blocks could set it,
        # and those scatter by 50%). A series shorter than that has its plain error.
        error = max((table[k][1] for k in usable), default=naive)
        level, plateau = None, False
    else:
        level, error = found
        plateau = True
    tau = 0.5 * (error / naive) ** 2 if naive > 0 else 0.5
    return {"mean": mean, "error": error, "plateau": plateau, "level": level, "naive": naive,
            "tau_int": tau, "table": table}


# ---------------------------------------------------------------------------- autocorrelation
def autocovariance(series, max_lag):
    """Gamma(t) = (1/(n-t)) sum (x_i - m)(x_(i+t) - m) for t = 0 .. max_lag (Wolff Eq. 31)."""
    finite(series, "series")
    return _autocovariance(series, max_lag)


def _autocovariance(series, max_lag):
    n = len(series)
    max_lag = min(max_lag, n - 1)
    try:
        import numpy as np

        x = np.asarray(series, dtype=float)
        x = x - x.mean()
        return [float(x[:n - t] @ x[t:]) / (n - t) for t in range(max_lag + 1)]
    except ImportError:
        m = math.fsum(series) / n
        x = [v - m for v in series]
        return [math.fsum(x[i] * x[i + t] for i in range(n - t)) / (n - t) for t in range(max_lag + 1)]


def tau_int(series, s=1.5, max_lag=None, tail=True):
    """Integrated autocorrelation time with Wolff's automatic window (his Sec. 3.3), widened
    where the series shows a slower tail.

    Wolff's window. With tau(W) from s / tau = ln((2 tau_int(W) + 1) / (2 tau_int(W) - 1))
    (Eq. 51), the window is the first W at which g(W) = exp(-W / tau) - tau / sqrt(W n) is
    negative (Eq. 52); s = 1.5 is his default. The rule supposes that the correlations die out
    with a time of about s tau_int. A slow mode of small amplitude breaks that: the sum is cut
    while rho is still well above its noise, and tau_int reads low (5% for the energy of the
    36-tile patch, a factor 5 for the mean index of the 29-tile cell at beta = 3; M4 exit
    test, Sec. 4).

    Tail step (M5, ``tail=True``). The last two thirds of the window are split in two equal
    stretches of h lags with sums S1 and S2. If S2 stands above its noise, S2 > 2 sqrt(2 tau_int
    h / n), the stretch gives a decay time h / ln(S1 / S2) of the tail (no decay seen
    if S2 >= S1: ten times the window). If that time is longer than the one in use, the window
    is moved to the first W at which g(W) is negative with the tail's time, and the step is
    repeated (at most six times). A move that would lower the sum is not made: a tail adds. Calibrated on exact autocorrelation functions and on real
    chains in scripts/m5/error_tools.py.

    Bias. The estimate of Gamma(t) is low by about C / n, C = Gamma(0) 2 tau_int, because the
    mean is taken from the same data (Wolff Eq. 49, as in his published program; to be
    confirmed on the page). It is added back before tau_int is formed.

    Returns {"tau_int", "tau_error" (Eq. 42), "window", "mean", "error" (of the mean, Eq. 23),
    "naive", "n_eff" = n / (2 tau_int), "ok" (False when the window reached max_lag: the run
    is too short for this quantity), "wolff_window" (before the tail step), "tail_time" (decay
    time of the tail that set the window, or None)}.
    """
    n = len(series)
    if n < 8:
        raise ValueError("Too few values for an autocorrelation time.")
    mean = math.fsum(finite(series, "series")) / n
    limit = n // 4 if max_lag is None else min(max_lag, n // 2)
    gamma = _autocovariance(series, min(64, limit))
    g0 = gamma[0]
    naive = math.sqrt(g0 / n) if g0 > 0 else 0.0
    if g0 <= 0:
        return {"tau_int": 0.5, "tau_error": 0.0, "window": 0, "mean": mean, "error": 0.0,
                "naive": 0.0, "n_eff": float(n), "ok": True, "wolff_window": 0, "tail_time": None}

    def rho(w):
        nonlocal gamma
        while w >= len(gamma):
            gamma = _autocovariance(series, min(limit, 2 * len(gamma)))
        return gamma[w] / g0

    # Wolff's window
    tau_sum, window, ok = 0.5, None, False
    for w in range(1, limit + 1):
        tau_sum += rho(w)
        tau_w = 1e-9 if tau_sum <= 0.5 else s / math.log((2 * tau_sum + 1) / (2 * tau_sum - 1))
        if math.exp(-w / tau_w) - tau_w / math.sqrt(w * n) < 0:
            window, ok = w, True
            break
    if window is None:
        window = limit
    wolff_window, time_used, tail_time = window, tau_w, None

    # tail step
    rounds = 0
    while tail and ok and rounds < 6:
        rounds += 1
        h = window // 3
        if h < 2:
            break
        s1 = math.fsum(rho(w) for w in range(window - 2 * h + 1, window - h + 1))
        s2 = math.fsum(rho(w) for w in range(window - h + 1, window + 1))
        if s2 <= 2.0 * math.sqrt(2 * max(tau_sum, 0.5) * h / n) or s1 <= 0:
            break
        seen = 10.0 * window if s2 >= s1 else h / math.log(s1 / s2)
        if seen <= time_used:
            break
        new = None
        for w in range(window + 1, limit + 1):
            if math.exp(-w / seen) - seen / math.sqrt(w * n) < 0:
                new = w
                break
        if new is None:
            new, ok = limit, False
        added = math.fsum(rho(w) for w in range(window + 1, new + 1))
        if added <= 0:
            # A tail adds to the sum. An extension that lowers it was noise taken for a tail
            # (it happens in short runs, where the wide window then sums noise only): keep
            # the window as it was.
            if new == limit:
                ok = True
            break
        time_used = tail_time = seen
        tau_sum += added
        window = new

    # bias of Gamma from the subtracted mean (Wolff Eq. 49)
    c = 2 * tau_sum * g0
    tau = (c + (2 * window + 1) * c / n) / (2 * (g0 + c / n))
    tau = max(tau, 0.5 * 1e-3)
    tau_error = math.sqrt(max(0.0, 4.0 / n * (window + 0.5 - tau))) * tau
    return {"tau_int": tau, "tau_error": tau_error, "window": window, "mean": mean,
            "error": math.sqrt(2 * tau * g0 / n), "naive": naive, "n_eff": n / (2 * tau), "ok": ok,
            "wolff_window": wolff_window, "tail_time": tail_time}


def mean_with_error(series, min_blocks=32):
    """Mean with the larger of the two error estimates (Landau and Binder, Sec. 5.9.6: "choose
    the least optimistic one"). ``trusted`` is True only if blocking found a plateau and the
    autocorrelation sum found its window."""
    b = blocking(series, min_blocks=min_blocks)
    t = tau_int(series)
    return {"mean": b["mean"], "error": max(b["error"], t["error"]),
            "error_blocking": b["error"], "error_window": t["error"], "naive": b["naive"],
            "tau_int": t["tau_int"], "tau_error": t["tau_error"], "n_eff": t["n_eff"],
            "plateau": b["plateau"], "window_found": t["ok"], "trusted": b["plateau"] and t["ok"],
            "n": len(series)}


# ---------------------------------------------------------------------------- jackknife
def block_sums(columns, n_blocks):
    """Sums of each column over n_blocks consecutive blocks of equal length (a remainder at
    the end is dropped). ``columns`` is a list of equally long sequences."""
    n = len(columns[0])
    if any(len(col) != n for col in columns):
        raise ValueError("The columns differ in length.")
    columns = [finite(col, f"column {k}") for k, col in enumerate(columns)]
    size = n // whole(n_blocks, "n_blocks", low=1)
    if size < 1:
        raise ValueError("More blocks than values.")
    return [[math.fsum(col[b * size:(b + 1) * size]) for col in columns] for b in range(n_blocks)]


def jackknife(blocks, estimator):
    """Leave-one-block-out jackknife (Flyvbjerg and Petersen Sec. IX; Landau and Binder
    Eqs. 5.78-5.79). ``blocks`` holds one list of sums per block; ``estimator`` maps the
    column totals of a set of blocks to the quantity. Returns (bias-corrected value, error,
    value from all blocks)."""
    g = len(blocks)
    if g < 2:
        raise ValueError("The jackknife needs at least two blocks.")
    width = len(blocks[0])
    for k, block in enumerate(blocks):
        if len(block) != width:
            raise ValueError("The blocks differ in their number of columns.")
        finite(block, f"blocks[{k}]")
    totals = [math.fsum(b[k] for b in blocks) for k in range(width)]
    full = estimator(totals)
    partial = [estimator([totals[k] - b[k] for k in range(width)]) for b in blocks]
    mean_partial = math.fsum(partial) / g
    error = math.sqrt((g - 1) / g * math.fsum((p - mean_partial) ** 2 for p in partial))
    return g * full - (g - 1) * mean_partial, error, full


def _weights(weights, n):
    w = finite(weights, "weights")
    if len(w) != n:
        raise ValueError(f"{len(w)} weights for {n} values.")
    if any(v < 0 for v in w):
        raise ValueError("A weight is negative.")
    return w


def specific_heat(energies, beta, n_tiles, n_blocks=32, weights=None):
    """c = beta**2 (<E**2> - <E>**2) / N per tile with a jackknife error (Newman and Barkema
    Eq. 1.37; Tang and Jaric Eq. 6.13 with the factor N restored). ``energies`` are total
    energies. Blocks must be much longer than the correlation time. With ``weights`` the
    averages are weighted (rejection-free runs). Returns (value, error).

    32 blocks is a choice of this project, the same as ``blocking``'s smallest number of
    blocks: the error is then itself uncertain by 1 / sqrt(2 x 31), about 13%."""
    finite((beta, n_tiles), "(beta, n_tiles)")
    energies = finite(energies, "energies")
    w = [1.0] * len(energies) if weights is None else _weights(weights, len(energies))
    cols = [w, [a * e for a, e in zip(w, energies)], [a * e * e for a, e in zip(w, energies)]]

    def estimator(t):
        m1, m2 = t[1] / t[0], t[2] / t[0]
        return beta * beta * (m2 - m1 * m1) / n_tiles

    value, error, _ = jackknife(block_sums(cols, n_blocks), estimator)
    return value, error


def weighted_mean(values, weights, n_blocks=32):
    """sum(w v) / sum(w) with a jackknife error over consecutive blocks of moves. For the
    time averages of a rejection-free run (weights = residence times). Returns (mean, error)."""
    values = finite(values, "values")
    w = _weights(weights, len(values))
    cols = [w, [a * v for a, v in zip(w, values)]]
    value, error, _ = jackknife(block_sums(cols, n_blocks), lambda t: t[1] / t[0])
    return value, error


# ---------------------------------------------------------------------------- agreement tests
def gamma_q(a, x):
    """Regularised upper incomplete gamma function Q(a, x) (series and continued fraction)."""
    finite((a, x), "(a, x)")
    if x < 0 or a <= 0:
        raise ValueError("gamma_q needs a > 0 and x >= 0.")
    if x == 0:
        return 1.0
    log_prefactor = -x + a * math.log(x) - math.lgamma(a)
    if x < a + 1:
        term = total = 1.0 / a
        k = a
        for _ in range(10_000):
            k += 1
            term *= x / k
            total += term
            if abs(term) < abs(total) * 1e-16:
                break
        return max(0.0, 1.0 - total * math.exp(log_prefactor))
    tiny = 1e-300
    b = x + 1 - a
    c = 1 / tiny
    d = 1 / b
    h = d
    for i in range(1, 10_000):
        an = -i * (i - a)
        b += 2
        d = an * d + b
        d = tiny if abs(d) < tiny else d
        c = b + an / c
        c = tiny if abs(c) < tiny else c
        d = 1 / d
        delta = d * c
        h *= delta
        if abs(delta - 1) < 1e-16:
            break
    return min(1.0, h * math.exp(log_prefactor))


def chi2_probability(chi2, dof):
    """Probability that a chi-square variable with ``dof`` degrees of freedom exceeds chi2."""
    finite((chi2, dof), "(chi2, dof)")
    if dof <= 0:
        return 1.0
    return gamma_q(dof / 2.0, chi2 / 2.0)


def combine_runs(means, errors=None):
    """Mean of independent runs, its error from their scatter, and their agreement.

    Returns {"mean", "error" (scatter / sqrt(R)), "scatter", "runs"} and, when the runs' own
    errors are given, "error_internal" (from the runs' own errors), "chi2", "dof" and "Q" (the
    probability of a chi-square this large if the runs sample one distribution and their own
    errors are right; Wolff 2004, Eqs. 27-28). A Q far below 0.1 says they do not.
    """
    r = len(means)
    if r < 2:
        raise ValueError("At least two runs are needed.")
    means = finite(means, "means")
    mean = math.fsum(means) / r
    scatter = math.sqrt(math.fsum((m - mean) ** 2 for m in means) / (r - 1))
    out = {"mean": mean, "error": scatter / math.sqrt(r), "scatter": scatter, "runs": r}
    if errors is not None:
        errors = finite(errors, "errors")
        if len(errors) != r:
            raise ValueError(f"{len(errors)} errors for {r} means.")
        if min(errors) <= 0:
            raise ValueError("An error is zero or negative: such a run has no weight.")
        w = [1.0 / (e * e) for e in errors]
        wmean = math.fsum(a * m for a, m in zip(w, means)) / math.fsum(w)
        chi2 = math.fsum(a * (m - wmean) ** 2 for a, m in zip(w, means))
        out.update(mean_weighted=wmean, error_internal=1.0 / math.sqrt(math.fsum(w)),
                   chi2=chi2, dof=r - 1, Q=chi2_probability(chi2, r - 1))
    return out


def _pool(observed, expected, min_expected):
    """Cells with a small expectation are merged into one; if that one is still small it is
    merged with the smallest of the others. Returns [(observed, expected)]. The usual limit
    of 5 is Cochran's rule for the chi-square test (Cochran 1954; Numerical Recipes Sec. 14.3)."""
    cells = sorted(((o, e) for o, e in zip(observed, expected) if e >= min_expected), key=lambda c: c[1])
    rest_o = sum(o for o, e in zip(observed, expected) if e < min_expected)
    rest_e = math.fsum(e for o, e in zip(observed, expected) if e < min_expected)
    if rest_e > 0 or rest_o > 0:
        # (counts in cells of zero expectation never come here: see ``_impossible``)
        if rest_e >= min_expected or not cells:
            cells.append((rest_o, rest_e))
        else:
            cells[0] = (cells[0][0] + rest_o, cells[0][1] + rest_e)
    return cells


def _counts(observed, expected):
    """Counts and expectations, checked: finite, not negative, equally many."""
    if len(observed) != len(expected) or not len(observed):
        raise ValueError(f"{len(observed)} counts for {len(expected)} expectations.")
    if min(finite(observed, "observed")) < 0 or min(finite(expected, "expected")) < 0:
        raise ValueError("A count or an expectation is negative.")


def _impossible(observed, expected):
    """True if anything was seen in a cell whose expectation is zero. Such a count refutes the
    expected law whatever the rest looks like. It is never pooled: merged into another cell
    it would be hidden (until 22 December 2026 it was, and gave a probability up to 1)."""
    return any(o > 0 and e <= 0 for o, e in zip(observed, expected))


def pooled_chi2(observed, expected, min_expected=5.0):
    """Pearson chi-square of counts against expected counts for ONE set of independent trials
    with a fixed total (one multinomial). Cells with a small expectation are pooled, so that
    no cell of the sum has an expectation below ``min_expected``. Returns (chi2, dof,
    probability) with dof = cells - 1. A count in a cell of zero expectation gives
    (inf, dof, 0.0)."""
    _counts(observed, expected)
    cells = _pool(observed, expected, min_expected)
    if _impossible(observed, expected) or any(e <= 0 for _, e in cells):
        return math.inf, max(0, len(cells) - 1), 0.0
    chi2 = math.fsum((o - e) ** 2 / e for o, e in cells)
    dof = len(cells) - 1
    return chi2, dof, chi2_probability(chi2, dof)


def grouped_chi2(groups, min_expected=5.0):
    """Chi-square for many multinomials at once: ``groups`` is a list of (observed counts,
    expected counts), one pair per set of trials (for the kernel test: one per state visited,
    the trials being the steps taken from that state). Cells are pooled inside each group and
    each group gives cells - 1 degrees of freedom; a group left with one cell gives none.
    Pooling across groups would be wrong: a cell that holds most of its group's probability
    contributes far less than 1 to the sum. Returns (chi2, dof, probability); a count in a
    cell of zero expectation in any group gives (inf, dof, 0.0)."""
    chi2, dof, refuted = 0.0, 0, False
    for observed, expected in groups:
        _counts(observed, expected)
        refuted = refuted or _impossible(observed, expected)
        cells = _pool(observed, expected, min_expected)
        if len(cells) < 2:
            continue
        dof += len(cells) - 1
        if not refuted:
            chi2 += math.fsum((o - e) ** 2 / e for o, e in cells)
    if refuted:
        return math.inf, dof, 0.0
    return chi2, dof, chi2_probability(chi2, dof)


__all__ = ["autocovariance", "block_sums", "blocking", "blocking_table", "chi2_probability",
           "combine_runs", "gamma_q", "grouped_chi2", "jackknife", "mean_with_error", "pooled_chi2",
           "specific_heat", "tau_int", "weighted_mean"]
