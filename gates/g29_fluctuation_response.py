"""G29. Fluctuation equals response (gates/protocols/stage4.md)

Law: beta^2 (<E^2> - <E>^2) = - beta^2 d<E>/d beta (Newman and Barkema Eq. 1.19; Landau and Binder
Eq. 2.14). Cells of 521 and 1,364 tiles; beta = 1, 1.5, 2, 2.5, 3. At each beta and at beta +- 0.05
and +- 0.10: 16 chains of the M5 length. Derivative from the five-point formula
(-E(b+2h) + 8 E(b+h) - 8 E(b-h) + E(b-2h)) / 12h; the three-point value is reported beside it.
- A. z of (fluctuation value at beta) minus (response value), per cell and beta: ten lines.
- B. All ten z^2 summed, as a chi-square with 10 degrees of freedom.

Choices of the runner (22 December 2026, fixed before the run): the compiled plain sampler; all five
temperatures of one point use the reading interval and the length of the pilot at its centre; half of
the chains start from the ideal tiling, half from a random one (M5's sweeps at beta 0). Values per
tile. The fluctuation value is `errors.specific_heat` of each chain (jackknife over 32 blocks,
bias-corrected), combined over chains. A point with fewer than 12 of 16 trusted energy series at any
of its temperatures is not judged. B counts the first run of every line, not the repeats.

  python gates/g29_fluctuation_response.py
"""
from multiprocessing import Pool

from stage4_tools import (Z_LINE, Z_REPEAT, add_to_record, combine, m5_times, mean_of, run_jobs, start_state,
                          z_of)

import numpy as np

from common import P_LINE, Gate
from src.sampler import errors
from src.sampler.fast import FastSampler

CELLS, BETAS, H, CHAINS, SAMPLES = (521, 1364), (1.0, 1.5, 2.0, 2.5, 3.0), 0.05, 16, 10_000


def chain(tiles, centre, step, seed):
    _, every, discard, hot = m5_times(tiles, centre)
    s = FastSampler(start_state(tiles), 0.0, seed=f"G29/{tiles}/{centre}/{step}/{seed}")
    if seed % 2:
        s.run(hot)
    s.set_beta(round(centre + step * H, 10))
    s.run(discard)
    e = np.empty(SAMPLES)
    for k in range(SAMPLES):
        s.run(every)
        e[k] = s.energy
    s.verify()
    return {"E": e}


def measure(pool, points, first, chains):
    """{(tiles, beta): row} from chains first .. first + chains - 1 at each of the five temperatures."""
    jobs = [dict(tiles=n, centre=b, step=k, seed=s) for n, b in points for k in range(-2, 3)
            for s in range(first, first + chains)]
    got = run_jobs(pool, "g29", chain, jobs, cost=lambda j: j["tiles"] * m5_times(j["tiles"], j["centre"])[1])
    rows = {}
    for n, b in points:
        series = {k: [r["E"] for j, r in zip(jobs, got) if (j["tiles"], j["centre"], j["step"]) == (n, b, k)]
                  for k in range(-2, 3)}
        means = {k: mean_of(v, f"{n} tiles, beta {b}, step {k}: energy") for k, v in series.items()}
        heat = [errors.specific_heat(x.tolist(), b, n) for x in series[0]]
        c, ce = combine([v for v, _ in heat], [e for _, e in heat], f"{n} tiles, beta {b}: specific heat")
        f = -b * b / n
        five = {-2: 1 / (12 * H), -1: -8 / (12 * H), 1: 8 / (12 * H), 2: -1 / (12 * H)}
        three = {-1: -1 / (2 * H), 1: 1 / (2 * H)}
        r5, r3 = ((f * sum(w * means[k][0] for k, w in ws.items()),
                   abs(f) * sum((w * means[k][1]) ** 2 for k, w in ws.items()) ** 0.5) for ws in (five, three))
        rows[(n, b)] = {"tiles": n, "beta": b, "chains": chains, "fluctuation": [c, ce], "response": list(r5),
                        "three_point": list(r3), "z": z_of(c, ce, *r5), "z_three_point": z_of(c, ce, *r3),
                        "trusted": min(m[2] for m in means.values())}
    return rows


def text(r):
    return (f"c from fluctuations {r['fluctuation'][0]:.5f} +- {r['fluctuation'][1]:.5f}, from the slope "
            f"{r['response'][0]:.5f} +- {r['response'][1]:.5f} (three-point {r['three_point'][0]:.5f}); "
            f"z {r['z']:.2f}; trusted at least {r['trusted']} of {r['chains']}")


if __name__ == "__main__":
    gate = Gate("G29", "Fluctuation equals response on 521 and 1,364 tiles")
    points = [(n, b) for n in CELLS for b in BETAS]
    with Pool(4) as pool:
        rows = measure(pool, points, 0, CHAINS)
        bad = [p for p in points if abs(rows[p]["z"]) >= Z_LINE]
        again = measure(pool, bad, 1000, 4 * CHAINS) if bad else {}
    for p in points:
        r, limit, extra = rows[p], Z_LINE, ""
        if p in again:
            extra, r, limit = f"first run z {r['z']:.2f}; repeat: ", again[p], Z_REPEAT
        judged = r["trusted"] >= 0.75 * r["chains"]
        gate.line(f"A {p[0]} tiles, beta {p[1]}", judged and abs(r["z"]) < limit,
                  extra + text(r) + ("" if judged else "; NOT JUDGED, too few trusted chains"))
    chi2 = sum(rows[p]["z"] ** 2 for p in points)
    p_all = errors.chi2_probability(chi2, len(points))
    gate.line("B all z^2 together", p_all > P_LINE, f"chi2 {chi2:.1f} on {len(points)}, p {p_all:.3g}")
    gate.close()
    add_to_record("G29", rows=list(rows.values()), repeats=list(again.values()))
