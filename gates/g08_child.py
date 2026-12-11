"""G08 (child). Prints one hash per run: the whole state after a fixed piece of work."""
import hashlib
import sys

import numpy as np

sys.path.insert(0, ".")
from src.lattice.approximant import make_approximant
from src.lattice.obstacles import obstacle_tiles, tidy_tiles
from src.sampler.fast import FastSampler
from src.sampler.fast.open import OpenSampler


def digest(*arrays):
    h = hashlib.sha256()
    for a in arrays:
        h.update(np.ascontiguousarray(a).tobytes())
    return h.hexdigest()[:16]


for pq in ((2, 1), (5, 3), (13, 8)):
    for beta in (0.0, 1.0, 3.0):
        s = FastSampler(make_approximant(*pq), beta, seed=("G08", pq, beta))
        s.run_attempts(10_000_000)
        print("plain", pq, beta, digest(s.nb, s.idx, s.coord, s.pick, s.accept, s._counts), s.energy)
        zone = (np.arange(s.n) % 3).astype(np.int32)
        s.run_general(3_000_000, betas=[0.5, beta, 4.0], zone=zone, rule="heat_bath")
        print("general", pq, beta, digest(s.nb, s.idx, s.coord, s.pick, s.accept, s._counts), s.energy)
        state = make_approximant(*pq)
        if state.n_tiles > 100:
            for t in tidy_tiles(state, obstacle_tiles(state, [("disc", 0.4, 0.6, 2.5)])[0]):
                state.remove_tile(t)
        o = OpenSampler(state, beta, seed=("G08o", pq, beta))
        o.run_plain(3_000_000)
        print("open plain", pq, beta, digest(o.nb, o.sect, o.idx, o.coord, o._counts), o.energy)
        o.advance(10_000_000)
        print("open rejection-free", pq, beta, digest(o.nb, o.sect, o.idx, o.coord, o._counts), o.energy, o.time)
