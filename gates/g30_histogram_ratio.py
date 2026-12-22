"""G30. Two temperatures, one density of states (gates/protocols/stage4.md)

Law: P_b1(E) / P_b0(E) = const x exp(-(b1 - b0) E) (Ferrenberg and Swendsen 1988; Newman and Barkema
Sec. 8.1). Cells of 199, 521 and 1,364 tiles. Pairs (1.0, 1.1), (2.0, 2.1), (3.0, 3.1) and, with the
rejection-free sampler, (4.0, 4.2). States spaced by at least 5 tau_E (measured in a pilot of the same
script, reported), 40,000 spaced states per temperature.
- A. Weighted straight-line fit of ln(P_b1(E) / P_b0(E)) against E over the levels with at least 100
  counts in both histograms: slope = -(b1 - b0), z line; fit chi-square at p > 0.001.
- B. The histogram at b0, reweighted to b1, against the counts at b1.
- P (power). Chains made at b1' = b1 + 0.02 while b1 is assumed must fail line A on 1,364 tiles. If they
  do not, state the smallest temperature error the test sees.

Choices of the runner (22 December 2026, fixed before the run):
- Eight chains per temperature, 5,000 states each, half from the ideal tiling and half from a random
  one; M5's sweeps are dropped first. tau_E: the largest over eight pilot chains of 8,000 readings (read
  every sweep; four times more coarsely while the time is above 200 readings) and over both temperatures of a pair.
  The spacing is 5 tau_E rounded up.
- A: the weights are the variances 1/n1 + 1/n0 with the counts the fitted line expects (three
  rounds), not the observed counts, which would pull the slope.
- B: `pooled_chi2` takes its second list as exact, but the reweighted histogram is itself a sample of
  the same size, and the chi-square would come out about twice too large. So B is the exact form of the
  same comparison: given n0 + n1 states in a level, n1 is binomial with odds C exp(-(b1 - b0) E), C
  fitted by maximum likelihood; levels at the two ends are pooled until both expected counts are at
  least 5; degrees of freedom = levels - 1.
- Tried on 1,500 synthetic pairs in each of four shapes before the run: z has scatter 1.00 to 1.03
  and a mean of at most 0.25 (the cut at 100 observed counts, where the two histograms overlap little);
  the p values of A and B are uniform.
- P is made at all four pairs of the 1,364-tile cell; the smallest visible error is 3.29 x the error
  of the slope and is printed for every pair.

  python gates/g30_histogram_ratio.py
"""
import math
from multiprocessing import Pool

from stage4_tools import Z_LINE, Z_REPEAT, add_to_record, m5_times, run_jobs, start_state

import numpy as np
from scipy.optimize import brentq

from common import P_LINE, P_REPEAT, Gate
from src.sampler import errors
from src.sampler.fast import FastSampler
from src.sampler.fast.open import OpenSampler

CELLS, PAIRS = (199, 521, 1364), ((1.0, 1.1), (2.0, 2.1), (3.0, 3.1), (4.0, 4.2))
CHAINS, STATES, WRONG = 8, 5000, 0.02


def ready(tiles, beta, seed, random_start):
    _, _, discard, hot = m5_times(tiles, beta)
    s = (OpenSampler if beta >= 4 else FastSampler)(start_state(tiles), 0.0, seed=seed)
    if random_start:
        s.run(hot)
    s.set_beta(beta)
    s.run(discard)
    return s


def energies(s, every, count):
    out = np.empty(count, dtype=np.int32)
    for k in range(count):
        s.run(every)
        out[k] = s.energy
    s.verify()
    return out


def pilot(tiles, beta, seed):
    every = 1
    while True:
        s = ready(tiles, beta, f"G30/pilot/{tiles}/{beta}/{seed}/{every}", seed % 2 == 1)
        t = errors.tau_int(energies(s, every, 8000).tolist())
        if t["tau_int"] <= 200:
            return {"tau": t["tau_int"] * every, "ok": t["ok"], "every": every}
        every *= 4


def states(tiles, beta, seed, spacing, count):
    s = ready(tiles, beta, f"G30/{tiles}/{beta}/{seed}", seed % 2 == 1)
    return {"E": energies(s, spacing, count)}


def line_fit(h0, h1, db):
    """(slope, its error, chi2, degrees of freedom, levels) of ln(h1 / h0) against E."""
    levels = sorted(e for e in set(h0) & set(h1) if h0[e] >= 100 and h1[e] >= 100)
    x = np.array(levels, float)
    n0, n1 = (np.array([h[e] for e in levels], float) for h in (h0, h1))
    y = np.log(n1 / n0)
    v = 1 / n0 + 1 / n1
    for _ in range(4):
        w = 1 / v
        xm, ym = (w * x).sum() / w.sum(), (w * y).sum() / w.sum()
        sxx = (w * (x - xm) ** 2).sum()
        slope = (w * (x - xm) * (y - ym)).sum() / sxx
        share = 1 / (1 + np.exp(-(ym + slope * (x - xm))))           # expected n1 / (n0 + n1)
        used, v = v, 1 / ((n0 + n1) * share * (1 - share))
    chi2 = float((w * (y - ym - slope * (x - xm)) ** 2).sum())
    return float(slope), float(1 / math.sqrt(sxx)), chi2, len(levels) - 2, len(levels)


