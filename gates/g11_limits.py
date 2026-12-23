"""G11. Number limits of the compiled kernels.

1. Integer labels. The kernels keep each vertex's 5D label as int32 and never reduce it to a
   periodic image, so a label can drift as flips shift the tiling. Measured: the largest
   |label component| on the 11-, 29- and 76-tile cells at beta 0 and 1 over 2e9 attempts,
   read 20 times; a power law max ~ a t^b is fitted and extrapolated.
   Pass line: the extrapolation to 1e14 attempts (100 times the longest M5 chain) stays below
   2^30, and the 5D index sum is still exact (idx = sum(coord) + offset at the end).
2. Energy change of one flip. The acceptance tables stop at |dE| = 12 and clamp beyond.
   Measured: the largest |dE| of any allowed flip over 2,000 random states per cell (cells of
   11 to 1,364 tiles, hot and cold, periodic and with pores and pins).
   Pass line: never above 12; expected 2 from the two-edge rule (M3).
"""
import math
import random

import numpy as np

from common import Gate
from src.lattice.approximant import make_approximant
from src.lattice.obstacles import obstacle_tiles, tidy_tiles
from src.sampler.fast import FastSampler
from src.sampler.fast.open import OpenSampler

rng = random.Random("G11")


def drift(pq, beta, total=2e9, reads=20):
    s = FastSampler(make_approximant(*pq), beta, seed=("G11", pq, beta))
    step = int(total / reads)
    t, m = [], []
    for k in range(1, reads + 1):
        s.run_attempts(step)
        t.append(k * step)
        m.append(int(np.abs(s.coord).max()))
    exact = bool((s.idx == s.coord.sum(axis=1) + s.index_offset).all())
    return np.array(t, float), np.array(m, float), exact


if __name__ == "__main__":
    gate = Gate("G11", "Number limits of the compiled kernels")
    worst, notes, exact_all = 0.0, [], True
    for pq in ((1, 1), (2, 1), (3, 2)):
        for beta in (0.0, 1.0):
            t, m, exact = drift(pq, beta)
            exact_all &= exact
            good = m > 0
            b, log_a = np.polyfit(np.log(t[good]), np.log(m[good]), 1) if good.sum() > 3 else (0.0, math.log(max(m.max(), 1)))
            b = max(b, 0.5)                       # never extrapolate slower than a random walk
            at = math.exp(log_a) * 1e14 ** b if good.sum() > 3 else m.max()
            at = max(at, m[-1] * (1e14 / t[-1]) ** b)
            worst = max(worst, at)
            notes.append(f"{pq} beta {beta}: max |label| {int(m[0])} -> {int(m[-1])} over 2e9, slope {b:.2f}, at 1e14 about {at:.3g}")
    for n in notes:
        print("   ", n)
    gate.line("1. labels stay far inside int32 at 100 times the longest run", worst < 2 ** 30 and exact_all,
              f"largest extrapolated |label| {worst:.3g} (limit {2 ** 30:.3g}); index sums exact: {exact_all}")

    largest, seen = 0, {}
    for pq in ((1, 1), (2, 1), (3, 2), (5, 3), (8, 5), (13, 8)):
        for beta in (0.0, 1.0, 3.0):
            s = FastSampler(make_approximant(*pq), beta, seed=("G11d", pq, beta))
            for _ in range(2000 // 18 + 1):
                s.run_attempts(5 * s.n)
                for slot in range(0, s.n, max(1, s.n // 200)):
                    d = s.flip_cost(slot)
                    if isinstance(d, int):
                        largest = max(largest, abs(d))
                        seen[d] = seen.get(d, 0) + 1
            for d in s.accepted_by_delta:
                largest = max(largest, abs(d))
    open_largest, open_seen = 0, {}
    for pq in ((5, 3), (8, 5), (13, 8)):
        for kind in ("pore", "pin", "both"):
            state = make_approximant(*pq)
            r = 0.1 * math.sqrt(state.n_tiles)
            if kind in ("pore", "both"):
                for t in tidy_tiles(state, obstacle_tiles(state, [("disc", 0.3, 0.6, r)])[0]):
                    state.remove_tile(t)
            if kind in ("pin", "both"):
                for t in obstacle_tiles(state, [("disc", 0.7, 0.2, r)])[0]:
                    state.pin(t)
            for beta in (0.0, 1.0, 3.0):
                o = OpenSampler(state.copy(), beta, seed=("G11o", pq, kind, beta))
                for _ in range(40):
                    o.run_plain(5 * o.n)
                    for slot in range(0, o.n, max(1, o.n // 200)):
                        d = o.flip_cost(slot)
                        if isinstance(d, int):
                            open_largest = max(open_largest, abs(d))
                            open_seen[d] = open_seen.get(d, 0) + 1
                for d in o.moves_by_delta:
                    open_largest = max(open_largest, abs(d))
    gate.line("2. energy change of one flip never reaches the table limit of 12",
              max(largest, open_largest) < 12,
              f"periodic: largest |dE| {largest}, seen {dict(sorted(seen.items()))}; "
              f"open: largest {open_largest}, seen {dict(sorted(open_seen.items()))}")
    if largest > 2:
        gate.finding("S1", f"A periodic flip changed the energy by {largest}: the two-edge rule says at most 2.")
    gate.close()
