"""G37 E2. Do chains of one seed name influence each other across cells? (gates thread, 23 December 2026)

Background: the core names a random stream by seed and label only, so M5's chains of seed 0 to 7 use the
same random numbers on every cell. Line E of G37 found a mean correlation of +0.129(51) between
neighbouring cells, not resolved with eight seeds.

Stated before the run: pairs of cells (76, 199) and (521, 1,364) at beta 1, compiled sampler, ideal start,
2,000 sweeps after 200, energy read every sweep; 1,000 seeds. For each seed the two cells run once with
the same seed name (a whole number, as M5) and once with names that contain the cell. For each pair and
naming: the correlation across the seeds of the two chain means, error 0.032. Prediction: zero in all
four, Fisher z, two-sided p > 0.001 each. Resolved with shared names and not with separate ones: an S3
point for every fit across cells in M5. Anything else resolved goes to the gates thread.

Runner's choice: the whole-number seeds are 10,000 to 10,999, which no chain of M5 used.

  python gates/g37_shared_seeds.py
"""
import math
from multiprocessing import Pool

from stage4_tools import add_to_record, run_jobs, start_state

import numpy as np

from common import P_LINE, Gate
from src.sampler.fast import FastSampler

PAIRS, SEEDS, BLOCK = ((76, 199), (521, 1364)), 1000, 25


def means(tiles, shared, first):
    """Chain means of the energy of BLOCK seeds."""
    out = []
    for k in range(first, first + BLOCK):
        s = FastSampler(start_state(tiles), 1.0, seed=10_000 + k if shared else f"G37/E2/{tiles}/{k}")
        s.run(200)
        total = 0
        for _ in range(2000):
            s.run(1)
            total += s.energy
        s.verify()
        out.append(total / 2000)
    return {"mean": out}


if __name__ == "__main__":
    gate, table = Gate("G37E2", "Do chains of one seed name influence each other across cells?"), {}
    jobs = [dict(tiles=n, shared=shared, first=k) for pair in PAIRS for n in pair for shared in (True, False) for k in range(0, SEEDS, BLOCK)]
    with Pool(4) as pool:
        got = run_jobs(pool, "g37_shared", means, jobs, cost=lambda j: j["tiles"])
    chains = {}
    for j, r in zip(jobs, got):
        chains.setdefault((j["tiles"], j["shared"]), []).extend(r["mean"])
    for a, b in PAIRS:
        for shared in (True, False):
            r = float(np.corrcoef(chains[(a, shared)], chains[(b, shared)])[0, 1])
            z = math.atanh(r) * math.sqrt(SEEDS - 3)
            p = math.erfc(abs(z) / math.sqrt(2))
            name = f"{a} and {b} tiles, {'the same seed name' if shared else 'names with the cell'}"
            table[name] = [r, 1 / math.sqrt(SEEDS - 3), p]
            gate.line(name, p > P_LINE, f"correlation {r:+.4f} +- {1 / math.sqrt(SEEDS - 3):.3f}, z {z:+.2f}, p {p:.3g}")
    gate.close()
    add_to_record("G37E2", correlations=table)
