"""M8 follow-up on criterion 3.1, which failed (docs/m8/exit-test.md, Section 5). Lines and runs fixed and
committed before the first of its runs.

Reading the failed criterion again (after_the_fact.py) gave a reason: a ramp of width 30 reaches its mirror
image at Y = 38.75, so most of its readings were taken when no hot tiling was left. This program tests the
reason with new hot starts and new random numbers, and reads every front only while the hot part is
still there: Y = 30 to 37 edge lengths.

Runs: the 12 conditions of 3.1 (cold side 6; ramp 10 at eight speeds, ramps 3 and 30 at v = 0.01 and 0.1), front
and matched uniform cooling, 40 new hot starts "pe-0" to "pe-39" of 72,000 sweeps, seeds
"m8/followup/pe/<condition>/<k>". A front stops at Y = 38, a control 10 / v sweeps after its cooling.

F1  The ratio front / uniform just behind the front (0 to 10) falls with Pe: rank correlation at most -0.8 over
    the 12 conditions (the line of 3.1, unchanged).
F2  Conditions of equal Pe and different ramp width agree within three standard errors: (v 0.003, w 10) with
    (0.01, 3); (0.03, 10), (0.01, 30) and (0.1, 3) with each other; (0.3, 10) with (0.1, 30): five comparisons. The
    log prints the largest difference that each could have missed.
Reported: the same with the control read at the place of the front (y from 20 to 38) in place of the whole free part.

  python scripts/m8/followup_pe.py            log and numbers in docs/m8/logs/followup_pe.*
"""
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts.m8 import common as C  # noqa: E402
from scripts.m8 import exit_test as X  # noqa: E402
from scripts.m8 import parts as P  # noqa: E402
from src.sampler.fast.front import moving_front, uniform_ramp  # noqa: E402

LAST = 38                 # a front is read at every whole Y up to here
FIRST = 30
STARTS = 40
CONDITIONS = [(v, P.RAMP) for v in P.SPEEDS] + [(v, w) for w in (3.0, 30.0) for v in P.RAMP_SPEEDS]
EQUAL = (((0.003, 10.0), (0.01, 3.0)), ((0.03, 10.0), (0.01, 30.0)), ((0.03, 10.0), (0.1, 3.0)), ((0.01, 30.0), (0.1, 3.0)), ((0.3, 10.0), (0.1, 30.0)))
PLACE = (20.0, 38.0)      # where the bins 0 to 10 of a front lie while Y goes from 30 to 37


def short_run(spec):
    """The beginning of common.one_run, with the same reading times; the control is read by place too."""
    t0 = time.time()
    c = C.cell(spec["cell"])
    f = C.load_hot(spec["cell"], spec["hot"], spec["seed"])
    v, w, cold = float(spec["v"]), float(spec["w"]), float(spec["cold"])
    edge = C.STRIP + C.MARGIN
    out = {"seed": spec["seed"], "hot": spec["hot"]}
    f.begin()
    if spec["kind"] == "front":
        profile, behind = moving_front(cold, v, w, start=C.STRIP - w), []
        for j in range(1, int(LAST - C.STRIP)):
            f.run_to((C.STRIP + j - (C.STRIP - w)) / v, profile)
            y = f.mismatches_across()
            d = C.STRIP + j - y[y > edge]
            behind.append(np.bincount(np.floor(d[d >= 0]).astype(int), minlength=1).tolist())
        out["behind"] = behind
    else:
        theta = w / v
        profile, inside, place = uniform_ramp(cold, theta), [], []
        for j in range(10):
            f.run_to(theta + (j + 0.5) / v, profile)
            y = f.mismatches_across()
            inside.append(int((y > edge).sum()))
            place.append(int(((y >= PLACE[0]) & (y < PLACE[1])).sum()))
        out["inside"], out["place"] = inside, place
    out["recount"] = bool(f.verify() == f.energy)
    out["strip"] = bool(np.array_equal(f.coord[f.frozen == 1], c.held))
    out["seconds"] = round(time.time() - t0, 2)
    return out


