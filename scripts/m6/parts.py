"""M6: every production run, part by part. Fixed before the first production run.

``conditions(part)`` returns {condition name: [spec, ...]}; a spec is the plain description
of one run that ``common.one_run`` carries out. Nothing here depends on a result.

Numbers chosen from the pilot runs (seeds "m6/pilot/..."; the pilot is described in
docs/m6/exit-test.md, Section 1): the holding temperature per size, the lengths in units of
N sweeps, the range of the odd-mode readings.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts.m6.common import S, SIZES, seeds, stages_of  # noqa: E402

PARTS = ("p1", "p2", "p3", "p4", "p5", "p6", "p7", "p8")

# holding temperature for healing, per size (pilot: the beta with the shortest median time)
HEAL_BETA = {29: 2.5, 76: 3.0, 199: 3.0, 521: 3.5, 1364: 3.5, 3571: 4.0}
QUENCH = 8            # length of a plain zero-temperature quench, in units of N sweeps
SETTLE = 2            # zero-temperature stretch that ends every schedule, in units of N sweeps
CAP = 8               # longest wait for healing at a holding temperature, in units of N sweeps
HOLD_BETAS = (2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0)
TOTALS = (1 / 16, 1 / 4, 1, 4, 16)        # length of a cooling schedule, in units of N sweeps
ODD_RANGE = {3.0: 300, 3.5: 750, 4.0: 2400}     # sweeps covered by the odd-mode readings (about three decay times)
ODD_POINTS = 24
W0 = {76: 0.83088, 199: 0.83422, 521: 0.83509, 1364: 0.83531, 3571: 0.83538}    # M5, zero_temperature.log
W0_ERROR = {76: 0.00004, 199: 0.00006, 521: 0.00006, 1364: 0.00008, 3571: 0.00008}


DRY = False     # True: a tenth of the runs, on pilot seeds (to test the analysis before production)


def runs(tiles, many=400, few=100):
    """Runs per condition: ``many`` up to 1,364 tiles, ``few`` on 3,571."""
    return few if tiles >= 3571 else many


def cooling(kind, tiles, total):
    """The three families of cooling schedules, all from T = 2 or hotter down to T = 0.25
    (beta = 4), followed by the zero-temperature stretch."""
    sweeps = int(round(total * tiles))
    if kind == "linear_beta":
        body = S.linear_beta(0.0, 4.0, 17, sweeps)                 # steps of 0.25 in beta
    elif kind == "linear_T":
        body = S.linear_temperature(2.0, 0.25, 15, sweeps)         # steps of 0.125 in T
    elif kind == "geometric_T":
        body = S.geometric_temperature(2.0, 0.25, 21, sweeps)      # factor 0.9013 per step (Kirkpatrick et al. use 0.9)
    elif kind == "peak_weighted":      # half of the time where the specific heat peaks (beta 1.5 to 2.5)
        betas = [0.25 * k for k in range(17)]
        peak = [b for b in betas if 1.5 <= b <= 2.5]
        rest = [b for b in betas if not 1.5 <= b <= 2.5]
        a, b = S.stepwise(peak, sweeps // 2), S.stepwise(rest, sweeps - sweeps // 2)
        order = sorted(a.stages + b.stages, key=lambda st: st.beta)
        body = S.Schedule("peak weighted", tuple(order))
    elif kind == "cold_weighted":      # half of the time at the three coldest steps (beta 3.5 to 4)
        betas = [0.25 * k for k in range(17)]
        a, b = S.stepwise(betas[-3:], sweeps // 2), S.stepwise(betas[:-3], sweeps - sweeps // 2)
        body = S.Schedule("cold weighted", tuple(sorted(a.stages + b.stages, key=lambda st: st.beta)))
    else:
        raise ValueError(kind)
    return body.then(S.quench(SETTLE * tiles))


def log_times(tiles, total_sweeps, points=30, first_sweeps=0.25):
    """Reading times in attempts: 0 and ``points`` values spaced by a constant factor from
    ``first_sweeps`` sweeps to the end."""
    end = total_sweeps * tiles
    first = first_sweeps * tiles
    out = {0, end}
    for k in range(points):
        out.add(int(round(first * (end / first) ** (k / (points - 1)))))
    return sorted(out)


def conditions(part):
    c = {}

    def add(name, tiles, count, **spec):
        if DRY:
            c[name] = [dict(tiles=tiles, seed=s, **spec) for s in seeds("pilot/dry", name, max(20, count // 10))]
        else:
            c[name] = [dict(tiles=tiles, seed=s, **spec) for s in seeds(part, name, count)]

    if part == "p1":      # zero-temperature quench from a hot start
        for tiles in (29,) + SIZES:
            add(f"p1_quench_{tiles}", tiles, runs(tiles, 400, 200), start="hot",
                stages=stages_of(S.quench(QUENCH * tiles)), final=("set",))
    elif part == "p2":    # decay of the odd mode on 76 tiles, from both half-turn images
        for beta, span in ODD_RANGE.items():
            readings = [int(round(span * k / ODD_POINTS)) * 76 for k in range(ODD_POINTS + 1)]
            for start in ("ideal", "turned"):
                add(f"p2_odd_{beta}_{start}", 76, 2000, start=start, stages=stages_of(S.hold(beta, span)),
                    readings=readings, what=("index", "odd", "set"), target=None)
    elif part == "p3":    # time to the lowest energy at a fixed temperature, from a hot start
        for tiles in SIZES:
            for beta in HOLD_BETAS:
                add(f"p3_hold_{tiles}_{beta}", tiles, runs(tiles, 200, 100), start="hot",
                    stages=stages_of(S.hold(beta, CAP * tiles)), stop=True)
    elif part == "p4":    # cooling schedules of different length
        for tiles in (76, 521, 1364, 3571):
            kinds = ("linear_beta",) if tiles == 3571 else ("linear_beta", "linear_T", "geometric_T")
            for kind in kinds:
                for total in TOTALS:
                    add(f"p4_{kind}_{tiles}_{total}", tiles, runs(tiles, 400 if kind == "linear_beta" else 200, 100),
                        start="hot", stages=stages_of(cooling(kind, tiles, total)))
        for tiles in (521, 1364):          # where to spend the time (Kirkpatrick et al.: at the specific-heat peak)
            for kind in ("peak_weighted", "cold_weighted"):
                add(f"p4_{kind}_{tiles}_1", tiles, 400, start="hot", stages=stages_of(cooling(kind, tiles, 1)))
    elif part == "p5":    # the temperatures of Tang and Jaric, cooling
        for tiles in SIZES:
            add(f"p5_tj2000_{tiles}", tiles, runs(tiles, 200, 100), start="hot",
                stages=stages_of(S.tang_jaric_cooling(2000)))
        for tiles, count in ((76, 100), (521, 100), (3571, 24)):
            add(f"p5_tj22000_{tiles}", tiles, count, start="hot", stages=stages_of(S.tang_jaric_cooling(22000)))
    elif part == "p6":    # damage, then healing at the holding temperature
        for tiles in SIZES:
            for beta_d in ((0.0, 1.0, 2.0) if tiles in (76, 521, 1364) else (0.0,)):
                add(f"p6_whole_{tiles}_{beta_d}", tiles, runs(tiles, 200, 100), start="ideal",
                    damage=stages_of(S.damage(beta_d, tiles)),
                    stages=stages_of(S.hold(HEAL_BETA[tiles], CAP * tiles)), stop=True)
        for tiles in (521, 1364):
            for fraction in (0.1, 0.3):
                add(f"p6_disc_{tiles}_{fraction}", tiles, 200, start="ideal", disc=fraction,
                    damage=stages_of(S.damage(0.0, tiles, beta_rest=HEAL_BETA[tiles])),
                    stages=stages_of(S.hold(HEAL_BETA[tiles], CAP * tiles)), stop=True)
    elif part == "p7":    # the second acceptance rule
        for tiles in (76, 521):
            add(f"p7_quench_{tiles}", tiles, 400, start="hot", rule="heat_bath",
                stages=stages_of(S.quench(2 * QUENCH * tiles)), final=("set",))
        for total in (1 / 4, 1, 4):
            add(f"p7_linear_beta_521_{total}", 521, 400, start="hot", rule="heat_bath",
                stages=stages_of(cooling("linear_beta", 521, total)))
        add("p7_hold_521", 521, 200, start="hot", rule="heat_bath",
            stages=stages_of(S.hold(HEAL_BETA[521], 2 * CAP * 521)), stop=True)
    elif part == "p8":    # order measures against time on 1,364 tiles
        tiles = 1364
        protocols = {"quench": S.quench(6 * tiles),
                     "hold": S.hold(HEAL_BETA[tiles], 4 * tiles).then(S.quench(SETTLE * tiles)),
                     "cool": cooling("linear_beta", tiles, 4)}
        for name, schedule in protocols.items():
            add(f"p8_{name}", tiles, 200, start="hot", stages=stages_of(schedule),
                readings=log_times(tiles, schedule.sweeps), what=("W2", "outside", "odd", "index"),
                final=("W2", "outside"))
    else:
        raise ValueError(part)
    return c


def all_conditions():
    out = {}
    for part in PARTS:
        out.update(conditions(part))
    return out
