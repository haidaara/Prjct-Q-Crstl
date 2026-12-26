"""G55. M8's record counted again, the strength of the negative claim, seeds (gates/protocols/m8.md).

  own       criteria 2.3, 2.4 and 4.2 from the store, by the text of docs/m8/exit-test.md alone (written and committed
            before docs/m8/logs or scripts/m8/exit_test.py was opened). Numbers go to data/gates/m8/G55/own.json.
            2.3  near density of front minus matched uniform cooling, paired by hot start, at v = 0.03, 0.01, 0.003: each
                 at least three standard errors above 0; lines a (cold side 6) and b (4).
            2.4  ratio front / uniform (near) at v = 1 below that at v = 0.003 by at least three standard errors; at
                 v = 10 within 5% of 1, near and mid. The error of the difference of the two ratios is taken by the
                 jackknife over the shared hot starts; the text does not say it, so the root of the summed squares is
                 kept beside. The text does not say either whether a zone is the mean of its bins or all its counts over
                 all its tiles; this matters for mid only (bins near the strip are left out while Y is small), both kept.
            4.2  energy of the finished cell, held and settled: front minus uniform not below minus three standard errors,
                 in none of 32 comparisons.
            3.1  added 25 Dec 16:05 UTC on the gates thread's word, after M8's same_place.log had been named to me: rank
                 correlation of the near ratio with Pe over the 12 ramp conditions at cold side 6, with Pe as M8's program
                 computes it and with equal Pe as ties.
  strength  line C: three standard errors of the paired ratio of these energies at most 0.10, and the largest suppression
            not excluded, 1 - ratio + 3 errors, for each of the 32.
  seeds     line D.
  remake    line A: hot starts and four conditions made again from their seeds, field by field against the store.
Lines B (own numbers against the log) and E (exit test run again) are closed by g55_close.py, written after this file.

Run:  python gates/g55_record.py own | strength | seeds | remake [WORKERS]
"""
import json
import math
import re
import sys
from fractions import Fraction

import numpy as np
from scipy import stats

import m8_tools as T

OUT = T.STORE / "G55"
SPEEDS = (0.003, 0.01, 0.03, 0.1, 0.3, 1.0, 3.0, 10.0)
COLD = (6.0, 4.0)


def name(kind, v, cold, w=10.0, cell="w55"):
    return f"{kind}_{cell}_v{v:g}_w{w:g}_c{cold:g}"


def pair(v, cold):
    f, u = T.stored(name("front", v, cold)), T.stored(name("uniform", v, cold))
    if [r["hot"] for r in f] != [r["hot"] for r in u] or len(f) != T.RUNS:
        raise AssertionError(f"v {v}, cold {cold}: the pairs do not match")
    return f, u


def ratio_difference(a, b, c, d):
    """a/b - c/d of paired samples, with the jackknife error."""
    a, b, c, d = (np.asarray(x, float) for x in (a, b, c, d))
    n = len(a)
    left = lambda x: x.sum() - x                                                             # noqa: E731
    parts = left(a) / left(b) - left(c) / left(d)
    return float(a.mean() / b.mean() - c.mean() / d.mean()), float(math.sqrt((n - 1) / n * ((parts - parts.mean()) ** 2).sum()))


def own():
    g = T.geometry(T.production())
    out = {"2.3": {}, "2.4": {}, "4.2": {}}
    for cold in COLD:
        near = {v: tuple(np.array(x) for x in zip(*((T.front_zone(f, g, T.NEAR), T.control_zone(u, g, T.NEAR))
                                                    for f, u in zip(*pair(v, cold))))) for v in SPEEDS}
        rows = {}
        for v in (0.03, 0.01, 0.003):
            mean, error = T.mean_error(near[v][0] - near[v][1])
            rows[f"{v:g}"] = {"front": T.mean_error(near[v][0]), "uniform": T.mean_error(near[v][1]),
                              "difference": [mean, error], "holds": bool(mean >= 3 * error)}
        out["2.3"][f"{cold:g}"] = {"rows": rows, "verdict": all(r["holds"] for r in rows.values())}
        gap = ratio_difference(*near[1.0], *near[0.003])
        r1, r3 = T.paired_ratio(*near[1.0]), T.paired_ratio(*near[0.003])
        f10, u10 = pair(10.0, cold)
        mid = {how: T.paired_ratio([T.front_zone(f, g, T.MID, pooled=how == "pooled") for f in f10],
                                   [T.control_zone(u, g, T.MID) for u in u10]) for how in ("bins", "pooled")}
        near10 = T.paired_ratio(*near[10.0])
        out["2.4"][f"{cold:g}"] = {
            "ratio near": {f"{v:g}": T.paired_ratio(*near[v]) for v in SPEEDS}, "gap 1 - 0.003": gap,
            "gap error by quadrature": math.hypot(r1[1], r3[1]), "v 10 near": near10, "v 10 mid": mid,
            "verdict": bool(gap[0] <= -3 * gap[1] and abs(near10[0] - 1) <= 0.05 and abs(mid["bins"][0] - 1) <= 0.05)}
        for v in SPEEDS:
            f, u = pair(v, cold)
            for when in ("held", "settled"):
                a, b = (np.array([r[when]["E"] for r in rows], float) for rows in (f, u))
                mean, error = T.mean_error(a - b)
                out["4.2"][f"c{cold:g} v{v:g} {when}"] = {
                    "front": T.mean_error(a), "uniform": T.mean_error(b), "difference": [mean, error],
                    "ratio": T.paired_ratio(a, b), "suppressed": bool(mean < 0 and -mean >= 3 * error)}
    near = {(v, w): T.paired_ratio(*zip(*((T.front_zone(f, g, T.NEAR), T.control_zone(u, g, T.NEAR)) for f, u in
                                          zip(T.stored(f"front_w55_v{v:g}_w{w:g}_c6"), T.stored(f"uniform_w55_v{v:g}_w{w:g}_c6")))))
            for v, w in [(v, 10.0) for v in SPEEDS] + [(v, w) for w in (3.0, 30.0) for v in (0.01, 0.1)]}
    rank = lambda pe: float(stats.spearmanr([pe(v, w) for v, w in near], [r for r, _ in near.values()]).statistic)         # noqa: E731
    out["3.1"] = {"ratio near": {f"v{v:g} w{w:g}": r for (v, w), r in near.items()}, "Pe in floating numbers": rank(lambda v, w: v * w / (2 * 1.2 * 6.0)),
                  "equal Pe as ties": rank(lambda v, w: float(Fraction(str(v)) * Fraction(str(w))))}
    out["4.2"]["verdict"] = not any(r["suppressed"] for r in out["4.2"].values())
    return out


