"""G23. Do the tests notice when the code is wrong? (gates/protocols/g23_g28.md)

38 broken copies (gates/mutants/B01.patch to B38.patch, written by g23_make_mutants.py and committed
before the first run) are applied one at a time to a copy of the fixed tree, never to the repository.
For each: all unit tests, then, if they pass, the quick forms of the exit tests (M4 --quick, M5 parts 1
and 2, M6 and M7 --dry, as G39 runs them). The kernels are rebuilt in every copy.

A copy is caught when a test fails on an assertion (gates/g23_plugin.py). An import error, a crash or a
time-out is not a catch. Recorded per copy: caught by unit tests (which test), caught only by an exit
test (which line), or survived. Pass line: every copy is caught. A survivor is a finding (S2) for the
gates thread: an equivalent change (argued in writing) or a new unit test.

Choices of the runner (22 December 2026, fixed before the run):
- The unit tests stop at the first assertion that fails. The directories with the most direct tests of
  the changed file run first; all of them run if none fails.
- The exit tests run only for copies that pass every unit test (they cannot change the verdict of the
  others), one after another until one fails. A failed line, or a log that differs from the one of the
  unbroken tree at the same mode, is a catch; the M5 analysis part of the exit test needs production
  chains and is not in its quick form.
- A copy whose tests end in other exceptions only is reported as "not caught (crash)".

Amendment (gates thread, 22 December 2026, after B01 had run): three outcomes. Found by a test's
assertion; found by a named check of the code itself, written for that purpose (its file and line go into
the record under "own_check"; an incidental exception such as an index or attribute error does not
count); survived. The first two count as found. The five copies that passed the unit tests of 22 December
(B05, B08, B33, B34, B35) skip the quick exit tests, which cannot reach what they change; the record
says under "since" which new test catches each and what it could have moved. They stay failed lines.

  python gates/g23_broken_copies.py unit [B01 ...]    the unit tests, four copies at a time
  python gates/g23_broken_copies.py exit B08 ...      the exit tests for the survivors
  python gates/g23_broken_copies.py close
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from multiprocessing.pool import ThreadPool
from pathlib import Path

from common import RECORDS, ROOT, Gate

PATCHES = ROOT / "gates" / "mutants"
OUT = RECORDS / "G23"
ENV = dict(os.environ, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
SUITES = ["doors", "m1", "m3", "m4", "m5", "m6", "m7", "m2", "model_choice", "lab"]
FIRST = {"src/lattice": ["m1", "m3", "m7"], "src/energy": ["m3"], "src/sampler/fast/kernel.c": ["m5", "m6"],
         "src/sampler/fast/__init__.py": ["m5", "m6"], "src/sampler/fast/kernel_open.c": ["m7", "doors"],
         "src/sampler/fast/open.py": ["m7", "doors"], "src/sampler": ["m4", "m5"], "src/annealing": ["m6"], "scripts/m5": ["m5"]}
EXITS = [("M4", ["scripts/m4/exit_test.py", "--quick"], "docs/m4/logs/exit_test_quick.log"),
         ("M5", ["scripts/m5/exit_test.py", "1", "2"], None),
         ("M6", ["scripts/m6/exit_test.py", "--dry"], "docs/m6/logs/exit_test_dry.log"),
         ("M7", ["scripts/m7/exit_test.py", "--dry"], "docs/m7/logs/exit_test_dry.log")]


def names():
    return sorted(p.stem for p in PATCHES.glob("B*.patch"))


def files_of(name):
    return re.findall(r"^\+\+\+ b/(\S+)", (PATCHES / f"{name}.patch").read_text(), re.M)


def copy_of(name):
    tree = Path(tempfile.mkdtemp(prefix=f"g23_{name}_"))
    listed = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, check=True, capture_output=True).stdout.decode().split("\0")
    for f in listed:
        if f and not f.startswith(("gates/records", "docs/m7/figures", "docs/m6/figures")):
            (tree / f).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / f, tree / f)
    subprocess.run(["git", "init", "-q"], cwd=tree, check=True)          # so that `git apply` acts on this copy
    subprocess.run(["git", "apply", str(PATCHES / f"{name}.patch")], cwd=tree, check=True)
    return tree


def unit(name):
    tree, t0 = copy_of(name), time.time()
    try:
        first = next(v for k, v in FIRST.items() if files_of(name)[0].startswith(k))
        order = first + [s for s in SUITES if s not in first]
        report = tree / "g23.json"
        try:
            p = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-p", "g23_plugin",
                                *[f"tests/{s}" for s in order if (tree / "tests" / s).exists()]], cwd=tree, capture_output=True,
                               text=True, timeout=5400, env=dict(ENV, G23_OUT=str(report), PYTHONPATH=str(ROOT / "gates" / "plugin")))
            out = json.loads(report.read_text()) if report.exists() else {"caught": None, "other": [p.stdout[-300:] + p.stderr[-300:]]}
        except subprocess.TimeoutExpired:
            out = {"caught": None, "other": ["time-out"]}
        out["seconds"] = round(time.time() - t0)
        return name, out
    finally:
        shutil.rmtree(tree, ignore_errors=True)


def exits(name):
    from g39_exit_tests import masked, summary_ok
    tree, out = copy_of(name), {"caught": None, "ran": []}
    try:
        for title, cmd, log in EXITS:
            p = subprocess.run([sys.executable, *cmd], cwd=tree, capture_output=True, text=True, env=ENV)
            text = p.stdout if log is None or not (tree / log).exists() else (tree / log).read_text()
            ok, what = summary_ok(text)
            out["ran"].append(f"{title}: exit {p.returncode}, {what}")
            fails = [l.strip()[:200] for l in text.splitlines() if "FAIL" in l]
            if not ok and fails:
                out["caught"], out["message"] = f"{title} exit test", fails[0]
                break
            ref = ROOT / "gates" / "records" / "G39" / f"{title}.log"
            if p.returncode == 0 and ref.exists():
                a, b = masked(ref.read_text().split("\n--- stderr tail ---")[0].splitlines()), masked(text.splitlines())
                if a != b:
                    diff = next(((x, y) for x, y in zip(a, b) if x != y), ("length", f"{len(a)} and {len(b)} lines"))
                    out["caught"], out["message"] = f"{title} exit test, log differs", f"{diff[0][:120]} | {diff[1][:120]}"
                    break
        return name, out
    finally:
        shutil.rmtree(tree, ignore_errors=True)


def save(name, key, value):
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{name}.json"
    rec = json.loads(path.read_text()) if path.exists() else {}
    rec[key] = value
    path.write_text(json.dumps(rec, indent=1))


def close():
    gate = Gate("G23", "Do the tests notice when the code is wrong?")
    for name in names():
        path = OUT / f"{name}.json"
        rec = json.loads(path.read_text()) if path.exists() else {}
        u, e = rec.get("unit", {}), rec.get("exit", {})
        what = (PATCHES / f"{name}.patch").read_text().splitlines()[0][5:]
        note = f"equivalent: {rec['equivalent']}" if "equivalent" in rec else ""
        if "own_check" in rec:
            note = f"stopped by the code's own check: {rec['own_check']}"
        by = f"unit test {u['caught']}" if u.get("caught") else f"{e['caught']}: {e.get('message', '')}" if e.get("caught") else \
            note or f"SURVIVED; other failures {u.get('other', 'not run')[:3]}; exit tests {e.get('ran', 'not run')}"
        if "since" in rec:
            by = f"survived the unit tests of 22 December; caught since by {rec['since']['caught_by'] or 'nothing yet'}. {rec['since']['note']}"
        ok = bool(u.get("caught") or e.get("caught") or note)
        gate.line(f"{name} {what}", ok, by)
        if not ok:
            gate.finding("S2", f"G23 {name} ({what}) passes every test (for the gates thread to weigh)")
    gate.close()


if __name__ == "__main__":
    mode, chosen = sys.argv[1], sys.argv[2:] or names()
    if mode == "close":
        close()
    else:
        with ThreadPool(4 if mode == "unit" else 1) as pool:
            for name, out in pool.imap_unordered({"unit": unit, "exit": exits}[mode], chosen):
                save(name, mode, out)
                print(f"{name}: {'caught by ' + out['caught'] if out['caught'] else 'NOT caught'}; other failures "
                      f"{len(out.get('other', []))}; {out.get('seconds', '')} s", flush=True)
