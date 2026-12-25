"""G29P. Fluctuation equals response at M5's temperatures on three cells (gates/protocols/plan-gaps.md).

As G29 (its functions, its lines): beta^2 (<E^2> - <E>^2) against - beta^2 d<E>/d beta from the five-point formula at beta, beta +- 0.05, +- 0.10; 16 chains
at each of the five temperatures, half from the ideal tiling and half from a random one. Cells of 76, 199 and 521 tiles; every temperature of M5's scan with a
neighbour on each side: 0.25 to 2.5 in steps of 0.25, 3 and 3.5 (twelve; beta 0 and 4 are the ends of the scan).
A. One z line per cell and temperature, Student's law with Welch's degrees of freedom, p > 0.001 (one repeat, 64 fresh chains, p > 0.01).
B. The sum of z^2 over one cell by resampled chains, p > 0.001, the chi-square law beside it.
Not judged, and counted: a point whose chains are flagged (frozen, rare, short, no window) or with fewer than 12 of 16 trusted series, as in G29.

Data: the chains of 521 tiles at beta 1, 1.5, 2, 2.5 and 3 are G29's own from its store; all others are new, with G29's seed names
(G29/<cell>/<beta>/<step>/<chain>), which no earlier run used at these cells and temperatures.

Run:  python gates/g29p_thirteen_temperatures.py [WORKERS]        resumable (data/gates/g29)
"""
import sys
from multiprocessing import Pool

import g29_fluctuation_response as G
from stage4_tools import add_to_record, rejected, sum_test, verdict

from common import Gate
from scripts.m5.targets import BETAS
from src.sampler import errors

CELLS = (76, 199, 521)
INNER = [b for b in BETAS if min(BETAS) < b < max(BETAS)]


def together(rows, n):
    mine = {p: r for p, r in rows.items() if p[0] == n}
    chi2, p = sum_test([r["difference"] for r in mine.values()], f"G29P B {n}")
    return p, f"chi2 {chi2:.1f} on {len(mine)}, p {p:.3g} (resampled chains; chi-square law {errors.chi2_probability(chi2, len(mine)):.3g})"


def main(workers):
    gate = Gate("G29P", "Fluctuation equals response on 76, 199 and 521 tiles at M5's temperatures")
    points = [(n, b) for n in CELLS for b in INNER]
    with Pool(workers) as pool:
        rows = G.measure(pool, points, 0, G.CHAINS)
        judged = {n: {p: r for p, r in rows.items() if p[0] == n and not G.why(r)} for n in CELLS}
        sums = {n: together(judged[n], n) if judged[n] else (float("nan"), "no judged point") for n in CELLS}
        whole = {n for n in CELLS if sums[n][0] <= 1e-3}
        bad = [p for p in points if p[0] in whole or rejected(rows[p]["difference"].p, G.why(rows[p]))]
        again = G.measure(pool, bad, 1000, 4 * G.CHAINS) if bad else {}
    for p in points:
        r, a = rows[p], again.get(p)
        verdict(gate, f"A {p[0]} tiles, beta {p[1]}", r["difference"].p, G.text(r), G.why(r), a and (a["difference"].p, G.text(a), G.why(a)))
    for n in CELLS:
        verdict(gate, f"B {n} tiles, the z^2 of {len(judged[n])} judged temperatures of {len(INNER)}", *sums[n], "" if judged[n] else "no judged point",
                (*together(again, n), "") if n in whole else None)
    gate.close()
    add_to_record("G29P", rows=G.record(rows), repeats=G.record(again))


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 4)
