"""M7 exit test: the analysis of the production runs, with the criteria of
docs/m7/exit-test.md (Section 2), fixed before the first production run.

  python scripts/m7/exit_test.py            every part (runs what is not yet in the store)
  python scripts/m7/exit_test.py p1 p3      only these parts
  python scripts/m7/exit_test.py --dry      the same analysis on a tenth of the runs with pilot
                                            seeds (made before production, to test this script)

Never start it while production.py is running: it would make the missing runs a second time.

Log: docs/m7/logs/exit_test.log (all parts) or exit_test_<parts>.log; numbers for the
figures: docs/m7/logs/results.json. Lines marked [criterion] decide the exit test; every
other line is a reported number.
"""
import json
import math
import re
import sys
from pathlib import Path

import numpy as np
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts.m7 import common as C  # noqa: E402
from scripts.m7 import parts as P  # noqa: E402
from src.annealing.survival import mean_with_error, quantile_time, wilson  # noqa: E402

ROOT = C.ROOT
RESULTS = {}
LIMIT = 3.0                      # "agree": within three standard errors
P_LIMIT = 0.0027                 # the same level for a rank test
CELL_PINS = ("pin_s", "pin_m", "pin_l", "pin_4s", "pin_521")
CELL_PORES = ("pore_s", "pore_m", "pore_l", "pore_4s", "pore_ell", "pore_521")
OBSTACLES = tuple(name for name, spec in C.LAYOUTS.items() if spec[2] != "none")


class Log:
    def __init__(self):
        self.lines, self.criteria = [], []

    def __call__(self, text=""):
        print(text, flush=True)
        self.lines.append(text)

    def criterion(self, number, text, passed):
        self.criteria.append((number, bool(passed)))
        self(f"  [criterion {number}] {text}: {'PASS' if passed else 'FAIL'}")


def load(part):
    out = {}
    for name, (runner, specs) in P.conditions(part).items():
        out[name] = C.run_condition(name, specs, runner=C.run_m6 if runner == "m6" else C.one_run)
    return out


def rate(k, n):
    p, lo, hi = wilson(k, n)
    return f"{k}/{n} = {p:.3f} [{lo:.3f}, {hi:.3f}]"


def pm(values, digits=3):
    m, e = mean_with_error(values)
    return f"{m:.{digits}f}({e:.{digits}f})"


def two_shares(k1, n1, k2, n2):
    """z of the difference of two shares (pooled); 0 when both are 0 or both are 1."""
    p = (k1 + k2) / (n1 + n2)
    if p in (0.0, 1.0):
        return 0.0
    return (k1 / n1 - k2 / n2) / math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))


def z_of(a, b):
    (ma, ea), (mb, eb) = mean_with_error(a), mean_with_error(b)
    err = math.hypot(ea, eb)
    return 0.0 if err == 0 and ma == mb else (ma - mb) / err if err else math.inf


def times_of(results, key="first_passage"):
    t = np.array([(r[key] if r[key] is not None else r["attempts"]) / r["n"] for r in results], dtype=float)
    return t, np.array([r[key] is not None for r in results])


def ladder_times(results, level):
    """Sweeps until the energy first is <= level (ladder runs); the cap where it never is."""
    t, done = [], []
    for r in results:
        if r["hot_energy"] <= level:
            t.append(0.0), done.append(True)
            continue
        hit = r["passage"].get(str(level))
        t.append((hit if hit is not None else r["attempts"]) / r["n"])
        done.append(hit is not None)
    return np.array(t), np.array(done)


def median_text(t, done):
    value, lo, hi = quantile_time(t, done, 0.5, resamples=1000, seed=1)
    f = lambda x: "not reached" if x == math.inf else f"{x:.0f}"  # noqa: E731
    return f"{f(value)} [{f(lo)}, {f(hi)}]", (value, lo, hi)


def rank_p(t1, t2):
    """Two-sided rank test of two sets of times (unfinished runs stand at the cap)."""
    if len(set(t1.tolist() + t2.tolist())) == 1:
        return 1.0
    return float(stats.mannwhitneyu(t1, t2, alternative="two-sided").pvalue)


