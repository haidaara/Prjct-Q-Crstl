"""M8: every production run, part by part. Fixed before the first production run.

``conditions(part)`` returns {condition name: [spec, ...]}. Nothing here depends on a result.
Numbers chosen from pilot runs (seeds "m8/pilot/...") are named in docs/m8/exit-test.md,
Section 1.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

PARTS = ("p1", "p2", "p3", "p4", "p5", "p6", "p7")
DRY = False        # True: a tenth of the runs on pilot seeds and pilot hot starts

SPEEDS = (0.003, 0.01, 0.03, 0.1, 0.3, 1.0, 3.0, 10.0)
RAMP = 10.0                       # width of the ramp in the speed scan
COLD = (6.0, 4.0)                 # freezing and repairing cold side
OTHER_RAMPS = (3.0, 30.0)
RAMP_SPEEDS = (0.01, 0.1)
COLD_SCAN = (2.0, 2.5, 3.0, 3.5, 5.0)     # 4 and 6 come from the speed scan
COLD_SPEEDS = (0.01, 0.1)
OTHER_CELLS = ("w34", "w89", "w145")
SLOWEST = 0.001
RUNS = 40
RUNS_WIDE = 20


def count(n):
    return max(4, n // 10) if DRY else n


def name_of(kind, cell, v, w, cold, rule):
    tail = "" if rule == "metropolis" else "_hb"
    return f"{kind}_{cell}_v{v:g}_w{w:g}_c{cold:g}{tail}"


def specs(part, kind, v, w=RAMP, cold=6.0, cell="w55", rule="metropolis", runs=RUNS):
    name = name_of(kind, cell, v, w, cold, rule)
    seed = f"m8/pilot/dry/{part}/{name}" if DRY else f"m8/{part}/{name}"
    return name, [{"cell": cell, "hot": f"pilot/dry/{k}" if DRY else k, "seed": f"{seed}/{k}", "kind": kind,
                   "v": v, "w": w, "cold": cold, "rule": rule} for k in range(count(runs))]


def conditions(part):
    c = []
    if part == "p1":          # fronts of one ramp width at six speeds, two cold temperatures
        c = [specs(part, "front", v, cold=cold) for cold in COLD for v in SPEEDS]
    elif part == "p2":        # the matched uniform cooling and the instant quench
        c = [specs(part, "uniform", v, cold=cold) for cold in COLD for v in SPEEDS]
        c += [specs(part, "quench", v) for v in SPEEDS]
    elif part == "p3":        # narrower and wider ramps, each with its matched control
        c = [specs(part, kind, v, w=w) for kind in ("front", "uniform") for w in OTHER_RAMPS for v in RAMP_SPEEDS]
        c += [specs(part, "front", v, w=0.0) for v in RAMP_SPEEDS]
    elif part == "p4":        # which cold temperature leaves the best tiling
        c = [specs(part, "front", v, cold=cold) for v in COLD_SPEEDS for cold in COLD_SCAN]
        c += [specs(part, "uniform", v, cold=cold) for v in COLD_SPEEDS for cold in COLD_SCAN]
    elif part == "p5":        # cells of other breadths
        c = [specs(part, kind, v, cell=cell, runs=RUNS if cell == "w34" else RUNS_WIDE)
             for cell in OTHER_CELLS for v in RAMP_SPEEDS for kind in ("front", "uniform")]
    elif part == "p6":        # the heat-bath rule
        c = [specs(part, kind, v, rule="heat_bath") for v in RAMP_SPEEDS for kind in ("front", "uniform")]
    elif part == "p7":        # one still slower front
        c = [specs(part, "front", SLOWEST, cold=cold, runs=RUNS_WIDE) for cold in COLD]
    else:
        raise ValueError(part)
    return dict(c)


def all_conditions():
    out = {}
    for part in PARTS:
        new = conditions(part)
        if set(new) & set(out):
            raise RuntimeError("Two parts share a condition name.")
        out.update(new)
    return out
