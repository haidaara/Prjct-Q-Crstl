"""Shared helpers of the acceptance gates. Gate code reads the core and never changes it."""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RECORDS = Path(__file__).resolve().parent / "records"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

P_LINE = 1e-3        # rule 4: a statistical line passes at p above this
P_REPEAT = 1e-2      # ... and its one repeat (fresh seeds, four times the data) above this


def commit():
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True,
                              text=True, check=True).stdout.strip()
    except Exception:
        return "unknown"


class Gate:
    """Collects the lines of one gate and writes gates/records/<id>.json."""

    def __init__(self, gate_id, title):
        self.id, self.title = gate_id, title
        self.lines, self.findings, self.t0 = [], [], time.time()

    def line(self, name, passed, detail=""):
        self.lines.append({"name": name, "passed": bool(passed), "detail": str(detail)})
        print(f"[{'pass' if passed else 'FAIL'}] {name}: {detail}", flush=True)

    def finding(self, severity, text):
        """severity: S1 (a record number may be wrong), S2 (silent misuse possible), S3 (record)."""
        self.findings.append({"severity": severity, "text": text})
        print(f"  finding {severity}: {text}", flush=True)

    def close(self):
        passed = all(l["passed"] for l in self.lines)
        out = {"gate": self.id, "title": self.title, "commit": commit(), "passed": passed,
               "lines_passed": sum(l["passed"] for l in self.lines), "lines": self.lines,
               "findings": self.findings, "seconds": round(time.time() - self.t0, 1)}
        RECORDS.mkdir(exist_ok=True)
        (RECORDS / f"{self.id}.json").write_text(json.dumps(out, indent=1))
        print(f"{self.id} {'PASSED' if passed else 'FAILED'}: {out['lines_passed']} of "
              f"{len(self.lines)} lines, {len(self.findings)} findings, {out['seconds']} s")
        return passed
