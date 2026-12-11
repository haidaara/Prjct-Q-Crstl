"""G07 (driver). Random work for both compiled kernels; run under the sanitizers by g07_sanitizers.sh.

Cells from 4 to 9,349 tiles. Compiled periodic kernel: plain runs, general runs with random
zones, both rules, runs to a target, flips by hand, snapshot and restore. Open kernel: random
pores, pins and zones, plain and rejection-free runs, runs to a target, flips by hand; after
every piece of work both samplers verify (energy recount, class lists rebuilt from nothing).
About 10^8 attempts per kernel in all.
"""
import math
import random
import sys

import numpy as np

from common import Gate
from src.lattice.approximant import make_approximant
from src.lattice.obstacles import check_layout, obstacle_tiles, tidy_tiles
from src.sampler.fast import FastSampler
from src.sampler.fast.open import OpenSampler

CELLS = [(1, 0), (1, 1), (2, 1), (2, 2), (3, 2), (5, 3), (8, 5), (13, 8), (21, 13), (34, 21)]
BETAS = [0.0, 0.3, 1.0, 2.0, 3.5, 6.0, 50.0, math.inf]


def layout(rng, pq):
    """A cell with random pores and pins that passes check_layout, or the clean cell."""
    state = make_approximant(*pq)
    if state.n_tiles < 70:
        return state, "clean"
    for _ in range(20):
        trial = make_approximant(*pq)
        shapes = [("disc", rng.random(), rng.random(), rng.uniform(0.8, 0.12 * math.sqrt(trial.n_tiles) + 1.0))
                  for _ in range(rng.randint(1, 3))]
        kinds = [rng.choice(("pore", "pin")) for _ in shapes]
        try:
            for shape, kind in zip(shapes, kinds):
                chosen = obstacle_tiles(trial, [shape])[0]
                if not chosen:
                    continue
                if kind == "pore":
                    for t in tidy_tiles(trial, chosen):
                        trial.remove_tile(t)
                else:
                    for t in chosen:
                        trial.pin(t)
            check_layout(trial)
            return trial, "+".join(kinds)
        except (ValueError, IndexError):
            continue
    return state, "clean"


def periodic_work(rng, pq, budget):
    s = FastSampler(make_approximant(*pq), rng.choice(BETAS), seed=("G07", pq, rng.random()))
    done = 0
    while done < budget:
        k = rng.randrange(6)
        a = rng.randint(0, max(1, budget // 6))
        if k == 0:
            s.run_attempts(a)
        elif k == 1:
            nz = rng.randint(1, 4)
            zone = np.array([rng.randrange(nz) for _ in range(s.n)], dtype=np.int32)
            s.run_general(a, betas=[rng.choice(BETAS) for _ in range(nz)], zone=zone,
                          rule=rng.choice(("metropolis", "heat_bath")))
        elif k == 2:
            s.run_until(rng.choice((2, 4, 10, -5)), a, rule=rng.choice(("metropolis", "heat_bath")))
        elif k == 3:
            for _ in range(200):
                s.flip(rng.randrange(s.n))
                s.flip_cost(rng.randrange(s.n))
            a = 400
        elif k == 4:
            snap = s.snapshot()
            s.run_attempts(a // 2)
            s.restore(snap)
            s.run_attempts(a // 2)
        else:
            s.set_beta(rng.choice(BETAS))
            a = 1
        done += a
        s.verify()
    s.to_state()
    return done


def open_work(rng, pq, budget):
    state, what = layout(rng, pq)
    s = OpenSampler(state, rng.choice(BETAS), seed=("G07o", pq, rng.random()),
                    rule=rng.choice(("metropolis", "heat_bath")))
    done = 0
    while done < budget:
        k = rng.randrange(6)
        a = rng.randint(0, max(1, budget // 6))
        if k == 0:
            s.run_plain(a)
        elif k == 1:
            s.advance(a)
        elif k == 2:
            s.run_until(rng.choice((0, 2, 6, -5)), a)
        elif k == 3:
            for _ in range(200):
                s.flip(rng.randrange(s.n))
                s.flip_cost(rng.randrange(s.n))
            a = 400
        elif k == 4:
            nz = rng.randint(1, 4)
            zone = np.array([rng.randrange(nz) for _ in range(s.n)], dtype=np.int32)
            zone[rng.randrange(s.n)] = nz - 1
            s.set_zones(zone, [rng.choice(BETAS) for _ in range(nz)])
            a = 1
        else:
            s.set_beta(rng.choice(BETAS))
            a = 1
        done += a
        s.verify()
    s.to_state()
    return done


if __name__ == "__main__":
    total = float(sys.argv[1]) if len(sys.argv) > 1 else 1e8
    gate = Gate("G07", "C kernels under the address and undefined-behaviour sanitizers")
    rng = random.Random("G07")
    for name, work in (("periodic kernel", periodic_work), ("open kernel", open_work)):
        done = 0
        try:
            for pq in CELLS:
                for _ in range(6):
                    done += work(rng, pq, int(total / (6 * len(CELLS))))
            gate.line(f"{name}: random work verifies", True, f"{done:.3g} attempts on cells of 4 to 9,349 tiles")
        except Exception as error:
            gate.line(f"{name}: random work verifies", False, f"{type(error).__name__}: {str(error)[:120]} at {pq}")
    gate.close()
