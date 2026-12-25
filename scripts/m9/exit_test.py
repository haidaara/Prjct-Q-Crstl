"""M9 exit test: criteria and tables from the stored runs (docs/m9/exit-test.md, Section 2).
``python scripts/m9/exit_test.py`` after production, ``--dry`` for the dry run. Prints the record and
returns 1 if a criterion fails."""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts.m9 import common as C  # noqa: E402
from scripts.m9 import parts as P  # noqa: E402
from scripts.m9 import walk_model  # noqa: E402,F401

CLEAN_FLOOR = 4                              # ribbon bound of the cell without an obstacle
WALK_TIMES = 10                              # readings of the walk model in relax_cold
LINES = []


def line(name, ok, text):
    LINES.append((name, bool(ok)))
    print(f"  {'PASS' if ok else 'FAIL'}  {name:5s} {text}")


def equal(name, v, ref, tol, e, text):
    """An equality line: |v - ref| <= tol, a miss of three errors allowed, and three errors not above tol.
    Without the second half a line would pass the more easily the less it knows."""
    strong = 3 * e <= tol
    line(name, strong and abs(v - ref) <= tol + 3 * e, text + ("" if strong else "  [too weak: three errors exceed the band]"))


def jack(f, *arrays):
    """Value of f on the runs and its jackknife error. Runs are the first axis, paired; run k starts from hot
    start k mod ``P.HOT_STARTS``, and runs of one hot start are left out together."""
    start = [np.arange(len(a)) % P.count(P.HOT_STARTS) for a in arrays]
    n = max(s.max() for s in start) + 1
    left = np.array([f(*(a[s != k] for a, s in zip(arrays, start))) for k in range(n)])
    return float(f(*arrays)), float(math.sqrt((n - 1) / n * ((left - left.mean(axis=0)) ** 2).sum()))


def load(part):
    return {name: C.results(name, specs) for name, specs in P.conditions(part).items()}


def class_table(r, classes="MZF"):
    """Per reading of a held run: (mismatches, floor, sum of |net|) over the classes."""
    return np.array([[sum(h["classes"][c][i] for c in classes) for i in (1, 2, 3)] for h in r["hold"]], float)


def machine(data):
    print("\n1. The machine")
    names = {}
    for runs in data.values():
        for r in runs:
            for k, ok in r["checks"].items():
                names.setdefault(k, []).append(ok)
    for k, v in names.items():
        line("1.1", all(v), f"{k}: {sum(v)} of {len(v)} runs")
    ten = [r["orientations"] for runs in data.values() for r in runs if "orientations" in r]
    line("1.2", min(ten) == 10, f"all ten tile orientations present in {ten.count(10)} of {len(ten)} layouts")


def scar(a, c):
    print("\n2. The scar: forced mismatches per edge length of wall, (floor - 4) / perimeter")
    per = {}
    for name, runs in a.items():
        beta = float(name.split("_b")[1])
        for i, form in enumerate(P.WALL_FORMS):
            x = np.array([sum(v[0] for v in r["walls"][i]["classes"].values()) - CLEAN_FLOOR for r in runs])
            per[beta, form] = x / C.perimeter(form)
    print("   wall made at beta " + "".join(f"{b:>16g}" for b in P.WALL_BETAS))
    for form in P.WALL_FORMS:
        print(f"   {str(form):28s}" + "".join(
            f"{per[b, form].mean():9.3f}({per[b, form].std(ddof=1) / len(per[b, form]) ** 0.5:.3f})" for b in P.WALL_BETAS))
    big = [f for f in P.WALL_FORMS if C.perimeter(f) > 18]
    pool = lambda b: np.stack([per[b, f] for f in big], axis=1)        # noqa: E731  runs x forms
    mean, err = jack(np.mean, pool(0.0))
    for k, form in enumerate(big):
        v, e = jack(lambda x, k=k: x[:, k].mean() / x.mean(), pool(0.0))
        equal("2.1" if form[0] == "disc" else "2.2", v, 1, 0.25, e, f"{form} over the mean of all: {v:.2f}({e:.2f}), allowed 1 +- 0.25")
    equal("2.3", mean, 0.60, 0.12, err, f"mean {mean:.3f}({err:.3f}), predicted 0.60 +- 0.12")
    v, e = jack(lambda x, y: x.mean() / y.mean(), pool(0.0), pool(2.0))
    line("2.4", v - 3 * e > 1.5, f"wall of a hot tiling over wall made at beta 2: {v:.2f}({e:.2f}), predicted above 1.5")
    for kind in ("pore_fit", "pin_fit"):
        last = lambda name: np.array([x["hold"][-1]["settled"] for x in c[name]], float)     # noqa: E731
        v, e = jack(lambda x, y: x.mean() - y.mean(), last(kind), last("ghost"))
        equal("2.5", v, 0, 3, e, f"{kind} minus ghost at the end: {v:.1f}({e:.1f}), allowed +- 3")
    missing = lambda name: np.array([r["hold"][-1]["classes"]["M"][1] - r["hold"][-1]["classes"]["M"][2] for r in c[name]], float)   # noqa: E731
    v, e = jack(lambda x, y: x.mean() - y.mean(), missing("pore"), missing("ghost"))
    line("2.6", v > 3 * e, f"excess at the end on ribbons that miss the pore, cut wall minus ghost: {v:.1f}({e:.1f}), predicted above 0")


