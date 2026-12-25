"""G26. Do the results depend on the random number generator?

Sources: Ferrenberg, Landau and Wong 1992 (good generators that give wrong Monte Carlo answers);
Newman and Barkema Sec. 16.1.

Generators: (1) xoshiro256** of the compiled kernel as shipped; (2) and (3) the Python sampler's
MT19937 and PCG64; (4) the compiled kernel in a copy of the tree (as G07 copies it) with the
generator function replaced by PCG-XSL-RR 128/64; (5) power line: the same copy with a linear
congruential generator of period 2^16.
- A. 29-tile cell, beta 1, 2, 3, generators 1 to 4: histogram of 20,000 spaced states against
  the exact weights (`pooled_chi2`), p > 0.001. Python generators: 4,000 states.
- B. 521-tile cell, beta 2 and 3, generators 1 and 4, 16 chains each of the M5 length: energy
  per tile, specific heat, width W2 and the mean index agree (difference over combined error,
  |z| < 3.29 each).
- C. Neighbouring seeds: 64 chains of generator 1 on the 76-tile cell at beta 2 with text seeds
  "s0" to "s63": the 2,016 correlations between the energy series of two chains, each times
  sqrt(n_eff), have a variance below the 0.999 point of their chi-square.
- P (power). Generator 5 must fail line A at p < 0.001 on at least one beta. If it passes all
  three, line A cannot see a bad generator and G26 is not passed.

Choices of the runner where the text leaves one open (22 December 2026, fixed before the run):
- A: states are five slowest relaxation times apart, in independent chains of 1,000 states
  (text seeds). pooled_chi2 over the 13,888 listed states; a state outside the list fails.
- Generator 5: x -> 25173 x + 13849 mod 2^16 (full period), its 16 bits repeated four times to
  fill the 64-bit word. Generator 4 keeps its state in words 0 and 1 of the stream and its
  increment (made odd) in words 2 and 3.
- B: M5's settings for 521 tiles (10,000 readings, its spacing, burn-in and mix of starts), mean
  over the 16 chains, error from their scatter.
- C: M5's settings for 76 tiles. For two independent series with the same correlation function
  the correlation has variance (1/n) sum over all t of rho(t)^2 (Bartlett), so
  n_eff = n / sum rho^2, from the mean correlation function of the 64 chains. One-sided.

Amendment (gates thread, 23 December 2026, before the run; stage3.md, last section): the errors of B are the scatter of
16 chains, so its p is taken from Student's law with Welch's degrees of freedom, pass at p > 0.001, repeat at p > 0.01.
The limit |z| < 3.29 is withdrawn (at 30 degrees of freedom it has p 0.0026).

  python gates/g26_generators.py
"""
import json
import math
import os
import shutil
import subprocess
import tempfile
from collections import Counter
from multiprocessing.pool import ThreadPool
from pathlib import Path

import numpy as np
from scipy.stats import chi2
from scipy.stats import t as student

import stage3_chains as S
import g18_exact_counts as G
from common import P_LINE, P_REPEAT, ROOT, Gate
from src.sampler.errors import pooled_chi2

OLD_NEXT = """    const uint64_t result = rotl(s[1] * 5, 7) * 9;
    const uint64_t t = s[1] << 17;
    s[2] ^= s[0]; s[3] ^= s[1]; s[1] ^= s[2]; s[0] ^= s[3];
    s[2] ^= t; s[3] = rotl(s[3], 45);
    return result;
"""
PCG = """    /* PCG-XSL-RR 128/64 (O'Neill 2014) */
    const unsigned __int128 mult = ((unsigned __int128)0x2360ed051fc65da4ULL << 64) | 0x4385df649fccf645ULL;
    unsigned __int128 state = ((unsigned __int128)s[1] << 64) | s[0];
    const unsigned __int128 inc = (((unsigned __int128)s[3] << 64) | s[2]) | 1;
    state = state * mult + inc;
    s[0] = (uint64_t)state; s[1] = (uint64_t)(state >> 64);
    const uint64_t x = s[1] ^ s[0];
    const int r = (int)(s[1] >> 58);
    return (x >> r) | (x << ((64 - r) & 63));
"""
LCG = """    /* deliberately bad: period 2^16 */
    s[0] = (s[0] * 25173u + 13849u) & 0xffffu;
    return s[0] * 0x0001000100010001ULL;
"""
NAMES = {"xoshiro": "1 xoshiro256** (as shipped)", "mt19937": "2 MT19937 (Python)", "pcg64": "3 PCG64 (Python)",
         "pcgkernel": "4 PCG-XSL-RR in the kernel", "lcg16": "5 LCG of period 2^16"}


