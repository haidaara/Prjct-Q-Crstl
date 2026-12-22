"""G33. Time reversal in equilibrium (gates/protocols/stage4.md)

Law: with detailed balance <A(0) B(t)> = <B(0) A(t)> for all A, B, and <A(0)^2 A(t)> = <A(0) A(t)^2>
(Newman and Barkema Sec. 2.2.3). 521 tiles, beta 2 and 3; A, B among E, W2, the number of flippable
vertices F and the odd quantity s_b; lags 1, 5, 20 and 100 sweeps; 64 chains of the M5 length; error
from the scatter of the 64 chain values.
- A. Each difference is zero: z lines (2 betas x 6 pairs x 4 lags, and the 4 cubic ones per beta and
  lag); all of them together.
- B. The same for the rejection-free sampler with time-weighted averages, beta 3.
- P (power). During a linear cooling from beta 1 to 3 over 400 sweeps the E, W2 line at lag 20 must
  fail. If it does not, the test has no teeth here: say so.

Choices of the runner (22 December 2026, fixed before the run):
- One reading per sweep over the M5 length in sweeps; the chain mean is taken off each quantity first.
  s_b belongs to the shortest reciprocal vector (1, 0) of the torus. Half of the chains start from the
  ideal tiling, half from a random one.
- B: `OpenSampler` read at equal steps of the attempt clock, so every state enters with the time it
  was held; this is the time-weighted average.
- p of one difference: Student's t with 63 degrees of freedom. One line per sampler and beta: the
  smallest p of its 40 differences, times 40, above 0.001; else one repeat with 256 fresh chains, only
  the failing differences, p > 0.01 each. (Forty separate lines at 0.001 would fail by chance in one
  run out of nine over the three sets.)
- "All together": the 40 differences come from the same chains and are correlated, so their z^2 do not
  add up to a chi-square with 40 degrees of freedom. The joint line is Hotelling's T^2 with the
  covariance measured over the chains (F with 40 and 24 degrees of freedom), p > 0.001; the plain sum
  of z^2 is printed for the reader.
- P: 64 values, each from 50 coolings (beta raised every sweep), each cooling from an equilibrium
  state at beta 1 (150 sweeps between them); fixed centres (the means over that chain's coolings).

Amendment (gates thread, 22 December 2026, 18:30 UTC, before any production; stage4.md): the joint
line is one T^2 per beta and lag (its ten differences, 64 chains, F with 10 and 54 degrees of freedom),
p > 0.001 each, repeat p > 0.01; the single T^2 of dimension 40 is a record.

  python gates/g33_time_reversal.py
"""
from itertools import combinations
from multiprocessing import Pool

from stage4_tools import add_to_record, m5_times, run_jobs, start_state

import numpy as np
from scipy.stats import f as f_law, t as t_law

from common import P_LINE, P_REPEAT, Gate
from scripts.m6.common import torus
from src.sampler.fast import FastSampler
from src.sampler.fast.open import OpenSampler

TILES, CHAINS, LAGS = 521, 64, (1, 5, 20, 100)
NAMES = ("E", "W2", "F", "s_b")
PAIRS = list(combinations(range(4), 2))
LABELS = ([f"<{NAMES[a]} {NAMES[b]}> lag {L}" for a, b in PAIRS for L in LAGS]
          + [f"<{n}^2 {n}> lag {L}" for n in NAMES for L in LAGS])


class Reader:
    """E, W2, F and s_b of a compiled sampler."""

    def __init__(self):
        self.columns = FastSampler(start_state(TILES), 1.0)._columns
        self.torus = torus(TILES)

    def __call__(self, s):
        h = s.coord @ self.columns
        x = h.mean(axis=0)
        h = h - x
        f = s.flippable() if isinstance(s, FastSampler) else int(s._count.sum())
        return s.energy, float((h * h).sum() / s.n), f, float(self.torus.odd(x, (1, 0)))


def differences(x):
    """The 40 differences of one chain; ``x`` (readings x 4) with the centres taken off."""
    out = [(x[:-L, a] * x[L:, b] - x[:-L, b] * x[L:, a]).mean() for a, b in PAIRS for L in LAGS]
    return np.array(out + [(x[:-L, a] ** 2 * x[L:, a] - x[:-L, a] * x[L:, a] ** 2).mean()
                           for a in range(4) for L in LAGS])


def chain(kind, beta, seed):
    _, every, discard, hot = m5_times(TILES, beta)
    s = (FastSampler if kind == "plain" else OpenSampler)(start_state(TILES), 0.0, seed=f"G33/{kind}/{beta}/{seed}")
    if seed % 2:
        s.run(hot)
    s.set_beta(beta)
    s.run(discard)
    read, n = Reader(), 10_000 * every
    x = np.empty((n, 4))
    for k in range(n):
        s.run(1)
        x[k] = read(s)
    s.verify()
    return {"d": differences(x - x.mean(axis=0))}


