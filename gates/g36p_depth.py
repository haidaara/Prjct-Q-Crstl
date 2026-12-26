"""G36P, follow-up asked by the gates thread on 25 December 2026, 19:55 UTC, reported and not a line: how deep are the traps of G36P?

Depth of a trap: the least height above its energy that a way to a lower energy must reach. M6 judged its criterion 1.4 (a way out that climbs by 2 at most) on 48 traps of 76 tiles, none of
which stood at energy 12; G36P found two there, and five above energy 6 on 199 tiles. Here all 168 traps of G36P are searched: gates/g36p_depth.c lists, breadth first, every
tiling that flips reach within a rise of 2, then of 4, 6 .. (the energy of a periodic cell is even), until one lies below the trap. G36P has shown that no trap has a way down
without rising, so a way found within 2 gives a depth of exactly 2. The way is then gone flip by flip in Python and the energy of every tiling on it counted by the M3 energy
of the core (src/energy/matching_rules.py), not by the kernel that found it.

Run:  python gates/g36p_depth.py [WORKERS]        gates/records/logs/plan/G36P_depth.csv
"""
import csv
import ctypes
import math
import subprocess
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path

import numpy as np

from common import ROOT
from g36p_stuck_states import CAP, LOWEST, TABLE
from m8_tools import run_all
from scripts.m5.common import start_state
from scripts.m6.common import hot_sweeps
from src.energy.matching_rules import MatchingRuleEnergy
from src.sampler.fast import FastSampler

LIMIT, ROOM = 20_000_000, 10_000
LIB = None


def library():
    global LIB
    if LIB is None:
        out = Path(tempfile.mkdtemp(prefix="g36pd_")) / "depth.so"
        subprocess.run(["cc", "-O3", "-shared", "-fPIC", "-o", str(out), str(ROOT / "gates" / "g36p_depth.c")], check=True)
        LIB = ctypes.CDLL(str(out))
        p = np.ctypeslib.ndpointer(dtype=np.int32, flags="C_CONTIGUOUS")
        LIB.g36p_way_out.argtypes = [ctypes.c_int, p, p, p, ctypes.c_int, ctypes.c_longlong, p, ctypes.c_int, ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int)]
        LIB.g36p_way_out.restype = ctypes.c_longlong
    return LIB


def trap(job):
    """The end state of the quench, made again from its seed as in G36P, and the least rise of a way out."""
    tiles, k, energy, size = job
    s = FastSampler(start_state(tiles), 0.0, seed=f"gates/G36P/{tiles}/{k}")
    s.run(hot_sweeps(tiles))
    s.set_beta(math.inf)
    end = s.attempts + CAP * tiles * s.n
    while s.energy > LOWEST[tiles] and s.run_until(s.energy - 1, end - s.attempts):
        pass
    if s.energy != energy:
        raise AssertionError(f"{tiles} {k}: energy {s.energy}, G36P had {energy}")
    tale, rise = [], 0
    while True:
        a, out = [np.array(x, dtype=np.int32, order="C").reshape(-1) for x in (s.nb, s.idx, s.coord)], np.zeros(ROOM, dtype=np.int32)
        length, whole = ctypes.c_int(), ctypes.c_int()
        seen = library().g36p_way_out(s.n, *a, rise, LIMIT, out, ROOM, ctypes.byref(length), ctypes.byref(whole))
        tale.append((rise, int(seen), bool(whole.value)))
        if length.value > 0 or not whole.value:
            break
        rise += 2
    if tale[0] != (0, size, True):
        raise AssertionError(f"{tiles} {k}: plateau {tale[0]}, G36P had {size}")
    heights = []
    if length.value > 0:                                                     # the way gone again, every energy counted by the core
        count = MatchingRuleEnergy.four_level()
        for v in out[:length.value]:
            s.flip(int(v))
            heights.append(int(round(count.total(s.to_state()))) - energy)
    return tiles, k, energy, size, rise if heights else None, length.value, tale, heights


def one(job):
    """``trap`` with its answer kept in data/gates/g36p_depth.jsonl, so that a run that is cut goes on where it stopped."""
    t0 = time.time()
    return {"seed": job["seed"], "found": trap(tuple(job["trap"])), "seconds": round(time.time() - t0, 1)}


def main(workers):
    rows = list(csv.DictReader(TABLE.open()))
    jobs = sorted(((int(r["tiles"]), int(r["run"]), int(r["energy"]), int(r["states of the plateau"])) for r in rows), key=lambda j: -j[3])
    library()
    done = sorted((tuple(x["found"]) for x in run_all(one, [{"seed": f"{j[0]}/{j[1]}", "trap": list(j)} for j in jobs], ROOT / "data" / "gates" / "g36p_depth.jsonl", workers)), key=lambda r: r[:2])
    for r in done:
        if r[2] > 6:
            print(f"  {r[0]} tiles, run {r[1]}, energy {r[2]}, plateau {r[3]}: tilings listed within a rise of " + ", ".join(f"{a}: {b}{'' if c else ' (stopped)'}" for a, b, c in r[6])
                  + f"; the way has {r[5]} flips, heights by the core's energy {r[7]}", flush=True)
    wrong = [r[:2] for r in done if r[7] and (max(r[7]) != r[4] or min(r[7][:-1], default=0) < 0 or r[7][-1] >= 0)]
    TABLE.with_name("G36P_depth.csv").write_text("tiles,run,energy,states of the plateau,depth,flips of the way,tilings seen within the rise,heights along the way\n" + "\n".join(
        f"{n},{k},{e},{size},{depth},{m},{tale[-1][1]},{' '.join(map(str, heights))}" for n, k, e, size, depth, m, tale, heights in done) + "\n")
    for n in sorted({r[0] for r in done}):
        for key, c in sorted(Counter((r[2], r[3], r[4]) for r in done if r[0] == n).items(), key=str):
            ways = [r[5] for r in done if r[0] == n and (r[2], r[3], r[4]) == key]
            print(f"  {n} tiles, energy {key[0]}, plateau of {key[1]}: {c} traps, depth {key[2] if key[2] is not None else 'not found within the limit'}, ways of {min(ways)} to {max(ways)} flips")
    print(f"{len(done)} traps; depths {dict(Counter(r[4] for r in done))}; ways whose heights by the core's energy do not fit: {wrong or 'none'}")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 3)
