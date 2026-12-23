"""G26 (child). Runs one job with the kernel of the tree it stands in (cwd = that tree).

  python gates/g26_child.py '<json job>'      prints one JSON line
Job kinds: "states" (29-tile cell: how often each listed state is met), "chain521", "energy76".
"""
import json
import math
import os
import sys
from collections import Counter
from pathlib import Path

os.environ["OMP_NUM_THREADS"] = os.environ["OPENBLAS_NUM_THREADS"] = "1"
TREE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(TREE), str(TREE / "gates")]

import g18_exact_counts as G  # noqa: E402
import stage3_chains as S  # noqa: E402
import src.sampler.fast as fast  # noqa: E402
from scripts.m5.common import run_chain  # noqa: E402
from scripts.m5.production import chain_settings, load_times  # noqa: E402
from src.lattice.shift import state_key  # noqa: E402
from src.sampler import errors  # noqa: E402
from src.sampler.metropolis import MetropolisSampler  # noqa: E402

assert Path(fast.__file__).resolve().is_relative_to(TREE)


def states(job):
    beta = job["beta"]
    lst = G.listing("cell29")
    spacing = math.ceil(5 * S.exact_values("cell29", beta)["tau_slow"])
    if job["generator"] in ("mt19937", "pcg64"):
        s = MetropolisSampler(S.start("cell29").copy(), G.FOUR, beta, seed=job["seed"], generator=job["generator"])
        name = lambda: state_key(s.state)  # noqa: E731
    else:
        s = fast.FastSampler(S.start("cell29"), beta, seed=job["seed"])
        name = lambda: state_key(s.to_state())  # noqa: E731
    s.run(4 * spacing)
    met = Counter()
    for _ in range(job["count"]):
        s.run(spacing)
        met[lst.index[name()]] += 1             # a state outside the list raises KeyError
    s.verify()
    return {"spacing": spacing, "met": list(met.items())}


def m5_chain(tiles, job):
    set_ = chain_settings(tiles, job["beta"], job["k"] % 8, load_times())       # M5's length and starts
    set_["seed"] = job["seed"]
    return run_chain(**set_, store=False)


def chain521(job):
    c = m5_chain(521, job)
    return {"energy": float(c["E"].mean()) / 521, "c": errors.specific_heat(list(c["E"]), job["beta"], 521)[0],
            "W2": float(c["W2"].mean()), "index": float(c["index"].mean())}


def energy76(job):
    return {"E": [int(e) for e in m5_chain(76, job)["E"]]}


if __name__ == "__main__":
    job = json.loads(sys.argv[1])
    print(json.dumps({"states": states, "chain521": chain521, "energy76": energy76}[job["kind"]](job)))
