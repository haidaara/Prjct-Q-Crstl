"""G66. The bent front built a second way (gates/protocols/m9.md): M7's OpenSampler with zones, M9's code neither in the moves nor in the
way of the front.

Layouts: the first 40 of the condition ``pore`` of M9's part c: hot start k (M9's store), disc of radius 6 at place k, wall cut from the hot
tiling. Front v = 0.3, ramp 10, cold side 4, hot side 0, cold end from -6 until it has passed every place.
  stair   way of every vertex by the runner's closed formula (g62_front_way.disc); zone = its whole part; made anew after every piece of 1 / (8 v)
          sweeps; inverse temperature of a zone = the profile at its middle and at the middle of the piece; OpenSampler.run_plain.
  front   ArrivalSampler.run_to on the same tiling with M9's map.
Seeds gates/m9/G66/<how>/<k>. Then in both 300 sweeps at zero temperature by OpenSampler.advance. Read: mismatches; sum of |net| over all pieces;
mismatches at most 8 edge lengths from the disc; the floor.
Lines: each of the first three, mean of stair over mean of front within 5% beyond three standard errors (jackknife over the layouts, paired); the floor of
every layout is the same number in both.

Second part, G66b (gates thread, 25 December 2026, 20:54 UTC, after the first part had passed with two lines without strength; fixed before it runs, judged alone, not pooled): 120
further layouts, k = 40 to 159, hot start k mod 40, places from M9's seeds as before, seeds gates/m9/G66b/<how>/<k>; the same four lines, errors by a jackknife that leaves out the
layouts of one hot start together. If it fails a line, G66 fails in that line.

Run:  python gates/g66_bent_staircase.py run HOT_FOLDER [WORKERS]          (or runb)
      python gates/g66_bent_staircase.py close                              (or closeb)
"""
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

import m8_tools as T
import g62_front_way as W
from common import Gate

from scripts.m9 import common as C
from src.lattice.arrival import arrival_map
from src.sampler.fast.arrival import ArrivalSampler
from src.sampler.fast.front import moving_front
from src.sampler.fast.open import OpenSampler

OUT = T.ROOT / "data" / "gates" / "m9" / "G66"
V, RAMP, COLD, START, RADIUS, PIECES, SETTLE, NEAR = 0.3, 10.0, 4.0, -6.0, 6.0, 8, 300, 8.0
QUANTITIES = ("mismatches", "unpaired", "near the wall")
LAYOUTS = {"": range(40), "b": range(40, 160)}


def carry(s, state, make, beta, seed):
    """A sampler of another kind with the tiling of ``s``; ``state``: the layout both were made from."""
    new = make(state, beta, seed=seed)
    for name in ("nb", "sect", "idx", "coord"):
        getattr(new, name)[:] = getattr(s, name)
    new.energy = s.energy
    new.set_zones(new.zone, new.beta)
    new.verify()
    return new


def staircase(s, along, last):
    pieces = math.ceil(PIECES * (last - START))
    total, first = round((last - START) / V * s.n), s.time
    for i in range(pieces):
        way = W.disc(*W.seen_from(s.coord @ W.E, along), RADIUS)[0]
        zone = np.floor(way).astype(np.int32)
        y_cold = START + (i + 0.5) / PIECES
        middle = np.arange(int(zone.max()) + 1) + 0.5
        s.set_zones(zone, [float(b) for b in COLD * np.clip((y_cold + RAMP - middle) / RAMP, 0.0, 1.0)])
        s.run_plain(min(round((i + 1) / (PIECES * V) * s.n), total) - (s.time - first))
    assert s.time - first == total


def one(job):
    t0, k = time.time(), job["layout"]
    C.STARTS = Path(job["hot"])
    if not C.hot_path(k % 40).exists():
        raise FileNotFoundError(C.hot_path(k % 40))
    state, shape = C.place_obstacle(C.hot_clean(k % 40), ("disc", RADIUS), "pore", C.number(f"m9/place/{k}"))
    along = float(np.array(shape[1:3]) @ W.CELL @ W.ALONG)
    grid = np.stack(np.meshgrid(np.linspace(-1, 1, 81) * RADIUS, np.linspace(0.0, W.HEIGHT / 2 - W.AWAY, 200)), -1).reshape(-1, 2)
    last = float(W.disc(grid[:, 0], grid[:, 1], grid[:, 1] + W.AWAY, RADIUS)[0].max())           # the last place the cold end comes to
    if job["how"] == "stair":
        s = OpenSampler(state, 0.0, seed=job["seed"])
        staircase(s, along, last)
    else:
        s = ArrivalSampler(state, 0.0, seed=job["seed"], arrival=arrival_map(state.periods, "bent", shape))
        s.begin()
        s.run_to((last - START) / V, moving_front(COLD, V, RAMP, start=START))
    after = s.energy
    cold = carry(s, state, OpenSampler, math.inf, job["seed"] + "/settle")
    cold.advance(SETTLE * cold.n)
    pieces = carry(cold, state, ArrivalSampler, math.inf, "read").pieces()
    x, y, _ = W.seen_from(cold.bad_edge_points(), along)
    far = np.hypot(x, y) - RADIUS
    return {**job, "mismatches": cold.energy, "unpaired": sum(abs(p.net) for p in pieces), "near the wall": int((far <= NEAR).sum()),
            "floor": sum(p.least for p in pieces), "after the front": after, "last": last, "seconds": round(time.time() - t0, 1)}


def jobs(how, hot, part):
    return [{"seed": f"gates/m9/G66{part}/{how}/{k}", "layout": k, "how": how, "hot": str(hot)} for k in LAYOUTS[part]]


def close(part):
    rows = {how: sorted((json.loads(x) for x in (OUT / f"{how}{part}.jsonl").read_text().splitlines()), key=lambda r: r["layout"]) for how in ("stair", "front")}
    if any([r["layout"] for r in x] != list(LAYOUTS[part]) for x in rows.values()):
        raise SystemExit("Not all runs are there.")
    g = Gate(f"G66{part}", "The bent front from the older sampler's zones against M9's sampler" + (", 120 further layouts" if part else ""))
    start = np.array(LAYOUTS[part]) % 40                                     # the layouts of one hot start are left out together
    for q in QUANTITIES:
        a, b = (np.array([r[q] for r in rows[how]], dtype=float) for how in ("stair", "front"))
        ratio = a.mean() / b.mean()
        parts = np.array([a[start != h].sum() / b[start != h].sum() for h in range(40)])
        err = math.sqrt(39 / 40 * ((parts - parts.mean()) ** 2).sum())
        g.line(f"{q}: within 5%", abs(ratio - 1) - 3 * err <= 0.05,
               f"stair {a.mean():.2f}, front {b.mean():.2f} per tiling; ratio {ratio:.4f}({err:.4f}); three errors {'above' if 3 * err > 0.05 else 'within'} the band")
    a, b = ([r["floor"] for r in rows[how]] for how in ("stair", "front"))
    g.line("the floor of every layout is one number", a == b, f"{len(a)} layouts, floors from {min(a)} to {max(a)}, different in {sum(x != y for x, y in zip(a, b))}")
    g.close()


if __name__ == "__main__":
    what, part = sys.argv[1].removesuffix("b"), "b" if sys.argv[1].endswith("b") else ""
    if what == "close":
        close(part)
    else:
        for how in ("stair", "front"):
            T.run_all(one, jobs(how, Path(sys.argv[2]), part), OUT / f"{how}{part}.jsonl", int(sys.argv[3]) if len(sys.argv) > 3 else 4)
