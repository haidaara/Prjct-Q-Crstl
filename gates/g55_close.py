"""G55, the lines that read M8's log and results.json; written after g55_record.py was committed and M8's own analysis read.

  B   the numbers of ``g55_record.py own`` against M8's: every mean within 1e-9 relative, every error within 1%, the same
      verdicts for 2.3 (a, b), 2.4 (a, b) and 4.2. Means and errors per condition are taken from docs/m8/logs/results.json (the
      log prints two digits), the verdicts from the lines "[criterion ...]" of docs/m8/logs/exit_test.log.
  A, C, D  from the files of g55_record.py.
  E   ``python scripts/m8/exit_test.py`` run on the copied store by the runner (``exit``): log and results equal, digit for
      digit.

Run:  python gates/g55_close.py exit | close
"""
import json
import re
import shutil
import subprocess
import sys

from scipy import stats

import m8_tools as T
from common import ROOT, Gate
from g55_record import COLD, OUT, SPEEDS

LOGS = ROOT / "docs" / "m8" / "logs"


def exit_test():
    """The exit test in a clone of this tree whose data/m8 is a copy of the store."""
    tree = OUT / "exit_tree"
    shutil.rmtree(tree, ignore_errors=True)
    subprocess.run(["git", "clone", "-q", str(ROOT), str(tree)], check=True)
    (tree / "data" / "m8").mkdir(parents=True)
    for part in ("runs", "hot"):
        found = [p for p in T.M8_STORE.rglob(part) if p.is_dir()]
        if len(found) != 1:
            raise SystemExit(f"{part}: {found}")
        shutil.copytree(str(found[0]) + "/", tree / "data" / "m8" / part)
    before = {p: (tree / "docs/m8/logs" / p).read_text() for p in ("exit_test.log", "results.json")}
    count = {p.name: len(p.read_text().splitlines()) for p in (tree / "data/m8/runs").glob("*.jsonl")}
    r = subprocess.run([sys.executable, "scripts/m8/exit_test.py"], cwd=tree, capture_output=True, text=True)
    after = {p: (tree / "docs/m8/logs" / p).read_text() for p in before}
    added = {p.name for p in (tree / "data/m8/runs").glob("*.jsonl") if len(p.read_text().splitlines()) != count.get(p.name)}
    lines = [(a, b) for a, b in zip(before["exit_test.log"].splitlines(), after["exit_test.log"].splitlines()) if a != b]
    out = {"exit": r.returncode, "log equal": before["exit_test.log"] == after["exit_test.log"], "lines": len(before["exit_test.log"].splitlines()),
           "results equal": before["results.json"] == after["results.json"], "lines that differ": lines[:20],
           "runs made that were missing": sorted(added), "stderr": r.stderr[-400:]}
    (OUT / "exit.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


def compare(mine, theirs):
    """(largest relative difference of the means, of the errors) of (mean, error) pairs."""
    rel = lambda a, b: 0.0 if a == b else abs(a - b) / max(abs(a), abs(b))                     # noqa: E731
    return max(rel(a[0], b[0]) for a, b in zip(mine, theirs)), max(rel(a[1], b[1]) for a, b in zip(mine, theirs))


def line_b(gate):
    own = json.loads((OUT / "own.json").read_text())
    res = json.loads((LOGS / "results.json").read_text())
    log = (LOGS / "exit_test.log").read_text()
    verdicts = {n: p == "PASS" for n, p in re.findall(r"\[criterion (\S+)\].*: (PASS|FAIL)$", log, re.M)}
    mine, theirs, same = [], [], []
    for i, cold in enumerate(COLD):
        key = f"{cold:g}"
        for v, row in own["2.3"][key]["rows"].items():
            near = res["speed"][f"{key}/{v}"]["near"]
            mine += [row["front"], row["uniform"], row["difference"]]
            theirs += [T.mean_error(near["front"]), T.mean_error(near["uniform"]), T.mean_error([a - b for a, b in zip(near["front"], near["uniform"])])]
        same.append(own["2.3"][key]["verdict"] == verdicts[f"2.3{'ab'[i]}"])
    dm, de = compare(mine, theirs)
    gate.line("B 2.3 recounted", dm <= 1e-9 and de <= 0.01 and all(same), f"{len(mine)} means and errors; largest relative difference {dm:.1e} and {de:.1e}; verdicts {'equal' if all(same) else 'DIFFER'}: "
              + ", ".join(f"2.3{'ab'[i]} {'pass' if own['2.3'][f'{c:g}']['verdict'] else 'fail'}" for i, c in enumerate(COLD)))
    mine, theirs, same, notes = [], [], [], []
    for i, cold in enumerate(COLD):
        o = own["2.4"][f"{cold:g}"]
        mine += [o["ratio near"][f"{v:g}"] for v in SPEEDS] + [o["v 10 mid"]["bins"]]
        theirs += [res["speed"][f"{cold:g}/{v:g}"]["near"]["ratio"] for v in SPEEDS] + [res["speed"][f"{cold:g}/10"]["mid"]["ratio"]]
        same.append(o["verdict"] == verdicts[f"2.4{'ab'[i]}"])
        notes.append(f"2.4{'ab'[i]} {'pass' if o['verdict'] else 'fail'}, gap {o['gap 1 - 0.003'][0]:+.3f}({o['gap 1 - 0.003'][1]:.3f} jackknife, {o['gap error by quadrature']:.3f} by squares)")
    dm, de = compare(mine, theirs)
    gate.line("B 2.4 recounted", dm <= 1e-9 and de <= 0.01 and all(same), f"{len(mine)} ratios; largest relative difference {dm:.1e}, errors {de:.1e}; verdicts {'equal' if all(same) else 'DIFFER'}: " + "; ".join(notes))
    rows = own["4.2"]
    printed = re.findall(r"cold (\S+) v (\S+)\s+held front (\S+)\((\S+)\) uniform (\S+)\((\S+)\) z ([+\-\d.]+)[^;]*; settled front (\S+)\((\S+)\) uniform (\S+)\((\S+)\) z ([+\-\d.]+)", log)
    tiles, off, mine, theirs = 9.349, [], [], []
    for cold, v, *n in printed:
        for when, (f, df, u, du, z) in (("held", n[:5]), ("settled", n[5:])):
            r = rows[f"c{cold} v{v} {when}"]
            want = (r["front"][0] / tiles, r["front"][1] / tiles, r["uniform"][0] / tiles, r["uniform"][1] / tiles)
            off += [abs(float(a) - b) for a, b in zip((f, df, u, du), want)]
            zz = r["difference"][0] / r["difference"][1] if r["difference"][1] else 0.0
            off.append(abs(float(z) - zz) / 10)
            if when == "settled":
                for kind in ("front", "uniform"):
                    mine.append(r[kind])
                    theirs.append(T.mean_error(res["order"][f"{cold}/{v}/{kind}"]["settled"]))
    dm, de = compare(mine, theirs)
    equal = rows["verdict"] == verdicts["4.2"]
    gate.line("B 4.2 recounted", len(printed) == 16 and dm <= 1e-9 and de <= 0.01 and max(off) <= 0.0051 and equal,
              f"{len(mine)} settled means from results.json: largest relative difference {dm:.1e}, errors {de:.1e}; the {len(off)} printed numbers (held and settled) equal to their last digit: "
              f"{max(off) <= 0.0051}; verdict {'equal' if equal else 'DIFFERS'} ({'pass' if rows['verdict'] else 'fail'})")

    # written on 25 December, 17:46 UTC, after the log had begun to print these (M8's answer to line C): the ratios and what they do not exclude, from the runner's own table
    own_ratio, worst = json.loads((OUT / "strength.json").read_text()), [0.0, 0.0]
    limits = re.findall(r"cold (\S+) v (\S+)\s+held .*? ratio (\S+)\((\S+)\), front not better by more than (\d+)% \(95%\) or (\d+)% \(three errors\); "
                        r"settled .*? ratio (\S+)\((\S+)\), front not better by more than (\d+)% \(95%\) or (\d+)% \(three errors\)", log)
    for cold, v, *n in limits:
        for when, (r, e, one, three) in (("held", n[:4]), ("settled", n[4:])):
            o = own_ratio[f"c{cold} v{v} {when}"]
            error = o["three errors"] / 3
            worst[0] = max(worst[0], abs(float(r) - o["ratio"]), abs(float(e) - error))
            worst[1] = max(worst[1], abs(float(one) - 100 * max(0.0, 1 - o["ratio"] + stats.t.ppf(0.95, T.RUNS - 1) * error)), abs(float(three) - 100 * max(0.0, o["not excluded"])))
    gate.line("B 4.2 ratios and limits in the log", len(limits) == 16 and worst[0] <= 0.0051 and worst[1] <= 0.51,
              f"{2 * len(limits)} ratios with their errors and {4 * len(limits)} limits against the runner's own count: they differ by at most {worst[0]:.4f} and {worst[1]:.2f} percent points, "
              "which is the rounding of the print" + ("" if worst[0] <= 0.0051 and worst[1] <= 0.51 else " AND MORE"))


def close():
    """Lines whose part is not there yet are marked unjudged."""
    gate = Gate("G55", "The record counted again, the strength of the negative claim, seeds")
    read = lambda p: json.loads((OUT / f"{p}.json").read_text()) if (OUT / f"{p}.json").exists() else None      # noqa: E731
    a = read("remake")
    if a is None:
        gate.unjudged("A four conditions made again from their seeds", "not run yet")
    else:
        gate.line("A four conditions made again from their seeds", all(r["count"] == 0 and r["runs"] == T.RUNS for r in a.values()) and len(a) == 4,
                  f"{sum(r['runs'] for r in a.values())} runs with 40 hot starts of their own, {sum(r['count'] for r in a.values())} fields differ")
    if (LOGS / "results.json").exists():
        line_b(gate)
    else:
        own = read("own")
        gate.unjudged("B 2.3, 2.4 and 4.2 recounted", "waits for M8's log and results.json; the runner's verdicts: " + ", ".join(
            f"{n}{'ab'[i]} {'pass' if own[n][f'{c:g}']['verdict'] else 'fail'}" for n in ("2.3", "2.4") for i, c in enumerate(COLD))
            + f", 4.2 {'pass' if own['4.2']['verdict'] else 'fail'}")
    c = read("strength")
    worst = max(c.values(), key=lambda r: r["three errors"])
    gate.line("C strength of the negative claim", len(c) == 32 and worst["three errors"] <= 0.10,
              f"three errors of front / uniform at most {worst['three errors']:.3f}; largest suppression not excluded {max(r['not excluded'] for r in c.values()):.3f}; "
              f"{sum(r['three errors'] > 0.10 for r in c.values())} of 32 above 0.10")
    for name, r in c.items():
        print(f"  {name:20s} front / uniform {r['ratio']:.4f}({r['three errors'] / 3:.4f}), three errors {r['three errors']:.3f}, not excluded below {r['not excluded']:.3f}")
    d, e = read("seeds"), read("exit")
    if d is None:
        gate.unjudged("D seeds", "waits for the full store")
    else:
        gate.line("D seeds", not d["faults"], "; ".join(f"{k} {v}" for k, v in d.items() if k != "faults") + (f"; faults {d['faults'][:3]}" if d["faults"] else ""))
    if e is None:
        gate.unjudged("E the exit test run again", "waits for the full store and the final head")
    else:
        used, last = OUT / "exit_tree", "fa0ac03"                  # M8's final head: the same files as in the tree of the run?
        blob = lambda where, at, f: subprocess.run(["git", "rev-parse", f"{at}:{f}"], cwd=where, capture_output=True, text=True, check=True).stdout.strip()   # noqa: E731
        files = ["src", "tests", "docs/m8/logs/exit_test.log", "docs/m8/logs/results.json"] + [f"scripts/m8/{n}.py" for n in ("exit_test", "common", "parts")]
        pairs = {f: (blob(used, "HEAD", f), blob(ROOT, last, f)) for f in files}
        print("  git objects of the run and of", last, {f: (a[:10], b[:10]) for f, (a, b) in pairs.items()})
        gate.line(f"E the files of the run are those of the final head {last}", all(a == b for a, b in pairs.values()), ", ".join(f"{f} {b[:10]}" for f, (a, b) in pairs.items()))
        gate.line("E the exit test run again", e["exit"] == 0 and e["log equal"] and e["results equal"] and not e["runs made that were missing"],
                  f"{e['lines']} lines, log equal: {e['log equal']}, results.json equal: {e['results equal']}, runs missing in the store: {len(e['runs made that were missing'])}")
    gate.close()


if __name__ == "__main__":
    exit_test() if sys.argv[1] == "exit" else close()
