"""G24, extra tables asked for by the gates thread on 22 December 2026. Record only, no pass line.

Per condition (compiled sampler) and length, from the 400 chains of G24's first round:
- number of readings and their spacing in sweeps, and the length in slow times;
- for every quantity, over the chains the tool trusts: pull width, median error / scatter, root
  mean square error / scatter, and the skewness of the estimates (its own error is 0.12 at 400);
- for the specific heat: the same with 8, 16, 32, 64 and 128 jackknife blocks.

G24 stored the estimates and errors, not the series, so the series are made again from the same
text seeds (energy only; reading the other quantities draws no random number). The estimate and
error with 32 blocks must equal the stored ones exactly, or the script stops.

  python gates/g24_diagnostics.py
"""
import json
import math
from multiprocessing import Pool

import g24_error_coverage as g24
import numpy as np
from scipy.stats import skew

import stage3_chains as S
from common import RECORDS
from src.sampler import errors

BLOCKS = (8, 16, 32, 64, 128)


def c_by_blocks(job):
    fixture, beta, times, k = job
    x, samples, discard = g24.settings(fixture, beta, "fast", times)
    energy = S.chain(fixture, beta, f"G24/{fixture}/fast/{beta}/{times}/{k}", samples, 1, discard, energy_only=True)["energy"]
    return job, [errors.specific_heat(list(energy), beta, x["tiles"], n_blocks=b) for b in BLOCKS]


def summary(pairs, truth):
    v, e = np.array(pairs, float).T
    scatter = float(v.std(ddof=1))
    with np.errstate(divide="ignore", invalid="ignore"):
        pull = np.where(v == truth, 0.0, (v - truth) / e)
    return {"chains": len(v), "pull_width": float(np.sqrt((pull ** 2).mean())), "mean_pull": float(pull.mean()),
            "bias_over_scatter": float((v.mean() - truth) / scatter), "median_error_over_scatter": float(np.median(e)) / scatter,
            "rms_error_over_scatter": math.sqrt(float((e ** 2).mean())) / scatter, "skewness": float(skew(v))}


if __name__ == "__main__":
    conditions = [(f, b, t) for f, b, kind, _ in g24.CONDITIONS if kind == "fast" for t in g24.TIMES]
    jobs = [(*c, k) for c in conditions for k in range(400)]
    with Pool(4) as pool:
        remade = dict(pool.imap_unordered(c_by_blocks, jobs, chunksize=4))
        stored = g24.collect(pool, [(f, b, "fast", 400, t) for f, b, t in conditions], "G24", 1)
    table = []
    for f, b, t in conditions:
        x, samples, discard = g24.settings(f, b, "fast", t)
        rows = [r[0] for r in stored[(f, b, "fast", t)]]
        for k, row in enumerate(rows):
            if tuple(remade[(f, b, t, k)][BLOCKS.index(32)]) != tuple(row["c"][:2]):
                raise SystemExit(f"{f} beta {b} {t} chain {k}: the remade chain differs from the stored one")
        out = {"fixture": f, "beta": b, "times": t, "readings": samples, "spacing_sweeps": 1, "slow_times": samples / x["tau_slow"],
               "quantities": {}, "c_blocks": {n: summary([remade[(f, b, t, k)][i] for k in range(400)], x["c"]) for i, n in enumerate(BLOCKS)}}
        print(f"{f} beta {b} {t} tau_E: {samples} readings, one per sweep, {out['slow_times']:.1f} slow times")
        for q in ("energy", "flippable", "index"):
            pairs = [r[q][:2] for r in rows if r[q][2]]
            if len(pairs) < 50:
                print(f"  {q}: {len(pairs)} trusted")
                continue
            s = out["quantities"][q] = summary(pairs, x[q])
            print(f"  {q}: {s['chains']} chains, width {s['pull_width']:.3f}, error/scatter median {s['median_error_over_scatter']:.3f} "
                  f"rms {s['rms_error_over_scatter']:.3f}, bias/scatter {s['bias_over_scatter']:+.3f}, skewness {s['skewness']:+.2f}")
        for n, s in out["c_blocks"].items():
            print(f"  c, {n} blocks: width {s['pull_width']:.3f}, error/scatter median {s['median_error_over_scatter']:.3f} "
                  f"rms {s['rms_error_over_scatter']:.3f}, bias/scatter {s['bias_over_scatter']:+.3f}, skewness {s['skewness']:+.2f}")
        table.append(out)
    (RECORDS / "G24_diagnostics.json").write_text(json.dumps(table, indent=1))
