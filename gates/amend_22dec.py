"""Reruns only the lines touched by the amendments of 22 December 2026 (G05, G06, G12) and
puts them in place of the old ones in gates/records/<gate>.json. The record before the
amendment is kept in gates/records/first-runs/. The amendments are described in the
docstring of each gate.

  python gates/amend_22dec.py [G05] [G06] [G12] [G12-7] [G20]      (G05, G06, G12 without a name; those for
                      different gates can run side by side)
"""
import json
import sys

import g05_sampler_doors as g05
import g06_argument_fuzz as g06
import g12_error_tool_edges as g12
from common import RECORDS, Gate, commit

FIRST = {"G05": "G05-run1.json", "G06": "G06-before-22dec.json", "G12": "G12-run1.json", "G20": "G20-run1.json"}


def merge(gate_id, new, touches, touches_finding, note):
    """``new``: a Gate holding the rerun lines; ``touches(name)``: which old lines it replaces."""
    path, kept = RECORDS / f"{gate_id}.json", RECORDS / "first-runs" / FIRST[gate_id]
    if not kept.exists():
        kept.write_text(path.read_text())
    rec = json.loads(path.read_text())
    lines = {l["name"]: l for l in new.lines}
    old = {l["name"] for l in rec["lines"] if touches(l["name"])}
    if old != set(lines):
        sys.exit(f"{gate_id}: the rerun lines {sorted(lines)} are not the old ones {sorted(old)}")
    rec["lines"] = [lines.get(l["name"], l) for l in rec["lines"]]
    rec["findings"] = [f for f in rec["findings"] if not touches_finding(f["text"])] + new.findings
    rec["lines_passed"] = sum(l["passed"] for l in rec["lines"])
    rec["passed"] = all(l["passed"] for l in rec["lines"])
    old = [a for a in rec.get("amendments", []) if a["note"] != note] + ([rec.pop("amendment")] if "amendment" in rec else [])
    rec["amendments"] = old + [{"note": note, "commit": commit(), "lines_rerun": sorted(lines)}]
    path.write_text(json.dumps(rec, indent=1))
    print(f"{gate_id} after the amendment: {rec['lines_passed']} of {len(rec['lines'])} lines\n")


def g05_lines():
    kind = g05.UNRESTRICTED
    gate = Gate("G05", "")
    g05.judge(gate, kind, g05.bad_states()[kind])
    merge("G05", gate, lambda n: n.startswith(kind), lambda t: kind in t,
          "a tiling without the index rule is a valid state of the Python samplers")


def g06_lines():
    name = "schedules.linear_beta"
    gate = Gate("G06", "")
    bad, unclean, broken = g06.fuzz(gate, name, None, g06.sampler_targets()[name])
    g06.report(gate, name, bad, unclean, broken)
    merge("G06", gate, lambda n: n.startswith(name), lambda t: t.startswith(name),
          "linear_beta: the refusal of steps = 1 is accepted")


def g12_lines():
    gate = Gate("G12", "")
    g12.wilson_line(gate)
    merge("G12", gate, lambda n: n.startswith("9. wilson"), lambda t: t.startswith("wilson"),
          "line 9 compares with a tolerance of 1e-12")


def g12_line7():
    gate = Gate("G12", "")
    g12.independent_line(gate)
    merge("G12", gate, lambda n: n.startswith("7. indep"), lambda t: False, "line 7 with the pass line of stage3.md")


def g20_line_p():
    import g20_supercells as g20
    gate = Gate("G20", "")
    g20.power_line(gate)
    path = RECORDS / "G20.json"
    kept = RECORDS / "first-runs" / FIRST["G20"]
    if not kept.exists():
        kept.write_text(path.read_text())
    # the line's name carries its beta: give the old line the new name, then replace it
    path.write_text(path.read_text().replace("P power: s2u fast beta 0 ", "P power: s2u fast beta 1 "))
    merge("G20", gate, lambda n: n.startswith("P power"), lambda t: False, "line P at beta 1 instead of beta 0")


if __name__ == "__main__":
    for chosen in sys.argv[1:] or ["G05", "G06", "G12"]:
        {"G05": g05_lines, "G06": g06_lines, "G12": g12_lines, "G12-7": g12_line7,
         "G20": g20_line_p}[chosen]()
