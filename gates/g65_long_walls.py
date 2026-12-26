"""G65. M9's hot starts (gates/protocols/m9.md).

A. G53 is closed without a finding of class S1 that is still open: read by the gates thread from gates/records/G53.json; here only the
   record's lines are printed.
B. Walls that fit stand in place during the hot start, which M8 never had. For ``pore_fit`` and ``pin_fit`` 20 hot starts of 288,000
   sweeps at beta 0 (M9: 72,000), seeds gates/m9/G65/hot/<kind>/<k>, obstacle at place k (M9's). Then M9's own runner (common.one_run) with the spec of part c and
   seeds gates/m9/G65/run/<kind>/<k>. Against M9's store (runs of the same condition): mismatches after settling, at the first reading and
   at the end of the hold; Welch, p > 0.001: 4 lines. Beside: the energy of the hot starts and the drift of both halves.
   A line that misses is made again with fresh seeds and four times the runs only if the gates thread says so.
G65b (gates thread, 25 December 2026, 22:08 UTC, 06d4ce a9490de, after B had passed with p = 0.005 at the first reading of pin_fit; fixed before it runs, not needed for the verdict, judged alone):
   40 further hot starts of 288,000 sweeps for pin_fit, k = 20 to 59, same seed rule, obstacle at place k (M9's rule for the place; production stops at 39), the first reading and the end of the hold
   against production, Welch, p > 0.001.

Run:  python gates/g65_long_walls.py hot [WORKERS]
      python gates/g65_long_walls.py run [WORKERS]
      python gates/g65_long_walls.py close FOLDER_OF_M9S_RUNS
      python gates/g65_long_walls.py part_b [WORKERS]                then  closeb FOLDER_OF_M9S_RUNS
"""
import json
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

import m8_tools as T
from common import P_LINE, Gate

from scripts.m9 import common as C
from scripts.m9 import parts as P
from src.sampler.fast.arrival import ArrivalSampler

OUT, FURTHER = T.ROOT / "data" / "gates" / "m9" / "G65", range(20, 60)
KINDS, STARTS, SWEEPS = ("pore", "pin"), 20, 288_000


def specs(kind):
    """M9's specs of the condition with seeds of the gate."""
    found = P.conditions("c")[f"{kind}_fit"][:STARTS]
    if [s["hot"] for s in found] != list(range(STARTS)) or any(s["wall"] != "fit" or s["kind"] != kind for s in found):
        raise SystemExit(f"The condition {kind}_fit is not what this script expects.")
    return [{**s, "seed": f"gates/m9/G65/run/{kind}/{k}"} for k, s in enumerate(found)]


def further():
    """The 40 specs of G65b."""
    first = specs("pin")[0]
    return [{**first, "hot": k, "place": k, "seed": f"gates/m9/G65/run/pin/{k}"} for k in FURTHER]


def hot(job):
    kind, k = job
    C.STARTS = OUT / "hot"
    form = tuple(specs(kind)[0]["form"])
    path = C.hot_path(k, (kind, *form))
    if path.exists():
        return kind, k, None, 0.0
    t0 = time.time()
    s = ArrivalSampler(C.fit_layout(k, kind, form)[0], 0.0, seed=f"gates/m9/G65/hot/{kind}/{k}")
    s.run_plain(SWEEPS * s.n)
    if s.verify() != s.energy:
        raise AssertionError(f"{kind} {k}: the energy does not add up.")
    C._save(path, s)
    return kind, k, s.energy, time.time() - t0


def one(spec):
    C.STARTS = OUT / "hot"
    if not C.hot_path(spec["hot"], (spec["kind"], *spec["form"])).exists():
        raise FileNotFoundError("Make the hot starts first.")
    return C.one_run(spec)


def close(theirs, part=""):
    g = Gate("G65" + part, "M9's hot starts with a fitting wall" + (", 40 further ones for the pin" if part else ""))
    if not part:
        record = json.loads((T.ROOT / "gates" / "records" / "G53.json").read_text())
        print("A, G53 (judged by the gates thread):", json.dumps(record)[:1500])
    for kind in KINDS if not part else ("pin",):
        name = f"{kind}_fit"
        mine = [json.loads(x) for x in (OUT / f"{name}{'_' * bool(part)}{part}.jsonl").read_text().splitlines()]
        prod = [json.loads(x) for x in (theirs / f"{name}.jsonl").read_text().splitlines()]
        if len({r["seed"] for r in mine}) != len(mine) or len(mine) != (len(FURTHER) if part else STARTS) or len({r["seed"] for r in prod}) != len(prod):
            raise SystemExit(f"{name}: {len(mine)} runs of the gate, {len(prod)} of production.")
        for what, at in (("at the first reading", 0), ("at the end of the hold", -1)):
            a, b = ([r["hold"][at]["settled"] for r in x] for x in (mine, prod))
            p = T.welch(a, b)
            g.line(f"B {name}, mismatches after settling {what}", p > P_LINE,
                   f"{len(a)} runs from 288,000 sweeps {np.mean(a):.2f}({np.std(a, ddof=1) / len(a) ** 0.5:.2f}), {len(b)} of production "
                   f"{np.mean(b):.2f}({np.std(b, ddof=1) / len(b) ** 0.5:.2f}), Welch p = {p:.3g}")
            print("   ", sorted(a), sorted(b))
        a, b = ([r["hot_energy"] for r in x] for x in (mine, prod))
        print(f"  {name}: energy of the hot starts {np.mean(a):.1f} and {np.mean(b):.1f}, Welch p = {T.welch(a, b):.3g}")
        place = [[r["position_hot"] for r in x] for x in (mine, prod)]
        print(f"  {name}: place of the tiling relative to the wall at the start, mean square {np.mean(np.square(place[0])):.4f} and {np.mean(np.square(place[1])):.4f}")
    g.close()


if __name__ == "__main__":
    what, workers = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[1][:5] != "close" else 4
    if what in ("close", "closeb"):
        close(Path(sys.argv[2]), what[5:])
    elif what == "part_b":
        with Pool(workers) as pool:
            for kind, k, energy, seconds in pool.imap_unordered(hot, [("pin", k) for k in FURTHER]):
                print(f"{kind} {k}: energy {energy}, {seconds:.0f} s", flush=True)
        T.run_all(one, further(), OUT / "pin_fit_b.jsonl", workers)
    elif what == "hot":
        with Pool(workers) as pool:
            for kind, k, energy, seconds in pool.imap_unordered(hot, [(kind, k) for k in range(STARTS) for kind in KINDS]):
                print(f"{kind} {k}: energy {energy}, {seconds:.0f} s", flush=True)
    else:
        for kind in KINDS:
            T.run_all(one, specs(kind), OUT / f"{kind}_fit.jsonl", workers)