# --------------------------------------------------------------------- part 1
def part1(L):
    L("PART 1. The clean control against M6")
    runs = load("p1")
    m6 = json.loads((ROOT / "docs" / "m6" / "logs" / "results.json").read_text())
    out = RESULTS["p1"] = {}
    for tiles, lay in ((521, "clean_521"), (1364, "clean")):
        old, new = runs[f"m6_p1_quench_{tiles}"], runs[f"c_quench_{lay}"]
        k_old = sum(r["final_energy"] > 2 for r in old)
        k_new = sum(r["final_energy"] > 2 for r in new)
        record = m6["p1"][str(tiles)]
        L(f"  zero-temperature quench, {tiles} tiles: stuck above energy 2: M6's sampler "
          f"{rate(k_old, len(old))}; M6's record {record['stuck']}/{record['runs']}; "
          f"M7's sampler {rate(k_new, len(new))}")
        if not P.DRY:
            L.criterion("1.1", f"M6's own code repeats M6's record on {tiles} tiles "
                               f"({k_old} against {record['stuck']} stuck runs)",
                        k_old == record["stuck"] and len(old) == record["runs"])
        z = two_shares(k_new, len(new), k_old, len(old))
        L.criterion("1.2", f"stuck share of the two samplers on {tiles} tiles agrees (z = {z:+.2f})",
                    abs(z) < LIMIT)
        old, new = runs[f"m6_p3_hold_{tiles}_3.5"], runs[f"c_hold_{lay}"]
        (t_old, d_old), (t_new, d_new) = times_of(old), times_of(new)
        text_old, v_old = median_text(t_old, d_old)
        text_new, v_new = median_text(t_new, d_new)
        p = rank_p(t_old, t_new)
        L(f"  holding at beta 3.5, {tiles} tiles, sweeps to energy 2 (median): M6's sampler {text_old}, "
          f"healed {int(d_old.sum())}/{len(old)}; M7's sampler {text_new}, healed {int(d_new.sum())}/{len(new)}; "
          f"M6's record {m6['p3'][str(tiles)]['3.5']['median'][0]:.0f}")
        L.criterion("1.3", f"times to heal of the two samplers on {tiles} tiles have the same "
                           f"distribution (rank test p = {p:.3f})", p > P_LIMIT)
        out[str(tiles)] = {"stuck_m6": [k_old, len(runs[f'm6_p1_quench_{tiles}'])], "stuck_m7": [k_new, len(runs[f'c_quench_{lay}'])],
                           "z": z, "median_m6": v_old, "median_m7": v_new, "p": p}
    old, new = runs["m6_p4_linear_beta_1364_1"], runs["c_cool_clean"]
    k_old, k_new = sum(r["final_energy"] == 2 for r in old), sum(r["final_energy"] == 2 for r in new)
    record = [e for e in m6["p4"]["linear_beta_1364"] if e["total"] == 1][0]
    z = two_shares(k_new, len(new), k_old, len(old))
    L(f"  cooling (beta 0 to 4 over N sweeps, then zero temperature), 1,364 tiles, healed: M6's sampler "
      f"{rate(k_old, len(old))}; M6's record {record['healed']}/{record['runs']}; M7's sampler {rate(k_new, len(new))}")
    if not P.DRY:
        L.criterion("1.1", f"M6's own code repeats M6's record for this cooling ({k_old} against "
                           f"{record['healed']} healed)", k_old == record["healed"])
    L.criterion("1.4", f"healed share after cooling agrees between the samplers (z = {z:+.2f})", abs(z) < LIMIT)
    out["cool"] = {"healed_m6": [k_old, len(old)], "healed_m7": [k_new, len(new)], "z": z}


