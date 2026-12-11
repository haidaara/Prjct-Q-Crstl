"""G03. Map every claim of the M1-M6 results to the test or log line behind it; measure which core
lines the unit tests execute.

Claims. M4, M5, M6 have result summaries (docs/<m>/M<k>-result-summary.md); M1, M2, M3 have none:
their results are the exit-test records (docs/<m>/exit-test.md). A claim is taken as a sentence
(or table row) of those files that carries a number (G40's token rule: a decimal, or three or more
digits, not a section/figure/equation number, year, hash or file name), plus the PASS/FAIL words.
  A  every number token of the M4-M6 summaries traced: verbatim in a log or exit-test record of the
     same milestone, or a JSON log number rounding to it (G40 rule), or traced by hand afterwards
     (the record names the log line or the computation). Untraced tokens are listed.
  B  the same for every number token of the M1-M3 exit-test records against their logs
     (docs/<m>/logs/*), the record itself excluded.
  C  claims without a number: every sentence of the M4-M6 summaries with "pass", "proven",
     "checked", "agree", "equal", "conserved" or "reproduce" and no number is listed with the
     exit-test line, test or log it rests on (by hand, in gates/records/G03_claims.md).
Coverage.
  D  pytest --cov=src over the merged tree (tests/), JSON report gates/records/G03_coverage.json.
     Every core module (src/, without src/lab and the C kernels) with unexecuted lines is listed
     with its unexecuted functions; each is then marked: run by an exit test or gate (named), an
     error path (refusal; covered by the stage 1 door gates or not), or dead. Pass (plan): no claim
     without evidence; every unexecuted core line gets a gate or is marked dead.
This script does the automatic part of A, B and D and writes gates/records/G03_auto.json; the hand
part goes into gates/records/G03_claims.md and the record is closed by gates/g03_close.py.
"""
import ast
import json
import re
from pathlib import Path

from common import ROOT
from g40_trace_numbers import json_numbers, tokens, traced

SUMMARIES = {"m4": "docs/m4/M4-result-summary.md", "m5": "docs/m5/M5-result-summary.md",
             "m6": "docs/m6/M6-result-summary.md"}
RECORDS = {"m1": "docs/m1/exit-test.md", "m2": "docs/m2/exit-test.md", "m3": "docs/m3/exit-test.md"}
WORDS = re.compile(r"\b(pass(es|ed)?|proven|checked|agree(s|d)?|equal(s)?|conserved|reproduce(s|d)?)\b", re.I)


def milestone_logs(m, include_record=True):
    logs = ROOT / "docs" / m / "logs"
    text = "\n".join(p.read_text(errors="replace") for p in sorted(logs.rglob("*")) if p.is_file() and p.suffix in (".log", ".txt", ".md", ".csv"))
    if include_record:
        text += "\n" + (ROOT / "docs" / m / "exit-test.md").read_text()
    numbers = []
    for p in sorted(logs.rglob("*.json")):
        try:
            json_numbers(json.loads(p.read_text()), numbers)
        except (json.JSONDecodeError, UnicodeDecodeError):
            pass
    return text, numbers


def trace_file(m, path, include_record):
    text = (ROOT / path).read_text()
    logs_text, numbers = milestone_logs(m, include_record)
    out = []
    for tok, context in tokens(text):
        out.append({"milestone": m, "token": tok, "context": context, "auto": traced(tok, logs_text, numbers)})
    return out


def wordy_claims(path):
    text = (ROOT / path).read_text()
    parts = re.split(r"(?<=[.!?])\s+|\n\s*[-*]\s+|\n\n", text)
    out = []
    for s in parts:
        s = " ".join(s.split())
        if WORDS.search(s) and not tokens(s) and len(s) > 25:
            out.append(s)
    return out


def unexecuted_functions(cov):
    out = {}
    for fname, data in cov["files"].items():
        if not fname.startswith("src/") or fname.startswith("src/lab/"):
            continue
        missing = set(data["missing_lines"])
        if not missing:
            continue
        tree = ast.parse((ROOT / fname).read_text())
        funcs = []
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                lines = set(range(node.lineno, node.end_lineno + 1))
                hit = sorted(lines & missing)
                if hit:
                    funcs.append((node.name, node.lineno, len(hit), len(lines)))
        inner = {}
        for name, line, n, size in sorted(funcs, key=lambda f: f[1]):
            inner[f"{name}:{line}"] = {"missing": n, "lines": size}
        out[fname] = {"missing": len(missing), "statements": data["summary"]["num_statements"], "functions": inner}
    return out


if __name__ == "__main__":
    a = [d for m, p in SUMMARIES.items() for d in trace_file(m, p, True)]
    b = [d for m, p in RECORDS.items() for d in trace_file(m, p, False)]
    c = {m: wordy_claims(p) for m, p in SUMMARIES.items()}
    cov_path = Path("/tmp/glogs/coverage.json")
    d = unexecuted_functions(json.loads(cov_path.read_text())) if cov_path.exists() else None
    out = {"A": a, "B": b, "C": c, "D": d}
    (ROOT / "gates" / "records" / "G03_auto.json").write_text(json.dumps(out, indent=1))
    for key, rows in (("A", a), ("B", b)):
        miss = [r for r in rows if not r["auto"]]
        print(f"{key}: {len(rows) - len(miss)} of {len(rows)} number tokens traced automatically")
        for r in miss:
            print(f"  {r['milestone']}: {r['token']!r}  ...{r['context']}...")
    print("C:", {m: len(v) for m, v in c.items()}, "claims without a number")
    if d:
        tot = sum(v["missing"] for v in d.values())
        print(f"D: {tot} unexecuted core lines in {len(d)} files")
        for f, v in sorted(d.items(), key=lambda kv: -kv[1]["missing"]):
            print(f"  {f}: {v['missing']} of {v['statements']}  " + ", ".join(f"{k}({x['missing']})" for k, x in v["functions"].items()))