def no_part(c, d):
    print("\n3. The front has no part in the scar (end of the hold, settled)")
    print("   condition          mismatches     unpaired        floor")
    end = {name: np.stack([class_table(r)[-1] for r in runs]) for name, runs in c.items()}
    for name, x in end.items():
        e = x.std(axis=0, ddof=1) / len(x) ** 0.5
        print(f"   {name:16s}" + "".join(f"{x[:, i].mean():8.1f}({e[i]:.1f})" for i in (0, 2, 1)))
    same = ("pore", "pore_v0.03", "pore_v1", "pore_straight", "pore_uniform")
    for name in same:
        v, e = jack(lambda x: x[:, 2].sum() / x[:, 1].sum() - 1, end[name])
        line("3.1", v + 3 * e <= 0.20, f"{name}: unpaired above the floor by {100 * v:.0f}({100 * e:.0f})%, predicted below 20%")
    for name in same[1:]:
        v, e = jack(lambda x, y: x[:, 2].mean() / y[:, 2].mean(), end[name], end["pore"][:len(end[name])])      # same places
        equal("3.2", v, 1, 0.10, e, f"{name} over pore, unpaired: {v:.2f}({e:.2f}), allowed 1 +- 0.10")
    found = {}
    for r in d["anneal_30000"]:
        found.setdefault(r["hot"], []).append(sum(r["classes"][k][3] for k in C.CLASSES))
    without = np.array([np.mean(x) for x in found.values()])
    behind = np.array([end["pore"][i, 2] for i, r in enumerate(c["pore"]) if r["place"] in found])
    v, e = jack(lambda x, y: x.mean() / y.mean(), behind, without)
    equal("3.3", v, 1, 0.10, e, f"behind the front over long anneals of the same layouts without one, unpaired: {v:.2f}({e:.2f}), allowed 1 +- 0.10")
    return end


def by_door(b):
    print("\n4. By which door (zero temperature behind the front, class F)")
    print("   condition            lost  through doors   share        model at equal loss")
    tab = {}
    for name, runs in b.items():
        lost = np.array([r["cold"][0]["classes"]["F"][1] - r["cold"][-1]["classes"]["F"][1] for r in runs], float)
        door = np.array([r["cold"][-1]["door"] for r in runs], float)
        walk = np.array([np.vstack([[0, 0], r["walk"]]) for r in runs])          # runs x times x (door, pairs)
        tab[name] = (lost, door, walk)
        s, m = share(lost, door), model_share(lost, walk)
        print(f"   {name:18s}{lost.sum():7.0f}{door.sum():10.0f}      {s:6.3f}          {m:6.3f}")
    pooled = {}
    for tag, limit in (("quench", 0.10), ("v0.3", 0.25), ("v0.03", 0.50)):
        pooled[tag] = [x + y for x, y in zip(tab[f"doors_r6_{tag}"], tab[f"doors_r10_{tag}"])]
        v, e = jack(share, *pooled[tag][:2])
        line("4.1", v + 3 * e < limit, f"{tag}: share alone through a door {v:.3f}({e:.3f}), predicted below {limit}")
    for lo, hi in (("quench", "v0.3"), ("v0.3", "v0.03")):
        (v, e), (w, u) = jack(share, *pooled[lo][:2]), jack(share, *pooled[hi][:2])
        e = math.hypot(e, u)                                    # the conditions may differ in number of runs
        line("4.2", w - v > 3 * e, f"share larger for {hi} than for {lo}: by {w - v:.3f}({e:.3f})")
    for tag, x in pooled.items():
        v, e = jack(lambda lost, door, walk: model_share(lost, walk) - share(lost, door), *x)
        equal("4.3", v, 0.05, 0.10, e, f"{tag}: model minus tiling {v:+.3f}({e:.3f}), allowed -0.05 to +0.15")
    print("   mismatches left, class by class, at " + ", ".join(map(str, C.COLD_TIMES)) + " sweeps (floor)")
    for name, runs in b.items():
        for k in C.CLASSES:
            x = np.array([[h["classes"][k][1] for h in r["cold"]] for r in runs], float).mean(axis=0)
            floor = np.mean([r["cold"][0]["classes"][k][2] for r in runs])
            print(f"   {name:18s} {k} " + " ".join(f"{v:7.1f}" for v in x) + f"   ({floor:.1f})")