# --------------------------------------------------------------------- part 2
def part2(L):
    L("PART 2. What flips cannot change")
    names = [(part, name) for part in P.PARTS for name, (runner, _) in P.conditions(part).items()
             if runner == "open"]
    totals, n_runs, below, pin_bad, pin_runs = {}, 0, 0, 0, 0
    for part, name in names:
        specs = P.conditions(part)[name][1]
        results = C.run_condition(name, specs)
        lay = C.layout(specs[0]["layout"])
        for r in results:
            n_runs += 1
            for key, ok in r["checks"].items():
                totals.setdefault(key, [0, 0])
                totals[key][0] += bool(ok)
                totals[key][1] += 1
            below += r["final_energy"] < lay.bound or r["final"]["ribbons"]["bound"] != lay.bound
            if lay.kind == "pin" and lay.periods is not None:
                pin_runs += 1
                rib = r["final"]["ribbons"]
                pin_bad += bool(rib["net_changed"] or rib["open_with_net"] or lay.open_ribbons)
    words = {"recount": "energy recounted from nothing equals the running energy",
             "ribbon_count": "mismatches counted ribbon by ribbon (own code) equal the energy",
             "invariants": "end rungs, crossings and lean sums of every ribbon as at the start",
             "closed_rule": "every closed ribbon has net side = half its lean sum",
             "walls": "every wall vertex still there",
             "tiles": "number of tiles as at the start"}
    L(f"  {n_runs} runs of the M7 sampler in {len(names)} conditions; the ribbon balance "
      "2 net + exit - entry = D is asserted for every ribbon of every final state")
    for key, text in words.items():
        k, n = totals.get(key, [0, 0])
        L.criterion("2.1", f"{text}: {k} of {n} runs", k == n and n == n_runs)
    L.criterion("2.2", f"pinned regions on a periodic cell leave every ribbon closed and no net side "
                       f"changed: {pin_runs - pin_bad} of {pin_runs} runs", pin_bad == 0 and pin_runs > 0)
    L.criterion("2.3", f"no final energy below the ribbon bound of its layout, bound unchanged: "
                       f"{n_runs - below} of {n_runs} runs", below == 0)
    rings = (C.LOGS / "rings.log").read_text()
    constant = "height and ribbon data constant inside every flip group, all rings: True" in rings
    joined = "four-level tilings joined by flips in every ring: True" in rings
    two = "ring K has two heights that flips do not join: True" in rings
    counted = len(re.findall(r"^ring [A-E]:", rings, flags=re.M))
    L(f"  small rings listed without flips (docs/m7/logs/rings.log): {counted} rings cut from cells, and ring K")
    L.criterion("2.4", "five rings cut from cells: one height, one flip group, ribbon data the same in "
                       "every tiling of a group; four-level tilings joined by flips",
                constant and joined and counted == 5)
    L.criterion("2.4", "ring K (decagonal hole in a decagon) has two heights that flips do not join", two)
    exact = (C.LOGS / "exact_small.log").read_text()
    same = exact.count("the same in every state checked: True")
    pairs = re.findall(r"lowest energy (\d+) .*?ribbon bound (\d+)", exact)
    L.criterion("2.5", f"29-tile cell, clean and with three obstacles, every state listed: ribbon data "
                       f"the same in all states ({same} of 4 systems), lowest energy not below the bound "
                       f"({', '.join(a + ' / ' + b for a, b in pairs)})",
                same == 4 and len(pairs) == 4 and all(int(a) >= int(b) for a, b in pairs))
    RESULTS["p2"] = {"runs": n_runs, "checks": totals, "pin_runs": pin_runs}


# --------------------------------------------------------------------- part 3
def reference_energies():
    """Lowest zero-temperature energy seen for each layout in parts 2, 4 and 5 (an upper
    bound on the true lowest energy; the ribbon bound is a lower bound)."""
    ref = {}
    for part in ("p2", "p4", "p5"):
        for name, results in load(part).items():
            lay = P.conditions(part)[name][1][0]["layout"]
            low = min(r["final_energy"] if part != "p5" else
                      (r["lowest_reached"] if r["lowest_reached"] is not None else r["hot_energy"])
                      for r in results)
            ref[lay] = min(ref.get(lay, low), low)
    return ref


def zone_text(lay, results, key=lambda r: r["final"]["by_zone"]):
    z = np.array([key(r) for r in results], dtype=float)
    names = ("wall", "rim", "bulk")
    return ", ".join(f"{names[k]} {pm(z[:, k], 2)}" for k in range(3) if lay.edges_by_zone[k])