def tree(body):
    """Copy of the tree with the generator of the plain kernel replaced (None: as shipped)."""
    work = Path(tempfile.mkdtemp(prefix="g26_"))
    skip = shutil.ignore_patterns("_build", "__pycache__", "records")
    for part in ("src", "scripts", "gates"):
        shutil.copytree(ROOT / part, work / part, ignore=skip)
    (work / "docs/m5/logs").mkdir(parents=True)
    shutil.copy(ROOT / "docs/m5/logs/times.json", work / "docs/m5/logs/times.json")
    if body:
        kernel = work / "src/sampler/fast/kernel.c"
        text = kernel.read_text()
        assert text.count(OLD_NEXT) == 1
        kernel.write_text(text.replace(OLD_NEXT, body))
    subprocess.run(["python", "-c", "from src.sampler.fast import library; library()"], cwd=work, check=True)
    return work


def child(args):
    work, job = args
    p = subprocess.run(["python", "gates/g26_child.py", json.dumps(job)], cwd=work, capture_output=True, text=True)
    if p.returncode:
        raise RuntimeError(f"{job}: {p.stderr[-600:]}")
    return job, json.loads(p.stdout.splitlines()[-1])


def line_a(pool, trees, wanted, tag, scale):
    jobs = []
    for name, beta in wanted:
        total = (4_000 if name in ("mt19937", "pcg64") else 20_000) * scale
        jobs += [(trees.get(name, trees["xoshiro"]), dict(kind="states", generator=name, beta=beta, count=1000,
                                                        seed=f"{tag}/{name}/{beta}/{k}")) for k in range(total // 1000)]
    jobs.sort(key=lambda j: -j[1]["beta"] * (100 if j[1]["generator"] in ("mt19937", "pcg64") else 1))
    met = {w: Counter() for w in wanted}
    for job, out in pool.imap_unordered(child, jobs, chunksize=1):
        for i, c in out["met"]:
            met[(job["generator"], job["beta"])][i] += c
    lst, result = G.listing("cell29"), {}
    for (name, beta), counts in met.items():
        total = sum(counts.values())
        p = lst.probabilities(beta)
        x2, dof, prob = pooled_chi2([counts.get(i, 0) for i in range(len(lst))], [total * q for q in p])
        result[(name, beta)] = {"p": prob, "text": f"chi2 {x2:.0f}/{dof}, p {prob:.3g}, {total} states, {len(counts)} different"}
    return result


def line_b(pool, trees, betas, tag, scale):
    jobs = [(trees[name], dict(kind="chain521", generator=name, beta=b, k=k, seed=f"{tag}/{name}/{b}/{k}"))
            for name in ("xoshiro", "pcgkernel") for b in betas for k in range(16 * scale)]
    rows = {}
    for job, out in pool.imap_unordered(child, jobs, chunksize=1):
        rows.setdefault((job["generator"], job["beta"]), []).append(out)
    result = {}
    for b in betas:
        for q in ("energy", "c", "W2", "index"):
            m, e = zip(*((v.mean(), v.std(ddof=1) / math.sqrt(len(v))) for v in
                         (np.array([r[q] for r in rows[(name, b)]]) for name in ("xoshiro", "pcgkernel"))))
            z = (m[0] - m[1]) / math.hypot(*e)
            dof = (e[0] ** 2 + e[1] ** 2) ** 2 / ((e[0] ** 4 + e[1] ** 4) / (16 * scale - 1))         # Welch
            result[(b, q)] = {"p": float(2 * student.sf(abs(z), dof)),
                              "text": f"{m[0]:.6g}({e[0]:.2g}) against {m[1]:.6g}({e[1]:.2g}), z {z:+.2f}, p {2 * student.sf(abs(z), dof):.3g} on {dof:.0f} degrees of freedom"}
    return result


def line_c(pool, trees, tag, scale):
    n_chains = 64 * scale
    jobs = [(trees["xoshiro"], dict(kind="energy76", beta=2.0, k=k, seed=f"{tag}s{k}")) for k in range(n_chains)]
    x = np.array([out["E"] for _, out in pool.imap(child, jobs, chunksize=1)], float)
    x -= x.mean(axis=1, keepdims=True)
    x /= np.sqrt((x * x).mean(axis=1, keepdims=True))
    n = x.shape[1]
    rho = [float((x[:, :n - t] * x[:, t:]).mean()) for t in range(1, 101)]
    n_eff = n / (1 + 2 * sum(r * r for r in rho))
    blocks, pairs, s = [x[k:k + 64] for k in range(0, n_chains, 64)], 0, 0.0
    worst = 0.0
    for b in blocks:                                    # neighbouring seeds: inside groups of 64
        r = (b @ b.T / n)[np.triu_indices(len(b), 1)]
        s += float((r * r).sum() * n_eff)
        pairs += len(r)
        worst = max(worst, float(abs(r).max() * math.sqrt(n_eff)))
    return {"p": float(chi2.sf(s, pairs)), "text": f"{pairs} pairs, n {n}, n_eff {n_eff:.0f}, variance {s / pairs:.4f} "
            f"(0.999 point {chi2.ppf(0.999, pairs) / pairs:.4f}), largest |r| sqrt(n_eff) {worst:.2f}"}


if __name__ == "__main__":
    gate = Gate("G26", "Do the results depend on the random number generator?")
    G.listing("cell29")
    for b in (1.0, 2.0, 3.0):
        S.exact_values("cell29", b)
    trees = {"xoshiro": tree(None), "pcgkernel": tree(PCG), "lcg16": tree(LCG)}

    def report(name, first, again, label):
        ok = first["p"] > P_LINE or (again is not None and again["p"] > P_REPEAT)
        gate.line(name, ok, first["text"] + (f"; REPEAT {again['text']}" if again else ""))
        if not ok:
            gate.finding("S1", f"G26 {label}: {first['text']}; REPEAT {again['text']} (for the gates thread to weigh)")
    with ThreadPool(4) as pool:
        good = [(g, b) for g in ("xoshiro", "mt19937", "pcg64", "pcgkernel") for b in (1.0, 2.0, 3.0)]
        a = line_a(pool, trees, good + [("lcg16", b) for b in (1.0, 2.0, 3.0)], "G26A", 1)
        redo = [w for w in good if a[w]["p"] <= P_LINE]
        a2 = line_a(pool, trees, redo, "G26A/repeat", 4) if redo else {}
        for w in good:
            report(f"A {NAMES[w[0]]}, beta {w[1]}", a[w], a2.get(w), f"A {w}")
        bad = [a[("lcg16", b)] for b in (1.0, 2.0, 3.0)]
        gate.line("P the generator of period 2^16 fails line A at some beta", min(r["p"] for r in bad) < 1e-3,
                  "; ".join(r["text"] for r in bad))
        b1 = line_b(pool, trees, (2.0, 3.0), "G26B", 1)
        redo = sorted({b for (b, _), r in b1.items() if r["p"] <= P_LINE})
        b2 = line_b(pool, trees, redo, "G26B/repeat", 4) if redo else {}
        for key, r in b1.items():
            report(f"B 521 tiles, beta {key[0]}, {key[1]}: generators 1 and 4 agree", r, b2.get(key) if r["p"] <= P_LINE else None, f"B {key}")
        c1 = line_c(pool, trees, "", 1)
        c2 = line_c(pool, trees, "repeat/", 4) if c1["p"] <= P_LINE else None
        report("C neighbouring seeds s0 to s63 give unrelated series", c1, c2, "C")
    gate.close()
    for work in trees.values():
        shutil.rmtree(work, ignore_errors=True)
