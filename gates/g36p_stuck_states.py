"""G36P. Every stuck state, searched (gates/protocols/plan-gaps.md).

1,000 quenches to zero temperature on 76 tiles and 200 on 199 tiles, seeds gates/G36P/<cell>/<k>: M6's own quench (a random tiling after max(200, N) sweeps at
beta 0, then 8 N sweeps in which no move may raise the energy, compiled Metropolis, stopped at the lowest energy). The lowest energy of each cell is not assumed: it is the
lowest level of the complete count in gates/records/G32.json, printed with M5's record beside it (docs/m5/exit-test.md, part 2). Every end state above it is searched
breadth first through all tilings that moves of no cost reach (gates/g36p_plateau.c, the runner's own; M6 used its own search in Python), up to 2,000,000 of
them, and at each one every flip is tried.
Lines, per cell: no stuck state has a way down, that is no move in its plateau lowers the energy. A plateau of more than 2,000,000 tilings without a lowering move
is unjudged and counted. The search goes on after a lowering move only as far as is needed to report it.
Reported: energies and plateau sizes against M6's (76 tiles: 8 at energy 4 and 32 at energy 6; 199 tiles: 4: 112, 6: 1792, 8: 200, 10: 288 and 6896, 14: 19968), the share
of stuck runs with M6's (48 of 400; 199 tiles as in its log), and a check of the search itself: a plateau must have the same size from three of its other states.

Run:  python gates/g36p_stuck_states.py [WORKERS]        every stuck run: gates/records/logs/plan/G36P.csv
"""
import ctypes
import json
import math
import subprocess
import sys
import tempfile
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from common import ROOT, Gate
from scripts.m5.common import start_state
from scripts.m6.common import hot_sweeps
from src.sampler.fast import FastSampler

RUNS, LIMIT, CAP = {76: 1000, 199: 200}, 2_000_000, 8
COUNTS = json.loads((ROOT / "gates" / "records" / "G32.json").read_text())["counts"]
LOWEST = {n: min(int(e) for e in COUNTS[f"{n} up to 4"]["levels"]) for n in RUNS if COUNTS[f"{n} up to 4"]["complete"]}
TABLE = ROOT / "gates" / "records" / "logs" / "plan" / "G36P.csv"
LIB = None


def library():
    global LIB
    if LIB is None:
        out = Path(tempfile.mkdtemp(prefix="g36p_")) / "plateau.so"
        subprocess.run(["cc", "-O3", "-shared", "-fPIC", "-o", str(out), str(ROOT / "gates" / "g36p_plateau.c")], check=True)
        LIB = ctypes.CDLL(str(out))
        p, q = (np.ctypeslib.ndpointer(dtype=t, flags="C_CONTIGUOUS") for t in (np.int32, np.int64))
        LIB.g36p_plateau.argtypes = [ctypes.c_int, p, p, p, ctypes.c_longlong, ctypes.c_int, q, ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int)]
        LIB.g36p_plateau.restype = ctypes.c_longlong
    return LIB


def plateau(s, limit=LIMIT, stop=True):
    """(states, moves that lower, breadth-first place of the first, largest distance, complete) of the sampler's tiling."""
    a = [np.array(x, dtype=np.int32, order="C").reshape(-1) for x in (s.nb, s.idx, s.coord)]
    before, low, steps, whole = [x.copy() for x in a], np.zeros(2, dtype=np.int64), ctypes.c_int(), ctypes.c_int()
    size = library().g36p_plateau(s.n, *a, limit, int(stop), low, ctypes.byref(steps), ctypes.byref(whole))
    if any((x != y).any() for x, y in zip(a, before)):
        raise AssertionError("the search did not bring the tiling back")
    return size, int(low[0]), int(low[1]), steps.value, bool(whole.value)


def quench(job):
    tiles, k = job
    s = FastSampler(start_state(tiles), 0.0, seed=f"gates/G36P/{tiles}/{k}")
    s.run(hot_sweeps(tiles))
    s.set_beta(math.inf)
    end = s.attempts + CAP * tiles * s.n
    while s.energy > LOWEST[tiles] and s.run_until(s.energy - 1, end - s.attempts):
        pass
    if s.verify() != s.energy:
        raise AssertionError("energy recount failed")
    if s.energy < LOWEST[tiles]:
        raise AssertionError(f"energy {s.energy} below the lowest of the exact count")
    if s.energy == LOWEST[tiles]:
        return tiles, k, int(s.energy), None, None
    found, again = plateau(s), None
    if found[4]:                                                             # the same plateau from other states of it: moves of no cost only
        again = []
        for _ in range(3):
            s.run(50)
            again.append(plateau(s)[0] if s.energy > LOWEST[tiles] else -1)
    return tiles, k, int(s.energy), found, again


def main(workers):
    g, rows = Gate("G36P", "Every stuck state searched for a way down"), []
    library()
    m5 = " ".join((ROOT / "docs/m5/exit-test.md").read_text().split())
    at = m5.index("The lowest energy is 2")
    print(f"  lowest energy by the complete count of G32: {LOWEST}; levels {', '.join(f'{n}: ' + str(COUNTS[f'{n} up to 4']['levels']) for n in RUNS)}; docs/m5/exit-test.md: \"{m5[at:at + 60]}..\"")
    jobs = [(n, k) for n, m in RUNS.items() for k in range(m)]
    with Pool(workers) as pool:
        for i, r in enumerate(pool.imap_unordered(quench, jobs, chunksize=1), 1):
            rows.append(r)
            if i % 100 == 0:
                print(f"  {i} of {len(jobs)} quenches", flush=True)
    rows.sort(key=lambda r: r[:2])
    TABLE.parent.mkdir(parents=True, exist_ok=True)
    TABLE.write_text("tiles,run,energy,states of the plateau,lowering moves,first of them at state,largest distance,complete,size from three other states\n"
                     + "\n".join(f"{n},{k},{e},{','.join(str(x) for x in f)},{' '.join(map(str, again or []))}" for n, k, e, f, again in rows if f) + "\n")
    for n, m in RUNS.items():
        stuck = [r for r in rows if r[0] == n and r[3]]
        down, open_ = [r for r in stuck if r[3][1]], [r for r in stuck if not r[3][1] and not r[3][4]]
        sizes = Counter((r[2], r[3][0]) for r in stuck if r[3][4])
        text = f"{len(stuck)} of {m} runs stuck ({len(stuck) / m:.3f}); a way down in {len(down)}; plateau above {LIMIT:,} states in {len(open_)}"
        if open_ and not down:
            g.unjudged(f"{n} tiles, no stuck state has a way down", f"{len(open_)} plateaus not listed to the end", text)
        else:
            g.line(f"{n} tiles, no stuck state has a way down", not down, text)
        print(f"  {n} tiles, energy, size of the plateau: runs  " + "; ".join(f"{e}, {s}: {c}" for (e, s), c in sorted(sizes.items())))
        print(f"  {n} tiles, energies of the stuck runs: {dict(sorted(Counter(r[2] for r in stuck).items()))}")
        differ = [r[1] for r in stuck if r[4] and any(x != r[3][0] for x in r[4])]
        g.line(f"{n} tiles, the search finds the same plateau from three other states of it", not differ, f"{sum(bool(r[4]) for r in stuck)} plateaus; different in runs {differ[:10] or 'none'}")
    g.close()


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 4)
