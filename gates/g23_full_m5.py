"""G23, steps (a) and (b): the broken copies of M5's analysis through the full M5 exit test.

Order set by the gates thread (22 and 23 December 2026). It needs M5's production chains in the store of
the tree it is given; that tree keeps the error tool of M5's record (before the revision), so that its
logs can be compared with the committed ones digit for digit.

(a) `base`: the full `scripts/m5/exit_test.py` and `scripts/m5/zero_temperature.py`, unchanged, in the
    given tree. Each log must equal the committed one line for line (running times masked). The fits with
    the average zero-temperature width (what B34 changes) are printed by the second script; the exit test
    itself never uses them.
(b) `copies`: B33, B34 and B35, one at a time in a copy of that tree with the same chains and the same
    cached analysis of the points (none of the three patches touches it). Recorded for each copy: the
    lines that fail there and pass in the unchanged tree (what a reader of the verdicts would see), and
    all lines that differ. A copy with no such failed line passes the exit test, and that is a finding
    for the gates thread, also where the log differs.

  python gates/g23_full_m5.py base <tree> | copies <tree>
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from common import RECORDS, ROOT
from g39_exit_tests import masked

SCRIPTS = {"exit_test": "scripts/m5/exit_test.py", "zero_temperature": "scripts/m5/zero_temperature.py"}
OUT = RECORDS / "G23_full_m5"
ENV = dict(os.environ, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
KEEP = 30                                            # differing lines kept per log


def run(tree):
    """{script: its log} of both scripts in ``tree``."""
    logs = {}
    for name, script in SCRIPTS.items():
        path = tree / "docs/m5/logs" / f"{name}.log"
        before = path.stat().st_mtime_ns
        p = subprocess.run([sys.executable, script], cwd=tree, env=ENV, capture_output=True, text=True)
        if path.stat().st_mtime_ns == before:
            raise SystemExit(f"{script} in {tree} wrote no log (exit {p.returncode}): {p.stderr[-2000:]}")
        logs[name] = path.read_text().splitlines()
    return logs


def differing(a, b):
    a, b = masked(a), masked(b)
    if len(a) != len(b):
        return [[f"{len(a)} lines", f"{len(b)} lines"]]
    return [[x, y] for x, y in zip(a, b) if x != y]


def failed(lines):
    return {x.strip()[7:].partition(" :: ")[0]: x.strip() for x in lines if x.startswith("  [FAIL]")}


def base(tree):
    logs = run(tree)
    result = {}
    for name, lines in logs.items():
        committed = subprocess.run(["git", "show", f"HEAD:docs/m5/logs/{name}.log"], cwd=ROOT, check=True, capture_output=True, text=True).stdout.splitlines()
        diff = differing(committed, lines)
        result[name] = {"lines": len(lines), "differ": len(diff), "first": diff[:KEEP], "failed": sorted(failed(lines).values())}
        (OUT / f"base_{name}.log").write_text("\n".join(lines) + "\n")
        print(f"(a) {name}: {len(lines)} lines, {len(diff)} differ from the committed log; {len(failed(lines))} failed lines", flush=True)
    (OUT / "base.json").write_text(json.dumps(result, indent=1))
    subprocess.run(["git", "checkout", "--", "docs/m5"], cwd=tree, check=True)


def copies(tree):
    reference = {name: (OUT / f"base_{name}.log").read_text().splitlines() for name in SCRIPTS}
    for copy in ("B33", "B34", "B35"):
        with tempfile.TemporaryDirectory(prefix=f"g23_{copy}_") as folder:
            work = Path(folder)
            for f in subprocess.run(["git", "ls-files", "-z"], cwd=tree, check=True, capture_output=True).stdout.decode().split("\0"):
                if f and not f.startswith("gates/records"):
                    (work / f).parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(tree / f, work / f)
            (work / "data/m5").mkdir(parents=True, exist_ok=True)
            (work / "data/m5/chains").symlink_to(tree / "data/m5/chains")
            shutil.copytree(tree / "data/m5/exit_cache", work / "data/m5/exit_cache")
            subprocess.run(["git", "init", "-q"], cwd=work, check=True)
            subprocess.run(["git", "apply", str(ROOT / "gates/mutants" / f"{copy}.patch")], cwd=work, check=True)
            logs = run(work)
        result = {}
        for name, lines in logs.items():
            known, now = failed(reference[name]), failed(lines)
            result[name] = {"failed_only_here": [v for k, v in now.items() if k not in known],
                            "differ": differing(reference[name], lines)}
        caught = [x for r in result.values() for x in r["failed_only_here"]]
        (OUT / f"{copy}.json").write_text(json.dumps({"caught": bool(caught), **result}, indent=1))
        print(f"(b) {copy}: {'CAUGHT by ' + '; '.join(caught) if caught else 'PASSES every line'}; lines that differ: "
              + ", ".join(f"{name} {len(r['differ'])}" for name, r in result.items()), flush=True)
        for name, r in result.items():
            for x, y in r["differ"][:KEEP]:
                print(f"      {name}\n        unchanged: {x.strip()[:400]}\n        {copy}:       {y.strip()[:400]}")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    {"base": base, "copies": copies}[sys.argv[1]](Path(sys.argv[2]).resolve())
