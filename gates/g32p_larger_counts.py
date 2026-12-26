"""G32P. Is the count of the two lowest levels within reach on 521 and 1,364 tiles? (gates/protocols/plan-gaps.md)

The law of G32 needs Omega_0 and Omega_1 exactly. G32 has shown that a listing with the ceiling E0 + 2 misses first-level tilings that are reached only through
E0 + 4 (16 of 5,754 on 76 tiles, 224 of 69,812 on 199), so the exact Omega_1 needs the listing up to E0 + 4. Here, with the same program (gates/g32_count.c):
- 521 and 1,364 tiles up to E0 + 4, stopped at two million and at 200,000 states (a state costs seven times more there): the size where it stopped, and what the whole listing would hold, from Omega_1 of the lower
  ceiling and the share of r^2 / 2 (r = Omega_1 / Omega_0; independent excitations) that Omega_2 / Omega_0 had on 29, 76 and 199 tiles;
- 521 tiles up to E0 + 2, complete if below 20 million states: Omega_0, and a lower bound of Omega_1; 1,364 tiles the same, stopped at 200,000.
If the exact listing does not close, the two lines of the gate are recorded as not run (unjudged); nothing is sampled here.

Run:  python gates/g32p_larger_counts.py [WORKERS]
"""
import ctypes
import json
import subprocess
import sys
import tempfile
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from common import RECORDS, ROOT, Gate
from scripts.m5.common import start_state
from src.sampler.fast import FastSampler
from stage4_tools import add_to_record

E0, JOBS = 2, [(521, 4, 20_000_000), (521, 6, 2_000_000), (1364, 4, 200_000), (1364, 6, 200_000)]


def count(job):
    tiles, top, limit = job
    out = Path(tempfile.mkdtemp(prefix="g32p_")) / "count.so"
    subprocess.run(["cc", "-O3", "-DNMAX=2048", "-shared", "-fPIC", "-o", str(out), str(ROOT / "gates" / "g32_count.c")], check=True)
    lib, p, q = ctypes.CDLL(str(out)), *(np.ctypeslib.ndpointer(dtype=t, flags="C_CONTIGUOUS") for t in (np.int32, np.int64))
    lib.g32_count.argtypes = [ctypes.c_int, ctypes.c_int, p, p, p, ctypes.c_int, ctypes.c_longlong, q, q]
    t0, starts = time.process_time(), [FastSampler(start_state(tiles, turned), 1.0, seed="g32") for turned in (False, True)]
    nb, idx, coord = (np.ascontiguousarray(np.stack([getattr(s, a) for s in starts]), dtype=np.int32) for a in ("nb", "idx", "coord"))
    found, fresh = np.zeros(top + 1, dtype=np.int64), np.zeros(2, dtype=np.int64)
    done = lib.g32_count(starts[0].n, 2, nb, idx, coord, top, limit, found, fresh)
    r = {"levels": {str(e): int(k) for e, k in enumerate(found) if k}, "from_each_start": fresh.tolist(), "complete": bool(done), "stopped_at": None if done else int(found.sum()),
         "seconds": round(time.process_time() - t0, 1)}
    print(f"  {tiles} tiles up to energy {top}: {r}", flush=True)
    return f"{tiles} up to {top}", r


if __name__ == "__main__":
    gate = Gate("G32P", "The count of the two lowest levels on 521 and 1,364 tiles")
    with Pool(int(sys.argv[1]) if len(sys.argv) > 1 else 2) as pool:
        got = dict(pool.imap_unordered(count, JOBS))
    old = json.loads((RECORDS / "G32.json").read_text())["counts"]
    share = {}
    for n in (29, 76, 199):
        a, b, c = (old[f"{n} up to 6"]["levels"][str(e)] for e in (2, 4, 6))
        share[n] = c / a / (0.5 * (b / a) ** 2)
    print(f"  Omega_2 / Omega_0 as a share of r^2 / 2: {', '.join(f'{n}: {s:.3f}' for n, s in share.items())}")
    for n in (521, 1364):
        top, low = got[f"{n} up to 6"], got[f"{n} up to 4"]
        name = f"{n} tiles, beta 5, 5.5 and 6: the measured coefficient against the counted one"
        if low["complete"]:
            a, b = low["levels"]["2"], low["levels"]["4"]
            text = f"Omega_0 {a}, Omega_1 at least {b} (r {b / a:.1f}); the listing up to energy 6 would hold about {share[199] * b * b / a / 2:.1e} states"
        else:
            text = f"the listing up to energy 4 was stopped at {low['stopped_at']:,} states, {low['levels']}"
        text += f"; up to energy 6 it was stopped at {top['stopped_at']:,} states, {top['levels']}, {top['seconds']:.0f} s"
        if top["complete"]:
            raise SystemExit(f"{n} tiles: the exact count closed; the sampling of G32 is to be run")
        gate.unjudged(name, "not run: the count is out of reach", text)
    gate.close()
    add_to_record("G32P", counts=got, share_of_independent=share)