def share(lost, door):
    return door.sum() / lost.sum() if lost.sum() else 0.0


def model_share(lost, walk):
    """Share of the walk model when all runs together have lost as many as the tilings did."""
    mean = walk.sum(axis=0)
    total = mean.sum(axis=1)
    want = min(lost.sum(), total[-1])
    return float(np.interp(want, total, mean[:, 0]) / want) if want else 0.0


def how_fast(c):
    print("\n5. How fast: excess over the floor, settled copies, at " + ", ".join(map(str, C.HOLD)) + " sweeps")
    ex = lambda name, k: np.array([[h["classes"][k][1] - h["classes"][k][2] for h in r["hold"]] for r in c[name]], float)   # noqa: E731
    for name in c:
        for k in C.CLASSES:
            x = ex(name, k)
            if x.any():
                print(f"   {name:16s} {k} " + " ".join(f"{m:6.1f}({s:.1f})" for m, s in zip(
                    x.mean(axis=0), x.std(axis=0, ddof=1) / len(x) ** 0.5)))
    for t in (1000, 3000):
        i = C.HOLD.index(t)
        ratio = lambda x, y, i=i: (x[:, i].sum() / x[:, 0].sum()) / (y[:, i].sum() / y[:, 0].sum())   # noqa: E731
        v, e = jack(ratio, ex("pore", "F"), ex("pin", "F"))
        line("5.1", v - 3 * e > 1 / 1.5, f"fraction left at {t} sweeps, door open over shut: {v:.2f}({e:.2f}), predicted above 0.67")
    allx = {n: sum(ex(n, k) for k in C.CLASSES) for n in ("pore_c3", "pore", "pore_c5")}
    half = {}
    for n, x in allx.items():
        half[n] = jack(log_half, x)
        print(f"   {n:8s} half of the excess has gone after 10^{half[n][0]:.2f}({half[n][1]:.2f}) sweeps")
    for a, b in (("pore_c3", "pore"), ("pore", "pore_c5")):
        v, e = jack(lambda x, y: log_half(y) - log_half(x), allx[a], allx[b])
        line("5.2", v > 3 * e, f"{b} heals later than {a}: by 10^{v:.2f}({e:.2f})")


def log_half(x):
    """log10 of the time at which the mean excess is half of that at the first reading (last reading if never)."""
    m = x.mean(axis=0) / x[:, 0].mean()
    logs = np.log10(np.array(C.HOLD[1:], float))
    logs, m = np.concatenate([[1.0], logs]), np.concatenate([[1.0], m[1:]])
    below = np.flatnonzero(m <= 0.5)
    if not len(below):
        return logs[-1]
    k = below[0]
    return logs[k - 1] + (logs[k] - logs[k - 1]) * (m[k - 1] - 0.5) / (m[k - 1] - m[k])


