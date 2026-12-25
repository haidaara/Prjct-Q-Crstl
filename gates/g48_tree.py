"""G48. The tree of the M8 head: builder's gate, libraries, unit tests, Windows, skip marks (gates/protocols/m8.md).

The long parts run beforehand in fresh clones of the head (commands below) and leave their output in one folder:
  A47/gates/records/G47.json          python gates/g47_front_sampler.py
  P3.11.log P3.12.log P3.13.log       python -m pytest tests -q -rs   in a new environment made from requirements.txt
  Pnocc.log                           the same with a PATH that holds no C compiler
This script compares, builds the libraries of both trees (B), asks GitHub for the Windows runs of the head (D) and reads the
tests of M8 for their skip marks (E).

Run:  python gates/g48_tree.py FOLDER [HEAD]  |  FOLDER HEAD G48b SUITES WINDOWS   (again on the final head: record G48b.json)
"""
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from common import ROOT, Gate

MAIN, BUILT = "bf44bc8", "c8e80ec"
KERNELS = ("src/sampler/fast/kernel.c", "src/sampler/fast/kernel_open.c")
REPO = "haidaara/prjct-q-crstl"


def git(*args, text=True):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=text, check=True).stdout


def libraries(commit):
    """sha256 of both libraries of M5 to M7, built from a commit in a folder of its own."""
    with tempfile.TemporaryDirectory(prefix="g48_") as base:
        subprocess.run(f'git archive {commit} src | tar -x -C "{base}"', shell=True, cwd=ROOT, check=True)
        subprocess.run([sys.executable, "-c", "from src.sampler.fast import library; library()\nfrom src.sampler.fast.open import library as o; o()"],
                       cwd=base, check=True)
        return {re.sub(r"-[0-9a-f]+\.so$", "", p.name): hashlib.sha256(p.read_bytes()).hexdigest()
                for p in Path(base).rglob("_build/*.so")}


def main(folder, head, gate_id="G48", suites=None):
    """``suites``: the commit on which the unit tests and the Windows workflow ran, if not ``head``; its src and tests must be those of ``head``."""
    g = Gate(gate_id, f"The tree of the M8 head {head}")
    if suites:
        trees = {d: [git("rev-parse", f"{c}:{d}").strip()[:10] for c in (head, *suites)] for d in ("src", "tests", "requirements.txt")}
        g.line(f"the unit tests ran on {suites[0]} and the Windows workflow on {suites[1]}: the same src, tests and requirements as {head}",
               all(len(set(v)) == 1 for v in trees.values()), f"git objects {trees}")
    mine = json.loads((folder / "A47/gates/records/G47.json").read_text())
    theirs = json.loads(git("show", f"{head}:gates/records/G47.json"))
    differ = [a["name"] + ": " + b["detail"] + " (record: " + a["detail"] + ")" for a, b in zip(theirs["lines"], mine["lines"]) if a != b]
    # the line leaves out "times and counts that depend on random pieces". How many stores the 40 kills are spread over depends on the speed of the machine: a store that
    # ends before its 40 kills is begun again. Found on fa0ac03, 25 December, 18:12 UTC (11 on the builder's machine, 1 and 2 on this one, which was busy)
    plain = lambda t: re.sub(r"\d+ kills( over \d+ stores)?|in [\d.]+s", "", t)                # noqa: E731
    same = all(a["name"] == b["name"] and plain(a["detail"]) == plain(b["detail"]) for a, b in zip(theirs["lines"], mine["lines"]))
    g.line("A the builder's gate in a fresh clone", mine["passed"] and mine["lines_passed"] == 8 and same and len(mine["lines"]) == len(theirs["lines"]),
           f"{mine['lines_passed']} of 8; lines that differ only in times and in the counts of kills and of stores they fell on: " + "; ".join(differ))
    equal = all(git("rev-parse", f"{head}:{k}") == git("rev-parse", f"{MAIN}:{k}") for k in KERNELS)
    a, b = libraries(head), libraries(BUILT)
    g.line("B kernels of M5 to M7 unchanged", equal and a == b and len(a) == 2,
           f"kernel.c and kernel_open.c equal those of main {MAIN}: {equal}; libraries built from {head} and {BUILT} byte for byte equal: {a == b} ("
           + ", ".join(f"{k} {v[:8]}" for k, v in sorted(a.items())) + ")")
    for name in ("P3.11", "P3.12", "P3.13", "Pnocc"):
        text = (folder / f"{name}.log").read_text()
        last = text.strip().splitlines()[-1]
        reasons = sorted(set(re.findall(r"^SKIPPED \[\d+\] \S+: (.*)$", text, re.M)))
        g.line(f"C unit tests, {'no compiler' if name == 'Pnocc' else 'Python ' + name[1:]}", " passed" in last and "failed" not in last and "error" not in last,
               f"{last}; reasons of the skipped: {', '.join(reasons)[:300]}")
    full = git("rev-parse", suites[1] if suites else head).strip()
    runs = json.loads(subprocess.run(["gh", "api", f"repos/{REPO}/actions/runs?head_sha={full}&per_page=50"], capture_output=True, text=True, check=True).stdout)
    found, good = [], False
    for r in runs["workflow_runs"]:
        if "indows" in r["name"] or "indows" in r["path"]:
            jobs = json.loads(subprocess.run(["gh", "api", f"repos/{REPO}/actions/runs/{r['id']}/jobs"], capture_output=True, text=True, check=True).stdout)["jobs"]
            found.append(f"run {r['id']}: " + ", ".join(f"{j['name']} {j['conclusion']}" for j in jobs))
            good |= len(jobs) >= 2 and all(j["conclusion"] == "success" for j in jobs)
    g.line("D the Windows workflow on the head", good, "; ".join(found))
    marks = {}
    for path in git("ls-tree", "-r", "--name-only", head, "tests/m8").split():
        if path.endswith(".py") and "/test_" in path:
            text = git("show", f"{head}:{path}")
            marks[path] = bool(re.search(r"^pytestmark = pytest\.mark\.skipif\(not .*available\(\)", text, re.M))
    g.line("E a skip mark on every test of M8 that builds a sampler", bool(marks) and all(marks.values()),
           "; ".join(f"{k}: mark on the whole file {v}" for k, v in marks.items()) + ". Tests of these files that need no compiler are skipped with them")
    path = ROOT / "gates/records" / f"{gate_id}.json"
    old = json.loads(path.read_text()) if gate_id != "G48" and path.exists() else None
    g.close()
    if old:                                                                                    # an earlier count on the same head is kept beside this one
        kept = old.pop("earlier counts", [])
        path.write_text(json.dumps(json.loads(path.read_text()) | {"earlier counts": [*kept, old]}, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]), sys.argv[2] if len(sys.argv) > 2 else "769cff5", *([sys.argv[3], sys.argv[4:6]] if len(sys.argv) > 5 else []))