def strength():
    rows = {k: r for k, r in json.loads((OUT / "own.json").read_text())["4.2"].items() if k != "verdict"}
    out = {k: {"ratio": r["ratio"][0], "three errors": 3 * r["ratio"][1], "not excluded": 1 - r["ratio"][0] + 3 * r["ratio"][1]}
           for k, r in rows.items()}
    print(f"line C: {'pass' if len(out) == 32 and all(r['three errors'] <= 0.10 for r in out.values()) else 'FAIL'}; "
          f"largest three errors {max(r['three errors'] for r in out.values()):.3f}, "
          f"largest suppression not excluded {max(r['not excluded'] for r in out.values()):.3f}")
    return out


def seeds():
    """Every run of the store. The end time of a pair: ``sweeps`` counts the hold and the settling, equal for both."""
    runs, hot, faults, pairs = [], set(), [], 0
    table = {}
    for path in sorted(T.M8_STORE.rglob("*.jsonl")):
        if not re.match(r"(front|uniform|quench)_", path.stem):
            continue
        rows = [json.loads(x) for x in path.read_text().splitlines()]
        table[path.stem] = {r["hot"]: r for r in rows}
        for r in rows:
            runs.append(r["seed"])
            hot.add(f"m8/hot/{path.stem.split('_')[1]}/{r['hot']}")
            if int(r["seed"].rsplit("/", 1)[1]) != r["hot"]:
                faults.append(f"{r['seed']} starts from hot start {r['hot']}")
    if len(set(runs)) != len(runs):
        faults.append("a run seed occurs twice")
    if set(runs) & hot:
        faults.append("a run seed is a hot-start seed")
    vertices = {c: T.production().cell(c).n for c in {s.split("_")[1] for s in table}}
    worst = 0.0
    for stem, rows in table.items():
        if stem.startswith("front") and "_w0_" not in stem and stem.replace("front", "uniform", 1) in table:
            other = table[stem.replace("front", "uniform", 1)]
            for k, r in rows.items():
                pairs += 1
                gap = abs(r["sweeps"] - other[k]["sweeps"]) * vertices[stem.split("_")[1]]
                worst = max(worst, gap)
                if gap > 1 + 1e-6:
                    faults.append(f"{stem} {k}: ends {gap:.1f} attempts apart")
    out = {"runs": len(runs), "conditions": len(table), "hot starts": len(hot), "pairs": pairs, "largest gap, attempts": worst, "faults": faults}
    print("line D:", "pass" if not faults else "FAIL", {k: v for k, v in out.items() if k != "faults"}, faults[:5])
    return out


def _again(spec):
    return T.production().one_run(spec)


def remake(workers):
    """The production module with its own hot starts, in an empty data folder of this gate."""
    jobs = {name(kind, v, 6.0): (part, kind, v) for v in (0.01, 1.0) for part, kind in (("p1", "front"), ("p2", "uniform"))}
    if any(p.name.startswith("w55-") for p in (T.ROOT / "data" / "m8" / "hot").glob("*")) and not (OUT / "remake").exists():
        raise SystemExit("data/m8/hot is not empty: the hot starts must be made here")
    out = {}
    from multiprocessing import Pool
    C = T.production()
    with Pool(workers) as pool:
        pool.map(C.make_hot_start, [("w55", k) for k in range(T.RUNS)], chunksize=1)
    for condition, (part, kind, v) in jobs.items():
        specs = [{"cell": "w55", "hot": k, "seed": f"m8/{part}/{condition}/{k}", "kind": kind, "v": v, "w": 10.0, "cold": 6.0,
                  "rule": "metropolis"} for k in range(T.RUNS)]
        mine = T.run_all(_again, specs, OUT / "remake" / f"{condition}.jsonl", workers, progress=False)
        theirs = T.stored(condition)
        differ = [(a["seed"], key) for a, b in zip(mine, theirs) for key in sorted(set(a) | set(b))
                  if key != "seconds" and a.get(key) != b.get(key)]
        out[condition] = {"runs": len(mine), "fields": len(mine[0]) - 1, "differences": differ[:20], "count": len(differ)}
        print(condition, out[condition], flush=True)
    return out


if __name__ == "__main__":
    part, workers = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 4
    result = remake(workers) if part == "remake" else {"own": own, "strength": strength, "seeds": seeds}[part]()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{part}.json").write_text(json.dumps(result, indent=1))
    if part == "own":
        print(json.dumps(result, indent=1))