def where(c):
    print("\n6. Where")
    at = lambda name, i: [np.array(r["hold"][i]["points"], float).reshape(-1, 2) for r in c[name]]   # noqa: E731
    for name, radius in (("pore_r3", 3.0), ("pore", 6.0), ("pore_r10", 10.0)):
        count = lambda pts, r=radius: np.array([((np.hypot(*p.T) - r < 8).sum(), len(p)) for p in pts], float)   # noqa: E731
        v, e = jack(lambda x, g: np.divide(*(x.mean(axis=0) - g.mean(axis=0))), count(at(name, -1)), count(at("ghost", -1)))
        line("6.1", v - 3 * e > 0.5, f"{name}: {100 * v:.0f}({100 * e:.0f})% of the excess over the ghost lies within 8 of the wall, predicted above 50%")

    def seam(pts, r=6.0):
        """Mismatches on the meeting line behind the obstacle, and on two strips beside it (same area)."""
        out = []
        for p in pts:
            deep = (p[:, 0] > r + 5) & (p[:, 0] < r + 30)
            out.append([(deep & (np.abs(p[:, 1]) < 5)).sum(),
                        (deep & (np.abs(p[:, 1]) >= 9) & (np.abs(p[:, 1]) < 14)).sum()])
        return np.array(out, float)
    for name in ("ghost", "pore_fit", "pore"):
        for i, t in enumerate(C.HOLD):
            if t in (0, 1000, C.HOLD[-1]):
                x = seam(at(name, i))
                print(f"   {name:9s} {t:6d} sweeps: on the meeting line {x[:, 0].mean():.2f}, beside it {x[:, 1].mean():.2f} per run")
    v, e = jack(lambda x: x[:, 0].sum() / max(x[:, 1].sum(), 1), seam(at("ghost", C.HOLD.index(1000))))
    line("6.2", v + 3 * e < 2, f"ghost, 1,000 sweeps after the arms met: meeting line over the strips beside it {v:.2f}({e:.2f}), predicted below 2")


def controls(c, d, end):
    print("\n7. Controls")
    for name in ("pore_straight", "pore_uniform"):
        v, e = jack(lambda x, y: x[:, 0].mean() / y[:, 0].mean(), end[name], end["pore"][:len(end[name])])
        equal("7.1", v, 1, 0.20, e, f"{name} over pore, mismatches at the end: {v:.2f}({e:.2f}), allowed 1 +- 0.20")
    v, e = jack(lambda x, y: x[:, 2].mean() / y[:, 2].mean(), end["pore_heatbath"], end["pore"][:len(end["pore_heatbath"])])
    equal("7.2", v, 1, 0.10, e, f"heat bath over Metropolis, unpaired at the end: {v:.2f}({e:.2f}), allowed 1 +- 0.10")
    first = {n: np.array([class_table(r)[0, 0] for r in c[n]]) for n in ("pore", "pore_freeze", "pore_uniform")}
    print("   just after the front: " + ", ".join(f"{n} {x.mean():.1f}({x.std(ddof=1) / len(x) ** 0.5:.1f})" for n, x in first.items()))
    print("   the pore tilings that a front left (end of the hold) against long anneals of the same layout:")
    long = {}
    for name in d:
        for r in d[name]:
            long.setdefault(name, {}).setdefault(r["hot"], []).append(r)
    for name, starts in long.items():
        low = np.array([min(x["settled"] for x in rs) for rs in starts.values()], float)
        floor = np.array([sum(rs[0]["classes"][k][2] for k in C.CLASSES) for rs in starts.values()], float)
        single = np.array([min(sum(x["classes"][k][3] for k in C.CLASSES) for x in rs) for rs in starts.values()], float)
        front = np.array([r["hold"][-1]["settled"] for r in c["pore"] if r["place"] in starts], float)
        print(f"   {name:14s} lowest found {low.mean():.1f}, floor {floor.mean():.1f}, reached in {(low == floor).sum()} of {len(low)}, unpaired {single.mean():.1f}; "
              f"behind the front {front.mean():.1f}")


def main(argv):
    if "--dry" in argv:
        P.DRY, C.STORE_PREFIX = True, "dry_"
    a, b, c, d = (load(p) for p in P.PARTS)
    print(f"M9 exit test{' (dry run, pilot seeds)' if P.DRY else ''}: {sum(len(r) for x in (a, b, c, d) for r in x.values())} runs")
    machine({**a, **b, **c, **d})
    scar(a, c)
    end = no_part(c, d)
    by_door(b)
    how_fast(c)
    where(c)
    controls(c, d, end)
    bad = [n for n, ok in LINES if not ok]
    print(f"\n{len(LINES) - len(bad)} of {len(LINES)} lines pass" + (f"; failed: {', '.join(bad)}" if bad else ""))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
