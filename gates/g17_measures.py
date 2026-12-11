"""G17. The measures the compiled sampler computes on its own arrays, against the M2/M3 functions
on the core state and against own code, on random states after long label drift.

Cells: Fibonacci cells of 11, 29, 76, 199, 521 tiles (500 states each) and 1,364 tiles (150).
Each cell's sampler first runs 1e8 attempts at beta 0 (11..199 tiles; 2e7 above) so that the
integer labels have drifted far from the start; then states are read every few sweeps at a
random beta in 0..4.
Quantities and routes:
  energy        sampler running value | M3 MatchingRuleEnergy.total | own_tiling recount
  flippable     sampler.flippable()   | TilingState.count_flippable | own_tiling hexagon plans
  mean index    sampler.mean_index()  | shift.mean_index            | own: mean coordinate sum
  index counts  sampler.index_counts()| checks.index_histogram      | own: from own vertex set
  width W2      sampler.width()       | perp.perp_width (strain auto) | own: oblique projection
                (n = a u + b v + c (1,1,1,1,1) + x, x in the perpendicular plane; W2 = 6.25 x mean |x - mean|^2,
                the factor (5/2)^2 coming from the convention h = sum n_a e_perp_a)
  mode powers   sampler.surface_powers| fourier.phason_spectrum(method="surface")
Pass line (fixed before the run): integers equal, reals equal to 1e-9 (relative), every state.
"""
import math
import random
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from common import Gate
from src.energy.matching_rules import MatchingRuleEnergy
from src.lattice.approximant import make_approximant
from src.lattice.checks import index_histogram
from src.lattice.shift import mean_index
from src.measures.fourier import phason_spectrum
from src.measures.perp import perp_width
from src.sampler.fast import FastSampler

sys.path.insert(0, str(Path(__file__).resolve().parent / "independent"))
from own_tiling import Cell  # noqa: E402

FOUR = MatchingRuleEnergy.four_level()
EPERP = np.array([(math.cos(4 * math.pi * a / 5), math.sin(4 * math.pi * a / 5)) for a in range(5)])
SCALE = 6.25   # M2 convention h = sum_a n_a e_perp_a; the 5D columns used here have squared length 5/2,
               # so h = (5/2) x the coefficient and W2 = (5/2)^2 x the own value (fixed by the convention)


def own_width(pq, vertices):
    p, q = pq
    u = np.array((p, 0, -p, -q, q), float)
    v = np.array((0, p, q, -q, -p), float)
    basis = np.column_stack([u, v, np.ones(5), EPERP[:, 0], EPERP[:, 1]])
    coef = np.linalg.solve(basis, np.array(vertices, float).T)      # 5 x N
    h = coef[3:5].T
    h = h - h.mean(axis=0)
    return float((h * h).sum() / len(vertices))


def close(a, b):
    return abs(a - b) <= 1e-9 * max(1.0, abs(a), abs(b))


def one_cell(args):
    pq, count = args
    rng = random.Random(f"G17/{pq}")
    s = FastSampler(make_approximant(*pq), 0.0, seed=("G17", pq))
    s.run_attempts(int(1e8) if s.n < 300 else int(2e7))
    drift = int(np.abs(s.coord).max())
    bad, scale = [], []
    for k in range(count):
        s.set_beta(rng.uniform(0, 4))
        s.run(rng.randint(1, 5))
        st = s.to_state()
        faces = [st.face(t) for t in range(len(st.tile_base))]
        own = Cell(pq[0], pq[1], faces)
        verts = own.verts
        own_flip = sum(1 for v in verts if isinstance(own.hexagon(v), tuple))
        own_hist = {}
        for v in verts:
            own_hist[sum(v)] = own_hist.get(sum(v), 0) + 1
        ints = {
            "energy": (s.energy, FOUR.total(st), own.recount()),
            "flippable": (s.flippable(), st.count_flippable(), own_flip),
            "index counts": (tuple(int(x) for x in s.index_counts()),
                             tuple(index_histogram(st).get(i, 0) for i in range(1, 5)),
                             tuple(own_hist.get(i, 0) for i in range(1, 5))),
        }
        for name, triple in ints.items():
            if len(set(triple)) != 1:
                bad.append(f"{pq} state {k}: {name} {triple}")
        mi = (s.mean_index(), mean_index(st), sum(map(sum, verts)) / len(verts))
        w_own = own_width(pq, verts)
        w = (s.width(), perp_width(st)["W2"], SCALE * w_own)
        scale.append(s.width() / w_own if w_own else 1.0)
        for name, triple in (("mean index", mi), ("W2", w)):
            if not (close(triple[0], triple[1]) and close(triple[0], triple[2])):
                bad.append(f"{pq} state {k}: {name} {triple}")
        if k % 5 == 0:
            spectrum = phason_spectrum(st, 2, method="surface")
            modes = s.wavevectors(2)
            powers = s.surface_powers([q for _, q in modes])
            for row, (m, q), p in zip(spectrum, modes, powers):
                if row["m"] != m or not close(row["power"], p):
                    bad.append(f"{pq} state {k}: mode {m} power {p} vs {row['power']}")
                    break
    return {"pq": pq, "states": count, "drift": drift, "bad": bad[:6], "n_bad": len(bad),
            "scale": (min(scale), max(scale))}


if __name__ == "__main__":
    gate = Gate("G17", "Compiled measures against M2/M3 functions and own code, after label drift")
    jobs = [((1, 1), 500), ((2, 1), 500), ((3, 2), 500), ((5, 3), 500), ((8, 5), 500), ((13, 8), 150)]
    with Pool(4) as pool:
        res = pool.map(one_cell, jobs, chunksize=1)
    total = sum(r["n_bad"] for r in res)
    gate.line("every quantity equal by every route on every state", total == 0,
              f"{sum(r['states'] for r in res)} states; largest |label| after drift per cell "
              f"{[(r['pq'], r['drift']) for r in res]}; W2 ratio compiled/own per cell "
              f"{[(r['pq'], round(r['scale'][0], 12), round(r['scale'][1], 12)) for r in res]}; "
              f"differences {total}: {[b for r in res for b in r['bad']][:5]}")
    for r in res:
        for b in r["bad"][:2]:
            gate.finding("S1" if "energy" in b or "W2" in b else "S2", b)
    gate.close()
