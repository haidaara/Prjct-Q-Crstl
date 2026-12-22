"""G24, line G. Synthetic series with a small slow part: from which length on is "trusted" right?

Protocol (gates/protocols/stage3.md, line G, added 22 December 2026 after ChatGPT's blind check C4):
sum of two independent AR(1) series: (i) 95% of the variance with tau 3 and 5% with tau 100;
(ii) 98% with tau 3 and 2% with tau 300. Lengths 8, 16, 40, 80, 160, 400 and 800 times the slow
tau; 4,000 series each. Lines B and C of G24 on the trusted series only. The short lengths are
EXPECTED to fail; the result is L*, the smallest length in slow times from which B and C pass for
both mixtures. G24 passes line G if L* exists (at most 800) and line H is clean.

Choices of the runner where the text leaves one open (22 December 2026, fixed before the run):
- tau is the decay time: rho(t) = exp(-t / tau) for each part. The series start in equilibrium,
  and the true mean is zero.
- A failed length is repeated with 16,000 fresh series (p > 0.01). The repeats go from the
  longest failed length down and stop at the first one that fails again: a shorter length cannot
  change L* then. Lengths below it keep their first result.
- Fewer than 50 trusted series: "not judged", which does not count as a pass.
- For the reader each row also gives median(reported error) / true error, with the true error of
  the mean from the closed sum over rho, and the share of trusted series.
- L* is also given in integrated times (gates thread, 22 December 2026, before the run), in the
  convention of errors.tau_int (1/2 + sum of rho): of the slow part alone, which is what line H
  can compare with, and of the whole mixture, which is what a chain reports.

  python gates/g24_slow_part.py
"""
import json
import math
import os
from multiprocessing import Pool

os.environ["OMP_NUM_THREADS"] = os.environ["OPENBLAS_NUM_THREADS"] = "1"      # one thread per worker

import numpy as np
from scipy.signal import lfilter
from scipy.stats import binom, chi2

from common import P_LINE, P_REPEAT, RECORDS, Gate
from src.sampler import errors

MIXTURES = {"5% at tau 100": ((0.95, 3.0), (0.05, 100.0)), "2% at tau 300": ((0.98, 3.0), (0.02, 300.0))}
LENGTHS = (8, 16, 40, 80, 160, 400, 800)
SERIES, CHUNK = 4000, 50


def series(parts, n, rng):
    total = np.zeros(n)
    for variance, tau in parts:
        a = math.exp(-1.0 / tau)
        noise = rng.standard_normal(n) * math.sqrt(1 - a * a)
        noise[0] = rng.standard_normal()              # the first value from the stationary law
        total += math.sqrt(variance) * lfilter([1.0], [1.0, -a], noise)
    return total


def true_error(parts, n):
    """Standard error of the mean of n values: (1/n)(1 + 2 sum over t of (1 - t/n) rho(t))."""
    t = np.arange(1, n)
    return math.sqrt(sum(v * (1 + 2 * ((1 - t / n) * np.exp(-t / tau)).sum()) for v, tau in parts) / n)


def integrated(tau):
    """1/2 + sum over t >= 1 of exp(-t / tau)."""
    return 0.5 / math.tanh(0.5 / tau)


def in_integrated_times(name, length):
    """A length in slow decay times, in integrated times of the slow part and of the whole series."""
    n = length * slow_time(name)
    return {"slow part": n / integrated(slow_time(name)),
            "whole": n / sum(v * integrated(tau) for v, tau in MIXTURES[name])}


def slow_time(name):
    return max(tau for _, tau in MIXTURES[name])


def task(job):
    name, length, tag, first = job
    n = int(length * slow_time(name))
    out = []
    for k in range(first, first + CHUNK):
        rng = np.random.default_rng([ord(c) for c in f"{tag}/{name}/{length}/{k}"])
        r = errors.mean_with_error(series(MIXTURES[name], n, rng).tolist())
        out.append((r["mean"], r["error"], bool(r["trusted"])))
    return (name, length), out


