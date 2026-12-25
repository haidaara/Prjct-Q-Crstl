"""Work done by G47 in a process of its own.

  python g47_child.py digest          one line per case: state, streams and counters after a run
  python g47_child.py fuzz ATTEMPTS   random histories, everything recounted after each piece
  python g47_child.py store FOLDER    a small condition of the M8 store, written to FOLDER
"""
import hashlib
import math
import random
import sys
from pathlib import Path

for place in (Path.cwd(), Path(__file__).resolve().parent.parent):
    if (place / "src").exists():
        sys.path.insert(0, str(place))
        break

import numpy as np  # noqa: E402

from src.lattice.approximant import make_approximant  # noqa: E402
from src.lattice.long_cells import long_cell  # noqa: E402
from src.measures import ribbons as R  # noqa: E402
from src.sampler.fast.front import FrontSampler, flat, moving_front, uniform_ramp  # noqa: E402

CELLS = {"square": lambda: make_approximant(8, 5), "long": lambda: long_cell((5, 3), (21, 13)),
         "wide": lambda: long_cell((21, 13), (5, 3))}


def digest(f):
    h = hashlib.sha256()
    for a in (f.nb, f.idx, f.coord, f.pick, f.accept, f._counts):
        h.update(np.ascontiguousarray(a).tobytes())
    return f"{h.hexdigest()[:20]} E {f.energy} t {f.attempts}"


def random_profile(rng, height):
    kind = rng.randrange(3)
    if kind == 0:
        return flat(rng.choice([0.0, 1.0, 3.3, 6.0, 40.0, math.inf]))
    cold = rng.choice([0.0, 0.7, 4.0, 6.0, 50.0])
    hot = rng.choice([0.0, 0.0, 0.5, 6.0])
    if kind == 1:
        return uniform_ramp(cold, rng.choice([0.0, 1e-3, 3.0, 200.0]), hot)
    return moving_front(cold, rng.choice([0.0, 0.003, 0.3, 10.0, 1e4]), rng.choice([0.0, 1e-6, 2.0, 30.0, 1e3]),
                        rng.uniform(-30, height), hot)


def fuzz(attempts):
    rng = random.Random("G47/fuzz")
    done = pieces = 0
    while done < attempts:
        name = rng.choice(sorted(CELLS))
        state = CELLS[name]()
        strip = rng.choice([0.0, 0.0, 0.5, 2.0])
        f = FrontSampler(state, 0.0, seed=f"G47/{done}", seed_strip=strip, rule=rng.choice(["metropolis", "heat_bath"]))
        start_ribbons = R.invariants(R.ribbons(f.faces(), f.periods, f.index_offset))
        held = f.coord[f.frozen == 1].copy()
        for _ in range(rng.randint(1, 6)):
            if rng.random() < 0.7:
                f.begin()
            n = rng.choice([0, 1, 17, f.n, 40 * f.n, 300 * f.n])
            f.run_profile(n, random_profile(rng, f.height))
            pieces += 1
            done += n + 1
            assert f.verify() == f.energy
            assert len(f.bad_edges()) == f.energy == len(f.mismatches_across())
            assert set(np.unique(f.idx)) <= {1, 2, 3, 4}
            assert np.array_equal(f.coord[f.frozen == 1], held)
            assert sum(f.counts.values()) == f.attempts, (f.counts, f.attempts)
        table = R.ribbons(f.faces(), f.periods, f.index_offset)
        assert R.invariants(table) == start_ribbons
        assert sum(r.plus + r.minus for r in table) == f.energy
    print(f"{pieces} pieces, {done} attempts, nothing broken")


def work():
    for name in sorted(CELLS):
        for rule in ("metropolis", "heat_bath"):
            for label, profile in (("flat", flat(2.0)), ("ramp", uniform_ramp(6.0, 150.0)),
                                   ("front", moving_front(6.0, 0.1, 10.0, -8.0)), ("step", moving_front(4.0, 0.05, 0.0, 0.0))):
                f = FrontSampler(CELLS[name](), 0.0, seed=f"G47/{name}", seed_strip=1.0, rule=rule)
                f.run(20)
                f.begin()
                f.run_to(200.0, profile)
                print(f"{label} {name} {rule}: {digest(f)}")


def store(folder):
    from scripts.m8 import common as C
    folder = Path(folder)
    C.RUNS, C.STARTS = folder / "runs", folder / "hot"
    C.HOT, C.HOLD, C.SETTLE = 60, 20, 10
    C.CELLS["tiny"] = ((5, 3), (55, 34))
    specs = [{"cell": "tiny", "hot": k, "seed": f"G47/store/{k}", "kind": kind, "v": 1.0, "w": 10.0, "cold": 6.0}
             for k in range(16) for kind in ("front",)]
    C.run_condition("store", specs, workers=4)


if __name__ == "__main__":
    {"digest": lambda: work(), "fuzz": lambda: fuzz(int(float(sys.argv[2]))), "store": lambda: store(sys.argv[2])}[sys.argv[1]]()