def part3(L):
    L("PART 3. The table: cooling with every layout")
    runs = load("p2")
    ref = reference_energies()
    out = RESULTS["p3"] = {}
    L("  layout: tiles, obstacle tiles, vertices; ribbon bound; lowest energy seen (E_ref)")
    for name in C.LAYOUTS:
        lay = C.layout(name)
        L(f"    {name}: {lay.counts['tiles']} tiles, {lay.obstacle_tiles if lay.kind != 'none' else 0} in the obstacle, "
          f"{lay.n} vertices, {lay.open_ribbons} open and {lay.closed_ribbons} closed ribbons; bound {lay.bound}; "
          f"E_ref {ref[name]}; start (ideal tiling) energy {lay.start_energy}")
    complete, worse = True, []
    for name in C.LAYOUTS:
        lay = C.layout(name)
        out[name] = {"E_ref": ref[name], "bound": lay.bound, "kind": lay.kind, "tiles": lay.counts["tiles"],
                     "obstacle_tiles": lay.obstacle_tiles, "edges_by_zone": lay.edges_by_zone,
                     "edges_by_bin": lay.edges_by_bin.tolist()}
        for schedule in ("fast", "slow"):
            results = runs[f"cool_{schedule}_{name}"]
            complete &= len(results) >= (10 if not P.DRY else 4)
            e = np.array([r["final_energy"] for r in results], dtype=float)
            at = int((e == ref[name]).sum())
            rib = [r["final"]["ribbons"] for r in results]
            excess = [r["final"]["window"]["excess"] for r in results]
            w2 = [r["final"]["W2"] for r in results]
            order = [r["final"]["order_mean"] for r in results]
            L(f"  {name}, {schedule}: {len(results)} runs; final energy {pm(e, 2)}, lowest {int(e.min())}, "
              f"highest {int(e.max())}; at E_ref {rate(at, len(results))}")
            L(f"      mismatches left: {zone_text(lay, results)}; pairs on one ribbon "
              f"{pm([x['pairs'] for x in rib], 2)}; unpaired {pm([x['unpaired'] for x in rib], 2)}; "
              f"open ribbons whose net side changed {pm([x['net_changed'] for x in rib], 2)}")
            L(f"      window excess {pm(excess, 4)}; W2 {pm(w2, 4)}; local order {pm(order, 4)}")
            m, err = mean_with_error(e)
            by_bin = np.array([r["final"]["by_bin"] for r in results], dtype=float)
            osum = np.array([r["final"]["order_sum"] for r in results], dtype=float).sum(axis=0)
            on = np.array([r["final"]["order_n"] for r in results], dtype=float).sum(axis=0)
            out[name][schedule] = {"runs": len(results), "E": [m, err], "at_ref": [at, len(results)],
                                   "levels": {str(int(k)): int((e == k).sum()) for k in np.unique(e)},
                                   "by_zone": np.array([r["final"]["by_zone"] for r in results], dtype=float).mean(axis=0).tolist(),
                                   "by_bin": by_bin.mean(axis=0).tolist(),
                                   "by_bin_err": (by_bin.std(axis=0, ddof=1) / math.sqrt(len(results))).tolist(),
                                   "order_by_bin": (osum / np.maximum(on, 1)).tolist(),
                                   "excess": list(mean_with_error(excess)), "W2": list(mean_with_error(w2)),
                                   "order": list(mean_with_error(order)),
                                   "pairs": list(mean_with_error([x["pairs"] for x in rib])),
                                   "net_changed": list(mean_with_error([x["net_changed"] for x in rib]))}
        z = z_of([r["final_energy"] for r in runs[f"cool_slow_{name}"]],
                 [r["final_energy"] for r in runs[f"cool_fast_{name}"]])
        out[name]["z_slow_fast"] = z
        if z > LIMIT:
            worse.append(name)
    L.criterion("3.1", f"table complete: {len(OBSTACLES)} obstacle layouts (3 or more asked), 3 controls, "
                       f"two schedules, 10 or more seeds each, every number with its error", complete and len(OBSTACLES) >= 3)
    a, b = runs["cool_fast_clean"], load("p1")["c_cool_clean"]
    z = two_shares(sum(r["final_energy"] == 2 for r in a), len(a), sum(r["final_energy"] == 2 for r in b), len(b))
    L.criterion("3.2", f"the clean row of the table agrees with part 1's cooling runs (other seeds; z = {z:+.2f})",
                abs(z) < LIMIT)
    lows = {name: ref[name] for name in CELL_PINS}
    L.criterion("3.3", f"pinned regions on cells: lowest energy stays 2 ({lows})", all(v == 2 for v in lows.values()))
    lows = {name: ref[name] for name in CELL_PORES}
    L.criterion("3.4", f"pores on cells: lowest energy seen is below 2 ({lows})", all(v < 2 for v in lows.values()))
    L.criterion("3.5", f"the slower schedule never ends higher than the faster one by more than three "
                       f"standard errors (layouts where it does: {worse or 'none'})", not worse)


