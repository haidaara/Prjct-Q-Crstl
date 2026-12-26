"""G56. A wider pinned strip and a taller cell (gates/protocols/m8.md): front and matched uniform cooling at v = 0.1, w = 10,
cold side 6, 40 runs each, through M8's own runner.
  strip8   w55 with a strip of half width 8 (mismatches closer than 11 to the seed line left out), hot starts of 72,000 sweeps
  tall     periods (21, 13) along and (89, 55) across (15,127 tiles, height 222.5), strip 4, hot starts of 190,000 sweeps
Hot starts: gates/m8_hot_starts.py, sets strip and tall. Seeds of the runs: gates/m8/G56/<set>/<kind>/<k>.
Lines: density near and mid for Y from 38 to 68, and the ratio front / uniform (near, front at the same Y, uniform at
readings 0 to 9), each over the production value of w55 "within 10% beyond three standard errors". Set and production are
independent samples; each ratio front / uniform has its jackknife error over its own pairs.
Beside each line (gates thread, 17:27 UTC, 25 December 2026, after the lines had passed; no line changes): three errors, and the difference they do not exclude.

Run:  python gates/g56_geometry.py run [WORKERS [SETS]] | close          (SETS: strip8,tall; one of them alone for another machine)
"""
import math
import sys

import m8_hot_starts as H
import m8_tools as T
from common import Gate

OUT = T.STORE / "G56"
SETS = {"strip8": ("w55", 8.0, "strip"), "tall": ("tall", 4.0, "tall")}
KINDS = ("front", "uniform")
READ = dict(first=38, last=68)


def module(which):
    cell, strip, starts = SETS[which]
    return T.production(hot=lambda name, k: H.path(starts, k), strip=strip, cells={"tall": H.TALL})


def one(spec):
    return one.module.one_run(spec)


def jobs(which, kind):
    return [{"cell": SETS[which][0], "hot": k, "seed": f"gates/m8/G56/{which}/{kind}/{k}", "kind": kind, "v": 0.1, "w": 10.0,
             "cold": 6.0, "rule": "metropolis"} for k in range(T.RUNS)]


def run(workers, sets=tuple(SETS)):
    for which in sets:
        one.module = module(which)
        one.module.cell(SETS[which][0])
        for kind in KINDS:
            rows = T.run_all(one, jobs(which, kind), OUT / f"{which}_{kind}.jsonl", workers, progress=False)
            print(which, kind, len(rows), "runs; checks broken in", [r["seed"] for r in rows if not all(r["checks"].values())],
                  "; seconds", sum(r["seconds"] for r in rows), flush=True)


def quantities(front, uniform, g, strip):
    near = [T.front_zone(r, g, T.NEAR, strip=strip, **READ) for r in front]
    mid = [T.front_zone(r, g, T.MID, strip=strip, **READ) for r in front]
    ratio = T.paired_ratio(near, [T.control_zone(r, g, T.NEAR) for r in uniform])
    return {"density near": T.mean_error(near), "density mid": T.mean_error(mid), "front / uniform near": ratio}


def close():
    gate = Gate("G56", "The geometry does not decide")
    base = quantities(T.stored("front_w55_v0.1_w10_c6"), T.stored("uniform_w55_v0.1_w10_c6"), T.geometry(T.production()), 4)
    for which, (cell, strip, _) in SETS.items():
        rows = {kind: T.run_all(None, jobs(which, kind), OUT / f"{which}_{kind}.jsonl", 1) for kind in KINDS}
        mine = quantities(rows["front"], rows["uniform"], T.geometry(module(which), cell), strip)
        for what, (x, dx) in mine.items():
            y, dy = base[what]
            ratio, error = x / y, x / y * math.hypot(dx / x, dy / y)
            gate.line(f"{which}: {what}", T.within(ratio, error, 0.10), f"{x:.4g}({dx:.2g}) against {y:.4g}({dy:.2g}): ratio {ratio:.3f}({error:.3f}); three errors {3 * error:.0%}, "
                      f"not excluded by them: a difference of {abs(ratio - 1) + 3 * error:.0%}")
    gate.close()


if __name__ == "__main__":
    if sys.argv[1] == "run":
        run(int(sys.argv[2]) if len(sys.argv) > 2 else 4, *([sys.argv[3].split(",")] if len(sys.argv) > 3 else []))
    else:
        close()