def cooling(seed, coolings=50, sweeps=400):
    s = FastSampler(start_state(TILES), 1.0, seed=f"G33/cooling/{seed}")
    s.run(2000)
    read, x = Reader(), np.empty((coolings, sweeps + 1, 4))
    for c in range(coolings):
        s.set_beta(1.0)
        s.run(150)
        x[c, 0] = read(s)
        for k in range(sweeps):
            s.set_beta(1.0 + 2.0 * (k + 1) / sweeps)
            s.run(1)
            x[c, k + 1] = read(s)
    x -= x.mean(axis=(0, 1))
    return {"d": np.mean([differences(y) for y in x], axis=0)}


def judge(d):
    """z, p of every column, and the joint p of the rows ``d`` (chains x differences)."""
    n, k = d.shape
    z = d.mean(axis=0) / (d.std(axis=0, ddof=1) / np.sqrt(n))
    p = 2 * t_law.sf(abs(z), n - 1)
    unit = d / d.std(axis=0, ddof=1)
    m = unit.mean(axis=0)
    t2 = n * m @ np.linalg.solve(np.cov(unit.T), m)
    return z, p, float(t2), float(f_law.sf(t2 * (n - k) / (k * (n - 1)), k, n - k))


def by_lag(d):
    """{lag: joint p of its ten differences}."""
    return {L: judge(d[:, [j for j, name in enumerate(LABELS) if name.endswith(f"lag {L}")]])[3] for L in LAGS}


if __name__ == "__main__":
    gate = Gate("G33", "Time reversal in equilibrium on 521 tiles")
    sets = [("A", "plain", 2.0), ("A", "plain", 3.0), ("B", "rejection-free", 3.0)]
    rows = []
    with Pool(4) as pool:
        jobs = [dict(kind=k, beta=b, seed=s) for _, k, b in sets for s in range(CHAINS)]
        got = run_jobs(pool, "g33", chain, jobs)
        for i, (line, kind, beta) in enumerate(sets):
            d = np.array([r["d"] for r in got[i * CHAINS:(i + 1) * CHAINS]])
            z, p, t2, joint = judge(d)
            lags = by_lag(d)
            worst = int(p.argmin())
            detail = f"smallest p {p[worst]:.3g} at {LABELS[worst]} (z {z[worst]:.2f})"
            bad = [j for j in range(len(p)) if p[j] * len(p) <= P_LINE]
            row = {"line": line, "kind": kind, "beta": beta, "z": dict(zip(LABELS, z.tolist())), "T2": t2, "p_joint": joint, "p_lag": lags}
            if bad or min(lags.values()) <= P_LINE:
                more = run_jobs(pool, "g33", chain, [dict(kind=kind, beta=beta, seed=s) for s in range(1000, 1000 + 4 * CHAINS)])
                d = np.array([r["d"] for r in more])
                z2, p2, _, joint2 = judge(d)
                lags2 = by_lag(d)
                row["repeat"] = {"z": dict(zip(LABELS, z2.tolist())), "p_joint": joint2, "p_lag": lags2}
                detail += "; repeat: " + ", ".join(f"{LABELS[j]} z {z2[j]:.2f} p {p2[j]:.3g}" for j in bad)
            gate.line(f"{line} {kind}, beta {beta}: 40 differences are zero",
                      not bad or all(p2[j] > P_REPEAT for j in bad), detail)
            for L in LAGS:
                gate.line(f"{line} {kind}, beta {beta}: the ten differences at lag {L} together",
                          lags[L] > P_LINE or lags2[L] > P_REPEAT,
                          f"Hotelling p {lags[L]:.3g}" + (f"; repeat p {lags2[L]:.3g}" if lags[L] <= P_LINE else ""))
            print(f"  record: all 40 together T^2 {t2:.1f}, p {joint:.3g}; plain sum of z^2 {float((z ** 2).sum()):.1f}", flush=True)
            rows.append(row)
        z, p, _, _ = judge(np.array([r["d"] for r in run_jobs(pool, "g33", cooling, [dict(seed=s) for s in range(CHAINS)])]))
    j = LABELS.index("<E W2> lag 20")
    gate.line("P during a cooling the E, W2 difference at lag 20 is seen", p[j] <= P_LINE, f"z {z[j]:.1f}, p {p[j]:.3g}")
    gate.close()
    add_to_record("G33", rows=rows, power=dict(zip(LABELS, z.tolist())))
