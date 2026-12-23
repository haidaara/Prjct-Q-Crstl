"""The one requote of the M4 to M7 error bars with the revised error tool.

Protocol: gates/protocols/error-tool-revision.md, Sec. 6 (gates thread, 22 December 2026). It runs only
after gate G24b has passed. Every mean is formed again from the same chains; the table gives the old and
the new value and error, their ratio, the flags, the length in slow times and the degrees of freedom.

Parts:
- m5: every point of M5's scan and of the 29-tile fine grid. Old numbers: `scripts/m5/analysis.combine`
  with the tool as it stood before the revision (commit OLD). New ones: `errors.combine_series`, with
  `slow_time` by rule U3: the slowest pilot time for the even quantities, and for the mean index the
  odd-mode time where M6 measured it (76 tiles from beta 3 on), else "slow time not given". Specific
  heat: the group rule of gate G24b; exact by its factor at beta 0 (no error bar).
  Every row carries the chain length in tau_E (pilot value; exact table for 29 tiles); a specific heat
  from chains below U5 = 4,000 tau_E has the mark "c short" (gates thread, 23 December).
- m5more: the other means of M5's record: the two points run again with longer chains, the 9,349-tile
  cell, and the widths at zero temperature (cold chains; their slowest time was never measured, so
  their rows carry "slow time not given"). Chains: scripts/m5/rerun_untrusted.py, addendum.py,
  zero_temperature.py.
- verdicts: parts 3 to 7 of M5's exit test, analysis only, on the same chains, three times: with the old
  tool (must repeat the committed verdicts), with the revised tool, and with the revised tool where the
  error of a point is widened by student_factor(7, 0.9545) / 2 if its scatter error is the larger one.
  The widening goes through every fit and tolerance that uses a point's error; lines that use the
  chains' own errors (part 7) cannot feel it. The committed lines are read from the log.
- index: the mean index of the 76-tile cell at beta 3, 3.5 and 4 from 8 chains of 1,000 odd-mode times,
  half from each start (addition of the gates thread; record only). Exact value 2.5 by the half turn.
- m4 <folder>: the committed numbers of docs/m4/logs/exit_test.json against those of a full rerun of M4's
  exit test with the revised tool in <folder>, a copy of the tree. The means must agree in every digit.
- m67: M6 and M7 average independent runs, so nothing is computed again; the runs behind each kind of
  mean are listed with their degrees of freedom and Student's factors.
- fits: every size fit behind a published number of M5 (gates thread, 23 December): parts 4 to 6 of the
  exit test, zero_temperature.py (the width with W0) and addendum.py, analysis only, with the revised
  tool. Each fit gets chi-square, degrees of freedom, p and, where p < 0.05, the factor
  sqrt(chi2 / dof) on its errors. The lines of the three scripts are then judged again with the errors
  so widened. The common slope of part 4 is no call of `wls`; its chi-square is read from the results,
  and its error would be widened only if p were below 0.05 (the part stops then).
  Added on request: the energy with a term in 1/N^2 on the five cells; no line uses these fits.
  Correction (gates thread, 23 December, after ChatGPT's review R4 of the error tool): the first replay with
  the revised tool still took the internal error of a point from the weighted form of `combine_runs`. Now
  "revised", "student" and the fits use the group rule of `errors.combine_series`, sqrt(sum of the squared
  errors) / R (`group_runs`), and every point of the replay is checked to have the error of the table.
- table: writes gates/records/REQUOTE.md from the parts, rows for the gates thread first: error changed
  by more than 10%, a flag, or a changed verdict.

  python gates/requote.py m5 | m5more | verdicts | fits | index | m4 <folder> | m67 | table
"""
import json
import math
import subprocess
import sys
import tempfile
import types
from multiprocessing import Pool
from pathlib import Path

import numpy as np

import g24b_revised_error_tool as g24b
from common import RECORDS, ROOT
from g24_audit import ODD_76
from scripts.m5.common import run_chain, start_state
from scripts.m5.production import CHAINS, SMALL_BETAS, chain_settings, load_times, points, small_settings
from src.sampler import errors
from src.sampler.fast import FastSampler

OLD = "f40e4e6"                                      # the last commit before the revision
OUT = RECORDS / "requote"
U5 = 4000                                            # shortest chain for a specific heat, in tau_E (G24b)


