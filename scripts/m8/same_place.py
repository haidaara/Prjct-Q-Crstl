"""M8, after the exit test: criteria 2.3, 2.4, 3.1 and 7.1 again with the uniform control read at the place of the front.

In the exit test the control is the mean over the whole free part (7 to 68.75 edge lengths from the seed line), while a bin of
the front lies where the front has it. The References thread and the Independent review named this, and gate G52 B asks for the
same criteria in both forms. This program decides nothing: the verdicts of the exit test stay as they were read.

The controls are made again from their seeds and hot starts up to 30 / v after the cooling, with the mismatches kept by
unit bins of the distance y from the seed line (up to 55 / v for the far zone, speeds from 0.01 on). Their number in the whole free part has to equal the stored one digit for digit. The
front's bin k (k to k + 1 behind the cold end) read at Y covers Y - k - 1 to Y - k; the control is read in the same bin of y
at the same time since the cold arrived, (k + 1/2) / v, for every Y and k that the exit test uses.

4.2 compares two whole cells, so there place is the same already. Lines and limits are those of exit_test.py.

  python scripts/m8/same_place.py             about 10 minutes on 4 cores; docs/m8/logs/same_place.log, .json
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
from scripts.m8 import parts as P  # noqa: E402
from src.sampler.fast.front import uniform_ramp  # noqa: E402

READINGS = 30             # near (0 to 10) and mid (10 to 30)
WORKERS_FAR = 2
CONTROLS = [(v, P.RAMP, cold, "metropolis") for cold in P.COLD for v in P.SPEEDS] + [(v, w, 6.0, "metropolis") for w in P.OTHER_RAMPS for v in P.RAMP_SPEEDS] \
    + [(v, P.RAMP, 6.0, "heat_bath") for v in P.RAMP_SPEEDS]


def by_place(spec):
    """The beginning of common.one_run for a uniform control, readings binned by y."""
    f = C.load_hot(spec["cell"], spec["hot"], spec["seed"], spec["rule"])
    theta, edge = spec["w"] / spec["v"], C.STRIP + C.MARGIN
    profile = uniform_ramp(spec["cold"], theta)
    f.begin()
    inside, place = [], []
    for j in range(spec.get("readings", READINGS)):
        f.run_to(theta + (j + 0.5) / spec["v"], profile)
        y = f.mismatches_across()
        y = y[y > edge]
        inside.append(len(y))
        place.append(np.bincount(np.floor(y).astype(int), minlength=69).tolist())
    return {"seed": spec["seed"], "hot": spec["hot"], "inside": inside, "place": place}


def place_density(run, zone):
    """Mismatches per 1,000 tiles of a control in the bins of y and at the times that exit_test.density uses for a front."""
    c = C.cell("w55")
    unit = 2 * c.breadth * c.density / 1000.0
    out = []
    for k in range(*zone):
        ys = [int(C.STRIP) + j - k - 1 for j in range(1, c.travel + 1)
              if C.STRIP + j - (k + 1) >= C.STRIP + C.MARGIN and C.STRIP + j >= X.STEADY]
        out.append(np.mean([run["place"][k][y] for y in ys]))
    return float(np.mean(out) / unit)


def main():
    lines, out = [], {}

    def say(text=""):
        print(text, flush=True)
        lines.append(text)
    X.load()
    say("M8: the uniform control read at the place of the front (scripts/m8/same_place.py). It decides nothing.")
    specs = {s[0]["seed"].rsplit("/", 1)[0].split("/")[-1]: s for part in P.PARTS for s in P.conditions(part).values()}
    table, equal, total, equal_far, total_far = {}, 0, 0, 0, 0
    for v, w, cold, rule in CONTROLS:
        name = P.name_of("uniform", "w55", v, w, cold, rule)
        again = C.run_condition(f"same_place_{name}", specs[name], runner=by_place)
        stored, front = X.get("uniform", v, w, cold, rule=rule), X.get("front", v, w, cold, rule=rule)
        for a, b, f in zip(again, stored, front):
            if not a["hot"] == b["hot"] == f["hot"]:
                raise RuntimeError("The runs are not in the same order of hot starts.")
            equal, total = equal + (a["inside"] == b["inside"][:READINGS]), total + 1
        row = table[v, w, cold, rule] = {}
        for z in ("near", "mid"):
            fr, whole, here = X.zone_values(front, X.ZONES[z]), X.zone_values(stored, X.ZONES[z]), [place_density(r, X.ZONES[z]) for r in again]
            row[z] = {"front": X.mean_err(fr), "whole": X.mean_err(whole), "place": X.mean_err(here), "control_place_over_whole": X.ratio(here, whole),
                      "ratio_whole": X.ratio(fr, whole), "ratio_place": X.ratio(fr, here), "z_whole": X.z_paired(fr, whole), "z_place": X.z_paired(fr, here)}
        out[name] = row
    say(f"  controls made again: {equal} of {total} give the stored counts digit for digit")
    say("  mismatches per 1,000 tiles; front / uniform with its error and paired z, first as in the exit test, then at the same place")
    for z in ("near", "mid"):
        say(f"  {z}:  v       w    cold  rule         front          whole free part  same place     as committed           at the same place")
        for (v, w, cold, rule), row in table.items():
            r = row[z]
            say(f"         {v:<7g} {w:<4g} {cold:<5g} {rule:<11s}  " + "".join(f"{'{:.2f}({:.2f})'.format(*r[k]):16s}" for k in ("front", "whole", "place"))
                + "{:.2f}({:.2f}) z {:+5.1f}     ".format(*r["ratio_whole"], r["z_whole"]) + "{:.2f}({:.2f}) z {:+5.1f}".format(*r["ratio_place"], r["z_place"]))
    say("  far (30 to 55 behind the front, where the front's bins lie 7 to 38 from the seed line), ramp 10:")
    say("         v       cold  front          whole free part  same place     as committed           at the same place")
    for cold in P.COLD:
        for v in P.SPEEDS[1:]:
            name = P.name_of("uniform", "w55", v, P.RAMP, cold, "metropolis")
            again = C.run_condition(f"same_place_far_{name}", [{**q, "readings": X.FAR[1]} for q in specs[name]], workers=WORKERS_FAR, runner=by_place)
            stored, front = X.get("uniform", v, cold=cold), X.get("front", v, cold=cold)
            equal_far += sum(a["inside"] == b["inside"][:X.FAR[1]] and a["hot"] == b["hot"] for a, b in zip(again, stored))
            total_far += len(again)
            fr, whole, here = X.zone_values(front, X.FAR), X.zone_values(stored, X.FAR), [place_density(r, X.FAR) for r in again]
            out[f"far/{name}"] = {"front": X.mean_err(fr), "whole": X.mean_err(whole), "place": X.mean_err(here), "ratio_whole": X.ratio(fr, whole),
                                  "ratio_place": X.ratio(fr, here), "z_whole": X.z_paired(fr, whole), "z_place": X.z_paired(fr, here)}
            say(f"         {v:<7g} {cold:<5g} {X.pm(fr):15s}{X.pm(whole):17s}{X.pm(here):15s}" + "{:.2f}({:.2f}) z {:+5.1f}     ".format(*X.ratio(fr, whole), X.z_paired(fr, whole))
                + "{:.2f}({:.2f}) z {:+5.1f}".format(*X.ratio(fr, here), X.z_paired(fr, here)))
    say(f"    controls made again: {equal_far} of {total_far} give the stored counts digit for digit")
    say("  the criteria: as committed, and with the control at the same place")
    verdicts = {}

    def both(number, text, read, test):
        a, b = read("whole"), read("place")
        verdicts[number] = [bool(test(a)), bool(test(b))]
        word = ["PASS" if q else "FAIL" for q in verdicts[number]]
        say(f"    {number} {text}: committed {show(a)} {word[0]}; same place {show(b)} {word[1]}")

    def show(x):
        return ", ".join(f"{q:+.2f}" if isinstance(q, float) else str(q) for q in x)
    for tag, cold in zip("ab", P.COLD):
        row = lambda v: table[v, P.RAMP, cold, "metropolis"]      # noqa: E731
        both(f"2.3{tag}", f"cold {cold:g}, smallest z of the excess at v = 0.03, 0.01, 0.003, near (at least 3)",
             lambda c, row=row: (float(min(row(v)["near"][f"z_{c}"] for v in (0.03, 0.01, 0.003))),), lambda x: x[0] >= X.LIMIT)

        def fall(c, row=row):
            (a, ea), (b, eb) = row(0.003)["near"][f"ratio_{c}"], row(1.0)["near"][f"ratio_{c}"]
            return (float((a - b) / math.hypot(ea, eb)), float(max(abs(row(10.0)[z][f"ratio_{c}"][0] - 1) for z in ("near", "mid"))))
        both(f"2.4{tag}", f"cold {cold:g}, z of the fall from v = 0.003 to 1 (at least 3), largest |ratio - 1| at v = 10 (at most 0.05)", fall,
             lambda x: x[0] >= X.LIMIT and x[1] <= 0.05)
    twelve = [k for k in table if k[2] == 6.0 and k[3] == "metropolis"]
    pe = [v * w / (2 * X.WALK_D * 6.0) for v, w, _, _ in twelve]

    def rank(c, digits):
        """digits None: Pe as the exit test computed it, where rounding of the computer orders conditions of equal Pe."""
        x = pe if digits is None else [round(q, digits) for q in pe]
        return (float(stats.spearmanr(x, [table[k]["near"][f"ratio_{c}"][0] for k in twelve]).statistic),)
    both("3.1", "rank correlation of the ratio with Pe over 12 conditions, near (at most -0.8)", lambda c: rank(c, None), lambda x: x[0] <= -0.8)
    both("3.1 with equal Pe taken as equal", "(the exit test let rounding order them)", lambda c: rank(c, 9), lambda x: x[0] <= -0.8)
    both("7.1", "heat bath, v = 0.01, z of the excess, near (at least 3)", lambda c: (float(table[0.01, P.RAMP, 6.0, "heat_bath"]["near"][f"z_{c}"]),), lambda x: x[0] >= X.LIMIT)
    say("    4.2 compares two whole finished cells: the control is at the same place already, nothing changes")
    follow = json.loads((C.LOGS / "followup_pe.json").read_text())
    keys = [f"{v:g}/{w:g}" for v, w, _, _ in twelve]
    say("    the same for line F1 of the follow-up, equal Pe taken as equal: " + ", ".join(
        f"{word} {stats.spearmanr([round(follow[k]['pe'], 9) for k in keys], [follow[k][name][0] for k in keys]).statistic:+.2f}"
        for word, name in (("whole free part", "ratio"), ("same place", "ratio_same_place"))))
    changed = [n for n, (a, b) in verdicts.items() if a != b]
    say(f"  verdicts that differ between the two forms: {', '.join(changed) or 'none'}")
    out["verdicts"], out["equal"] = verdicts, [equal, total]
    (C.LOGS / "same_place.log").write_text("\n".join(lines) + "\n")
    (C.LOGS / "same_place.json").write_text(json.dumps(out, indent=0))


if __name__ == "__main__":
    main()
