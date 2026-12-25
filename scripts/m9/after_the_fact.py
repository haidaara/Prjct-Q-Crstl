"""M9: what was looked at after the exit test had been read. Decides nothing; no line of the protocol is judged here.

  python scripts/m9/after_the_fact.py       (reads data/m9/runs; log docs/m9/logs/after_the_fact.log, numbers after_the_fact.json)

A. The wake: mismatches in a box behind the obstacle, against the same box with the same front and no obstacle (the ghost), same places, same times.
B. How much of what is left could go at all: the fewest mismatches found for each layout in any run, against the floor.
C. Losses at zero temperature: which part of all of them went alone through a door.
D. Line 2.3 with both bands and both rules.
E. Lines 3.2 with all digits, and in how many layouts the number is the same.
Every difference is given with three standard errors beside it: the smallest effect that these runs could have shown.
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.m9 import common as C  # noqa: E402
from scripts.m9 import exit_test as X  # noqa: E402
from scripts.m9 import parts as P  # noqa: E402

OUT = {}


def boxed(runs, i, lo, hi, half):
    """Mismatches per run between lo and hi behind the centre (away from the seed) and within ``half`` to either side."""
    out = []
    for r in runs:
        p = np.array(r["hold"][i]["points"], float).reshape(-1, 2)
        out.append(((p[:, 0] > lo) & (p[:, 0] < hi) & (np.abs(p[:, 1]) < half)).sum())
    return np.array(out, float)


def wake(c):
    print("A. Mismatches per run in a box as wide as the obstacle, settled; obstacle minus ghost at the same places (three errors)")
    for name, r in (("pore", 6.0), ("pin", 6.0), ("pore_fit", 6.0), ("pore_r3", 3.0), ("pore_r10", 10.0)):
        for word, lo, hi in (("next to the wall, 0 to 8 behind", r, r + 8), ("wake, 8 to 24 behind", r + 8, r + 24), ("before it, 8 to 16 ahead", -r - 16, -r - 8)):
            print(f"   {name}, {word}")
            for i, t in enumerate(C.HOLD):
                x, g = boxed(c[name], i, lo, hi, r), boxed(c["ghost"][:len(c[name])], i, lo, hi, r)
                d, e = X.jack(lambda a, b: a.mean() - b.mean(), x, g)
                OUT[f"A/{name}/{word}/{t}"] = [x.mean(), g.mean(), d, e]
                print(f"      {t:6d} sweeps: {x.mean():6.2f} against {g.mean():6.2f}, difference {d:+6.2f}({e:.2f}), three errors {3 * e:.2f}")


def lowest(c, d):
    print("B. The 20 layouts of part d (pore, radius 6, cut wall): fewest mismatches found in any settled reading of any run")
    names = [n for n in c if n.startswith("pore") and n not in ("pore_fit", "pore_r3", "pore_r10")]
    best, floor, front = {}, {}, {}
    for n in names:
        for r in c[n]:
            if r["place"] == r["hot"] and r["place"] < 40:
                best.setdefault(r["place"], []).extend(h["settled"] for h in r["hold"])
                floor[r["place"]] = sum(r["hold"][0]["classes"][k][2] for k in C.CLASSES)
                if n == "pore":
                    front[r["place"]] = r["hold"][-1]["settled"]
    some = sorted({r["hot"] for runs in d.values() for r in runs})
    for runs in d.values():
        for r in runs:
            best[r["hot"]].append(r["settled"])
    for word, places in (("20 layouts with anneals", some), ("all 40 places", sorted(best))):
        b, f, e = (np.array([v[k] for k in places], float) for v in ({k: min(v) for k, v in best.items()}, floor, front))
        (m, u), (w, s) = X.jack(np.mean, b - f), X.jack(np.mean, e - b)
        OUT[f"B/{word}"] = [b.mean(), f.mean(), m, u, w, s]
        print(f"   {word}: floor {f.mean():.1f}, fewest found {b.mean():.1f}, that is {m:.1f}({u:.1f}) above the floor, on the floor in {(b == f).sum()} of {len(b)}; "
              f"the normal run ends {w:.1f}({s:.1f}) above the fewest found")


def doors(b):
    print("C. Zero temperature behind the front: all losses of the cell, and those that went alone through a door")
    for name, runs in b.items():
        lost = np.array([sum(r["cold"][0]["classes"][k][1] - r["cold"][-1]["classes"][k][1] for k in C.CLASSES) for r in runs], float)
        door = np.array([r["cold"][-1]["door"] for r in runs], float)
        v, e = X.jack(X.share, lost, door)
        OUT[f"C/{name}"] = [lost.mean(), door.mean(), v, e]
        print(f"   {name:18s} lost {lost.mean():8.2f} per run, through doors {door.mean():6.2f}, share {v:.4f}({e:.4f})")


def scar(a):
    big = [f for f in P.WALL_FORMS if C.perimeter(f) > 18]
    x = np.array([[(sum(v[0] for v in w["classes"].values()) - X.CLEAN_FLOOR) / C.perimeter(f) for f, w in zip(P.WALL_FORMS, r["walls"]) if f in big] for r in a["walls_b0"]])
    v, e = X.jack(np.mean, x)
    print(f"D. Forced per edge length {v:.4f}({e:.4f})")
    for centre, band in ((0.60, 0.12), (0.55, 0.11)):
        off = abs(v - centre)
        print(f"   {centre:.2f} +- {band:.2f}: off by {off:.4f}, {off / e:.1f} errors; first rule (off <= band + 3 errors): {off <= band + 3 * e}; present rule (off <= band and 3 errors <= band): {off <= band and 3 * e <= band}")
        OUT[f"D/{centre:.2f}"] = [v, e, off]


def same_unpaired(c):
    print("E. Unpaired mismatches at the end, variant over normal case at the same 40 places")
    end = {n: np.array([X.class_table(r)[-1, 2] for r in c[n]]) for n in c}
    for n in ("pore_v0.03", "pore_v1", "pore_straight", "pore_uniform", "pore_freeze", "pore_c3", "pore_c5", "pore_heatbath"):
        x, y = end[n], end["pore"][:40]
        v, e = X.jack(lambda p, q: p.mean() / q.mean(), x, y)
        OUT[f"E/{n}"] = [v, e, int((x == y).sum())]
        print(f"   {n:14s} {v:.4f}({e:.4f}); the same number in {(x == y).sum()} of 40 layouts, largest difference {np.abs(x - y).max():.0f}")
    first = np.array([X.class_table(r)[0, 2] for r in c["pore"]])
    print(f"   normal case, 80 runs: {first.mean():.2f} just after the front, {end['pore'].mean():.2f} at the end")


def main():
    a, b, c, d = (X.load(p) for p in P.PARTS)
    wake(c)
    lowest(c, d)
    doors(b)
    scar(a)
    same_unpaired(c)
    (C.LOGS / "after_the_fact.json").write_text(json.dumps({k: [float(x) for x in v] for k, v in OUT.items()}, indent=1) + "\n")


if __name__ == "__main__":
    main()
