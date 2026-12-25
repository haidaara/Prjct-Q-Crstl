"""G52. The matched uniform cooling of M8: same history (A) and same place (B, C). See gates/protocols/m8.md.

  a       10,000 random pairs (vertex with an allowed flip, time) on w55 with its strip, 2,000 for each of five fronts
          (v = 0.003, 0.1, 10 at w = 10; w = 3, 30 at v = 0.1; cold side 6). The state is a tiling after 2,000 sweeps at
          beta 0. Every second time is drawn over the whole run, the others over the passage of the ramp at that vertex, so
          that half of the pairs test the slope. The centre of the hexagon is computed here from the labels: the vertex plus
          half the sum of its three edges, projected on the normal of the first period. flip_beta under the front at t
          equals flip_beta under uniform_ramp(cold, w / v) at t - (y_c - start - w) / v, and both equal the formula
          cold clip((t - t_0) v / w, 0, 1), to 1e-9.
  b       the 16 controls of p1 and p2 (8 speeds, cold sides 6 and 4) made again by M8's own runner from their seeds and hot
          starts; the only change is that every reading of the mismatches is also kept binned by y. Every stored field but
          the running time must equal the store.
  close   c_same / c_whole for near and mid: at reading k the band 30 - k - 1 <= y < 68 - k, cut at y = 7 where it would run
          into the strip (the front's own bins are cut there too), against the whole free part 7 < y < 68.75; both averaged over
          the readings k of the zone; ratio over the 40 runs with its jackknife error; within 3% beyond three errors.
          Reported (C): density against y at readings 5 and 20 and after settling, v = 0.003 and 1, cold side 6.

  c       (if a line of b fails; m8.md) the controls of p3 (ramps 3 and 30), p4 (other cold sides) and p6 (heat bath) made again in the same way, 16 conditions.
  again   criteria 2.3, 2.4, 3.1 and 7.1 with the control read at the place of the front, beside the committed form; both from the store. In 4.2 the finished
          cells are compared whole, front and control over the same vertices, so there is no other place to read: it is unchanged, and said so. A
          criterion whose verdict changes makes the class S1. 3.1 is given with Pe computed as M8's program does (v w / 14.4 in floating numbers, where 0.1 x 3
          and 0.03 x 10 differ in the last digit and are ranked) and with equal Pe as ties. Reported beside (gates thread, 16:03 UTC, before this step ran): the
          far zone, 30 to 55 edge lengths behind the front, every speed, both cold sides, in both forms. Record G52.json, key "criteria with the control at the same place".

Run:  python gates/g52_fair_control.py a | b [WORKERS] | c [WORKERS] | close | again
"""
import json
import math
import sys
from fractions import Fraction

import numpy as np
from scipy import stats

import m8_tools as T
from common import ROOT, Gate

OUT = T.STORE / "G52"
SPEEDS, COLD = (0.003, 0.01, 0.03, 0.1, 0.3, 1.0, 3.0, 10.0), (6.0, 4.0)
FRONTS = ((0.003, 10.0), (0.1, 10.0), (10.0, 10.0), (0.1, 3.0), (0.1, 30.0))
PAIRS = 2000