def old_tool():
    code = subprocess.run(["git", "show", f"{OLD}:src/sampler/errors.py"], cwd=ROOT, check=True, capture_output=True, text=True).stdout
    module = types.ModuleType("src.sampler.errors_old")
    module.__package__ = "src.sampler"
    exec(compile(code, "errors_old.py", "exec"), module.__dict__)
    return module


OLD_TOOL = old_tool()


def old_point(series_list):
    """(mean, error) as `scripts/m5/analysis.combine` gave them with the old tool."""
    parts = [OLD_TOOL.mean_with_error(x) for x in series_list]
    means, own = [p["mean"] for p in parts], [p["error"] for p in parts]
    if min(own) <= 0:
        return float(np.mean(means)), max(means) - min(means)
    c = OLD_TOOL.combine_runs(means, own)
    return c["mean"], max(c["error"], c["error_internal"])


def row(name, old, new, slow, scale=1.0, tau_e=None):
    return {"name": name, "old": old[0] * scale, "old_error": old[1] * scale, "new": new["value"] * scale,
            "new_error": new["error"] * scale, "ratio": new["error"] / old[1] if old[1] > 0 else None, "dof": new["dof"],
            "flags": list(new["flags"]), "slow_times": slow, "tau_E": tau_e}


def m5_point(job):
    kind, tiles, beta, settings, slow, tau_e = job
    chains = [run_chain(**s) for s in settings]
    every, rows = settings[0]["every"], []
    length = settings[0]["samples"] * every
    in_tau_e = length / tau_e

    def add(label, series, time, scale=1.0):
        new = errors.combine_series(series, slow_time=None if time is None else time / every)
        rows.append(row(f"M5 {kind}, {tiles} tiles, beta {beta}: {label}", old_point(series), new,
                        None if time is None else length / time, scale, in_tau_e))
        return new

    add("energy per tile", [c["E"] for c in chains], slow, 1 / tiles)
    new_c = errors.combine_specific_heat([list(c["E"]) for c in chains], beta, tiles, None if slow is None else slow / every)
    pairs = [(v, e or 0.0) for v, e in new_c["chains"]]
    c = OLD_TOOL.combine_runs([v for v, _ in pairs], [max(e, 1e-12) for _, e in pairs])
    entry = row(f"M5 {kind}, {tiles} tiles, beta {beta}: specific heat", (c["mean"], max(c["error"], c["error_internal"])),
                new_c, length / slow, tau_e=in_tau_e)
    if beta == 0:
        entry.update(new_error=None, ratio=None, flags=["exact by its factor, no error bar"])
    elif in_tau_e < U5:
        entry["flags"].append("c short")
    rows.append(entry)
    if settings[0].get("phason", True):
        add("width W2", [c["W2"] for c in chains], slow)
        add("flippable places per tile", [c["flippable"] for c in chains], slow, 1 / tiles)
        add("mean index", [c["index"] for c in chains], ODD_76.get(beta) if tiles == 76 else None)
        for k in range(chains[0]["power"].shape[1]):
            add(f"power of wave {k + 1}", [c["power"][:, k] for c in chains], slow)
    return rows


def m5():
    times = load_times()
    jobs = [("scan", n, b, [chain_settings(n, b, s, times) for s in range(CHAINS)], times[(n, b)]["slowest"],
             times[(n, b)]["taus"]["E"]["tau"]) for n, b in points()]
    small = small_settings()
    jobs += [("grid", 29, b, [s for s in small if s["beta"] == b], g24b.slowest_even("cell29", b),
              g24b.S.exact_values("cell29", b)["tau"]["energy"]) for b in SMALL_BETAS]
    with Pool(4) as pool:
        rows = [r for part in pool.imap(m5_point, jobs, chunksize=1) for r in part]
    save("m5", rows)


def cold_point(settings):
    chains = [run_chain(**s) for s in settings]
    tiles, beta = settings[0]["tiles"], settings[0]["beta"]
    if any(c["E"].min() != c["E"].max() for c in chains):
        raise SystemExit(f"{tiles} tiles at beta {beta}: a cold chain left the lowest level.")
    rows = []
    for label, get in [("width W2", lambda c: c["W2"])] + [(f"power of wave {k + 1}", lambda c, k=k: c["power"][:, k]) for k in range(3)]:
        series = [get(c) for c in chains]
        rows.append(row(f"M5 zero temperature (beta {beta}), {tiles} tiles: {label}", old_point(series), errors.combine_series(series), None))
    return rows