# --------------------------------------------------------------------- part 4
def part4(L):
    L("PART 4. Equilibrium near walls (mismatches per shared edge)")
    runs = load("p3")
    out = RESULTS["p4"] = {}
    for name in P.EQ_LAYOUTS:
        lay = C.layout(name)
        edges = np.array(lay.edges_by_zone, dtype=float)
        out[name] = {}
        for beta in P.EQ_BETAS:
            hot, ideal = runs[f"eq_{name}_{beta}_hot"], runs[f"eq_{name}_{beta}_ideal"]
            both = hot + ideal
            e_hot = [r["readings"]["E"] for r in hot]
            e_ideal = [r["readings"]["E"] for r in ideal]
            z = z_of(e_hot, e_ideal)
            zones = np.array([r["readings"]["by_zone"] for r in both], dtype=float)
            dens = zones / np.where(edges > 0, edges, 1.0)
            drift = [r["readings"]["E_halves"][1] - r["readings"]["E_halves"][0] for r in both]
            text = f"  {name}, beta {beta}: mean energy hot start {pm(e_hot, 2)}, ideal start {pm(e_ideal, 2)} (z = {z:+.2f})"
            text += f"; second half minus first half {pm(drift, 2)}"
            L(text)
            parts = []
            for k, zone in enumerate(("wall", "rim", "bulk")):
                if edges[k]:
                    parts.append(f"{zone} {pm(dens[:, k], 5)}")
            line = "      per shared edge: " + ", ".join(parts)
            entry = {"E_hot": list(mean_with_error(e_hot)), "E_ideal": list(mean_with_error(e_ideal)), "z": z,
                     "drift": list(mean_with_error(drift)),
                     "density": [list(mean_with_error(dens[:, k])) if edges[k] else None for k in range(3)]}
            bins = np.array([r["readings"]["by_bin"] for r in both], dtype=float) / np.maximum(lay.edges_by_bin, 1)
            entry["by_bin"] = bins.mean(axis=0).tolist()
            entry["by_bin_err"] = (bins.std(axis=0, ddof=1) / math.sqrt(len(both))).tolist()
            if edges[0]:
                ratio = dens[:, 0] / dens[:, 2]
                m, err = mean_with_error(ratio)
                entry["wall_over_bulk"] = [m, err]
                line += f"; wall over bulk {m:.3f}({err:.3f})"
            if edges[1]:
                m, err = mean_with_error(dens[:, 1] / dens[:, 2])
                entry["rim_over_bulk"] = [m, err]
                line += f"; rim over bulk {m:.3f}({err:.3f})"
            L(line)
            out[name][str(beta)] = entry
            if beta < 4.0:
                L.criterion("4.1", f"{name}, beta {beta}: hot and ideal starts give the same mean energy "
                                   f"(z = {z:+.2f})", abs(z) < LIMIT)
    L("  like for like: (wall zone over bulk) with the obstacle, divided by the same ratio for the same "
      "zone of the clean cell (disc of radius 6 on 1,364 tiles)")
    for name in ("pin_m", "pore_m"):
        for beta in P.EQ_BETAS:
            (m, err), (m0, err0) = out[name][str(beta)]["wall_over_bulk"], out["clean"][str(beta)]["wall_over_bulk"]
            ratio = m / m0
            error = ratio * math.hypot(err / m, err0 / m0)
            out[name][str(beta)]["like_for_like"] = [ratio, error]
            L(f"    {name}, beta {beta}: {ratio:.3f}({error:.3f})")
            if name == "pin_m" and beta < 4.0:
                L.criterion("4.2", f"pinned region, beta {beta}: fewer mismatches next to the pinned tiles than "
                                   f"in the same zone without them (ratio {ratio:.3f}({error:.3f}))",
                            ratio + LIMIT * error < 1.0)
    L("  (beta 4 is reported without a criterion: the slow modes of M4 to M6 are longer than these runs)")


