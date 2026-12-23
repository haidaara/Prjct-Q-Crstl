"""Independent M2 numbers for a lab snapshot, for the L2 acceptance checks (check-l2.cjs).

Reads a snapshot (format qlab-snapshot/1 or 2) on stdin, rebuilds the state and prints, as
JSON, what M2 itself says about it: ``measure_all`` (no C clusters), the window excess of
every vertex (minimax placement) and the reversed single pairs of ``violation_census``. Uses
only src.lattice and src.measures: no code of the lab's panels.

    python lab-studio/tools/m2_values.py < snapshot.json
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from src.lab.session import state_from_snapshot  # noqa: E402  (rebuilds the M1 state only)
from src.measures.perp import window_report  # noqa: E402
from src.measures.summary import measure_all  # noqa: E402
from src.measures.violations import violation_census  # noqa: E402


def main():
    snap = json.load(sys.stdin)
    st = state_from_snapshot(snap)
    m = measure_all(st, clusters=False)
    excess = window_report(st, "minimax")["excess_by_vertex"]
    print(json.dumps({"measures": m,
                      "excess": {",".join(map(str, v)): e for v, e in excess.items()},
                      "single": len(violation_census(st)["single"])}))


if __name__ == "__main__":
    main()