def m5more():
    from scripts.m5 import addendum, rerun_untrusted, zero_temperature
    times, late = load_times(), addendum.load_times()
    jobs = [("longer chains", n, b, [rerun_untrusted.settings(n, b, s, times) for s in range(8, 16)], times[(n, b)]["slowest"],
             times[(n, b)]["taus"]["E"]["tau"]) for n, b in rerun_untrusted.POINTS]
    jobs += [("addendum", addendum.N, b, [addendum.settings(b, s, late) for s in range(8)], late[b]["slowest"], late[b]["taus"]["E"]) for b in addendum.BETAS]
    cold = [[zero_temperature.cold_settings(n, s) for s in range(4)] for n in zero_temperature.BASIC] + [[addendum.cold_settings(s) for s in range(4)]]
    with Pool(4) as pool:
        rows = [r for part in pool.imap(m5_point, jobs, chunksize=1) for r in part]
        rows += [r for part in pool.imap(cold_point, cold, chunksize=1) for r in part]
    save("m5more", rows)


def group_runs(means, own=None):
    """`combine_runs` with the internal error of the group rule (`errors.combine_series`)."""
    c = errors.combine_runs(means, own)
    if own is not None:
        c["error_internal"] = math.sqrt(math.fsum(e * e for e in own)) / len(own)
    return c


def same_as_table(scan):
    """Every mean and error of the replay's scan points is the one of the table's rows (parts m5)."""
    table = {r["name"]: r for r in json.loads((OUT / "m5.json").read_text())["rows"]}
    checked = 0
    for (tiles, beta), p in scan.items():
        found = {"energy per tile": p["e"], "specific heat": p["c"], "width W2": p["W2"], "mean index": p["index"], "flippable places per tile": p["flippable"]}
        found |= {f"power of wave {k + 1}": m["power"] for k, m in enumerate(p["modes"])}
        for label, q in found.items():
            r = table[f"M5 scan, {tiles} tiles, beta {beta}: {label}"]
            if r["new_error"] is None:                                 # specific heat at beta 0: no error bar
                continue
            if not (math.isclose(q["mean"], r["new"], rel_tol=1e-12) and math.isclose(q["error"], r["new_error"], rel_tol=1e-12)):
                raise SystemExit(f"{r['name']}: replay {q['mean']} +- {q['error']}, table {r['new']} +- {r['new_error']}")
            checked += 1
    print(f"the replay and the table hold the same mean and error in {checked} rows")


def exit_lines(tool):
    """[(line, passed, detail)] of parts 3 to 7 of the M5 exit test with "old", "revised" or "student" errors."""
    from scripts.m5 import analysis, exit_test
    kept = {k: getattr(analysis, k) for k in ("mean_with_error", "combine_runs", "specific_heat")}
    factor = errors.student_factor(CHAINS - 1, 0.9545) / 2

    def widened(means, own=None):
        c = group_runs(means, own)
        if own is not None and c["error"] >= c["error_internal"]:
            c["error"] *= factor
        return c

    if tool == "old":
        for k in kept:
            setattr(analysis, k, getattr(OLD_TOOL, k))
    else:
        analysis.combine_runs = widened if tool == "student" else group_runs
    found = []

    class Quiet:
        def say(self, text=""):
            pass

        def line(self, text, ok, detail=""):
            found.append((text, bool(ok), detail))

    try:
        with tempfile.TemporaryDirectory() as folder, Pool(4) as pool:      # forked after the change, so the workers have it
            exit_test.CACHE, exit_test._SCAN = Path(folder), None
            for k in (3, 4, 5, 6, 7):
                exit_test.PARTS[k](Quiet(), pool)
            if tool == "revised":
                same_as_table(exit_test.scan_points(pool))
    finally:
        for k, v in kept.items():
            setattr(analysis, k, v)
    return found


