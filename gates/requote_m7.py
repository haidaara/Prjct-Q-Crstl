"""The M7 part of the requote: M7's part 3 equilibrium numbers from the long runs of F2.

Order of the gates thread (23 December 2026) after its verdict on F2 (class S1: energy and wall density
depend on where the tiling sits). F2's chains: 7 layouts, beta 2, 3, 4, 16 hot and 16 ideal starts of
120,000 sweeps, a reading every 20, first 20% dropped.

F2 stored E, the wall density and x. The rim, M7's bulk of the patches, the profile against the distance and
the edge classes of the Independent review cannot be formed from these. So `chains` runs the same 672 chains again from
their seeds and reads the zones too; every E and wall density must equal F2's stored one to the digit
(no new data, more columns). They are kept as means over windows of 4,000 sweeps.

`table`:
1. Per layout and beta: E and wall density by `errors.combine_series` over the 32 chains with slow_time =
   the median time of x (the slower of x1 and x2, F2 line A), flags, M7's value beside it, z of the change.
   "short" is expected (L* = 800). Mark: "below 20 times of x" where a chain holds fewer.
2. Part 4 of M7's exit test again: its own function `exit_test.part4`, called on the long runs in the
   place of M7's runs (one entry per chain, means after the drop), so ratios, like-for-like numbers and
   criteria 4.1 and 4.2 are formed by M7's code. Old beside new, and every changed verdict.
   "Second half minus first half" is then that of the kept 96,000 sweeps.
3. Changeable edges next to the pins (Independent review of M7, F2): mismatches on the edges with at
   least one free tile within 2 edge lengths, over the bulk outside the pinned region, pin_m divided by
   clean. In the clean cell a mismatch belongs to the class of the nearest edge of the pinned layout, as
   the review did it; where several edges are equally near (about 1% of the mismatches lie between edges of
   two classes) it is shared equally among them, so that rounding decides nothing. Beside it, the same with "wall" (pinned-free) and "near" (free-free) edges alone.
   Error: M7's rule for its like-for-like ratio (mean over chains of the ratio in each cell, errors in quadrature).

4. Added on request (gates thread, 23 December, after the first table): the like-for-like ratios again with
   the clean cell's ratio pooled over beta 2 and 3 (weights 1/error^2) in the denominator. In the clean
   cell the ratio cannot depend on beta, and its beta 4 chains hold only 10 times of x.

  python gates/requote_m7.py chains <F2 store> | table <F2 store>
"""
import json
import math
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

import f2_m7_layouts as F2
from common import RECORDS, ROOT
from scripts.m7 import common as C
from scripts.m7 import exit_test as M7
from scripts.m7 import parts as P
from src.annealing.survival import mean_with_error
from src.lattice import obstacles as O
from src.sampler import errors
from src.sampler.fast.open import OpenSampler

STORE = ROOT / "data" / "gates" / "requote_m7"
CLASSES = ("frozen", "wall", "near", "bulk")
WINDOW = F2.WINDOW // F2.EVERY                       # readings per stored mean
KEEP = int(F2.DROP * F2.SWEEPS / F2.WINDOW)          # windows dropped at the start
CHAIN = [(start, k) for start in ("hot", "ideal") for k in range(16)]


def edge_classes():
    """(midpoints, class numbers) of the edges of the pinned layout pin_m."""
    pin, plane = C.layout("pin_m"), np.array(O.E_PAR)
    points, kinds = [], []
    for (low, f), tiles in pin.state.edge_tiles.items():
        if len(tiles) == 2:
            held = sum(1 for t in tiles if pin.state.tile_pinned[t])
            mid = np.array(low, float) @ plane + 0.5 * plane[f]
            near = pin.distances(mid)[0][0] < C.NEAR
            points.append(mid)
            kinds.append(0 if held == 2 else 1 if held == 1 else 2 if near else 3)
    return np.array(points), np.array(kinds)


def nearest_edge(lay):
    """Function: number of points per class of the pinned layout's nearest edge, across the periods of the
    cell; a point with several nearest edges is shared among them."""
    points, kinds = edge_classes()
    points, (u, v) = O.wrap(points, lay.periods), O.cell_vectors(lay.periods)
    images = np.concatenate([points + a * u + b * v for a in range(-2, 3) for b in range(-2, 3)])
    tree = cKDTree(images)

    def count(x):
        gap, which = tree.query(O.wrap(np.asarray(x), lay.periods), k=12)
        near = gap < gap[:, :1] + 1e-6
        if near[:, -1].any():
            raise AssertionError("More than eleven nearest edges.")
        return np.bincount(kinds[which % len(points)].ravel(), weights=(near / near.sum(axis=1, keepdims=True)).ravel(), minlength=4)
    return count


