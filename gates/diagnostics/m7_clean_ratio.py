"""Record for the gates thread (23 December 2026): the clean cell's wall over bulk ratio by start and by half.

From the stored window means of the long runs (gates/requote_m7.py, 32 chains of 96,000 kept sweeps). In the
clean cell the "wall" zone is a set of edges without any obstacle, so by symmetry the ratio cannot
depend on beta. Per chain: wall density over bulk density, as M7's part 4 forms it; error = scatter
of the chains. z compares the two groups or halves; for halves of the same chains the error is that
of the paired difference.

  python gates/diagnostics/m7_clean_ratio.py
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np

import requote_m7 as R


def mean(v):
    return v.mean(), v.std(ddof=1) / math.sqrt(len(v))


def show(v):
    return "{:.5f}({:.5f})".format(*mean(v))


if __name__ == "__main__":
    edges = np.array(R.C.layout("clean").edges_by_zone)
    hot = np.array([start == "hot" for start, _ in R.CHAIN])
    for beta in R.P.EQ_BETAS:
        rows = R.windows("clean", beta)[:, :, [0, 2]] / edges[[0, 2]]                # chains x windows x (wall, bulk)
        half = rows.shape[1] // 2
        parts = {"all": rows.mean(axis=1), "first half": rows[:, :half].mean(axis=1), "second half": rows[:, half:].mean(axis=1)}
        print(f"beta {beta}")
        for name, form in (("wall over bulk", lambda d: d[:, 0] / d[:, 1]), ("wall density", lambda d: d[:, 0]), ("bulk density", lambda d: d[:, 1])):
            for part, d in parts.items():
                v = form(d)
                (a, ea), (b, eb) = mean(v[hot]), mean(v[~hot])
                print(f"  {name}, {part}: 32 chains {show(v)}; hot {show(v[hot])}; ideal {show(v[~hot])}; hot - ideal z {(a - b) / math.hypot(ea, eb):+.2f}")
            for who, keep in (("32 chains", slice(None)), ("hot", hot), ("ideal", ~hot)):
                d, e = mean((form(parts["second half"]) - form(parts["first half"]))[keep])
                print(f"  {name}, second half - first half, {who}: {d:+.5f}({e:.5f}), z {d / e:+.2f}")