def verdicts():
    log = (ROOT / "docs/m5/logs/exit_test.log").read_text().splitlines()
    committed = {}
    for text in log:
        if text.startswith("  [PASS] ") or text.startswith("  [FAIL] "):
            name, _, detail = text[9:].partition(" :: ")
            committed[name] = (text[3:7] == "PASS", detail)
    sets = {tool: exit_lines(tool) for tool in ("old", "revised", "student")}
    rows = []
    for old, new, wide in zip(sets["old"], sets["revised"], sets["student"], strict=True):
        assert old[0] == new[0] == wide[0]
        rows.append({"name": old[0], "committed": committed[old[0]][0], "same_as_committed": committed[old[0]] == (old[1], old[2]),
                     "old": old[1], "revised": new[1], "student": wide[1], "flags": [],
                     "details": {"old": old[2], "revised": new[2], "student": wide[2]}})
    save("verdicts", rows, repeats_committed=sum(r["same_as_committed"] for r in rows),
         changed=[r["name"] for r in rows if len({r["committed"], r["old"], r["revised"], r["student"]}) > 1])


def fit_names():
    """Names of the fits in the order in which the three scripts make them."""
    from scripts.m5 import addendum
    from scripts.m5 import targets as T
    from scripts.m5.zero_temperature import BASIC
    cells = {b: [n for n in BASIC if (n, b) in set(points())] for b in T.BETAS}
    exit_test = ["energy at beta 1, 76-tile family in 1/N", "energy at beta 1 to zero strain, quadratic",
                 "energy at beta 1 to zero strain, linear", "energy at beta 1 in 1/N, three largest cells"]
    for b in T.BETAS:
        exit_test += [f"energy at beta {b} in 1/N, from 199 tiles on (exit test)", f"energy at beta {b} in 1/N, with 76 tiles"]
    for b in T.BETAS:
        exit_test += [f"width at beta {b} against ln N, ideal width subtracted (exit test)", f"width at beta {b} against ln N, nothing subtracted",
                      f"width at beta {b} against ln N, three largest of {len(cells[b])} cells, ideal width subtracted"]
    zero = [f"width at beta {b} against ln N, {what} subtracted (zero_temperature.py)" for b in T.BETAS for what in ("ideal width", "W0")]
    zero.append("width at beta 0 against ln N, W0 subtracted, for K (zero_temperature.py)")
    more = [f"{what} (addendum.py)" for b in addendum.BETAS for what in (
        f"width at beta {b} against ln N, five cells, W0 subtracted", f"width at beta {b} against ln N, six cells, W0 subtracted",
        f"width at beta {b} against ln N, 1,364 to 9,349 tiles, W0 subtracted", f"energy at beta {b} in 1/N, from 199 tiles on")]
    return {"exit_test": exit_test, "zero_temperature": zero, "addendum": more}


def stored(settings):
    """Is the chain with these settings of ``run_chain`` in the store?"""
    from inspect import signature
    from scripts.m5.common import STORE, chain_name
    full = {k: v.default for k, v in signature(run_chain).parameters.items() if k != "store"} | settings | {"version": 1}
    return (STORE / (chain_name(full) + ".npz")).exists()


def second_term(scan):
    """The energy in 1/N with a term in 1/N^2 added, on all basic cells (gates thread, 23 December)."""
    from scripts.m5.analysis import wls
    rows = []
    for b in sorted({b for _, b in scan}):
        cells = [n for n in (76, 199, 521, 1364, 3571) if (n, b) in scan]
        par, err, chi2, dof, p = wls([1 / n for n in cells], [scan[(n, b)]["e"]["mean"] for n in cells],
                                     [scan[(n, b)]["e"]["error"] for n in cells], powers=(0, 1, 2))
        rows.append({"name": f"energy at beta {b} in 1/N and 1/N^2, {len(cells)} cells from 76 tiles on (added)", "parameters": [float(v) for v in par],
                     "error": [float(v) for v in err], "chi2": chi2, "dof": dof, "p": p, "factor": math.sqrt(chi2 / dof) if p < 0.05 else 1.0, "flags": []})
    return rows