def file_of(folder, layout, beta, start, k):
    return Path(folder) / f"f2_{layout}_{beta}_{start}_{k}_{F2.SWEEPS}.npz"


def chain(job):
    folder, layout, beta, start, k = job
    path = file_of(STORE, layout, beta, start, k)
    if path.exists():
        return job
    with np.load(file_of(folder, layout, beta, start, k)) as data:
        known = data["rows"]
    lay = C.layout(layout)
    classed = layout in ("clean", "pin_m")
    if classed:
        count_classes = nearest_edge(lay)
    s = OpenSampler(lay.state, 0.0, seed=f"f2/{layout}/{beta}/{start}/{k}")         # as f2_m7_layouts.chain
    if start == "hot":
        s.advance(C.hot_sweeps(lay) * s.n)
        for step in range(int(round(beta / 0.25))):
            s.set_beta(0.25 * step)
            s.advance(100 * s.n)
    s.set_beta(beta)
    sums = np.zeros((len(known) // WINDOW, 3 + C.BINS + 1 + 4))
    for i, (energy, wall, *_) in enumerate(known):
        s.advance(F2.EVERY * s.n)
        bad = s.bad_edge_points()
        dw, dr = lay.distances(bad)
        zones = lay.zone_counts(dw, dr)
        if s.energy != energy or (dw < C.NEAR).sum() / lay.edges_by_zone[0] != wall or sum(zones) != energy:
            raise AssertionError(f"{path.name}: reading {i} differs from F2's")
        row = sums[i // WINDOW]
        row[:3] += zones
        row[3:4 + C.BINS] += np.bincount(np.minimum(dw.astype(int), C.BINS), minlength=C.BINS + 1)
        if classed and len(bad):
            row[4 + C.BINS:] += count_classes(bad)
    STORE.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp.npz")
    np.savez(temp, rows=sums / WINDOW)
    temp.replace(path)
    return job


def chains(folder):
    jobs = [(folder, lay, b, start, k) for b in P.EQ_BETAS for lay in P.EQ_LAYOUTS for start, k in CHAIN]
    with Pool(4) as pool:
        for n, _ in enumerate(pool.imap_unordered(chain, jobs, chunksize=1), 1):
            if n % 32 == 0:
                print(f"  {n} of {len(jobs)} chains, every reading equal to F2's", flush=True)


def windows(layout, beta):
    """Kept window means, chains x windows x columns, in the order of CHAIN."""
    out = []
    for start, k in CHAIN:
        with np.load(file_of(STORE, layout, beta, start, k)) as data:
            out.append(data["rows"][KEEP:])
    return np.array(out)


def as_m7_run(rows):
    e = rows[:, :3].sum(axis=1)
    half = len(e) // 2
    return {"readings": {"E": float(e.mean()), "E_halves": [float(e[:half].mean()), float(e[half:].mean())],
                         "by_zone": rows[:, :3].mean(axis=0).tolist(), "by_bin": rows[:, 3:4 + C.BINS].mean(axis=0).tolist()}}


def direct(folder, f2, old):
    rows, cut = [], int(F2.DROP * F2.SWEEPS / F2.EVERY)
    for entry in f2["table"]:
        layout, beta = entry["layout"], entry["beta"]
        series = []
        for start, k in CHAIN:
            with np.load(file_of(folder, layout, beta, start, k)) as data:
                series.append(data["rows"][cut:])
        slow = max(entry["tau_x1"]["median"], entry["tau_x2"]["median"])
        known = {"E": F2.m7_values(layout, beta)["E"], "wall": old[layout][str(beta)]["density"][0]}
        for col, (key, name) in enumerate((("E", "energy"), ("wall", "wall density"))):
            c = errors.combine_series([list(x[:, col]) for x in series], slow_time=slow / F2.EVERY)
            v, e = known[key]
            length = F2.SWEEPS * (1 - F2.DROP) / slow
            rows.append({"name": f"{layout}, beta {beta}: {name}", "old": v, "old_error": e, "new": c["value"], "new_error": c["error"],
                         "dof": c["dof"], "flags": c["flags"] + (["below 20 times of x"] if length < 20 else []),
                         "z": (c["value"] - v) / math.hypot(c["error"], e), "change": c["value"] / v - 1, "slow_time_of_x": slow,
                         "x_trusted_chains": min(entry["tau_x1"]["trusted"], entry["tau_x2"]["trusted"]),
                         "chain_in_x": length, "window_in_x": 4000 / slow, "discard_in_x": 2000 / slow})
    return rows


def part4(data):
    """M7's part 4 on the long runs: its results and its criteria."""
    runs = {f"eq_{lay}_{b}_{start}": [as_m7_run(rows) for rows, (s, _) in zip(data[(lay, b)], CHAIN) if s == start]
            for lay, b in data for start in ("hot", "ideal")}

    class Quiet:
        def __init__(self):
            self.criteria = {}

        def __call__(self, text=""):
            pass

        def criterion(self, number, text, passed):
            self.criteria[f"{number} {text.split(':')[0]}"] = (text, bool(passed))

    log = Quiet()
    kept, M7.load = M7.load, lambda part: runs
    try:
        M7.part4(log)
    finally:
        M7.load = kept
    return M7.RESULTS["p4"], log.criteria


def changeable(data):
    _, kinds = edge_classes()
    edges = np.bincount(kinds, minlength=4)
    out = []
    for beta in P.EQ_BETAS:
        count = {lay: data[(lay, beta)][:, :, 4 + C.BINS:].mean(axis=1) for lay in ("pin_m", "clean")}        # chains x classes
        for name, use in (("changeable (wall and near)", (1, 2)), ("wall edges", (1,)), ("near edges", (2,))):
            r = {}
            for lay, c in count.items():
                per_chain = c[:, list(use)].sum(axis=1) / edges[list(use)].sum() / (c[:, 3] / edges[3])
                r[lay] = mean_with_error(per_chain)
            (m, e), (m0, e0) = r["pin_m"], r["clean"]
            out.append({"beta": beta, "edges": name, "ratio": m / m0, "error": m / m0 * math.hypot(e / m, e0 / m0),
                        "pin_over_bulk": [m, e], "clean_over_bulk": [m0, e0]})
    for name in {r["edges"] for r in out}:                       # the clean ratio cannot depend on beta: pool beta 2 and 3
        mine = [r for r in out if r["edges"] == name]
        known = [r["clean_over_bulk"] for r in mine if r["beta"] < 4]
        weight = sum(1 / e ** 2 for _, e in known)
        m0, e0 = sum(m / e ** 2 for m, e in known) / weight, weight ** -0.5
        for r in mine:
            m, e = r["pin_over_bulk"]
            r["clean_pooled"], r["against_pooled"] = [m0, e0], [m / m0, m / m0 * math.hypot(e / m, e0 / m0)]
    return out, {k: int(v) for k, v in zip(CLASSES, edges)}


def table(folder):
    old = json.loads((ROOT / "docs/m7/logs/results.json").read_text())["p4"]
    f2 = json.loads((RECORDS / "F2_M7.json").read_text())
    data = {(lay, b): windows(lay, b) for lay in P.EQ_LAYOUTS for b in P.EQ_BETAS}
    rows = direct(folder, f2, old)
    new, criteria = part4(data)
    text = (ROOT / "docs/m7/logs/exit_test.log").read_text().splitlines()
    before = {}
    for line in text:
        if line.startswith("  [criterion 4."):
            number, _, rest = line.strip()[len("[criterion "):].partition("] ")
            before[f"{number} {rest.split(':')[0]}"] = (rest.rpartition(": ")[0], rest.endswith("PASS"))
    if set(before) != set(criteria):
        raise SystemExit("The criteria differ from those of the committed log.")
    verdicts = [{"name": k, "old": before[k], "new": criteria[k]} for k in before]
    ratios = []
    for lay in P.EQ_LAYOUTS:
        for b in P.EQ_BETAS:
            for key, name in (("wall_over_bulk", "wall over bulk"), ("rim_over_bulk", "rim over bulk"), ("like_for_like", "like for like")):
                if key in old[lay][str(b)]:
                    (v, e), (w, f) = old[lay][str(b)][key], new[lay][str(b)][key]
                    ratios.append({"name": f"{lay}, beta {b}: {name}", "old": v, "old_error": e, "new": w, "new_error": f, "z": (w - v) / math.hypot(e, f)})
            for k, zone in ((1, "rim density"), (2, "bulk density")):
                if old[lay][str(b)]["density"][k]:
                    (v, e), (w, f) = old[lay][str(b)]["density"][k], new[lay][str(b)]["density"][k]
                    ratios.append({"name": f"{lay}, beta {b}: {zone}", "old": v, "old_error": e, "new": w, "new_error": f, "z": (w - v) / math.hypot(e, f)})
    clean = [new["clean"][str(b)]["wall_over_bulk"] for b in (2.0, 3.0)]
    weights = [1 / e ** 2 for _, e in clean]
    pooled = [sum(w * v for w, (v, _) in zip(weights, clean)) / sum(weights), 1 / math.sqrt(sum(weights))]
    against_pooled = {}
    for lay in ("pin_m", "pore_m"):
        for b in P.EQ_BETAS:
            (m, e), (m0, e0) = new[lay][str(b)]["wall_over_bulk"], pooled
            against_pooled[f"{lay}, beta {b}"] = [m / m0, m / m0 * math.hypot(e / m, e0 / m0)]
    zone, edges = changeable(data)
    out = RECORDS / "requote" / "m7.json"
    out.write_text(json.dumps({"direct": rows, "derived": ratios, "verdicts": verdicts, "clean_pooled": pooled, "like_for_like_pooled": against_pooled, "changeable": zone, "edges_of_pin_m": edges, "part4": new}, indent=1))
    changed = [v["name"] for v in verdicts if v["old"][1] != v["new"][1]]
    print(f"{len(rows)} direct and {len(ratios)} derived numbers; {len(verdicts)} criteria, changed: {changed or 'none'}")

    md = ["# M7's equilibrium numbers near obstacles, from the long runs", "",
          "Made by `gates/requote_m7.py` from the chains of F2 (32 chains of 96,000 kept sweeps per row; M7 had 32 runs of 4,000).", "",
          "## Energy and wall density", "",
          "| Quantity | M7 (error) | Long runs (error) | Change | z | dof | Time of x, sweeps | Chain in times of x | M7's window in times of x | Flags |",
          "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    md += [f"| {r['name']} | {r['old']:.6g} ({r['old_error']:.2g}) | {r['new']:.6g} ({r['new_error']:.2g}) | {r['change']:+.1%} | {r['z']:+.2f} | {r['dof']} | "
           f"{r['slow_time_of_x']:.0f}{'' if r['x_trusted_chains'] else ' (no chain trusted)'} | {r['chain_in_x']:.0f} | {r['window_in_x']:.1f} after {r['discard_in_x']:.1f} | "
           f"{', '.join(r['flags'])} |" for r in rows]
    md += ["", "## Derived numbers of part 4, by M7's own code", "", "| Quantity | M7 (error) | Long runs (error) | z |", "| --- | --- | --- | --- |"]
    md += [f"| {r['name']} | {r['old']:.5g} ({r['old_error']:.2g}) | {r['new']:.5g} ({r['new_error']:.2g}) | {r['z']:+.2f} |" for r in ratios]
    md += ["", "## Like for like, with the measured and with the pooled clean value", "",
           f"Clean cell, wall over bulk, pooled over beta 2 and 3: {pooled[0]:.5f} ({pooled[1]:.5f}).", "",
           "| Layout | M7 (error) | Long runs, clean value of the same beta (error) | Clean value of the same beta | Long runs, pooled clean value (error) |", "| --- | --- | --- | --- | --- |"]
    for name, (v, e) in against_pooled.items():
        lay, b = name.split(", beta ")
        (a, ea), (c, ec), (d, ed) = old[lay][b]["like_for_like"], new[lay][b]["like_for_like"], new["clean"][b]["wall_over_bulk"]
        md.append(f"| {name} | {a:.4f} ({ea:.2g}) | {c:.4f} ({ec:.2g}) | {d:.4f} ({ed:.2g}) | {v:.4f} ({e:.2g}) |")
    md += ["", "## Changeable edges next to the pins, like for like", "", f"Edges of pin_m by class: {edges}.", "",
           "| beta | Edges | pin_m over clean of the same beta (error) | pin_m over clean pooled over beta 2 and 3 (error) | Clean over bulk, same beta | Clean over bulk, pooled |",
           "| --- | --- | --- | --- | --- | --- |"]
    md += [f"| {r['beta']} | {r['edges']} | {r['ratio']:.3f} ({r['error']:.3f}) | {r['against_pooled'][0]:.3f} ({r['against_pooled'][1]:.3f}) | "
           f"{r['clean_over_bulk'][0]:.4f} ({r['clean_over_bulk'][1]:.4f}) | {r['clean_pooled'][0]:.4f} ({r['clean_pooled'][1]:.4f}) |" for r in zone]
    md += ["", "## Criteria of part 4", "", f"Verdict changed: {'; '.join(changed) or 'none'}.", "", "| M7 | Long runs |", "| --- | --- |"]
    md += [f"| {v['old'][0]}: {'pass' if v['old'][1] else 'FAIL'} | {v['new'][0]}: {'pass' if v['new'][1] else 'FAIL'} |" for v in verdicts] + [""]
    (RECORDS / "REQUOTE_M7.md").write_text("\n".join(md))


if __name__ == "__main__":
    {"chains": chains, "table": table}[sys.argv[1]](sys.argv[2])
