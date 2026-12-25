"""M8 exit test: the analysis of the production runs, with the criteria of
docs/m8/exit-test.md (Section 2), fixed before the first production run.

  python scripts/m8/exit_test.py            every part (runs what is not yet in the store)
  python scripts/m8/exit_test.py --dry      the same analysis on the dry run (pilot seeds)

Never start it while production.py is running: it would make the missing runs a second time.

Log: docs/m8/logs/exit_test.log; numbers for the figures: docs/m8/logs/results.json. Lines
marked [criterion] decide the exit test; every other line is a reported number.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts.m8 import common as C  # noqa: E402
from scripts.m8 import parts as P  # noqa: E402

RESULTS = {}
LIMIT = 3.0                                  # "agree": within three standard errors
NEAR, MID, FAR = (0, 10), (10, 30), (30, 55)  # distances behind the front, in edge lengths
ZONES = {"near": NEAR, "mid": MID, "far": FAR}
STEADY = 30.0                                # readings count from Y = 30 on
WALK_D = 1.2                                 # diffusion of a mismatch, Pe = v w / (2 D beta_c) (mismatch_walk.py)
RATE_SCAN = {10: (404.2, 2.5), 30: (188.0, 2.2), 100: (25.9, 1.2), 300: (4.30, 0.53),
             1000: (0.47, 0.12), 3000: (0.40, 0.10)}   # References note 23, 60 runs each


class Log:
    def __init__(self):
        self.lines, self.criteria = [], []

    def __call__(self, text=""):
        print(text, flush=True)
        self.lines.append(text)

    def criterion(self, number, text, passed):
        self.criteria.append((number, bool(passed)))
        self(f"  [criterion {number}] {text}: {'PASS' if passed else 'FAIL'}")


# ---------------------------------------------------------------- numbers from runs
def mean_err(values):
    a = np.asarray(values, dtype=float)
    return float(a.mean()), float(a.std(ddof=1) / math.sqrt(len(a)))


def pm(values, digits=2):
    m, e = mean_err(values)
    return f"{m:.{digits}f}({e:.{digits}f})"


def z_paired(a, b):
    """Mean of a - b over its standard error, run by run on the same hot starts."""
    m, e = mean_err(np.asarray(a, dtype=float) - np.asarray(b, dtype=float))
    return m / e if e > 0 else (0.0 if m == 0 else math.copysign(math.inf, m))


def z_free(a, b):
    (ma, ea), (mb, eb) = mean_err(a), mean_err(b)
    e = math.hypot(ea, eb)
    return (ma - mb) / e if e > 0 else 0.0


def ratio(a, b):
    """Mean(a) / mean(b) with a jackknife error over the shared hot starts."""
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    n = len(a)
    r = a.mean() / b.mean()
    left = (a.sum() - a) / (b.sum() - b)
    return float(r), float(math.sqrt((n - 1) / n * ((left - left.mean()) ** 2).sum()))


def density(run, cell, zone, window=None):
    """Mismatches per 1,000 tiles at distance zone = (a, b) behind the front, one run.
    For the controls the distance stands for the time D / v. Mean over the unit bins of the
    zone; a bin of a front is read at every whole Y from STEADY on (or in ``window``) at which it
    lies clear of the strip."""
    c = C.cell(cell)
    a, b = zone
    unit = 2 * c.breadth * c.density / 1000.0              # thousand tiles in a bin of width 1
    if "inside" in run:
        free = c.height / 2 - C.STRIP - C.MARGIN
        return float(np.mean([run["inside"][k] for k in range(a, b)]) / (unit * free))
    out = []
    for k in range(a, b):
        got = [row[k] if k < len(row) else 0 for j, row in enumerate(run["behind"], start=1)
               if C.STRIP + j - (k + 1) >= C.STRIP + C.MARGIN
               and (window or (STEADY, 1e9))[0] <= C.STRIP + j < (window or (STEADY, 1e9))[1]]
        out.append(np.mean(got))
    return float(np.mean(out) / unit)


def drift2(run, rows, when="end"):
    """Mean square drift of the rows (numbers from 0 at the strip), both sides, both components
    summed."""
    d = np.array(run[when]["drift"])[:, rows[0]:rows[1], :]
    return float((d ** 2).sum(axis=2).mean())


def wave(run, cell, k, when="settled"):
    """1 / K read from wave number k of C.WAVES: q^2 <power> / (2 A)."""
    c = C.cell(cell)
    f = _probe(cell)
    m1, m2 = C.WAVES[k]
    q = m1 * f._recip[0] + m2 * f._recip[1]
    return run[when]["waves"][k] * float(q @ q) / (2 * f.area) if c else None


_PROBES = {}


def _probe(cell):
    if cell not in _PROBES:
        _PROBES[cell] = C.FrontSampler(C.cell(cell).state, 0.0, seed="probe")
    return _PROBES[cell]


RUNS = {}


def load():
    for part in P.PARTS:
        for name, specs in P.conditions(part).items():
            RUNS[name] = C.run_condition(name, specs)


def get(kind, v, w=P.RAMP, cold=6.0, cell="w55", rule="metropolis"):
    return RUNS[P.name_of(kind, cell, v, w, cold, rule)]


def zone_values(runs, zone, cell="w55"):
    return [density(r, cell, zone) for r in runs]


# ---------------------------------------------------------------- part 1
def cooling_run(args):
    """The References scan with the front sampler: beta 0 to 5 in 100 equal steps over S
    sweeps on 1,364 tiles; ``smooth`` uses the continuous ramp instead."""
    from scripts.m5.common import start_state
    from src.annealing.schedules import linear_beta
    s, k, smooth = args
    f = C.FrontSampler(start_state(1364), 0.0, seed=f"m8/{'pilot/dry/' if P.DRY else ''}p0/scan/S{s}/{smooth}/{k}")
    f.run(2 * 1364)
    f.begin()
    if smooth:
        f.run_to(s, C.uniform_ramp(5.0, s))
    else:
        schedule = linear_beta(0.0, 5.0, 100, s)
        for stage, end in zip(schedule.stages, schedule.boundaries(f.n)):
            f.run_profile(f._begin + end - f.attempts, C.flat(stage.beta))
    return s, smooth, f.energy - 2


def part1(L):
    L("PART 1. Checks of the machine")
    names = list(next(iter(RUNS.values()))[0]["checks"])
    total = sum(len(r) for r in RUNS.values())
    for i, key in enumerate(names, start=1):
        good = sum(r["checks"][key] for runs in RUNS.values() for r in runs)
        L.criterion(f"1.1{chr(96 + i)}", f"{key} holds in {good} of {total} runs", good == total)
    runs = 40 if P.DRY else 200
    with C.Pool(4) as pool:
        done = pool.map(cooling_run, [(s, k, m) for s in RATE_SCAN for m in (0, 1) for k in range(runs)], chunksize=8)
    out = RESULTS["rate_scan"] = {}
    worst = 0.0
    for s, (want, err) in RATE_SCAN.items():
        step = [e for t, m, e in done if t == s and not m]
        smooth = [e for t, m, e in done if t == s and m]
        m, e = mean_err(step)
        z = (m - want) / math.hypot(e, err)
        worst = max(worst, abs(z))
        out[s] = {"step": mean_err(step), "smooth": mean_err(smooth), "references": [want, err]}
        L(f"  cooling beta 0 to 5 over {s} sweeps, 1,364 tiles: excess {pm(step)}, References {want}({err}), z = {z:+.1f}; continuous ramp {pm(smooth)}")
    L.criterion("1.2", f"the rate scan of the References is repeated (largest |z| {worst:.1f}, six rates)", worst <= LIMIT)


# ---------------------------------------------------------------- part 2
def part2(L):
    L("\nPART 2. Mismatches behind the front against its speed (ramp 10, 9,349 tiles)")
    L("  mismatches per 1,000 tiles; near 0-10, mid 10-30, far 30-55 edge lengths behind the cold end")
    out = RESULTS["speed"] = {}
    for cold in P.COLD:
        L(f"  cold side beta = {cold:g}; equilibrium there {1000 * C.e_inf(cold):.3f}")
        L("     v      | " + " | ".join(f"{z}: front, uniform, quench" for z in ZONES))
        for v in P.SPEEDS:
            row = {}
            for z, zone in ZONES.items():
                f, u, q = (zone_values(r, zone) for r in (get("front", v, cold=cold), get("uniform", v, cold=cold), get("quench", v)))
                row[z] = {"front": f, "uniform": u, "quench": q, "ratio": ratio(f, u), "ratio_quench": ratio(f, q), "z": z_paired(f, u)}
            out[f"{cold:g}/{v:g}"] = row
            L(f"    {v:<7g} | " + " | ".join(f"{pm(row[z]['front'])} {pm(row[z]['uniform'])} {pm(row[z]['quench'])}" for z in ZONES))
        L("     front / uniform at equal time (paired z)")
        for v in P.SPEEDS:
            L(f"    {v:<7g} | " + " | ".join("{:.2f}({:.2f}) z {:+.1f}".format(*out[f'{cold:g}/{v:g}'][z]["ratio"], out[f'{cold:g}/{v:g}'][z]["z"]) for z in ZONES))
    for i, cold in enumerate(P.COLD):
        tag = "ab"[i]
        steps = [(z, fast, slow, z_paired(out[f"{cold:g}/{fast:g}"][z]["front"], out[f"{cold:g}/{slow:g}"][z]["front"]))
                 for z in ("near", "mid") for fast, slow in ((1.0, 0.3), (0.3, 0.1), (0.1, 0.03))]
        L.criterion(f"2.1{tag}", f"cold {cold:g}: at equal distance the density falls at each step from v = 1 to 0.03, near and mid "
                    f"(smallest z {min(s[3] for s in steps):+.1f})", min(s[3] for s in steps) >= LIMIT)
        far = z_paired(out[f"{cold:g}/1"]["far"]["front"], out[f"{cold:g}/0.01"]["far"]["front"])
        L.criterion(f"2.2{tag}", f"cold {cold:g}: far behind the front it is lower at v = 0.01 than at v = 1 (z {far:+.1f})", far >= LIMIT)
        slow = [out[f"{cold:g}/{v:g}"]["near"]["z"] for v in (0.03, 0.01, 0.003)]
        L.criterion(f"2.3{tag}", f"cold {cold:g}: at v = 0.03, 0.01 and 0.003 there are more mismatches just behind the front than in its matched "
                    f"uniform cooling at equal time (smallest z {min(slow):+.1f})", min(slow) >= LIMIT)
        (a, ea), (b, eb) = out[f"{cold:g}/0.003"]["near"]["ratio"], out[f"{cold:g}/1"]["near"]["ratio"]
        z = (a - b) / math.hypot(ea, eb)
        fast = max(abs(out[f"{cold:g}/10"][zone]["ratio"][0] - 1) for zone in ("near", "mid"))
        L.criterion(f"2.4{tag}", f"cold {cold:g}: this excess goes away with speed: front / uniform just behind the front is {a:.2f}({ea:.2f}) at v = 0.003 "
                    f"and {b:.2f}({eb:.2f}) at v = 1 (z {z:+.1f}); at v = 10 near and mid are within 5% of 1 (largest {100 * fast:.1f}%)", z >= LIMIT and fast <= 0.05)


# ---------------------------------------------------------------- part 3
def part3(L):
    L("\nPART 3. Which number decides: Pe = v w / (2 D beta_c) with D = 1.2, cold 6")
    rows = []
    for w, speeds in ((P.RAMP, P.SPEEDS), (3.0, P.RAMP_SPEEDS), (30.0, P.RAMP_SPEEDS)):
        for v in speeds:
            f, u = get("front", v, w=w), get("uniform", v, w=w)
            row = {"v": v, "w": w, "pe": v * w / (2 * WALK_D * 6.0)}
            for z in ("near", "mid"):
                a, b = zone_values(f, ZONES[z]), zone_values(u, ZONES[z])
                row[z] = [*ratio(a, b), z_paired(a, b)]
            rows.append(row)
    rows.sort(key=lambda r: r["pe"])
    for r in rows:
        L(f"    Pe {r['pe']:.4f} (v {r['v']:g}, w {r['w']:g}): front / uniform near {r['near'][0]:.2f}({r['near'][1]:.2f}), mid {r['mid'][0]:.2f}({r['mid'][1]:.2f})")
    RESULTS["pe"] = rows
    rho = float(stats.spearmanr([r["pe"] for r in rows], [r["near"][0] for r in rows]).statistic)
    L.criterion("3.1", f"the ratio front / uniform just behind the front falls with Pe (rank correlation {rho:+.2f} over {len(rows)} conditions, at most -0.8)", rho <= -0.8)
    z = []
    for v in P.RAMP_SPEEDS:
        a, b = zone_values(get("front", v, w=0.0), MID), zone_values(get("quench", v), MID)
        z.append(z_paired(a, b))
        L(f"    instant front (w = 0) at v = {v:g}: mid {pm(a)}, quench at equal time {pm(b)}, z = {z[-1]:+.1f}")
    RESULTS["step_front_z"] = z
    L("  Charges: mismatches between the strip and 36 edge lengths from it when the front has just passed that line")
    L("  (controls: at time 18.5 / v), and of these the unpaired ones, whose partner on the same ribbon lies outside")
    table = RESULTS["charges"] = {}
    for cold in P.COLD:
        for v in P.SPEEDS:
            row = {}
            for kind in ("front", "uniform"):
                runs = get(kind, v, cold=cold)
                n = np.array([r["charges"]["count"] for r in runs], dtype=float)
                q = np.array([r["charges"]["unpaired"] for r in runs], dtype=float)
                row[kind] = {"count": n.tolist(), "unpaired": q.tolist()}
            table[f"{cold:g}/{v:g}"] = row
            L(f"    cold {cold:g} v {v:<6g}: " + "; ".join(
                f"{kind} {pm(np.sum(row[kind]['count'], axis=1), 1)}, unpaired {pm(np.sum(row[kind]['unpaired'], axis=1), 1)}, by family "
                + "/".join(f"{x:.1f}" for x in np.mean(row[kind]['count'], axis=0)) for kind in ("front", "uniform")))


# ---------------------------------------------------------------- part 4
def part4(L):
    L("\nPART 4. The long-range order that is left (ramp 10, 9,349 tiles)")
    out = RESULTS["order"] = {}
    ROWS = (6, 9)                 # 34 to 49 edge lengths from the seed line
    L("  mean square drift of the rows 34 to 49 edge lengths from the seed line; waves as 1/K after settling: "
      "along the front line (1,0), across it (0,1) (0,2) (0,3)")
    for cold in P.COLD:
        for v in P.SPEEDS:
            for kind in ("front", "uniform"):
                runs = get(kind, v, cold=cold)
                d = [drift2(r, ROWS) for r in runs]
                w = {k: [wave(r, "w55", k) for r in runs] for k in (0, 1, 3, 4, 5)}
                profile = [mean_err([drift2(r, (k, k + 1)) for r in runs]) for k in range(C.cell("w55").rows)]
                out[f"{cold:g}/{v:g}/{kind}"] = {"drift": d, "waves": w, "profile": profile,
                                                 "settled": [r["settled"]["E"] for r in runs]}
                L(f"    cold {cold:g} v {v:<6g} {kind:8s} drift {pm(d, 3)}  (1,0) {pm(w[0], 3)}  (0,1) {pm(w[3], 3)} (0,2) {pm(w[4], 3)} (0,3) {pm(w[5], 3)}  settled energy {pm([r['settled']['E'] for r in runs], 1)}")
    L("  the finished cell at equal total time, whole cell, mismatches per 1,000 tiles: held 1,000 sweeps at the cold side, then settled")
    lowest = []
    for cold in P.COLD:
        for v in P.SPEEDS:
            text = []
            for when in ("held", "settled"):
                a, b = ([1000 * r[when]["E"] / C.cell("w55").n for r in get(kind, v, cold=cold)] for kind in ("front", "uniform"))
                z = z_paired(a, b)
                lowest.append((z, cold, v, when))
                r, e = ratio(a, b)
                hidden = max(0.0, 1 - (r - stats.t.ppf(0.95, len(a) - 1) * e))      # one-sided 95%
                wide = max(0.0, 1 - (r - LIMIT * e))                                # three standard errors
                out[f"{cold:g}/{v:g}/{when}"] = {"front": a, "uniform": b, "z": z, "ratio": [r, e], "not_excluded": hidden, "not_excluded_3": wide}
                text.append(f"{when} front {pm(a)} uniform {pm(b)} z {z:+.1f}, ratio {r:.2f}({e:.2f}), front not better by more than {100 * hidden:.0f}% (95%) or {100 * wide:.0f}% (three errors)")
            L(f"    cold {cold:g} v {v:<6g} " + "; ".join(text))
    for i, cold in enumerate(P.COLD):
        z = z_free(out[f"{cold:g}/1/front"]["drift"], out[f"{cold:g}/0.003/front"]["drift"])
        L.criterion(f"4.1{'ab'[i]}", f"cold {cold:g}: the tiling drifts less from the seed behind the front of v = 0.003 than behind v = 1 (z {z:+.1f})", z >= LIMIT)
    low = min(lowest)
    L.criterion("4.2", f"no suppression: in none of {len(lowest)} comparisons does the finished cell of the front hold fewer mismatches than that of its uniform "
                f"cooling (lowest z {low[0]:+.1f} at cold {low[1]:g}, v = {low[2]:g}, {low[3]})", low[0] > -LIMIT)
    bounds = [out[f"{c:g}/{v:g}/{w}"]["not_excluded_3"] for _, c, v, w in lowest]
    fast = [out[f"{c:g}/{v:g}/{w}"]["not_excluded_3"] for _, c, v, w in lowest if v >= 0.3]
    L(f"  strength of 4.2: at three standard errors the data exclude an advantage of the front above {100 * max(bounds):.0f}% in all comparisons, above {100 * max(fast):.0f}% for v = 0.3 and faster")
    z = z_paired(out["6/0.003/front"]["settled"], out["4/0.003/front"]["settled"])
    L.criterion("4.3", f"at v = 0.003 the cold side at beta 4 leaves fewer mismatches after settling than at beta 6 (z {z:+.1f})", z >= LIMIT)


# ---------------------------------------------------------------- part 5
def part5(L):
    L("\nPART 5. Which cold temperature leaves the best tiling (ramp 10, 9,349 tiles)")
    out = RESULTS["cold"] = {}
    colds = sorted(set(P.COLD_SCAN) | set(P.COLD))
    for v in P.COLD_SPEEDS:
        for kind in ("front", "uniform"):
            for cold in colds:
                runs = get(kind, v, cold=cold)
                e, d = [r["settled"]["E"] for r in runs], [drift2(r, (6, 9), "settled") for r in runs]
                out[f"{v:g}/{kind}/{cold:g}"] = {"settled": e, "drift": d}
                L(f"    v {v:<5g} {kind:8s} cold {cold:<4g}: energy after settling {pm(e, 1)}, drift {pm(d, 3)}")
    mid = lambda key: np.mean([out[f"0.01/front/{c:g}"][key] for c in (3.0, 3.5, 4.0)], axis=0)  # noqa: E731
    for tag, key, text in (("a", "settled", "mismatches"), ("b", "drift", "drift")):
        z = z_paired(out["0.01/front/6"][key], mid(key))
        L.criterion(f"5.1{tag}", f"front of v = 0.01: a cold side at beta 3 to 4 (mean of three) leaves less {text} after settling than beta 6 (z {z:+.1f})", z >= LIMIT)


# ---------------------------------------------------------------- part 6
def part6(L):
    L("\nPART 6. Steady state, and cells of other breadths (cold 6, ramp 10)")
    out = RESULTS["breadth"] = {}
    worst, count = 0.0, 0
    for v in P.RAMP_SPEEDS:
        for cell in ("w34", "w55", "w89", "w145"):
            runs = get("front", v, cell=cell)
            c = C.cell(cell)
            row = {"breadth": c.breadth, "n": c.n}
            for z, zone in (("near", NEAR), ("mid", MID)):
                early = [density(r, cell, zone, (38, 53)) for r in runs]
                late = [density(r, cell, zone, (53, 68)) for r in runs]
                row[z] = zone_values(runs, zone, cell)
                row[z + "_z"] = z_paired(late, early)
                row[z + "_change"] = ratio(late, early)
                if v == 0.1:
                    change, error = row[z + "_change"]
                    worst, count = max(worst, abs(change - 1) - LIMIT * error), count + 1
            row["uniform"] = {z: zone_values(get("uniform", v, cell=cell), ZONES[z], cell) for z in ("near", "mid")}
            row["wave"] = [wave(r, cell, 0, "end") for r in runs]
            row["wave_uniform"] = [wave(r, cell, 0, "end") for r in get("uniform", v, cell=cell)]
            out[f"{v:g}/{cell}"] = row
            L(f"    v {v:<5g} breadth {c.breadth:6.1f}: near {pm(row['near'])}, mid {pm(row['mid'])}; later / earlier travel {row['near_change'][0]:.2f}({row['near_change'][1]:.2f}), {row['mid_change'][0]:.2f}({row['mid_change'][1]:.2f}); "
              f"longest wave along the line, 1/K {pm(row['wave'], 3)} (uniform {pm(row['wave_uniform'], 3)})")
    L.criterion("6.1", f"steady state at v = 0.1: later and earlier part of the way agree within 15% beyond three standard errors "
                f"({count} comparisons, largest change beyond the errors {100 * worst:.0f}%)", worst <= 0.15)
    worst = 0.0
    for z in ("near", "mid"):
        values = {cell: mean_err(out[f"0.1/{cell}"][z]) for cell in ("w34", "w55", "w89", "w145")}
        for cell in P.OTHER_CELLS:
            (a, ea), (b, eb) = values[cell], values["w55"]
            worst = max(worst, abs(a / b - 1) - LIMIT * a / b * math.hypot(ea / a, eb / b))
    L.criterion("6.2", f"at v = 0.1 breadths of 34 to 145 agree with 55 within 10% beyond three standard errors (largest difference beyond the errors {100 * worst:.0f}%)", worst <= 0.10)
    top = max((mean_err(out[f"{v:g}/{cell}"]["wave"]) for v in P.RAMP_SPEEDS for cell in ("w34", "w55", "w89", "w145")), key=lambda x: x[0])
    L.criterion("6.3", f"no growth instability: the longest wave along the line never exceeds that of the hot tiling, 1/K = 1.31 (largest {top[0]:.3f}({top[1]:.3f}))", top[0] - LIMIT * top[1] <= 1.31)


# ---------------------------------------------------------------- part 7
def part7(L):
    L("\nPART 7. The heat-bath rule, and one still slower front")
    out = RESULTS["heat_bath"] = {}
    for v in P.RAMP_SPEEDS:
        f, u = get("front", v, rule="heat_bath"), get("uniform", v, rule="heat_bath")
        row = {z: [zone_values(f, ZONES[z]), zone_values(u, ZONES[z])] for z in ("near", "mid")}
        out[f"{v:g}"] = row
        L(f"    v {v:<5g}: near front {pm(row['near'][0])} uniform {pm(row['near'][1])} (z {z_paired(*row['near']):+.1f}); mid front {pm(row['mid'][0])} uniform {pm(row['mid'][1])} (z {z_paired(*row['mid']):+.1f})")
    z = z_paired(*out["0.01"]["near"])
    L.criterion("7.1", f"heat bath, v = 0.01: more mismatches just behind the front than in its matched uniform cooling (z {z:+.1f})", z >= LIMIT)
    out = RESULTS["slowest"] = {}
    for cold in P.COLD:
        runs = get("front", P.SLOWEST, cold=cold)
        out[f"{cold:g}"] = row = {**{z: zone_values(runs, zone) for z, zone in ZONES.items()},
                                  "drift": [drift2(r, (6, 9)) for r in runs], "settled": [r["settled"]["E"] for r in runs]}
        L(f"    v {P.SLOWEST:g}, cold {cold:g}: near {pm(row['near'])}, mid {pm(row['mid'])}, far {pm(row['far'])}, drift {pm(row['drift'], 3)}, energy after settling {pm(row['settled'], 1)}")


# ---------------------------------------------------------------- part 8
def part8(L):
    L("\nPART 8. Mismatches that the frozen drift of the ribbons makes unavoidable (research note, Section 6)")
    L("  region between the strip and 36 edge lengths from it when the front has just passed that line (controls: at")
    L("  time 18.5 / v); every ribbon cut where it leaves the region; means per run")
    out = RESULTS["pieces"] = {}
    for cold in P.COLD:
        for v in P.SPEEDS:
            for kind in ("front", "uniform"):
                rows = [r["charges"] for r in get(kind, v, cold=cold) if "pieces" in r["charges"]]
                if len(rows) < 2:
                    continue
                row = {"count": [sum(q["count"]) for q in rows], "unpaired": [sum(q["unpaired"]) for q in rows],
                       "forced": [q["pieces"]["forced"] for q in rows],
                       "x2": [q["pieces"]["x2"] / q["pieces"]["n"] for q in rows],
                       "net2": [q["pieces"]["net2"] / q["pieces"]["n"] for q in rows]}
                out[f"{cold:g}/{v:g}/{kind}"] = row
                L(f"    cold {cold:g} v {v:<6g} {kind:8s} mismatches {pm(row['count'], 1)}, unpaired {pm(row['unpaired'], 1)}, forced by the drift at least {pm(row['forced'], 1)}; "
                  f"per piece: drift squared {pm(row['x2'], 3)}, net side squared {pm(row['net2'], 3)}")
    worst = [r["charges"]["pieces"]["worst"] for runs in RUNS.values() for r in runs if "pieces" in r.get("charges", {})]
    L.criterion("8.1", f"on every cut piece of every ribbon |net side + 2 x drift / sqrt 5| is at most 1 ({len(worst)} runs, largest {max(worst, default=math.nan):.6f})",
                bool(worst) and max(worst) <= 1 + 1e-9)


# ---------------------------------------------------------------- the criteria that were changed before production
def first_version(L):
    """The criteria as they stood before the first dry run (docs/m8/logs/exit_test_dry1.log) wherever the
    protocol changed or dropped one, read on the production runs. They decide nothing; they are here
    so that a reader can see what the changes of the protocol did."""
    L("\nFIRST VERSION of the criteria that were changed or dropped after the first dry run, before production (they decide nothing)")
    out = RESULTS["first_version"] = {}

    def line(number, text, holds):
        out[number] = bool(holds)
        L(f"  [first version {number}] {text}: {'holds' if holds else 'does not hold'}")
    for i, cold in enumerate(P.COLD):
        z = {(v, zone): z_paired(zone_values(get("front", v, cold=cold), ZONES[zone]), zone_values(get("uniform", v, cold=cold), ZONES[zone]))
             for v in (0.03, 0.01) for zone in ("near", "mid")}
        line(f"2.3{'ab'[i]}", f"cold {cold:g}: at v = 0.03 and 0.01 the front leaves more than its matched uniform cooling, near and mid (z near {z[0.03, 'near']:+.1f}, {z[0.01, 'near']:+.1f}; mid {z[0.03, 'mid']:+.1f}, {z[0.01, 'mid']:+.1f})",
             min(z.values()) >= LIMIT)
        off = max(abs(ratio(zone_values(get("front", 1, cold=cold), ZONES[zone]), zone_values(get("uniform", 1, cold=cold), ZONES[zone]))[0] - 1) for zone in ZONES)
        line(f"2.4{'ab'[i]}", f"cold {cold:g}: at v = 1 front and matched uniform cooling differ by at most 10% (largest {100 * off:.1f}%)", off <= 0.10)
    a, b = ([drift2(r, (6, 9)) for r in get("front", 0.003, cold=cold)] for cold in P.COLD)
    line("4.2", f"at v = 0.003 the cold side at beta 4 follows the seed better than at beta 6 (z {z_paired(a, b):+.1f})", z_paired(a, b) >= LIMIT)
    a, b = ([wave(r, "w55", 0) for r in get(kind, 0.1)] for kind in ("uniform", "front"))
    line("4.3", f"cold 6, v = 0.1: the longest wave along the front line is smaller behind the front than after uniform cooling (z {z_paired(a, b):+.1f})", z_paired(a, b) >= LIMIT)
    zs, over = [], []
    for v in P.RAMP_SPEEDS:
        for zone in ("near", "mid"):
            for cell in ("w34", "w55", "w89", "w145"):
                runs = get("front", v, cell=cell)
                zs.append((z_paired(*([density(r, cell, ZONES[zone], w) for r in runs] for w in ((53, 68), (38, 53)))), v, zone, cell))
            (b, eb) = mean_err(zone_values(get("front", v), ZONES[zone]))
            for cell in P.OTHER_CELLS:
                (a, ea) = mean_err(zone_values(get("front", v, cell=cell), ZONES[zone], cell))
                over.append(((abs(a - b) - 0.10 * b) / math.hypot(ea, eb), v, zone, cell))
    top = max(zs, key=lambda x: abs(x[0]))
    line("6.1", f"the density behind the front is the same in the later and the earlier part of its way, both speeds ({len(zs)} comparisons, largest |z| {abs(top[0]):.1f} at v = {top[1]:g}, {top[2]}, {top[3]}; limit 3.5)", abs(top[0]) <= 3.5)
    top = max(over)
    line("6.2", f"breadths 34 to 145 differ from 55 by at most 10% beyond three standard errors, both speeds (largest excess over 10%, in errors: {top[0]:.1f} at v = {top[1]:g}, {top[2]}, {top[3]})", top[0] <= LIMIT)
    z = {zone: z_paired(zone_values(get("front", 0.01, rule="heat_bath"), ZONES[zone]), zone_values(get("uniform", 0.01, rule="heat_bath"), ZONES[zone])) for zone in ("near", "mid")}
    line("7.1", f"heat bath, v = 0.01: the front leaves more than its matched uniform cooling, near and mid (z {z['near']:+.1f}, {z['mid']:+.1f})", min(z.values()) >= LIMIT)


def main(argv):
    if "--dry" in argv:
        P.DRY = True
        C.STORE_PREFIX = "dry_"
    L = Log()
    load()
    for part in (part1, part2, part3, part4, part5, part6, part7, part8, first_version):
        part(L)
    good = sum(p for _, p in L.criteria)
    L(f"\nCRITERIA: {good} of {len(L.criteria)} passed" + ("" if good == len(L.criteria) else "; failed: " + ", ".join(n for n, p in L.criteria if not p)))
    C.LOGS.mkdir(parents=True, exist_ok=True)
    stem = "exit_test_dry" if P.DRY else "exit_test"
    (C.LOGS / f"{stem}.log").write_text("\n".join(L.lines) + "\n")
    (C.LOGS / ("results_dry.json" if P.DRY else "results.json")).write_text(json.dumps(RESULTS, indent=0))


if __name__ == "__main__":
    main(sys.argv[1:])
