"""M9: what was looked at after the exit test had been read. Decides nothing; no line of the protocol is judged here.

  python scripts/m9/after_the_fact.py       (reads data/m9/runs; log docs/m9/logs/after_the_fact.log, numbers after_the_fact.json)

A. The wake: mismatches in a box behind the obstacle, against the same box with the same front and no obstacle (the ghost), same places, same times.
B. How much of what is left could go at all: the fewest mismatches found for each layout in any run, against the floor.
C. Losses at zero temperature: which part of all of them went alone through a door.
D. Line 2.3 with both bands and both rules.
E. Lines 3.2 with all digits, and in how many layouts the number is the same.
F. The half times of 5.2 in sweeps, and the shares of the walk model of 4.3 for both radii together.
G. The errors of 2.5 and 4.2 taken the other way: 2.5 with the errors of the two conditions added in squares (they have hot starts of their own),
   4.2 with the runs of one hot start left out of both speeds together (they share them).
H. The scar on the two sides at the same distance from the wall, 0 to 8 ahead against 0 to 8 behind (the References cross-check asked for it), and how far each box
   is from the strip of the seed.
I. The Independent review's questions: on which ribbons the pairs of the best anneals sit; the share of the walk model at the loss of the tilings and at the
   model's own last time.
J. Two things that the exit test and this script take for granted: runs compared by number stand at the same place and come from the same hot start; the walk model has
   lost as much as the tilings before its last time. The script stops if not.
K. For the table beside Wang et al. (record, 3.11), from the maps of beside_wang.py (run that first): is the order on the meeting line lower than at the
   sides because of the pore? How much order comes back from reading to reading?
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


def spelled_out(b, c):
    print("F. Half of the excess has gone after (sweeps); share alone through a door, both radii together: walk model, tilings")
    for n in ("pore_c3", "pore", "pore_c5"):
        x = np.array([[sum(h["classes"][k][1] - h["classes"][k][2] for k in C.CLASSES) for h in r["hold"]] for r in c[n]], float)
        OUT[f"F/half/{n}"] = [10 ** X.log_half(x)]
        print(f"   {n:8s} {10 ** X.log_half(x):,.0f}, rounded {round(10 ** X.log_half(x), -2):,.0f}")
    for tag in ("quench", "v0.3", "v0.03"):
        lost, door, walk = (p + q for p, q in zip(X.losses(b[f"doors_r6_{tag}"]), X.losses(b[f"doors_r10_{tag}"])))
        (m, u), (v, e) = X.jack(X.model_share, lost, walk), X.jack(X.share, lost, door)
        OUT[f"F/share/{tag}"] = [m, u, v, e]
        print(f"   {tag:8s} model {100 * m:.1f}({100 * u:.1f})%, tilings {100 * v:.1f}({100 * e:.1f})%")


def other_errors(b, c):
    print("G. Errors taken the other way (the value is the same)")
    last = {n: np.array([r["hold"][-1]["settled"] for r in c[n]], float) for n in ("pore_fit", "pin_fit", "ghost")}
    for n in ("pore_fit", "pin_fit"):
        (m, u), (g, w) = X.jack(np.mean, last[n]), X.jack(np.mean, last["ghost"])
        _, here = X.jack(lambda x, y: x.mean() - y.mean(), last[n], last["ghost"])
        OUT[f"G/2.5/{n}"] = [m - g, float(np.hypot(u, w)), here]
        print(f"   2.5 {n:9s} {m - g:.4f}, error {np.hypot(u, w):.4f} in squares, {here:.4f} in the exit test")
    tab = {t: [p + q for p, q in zip(X.losses(b[f"doors_r6_{t}"])[:2], X.losses(b[f"doors_r10_{t}"])[:2])] for t in ("quench", "v0.3", "v0.03")}
    for lo, hi in (("quench", "v0.3"), ("v0.3", "v0.03")):
        v, e = X.jack(lambda l1, d1, l2, d2: X.share(l2, d2) - X.share(l1, d1), *tab[lo], *tab[hi])
        here = float(np.hypot(X.jack(X.share, *tab[lo])[1], X.jack(X.share, *tab[hi])[1]))
        OUT[f"G/4.2/{hi} minus {lo}"] = [v, e, here]
        print(f"   4.2 {hi} minus {lo}: {v:.4f}, error {e:.4f} left out together, {here:.4f} in the exit test")


def both_sides(c):
    print("H. Obstacle minus ghost, 0 to 8 edge lengths from the wall, box as wide as the obstacle: behind, ahead, behind minus ahead")
    for name, r in (("pore", 6.0), ("pin", 6.0), ("pore_r3", 3.0), ("pore_r10", 10.0), ("pore_fit", 6.0), ("pin_fit", 6.0)):
        near = C.DISTANCE - r
        print(f"   {name}: this box ahead is {near - 8 - C.STRIP:g} to {near - C.STRIP:g} from the edge of the strip, the box 8 to 16 ahead {near - 16 - C.STRIP:g} to {near - 8 - C.STRIP:g}")
        for i, t in enumerate(C.HOLD):
            ghost = c["ghost"][:len(c[name])]
            x = [boxed(runs, i, lo, hi, r) for runs in (c[name], ghost) for lo, hi in ((r, r + 8), (-r - 8, -r))]
            row = [X.jack(f, *x) for f in (lambda a, b, g, h: a.mean() - g.mean(), lambda a, b, g, h: b.mean() - h.mean(),
                                           lambda a, b, g, h: a.mean() - g.mean() - b.mean() + h.mean())]
            OUT[f"H/{name}/{t}"] = [v for pair in row for v in pair]
            print(f"      {t:6d} sweeps: " + "  ".join(f"{v:+.2f}({e:.2f})" for v, e in row) + f"   three errors {3 * row[2][1]:.2f}")


def pairs_and_reach(b, d):
    print("I. Pairs in the best anneal of each of the 20 layouts, by class of ribbon (M misses the pore, Z ends at it without a door, F has a door)")
    best = {}
    for runs in d.values():
        for x in runs:
            if x["hot"] not in best or x["settled"] < best[x["hot"]]["settled"]:
                best[x["hot"]] = x
    pairs = {k: sum(x["classes"][k][1] - x["classes"][k][3] for x in best.values()) // 2 for k in C.CLASSES}
    OUT["I/pairs"] = list(pairs.values())
    print("   " + ", ".join(f"{k} {n}" for k, n in pairs.items()) + f"; on ribbons that miss the pore {100 * pairs['M'] / sum(pairs.values()):.0f}%")
    print("   walk model, share through doors: at the loss of the tilings, at its own last time; loss of the tilings, of the model at its last time")
    for name, runs in b.items():
        lost, _, walk = X.losses(runs)
        end = walk.sum(axis=0)[-1]
        if end.sum() < lost.sum():
            raise AssertionError(f"{name}: the walk model never lost as much as the tilings.")
        OUT[f"I/{name}"] = [X.model_share(lost, walk), end[0] / end.sum(), lost.sum(), end.sum()]
        print(f"   {name:18s} {X.model_share(lost, walk):.3f} {end[0] / end.sum():.3f}   {lost.sum():.0f} {end.sum():.0f}")


def paired(c):
    n = 0
    for name, runs in c.items():
        for other in ("ghost", "pore"):
            for x, y in zip(runs, c[other]):
                if (x["hot"], x["place"]) != (y["hot"], y["place"]):
                    raise AssertionError(f"{name} and {other}: runs of one number stand at different places.")
                n += 1
    print(f"J. {n} pairs of runs compared by number: the same place and the same number of the hot start in each; the walk model reached the loss of the tilings in every condition")


def beside(c):
    from scripts.m9 import beside_wang as W
    with np.load(C.DATA / "beside_wang.npz") as z:
        x = {n: z[n] for n in ("pore", "ghost")}
    print("K. Order 8 to 20 from the wall, meeting line minus sides: pore, ghost, pore minus ghost, three errors, and the last two in percent of the order of the ghost")
    line = {n: W.pick(v, 0, "meeting line, within 14 degrees", "8 to 20 from the wall") for n, v in x.items()}
    side = {n: W.pick(v, 0, "sides, 60 to 120 degrees", "8 to 20 from the wall") for n, v in x.items()}
    for i, t in enumerate(C.HOLD, start=1):
        p, g = (line[n][:, i] - side[n][:, i] for n in ("pore", "ghost"))
        (a, _), (b, _) = X.jack(np.mean, p), X.jack(np.mean, g)
        d, e = X.jack(lambda u, v: u.mean() - v.mean(), p, g)
        full = 100 / side["ghost"][:, i].mean()
        OUT[f"K/dip/{t}"] = [a, b, d, e]
        print(f"   {t:6d} sweeps: {a:+.4f} {b:+.4f} {d:+.4f}({e:.4f}) {3 * e:.4f}   {full * d:+.1f}% {full * 3 * e:.1f}%")
    print("   Wang et al., Fig. 2(e), as the References thread read it off (note 13): 0.088 in the dip against 0.12 beside it, "
          f"{100 * (0.088 / 0.12 - 1):.0f}%; at the end of their Fig. 4(a) 0.110 against 0.125, {100 * (0.110 / 0.125 - 1):.0f}%")
    print("   gain of order between readings 100, 300, 1,000, 3,000, 10,000, 30,000 sweeps")
    for ring in W.RINGS:
        for sector in ("meeting line, within 14 degrees", "all round"):
            for n, v in x.items():
                y = W.pick(v, 0, sector, ring)
                m = [X.jack(lambda u: u.mean(), y[:, i + 1] - y[:, i]) for i in range(2, 7)]
                OUT[f"K/gain/{ring}/{sector}/{n}"] = [q for pair in m for q in pair]
                print(f"   {ring:22s} {sector:32s} {n:6s}" + " ".join(f"{a:+.4f}({b:.4f})" for a, b in m))
    for ring in W.RINGS:
        p, g = (W.pick(x[n], 0, "all round", ring)[:, -1] for n in ("pore", "ghost"))
        d, e = X.jack(lambda u, v: 100 * (u.mean() / v.mean() - 1), p, g)
        OUT[f"K/end/{ring}"] = [d, e]
        print(f"   at the end, all round, {ring}: order {d:+.1f}({e:.1f})% against the ghost")


def main():
    a, b, c, d = (X.load(p) for p in P.PARTS)
    print(f"Unit: mismatches per cell of 9,349 tiles, {C.BREADTH:.1f} by {C.HEIGHT:.1f} edge lengths; one per cell is {1000 / (C.BREADTH * C.HEIGHT):.3f} per 1,000 square edge lengths")
    wake(c)
    lowest(c, d)
    doors(b)
    scar(a)
    same_unpaired(c)
    spelled_out(b, c)
    other_errors(b, c)
    both_sides(c)
    pairs_and_reach(b, d)
    paired(c)
    beside(c)
    (C.LOGS / "after_the_fact.json").write_text(json.dumps({k: [float(x) for x in v] for k, v in OUT.items()}, indent=1) + "\n")


if __name__ == "__main__":
    main()
