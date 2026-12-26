"""G53. M8's fronts and controls from hot starts four times as long (288,000 sweeps; gates/protocols/m8.md).

The hot starts are those of gates/m8_hot_starts.py (set g53, seeds gates/m8/G53/hot/<k>). The runs go through M8's own
runner (scripts/m8/common.py: one_run) with seeds gates/m8/G53/<condition>/<k>, 40 each: front and matched uniform cooling
at v = 0.01 and 1, quench at the reading times of v = 0.01; w = 10, cold side 6. For G54 B the states of runs 0 to 19 of
the front and the uniform cooling at v = 0.01 are kept when the fronts meet and after settling.

Lines (Welch, p > 0.001, against M8's store): 3 for the hot starts, 4 for each front, 4 for each uniform cooling, 2 for the
quench: 21. Drift: M8's own rows (5 edge lengths, relative to the strip, the ideal tiling's taken out), mean square over
both sides; rows 6 to 8 are 34 to 49 from the seed line, 9 to 11 the outermost three. For the front it is read when the fronts
meet, for the uniform cooling after settling.
Beside each line (gates thread, 16:33 UTC, 25 December 2026, after the 21 lines had passed; no line changes): three errors, and the size of the difference plus three errors (what they do not exclude), over production.
And one reported number J, because 18 of the 21 differences are positive: the mean over the 21 lines of (long - production) / error of the difference. The lines share their
hot starts, so its error comes from leaving out start k in every line at once, once for the long set and once for the production set, the two variances
added; the errors of the lines are taken anew each time, so J is always the whole number of a set of runs. p from Student's t with 78 degrees of freedom, two-sided. Written
before J was computed; below p 0.01 the gates thread writes a second part with lines of its own. J with the errors of the lines held fixed is printed too and decides nothing.
A line with p < 0.001 is made again once with fresh seeds and 4 times the runs only if the gates thread says so.

Run:  python gates/g53_long_hot.py run [WORKERS] | close
"""
import json
import math
import os
import sys

import numpy as np
from scipy import stats

import m8_hot_starts as H
import m8_tools as T
from common import P_LINE, Gate
from stage4_tools import add_to_record

OUT = T.STORE / "G53"
CONDITIONS = {"front_w55_v0.01_w10_c6": ("front", 0.01), "uniform_w55_v0.01_w10_c6": ("uniform", 0.01),
              "front_w55_v1_w10_c6": ("front", 1.0), "uniform_w55_v1_w10_c6": ("uniform", 1.0),
              "quench_w55_v0.01_w10_c6": ("quench", 0.01)}


def module():
    return T.production(hot=lambda name, k: H.path("g53", k))


def one(spec):
    """M8's run; the states at its first and last reading are kept where G54 B wants them."""
    C = one.module
    names, plain = iter(("end", "held", "settled")), C.reading

    def watched(c, f):
        when = next(names)
        if spec["v"] == 0.01 and spec["kind"] != "quench" and spec["hot"] < 20 and when != "held":
            target = OUT / "ends" / f"{spec['kind']}_v0.01_{when}_{spec['hot']}.npz"
            target.parent.mkdir(parents=True, exist_ok=True)
            temp = target.with_suffix(f".{os.getpid()}.tmp.npz")
            np.savez_compressed(temp, nb=f.nb, idx=f.idx, coord=f.coord)
            os.replace(temp, target)
        return plain(c, f)
    C.reading = watched
    try:
        return C.one_run(spec)
    finally:
        C.reading = plain


def run(workers):
    one.module = module()
    one.module.cell("w55")
    for name, (kind, v) in CONDITIONS.items():
        jobs = [{"cell": "w55", "hot": k, "seed": f"gates/m8/G53/{name}/{k}", "kind": kind, "v": v, "w": 10.0, "cold": 6.0,
                 "rule": "metropolis"} for k in range(T.RUNS)]
        rows = T.run_all(one, jobs, OUT / f"{name}.jsonl", workers, progress=False)
        broken = [r["seed"] for r in rows if not all(r["checks"].values())]
        print(name, len(rows), "runs; checks broken in", broken, "; seconds", sum(r["seconds"] for r in rows), flush=True)


def hot_quantities(C, path):
    f = C.FrontSampler(C.cell("w55").state, 0.0, seed="read", seed_strip=C.STRIP)
    with np.load(path) as z:
        f.nb[:], f.idx[:], f.coord[:] = z["nb"], z["idx"], z["coord"]
    f.energy = int(f._lib.qc_total_energy(f.n, f.nb, f.idx))
    d = C.cell("w55").drift(f)
    return f.energy, T.drift2(d, T.ROWS_34_49), T.drift2(d, T.ROWS_OUTER)


