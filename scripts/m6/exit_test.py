"""M6 exit test: the analysis of the production runs, with the criteria of
docs/m6/exit-test.md (Section 2), fixed before the first production run.

  python scripts/m6/exit_test.py            every part (runs what is not yet in the store)
  python scripts/m6/exit_test.py p1 p4      only these parts
  python scripts/m6/exit_test.py --dry      the same analysis on a tenth of the runs with pilot
                                            seeds (made before production, to test this script)

Log: docs/m6/logs/exit_test.log (all parts) or exit_test_<parts>.log; numbers for the
figures: docs/m6/logs/results.json.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts.m6 import parts as P  # noqa: E402
from scripts.m6.common import (DATA, LOGS, SIZES, Log, free_plateau, healed, lowest_sets, rebuild,  # noqa: E402
                               run_condition, way_down)
from src.annealing.survival import mean_with_error, quantile_time, wilson  # noqa: E402

RESULTS = {}
REFERENCES_ODD = {3.0: 95.0, 3.5: 241.0, 4.0: 744.0}       # brain-map note 19 (one run, two lags)
M5_STUCK = (3, 20)                                         # M5: zero-temperature quenches on 76 tiles


def load(part):
    return {name: (specs, run_condition(name, specs)) for name, specs in P.conditions(part).items()}


def rate(k, n):
    p, lo, hi = wilson(k, n)
    return f"{k}/{n} = {p:.3f} [{lo:.3f}, {hi:.3f}]"


def times_of(results, key="first_passage"):
    """(times in sweeps with the cap for unfinished runs, finished flags)."""
    t = np.array([(r[key] if r[key] is not None else r["attempts"]) / r["n"] for r in results], dtype=float)
    return t, np.array([r[key] is not None for r in results])


def median_ci(results, key="first_passage", q=0.5):
    t, done = times_of(results, key)
    return quantile_time(t, done, q, resamples=1000, seed=1)


def fmt_time(v):
    value, lo, hi = v
    f = lambda x: "not reached" if x == math.inf else f"{x:.1f}"  # noqa: E731
    return f"{f(value)} [{f(lo)}, {f(hi)}]"


def power_law(sizes, values, errors):
    """Weighted straight line of ln value against ln size: (exponent, its error, chi2, dof)."""
    x, y = np.log(sizes), np.log(values)
    w = (np.array(values) / np.array(errors)) ** 2
    a = np.vstack([np.ones_like(x), x]).T
    cov = np.linalg.inv(a.T @ (a * w[:, None]))
    par = cov @ (a.T @ (w * y))
    chi2 = float((w * (y - a @ par) ** 2).sum())
    return float(par[1]), float(math.sqrt(cov[1, 1])), chi2, len(x) - 2, float(math.exp(par[0]))


# ------------------------------------------------------------------ part 1
def part1(log):
    log.say("\nPart 1. Quench at zero temperature from a hot start (only moves that do not raise the energy)")
    data = load("p1")
    out = {}
    for tiles in (29,) + SIZES:
        specs, res = data[f"p1_quench_{tiles}"]
        n, ok = len(res), healed(res)
        stuck = [r["final_energy"] for r in res if r["final_energy"] != 2]
        levels = dict(sorted({e: stuck.count(e) for e in set(stuck)}.items()))
        good = [r for r in res if r["final_energy"] == 2]
        sweeps = np.array([r["first_passage"] / r["n"] for r in good])
        moves = np.array([r["first_passage_moves"] for r in good], dtype=float)
        sets = {k: sum(1 for r in good if r["final"].get("set") == k) for k in ("A", "B", "other")}
        out[tiles] = {"runs": n, "stuck": n - ok, "levels": levels, "median_sweeps": float(np.median(sweeps)),
                      "mean_sweeps": mean_with_error(sweeps), "mean_moves": mean_with_error(moves), "sets": sets}
        log.say(f"  {tiles:5d} tiles: stuck above energy 2 after {P.QUENCH} N sweeps: {rate(n - ok, n)}; stopped at "
                f"energy -> runs {levels}")
        log.say(f"        healed runs: median {np.median(sweeps):.1f} sweeps, mean {sweeps.mean():.1f}({sweeps.std(ddof=1) / math.sqrt(len(sweeps)):.1f}), "
                f"longest {sweeps.max():.1f} = {sweeps.max() / tiles:.2f} N; accepted moves to heal: mean "
                f"{moves.mean():.0f}({moves.std(ddof=1) / math.sqrt(len(moves)):.0f})"
                + f"; end set A / B / neither: {sets['A']} / {sets['B']} / {sets['other']}")
    log.line("1.1 control: every quench on the 29-tile cell reaches energy 2 (no state of that cell is a trap, exact listing)",
             out[29]["stuck"] == 0, f"{out[29]['runs'] - out[29]['stuck']} of {out[29]['runs']}")
    p76 = out[76]["stuck"] / out[76]["runs"]
    pval = stats.binomtest(M5_STUCK[0], M5_STUCK[1], p76).pvalue if 0 < p76 < 1 else 0.0
    log.line("1.2 the stuck share on 76 tiles agrees with M5's 3 of 20 (two-sided binomial p > 0.01)", pval > 0.01,
             f"share here {p76:.3f}, p = {pval:.2f}")

    # traps: the free-flip plateau of every stuck run on 76 and 199 tiles
    cache_path = DATA / ("traps_dry.json" if P.DRY else "traps.json")
    cache = json.loads(cache_path.read_text()) if cache_path.exists() else {}
    verdicts = {}
    for tiles, limit in ((76, 200000), (199, 20000), (521, 10000)):
        specs, res = data[f"p1_quench_{tiles}"]
        stuck = [(s, r) for s, r in zip(specs, res) if r["final_energy"] != 2]
        if tiles == 521:
            stuck = stuck[:40]
        rows = []
        for spec, r in stuck:
            if spec["seed"] not in cache:
                sampler = rebuild(spec)
                assert sampler.energy == r["final_energy"]
                states, lowering, complete = free_plateau(sampler, limit=limit, stop_at_lowering=True)
                entry = {"energy": sampler.energy, "plateau": len(states), "lowering": lowering, "complete": complete}
                if tiles == 76:
                    found, seen, done = way_down(sampler, 2)
                    entry["down_at_2"] = [found, seen, done]
                cache[spec["seed"]] = entry
                cache_path.write_text(json.dumps(cache))
            rows.append(cache[spec["seed"]])
        traps = sum(1 for e in rows if e["complete"] and e["lowering"] == 0)
        slow = sum(1 for e in rows if e["lowering"] > 0)
        undecided = len(rows) - traps - slow
        sizes = {}
        for e in rows:
            if e["complete"] and e["lowering"] == 0:
                sizes.setdefault(e["energy"], []).append(e["plateau"])
        verdicts[tiles] = {"listed": len(rows), "traps": traps, "with_lowering_flip": slow, "undecided": undecided,
                           "plateau_sizes": {k: sorted(set(v)) for k, v in sorted(sizes.items())}}
        log.say(f"  {tiles:5d} tiles: {len(rows)} stuck runs examined: {traps} true traps (whole plateau listed, no lowering "
                f"flip anywhere), {slow} with a lowering flip on the plateau (not traps), {undecided} undecided (plateau "
                f"above {limit} states); plateau sizes by energy {verdicts[tiles]['plateau_sizes']}")
        if tiles == 76:
            depth2 = sum(1 for e in rows if e.get("down_at_2", [False])[0])
            verdicts[76]["depth_2"] = depth2
    v = verdicts[76]
    log.line("1.3 76 tiles: the plateau of every stuck run is listed completely, so each is decided",
             v["undecided"] == 0, f"{v['traps']} traps, {v['with_lowering_flip']} not traps, of {v['listed']}")
    log.line("1.4 76 tiles: every trap has a way down that climbs by 2 at most (depth 2)", v["depth_2"] == v["traps"] and v["traps"] > 0,
             f"{v['depth_2']} of {v['traps']}")
    for tiles in (76, 199, 521):
        s = out[tiles]["sets"]
        n = s["A"] + s["B"]
        pv = stats.binomtest(s["A"], n, 0.5).pvalue
        log.line(f"1.5 {tiles} tiles: healed quenches end in the two sets equally often (binomial p > 0.001) and in no third set",
                 pv > 0.001 and s["other"] == 0, f"A {s['A']}, B {s['B']}, neither {s['other']}, p = {pv:.3f}")
    sizes = list(SIZES)
    z, ze, chi2, dof, _ = power_law(sizes, [out[n]["mean_sweeps"][0] for n in sizes], [out[n]["mean_sweeps"][1] for n in sizes])
    zm, zme, chi2m, dofm, _ = power_law(sizes, [out[n]["mean_moves"][0] for n in sizes], [out[n]["mean_moves"][1] for n in sizes])
    log.say(f"  healed runs, five sizes: mean time in sweeps grows as N^{z:.3f}({ze:.3f}) (chi2 {chi2:.1f} on {dof}); mean number of "
            f"accepted moves as N^{zm:.3f}({zme:.3f}) (chi2 {chi2m:.1f} on {dofm}). Bodini et al. conjecture N^1.5 moves on "
            f"average for their process on planar tilings (background, not a test).")
    out["traps"] = verdicts
    out["exponent_sweeps"], out["exponent_moves"] = (z, ze, chi2, dof), (zm, zme, chi2m, dofm)
    RESULTS["p1"] = out


# ------------------------------------------------------------------ part 2
def decay_time(times, a, b):
    """Decay time of (mean_a - mean_b) / 2 from a weighted line through its logarithm, over
    the readings after the first where the signal is above three of its errors.
    Returns (tau, amplitude, chi2, dof) or None."""
    m = (a.mean(0) - b.mean(0)) / 2
    e = np.sqrt(a.var(0, ddof=1) / len(a) + b.var(0, ddof=1) / len(b)) / 2
    good = [k for k in range(2, len(times)) if abs(m[k]) > 3 * e[k] and m[k] * m[2] > 0]
    if len(good) < 4:
        return None
    t = np.array(times, dtype=float)[good]
    y = np.log(np.abs(m[good]))
    w = (np.abs(m[good]) / e[good]) ** 2
    mat = np.vstack([np.ones_like(t), t]).T
    cov = np.linalg.inv(mat.T @ (mat * w[:, None]))
    par = cov @ (mat.T @ (w * y))
    chi2 = float((w * (y - mat @ par) ** 2).sum())
    return -1.0 / par[1], math.exp(par[0]), chi2, len(good) - 2


def part2(log):
    log.say("\nPart 2. The slow odd mode on 76 tiles, from 2,000 starts in each half-turn image")
    data = load("p2")
    signals = {"set": lambda o: {"A": 1.0, "B": -1.0}.get(o["set"], 0.0), "odd (1,0)": lambda o: o["odd"][0],
               "odd (0,1)": lambda o: o["odd"][1], "mean index": lambda o: o["index"]}
    out = {}
    for beta, span in P.ODD_RANGE.items():
        times = [int(round(span * k / P.ODD_POINTS)) for k in range(P.ODD_POINTS + 1)]
        res = {start: data[f"p2_odd_{beta}_{start}"][1] for start in ("ideal", "turned")}
        row = {}
        for name, get in signals.items():
            a = np.array([[get(o) for o in r["observed"]] for r in res["ideal"]])
            b = np.array([[get(o) for o in r["observed"]] for r in res["turned"]])
            fit = decay_time(times, a, b)
            if fit is None:
                row[name] = None
                continue
            groups = 20                 # error: the fit made again with one twentieth of the chains left out
            jack = []
            for g in range(groups):
                keep = np.arange(len(a)) % groups != g
                f = decay_time(times, a[keep], b[keep])
                if f:
                    jack.append(f[0])
            err = math.sqrt((len(jack) - 1) / len(jack) * sum((x - np.mean(jack)) ** 2 for x in jack)) if len(jack) > 1 else float("nan")
            row[name] = (fit[0], err, fit[1], fit[2], fit[3])
        out[beta] = row
        log.say(f"  beta {beta}: decay time of (start in A) - (start in B), sweeps: " + "; ".join(
            f"{name} {v[0]:.0f}({v[1]:.0f}) [amplitude {v[2]:.3f}, chi2 {v[3]:.1f} on {v[4]}]" if v else f"{name}: too weak"
            for name, v in row.items()) + f"; References thread: {REFERENCES_ODD[beta]:.0f}")
    three = ("set", "odd (1,0)", "odd (0,1)")
    ok = all(out[b][n] is not None for b in out for n in three)
    worst = 0.0
    if ok:
        for b in out:
            for i in range(3):
                for j in range(i):
                    x, y = out[b][three[i]], out[b][three[j]]
                    worst = max(worst, abs(x[0] - y[0]) / math.hypot(x[1], y[1]))
    log.line("2.1 the set indicator and the two torus quantities give the same decay time at each temperature (within "
             "three combined errors; they share their chains, so this is a loose test)", ok and worst <= 3.0, f"largest difference {worst:.1f} errors")
    ok2, detail = ok, []
    for b in out:
        if out[b]["set"]:
            tau, err = out[b]["set"][:2]
            tol = max(3 * err, 0.2 * REFERENCES_ODD[b])
            ok2 = ok2 and abs(tau - REFERENCES_ODD[b]) <= tol
            detail.append(f"beta {b}: {tau:.0f}({err:.0f}) vs {REFERENCES_ODD[b]:.0f}")
    log.line("2.2 the decay times of the set indicator agree with the References thread's 95, 241, 744 sweeps "
             "(within 20% or three errors, whichever is larger)", ok2, "; ".join(detail))
    if ok:
        betas = sorted(out)
        slope, se, chi2, dof, _ = power_law([math.exp(b) for b in betas], [out[b]["set"][0] for b in betas], [out[b]["set"][1] for b in betas])
        log.say(f"  ln(decay time) against beta: slope {slope:.2f}({se:.2f}) (chi2 {chi2:.1f} on {dof}); a single step of cost 2 gives 2.")
        out["slope"] = (slope, se)
    RESULTS["p2"] = {str(k): v for k, v in out.items()}


# ------------------------------------------------------------------ part 3
def part3(log):
    log.say(f"\nPart 3. Time to energy 2 at a fixed temperature, from a hot start (wait at most {P.CAP} N sweeps)")
    data = load("p3")
    out = {}
    for tiles in SIZES:
        log.say(f"  {tiles} tiles (holding temperature chosen from the pilot: beta {P.HEAL_BETA[tiles]})")
        row = {}
        for beta in P.HOLD_BETAS:
            res = data[f"p3_hold_{tiles}_{beta}"][1]
            done = sum(r["first_passage"] is not None for r in res)
            med, q90 = median_ci(res), median_ci(res, q=0.9)
            row[beta] = {"healed": done, "runs": len(res), "median": med, "q90": q90}
            log.say(f"    beta {beta}: reached energy 2 in {rate(done, len(res))}; median {fmt_time(med)} sweeps; "
                    f"nine runs in ten by {fmt_time(q90)}")
        out[tiles] = row
    for tiles in SIZES:
        best = min(out[tiles][b]["median"][0] for b in P.HOLD_BETAS)
        mine = out[tiles][P.HEAL_BETA[tiles]]["median"][0]
        log.line(f"3.1 {tiles} tiles: the holding temperature chosen from the pilot is within a factor 1.5 of the best "
                 f"measured median", mine <= 1.5 * best, f"{mine:.1f} against best {best:.1f} sweeps")
    RESULTS["p3"] = {str(n): {str(b): v for b, v in row.items()} for n, row in out.items()}


# ------------------------------------------------------------------ part 4
def part4(log):
    log.say(f"\nPart 4. Cooling schedules of different length, each ended by {P.SETTLE} N sweeps at zero temperature")
    data = load("p4")
    out = {}
    for tiles in (76, 521, 1364, 3571):
        kinds = ("linear_beta",) if tiles == 3571 else ("linear_beta", "linear_T", "geometric_T")
        for kind in kinds:
            log.say(f"  {tiles} tiles, {kind.replace('_', ' ')}: mismatches left above the lowest 2 (mean over runs), share healed")
            curve = []
            for total in P.TOTALS:
                res = data[f"p4_{kind}_{tiles}_{total}"][1]
                left = mean_with_error([r["final_energy"] - 2 for r in res])
                before = float(np.mean([r["stage_energy"][-2] - 2 for r in res]))
                curve.append({"total": total, "left": left, "healed": healed(res), "runs": len(res), "before": before})
                log.say(f"    length {total:7.4f} N sweeps: left {left[0]:.3f}({left[1]:.3f}); healed {rate(healed(res), len(res))}; "
                        f"before the zero-temperature stretch {before:.2f}")
            out[f"{kind}_{tiles}"] = curve
            ok = all(curve[k + 1]["left"][0] <= curve[k]["left"][0] + 2 * math.hypot(curve[k]["left"][1], curve[k + 1]["left"][1]) + 1e-12
                     for k in range(len(curve) - 1))
            log.line(f"4.2 {tiles} tiles, {kind.replace('_', ' ')}: the mismatches left do not rise as the schedule gets longer "
                     f"(within two combined errors)", ok)
    for tiles, floor in ((76, 0.90), (521, 0.90), (1364, 0.90), (3571, 0.85)):
        last = out[f"linear_beta_{tiles}"][-1]
        p, lo, hi = wilson(last["healed"], last["runs"])
        log.line(f"4.1 {tiles} tiles: at the slowest schedule (linear in beta, 16 N sweeps) the tiling returns to energy 2; "
                 f"lower end of the 95% interval of the success rate at least {floor}", lo >= floor,
                 rate(last["healed"], last["runs"]))
    for tiles in (521, 1364):
        rows = {}
        for kind in ("peak_weighted", "cold_weighted"):
            res = data[f"p4_{kind}_{tiles}_1"][1]
            rows[kind] = (mean_with_error([r["final_energy"] - 2 for r in res]), healed(res), len(res))
        even = next(c for c in out[f"linear_beta_{tiles}"] if c["total"] == 1)
        log.say(f"  {tiles} tiles, N sweeps in all: half of the time at the specific-heat peak (beta 1.5 to 2.5): left "
                f"{rows['peak_weighted'][0][0]:.3f}({rows['peak_weighted'][0][1]:.3f}), healed {rate(*rows['peak_weighted'][1:])}; "
                f"half at the three coldest steps: left {rows['cold_weighted'][0][0]:.3f}({rows['cold_weighted'][0][1]:.3f}), "
                f"healed {rate(*rows['cold_weighted'][1:])}; evenly spread: left {even['left'][0]:.3f}({even['left'][1]:.3f}), "
                f"healed {rate(even['healed'], even['runs'])}")
        out[f"weighting_{tiles}"] = {k: v for k, v in rows.items()}
    RESULTS["p4"] = out


# ------------------------------------------------------------------ part 5
def part5(log):
    log.say("\nPart 5. The temperatures of Tang and Jaric, in the cooling direction (their sentence: the lowest energy "
            "state 'is always obtained')")
    data = load("p5")
    out = {}
    for name, (specs, res) in data.items():
        per_step, tiles = name.split("_")[1], int(name.split("_")[2])
        reached = sum(r["first_passage"] is not None for r in res)
        at_end = healed(res)
        when = [r["first_passage"] / r["n"] / int(per_step[2:]) for r in res if r["first_passage"] is not None]
        mean_end = float(np.mean([r["final_energy"] - 2 for r in res]))
        out[name] = {"reached": reached, "runs": len(res), "at_end": at_end, "mean_end": mean_end}
        log.say(f"  {tiles:5d} tiles, {per_step[2:]} sweeps per temperature: reached energy 2 at some attempt in "
                f"{rate(reached, len(res))} (median in step {np.median(when) + 1:.1f} of 14); at energy 2 when the beta = 4 step "
                f"ends: {at_end}/{len(res)}; mean excess there {mean_end:.2f}")
    slow = [v for k, v in out.items() if "tj22000" in k]
    log.line("5.1 with 22,000 sweeps per temperature (their wait plus their shortest measurement) every run on 76, 521 and "
             "3,571 tiles reaches energy 2", all(v["reached"] == v["runs"] for v in slow))
    fast = [v for k, v in out.items() if "tj2000" in k]
    log.line("5.2 with 2,000 sweeps per temperature the share of runs that reach energy 2 has a lower 95% bound of at "
             "least 0.9 on every cell", all(wilson(v["reached"], v["runs"])[1] >= 0.9 for v in fast))
    RESULTS["p5"] = out


# ------------------------------------------------------------------ part 6
def part6(log):
    log.say(f"\nPart 6. Damage, then healing at the holding temperature (wait at most {P.CAP} N sweeps)")
    data = load("p6")
    p3 = load("p3")
    out = {}
    for name, (specs, res) in data.items():
        done = sum(r["first_passage"] is not None for r in res)
        med = median_ci(res)
        moves = [r["first_passage_moves"] for r in res if r["first_passage"] is not None]
        dmg = mean_with_error([r["damage_energy"] - 2 for r in res])
        out[name] = {"median": med, "healed": done, "runs": len(res), "damage": dmg, "moves": mean_with_error(moves)}
        log.say(f"  {name[3:]:18s}: mismatches after the damage {dmg[0]:.1f}({dmg[1]:.1f}); healed {rate(done, len(res))}; "
                f"median healing time {fmt_time(med)} sweeps; mean accepted moves {np.mean(moves):.0f}")
    meds = [out[f"p6_whole_{n}_0.0"]["median"] for n in SIZES]
    log.line("6.1 healing time after full damage: the median is reached on all five sizes and grows with size",
             all(m[0] < math.inf for m in meds) and all(meds[k + 1][0] > meds[k][0] for k in range(4)),
             "; ".join(f"{n}: {fmt_time(m)}" for n, m in zip(SIZES, meds)))
    if all(m[2] < math.inf for m in meds):
        errs = [max((m[2] - m[1]) / 3.92, 1e-9) for m in meds]
        z, ze, chi2, dof, _ = power_law(list(SIZES), [m[0] for m in meds], errs)
        zm, zme, chi2m, dofm, _ = power_law(list(SIZES), [out[f"p6_whole_{n}_0.0"]["moves"][0] for n in SIZES],
                                            [out[f"p6_whole_{n}_0.0"]["moves"][1] for n in SIZES])
        log.say(f"  median healing time in sweeps grows as N^{z:.3f}({ze:.3f}) (chi2 {chi2:.1f} on {dof}); mean accepted moves "
                f"as N^{zm:.3f}({zme:.3f}) (chi2 {chi2m:.1f} on {dofm}). The holding temperature differs between sizes.")
        out["exponent"] = (z, ze, chi2, dof)
    worst = 1.0
    for n in SIZES:
        a, _ = times_of(data[f"p6_whole_{n}_0.0"][1])
        b, _ = times_of(p3[f"p3_hold_{n}_{P.HEAL_BETA[n]}"][1])
        worst = min(worst, stats.mannwhitneyu(a, b, alternative="two-sided").pvalue)
    log.line("6.2 healing after full damage of the ideal tiling takes as long as healing from a hot start at the same "
             "temperature (rank test on each size, smallest p > 0.001): the damage, not the history, sets the time", worst > 0.001,
             f"smallest p = {worst:.3f}")
    for n in (76, 521, 1364):
        m = [out[f"p6_whole_{n}_{b}"]["median"] for b in (2.0, 1.0, 0.0)]
        log.line(f"6.3 {n} tiles: more damage does not heal faster (medians for damage at beta 2, 1, 0; each at most the "
                 f"upper end of the next one's interval)", m[0][0] <= m[1][2] and m[1][0] <= m[2][2],
                 "; ".join(fmt_time(x) for x in m))
    RESULTS["p6"] = out


# ------------------------------------------------------------------ part 7
def part7(log):
    log.say("\nPart 7. The second acceptance rule: heat bath, 1 / (1 + exp(beta dE)); a free move is taken half the time")
    data, p1, p3, p4 = load("p7"), load("p1"), load("p3"), load("p4")
    out = {}
    for tiles in (76, 521):
        hb, me = data[f"p7_quench_{tiles}"][1], p1[f"p1_quench_{tiles}"][1]
        k1, n1, k2, n2 = len(hb) - healed(hb), len(hb), len(me) - healed(me), len(me)
        pooled = (k1 + k2) / (n1 + n2)
        z = (k1 / n1 - k2 / n2) / math.sqrt(pooled * (1 - pooled) * (1 / n1 + 1 / n2))
        th = np.array([r["first_passage"] / r["n"] for r in hb if r["final_energy"] == 2])
        tm = np.array([r["first_passage"] / r["n"] for r in me if r["final_energy"] == 2])
        ratio = np.median(th) / np.median(tm)
        rng = np.random.default_rng(7)
        boot = [np.median(rng.choice(th, len(th))) / np.median(rng.choice(tm, len(tm))) for _ in range(2000)]
        lo, hi = np.quantile(boot, [0.025, 0.975])
        out[tiles] = {"stuck_hb": (k1, n1), "stuck_metropolis": (k2, n2), "z": z, "ratio": (float(ratio), float(lo), float(hi))}
        log.say(f"  zero-temperature quench, {tiles} tiles: stuck {rate(k1, n1)} with heat bath, {rate(k2, n2)} with Metropolis "
                f"(difference {z:+.1f} standard errors); median time of healed runs {np.median(th):.1f} against {np.median(tm):.1f} "
                f"sweeps, ratio {ratio:.2f} [{lo:.2f}, {hi:.2f}]")
        log.line(f"7.1 {tiles} tiles: healed quenches take between one and two times as long with heat bath (lowering moves "
                 f"keep their rate, free moves have half of it); the interval of the ratio overlaps [1, 2]", lo <= 2.0 and hi >= 1.0)
    for total in (1 / 4, 1, 4):
        hb, me = data[f"p7_linear_beta_521_{total}"][1], p4[f"p4_linear_beta_521_{total}"][1]
        a, b = mean_with_error([r["final_energy"] - 2 for r in hb]), mean_with_error([r["final_energy"] - 2 for r in me])
        log.say(f"  521 tiles, linear in beta, {total} N sweeps: left {a[0]:.3f}({a[1]:.3f}) with heat bath, {b[0]:.3f}({b[1]:.3f}) "
                f"with Metropolis; healed {rate(healed(hb), len(hb))} against {rate(healed(me), len(me))}")
        out[f"cool_{total}"] = {"heat_bath": a, "metropolis": b}
    hb, me = data["p7_hold_521"][1], p3[f"p3_hold_521_{P.HEAL_BETA[521]}"][1]
    log.say(f"  521 tiles held at beta {P.HEAL_BETA[521]}: median time to energy 2 {fmt_time(median_ci(hb))} sweeps with heat bath, "
            f"{fmt_time(median_ci(me))} with Metropolis")
    RESULTS["p7"] = {str(k): v for k, v in out.items()}


# ------------------------------------------------------------------ part 8
def part8(log):
    tiles = 1364
    log.say(f"\nPart 8. Order coming back in time on {tiles} tiles (200 runs per protocol, hot start)")
    data = load("p8")
    out = {}
    w0, w0e = P.W0[tiles], P.W0_ERROR[tiles]
    for name, (specs, res) in data.items():
        times = np.array(specs[0]["readings"]) / tiles
        get = lambda f: np.array([[f(o) for o in r["observed"]] for r in res], dtype=float)  # noqa: E731
        e, w, outside = get(lambda o: o["E"] - 2), get(lambda o: o["W2"] - w0), get(lambda o: o["outside"])
        odd = [get(lambda o, k=k: o["odd"][k]) for k in (0, 1)]
        index = get(lambda o: o["index"] - 2.5)
        se = lambda x: x.std(0, ddof=1) / math.sqrt(len(x))  # noqa: E731
        log.say(f"  protocol '{name[3:]}': sweeps | mismatches above 2 | width above its zero-temperature average | vertices "
                f"outside their window (window at the mean)")
        for k in sorted(set(np.linspace(0, len(times) - 1, 9).astype(int))):
            log.say(f"    {times[k]:9.1f} | {e[:, k].mean():8.2f}({se(e)[k]:.2f}) | {w[:, k].mean():+.4f}({se(w)[k]:.4f}) | "
                    f"{outside[:, k].mean():7.2f}({se(outside)[k]:.2f})")
        zmax = 0.0
        for series in odd + [index]:
            s = se(series)
            ok = s > 0
            zmax = max(zmax, float(np.abs(series.mean(0)[ok] / s[ok]).max()))
        log.line(f"8.2 '{name[3:]}': the odd quantities (two torus quantities, mean index minus 2.5) average to zero over runs "
                 f"from a hot start at every reading (largest deviation below 4 standard errors)", zmax < 4.0, f"largest {zmax:.1f}")
        good = [r for r in res if r["final_energy"] == 2]
        wf = mean_with_error([r["final"]["W2"] for r in good])
        dev = (wf[0] - w0) / math.hypot(wf[1], w0e)
        text = (f"healed runs ({len(good)} of {len(res)}): final width {wf[0]:.5f}({wf[1]:.5f}) against the zero-temperature "
                f"average {w0:.5f}({w0e:.5f}) of M5, {dev:+.1f} errors")
        if name == "p8_hold":
            log.line("8.1 'hold': the width of healed runs after the zero-temperature stretch equals the average over all "
                     "lowest tilings (within three combined errors)", abs(dev) <= 3.0, text)
        else:
            log.say(f"    {text}")
        final_out = mean_with_error([r["final"]["outside"] for r in good])
        log.say(f"    vertices outside the window in healed runs at the end: {final_out[0]:.2f}({final_out[1]:.2f})")
        out[name] = {"times": times.tolist(), "E": e.mean(0).tolist(), "E_err": se(e).tolist(), "W": w.mean(0).tolist(),
                     "W_err": se(w).tolist(), "outside": outside.mean(0).tolist(), "outside_err": se(outside).tolist(),
                     "final_width": wf, "healed": len(good)}
    RESULTS["p8"] = out


PART_FUNCTIONS = {"p1": part1, "p2": part2, "p3": part3, "p4": part4, "p5": part5, "p6": part6, "p7": part7, "p8": part8}


def main(argv):
    dry = "--dry" in argv
    argv = [a for a in argv if a != "--dry"]
    if dry:       # the whole analysis on a tenth of the runs, with pilot seeds and its own store
        from scripts.m6 import common
        P.DRY, common.STORE_PREFIX = True, "dry_"
    chosen = argv or list(P.PARTS)
    log = Log()
    if dry:
        log.say("DRY RUN on pilot seeds, a tenth of the runs: a test of the analysis, not a result.")
    log.say("M6 exit test: annealing and healing of the four-level model on periodic cells")
    log.say("Criteria: docs/m6/exit-test.md, Section 2, fixed before the first production run. Time in sweeps of N attempts.")
    for part in chosen:
        PART_FUNCTIONS[part](log)
    log.say(f"\n{log.passed} of {log.passed + log.failed} lines pass.")
    suffix = ("_dry" if dry else "") + ("" if list(chosen) == list(P.PARTS) else "_" + "_".join(chosen))
    log.save(LOGS / f"exit_test{suffix}.log")
    path = LOGS / f"results{suffix}.json"
    path.write_text(json.dumps(RESULTS, indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o)))


if __name__ == "__main__":
    main(sys.argv[1:])
