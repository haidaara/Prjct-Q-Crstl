"""The three M4 runs and the kernel job that G38 drew, made again with the revised error tool (22 December 2026).

G38 compares them with M4's log: its three "big" lines failed on the error bars because the tool had been
revised since. Printed here, for every field: the logged value, the new one and their ratio. The means must be
equal to the digit; only fields of the error tool may differ.

  python gates/diagnostics/g38_m4_revised.py        (a few minutes; log: gates/records/G38_m4_revised.txt)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import g38_reruns as G

LINES, PAIRS = [], []


class Gate:
    def line(self, name, passed, detail=""):
        LINES.append(name)
        for key, (old, new) in zip(("mean", "error", "tau_int", "c", "c_error", "attempts", "moves", "half_means")
                                   if "big" in name else ("chi2", "dof", "prob", "states_visited", "impossible", "test 1", "test 2"), PAIRS):
            ratio = f", ratio {new / old:.4f}" if isinstance(old, float) and old else ""
            LINES.append(f"  {key}: logged {old}, now {new}{ratio}{'' if equal(old, new) else '  <- differs'}")
        PAIRS.clear()


equal = G.same


def keep(a, b):
    PAIRS.append((a, b))
    return equal(a, b)


if __name__ == "__main__":
    G.same = keep
    G.m4(Gate())
    text = "\n".join(LINES) + "\n"
    print(text)
    (Path(__file__).resolve().parents[1] / "records" / "G38_m4_revised.txt").write_text(text)
