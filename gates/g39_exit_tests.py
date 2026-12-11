"""G39. Each milestone's exit test in its quick mode, at the head of the gates branch.

Commands (run from the repository root, OMP_NUM_THREADS=1):
  M2     python scripts/m2/exit_test.py                 (stdout; committed docs/m2/logs/exit_test.log)
  M3     python scripts/m3/exit_test.py                 (writes docs/m3/logs/exit_test.log)
  pilot  python scripts/model_choice/small_cells.py     (exact small cells of the pilot)
  M4     python scripts/m4/exit_test.py --quick         (a quarter of the samples; no committed log)
  M5     python scripts/m5/exit_test.py 1 2             (the two parts that need no production chains)
  M6     python scripts/m6/exit_test.py --dry           (a tenth of the runs, pilot seeds; committed
                                                         docs/m6/logs/exit_test_dry.log)
  M7     python scripts/m7/exit_test.py --dry           (same; committed docs/m7/logs/exit_test_dry.log)
Pass lines (fixed before the run):
  1. per milestone: the command ends with exit status 0 or, where the script reports lines,
     every line passes (M4 quick: its statistical lines are judged by rule 4 only if one fails);
  2. reproduction: where a committed log of the same mode exists (M2, M3, M5 parts 1-2 inside the
     full log, M6 dry, M7 dry), the new log equals it line for line once running times are
     masked (numbers followed by s, ms, microseconds, seconds, or in "[... runs in N s]").
Committed files that a command rewrites are compared, copied to gates/records/G39/ and then
restored with git checkout; new logs are moved there.
"""
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

from common import Gate, ROOT

OUT = ROOT / "gates" / "records" / "G39"
ENV = dict(os.environ, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
TIME = re.compile(r"(\d+(\.\d+)?\s*(s|ms|microseconds|seconds|sec|min|minutes|h)\b)|(\(\d+(\.\d+)? ?s\))|(in \d+(\.\d+)? s\])")

JOBS = [
    ("M2", ["python", "scripts/m2/exit_test.py"], "stdout", "docs/m2/logs/exit_test.log"),
    ("M3", ["python", "scripts/m3/exit_test.py"], "docs/m3/logs/exit_test.log", "docs/m3/logs/exit_test.log"),
    ("pilot", ["python", "scripts/model_choice/small_cells.py"], "stdout", None),
    ("M4", ["python", "scripts/m4/exit_test.py", "--quick"], "docs/m4/logs/exit_test_quick.log", None),
    ("M5", ["python", "scripts/m5/exit_test.py", "1", "2"], "stdout", "docs/m5/logs/exit_test.log"),
    ("M6", ["python", "scripts/m6/exit_test.py", "--dry"], "docs/m6/logs/exit_test_dry.log", "docs/m6/logs/exit_test_dry.log"),
    ("M7", ["python", "scripts/m7/exit_test.py", "--dry"], "docs/m7/logs/exit_test_dry.log", "docs/m7/logs/exit_test_dry.log"),
]


def masked(lines):
    return [TIME.sub("<t>", l.rstrip()) for l in lines if l.strip()]


def committed(path):
    return subprocess.run(["git", "show", f"HEAD:{path}"], cwd=ROOT, capture_output=True, text=True).stdout


def summary_ok(text):
    """Every reported line passes: 'N of N lines pass', 'CRITERIA: N of N', no FAIL marks."""
    m = re.findall(r"(\d+) of (\d+) lines pass", text) + re.findall(r"CRITERIA: (\d+) of (\d+)", text)
    if m:
        a, b = m[-1]
        return a == b, f"{a} of {b}"
    fails = len(re.findall(r"\bFAIL", text))
    return fails == 0, f"{fails} FAIL marks"


if __name__ == "__main__":
    only = sys.argv[1:]
    gate = Gate("G39", "Exit tests in quick mode at the merged head")
    OUT.mkdir(parents=True, exist_ok=True)
    for name, cmd, output, reference in JOBS:
        if only and name not in only:
            continue
        t0 = time.time()
        p = subprocess.run(cmd, cwd=ROOT, env=ENV, capture_output=True, text=True)
        seconds = time.time() - t0
        text = p.stdout if output == "stdout" else (ROOT / output).read_text() if (ROOT / output).exists() else ""
        (OUT / f"{name}.log").write_text(text + ("\n--- stderr tail ---\n" + p.stderr[-3000:] if p.stderr.strip() else ""))
        ok_lines, what = summary_ok(text)
        gate.line(f"{name}: {' '.join(cmd[1:])} runs and every line passes", p.returncode == 0 and ok_lines,
                  f"exit {p.returncode}; {what}; {seconds:.0f} s")
        if reference:
            ref = masked(committed(reference).splitlines())
            new = masked(text.splitlines())
            if name == "M5":          # parts 1 and 2 sit inside the full log: compare those lines only
                body = [l for l in new if not l.startswith("M5 exit test") and "lines pass" not in l]
                missing = [l for l in body if l not in ref]
                same, detail = not missing, f"{len(body) - len(missing)} of {len(body)} lines found verbatim in the committed full log; e.g. missing {missing[:2]}"
            else:
                diff = [(a, b) for a, b in zip(ref, new) if a != b]
                same = not diff and len(ref) == len(new)
                detail = f"{len(new)} lines vs {len(ref)} committed; differing {len(diff) + abs(len(ref) - len(new))}; first {diff[:2]}"
            gate.line(f"{name}: reproduces the committed log digit for digit (times masked)", same, detail)
        # put committed files back, move new ones out of docs/
        if output != "stdout":
            tracked = subprocess.run(["git", "ls-files", "--error-unmatch", output], cwd=ROOT, capture_output=True).returncode == 0
            if tracked:
                subprocess.run(["git", "checkout", "--", str(Path(output).parent)], cwd=ROOT)
            elif (ROOT / output).exists():
                (ROOT / output).unlink()
        subprocess.run(["git", "checkout", "--", "docs"], cwd=ROOT)
    for l in gate.lines:
        if not l["passed"]:
            gate.finding("S1" if "digit" in l["name"] else "S2", f"{l['name']}: {l['detail'][:200]} (for the Fable thread to weigh)")
    gate.close()
