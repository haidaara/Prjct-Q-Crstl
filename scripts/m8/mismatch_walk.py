"""M8: the diffusion constant of a single mismatch, for the number Pe = v w / (2 D beta_c).

At zero temperature the lowest state of the 9,349-tile cell keeps four mismatches that can never
leave (one ribbon each). They wander by flips that cost nothing. Followed here: every mismatch
that is the only one of its edge family in its run, so that it cannot be mixed up with another.
D across the front at time lag t is <(dy)^2> / (2 t), along it <(dx)^2> / (2 t).

``python scripts/m8/mismatch_walk.py`` writes docs/m8/logs/mismatch_walk.json and .log.
"""
import json
import math
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts.m8 import common as C  # noqa: E402

CHAINS, SWEEPS, BURN = 16, 12000, 2000
LAGS = (1, 3, 10, 30, 100, 300, 1000)


def chain(k):
    f = C.FrontSampler(C.cell("w55").state, 0.0, seed=f"m8/walk/w55/{k}")
    cold = C.flat(math.inf)
    f.run_profile(BURN * f.n, cold)
    periods = np.array(f.periods, dtype=float) @ f._epar
    inverse = np.linalg.inv(periods)
    u = periods[0] / f.breadth
    frame = np.array([u, [-u[1], u[0]]])
    path, families = [], None
    for _ in range(SWEEPS):
        f.run_profile(f.n, cold)
        e = f.bad_edges()
        if len(e) != 4:
            raise RuntimeError("The lowest state has four mismatches on this cell.")
        order = np.argsort(e[:, 1], kind="stable")
        e = e[order]
        if families is None:
            families = e[:, 1].copy()
        if not np.array_equal(families, e[:, 1]):
            raise RuntimeError("The families of the mismatches changed: impossible at this energy.")
        path.append(f.coord[e[:, 0]] @ f._epar + 0.5 * f._epar[e[:, 1]])
    path = np.array(path)
    step = np.diff(path, axis=0)
    step -= np.round(step @ inverse) @ periods          # nearest image
    walk = np.concatenate([np.zeros((1, 4, 2)), np.cumsum(step, axis=0)]) @ frame.T
    single = [i for i in range(4) if list(families).count(families[i]) == 1]
    return [(int(families[i]), walk[:, i]) for i in single], float(np.abs(step[:, single]).max())


def main():
    with Pool(4) as pool:
        done = pool.map(chain, range(CHAINS), chunksize=1)
    walks = [w for ws, _ in done for w in ws]
    lines = [f"Walk of single mismatches at zero temperature, 9,349 tiles: {len(walks)} walks of {SWEEPS} sweeps, "
             f"longest move in a sweep {max(m for _, m in done):.1f} edge lengths",
             "  lag (sweeps) | D along the front | D across the front | typical distance across"]
    out = {}
    for lag in LAGS:
        d = np.array([((w[lag:] - w[:-lag]) ** 2).mean(axis=0) / (2 * lag) for _, w in walks])
        m, e = d.mean(axis=0), d.std(axis=0, ddof=1) / math.sqrt(len(d))
        out[lag] = {"along": [m[0], e[0]], "across": [m[1], e[1]]}
        lines.append(f"  {lag:5d} | {m[0]:.3f}({e[0]:.3f}) | {m[1]:.3f}({e[1]:.3f}) | {math.sqrt(2 * lag * m[1]):.1f}")
    print("\n".join(lines))
    C.LOGS.mkdir(parents=True, exist_ok=True)
    (C.LOGS / "mismatch_walk.log").write_text("\n".join(lines) + "\n")
    (C.LOGS / "mismatch_walk.json").write_text(json.dumps(out, indent=0))


if __name__ == "__main__":
    main()
