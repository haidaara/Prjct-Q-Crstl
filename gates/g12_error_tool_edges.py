"""G12. Error tools and survival tools on degenerate input.

Pass lines (fixed before the run):
 1. any NaN or infinity in the input is refused with ValueError by every tool;
 2. a constant series gives finite numbers and error 0;
 3. a series with a trend or a step is never "trusted" (100 series each);
 4. an alternating series gives a finite error not above the naive one;
 5. series of 1 to 64 values give finite numbers or ValueError, and are never "trusted";
 6. heavy-tailed (Cauchy) series give finite numbers or ValueError;
 7. independent Gaussian values: error within 20% of sigma/sqrt(n), trusted in 90% or more of 200 series;
 8. AR(1) series with rho = 0.9 (tau_int = 9.5 exactly): error within 15% of the exact one on average over 50 series;
 9. wilson refuses k < 0, k > n, n <= 0 and gives 0 <= low <= rate <= high <= 1 otherwise;
10. survival: no finished run gives an infinite median; ties, one run and unequal lengths give a right answer or ValueError;
11. combine_runs with a zero error is refused with ValueError;
12. the chi-square tools give probability 0 (or refuse) when a count stands in a cell of zero expectation.

Amendment (22 December 2026, decided by the gates thread; the first record is kept in
gates/records/first-runs/G12-run1.json): the bounds of line 9 are compared with a tolerance
of 1e-12, because the lower bound of 0 successes came out 5.6e-17 above the rate 0
(rounding). The refusals asked for by line 9 are unchanged. Only line 9 is rerun
(gates/amend_22dec.py).

Amendment of line 7 (22 December 2026, gates/protocols/stage3.md): fresh seeds, 200 series of
8,192 independent values; the mean of error / exact lies in 0.97 to 1.10, every single ratio
in 0.75 to 1.35, at least 180 are trusted. The tool takes the larger of two estimates by
design, so single ratios above 1.2 are expected.
"""
import math
import signal

import numpy as np
from scipy.signal import lfilter

from common import Gate
from src.annealing import survival
from src.sampler import errors

rng = np.random.default_rng(20261211)
REFUSE = ValueError


def finite(x):
    if isinstance(x, dict):
        return all(finite(v) for k, v in x.items() if k != "table")
    if isinstance(x, (list, tuple, np.ndarray)):
        return all(finite(v) for v in x)
    if isinstance(x, (bool, type(None), str)):
        return True
    return math.isfinite(x)


class Hang(Exception):
    pass


def _alarm(signum, frame):
    raise Hang()


signal.signal(signal.SIGALRM, _alarm)


def outcome(f, limit=30):
    """("ok", value), ("refused", text) or ("other", text); a call still running after
    ``limit`` seconds is stopped and counted as "other" (a hang)."""
    signal.setitimer(signal.ITIMER_REAL, limit)
    try:
        return "ok", f()
    except REFUSE as e:
        return "refused", str(e)[:60]
    except Hang:
        return "other", f"HANG (still running after {limit} s)"
    except Exception as e:
        return "other", f"{type(e).__name__}: {str(e)[:60]}"
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)


def independent_line(gate, seed=20261222):
    fresh, ratios, trusted = np.random.default_rng(seed), [], 0
    for _ in range(200):
        r = errors.mean_with_error(fresh.normal(size=8192))
        ratios.append(r["error"] * math.sqrt(8192))
        trusted += bool(r["trusted"])
    gate.line("7. independent values", 0.97 <= np.mean(ratios) <= 1.10 and 0.75 <= min(ratios) and max(ratios) <= 1.35 and trusted >= 180,
              f"error / (sigma/sqrt n): mean {np.mean(ratios):.3f}, from {min(ratios):.3f} to {max(ratios):.3f}; trusted {trusted} of 200")


def wilson_line(gate):
    tol = 1e-12                                         # amendment of 22 December
    w_bad = [(k, n) for k, n in ((-1, 5), (6, 5), (0, 0), (1, -3), (2.5, 2)) if outcome(lambda: survival.wilson(k, n))[0] != "refused"]
    w_ok = all((lambda r: -tol <= r[1] <= r[0] + tol and r[0] <= r[2] + tol and r[2] <= 1 + tol)(survival.wilson(k, n))
               for k, n in ((0, 7), (7, 7), (3, 7), (1, 1), (0, 10 ** 6)))
    gate.line("9. wilson", not w_bad and w_ok, f"not refused: {w_bad}; bounds in order (tolerance 1e-12): {w_ok}")
    if w_bad:
        gate.finding("S3", f"wilson does not refuse impossible counts with a ValueError: {w_bad}")


