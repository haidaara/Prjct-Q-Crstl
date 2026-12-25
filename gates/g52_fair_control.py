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

Run:  python gates/g52_fair_control.py a | b [WORKERS] | close
"""
import json
import math
import sys

import numpy as np

import m8_tools as T
from common import Gate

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


def hot_file(name, k):
    found = sorted(T.M8_STORE.rglob(f"{name}-{k}.npz"))
    if len(found) != 1:
        raise FileNotFoundError(f"{name}-{k}: {found}")
    return found[0]


def part_b(workers):
    _control.module = T.production(hot=hot_file)
    out = {}
    for name, spec in conditions().items():
        jobs = [{**spec, "hot": k, "seed": f"m8/p2/{name}/{k}"} for k in range(T.RUNS)]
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


if __name__ == "__main__":
    part, workers = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 4
    if part == "close":
        close()
    else:
        result = part_a() if part == "a" else part_b(workers)
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / f"{part}.json").write_text(json.dumps(result, indent=1))
