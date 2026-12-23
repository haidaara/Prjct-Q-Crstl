"""Diagnostic for G25 (record only): is the estimate itself off, or only the pull?

G25 line A looks at the mean of (estimate - truth) / quoted error. Where the quoted error grows with the
estimate, that mean differs from zero even for an estimate without bias. For every entry with a
number and an error, on 1,000 fresh sets: the mean of the estimate over the truth, the median of it, the bias in units of the
estimate's own scatter, and the correlation of the quoted error with the estimate. The bootstrap of `quantile_time`
takes 40 resamples here (its interval only enters the correlation). The numbers are kept in
gates/records/G25_bias.json for the table of systematic errors (gates/g25_tables.py).

  python gates/diagnostics/g25_bias.py
"""
import json
import sys
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np

import g25_closure as G

SETS = 1000


def task(job):
    entry, first = job
    G.one_sigma = lambda estimate, truth, error: (estimate, truth, error)
    G.interval = lambda estimate, truth, low, high: (estimate, truth, (high - low) / 2 / G.Z95)
    quantile = G.survival.quantile_time if not hasattr(G, "quantile") else G.quantile
    G.quantile, G.survival.quantile_time = quantile, lambda t, d, q, resamples, seed: quantile(t, d, q, resamples=40, seed=seed)
    rows = []
    for k in range(first, first + 50):
        for name, v in G.ENTRIES[entry](np.random.default_rng([25, sum(map(ord, entry)), k]), "").items():
            if len(v) == 3:
                rows.append((name, *v))
    return rows


if __name__ == "__main__":
    got = {}
    with Pool(4) as pool:
        for rows in pool.imap_unordered(task, [(e, k) for e in G.ENTRIES for k in range(0, SETS, 50)]):
            for name, *v in rows:
                got.setdefault(name, []).append(v)
    record = {}
    for name, v in sorted(got.items()):
        estimate, truth, error = np.array(v, float).T
        keep = np.isfinite(estimate) & np.isfinite(error)
        x, e, spread = estimate[keep], error[keep], estimate[keep].std()
        bias = x.mean() - truth[0]
        record[name] = {"truth": truth[0], "bias": bias, "scatter": spread, "error": float(np.median(e)), "median": float(np.median(x)), "sets": len(x)}
        print(f"{name}: truth {truth[0]:.5g}; mean / truth {x.mean() / truth[0] if truth[0] else float('nan'):.4f}, median / truth "
              f"{np.median(x) / truth[0] if truth[0] else float('nan'):.4f}; bias {bias / spread:+.3f} of its scatter (z {bias / spread * len(x) ** 0.5:+.1f}); "
              f"error against estimate: correlation {np.corrcoef(x, e)[0, 1]:+.2f}; sets {len(x)}")
    (G.RECORDS / "G25_bias.json").write_text(json.dumps(record, indent=1))