def close():
    from g52_fair_control import hot_file
    C = module()
    g = T.geometry(C)
    gate = Gate("G53", "Hot starts four times as long")

    pairs = []

    def line(name, mine, theirs):
        pairs.append((np.asarray(mine, float), np.asarray(theirs, float)))
        p = T.welch(mine, theirs)
        (a, da), (b, db) = T.mean_error(mine), T.mean_error(theirs)
        gate.line(name, p > P_LINE, f"p {p:.4f}; long starts {a:.4g}({da:.2g}), production {b:.4g}({db:.2g}), difference {(a - b) / np.hypot(da, db):+.2f} errors; "
                                        f"three errors are {3 * np.hypot(da, db) / b:.0%} of production, not excluded by them: {(abs(a - b) + 3 * np.hypot(da, db)) / b:.0%}")

    mine = np.array([hot_quantities(C, H.path("g53", k)) for k in range(T.RUNS)])
    theirs = np.array([hot_quantities(C, hot_file("w55", k)) for k in range(T.RUNS)])
    (OUT / "hot_quantities.json").write_text(json.dumps({"order": "energy, drift 34-49, drift 49-64", "long": mine.tolist(), "production": theirs.tolist()}))
    for i, name in enumerate(("energy", "mean square drift, rows 34 to 49", "mean square drift, outermost three rows")):
        line(f"hot starts: {name}", mine[:, i], theirs[:, i])
    rows = {}
    for name, (kind, v) in CONDITIONS.items():
        ours = T.run_all(None, [{"seed": f"gates/m8/G53/{name}/{k}"} for k in range(T.RUNS)], OUT / f"{name}.jsonl", 1)
        rows[name] = (ours, T.stored(name))
        if kind == "front":
            quantities = {"density 0 to 10": lambda r: T.front_zone(r, g, T.NEAR), "density 30 to 55": lambda r: T.front_zone(r, g, T.FAR),
                          "energy after settling": lambda r: r["settled"]["E"],
                          "mean square drift 34 to 49, when the fronts meet": lambda r: T.drift2(r["end"]["drift"], T.ROWS_34_49)}
        elif kind == "uniform":
            quantities = {"density at readings 0 to 9": lambda r: T.control_zone(r, g, T.NEAR),
                          "density at readings 30 to 54": lambda r: T.control_zone(r, g, T.FAR),
                          "energy after settling": lambda r: r["settled"]["E"],
                          "mean square drift 34 to 49, after settling": lambda r: T.drift2(r["settled"]["drift"], T.ROWS_34_49)}
        else:
            quantities = {"density at readings 0 to 9": lambda r: T.control_zone(r, g, T.NEAR), "energy after settling": lambda r: r["settled"]["E"]}
        for what, get in quantities.items():
            line(f"{kind} v {v:g}: {what}", [get(r) for r in ours], [get(r) for r in rows[name][1]])
    j = lean(np.array([a for a, _ in pairs]), np.array([b for _, b in pairs]))
    print("  J, reported: " + ", ".join(f"{k} {v:.4g}" if isinstance(v, float) else f"{k} {v}" for k, v in j.items()))
    gate.close()
    add_to_record("G53", **{"J, reported": j})


def lean(a, b):
    """J, its error and p; ``a`` and ``b`` hold the 40 runs of the long and of the production set, one row per line."""
    def of(x, y, scale=None):
        s = np.sqrt(x.var(axis=1, ddof=1) / x.shape[1] + y.var(axis=1, ddof=1) / y.shape[1]) if scale is None else scale
        return (x.mean(axis=1) - y.mean(axis=1)) / s

    def error(scale):
        n, parts = a.shape[1], []
        for x in (a, b):
            left = np.array([of(np.delete(a, k, 1) if x is a else a, np.delete(b, k, 1) if x is b else b, scale).mean() for k in range(n)])
            parts.append((n - 1) / n * ((left - left.mean()) ** 2).sum())
        return math.sqrt(sum(parts)), [math.sqrt(x) for x in parts]
    z = of(a, b)
    whole, parts = error(None)
    fixed, _ = error(np.sqrt(a.var(axis=1, ddof=1) / a.shape[1] + b.var(axis=1, ddof=1) / b.shape[1]))
    return {"lines": len(z), "positive": int((z > 0).sum()), "J": float(z.mean()), "error": whole, "error from the long set": parts[0], "error from production": parts[1],
            "J / error": float(z.mean() / whole), "p": float(2 * stats.t.sf(abs(z.mean() / whole), 2 * a.shape[1] - 2)), "error with the lines' errors held fixed": fixed}


if __name__ == "__main__":
    if sys.argv[1] == "run":
        run(int(sys.argv[2]) if len(sys.argv) > 2 else 4)
    else:
        close()
