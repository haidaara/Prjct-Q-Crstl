"""Record, asked by the gates thread on 24 December 2026: does the p from resampled chains (`stage4_tools.fit_test`) lean low?

It draws whole chains, with replacement, from the centred chain means of each group. A mean of r draws has only (r - 1) / r
of the variance of a real group mean, while the error of a drawn group is the larger of the draws' scatter error and the
group's fixed internal error. Where the internal error is the larger one the drawn chi-square is up to 1 / r too small.
Measured here on correct data: groups of normal chain means, internal error = the true error with a relative scatter of 3%,
in the shapes of the gates that use it (F1b A, G35 A, G34 B, G37 C; G29 B draws chains in the same way).
G31 B has its own resampling, with scatter errors only: there the drawn error shrinks with the drawn mean, and the fault
cannot occur. Printed: how often p (resampled; chi-square law) falls below 0.05 and below 0.01.

  python gates/diagnostics/resampled_p.py > gates/records/resampled_p.txt        about a minute
"""
import sys
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import stage4_tools as t
from stage4_tools import combine, fit_test

import numpy as np

SHAPES = {"F1b A: 18 starts of 16 chains, one mean": ([[1.0]] * 18, [16] * 18),
          "G35 A: 5 samplers of 16 chains and 3 of 8, one mean": ([[1.0]] * 8, [16] * 5 + [8] * 3),
          "G35 A: 4 samplers of 16 chains, one mean": ([[1.0]] * 4, [16] * 4),
          "G34 B: 5 cells of 16 chains, a line": ([[1, 1 / n] for n in (76, 199, 521, 1364, 3571)], [16] * 5),
          "G37 C: 3 cells of 8 chains, a line": ([[1, 1 / n] for n in (521, 1364, 3571)], [8] * 3)}
SETS, DRAWS = 400, 2000
plain = t.redraw


def job(args):
    shape, block = args
    design, sizes = SHAPES[shape]
    rng = np.random.default_rng([block, *shape.encode()])
    t.redraw = lambda m, r: plain(m, r, DRAWS)
    out = []
    for k in range(SETS):
        groups = [combine(rng.normal(size=n), [abs(rng.normal(1, 0.03 * np.sqrt(n)))] * n, trusted=n) for n in sizes]
        f = fit_test(design, groups, f"{block}/{k}/{shape}"[:16])
        out.append((f["p"], f["p_chi2"], np.mean([g.internal > g.error * (1 - 1e-12) for g in groups])))
    return out


if __name__ == "__main__":
    with Pool(4) as pool:
        for shape in SHAPES:
            p = np.array(sum(pool.map(job, [(shape, b) for b in range(8)]), []))
            print(f"{shape}: {len(p)} sets, internal error the larger one in {p[:, 2].mean():.2f} of the groups; resampled p below 0.05 in {(p[:, 0] < 0.05).mean():.3f}, "
                  f"below 0.01 in {(p[:, 0] < 0.01).mean():.4f}, mean {p[:, 0].mean():.3f}; chi-square law {(p[:, 1] < 0.05).mean():.3f}, "
                  f"{(p[:, 1] < 0.01).mean():.4f}, mean {p[:, 1].mean():.3f}", flush=True)
