"""After G34P: does the difference between the six shortest waves fall with the size of the cell? Reported, not a line; it changes no line of G34P.

Line D of G34P failed on 521 tiles (p 5e-05, and 5e-05 again with 64 chains): q^2 times the power of the six shortest waves is not one constant, about 0.4% is left when the errors are taken off.
On 1,364 and 3,571 tiles it passed, but with errors of 0.4% themselves: the pattern of 521 tiles, had it stayed as it is, would have been refused there with a chance of 0.2 and 0.3 only.
The class of the failure (S3 if the spread falls with the size, S1 if not) needs more than that. Smaller cells are cheap and show a law of the size better: here 76 and 199 tiles with 64 chains each.

Written before the run (26 December 2026, 03:02 UTC). Expected: the spread falls as 1 / N. Two causes give that law, and they differ in sign from cell to cell:
- "strain": the cell has a phason strain of tau^(-2k) (-1)^(k+1) (Jeong and Steinhardt 1993, their Eq. 6); if the stiffness feels it linearly, the pattern changes sign from each cell to the next;
- "short waves": the first correction in q^2, the same sign on all cells.
Against them stands "stays": the same pattern on every cell. What was known: seen after G34P, the pattern of 521 tiles fits the other two with amplitudes -0.51(0.32) and +0.77(0.29), where
"strain" expects -0.38 and +0.15, "short waves" +0.38 and +0.15, "stays" 1 and 1.

Fit: on every cell the six values have a mean of their own; the pattern a_w (sum zero, five numbers) times f(N) is common; f = 1, 521 / N, or 521 / N with the alternating sign. chi-square of the 30
values with 10 parameters, on all five cells and without the 76 tiles, whose waves are the shortest. The waves are matched by q^2 N, which must agree from cell to cell.

Run:  python gates/diagnostics/g34p_small_cells.py [WORKERS]        gates/records/logs/plan/G34P_small_cells.log
"""
import math
import sys
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np  # noqa: E402

import g34p_infinite_temperature as G  # noqa: E402
from src.sampler import errors  # noqa: E402
from stage4_tools import fit_test, fit_text, m5_times, mean_of, run_jobs  # noqa: E402

CELLS = (76, 199, 521, 1364, 3571)
SEEDS = {76: range(1000, 1064), 199: range(1000, 1064), 521: range(1000, 1064), 1364: range(16), 3571: range(16)}      # from 521 tiles on: the stored chains of G34P


def pattern(rows, cells, kind):
    """chi-square of a common pattern times f(N); the parameters and their errors."""
    a, y, e = [], [], []
    for n in cells:
        f = {"stays": 1.0, "short waves": 521 / n, "strain": 521 / n * (-1) ** round(math.log(n / 521) / (2 * math.log((1 + 5 ** 0.5) / 2)))}[kind]
        for w in range(6):
            a.append([float(n == m) for m in cells] + [f * (v == w) - f * (w == 5) for v in range(5)])
            y.append(rows[n][w].value)
            e.append(rows[n][w].error)
    a, y, e = np.array(a), np.array(y), np.array(e)
    cov = np.linalg.inv((a.T / e ** 2) @ a)
    par = cov @ (a.T / e ** 2) @ y
    chi2 = float((((y - a @ par) / e) ** 2).sum())
    return chi2, len(y) - a.shape[1], par[len(cells):], np.sqrt(np.diag(cov))[len(cells):]


if __name__ == "__main__":
    with Pool(int(sys.argv[1]) if len(sys.argv) > 1 else 2) as pool:
        rows, scaled = {}, {}
        for n in CELLS:
            m5, every, _, _ = m5_times(n, 0.0)
            start = math.ceil(5 * (m5 / every) * every)                         # as in G34P, whose chains drop M5's 2,000 sweeps at least
            jobs = [dict(tiles=n, seed=s, samples=10_000, part="modes", drop=start) for s in SEEDS[n]]
            runs = run_jobs(pool, "g34p", G.chain, jobs)
            q2, area = runs[0]["q2"], float(runs[0]["area"])
            scaled[n] = q2 * n
            rows[n] = [mean_of([r["T"][:, i, :2].sum(axis=1) * q2[i] / (2 * area) for r in runs], f"{n}: wave {i + 1}", 4.0) for i in range(6)]
            f = fit_test([[1]] * 6, rows[n], f"small {n}")
            one, v = f["parameters"][0].value, np.array([w.value for w in rows[n]])
            left = float(((v - one) ** 2).mean() - np.mean([w.error ** 2 for w in rows[n]]))
            print(f"{n} tiles, {len(jobs)} chains: one constant {one:.5f}, K {1 / one:.4f}, {fit_text(f)}; left of the spread {100 * math.sqrt(max(0, left)) / one:.2f}%, errors {100 * np.sqrt(np.mean([w.error ** 2 for w in rows[n]])) / one:.2f}%")
            print("    q^2 N, value over the constant in percent (error): " + ", ".join(f"{s:.1f}: {100 * (w.value / one - 1):+.2f}({100 * w.error / one:.2f})" for s, w in zip(scaled[n], rows[n])), flush=True)
    for cells in (CELLS, CELLS[1:]):
        same = max(float(abs(scaled[n] / scaled[521] - 1).max()) for n in cells)
        print(f"cells {cells}: the waves' q^2 N agree to {100 * same:.1f}%")
        for kind in ("stays", "short waves", "strain"):
            chi2, dof, par, err = pattern(rows, cells, kind)
            print(f"    {kind}: chi2 {chi2:.1f} on {dof}, p {errors.chi2_probability(chi2, dof):.3g}; pattern on 521 tiles in percent " + ", ".join(f"{75 * p:+.2f}({75 * s:.2f})" for p, s in zip(par, err)))