def fits():
    from scripts.m5 import addendum, analysis, exit_test, zero_temperature
    cache = ROOT / "data" / "gates" / "requote_m5_scan_group"      # the scan's points with the revised tool
    analysis.combine_runs = group_runs
    exit_test.CACHE = cache
    zero_temperature.CACHE = addendum.CACHE = cache / "scan_points.json"
    made, lines, widen = [], [], False

    def fit(x, y, sigma, powers=(0, 1)):
        par, err, chi2, dof, p = analysis.wls(x, y, sigma, powers)
        factor = math.sqrt(chi2 / dof) if dof > 0 and p < 0.05 else 1.0
        made.append({"error": [float(v) for v in err], "parameters": [float(v) for v in par], "chi2": chi2, "dof": dof,
                     "p": None if dof == 0 else p, "factor": factor})
        return par, err * factor if widen else err, chi2, dof, p

    class Quiet:
        passed = failed = 0

        def say(self, text=""):
            pass

        def line(self, text, ok, detail=""):
            lines.append((text, bool(ok), detail))

        def save(self, path):
            pass

    zero_temperature.Log = addendum.Log = Quiet
    exit_test.wls = zero_temperature.wls = addendum.wls = fit
    result, rows = {}, []
    with Pool(4) as pool:
        same_as_table(exit_test.scan_points(pool))

        def exits():
            for k in (4, 5, 6):
                exit_test.PARTS[k](Quiet(), pool)

        scripts = {"exit_test": exits, "zero_temperature": zero_temperature.main, "addendum": addendum.analyse}
        times = addendum.load_times()
        needed = [addendum.settings(b, k, times) for b in addendum.BETAS for k in range(8)] + [addendum.cold_settings(k) for k in range(4)]
        if not all(stored(x) for x in needed):
            print("addendum.py left out: its chains are not in the store")
            del scripts["addendum"]
        for widen in (False, True):
            for name, call in scripts.items():
                made, lines = [], []
                call()
                result[name, widen] = lines
                if not widen:
                    rows += [dict(r, name=n, flags=[]) for n, r in zip(fit_names()[name], made, strict=True)]
    chi2 = exit_test.RESULTS["part4"]["common"][2]
    par, err, _ = exit_test.RESULTS["part4"]["common"]
    p = errors.chi2_probability(chi2, 2)
    if p < 0.05:
        raise SystemExit("The common slope's fit is poor: its error has to be widened too.")
    rows.insert(0, {"name": "energy at beta 1, common slope of the 76 and 199 families", "parameters": [float(v) for v in par],
                    "error": [float(v) for v in err], "chi2": chi2, "dof": 2, "p": p, "factor": 1.0, "flags": []})
    rows += second_term(exit_test.scan_points(None))
    judged = [{"script": name, "name": a[0], "formal": a[1], "widened": b[1], "details": [a[2], b[2]]}
              for name in scripts for a, b in zip(result[name, False], result[name, True], strict=True)]
    save("fits", rows, judged=judged, changed=[r["name"] for r in judged if r["formal"] != r["widened"]])


def index_chain(job):
    beta, seed = job
    every = max(1, round(ODD_76[beta] / 20))
    s = FastSampler(start_state(76, turned=bool(seed % 2)), beta, seed=f"requote/index/{beta}/{seed}")
    s.run(math.ceil(20 * ODD_76[beta]))
    out = np.empty(math.ceil(1000 * ODD_76[beta] / every))
    for k in range(len(out)):
        s.run(every)
        out[k] = s.mean_index()
    s.verify()
    return out


def index():
    rows = []
    with Pool(4) as pool:
        for beta in ODD_76:
            series = pool.map(index_chain, [(beta, k) for k in range(8)])
            every = max(1, round(ODD_76[beta] / 20))
            new = errors.combine_series([list(x) for x in series], slow_time=ODD_76[beta] / every)
            rows.append({"name": f"mean index, 76 tiles, beta {beta}", "new": new["value"], "new_error": new["error"], "dof": new["dof"],
                         "flags": new["flags"], "Q": new["Q"], "slow_times": len(series[0]) * every / ODD_76[beta],
                         "errors_from_2.5": (new["value"] - 2.5) / new["error"]})
            print(rows[-1], flush=True)
    save("index", rows)