def judge(name, length, rows):
    good = np.array([(m, e) for m, e, ok in rows if ok], float).reshape(-1, 2)
    n = len(good)
    out = {"mixture": name, "length": length, "values": int(length * slow_time(name)), "series": len(rows), "trusted": n}
    if n < 50:
        return out
    pull = good[:, 0] / good[:, 1]
    in1, in2 = int((abs(pull) < 1).sum()), int((abs(pull) < 2).sum())
    out.update(pull_width=float(math.sqrt((pull ** 2).mean())), share1=in1 / n, share2=in2 / n,
               p_B=float(chi2.sf(float((pull ** 2).sum()), n)),
               p_C=min(float(binom.cdf(in1, n, 0.683)), float(binom.cdf(in2, n, 0.954))),
               error_over_true=float(np.median(good[:, 1]) / true_error(MIXTURES[name], out["values"])))
    return out


def passes(r, limit):
    return "p_B" in r and r["p_B"] > limit and r["p_C"] > limit


def show(r):
    head = f"{r['mixture']}, {r['length']:3d} slow times: trusted {r['trusted']}/{r['series']}"
    if "p_B" not in r:
        return head + "; not judged"
    return (f"{head}; reported / true error {r['error_over_true']:.3f}; pull width {r['pull_width']:.3f} (p {r['p_B']:.3g}); "
            f"|pull|<1 {r['share1']:.3f}, <2 {r['share2']:.3f} (p {r['p_C']:.3g})")


def measure(pool, wanted, tag, count):
    jobs = [(m, L, tag, k) for m, L in wanted for k in range(0, count, CHUNK)]
    got = {}
    for key, out in pool.imap_unordered(task, sorted(jobs, key=lambda j: -j[1] * slow_time(j[0])), chunksize=1):
        got.setdefault(key, []).extend(out)
    return {key: judge(*key, rows) for key, rows in got.items()}


if __name__ == "__main__":
    gate = Gate("G24G", "Synthetic series with a small slow part: from which length on is 'trusted' right?")
    table, shortest = [], {}
    with Pool(4) as pool:
        first = measure(pool, [(m, L) for m in MIXTURES for L in LENGTHS], "G24G", SERIES)
        for m in MIXTURES:
            shortest[m] = LENGTHS[0]
            for i in range(len(LENGTHS) - 1, -1, -1):
                r = first[(m, LENGTHS[i])]
                if passes(r, P_LINE):
                    continue
                again = measure(pool, [(m, LENGTHS[i])], "G24G/repeat", 4 * SERIES)[(m, LENGTHS[i])]
                r["repeat"] = again
                if not passes(again, P_REPEAT):
                    shortest[m] = LENGTHS[i + 1] if i + 1 < len(LENGTHS) else None
                    break
    for r in first.values():
        table.append(r)
    for m in MIXTURES:
        for L in LENGTHS:
            r = first[(m, L)]
            print(show(r) + (f"\n        REPEAT {show(r['repeat'])}" if "repeat" in r else ""), flush=True)
    star = None if None in shortest.values() else max(shortest.values())
    gate.line("G a length L* (at most 800 slow times) from which trusted error bars cover the truth", star is not None,
              f"L* = {star}; per mixture {shortest}")
    units = {m: in_integrated_times(m, star) for m in MIXTURES} if star else None
    print("L* in integrated times:", units, flush=True)
    if star is None:
        gate.finding("S1", "G24 G: no length up to 800 slow times is safe (for the gates thread to weigh)")
    gate.close()
    rec = json.loads((RECORDS / "G24G.json").read_text())
    rec.update(L_star=star, L_star_integrated=units, per_mixture=shortest, table=table)
    (RECORDS / "G24G.json").write_text(json.dumps(rec, indent=1))