def odds_test(h0, h1, db):
    """(chi2, degrees of freedom) of the counts at b1 against the histogram at b0 reweighted to b1."""
    levels = sorted(set(h0) | set(h1))
    x = np.array(levels, float)
    n0, n1 = (np.array([h.get(e, 0) for e in levels], float) for h in (h0, h1))
    total = n0 + n1

    def share(c):
        return 1 / (1 + np.exp(np.clip(db * (x - x.mean()) - c, -700, 700)))

    c = brentq(lambda c: (total * share(c)).sum() - n1.sum(), -100, 100, xtol=1e-12)
    q = share(c)
    rows = [[a, t * s, t * s * (1 - s), t * (1 - s)] for a, t, s in zip(n1, total, q)]
    for end in (0, -1):                                              # pool the ends inwards
        while len(rows) > 2 and min(rows[end][1], rows[end][3]) < 5:
            last = rows.pop(end)
            rows[end] = [a + b for a, b in zip(rows[end], last)]
    return float(sum((a - m) ** 2 / var for a, m, var, _ in rows)), len(rows) - 1


def histogram(runs):
    values, counts = np.unique(np.concatenate([r["E"] for r in runs]), return_counts=True)
    return {int(e): int(c) for e, c in zip(values, counts)}


def compare(h0, h1, b0, b1):
    db = b1 - b0
    slope, error, chi2, dof, levels = line_fit(h0, h1, db)
    chi2_b, dof_b = odds_test(h0, h1, db)
    return {"b0": b0, "b1": b1, "slope": slope, "slope_error": error, "z": (slope + db) / error, "levels": levels,
            "chi2": chi2, "dof": dof, "p_fit": errors.chi2_probability(chi2, dof), "chi2_B": chi2_b,
            "dof_B": dof_b, "p_B": errors.chi2_probability(chi2_b, dof_b), "sees": Z_LINE * error}


def text(r):
    return (f"slope {r['slope']:.5f} +- {r['slope_error']:.5f}, z {r['z']:.2f}; {r['levels']} levels, "
            f"fit chi2 {r['chi2']:.1f} on {r['dof']}, p {r['p_fit']:.3g}")


if __name__ == "__main__":
    gate = Gate("G30", "Two temperatures, one density of states: histogram ratios on 199, 521 and 1,364 tiles")
    keys = [(n, pair) for n in CELLS for pair in PAIRS]
    with Pool(4) as pool:
        jobs = [dict(tiles=n, beta=b, seed=s) for n, pair in keys for b in pair for s in range(CHAINS)]
        spacing, pilots = {}, run_jobs(pool, "g30_pilot", pilot, jobs, cost=lambda j: j["tiles"])
        for n, pair in keys:
            mine = [r for j, r in zip(jobs, pilots) if j["tiles"] == n and j["beta"] in pair]
            tau = max(float(r["tau"]) for r in mine)
            spacing[(n, pair)] = math.ceil(5 * tau)
            print(f"  {n} tiles, beta {pair}: tau_E at most {tau:.1f} sweeps, states every "
                  f"{spacing[(n, pair)]}; window found in {sum(bool(r['ok']) for r in mine)} of {len(mine)}", flush=True)

        def histograms(wanted, first, scale):
            """{(key, beta): histogram} of (key, beta) pairs."""
            jobs = [dict(tiles=k[0], beta=b, seed=s, spacing=spacing[k], count=STATES * scale)
                    for k, b in wanted for s in range(first, first + CHAINS)]
            got = run_jobs(pool, "g30", states, jobs, cost=lambda j: j["tiles"] * j["spacing"])
            return {w: histogram(got[i * CHAINS:(i + 1) * CHAINS]) for i, w in enumerate(wanted)}

        wrong = [((1364, p), round(p[1] + WRONG, 10)) for p in PAIRS]
        hists = histograms([(k, b) for k in keys for b in k[1]] + wrong, 0, 1)
        rows = {k: compare(hists[(k, k[1][0])], hists[(k, k[1][1])], *k[1]) for k in keys}
        bad = [k for k in keys if abs(rows[k]["z"]) >= Z_LINE or min(rows[k]["p_fit"], rows[k]["p_B"]) <= P_LINE]
        more = histograms([(k, b) for k in bad for b in k[1]], 1000, 4) if bad else {}
    again = {k: compare(more[(k, k[1][0])], more[(k, k[1][1])], *k[1]) for k in bad}
    for k in keys:
        r, a, name = rows[k], again.get(k), f"{k[0]} tiles, beta {k[1][0]} and {k[1][1]}"
        ok_a, ok_b = abs(r["z"]) < Z_LINE and r["p_fit"] > P_LINE, r["p_B"] > P_LINE
        detail_a, detail_b = text(r), f"chi2 {r['chi2_B']:.1f} on {r['dof_B']}, p {r['p_B']:.3g}"
        if not ok_a:
            ok_a, detail_a = abs(a["z"]) < Z_REPEAT and a["p_fit"] > P_REPEAT, detail_a + "; repeat: " + text(a)
        if not ok_b:
            ok_b = a["p_B"] > P_REPEAT
            detail_b += f"; repeat: chi2 {a['chi2_B']:.1f} on {a['dof_B']}, p {a['p_B']:.3g}"
        gate.line(f"A {name}", ok_a, detail_a)
        gate.line(f"B {name}", ok_b, detail_b)
    power = []
    for k, b in wrong:
        r = compare(hists[(k, k[1][0])], hists[(k, b)], *k[1])
        power.append(r)
        gate.line(f"P 1364 tiles, made at beta {b}, taken for {k[1][1]}: line A must fail",
                  abs(r["z"]) >= Z_LINE or r["p_fit"] <= P_LINE,
                  text(r) + f"; the smallest error seen at this pair is {r['sees']:.4f}")
    gate.close()
    add_to_record("G30", rows=[dict(tiles=k[0], spacing=spacing[k], **rows[k]) for k in keys],
                  repeats=[dict(tiles=k[0], **again[k]) for k in bad], power=power)
