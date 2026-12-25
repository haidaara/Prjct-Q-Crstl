"""G29. Fluctuation equals response (gates/protocols/stage4.md)

Law: beta^2 (<E^2> - <E>^2) = - beta^2 d<E>/d beta (Newman and Barkema Eqs. 1.18-1.19;
Landau and Binder, 5th ed., Eqs. 2.16-2.17). Cells of 521 and 1,364 tiles; beta = 1, 1.5, 2, 2.5, 3.
At each beta and at beta +- 0.05 and +- 0.10: 16 chains of the M5 length. Derivative from the five-point formula
(-E(b+2h) + 8 E(b+h) - 8 E(b-h) + E(b-2h)) / 12h; the three-point value is reported beside it.
- A. z of (fluctuation value at beta) minus (response value), per cell and beta: ten lines.
- B. All ten z^2 summed, as a chi-square with 10 degrees of freedom.

Choices of the runner (22 December 2026, fixed before the run): the compiled plain sampler; all five
temperatures of one point use the reading interval and the length of the pilot at its centre; half of
the chains start from the ideal tiling, half from a random one (M5's sweeps at beta 0). Values per
tile. The fluctuation value is `errors.specific_heat` of each chain (jackknife over 32 blocks,
bias-corrected), combined over chains. A point with fewer than 12 of 16 trusted energy series at any
of its temperatures is not judged. B counts the first run of every line, not the repeats.

Amendment (gates thread, 23 December 2026, 11:40 UTC, before the run; stage4.md): A is judged by Student's law
with Welch's degrees of freedom; B by resampled chains with the chi-square p beside it, and a rejection of
B repeats all ten points together; frozen, rare or short groups and specific heats on fewer than 4,000
energy times are UNJUDGED (chains are lengthened where M5's pilot asks for it).

  python gates/g29_fluctuation_response.py
"""
from multiprocessing import Pool

from stage4_tools import (Sum, add_to_record, heat_of, m5_times, mean_of, readings, rejected, run_jobs, start_state, sum_test,
                          verdict)

import numpy as np

from common import Gate
from src.sampler import errors
from src.sampler.fast import FastSampler

CELLS, BETAS, H, CHAINS = (521, 1364), (1.0, 1.5, 2.0, 2.5, 3.0), 0.05, 16


def chain(tiles, centre, step, seed, samples):
    _, every, discard, hot = m5_times(tiles, centre)
    s = FastSampler(start_state(tiles), 0.0, seed=f"G29/{tiles}/{centre}/{step}/{seed}")
    if seed % 2:
        s.run(hot)
    s.set_beta(round(centre + step * H, 10))
    s.run(discard)
    e = np.empty(samples)
    for k in range(samples):
        s.run(every)
        e[k] = s.energy
    s.verify()
    return {"E": e}


def measure(pool, points, first, chains):
    """{(tiles, beta): row} from chains first .. first + chains - 1 at each of the five temperatures."""
    jobs = [dict(tiles=n, centre=b, step=k, seed=s, samples=readings(n, b)) for n, b in points for k in range(-2, 3)
            for s in range(first, first + chains)]
    got = run_jobs(pool, "g29", chain, jobs, cost=lambda j: j["tiles"] * m5_times(j["tiles"], j["centre"])[1])
    rows = {}
    for n, b in points:
        slow, every, _, _ = m5_times(n, b)
        series = {k: [r["E"] for j, r in zip(jobs, got) if (j["tiles"], j["centre"], j["step"]) == (n, b, k)]
                  for k in range(-2, 3)}
        means = {k: mean_of(v, f"{n} tiles, beta {b}, step {k}: energy", slow / every) for k, v in series.items()}
        heat = heat_of(series[0], b, n, f"{n} tiles, beta {b}: specific heat", slow / every)
        f = -b * b / n
        five = {-2: 1 / (12 * H), -1: -8 / (12 * H), 1: 8 / (12 * H), 2: -1 / (12 * H)}
        three = {-1: -1 / (2 * H), 1: 1 / (2 * H)}
        r5, r3 = (Sum([(f * w, means[k]) for k, w in ws.items()]) for ws in (five, three))
        rows[(n, b)] = {"chains": chains, "heat": heat, "r5": r5, "r3": r3, "difference": Sum([(1, heat)] + [(-w, m) for w, m in r5.terms]),
                        "trusted": min(m.trusted for m in means.values())}
    return rows


def text(r):
    return (f"c from fluctuations {r['heat'].value:.5f} +- {r['heat'].error:.5f}, from the slope "
            f"{r['r5'].value:.5f} +- {r['r5'].error:.5f} (three-point {r['r3'].value:.5f}); {r['difference']}")


def why(r):
    return r["difference"].why or ("" if r["trusted"] >= 0.75 * r["chains"] else "too few trusted chains")


def together(rows):
    chi2, p = sum_test([r["difference"] for r in rows.values()], "G29 B")
    return p, f"chi2 {chi2:.1f} on {len(rows)}, p {p:.3g} (resampled chains; chi-square law {errors.chi2_probability(chi2, len(rows)):.3g})"


def record(rows):
    return [{"tiles": n, "beta": b, "chains": r["chains"], "fluctuation": r["heat"][:2], "response": [r["r5"].value, r["r5"].error],
             "three_point": [r["r3"].value, r["r3"].error], "z": r["difference"].z, "p": r["difference"].p, "trusted": r["trusted"]}
            for (n, b), r in rows.items()]


if __name__ == "__main__":
    gate = Gate("G29", "Fluctuation equals response on 521 and 1,364 tiles")
    points = [(n, b) for n in CELLS for b in BETAS]
    with Pool(4) as pool:
        rows = measure(pool, points, 0, CHAINS)
        whole, whole_text = together(rows)
        bad = points if whole <= 1e-3 else [p for p in points if rejected(rows[p]["difference"].p, why(rows[p]))]
        again = measure(pool, bad, 1000, 4 * CHAINS) if bad else {}
    for p in points:
        r, a = rows[p], again.get(p)
        verdict(gate, f"A {p[0]} tiles, beta {p[1]}", r["difference"].p, text(r), why(r), a and (a["difference"].p, text(a), why(a)))
    verdict(gate, "B all z^2 together", whole, whole_text, "a point is unjudged" if any(why(r) for r in rows.values()) else "",
            (*together(again), "a point is unjudged" if any(why(r) for r in again.values()) else "") if len(again) == len(points) else None)
    gate.close()
    add_to_record("G29", rows=record(rows), repeats=record(again))