# --------------------------------------------------------------------- part 5
def part5(L):
    L("PART 5. Damage round the obstacle, then annealing")
    runs = load("p4")
    ref = reference_energies()
    out = RESULTS["p5"] = {}
    for name in P.DAMAGE_LAYOUTS:
        lay = C.layout(name)
        results = runs[f"damage_{name}"]
        e = np.array([r["final_energy"] for r in results])
        back = int((e <= lay.start_energy).sum())
        below = int((e < lay.start_energy).sum())
        at = int((e == ref[name]).sum())
        rib = [r["final"]["ribbons"] for r in results]
        moved = sum(1 for r, x in zip(results, rib) if r["final_energy"] < lay.start_energy and x["net_changed"])
        L(f"  {name}: start energy {lay.start_energy}; damaged vertices {results[0]['damage_vertices']}; energy after "
          f"damage {pm([r['damage_energy'] for r in results], 1)}; final {pm(e, 2)}; back at or below the start "
          f"{rate(back, len(results))}; at E_ref ({ref[name]}) {rate(at, len(results))}")
        L(f"      below the start energy: {below} runs, of which {moved} with a net side changed on an open "
          f"ribbon; left: {zone_text(lay, results)}; window excess "
          f"{pm([r['final']['window']['excess'] for r in results], 4)}")
        out[name] = {"start": lay.start_energy, "E": list(mean_with_error(e)), "back": [back, len(results)],
                     "at_ref": [at, len(results)], "below": below, "below_with_change": moved,
                     "damage": list(mean_with_error([r["damage_energy"] for r in results])),
                     "by_zone": np.array([r["final"]["by_zone"] for r in results], dtype=float).mean(axis=0).tolist()}
    k, n = out["clean"]["back"]
    L.criterion("5.1", f"clean control: damage in a disc heals back to energy 2 ({k} of {n} runs; 95% asked)",
                k >= 0.95 * n)


# --------------------------------------------------------------------- part 6
def part6(L):
    L("PART 6. Holding at beta 3.5 from a hot start: sweeps until an energy is first reached")
    runs = load("p5")
    ref = reference_energies()
    out = RESULTS["p6"] = {}
    for name in P.HOLD_LAYOUTS:
        results = runs[f"hold_{name}"]
        out[name] = {}
        levels = sorted({ref[name], 2, 4}, reverse=True)
        texts = []
        for level in levels:
            t, done = ladder_times(results, level)
            text, value = median_text(t, done)
            texts.append(f"energy {level}: {text}, reached {int(done.sum())}/{len(results)}")
            out[name][str(level)] = {"median": value, "reached": [int(done.sum()), len(results)],
                                     "times": t.tolist(), "done": done.tolist()}
        L(f"  {name} (E_ref {ref[name]}): " + "; ".join(texts))
    t_a, _ = ladder_times(runs["hold_clean"], 2)
    t_b, _ = times_of(load("p1")["c_hold_clean"])
    p = rank_p(t_a, t_b)
    L.criterion("6.1", f"clean control: time to energy 2 has the same distribution as in part 1 "
                       f"(other seeds; rank test p = {p:.3f})", p > P_LIMIT)


PART_FUNCTIONS = {"p1": part1, "p2": part2, "p3": part3, "p4": part4, "p5": part5, "p6": part6}


def main(argv):
    dry = "--dry" in argv
    if dry:
        P.DRY = True
        C.STORE_PREFIX = "dry_"
    chosen = [a for a in argv if a in PART_FUNCTIONS] or list(PART_FUNCTIONS)
    L = Log()
    L("M7 exit test" + (" (DRY: a tenth of the runs, pilot seeds)" if dry else ""))
    for part in chosen:
        L()
        PART_FUNCTIONS[part](L)
    L()
    passed = sum(ok for _, ok in L.criteria)
    L(f"CRITERIA: {passed} of {len(L.criteria)} passed")
    failed = [number for number, ok in L.criteria if not ok]
    if failed:
        L(f"failed: {', '.join(failed)}")
    C.LOGS.mkdir(parents=True, exist_ok=True)
    suffix = ("_dry" if dry else "") + ("" if len(chosen) == len(PART_FUNCTIONS) else "_" + "_".join(chosen))
    (C.LOGS / f"exit_test{suffix}.log").write_text("\n".join(L.lines) + "\n", encoding="utf-8")
    if len(chosen) == len(PART_FUNCTIONS):
        (C.LOGS / ("results_dry.json" if dry else "results.json")).write_text(
            json.dumps(RESULTS, indent=1, default=float), encoding="utf-8")
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