if __name__ == "__main__":
    gate = Gate("G12", "Error and survival tools on degenerate input")
    good = list(rng.normal(size=2048))
    tools = {
        "blocking": lambda s: errors.blocking(s),
        "tau_int": lambda s: errors.tau_int(s),
        "mean_with_error": lambda s: errors.mean_with_error(s),
        "specific_heat": lambda s: errors.specific_heat(s, 1.0, 29),
        "weighted_mean": lambda s: errors.weighted_mean(s, [1.0] * len(s)),
        "weighted_mean (weights)": lambda s: errors.weighted_mean(good, s),
        "combine_runs (means)": lambda s: errors.combine_runs(s[:8], [1.0] * 8),
        "combine_runs (errors)": lambda s: errors.combine_runs(good[:8], [abs(x) for x in s[:8]]),
        "kaplan_meier": lambda s: survival.kaplan_meier(s, [True] * len(s)),
        "quantile_time": lambda s: survival.quantile_time(s, [True] * len(s), resamples=50),
        "survival.mean_with_error": lambda s: survival.mean_with_error(s),
    }
    for bad_name, bad in (("NaN", math.nan), ("+inf", math.inf), ("-inf", -math.inf)):
        series = list(good)
        series[3] = bad
        wrong = []
        for name, tool in tools.items():
            kind, value = outcome(lambda: tool(series))
            if kind != "refused":
                wrong.append(f"{name}: {kind if kind == 'ok' else value}")
        gate.line(f"1. {bad_name} in the input is refused by every tool", not wrong, f"{len(tools) - len(wrong)} of {len(tools)} refuse; not: {wrong}")
        if wrong:
            gate.finding("S2", f"{len(wrong)} tools take {bad_name} without refusing: {wrong}")

    const = [2.0] * 4096
    res = {n: outcome(lambda t=t: t(const)) for n, t in list(tools.items())[:5]}
    ok = all(k == "ok" and finite(v) for k, v in res.values()) and res["mean_with_error"][1]["error"] == 0.0
    gate.line("2. constant series: finite numbers, error 0", ok, {n: k for n, (k, v) in res.items()})

    def trusted_share(make, count=100):
        hits = 0
        for _ in range(count):
            kind, value = outcome(lambda: errors.mean_with_error(make()))
            hits += kind == "ok" and bool(value["trusted"])
        return hits
    n = 8192
    ramp = trusted_share(lambda: np.linspace(0, 5, n) + rng.normal(size=n))
    step = trusted_share(lambda: np.r_[np.zeros(n // 2), 3 * np.ones(n // 2)] + rng.normal(size=n))
    late = trusted_share(lambda: np.r_[np.zeros(7 * n // 8), 3 * np.ones(n // 8)] + rng.normal(size=n))
    gate.line("3. trend or step: never trusted", ramp + step + late == 0,
              f"trusted in {ramp} (ramp), {step} (step at the middle), {late} (step in the last eighth) of 100 series each")
    if ramp + step + late:
        gate.finding("S2", "mean_with_error calls a series with a drift or a step 'trusted': a chain that has not "
                           f"settled can pass with an error bar ({ramp}, {step}, {late} of 100).")

    alt = [(-1.0) ** k for k in range(4096)]
    kind, value = outcome(lambda: errors.mean_with_error(alt))
    gate.line("4. alternating series: finite, error not above naive", kind == "ok" and finite(value) and value["error"] <= value["naive"] * 1.0001,
              f"{kind}: error {value['error'] if kind == 'ok' else value}, naive {value['naive'] if kind == 'ok' else ''}")

    bad5, trusted5 = [], 0
    for length in range(1, 65):
        for _ in range(5):
            s = list(rng.normal(size=length))
            for name in ("blocking", "tau_int", "mean_with_error", "specific_heat"):
                kind, value = outcome(lambda: tools[name](s))
                if kind == "other" or (kind == "ok" and not finite(value)):
                    bad5.append(f"{name} n={length}: {value if kind == 'other' else 'not finite'}")
                if name == "mean_with_error" and kind == "ok" and value["trusted"]:
                    trusted5 += 1
    gate.line("5. series of 1 to 64 values", not bad5 and trusted5 == 0, f"{len(bad5)} bad results (e.g. {bad5[:2]}); trusted {trusted5} times")

    bad6 = []
    for _ in range(100):
        s = list(rng.standard_cauchy(size=4096))
        for name in ("blocking", "tau_int", "mean_with_error"):
            kind, value = outcome(lambda: tools[name](s))
            if kind == "other" or (kind == "ok" and not finite(value)):
                bad6.append(f"{name}: {value if kind == 'other' else 'not finite'}")
    gate.line("6. heavy tails: finite or refused", not bad6, f"{len(bad6)} bad results; e.g. {bad6[:2]}")

    independent_line(gate)

    rho, m = 0.9, 2 ** 17
    exact = math.sqrt((1 + rho) / (1 - rho) / (1 - rho * rho) / m)
    got = []
    for _ in range(50):
        e = rng.normal(size=m)
        e[0] /= math.sqrt(1 - rho * rho)
        x = lfilter([1.0], [1.0, -rho], e)          # x[k] = rho x[k-1] + e[k], stationary start
        got.append(errors.mean_with_error(x)["error"])
    gate.line("8. AR(1), tau_int 9.5", abs(np.mean(got) / exact - 1) < 0.15, f"mean error / exact = {np.mean(got) / exact:.3f} (spread {np.std(got) / exact:.3f})")

    wilson_line(gate)

    notes = []
    v = survival.quantile_time([5.0, 6.0, 7.0], [False] * 3, resamples=50)
    notes.append(("none finished -> inf", v[0] == math.inf))
    v = survival.quantile_time([4.0] * 9, [True] * 9, resamples=50)
    notes.append(("all tied -> 4", v == (4.0, 4.0, 4.0)))
    notes.append(("one run", outcome(lambda: survival.quantile_time([3.0], [True], resamples=20))[0] in ("ok", "refused")))
    notes.append(("unequal lengths refused", outcome(lambda: survival.kaplan_meier([1.0, 2.0, 3.0], [True, False]))[0] == "refused"))
    notes.append(("no runs refused", outcome(lambda: survival.quantile_time([], [], resamples=20))[0] == "refused"))
    notes.append(("negative time refused", outcome(lambda: survival.kaplan_meier([-1.0, 2.0], [True, True]))[0] == "refused"))
    # half the runs unfinished and censored early: median must not be the naive median of finished runs
    t = np.r_[np.full(50, 10.0), np.full(50, 1.0)]
    f = np.r_[np.ones(50, bool), np.zeros(50, bool)]
    notes.append(("early-censored runs kept", survival.quantile_time(t, f, resamples=20)[0] == 10.0))
    gate.line("10. survival tools", all(ok for _, ok in notes), "; ".join(f"{n}: {'ok' if ok else 'WRONG'}" for n, ok in notes))
    for name, ok in notes:
        if not ok:
            gate.finding("S2", f"survival tools: '{name}' fails.")

    kind, value = outcome(lambda: errors.combine_runs([1.0, 2.0, 3.0], [0.1, 0.0, 0.1]))
    gate.line("11. combine_runs with a zero error is refused", kind == "refused", f"{kind}: {value if kind != 'ok' else ''}")

    lines = []
    chi2, dof, p = errors.pooled_chi2([5, 995], [0.0, 1000.0])
    lines.append(("pooled_chi2, 5 counts where 0 expected", p))
    chi2, dof, p = errors.pooled_chi2([5, 5], [0.0, 10.0])
    lines.append(("pooled_chi2, totals equal", p))
    out = errors.grouped_chi2([([0, 500, 495, 5], [0.0, 500.0, 500.0, 0.0])])
    p = out[-1] if isinstance(out, tuple) else out.get("p", out.get("Q"))
    lines.append(("grouped_chi2, 5 counts where 0 expected", p))
    gate.line("12. a count in a cell of zero expectation gives probability 0", all(p == 0 for _, p in lines),
              "; ".join(f"{n}: p = {p:.3g}" for n, p in lines))
    if any(p != 0 for _, p in lines):
        gate.finding("S2", "The chi-square tools pool a cell of zero expectation with its neighbours: a move the exact "
                           "table forbids would not fail the test by itself. To check: whether any exit test relies on it.")
    gate.close()