def part_a():
    from src.lattice.long_cells import long_cell
    from src.lattice.state import E_PAR
    from src.sampler.fast.front import FrontSampler, moving_front, uniform_ramp
    f = FrontSampler(long_cell((21, 13), (55, 34)), 0.0, seed="gates/m8/G52/a/state", seed_strip=4.0)
    f.run(2000)
    rng = np.random.default_rng(np.random.SeedSequence([52, 1]))
    e = np.array(E_PAR)
    u, v = (np.array(p, float) @ e for p in f.periods)
    normal = np.array([-u[1], u[0]]) / np.hypot(*u)
    height = abs(v @ normal)
    along = e @ normal
    out = {"worst": 0.0, "worst formula": 0.0, "pairs": 0, "between": 0, "speeds": []}
    for speed, w in FRONTS:
        cold, start, met = 6.0, 4.0 - w, 0
        front, control = moving_front(cold, speed, w, start=start), uniform_ramp(cold, w / speed)
        while met < PAIRS:
            slot = int(rng.integers(f.n))
            if f.frozen[slot]:
                continue
            dirs = np.nonzero(f.nb[slot] >= 0)[0]
            if len(dirs) != 3 or f.flip_beta(slot, front, 0.0) is None:
                continue
            step = sum((1 if d % 2 == 0 else -1) * along[d // 2 if d % 2 == 0 else ((d + 5) % 10) // 2] for d in dirs)
            s = f.coord[slot] @ along + step / 2
            y = abs(s - height * math.floor(s / height + 0.5))
            t0 = (y - start - w) / speed                            # the hot end of the ramp is at y
            t = rng.uniform(0, (height / 2 - start) / speed) if met % 2 else t0 + rng.uniform(0, w / speed)
            a = f.flip_beta(slot, front, t)
            b = f.flip_beta(slot, control, t - t0)
            own = cold * min(max((t - t0) * speed / w, 0.0), 1.0)
            out["worst"] = max(out["worst"], float(abs(a - b)))
            out["worst formula"] = max(out["worst formula"], float(abs(a - own)))
            out["between"] += int(0 < own < cold)
            met += 1
        out["pairs"] += met
        out["speeds"].append([speed, w])
    print(out)
    return out


def _control(spec):
    C = _control.module
    kept, load = [], C.load_hot

    def watched(*args, **kwargs):
        f = load(*args, **kwargs)
        plain = f.mismatches_across

        def places():
            y = plain()
            kept.append(np.bincount(np.floor(y).astype(int), minlength=69).tolist())
            return y
        f.mismatches_across = places
        return f
    C.load_hot = watched
    try:
        row = C.one_run(spec)
    finally:
        C.load_hot = load
    row["by_y"] = kept[:C.cell(spec["cell"]).travel]           # the last three are the readings at the end
    return row


def conditions():
    return {f"uniform_w55_v{v:g}_w10_c{c:g}": {"cell": "w55", "kind": "uniform", "v": v, "w": 10.0, "cold": c, "rule": "metropolis"}
            for c in COLD for v in SPEEDS}


def more_conditions():
    base = {"cell": "w55", "kind": "uniform", "v": 0.0, "w": 10.0, "cold": 6.0, "rule": "metropolis"}
    out = {f"uniform_w55_v{v:g}_w{w:g}_c6": ("p3", base | {"v": v, "w": w}) for w in (3.0, 30.0) for v in (0.01, 0.1)}
    out |= {f"uniform_w55_v{v:g}_w10_c6_hb": ("p6", base | {"v": v, "rule": "heat_bath"}) for v in (0.01, 0.1)}
    return out | {f"uniform_w55_v{v:g}_w10_c{c:g}": ("p4", base | {"v": v, "cold": c}) for v in (0.1, 0.01) for c in (2.0, 2.5, 3.0, 3.5, 5.0)}


def hot_file(name, k):
    found = sorted(T.M8_STORE.rglob(f"{name}-{k}.npz"))
    if len(found) != 1:
        raise FileNotFoundError(f"{name}-{k}: {found}")
    return found[0]


def part_b(workers, wanted=None):
    _control.module = T.production(hot=hot_file)
    out = {}
    for name, (part, spec) in (wanted or {n: ("p2", s) for n, s in conditions().items()}).items():
        jobs = [{**spec, "hot": k, "seed": f"m8/{part}/{name}/{k}"} for k in range(T.RUNS)]
        mine = T.run_all(_control, jobs, OUT / f"{name}.jsonl", workers, progress=False)
        differ = [(a["seed"], key) for a, b in zip(mine, T.stored(name)) for key in sorted((set(a) | set(b)) - {"seconds", "by_y"})
                  if a.get(key) != b.get(key)]
        out[name] = {"runs": len(mine), "differences": differ[:10], "count": len(differ)}
        print(name, out[name], flush=True)
    return out


def same_and_whole(row, g, zone):
    same, whole = [], []
    for k in range(*zone):
        n = row["by_y"][k]
        low, high = max(int(g.edge), 30 - k - 1), 68 - k
        same.append(sum(n[low:high]) / T.tiles_in(g, high - low))
        whole.append(row["inside"][k] / T.tiles_in(g, g.height / 2 - g.edge))
    return np.mean(same), np.mean(whole)


def close():
    g = T.geometry(T.production())
    gate = Gate("G52", "The matched control: same history, same place")
    a = json.loads((OUT / "a.json").read_text())
    gate.line("A the same history", a["pairs"] == 10_000 and max(a["worst"], a["worst formula"]) <= 1e-9,
              f"{a['pairs']:,} pairs, {a['between']:,} of them inside the ramp; largest difference front - control {a['worst']:.1e}, from the formula {a['worst formula']:.1e}")
    if not (OUT / "b.json").exists():
        gate.unjudged("B the same place", "waits for the store of M8")
        return gate.close()
    again = json.loads((OUT / "b.json").read_text())
    bad = sum(r["count"] for r in again.values())
    gate.line("B the controls made again equal the store", bad == 0 and len(again) == 16, f"{sum(r['runs'] for r in again.values())} runs, {bad} fields differ")
    table = {}
    for name in conditions():
        rows = [json.loads(x) for x in (OUT / f"{name}.jsonl").read_text().splitlines()]
        for zone, z in (("near", T.NEAR), ("mid", T.MID)):
            pairs = np.array([same_and_whole(r, g, z) for r in rows])
            ratio, error = T.paired_ratio(pairs[:, 0], pairs[:, 1])
            gate.line(f"B {name[12:]} {zone}", T.within(ratio, error, 0.03), f"same place / whole {ratio:.4f}({error:.4f}); density {pairs[:, 0].mean():.2f} and {pairs[:, 1].mean():.2f} per 1,000 tiles")
        if name.endswith("c6") and ("v0.003_" in name or "v1_" in name):
            band = [(y, y + 5) for y in range(7, 67, 5)]
            per = lambda pick: [[round(x, 3) for x in T.mean_error([sum(pick(r)[lo:hi]) / T.tiles_in(g, hi - lo) for r in rows])] for lo, hi in band]   # noqa: E731
            table[name] = {"bands of y": band, "reading 5": per(lambda r: r["by_y"][5]), "reading 20": per(lambda r: r["by_y"][20]),
                           "settled": per(lambda r: r["settled"]["by_y"])}
    (OUT / "density_against_y.json").write_text(json.dumps(table, indent=1))
    for name, t in table.items():
        print(name)
        for key, values in t.items():
            print("  ", key, values)
    gate.close()


PE = {"Pe in floating numbers": lambda v, w: v * w / (2 * 1.2 * 6.0), "equal Pe as ties": lambda v, w: float(Fraction(str(v)) * Fraction(str(w)))}


def again():
    """The criteria that divide by the control, in both forms."""
    g = T.geometry(T.production())

    def condition(v, w=10.0, cold=6.0, tail=""):
        """Near and mid of the 40 pairs: front, whole control, control at the same place."""
        name = f"w55_v{v:g}_w{w:g}_c{cold:g}{tail}"
        front, whole = T.stored(f"front_{name}"), T.stored(f"uniform_{name}")
        mine = sorted((json.loads(x) for x in (OUT / f"uniform_{name}.jsonl").read_text().splitlines()), key=lambda r: r["hot"])
        if not [r["hot"] for r in front] == [r["hot"] for r in whole] == [r["hot"] for r in mine] == list(range(T.RUNS)):
            raise AssertionError(f"{name}: the runs do not match")
        out = {}
        for zone, z in (("near", T.NEAR), ("mid", T.MID), ("far", T.FAR)):
            pairs = np.array([same_and_whole(r, g, z) for r in mine])
            old = np.array([T.control_zone(r, g, z) for r in whole])
            if np.abs(old - pairs[:, 1]).max() > 1e-9:
                raise AssertionError(f"{name}: the whole control is not the stored one")
            out[zone] = {"front": np.array([T.front_zone(r, g, z) for r in front]), "whole": old, "same place": pairs[:, 0]}
        return out

    speed = {(c, v): condition(v, cold=c) for c in COLD for v in SPEEDS}
    ramp = {(v, 10.0): speed[(6.0, v)] for v in SPEEDS} | {(v, w): condition(v, w=w) for w in (3.0, 30.0) for v in (0.01, 0.1)}
    bath = condition(0.01, tail="_hb")
    result = {}
    for how in ("whole", "same place"):
        ratio = lambda d, zone="near": T.paired_ratio(d[zone]["front"], d[zone][how])                 # noqa: E731
        rows, verdict = {}, {}
        for i, c in enumerate(COLD):
            z = {}
            for v in (0.03, 0.01, 0.003):
                mean, error = T.mean_error(speed[(c, v)]["near"]["front"] - speed[(c, v)]["near"][how])
                z[f"{v:g}"] = mean / error
            rows[f"2.3{'ab'[i]}"], verdict[f"2.3{'ab'[i]}"] = z, min(z.values()) >= 3
            a, b = speed[(c, 1.0)]["near"], speed[(c, 0.003)]["near"]
            left = lambda x: x.sum() - x                                                             # noqa: E731
            parts = left(a["front"]) / left(a[how]) - left(b["front"]) / left(b[how])
            gap = a["front"].mean() / a[how].mean() - b["front"].mean() / b[how].mean()
            error = math.sqrt((T.RUNS - 1) / T.RUNS * ((parts - parts.mean()) ** 2).sum())
            near, mid = ratio(speed[(c, 10.0)]), ratio(speed[(c, 10.0)], "mid")
            rows[f"2.4{'ab'[i]}"] = {"gap 1 - 0.003": (gap, error), "v 10 near": near, "v 10 mid": mid}
            verdict[f"2.4{'ab'[i]}"] = bool(gap <= -3 * error and abs(near[0] - 1) <= 0.05 and abs(mid[0] - 1) <= 0.05)
        rows["3.1"] = {f"v {v:g} w {w:g}": ratio(ramp[(v, w)]) for v, w in ramp}
        values = [r for r, _ in rows["3.1"].values()]
        for text, pe in PE.items():
            rho = float(stats.spearmanr([pe(v, w) for v, w in ramp], values).statistic)
            rows["3.1"][f"rank correlation, {text}"], verdict[f"3.1, {text}"] = rho, rho <= -0.8
        rows["far zone, reported"] = {f"c{c:g} v{v:g}": ratio(speed[(c, v)], "far") for c, v in speed}
        mean, error = T.mean_error(bath["near"]["front"] - bath["near"][how])
        rows["7.1"], verdict["7.1"] = {"z": mean / error, "ratio": ratio(bath)}, mean >= 3 * error
        result[how] = {"numbers": rows, "ratios near": {f"c{c:g} v{v:g}": ratio(speed[(c, v)]) for c, v in speed}, "verdicts": {k: bool(x) for k, x in verdict.items()}}
        print(how, json.dumps(result[how], indent=1), flush=True)
    changed = [k for k, x in result["whole"]["verdicts"].items() if x != result["same place"]["verdicts"][k]]
    result["verdicts that change"] = changed
    result["4.2"] = "whole finished cells on both sides; there is no other place to read; unchanged"
    print("verdicts that change:", changed or "none", "; 4.2:", result["4.2"])
    path = ROOT / "gates/records/G52.json"
    path.write_text(json.dumps(json.loads(path.read_text()) | {"criteria with the control at the same place": result}, indent=1))


if __name__ == "__main__":
    part, workers = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 4
    if part in ("close", "again"):
        {"close": close, "again": again}[part]()
    else:
        result = part_a() if part == "a" else part_b(workers, more_conditions() if part == "c" else None)
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / f"{part}.json").write_text(json.dumps(result, indent=1))
