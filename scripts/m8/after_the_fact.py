"""M8: looks taken AFTER the exit test was read, to understand criterion 3.1, which failed. They decide
nothing and change no verdict (exit test, Section 5). Log: docs/m8/logs/after_the_fact.log

1. The ramp of a front of width w reaches the ramp of its mirror image once Y + w > H / 2: from then on there is no
   fully hot tiling left. For w = 30 that is so from Y = 38.75 on, for w = 10 from 58.75, for w = 3 from 65.75,
   while all fronts are read from Y = 30 to 68. The ratio front / uniform is read again in windows of Y.
2. How much of the excess just behind the front is made of mismatches without a partner on their piece of ribbon.
3. The finished cell, front against uniform cooling, at every cold side of part 5 (the exit test prints them without a
   comparison).
4. Line F2 of the follow-up again with errors paired over the shared hot starts (F2 adds the two errors as if independent).
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts.m8 import common as C  # noqa: E402
from scripts.m8 import exit_test as X  # noqa: E402
from scripts.m8 import followup_pe as PE  # noqa: E402
from scripts.m8 import parts as P  # noqa: E402

WINDOWS = {"as in the test, Y from 30": (30, 69), "hot part still there for every width, Y 30 to 38": (30, 38), "Y 38 to 53": (38, 53), "Y 53 to 68": (53, 69)}


def main():
    lines, out = [], {}

    def say(text=""):
        print(text, flush=True)
        lines.append(text)
    X.load()
    say(__doc__.split("\n\n")[0])
    conditions = [(v, 10.0) for v in P.SPEEDS] + [(v, w) for w in (3.0, 30.0) for v in P.RAMP_SPEEDS]
    say("\n1. front / uniform just behind the front (0 to 10), cold side 6, by window of Y")
    say("   v       w    Pe      " + "   ".join(WINDOWS))
    table = {}
    for v, w in sorted(conditions, key=lambda c: c[0] * c[1]):
        u = X.zone_values(X.get("uniform", v, w=w), X.NEAR)
        row = []
        for window in WINDOWS.values():
            f = [X.density(r, "w55", X.NEAR, window) for r in X.get("front", v, w=w)]
            row.append(X.ratio(f, u))
        table[(v, w)] = row
        say(f"   {v:<7g} {w:<4g} {v * w / (2 * X.WALK_D * 6):.4f}  " + "   ".join(f"{r:.2f}({e:.2f})" for r, e in row))
    pe = [v * w for v, w in table]
    for k, name in enumerate(WINDOWS):
        rho = stats.spearmanr(pe, [table[c][k][0] for c in table]).statistic
        narrow = [c for c in table if c[1] != 30]
        rho_narrow = stats.spearmanr([v * w for v, w in narrow], [table[c][k][0] for c in narrow]).statistic
        out[name] = {"rho": rho, "rho_without_w30": rho_narrow, "ratios": {f"{v:g}/{w:g}": table[(v, w)][k] for v, w in table}}
        say(f"   rank correlation with Pe, {name}: {rho:+.2f} over all 12, {rho_narrow:+.2f} without w = 30")
    say("\n2. between the strip and 36 edge lengths from it when the front has just passed that line: front minus uniform,")
    say("   all mismatches and those without a partner on their piece of ribbon (paired over hot starts)")
    for cold in P.COLD:
        for v in (0.003, 0.01, 0.03, 0.1):
            f, u = (X.get(kind, v, cold=cold) for kind in ("front", "uniform"))
            all_, single = (np.array([sum(a["charges"][k]) - sum(b["charges"][k]) for a, b in zip(f, u)], dtype=float) for k in ("count", "unpaired"))
            share = [np.mean([sum(r["charges"]["unpaired"]) for r in runs]) / np.mean([sum(r["charges"]["count"]) for r in runs]) for runs in (f, u)]
            out[f"excess/{cold:g}/{v:g}"] = {"all": X.mean_err(all_), "unpaired": X.mean_err(single), "part": X.ratio(single, all_), "share": share}
            say(f"   cold {cold:g} v {v:<6g} excess {X.pm(all_, 1)}, of it unpaired {X.pm(single, 1)}; unpaired part of the excess " + "{:.2f}({:.2f})".format(*X.ratio(single, all_)) + f"; unpaired share of all: front {share[0]:.2f}, uniform {share[1]:.2f}")
    say("\n3. the finished cell after settling, mismatches, front against matched uniform cooling (paired over hot starts)")
    for v in P.COLD_SPEEDS:
        for cold in sorted(set(P.COLD_SCAN) | set(P.COLD)):
            f, u = ([r["settled"]["E"] for r in X.get(kind, v, cold=cold)] for kind in ("front", "uniform"))
            r, e = X.ratio(f, u)
            out[f"finished/{v:g}/{cold:g}"] = {"front": X.mean_err(f), "uniform": X.mean_err(u), "ratio": [r, e], "z": X.z_paired(f, u)}
            say(f"   v {v:<5g} cold {cold:<4g} front {X.pm(f, 1)}, uniform {X.pm(u, 1)}, ratio {r:.2f}({e:.2f}), z {X.z_paired(f, u):+.1f}")
    if (C.LOGS / "followup_pe.json").exists():
        run = json.loads((C.LOGS / "followup_pe.json").read_text())
        say("\n4. follow-up runs (docs/m8/logs/followup_pe.log), conditions of equal Pe: difference of the ratios front / uniform, error")
        say("   paired over the hot starts (jackknife); in brackets the one that line F2 used")
        for control, word in (("uniform", "whole free part"), ("uniform_same_place", "control at the same place")):
            for a, b in PE.EQUAL:
                x, y = (run[f"{v:g}/{w:g}"] for v, w in (a, b))
                f1, u1, f2, u2 = (np.array(q) for q in (x["front"], x[control], y["front"], y[control]))
                n = len(f1)
                left = (f1.sum() - f1) / (u1.sum() - u1) - (f2.sum() - f2) / (u2.sum() - u2)
                d, e = f1.mean() / u1.mean() - f2.mean() / u2.mean(), math.sqrt((n - 1) / n * ((left - left.mean()) ** 2).sum())
                old = math.hypot(X.ratio(f1, u1)[1], X.ratio(f2, u2)[1])
                out[f"equal_pe/{control}/{a[0]:g}/{a[1]:g}/{b[0]:g}/{b[1]:g}"] = {"difference": [float(d), e], "error_F2": old}
                say(f"   {word}: v {a[0]:g} w {a[1]:g} minus v {b[0]:g} w {b[1]:g}: {d:+.2f}({e:.2f}) [{old:.2f}], z {d / e:+.1f}")
    (C.LOGS / "after_the_fact.log").write_text("\n".join(lines) + "\n")
    (C.LOGS / "after_the_fact.json").write_text(json.dumps(out, indent=0))


if __name__ == "__main__":
    main()
