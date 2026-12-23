"""G18 amendment 1: rerun the 25 mean-clock L lines (py_rf_mean) with the corrected pairing and
replace them in gates/records/G18.json (first-run record kept in first-runs/G18-run1.json)."""
import json
from multiprocessing import Pool

import g18_exact_counts as G
from common import RECORDS

if __name__ == "__main__":
    fixtures = ["cell11", "cell29", "patch36", "pore29", "pin29"]
    jobs = [(f, "py_rf_mean", b, ("G18L", f, "py_rf_mean", b), 1) for f in fixtures for b in (0.0, 0.5, 1.0, 2.0, 4.0)]
    with Pool(4) as pool:
        out = G.with_repeat(pool, G.task_levels, jobs)
    rec = json.loads((RECORDS / "G18.json").read_text())
    new_lines = {}
    for job, res, r2, ok in out:
        f, k, b = job[:3]
        name = f"L {f} {k} beta {b}"
        detail = f"p {res['p']:.3g}; {res['detail']}; unknown states {res['unknown']}"
        if r2 is not None:
            detail += f"; REPEAT p {r2['p']:.3g} {r2['detail']}"
        new_lines[name] = {"name": name, "passed": bool(ok), "detail": detail + " (amendment 1)"}
        print(f"[{'pass' if ok else 'FAIL'}] {name}: {detail}", flush=True)
    rec["lines"] = [new_lines.get(l["name"], l) for l in rec["lines"]]
    rec["findings"] = [x for x in rec["findings"] if "py_rf_mean" not in x["text"]]
    rec["lines_passed"] = sum(l["passed"] for l in rec["lines"])
    rec["passed"] = all(l["passed"] for l in rec["lines"])
    rec["amendment"] = "1: mean-clock L lines rerun with the weight paired to the state left"
    (RECORDS / "G18.json").write_text(json.dumps(rec, indent=1))
    print(f"G18 after amendment 1: {rec['lines_passed']} of {len(rec['lines'])} lines")
