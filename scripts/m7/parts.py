"""M7: every production run, part by part. Fixed before the first production run.

``conditions(part)`` returns {condition name: (runner, [spec, ...])}; ``runner`` is "open"
(the M7 sampler, ``common.one_run``) or "m6" (M6's own run function, for the control).
Nothing here depends on a result. Numbers chosen from pilot runs (seeds "m7/pilot/...") are
named in docs/m7/exit-test.md, Section 1.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts.m7.common import LAYOUTS, seeds  # noqa: E402

PARTS = ("p1", "p2", "p3", "p4", "p5")
DRY = False        # True: a tenth of the runs on pilot seeds, to test the analysis

HOLD_BETA = 3.5    # M6's holding temperature for 521 and 1,364 tiles
CAP = 8            # longest wait, in units of N sweeps (M6)
QUENCH = 8
SETTLE = 2         # zero-temperature stretch after a schedule, in units of N sweeps (M6)
RUNS_TABLE = 100
EQ_BETAS = (2.0, 3.0, 4.0)
EQ_LAYOUTS = ("clean", "pore_s", "pore_m", "pore_l", "pin_m", "patch", "patch_pore")
EQ_RUNS = 16
DAMAGE_LAYOUTS = ("clean", "pore_s", "pore_m", "pore_l", "pin_s", "pin_m", "pin_l", "pore_4s",
                  "pin_4s", "pore_ell", "patch", "patch_pore", "patch_pin")
HOLD_LAYOUTS = ("clean", "pore_s", "pore_m", "pore_l", "pin_s", "pin_m", "pin_l")
DAMAGE_REACH = 4.0


def size(layout):
    """N of the schedules: tiles of the cell, or of the patch (1,545)."""
    tiles, patch, _, _ = LAYOUTS[layout]
    return tiles if patch is None else 1545


def split(total, steps):
    base, extra = divmod(int(total), steps)
    return [base + (1 if k < extra else 0) for k in range(steps)]


def cooling(layout, schedule):
    """"fast": M6's linear schedule, beta 0 to 4 in 17 steps over N sweeps. "slow": beta 0 to
    8 in 33 steps over 4 N sweeps. Both end with 2 N sweeps at zero temperature."""
    n = size(layout)
    if schedule == "fast":
        betas, total = [0.25 * k for k in range(17)], n
    elif schedule == "slow":
        betas, total = [0.25 * k for k in range(33)], 4 * n
    else:
        raise ValueError(schedule)
    return [[b, s] for b, s in zip(betas, split(total, len(betas)))] + [["inf", SETTLE * n]]


def count(n):
    return max(4, n // 10) if DRY else n


def tag(part):
    return "pilot/dry/" + part if DRY else part


def conditions(part):
    c = {}
    if part == "p1":          # the clean control against M6
        from scripts.m6.parts import conditions as m6
        names = ("p1_quench_521", "p1_quench_1364")
        for name in names:
            c["m6_" + name] = ("m6", m6("p1")[name][:count(400)])
        for name in ("p3_hold_521_3.5", "p3_hold_1364_3.5"):
            c["m6_" + name] = ("m6", m6("p3")[name][:count(200)])
        c["m6_p4_linear_beta_1364_1"] = ("m6", m6("p4")["p4_linear_beta_1364_1"][:count(400)])
        for layout in ("clean_521", "clean"):
            n = size(layout)
            name = f"c_quench_{layout}"
            c[name] = ("open", [{"layout": layout, "seed": s, "stages": [["inf", QUENCH * n]]}
                                for s in seeds(tag("p1"), name, count(400))])
            name = f"c_hold_{layout}"
            c[name] = ("open", [{"layout": layout, "seed": s, "stages": [[HOLD_BETA, CAP * n]], "stop": 2}
                                for s in seeds(tag("p1"), name, count(200))])
        name = "c_cool_clean"
        c[name] = ("open", [{"layout": "clean", "seed": s, "stages": cooling("clean", "fast")}
                            for s in seeds(tag("p1"), name, count(400))])
    elif part == "p2":        # the table: cooling with every layout
        for layout in LAYOUTS:
            for schedule in ("fast", "slow"):
                name = f"cool_{schedule}_{layout}"
                c[name] = ("open", [{"layout": layout, "seed": s, "stages": cooling(layout, schedule),
                                     "final": ["window", "order"]}
                                    for s in seeds(tag("p2"), name, count(RUNS_TABLE))])
    elif part == "p3":        # equilibrium near walls
        for layout in EQ_LAYOUTS:
            for beta in EQ_BETAS:
                for start in ("hot", "ideal"):
                    path = [[0.25 * k, 100] for k in range(int(round(beta / 0.25)))] if start == "hot" else []
                    name = f"eq_{layout}_{beta}_{start}"
                    c[name] = ("open", [{"layout": layout, "seed": s, "start": start,
                                         "stages": path + [[beta, 0]],
                                         "readings": {"after": 2000, "every": 20, "count": 200}}
                                        for s in seeds(tag("p3"), name, count(EQ_RUNS))])
    elif part == "p4":        # damage round the obstacle, then anneal
        for layout in DAMAGE_LAYOUTS:
            stages = [[HOLD_BETA, 500]] + [[HOLD_BETA + 0.25 * k, 30] for k in range(1, 19)] + [["inf", 2000]]
            name = f"damage_{layout}"
            c[name] = ("open", [{"layout": layout, "seed": s, "start": "ideal",
                                 "damage": {"reach": DAMAGE_REACH, "sweeps": 200, "rest": "inf"},
                                 "stages": stages, "final": ["window"]}
                                for s in seeds(tag("p4"), name, count(RUNS_TABLE))])
    elif part == "p5":        # holding at one temperature from a hot start: first passages
        for layout in HOLD_LAYOUTS:
            name = f"hold_{layout}"
            c[name] = ("open", [{"layout": layout, "seed": s, "stages": [[HOLD_BETA, CAP * size(layout)]],
                                 "ladder": True}
                                for s in seeds(tag("p5"), name, count(RUNS_TABLE))])
    else:
        raise ValueError(part)
    return c


def all_conditions():
    out = {}
    for part in PARTS:
        out.update(conditions(part))
    return out