def m4(folder):
    a = json.loads((ROOT / "docs/m4/logs/exit_test.json").read_text())
    b = json.loads((Path(folder) / "docs/m4/logs/exit_test.json").read_text())
    rows = []

    def add(name, old, new, flags=()):
        if old[0] != new[0]:
            raise SystemExit(f"{name}: the mean changed from {old[0]!r} to {new[0]!r}")
        rows.append({"name": f"M4 {name}", "old": old[0], "old_error": old[1], "new": new[0], "new_error": new[1],
                     "ratio": new[1] / old[1] if old[1] else None, "flags": list(flags)})

    for x, y in zip(a["histograms"], b["histograms"], strict=True):
        name = f"part 5, {x['system']}, beta {x['beta']}, {x['kind']}, {x['generator']}"
        for q in ("energy", "specific_heat", "flippable", "width", "index"):
            if q in x:
                add(f"{name}: {q}", x[q], y[q], () if q != "energy" or y["trusted"] else ("no plateau",))
    for x, y in zip(a["mean_clock"], b["mean_clock"], strict=True):
        for q, v in x.items():
            if isinstance(v, list) and len(v) == 3:
                add(f"part 6, {x['name']}, beta {x['beta']}: {q}", v, y[q])
    for x, y in zip(a["old_rule"], b["old_rule"], strict=True):
        add(f"part 8, {x['name']}, {x['correction']}: energy", (x["mean"], x["error"]), (y["mean"], y["error"]))
    for key, x in a["big_summary"].items():
        y = b["big_summary"][key]
        add(f"part 9, {key}: energy per tile", (x["mean"], x["error"]), (y["mean"], y["error"]), () if y["trusted"] else ("no plateau",))
        add(f"part 9, {key}: specific heat", (x["c"], x["c_error"]), (y["c"], y["c_error"]))
    if [v[0] for v in a["verdicts"]] != [v[0] for v in b["verdicts"]]:
        raise SystemExit("The two runs have different lines.")
    changed = [f"{x[0]}: {'pass' if x[1] else 'fail'} before, {'pass' if y[1] else 'fail'} now" for x, y in zip(a["verdicts"], b["verdicts"]) if x[1] != y[1]]
    save("m4", rows, verdicts=len(a["verdicts"]), changed=changed)


def independent_runs(node, path=()):
    """(place in results.json, runs) of every group of runs that gives a mean."""
    if isinstance(node, dict):
        if isinstance(node.get("runs"), int):
            yield "/".join(path), node["runs"]
        for k, v in node.items():
            yield from independent_runs(v, (*path, str(k)))
    elif isinstance(node, list):
        for k, v in enumerate(node):
            yield from independent_runs(v, (*path, str(k)))


def m67():
    rows = []
    for m in ("m6", "m7"):
        data = json.loads((ROOT / f"docs/{m}/logs/results.json").read_text())
        for place, runs in independent_runs(data):
            if runs > 1 and "checks" not in place:
                rows.append({"name": f"{m.upper()} {place}", "runs": runs, "dof": runs - 1, "flags": [],
                             "factor_1": errors.student_factor(runs - 1, 0.6827), "factor_2": errors.student_factor(runs - 1, 0.9545)})
    save("m67", rows)


def number(v):
    return "none" if v is None else f"{v:.6g}"


