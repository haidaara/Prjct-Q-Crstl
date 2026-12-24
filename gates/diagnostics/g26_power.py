"""Record after G26 (24 December 2026): why did the generator of period 2^16 pass line A, and what can the gate see?

The kernel draws the vertex and the acceptance from two streams with separate states. The vertices repeat after 2^16
attempts, but the acceptance stream is read only when a move costs energy, so at each return of the vertices it stands
somewhere else. The pair of streams therefore repeats much later than either one.
- W: the replaced generator is the one in use (first values of a stream against the formula), and how many times the
  vertex stream repeats in one chain of line A.
- A: line A of G26 (29 tiles, 20,000 states, `pooled_chi2`) at beta 1 and 2 with generators of period 2^k, k = 4 to 16.
- B: line B of G26 (521 tiles, 16 chains of M5's length) with periods 2^16 and 2^12 against the shipped generator's
  values in gates/records/G26.json.

  python gates/diagnostics/g26_power.py A|B > gates/records/G26_power_A.txt (B)
"""
import ctypes
import json
import math
import os
import re
import shutil
import sys
from multiprocessing.pool import ThreadPool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import g26_generators as g
import stage3_chains as S
import g18_exact_counts as G
from common import RECORDS

import numpy as np
from scipy.stats import t as student

TAG = "G26 power"


def body(k):
    """Generator of period 2^k (full: the multiplier is 1 mod 4, the increment odd), its k bits repeated over the word."""
    return f"""    s[0] = (s[0] * 25173u + 13849u) & {2 ** k - 1}u;
    uint64_t word = 0;
    for (int j = 64 - {k}; j > -{k}; j -= {k}) word |= j >= 0 ? s[0] << j : s[0] >> -j;
    return word;
"""


def wired(work, k):
    """The acceptance numbers of the built kernel against the formula, over two periods."""
    lib = ctypes.CDLL(str(next((work / "src/sampler/fast/_build").glob("kernel-*.so"))))
    n, x, want = 2 ** (k + 1), 5, []
    got, one, words = (ctypes.c_double * n)(), (ctypes.c_int32 * 1)(), lambda: (ctypes.c_uint64 * 4)(5, 6, 7, 8)
    lib.qc_draw(29, words(), words(), 1, one, n, got)
    for _ in range(n):
        x = (x * 25173 + 13849) % 2 ** k
        bits = format(x, f"0{k}b") * (64 // k + 1)
        want.append((int(bits[:64], 2) >> 11) / 2 ** 53)
    return list(got) == want and want[:2 ** k] == want[2 ** k:] and len(set(want)) == 2 ** k


def line_a(pool, trees, betas):
    for beta in betas:
        jobs = [(trees[k], dict(kind="states", generator="lcg", beta=beta, count=1000, seed=f"{TAG}/{k}/{beta}/{c}")) for k in trees for c in range(20)]
        met, lst = {k: np.zeros(len(G.listing("cell29"))) for k in trees}, G.listing("cell29")
        for job, out in pool.imap_unordered(g.child, jobs, chunksize=1):
            for i, c in out["met"]:
                met[int(job["seed"].split("/")[1])][i] += c
        spacing = math.ceil(5 * S.exact_values("cell29", beta)["tau_slow"])
        for k in trees:
            x2, dof, p = g.pooled_chi2(met[k], list(20_000 * np.array(lst.probabilities(beta))))
            print(f"A period 2^{k}, 29 tiles, beta {beta}: chi2 {x2:.0f}/{dof}, p {p:.3g}, {(met[k] > 0).sum()} different states; the vertices repeat "
                  f"{1000 * spacing * 29 / 2 ** k:.0f} times in one chain", flush=True)


def line_b(pool, trees, betas):
    good = {(m[1], m[2]): (float(m[3]), float(m[4])) for line in json.loads((RECORDS / "G26.json").read_text())["lines"]
            if (m := re.match(r"B 521 tiles, beta (\S+), (\w+):.*?\|([\d.]+)\(([\d.e-]+)\)", line["name"] + "|" + line["detail"]))}
    jobs = [(trees[k], dict(kind="chain521", generator=k, beta=b, k=c, seed=f"{TAG}/{k}/{b}/{c}")) for k in trees for b in betas for c in range(16)]
    rows = {}
    for job, out in pool.imap_unordered(g.child, jobs, chunksize=1):
        rows.setdefault((job["generator"], job["beta"]), []).append(out)
    for (k, b), row in sorted(rows.items()):
        for q in ("energy", "c", "W2", "index"):
            v = np.array([r[q] for r in row])
            m, e = v.mean(), v.std(ddof=1) / 4
            m0, e0 = good[(str(b), q)]
            z = (m - m0) / math.hypot(e, e0)
            dof = 15 * (e ** 2 + e0 ** 2) ** 2 / (e ** 4 + e0 ** 4)
            print(f"B period 2^{k}, 521 tiles, beta {b}, {q}: {m:.6g}({e:.2g}) against {m0:.6g}({e0:.2g}), z {z:+.2f}, p {2 * student.sf(abs(z), dof):.3g} on {dof:.0f}", flush=True)


if __name__ == "__main__":
    part = sys.argv[1]
    trees = {k: g.tree(body(k)) for k in ((4, 6, 8, 10, 12, 14, 16) if part == "A" else (12, 16))}
    try:
        for k, work in trees.items():
            print(f"W period 2^{k}: uniform numbers of the built library {'are' if wired(work, k) else 'ARE NOT'} those of the formula and repeat after {2 ** k}", flush=True)
        with ThreadPool(min(4, os.cpu_count())) as pool:
            (line_a if part == "A" else line_b)(pool, trees, (1.0, 2.0) if part == "A" else (2.0, 3.0))
    finally:
        for work in trees.values():
            shutil.rmtree(work, ignore_errors=True)