def specs(kind, v, w):
    name = f"{kind}_v{v:g}_w{w:g}"
    return f"followup_pe_{name}", [{"cell": "w55", "hot": f"pe-{k}", "seed": f"m8/followup/pe/{name}/{k}", "kind": kind,
                                    "v": v, "w": w, "cold": 6.0} for k in range(STARTS)]


def place_density(run):
    c = C.cell("w55")
    return float(np.mean(run["place"]) / (2 * c.breadth * c.density / 1000.0 * (PLACE[1] - PLACE[0])))


def main():
    lines, out = [], {}

    def say(text=""):
        print(text, flush=True)
        lines.append(text)
    C.hot_starts([("w55", f"pe-{k}") for k in range(STARTS)])
    runs = {(kind, v, w): C.run_condition(*specs(kind, v, w), runner=short_run) for v, w in CONDITIONS for kind in ("front", "uniform")}
    say("M8 follow-up on criterion 3.1 (docs/m8/exit-test.md, Section 5): fronts read only while a hot part is left, Y = 30 to 37")
    good = sum(r["recount"] and r["strip"] for rs in runs.values() for r in rs)
    total = sum(len(rs) for rs in runs.values())
    say(f"  energy recounted and strip in place in {good} of {total} runs")
    say("   v       w    Pe      front        uniform      ratio         uniform at the same place   ratio")
    table, same = {}, {}
    for v, w in sorted(CONDITIONS, key=lambda c: (c[0] * c[1], c[1])):
        f = [X.density(r, "w55", X.NEAR, (FIRST, LAST)) for r in runs["front", v, w]]
        u, p = [X.density(r, "w55", X.NEAR) for r in runs["uniform", v, w]], [place_density(r) for r in runs["uniform", v, w]]
        table[v, w], same[v, w] = X.ratio(f, u), X.ratio(f, p)
        pe = v * w / (2 * X.WALK_D * 6.0)
        out[f"{v:g}/{w:g}"] = {"pe": pe, "front": f, "uniform": u, "uniform_same_place": p, "ratio": table[v, w], "ratio_same_place": same[v, w]}
        say(f"   {v:<7g} {w:<4g} {pe:.4f}  {X.pm(f):13s}{X.pm(u):13s}{table[v, w][0]:.2f}({table[v, w][1]:.2f})    {X.pm(p):13s}               {same[v, w][0]:.2f}({same[v, w][1]:.2f})")
    passed = {}
    for name, t in (("", table), (" (control at the same place, reported)", same)):
        rho = float(stats.spearmanr([v * w for v, w in t], [t[c][0] for c in t]).statistic)
        zs = []
        for a, b in EQUAL:
            (ra, ea), (rb, eb) = t[a], t[b]
            zs.append((ra - rb) / math.hypot(ea, eb))
            say(f"  equal Pe{name}: v {a[0]:g} w {a[1]:g} against v {b[0]:g} w {b[1]:g}: {ra:.2f} - {rb:.2f}, z {zs[-1]:+.1f}; a difference below {X.LIMIT * math.hypot(ea, eb):.2f} would not be seen")
        out["rho" + name], out["z" + name] = rho, zs
        if not name:
            passed = {"F1": rho <= -0.8, "F2": max(abs(z) for z in zs) <= X.LIMIT}
            say(f"  [line F1] the ratio falls with Pe: rank correlation {rho:+.2f} over {len(t)} conditions, at most -0.8: {'PASS' if passed['F1'] else 'FAIL'}")
            say(f"  [line F2] equal Pe, equal ratio: largest |z| {max(abs(z) for z in zs):.1f} of {len(zs)} comparisons, at most 3: {'PASS' if passed['F2'] else 'FAIL'}")
        else:
            say(f"  rank correlation{name}: {rho:+.2f}, largest |z| at equal Pe {max(abs(z) for z in zs):.1f}")
    out["passed"] = passed
    (C.LOGS / "followup_pe.log").write_text("\n".join(lines) + "\n")
    (C.LOGS / "followup_pe.json").write_text(json.dumps(out, indent=0))


if __name__ == "__main__":
    main()