def table():
    parts = {p.stem: json.loads(p.read_text()) for p in sorted(OUT.glob("*.json"))}
    rows = [r for name in ("m4", "m5", "m5more") for r in parts.get(name, {"rows": []})["rows"]]
    first = [r for r in rows if r["flags"] or (r["ratio"] and abs(r["ratio"] - 1) > 0.1)]
    head = ["| Quantity | Old value (error) | New value (error) | New/old error | dof | Length in slow times | Length in tau_E | Flags |", "| --- | --- | --- | --- | --- | --- | --- | --- |"]

    def line(r):
        return (f"| {r['name']} | {number(r['old'])} ({number(r['old_error'])}) | {number(r['new'])} ({number(r['new_error'])}) | "
                f"{'' if r['ratio'] is None else format(r['ratio'], '.3f')} | {r.get('dof', '')} | "
                f"{'' if r.get('slow_times') is None else format(r['slow_times'], '.0f')} | "
                f"{'' if r.get('tau_E') is None else format(r['tau_E'], '.0f')} | {', '.join(r['flags'])} |")

    text = ["# Requote of the error bars with the revised error tool", "",
            "Made by `gates/requote.py` (protocol: gates/protocols/error-tool-revision.md, Sec. 6).", "",
            f"{len(rows)} means of M4 and M5; {len(first)} for the gates thread (error changed by more than 10%, or a flag).", ""]
    changed = parts.get("m4", {}).get("changed", [])
    text += ["## Lines of M4's exit test whose verdict changes", "", *([f"- {c}" for c in changed] or ["None."]), ""]
    if "verdicts" in parts:
        v, word = parts["verdicts"], {True: "pass", False: "FAIL"}
        text += ["## Lines of M5's exit test: as published, with the revised tool, and with Student's factor", "",
                 f"{v['repeats_committed']} of {len(v['rows'])} lines of parts 3 to 7 repeat the committed log to the digit with the old tool. "
                 f"Verdict changed: {'; '.join(v['changed']) or 'none'}.", "",
                 "| Line | Published | Revised tool | Revised tool, Student's factor | Detail with Student's factor |", "| --- | --- | --- | --- | --- |"]
        text += [f"| {r['name']} | {word[r['committed']]} | {word[r['revised']]} | {word[r['student']]} | {r['details']['student']} |" for r in v["rows"]] + [""]
    if "fits" in parts:
        f, word = parts["fits"], {True: "pass", False: "FAIL"}
        poor = sum(r["factor"] > 1 for r in f["rows"])
        text += ["## M5: quality of the fits behind the published numbers", "",
                 f"{poor} of {len(f['rows'])} fits have p below 0.05; there the last column is the error times sqrt(chi2 / dof). "
                 f"Lines whose verdict changes with these errors: {'; '.join(f['changed']) or 'none'} (of {len(f['judged'])}).", "",
                 "| Fit | Parameters (formal errors) | chi2 | dof | p | Factor | Errors times the factor |", "| --- | --- | --- | --- | --- | --- | --- |"]
        text += [f"| {r['name']} | {', '.join(f'{v:.6g} ({e:.2g})' for v, e in zip(r['parameters'], r['error']))} | {r['chi2']:.1f} | {r['dof']} | "
                 f"{'' if r['p'] is None else format(r['p'], '.2g')} | {r['factor']:.2f} | "
                 f"{', '.join(format(e * r['factor'], '.2g') for e in r['error']) if r['factor'] > 1 else 'as they are'} |" for r in f["rows"]] + [""]
        text += ["| Script | Line | Formal errors | Widened errors | Detail with widened errors |", "| --- | --- | --- | --- | --- |"]
        text += [f"| {r['script']} | {r['name']} | {word[r['formal']]} | {word[r['widened']]} | {r['details'][1]} |" for r in f["judged"]] + [""]
    text += ["## Rows for the gates thread", "", *head, *map(line, first), ""]
    if "index" in parts:
        text += ["## Mean index of the 76-tile cell on longer chains (exact value 2.5)", "",
                 "| Condition | Value (error) | dof | Length in slow times | Q | Distance from 2.5 in errors | Flags |", "| --- | --- | --- | --- | --- | --- | --- |"]
        text += [f"| {r['name']} | {r['new']:.5f} ({r['new_error']:.5f}) | {r['dof']} | {r['slow_times']:.0f} | {number(r['Q'])} | "
                 f"{r['errors_from_2.5']:+.2f} | {', '.join(r['flags'])} |" for r in parts["index"]["rows"]] + [""]
    if "m67" in parts:
        sizes = {}
        for r in parts["m67"]["rows"]:
            sizes.setdefault((r["name"][:2], r["runs"]), []).append(r)
        text += ["## M6 and M7: means over independent runs, unchanged", "",
                 "| Record | Runs | dof | Groups of runs | Half-width of a 68.27% / 95.45% interval in errors |", "| --- | --- | --- | --- | --- |"]
        text += [f"| {m} | {n} | {n - 1} | {len(v)} | {v[0]['factor_1']:.3f} / {v[0]['factor_2']:.3f} |" for (m, n), v in sorted(sizes.items())] + [""]
    text += ["## All rows", "", *head, *map(line, rows), ""]
    (RECORDS / "REQUOTE.md").write_text("\n".join(text))
    print(f"{len(rows)} rows, {len(first)} for the gates thread")


def save(part, rows, **extra):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{part}.json").write_text(json.dumps({"rows": rows, **extra}, indent=1))
    far = [r for r in rows if r.get("ratio") and abs(r["ratio"] - 1) > 0.1]
    print(f"{part}: {len(rows)} rows; error changed by more than 10% in {len(far)}; flagged {sum(bool(r['flags']) for r in rows)}; "
          f"{ {k: v for k, v in extra.items() if k != 'judged'} }")


if __name__ == "__main__":
    {"m5": m5, "m5more": m5more, "verdicts": verdicts, "fits": fits, "index": index, "m4": m4, "m67": m67, "table": table}[sys.argv[1]](*sys.argv[2:])
