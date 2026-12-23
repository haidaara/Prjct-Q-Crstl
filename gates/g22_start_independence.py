"""G22. The equilibrium does not remember where it started.

Cells: 76 and 521 tiles, beta 1, 2, 3. Starts (23 per point): hot (100 sweeps at beta 0 from
the ideal cell), the ideal cell, its half-turn image, and 20 other grid tilings of the same
cell (src/lattice/approximant with random grid shifts, kept only if the full check passes,
every index is in 1..4 and the energy is that of a grid tiling).
Each start runs one chain of 200,000 sweeps on both cells (at least 400
times the slowest time seen, the odd mode: about 95 sweeps on 76 tiles at beta 3), read every
5 sweeps, first 10% dropped. Quantities: energy per tile, W2, and the odd quantities s_b for
b = (1, 0) and (0, 1) (src/measures/torus.py).
Pass line per (cell, beta, quantity): the 23 means agree; chi-square of the means about their
error-weighted mean (src/sampler/errors.combine_runs), 22 degrees of freedom, rule 4 (p > 0.001,
else one repeat with fresh seeds and four times the chain length at p > 0.01). For the odd
quantities the exact mean 0 is also tested: the combined mean over 0 within rule 4.
Source: Newman-Barkema Sec. 3.2.
"""
import math
import random
from fractions import Fraction
from functools import lru_cache
from multiprocessing import Pool

import numpy as np
from scipy.stats import chi2

from common import Gate, P_LINE, P_REPEAT
from src.lattice.approximant import make_approximant
from src.lattice.checks import full_check, outside_four_levels
from src.lattice.shift import half_turn
from src.measures.torus import Torus
from src.sampler import errors
from src.sampler.fast import FastSampler

QUANTITIES = ["E/N", "W2", "s_b(1,0)", "s_b(0,1)"]
LENGTH = {(3, 2): 200_000, (8, 5): 200_000}


@lru_cache(maxsize=None)
def starts(pq):
    rng = random.Random(f"G22/{pq}")
    ideal = make_approximant(*pq)
    e0 = FastSampler(ideal, 1.0, seed=0).energy
    out = [("hot", ideal), ("ideal", ideal), ("half-turn", half_turn(ideal))]
    tries = 0
    while len(out) < 23 and tries < 2000:
        tries += 1
        shifts = tuple(Fraction(rng.randint(-99, 99), rng.choice((7, 11, 13, 97, 101))) for _ in range(4))
        try:
            st = make_approximant(*pq, shifts)
            full_check(st)
            if outside_four_levels(st) or FastSampler(st, 1.0, seed=0).energy != e0:
                continue
        except (ValueError, AssertionError):
            continue
        out.append((f"grid {[str(s) for s in shifts]}", st))
    return out


def chain(args):
    pq, beta, k, seed, scale = args
    label, st = starts(pq)[k]
    torus = Torus(make_approximant(*pq))
    s = FastSampler(st.copy(), 0.0 if label == "hot" else beta, seed=seed)
    if label == "hot":
        s.run(100)
        s.set_beta(beta)
    n_read = int(LENGTH[pq] * scale) // 5
    a = np.empty((n_read, 4))
    for r in range(n_read):
        s.run(5)
        h = s.perp()
        x = h.mean(axis=0)
        hc = h - x
        a[r] = (s.energy / s.n_tiles, (hc * hc).sum() / s.n, torus.odd(x, (1, 0)), torus.odd(x, (0, 1)))
    a = a[n_read // 10:]
    out = []
    for q in range(4):
        m = errors.mean_with_error(a[:, q])
        out.append((m["mean"], m["error"], m["trusted"]))
    return label, out


def test_point(pool, pq, beta, tag, scale):
    n = len(starts(pq))
    res = pool.map(chain, [(pq, beta, k, (tag, pq, beta, k), scale) for k in range(n)], chunksize=1)
    ps, details = [], []
    for q, name in enumerate(QUANTITIES):
        means = np.array([r[1][q][0] for r in res])
        errs = np.array([r[1][q][1] for r in res])
        w = 1 / errs ** 2
        mean = float((w * means).sum() / w.sum())
        c2 = float((w * (means - mean) ** 2).sum())
        p = float(chi2.sf(c2, len(means) - 1))
        if q >= 2:
            z = mean / math.sqrt(1 / w.sum())
            p = min(p, math.erfc(abs(z) / math.sqrt(2)))
        worst = int(np.argmax(np.abs(means - mean) / errs))
        ps.append(p)
        details.append(f"{name}: mean {mean:.5f}, chi2 {c2:.1f}/{len(means) - 1}, p {p:.3g}, worst start "
                       f"{res[worst][0][:20]} {means[worst]:.5f}({errs[worst]:.5f}), untrusted {sum(not r[1][q][2] for r in res)}")
    return ps, details, n


if __name__ == "__main__":
    gate = Gate("G22", "Start independence on 76 and 521 tiles")
    with Pool(4) as pool:
        for pq in ((3, 2), (8, 5)):
            for beta in (1.0, 2.0, 3.0):
                ps, details, n = test_point(pool, pq, beta, "G22", 1)
                rep = None
                if min(ps) <= P_LINE:
                    rep, rep_details, _ = test_point(pool, pq, beta, "G22-repeat", 4)
                for q, name in enumerate(QUANTITIES):
                    ok = ps[q] > P_LINE or (rep is not None and rep[q] > P_REPEAT)
                    d = f"{n} starts; {details[q]}"
                    if rep is not None and ps[q] <= P_LINE:
                        d += f"; REPEAT (4x length) {rep_details[q]}"
                    gate.line(f"{pq} beta {beta}: {name} agrees across starts", ok, d)
                    if not ok:
                        gate.finding("S1", f"G22 {pq} beta {beta} {name}: {d} (for the Fable thread to weigh)")
    gate.close()
