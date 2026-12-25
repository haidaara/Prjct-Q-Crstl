"""How small a difference could each "equal" line of the M5 addendum, M6 and M7 have seen?

A line that says "these two agree" passes when the difference it measures is below a limit. That
says little unless one knows how large a true difference would have made it fail. For every such
line this script prints, beside the verdict of the first run, two sizes of a true difference:

  half   the line fails in one run out of two (for a limit on |difference| this is the limit);
  80%    the line fails in four runs out of five. This is called the smallest visible difference.

No limit is changed and no verdict is judged again: the exit tests are not touched. Verdicts are
read from the committed logs, the errors from the committed logs and results.json. Three kinds of
line need the single runs (times to heal in M6 6.2, M7 1.3 and 6.1; the odd quantities of M6 8.2).
These are made again from their recorded seeds, checked against the committed numbers, and what is
used of them is kept in docs/m6/logs/visible_difference.json and docs/m7/logs/visible_difference.json.

  python scripts/visible_difference.py             writes docs/m{5,6,7}/logs/visible_difference.log
  python scripts/visible_difference.py --again     makes the single runs again first (about 15 minutes)

Lines that ask for something else than equality ("does not rise", "at least") are not listed.
"""
import json
import math
import re
import sys
from pathlib import Path

import numpy as np
from scipy import stats
from scipy.optimize import brentq

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

POWER = 0.8
LOGS = {m: ROOT / "docs" / m / "logs" for m in ("m5", "m6", "m7")}


# ------------------------------------------------------------------ how often a line fails
def seen_normal(limit, sigma, power=POWER):
    """True difference at which |measured difference| > limit with this probability, when the
    measured one scatters by sigma round the true one."""
    fails = lambda d: stats.norm.sf((limit - d) / sigma) + stats.norm.cdf((-limit - d) / sigma)  # noqa: E731
    return brentq(lambda d: fails(d) - power, 0.0, limit + 10 * sigma)


def seen_share(rejects, n, power=POWER, start=0.5):
    """(below, above): the shares nearest to ``start`` at which a count out of n is rejected with
    this probability; None where no share on that side is. ``rejects`` is an array over 0..n."""
    k = np.arange(n + 1)
    p = lambda q: float(stats.binom.pmf(k, n, q)[rejects].sum())  # noqa: E731
    out = []
    for grid in (np.arange(start, -1e-9, -0.0005), np.arange(start, 1 + 1e-9, 0.0005)):
        out.append(next((round(float(max(q, 0.0)), 4) for q in grid if p(max(q, 0.0)) >= power), None))
    return tuple(out)


def seen_two_shares(share, n_old, n_new, limit, power=POWER):
    """(below, above): true share of the second sampler at which |z| of the pooled two-share test
    reaches the limit with this probability, when the first sampler has this true share."""
    a, b = np.arange(n_old + 1)[:, None], np.arange(n_new + 1)[None, :]
    pool = (a + b) / (n_old + n_new)
    var = pool * (1 - pool) * (1 / n_old + 1 / n_new)
    with np.errstate(divide="ignore", invalid="ignore"):
        z = np.where(var > 0, (b / n_new - a / n_old) / np.sqrt(var), 0.0)
    weight = (stats.binom.pmf(a[:, 0], n_old, share)[:, None] * (np.abs(z) >= limit)).sum(0)
    p = lambda q: float((weight * stats.binom.pmf(b[0], n_new, q)).sum())  # noqa: E731
    out = []
    for grid in (np.arange(share, -1e-9, -0.0005), np.arange(share, 1 + 1e-9, 0.0005)):
        out.append(next((round(float(max(q, 0.0)), 4) for q in grid if p(max(q, 0.0)) >= power), None))
    return tuple(out)


def seen_ratio(a, b, p_limit, power=POWER, draws=400, seed=1):
    """Ratio of all times (second sample over first) at which the rank test gives p <= p_limit
    with this probability. Both samples are drawn from all measured times together, and one of
    them is multiplied by the ratio. The power is read at ratios 2% apart."""
    pool = np.concatenate([a, b])
    rng = np.random.default_rng(seed)
    x = rng.choice(pool, (draws, len(a)))
    y = rng.choice(pool, (draws, len(b)))
    ratio = 1.0
    while True:
        ratio *= 1.02
        p = stats.mannwhitneyu(x, y * ratio, axis=1, alternative="two-sided").pvalue
        if (p <= p_limit).mean() >= power:
            return ratio


# ------------------------------------------------------------------ output
class Report:
    def __init__(self, title):
        self.lines = []
        self(title)
        self('Beside each "equal" line of the first run: the smallest visible difference. "half": a true')
        self('difference of this size fails the line in one run out of two; "80%": in four runs out of five.')

    def __call__(self, text=""):
        print(text, flush=True)
        self.lines.append(text)

    def row(self, name, verdict, measured, half, most, note=""):
        self(f"\n  [{verdict}] {name}")
        self(f"        measured: {measured}")
        self(f"        smallest visible difference: 80%: {most}; half: {half}")
        if note:
            self(f"        {note}")

    def save(self, path):
        path.write_text("\n".join(self.lines) + "\n", encoding="utf-8")


def verdict_m5m6(log, start, contains=""):
    hits = [x for x in log.splitlines() if re.match(r"\s*\[(PASS|FAIL)\] " + re.escape(start), x) and contains in x]
    if len(hits) != 1:
        raise ValueError(f"{len(hits)} lines begin with {start!r}")
    return re.search(r"\[(PASS|FAIL)\]", hits[0])[1], hits[0].split(" :: ")[-1].strip()


def verdict_m7(log, number, contains=""):
    hits = [x for x in log.splitlines() if f"[criterion {number}]" in x and contains in x]
    if len(hits) != 1:
        raise ValueError(f"{len(hits)} lines of criterion {number} contain {contains!r}")
    return hits[0].rsplit(": ", 1)[1].strip(), hits[0]


# ------------------------------------------------------------------ the single runs, made again
def times(results):
    """Sweeps to energy 2; a run that never got there stands at the length of its wait."""
    return [(r["first_passage"] if r["first_passage"] is not None else r["attempts"]) / r["n"] for r in results]


def m6_runs():
    """The single runs behind 6.2 and 8.2, from their recorded seeds."""
    from scripts.m6 import common as C
    from scripts.m6 import parts as P
    hold, damage, slow = P.conditions("p3"), P.conditions("p6"), P.conditions("p8")
    out = {"times": {}, "odd": {}}
    for n in C.SIZES:
        a, b = f"p6_whole_{n}_0.0", f"p3_hold_{n}_{P.HEAL_BETA[n]}"
        out["times"][str(n)] = {"after damage": times(C.run_condition(a, damage[a])),
                                "from a hot start": times(C.run_condition(b, hold[b]))}
    series = {"odd (1,0)": lambda o: o["odd"][0], "odd (0,1)": lambda o: o["odd"][1], "index - 2.5": lambda o: o["index"] - 2.5}
    for name, specs in slow.items():
        results = C.run_condition(name, specs)
        entry = {"sweeps": [t / 1364 for t in specs[0]["readings"]]}
        for key, get in series.items():
            x = np.array([[get(o) for o in r["observed"]] for r in results], dtype=float)
            entry[key] = {"mean": x.mean(0).tolist(), "error": (x.std(0, ddof=1) / math.sqrt(len(x))).tolist()}
        out["odd"][name[3:]] = entry
    (LOGS["m6"] / "visible_difference.json").write_text(json.dumps(out), encoding="utf-8")


def m7_runs():
    """The single runs behind 1.3 and 6.1, from their recorded seeds."""
    from scripts.m7 import common as C
    from scripts.m7 import parts as P
    first, clean = P.conditions("p1"), P.conditions("p5")["hold_clean"][1]
    out = {}
    for tiles, layout in ((521, "clean_521"), (1364, "clean")):
        a, b = f"m6_p3_hold_{tiles}_3.5", f"c_hold_{layout}"
        out[str(tiles)] = {"M6's sampler": times(C.run_condition(a, first[a][1], runner=C.run_m6)),
                           "M7's sampler": times(C.run_condition(b, first[b][1]))}
    ladder = []
    for r in C.run_condition("hold_clean", clean):
        hit = 0 if r["hot_energy"] <= 2 else r["passage"].get("2")
        ladder.append((hit if hit is not None else r["attempts"]) / r["n"])
    out["part 6"] = ladder
    (LOGS["m7"] / "visible_difference.json").write_text(json.dumps(out), encoding="utf-8")


# ------------------------------------------------------------------ M5 addendum
def m5():
    log = (LOGS["m5"] / "addendum_9349.log").read_text()
    R = Report("M5 addendum (9,349 tiles). Log read: docs/m5/logs/addendum_9349.log")
    number = r"([-+]?[\d.]+)\(([\d.]+)\)"
    for beta, block in zip(("2.5", "3.0", "3.5"), re.split(r"\n  beta [\d.]+: readings", log)[1:]):
        e, w = re.search(r" e = " + number, block), re.search(r"W2 = " + number, block)
        thermal = float(re.search(r"9349: ([\d.]+)", block)[1])
        ok, detail = verdict_m5m6(log, f"beta {beta}: chains from the lowest energy")
        half, most = [], []
        for name, value, error in (("energy", float(e[1]), float(e[2])), ("width", thermal, float(w[2]))):
            sigma = 2 * error                         # two groups of four chains, against the mean of all eight
            for out, d in ((half, seen_normal(4 * sigma, sigma, 0.5)), (most, seen_normal(4 * sigma, sigma))):
                out.append(f"{name} {d:.1g} ({100 * d / value:.1f}%)")
        R.row(f"beta {beta}: chains from the lowest energy and from a random tiling agree", ok, "z = " + detail,
              ", ".join(half), ", ".join(most),
              "share of the energy, and of the width above its zero-temperature value. The error of a group is taken as sqrt(2) "
              "times the error of all eight chains, which the log gives to one or two digits.")
        slopes = {k: re.search(k + " " + number, block) for k in ("five cells", "six cells", "local 3,571-9,349", "Fig. 22")}
        v = {k: (float(m[1]), float(m[2])) for k, m in slopes.items()}
        five, six = v["five cells"], v["six cells"]
        limit = 0.03 + 2 * math.hypot(five[1], six[1])
        sigma = math.sqrt(five[1] ** 2 - six[1] ** 2)      # the six cells contain the five
        ok, detail = verdict_m5m6(log, f"beta {beta}: six-cell slope")
        R.row(f"beta {beta}: six-cell slope equals the five-cell slope", ok, f"{detail}, limit {limit:.3f}",
              f"{limit:.3f} ({100 * limit / five[0]:.0f}%)",
              f"{seen_normal(limit, sigma):.3f} ({100 * seen_normal(limit, sigma) / five[0]:.0f}%)",
              f"Lower bounds: the errors are the formal ones of the fits, and the five-cell fit has chi-square "
              f"{re.search(r'five cells [^;]*chi2 ([0-9.]+ on [0-9]+)', block)[1]}, so the true error is larger.")
        ok, detail = verdict_m5m6(log, f"beta {beta}: local slope")
        limit = float(detail.split(" of ")[1])
        published = v["Fig. 22"][0]
        most = seen_normal(limit, limit / 2)
        R.row(f"beta {beta}: local slope from 3,571 to 9,349 tiles equals Fig. 22", ok, detail,
              f"{limit:.2f} ({100 * limit / published:.0f}%)",
              f"{most:.2f} ({100 * most / published:.0f}%)",
              f"Shares of the published {published:.2f}. Nearly all of the limit is the error bar of the published figure, not ours.")
    return R


# ------------------------------------------------------------------ M6
def percent(x):
    return "none" if x is None else f"{100 * x:.1f}%"


def m6():
    log = (LOGS["m6"] / "exit_test.log").read_text()
    res = json.loads((LOGS["m6"] / "results.json").read_text())
    raw = json.loads((LOGS["m6"] / "visible_difference.json").read_text())
    R = Report("M6. Log read: docs/m6/logs/exit_test.log")

    ok, detail = verdict_m5m6(log, "1.1")
    n = res["p1"]["29"]["runs"]
    any_stuck = np.arange(n + 1) > 0
    R.row("1.1 every quench on 29 tiles heals, as the listing says", ok, detail,
          f"a stuck share of {100 * (1 - 0.5 ** (1 / n)):.2f}%", f"a stuck share of {percent(seen_share(any_stuck, n, start=0.0)[1])}")

    p76 = res["p1"]["76"]["stuck"] / res["p1"]["76"]["runs"]
    rejects = np.array([stats.binomtest(k, 20, p76).pvalue <= 0.01 for k in range(21)])
    ok, detail = verdict_m5m6(log, "1.2")
    low, high = seen_share(rejects, 20, start=p76)
    low5, high5 = seen_share(rejects, 20, 0.5, start=p76)
    R.row("1.2 the stuck share on 76 tiles agrees with M5's 3 of 20", ok, detail,
          f"a true share of {percent(high5)} or more in M5's runs; below: {percent(low5)}",
          f"a true share of {percent(high)} or more in M5's runs; below: {percent(low)}",
          f"With 20 runs the line fails only from {int(np.argmax(rejects & (np.arange(21) > 20 * p76)))} stuck runs on. No smaller share, "
          "not even zero, could have failed it.")
    for tiles in ("76", "199", "521"):
        sets = res["p1"][tiles]["sets"]
        n = sets["A"] + sets["B"]
        rejects = np.array([stats.binomtest(k, n, 0.5).pvalue <= 0.001 for k in range(n + 1)])
        ok, detail = verdict_m5m6(log, f"1.5 {tiles} tiles")
        half, most = seen_share(rejects, n, 0.5), seen_share(rejects, n)
        R.row(f"1.5 {tiles} tiles: healed quenches end in the two sets equally often", ok, detail,
              f"a split of {percent(half[1])} to {percent(half[0])}", f"a split of {percent(most[1])} to {percent(most[0])}")

    keys = ("set", "odd (1,0)", "odd (0,1)")
    ok, detail = verdict_m5m6(log, "2.1")
    half, most = [], []
    for beta in ("3.0", "3.5", "4.0"):
        row = res["p2"][beta]
        sigma = max(math.hypot(row[a][1], row[b][1]) for a in keys for b in keys if a < b)
        half.append(f"beta {beta}: {3 * sigma:.0f} sweeps ({300 * sigma / row['set'][0]:.0f}%)")
        d = seen_normal(3 * sigma, sigma)
        most.append(f"beta {beta}: {d:.0f} ({100 * d / row['set'][0]:.0f}%)")
    R.row("2.1 the set indicator and the two torus quantities give the same decay time", ok, detail, "; ".join(half), "; ".join(most),
          "For the pair with the largest error. The three share their runs, so they scatter less against each other than "
          "assumed here; the true 80% value lies between the two columns.")
    ok, detail = verdict_m5m6(log, "2.2")
    half, most = [], []
    for beta, ref in (("3.0", 95.0), ("3.5", 241.0), ("4.0", 744.0)):
        error = res["p2"][beta]["set"][1]
        limit = max(3 * error, 0.2 * ref)
        half.append(f"beta {beta}: {limit:.0f} sweeps ({100 * limit / ref:.0f}%)")
        d = seen_normal(limit, error)
        most.append(f"beta {beta}: {d:.0f} ({100 * d / ref:.0f}%)")
    R.row("2.2 the decay times agree with the References thread's", ok, detail, "; ".join(half), "; ".join(most),
          "The error of the References thread's own numbers is not known here and is left out.")

    ok, detail = verdict_m5m6(log, "6.2")
    half, most, ps = [], [], []
    for tiles, pair in raw["times"].items():
        a, b = (np.array(pair[k]) for k in ("after damage", "from a hot start"))
        ps.append(stats.mannwhitneyu(a, b, alternative="two-sided").pvalue)
        half.append(f"{tiles}: {seen_ratio(a, b, 0.001, 0.5):.2f}")
        most.append(f"{tiles}: {seen_ratio(a, b, 0.001):.2f}")
    R.row("6.2 healing after full damage takes as long as healing from a hot start (rank test on each size)", ok, detail,
          "all times longer by the factor " + ", ".join(half) + " (tiles: factor)", "all times longer by the factor " + ", ".join(most),
          f"Runs made again from their seeds: smallest p = {min(ps):.3f}, as in the log.")
    if f"{min(ps):.3f}" not in detail:
        raise ValueError(f"6.2: the runs made again give p = {min(ps):.3f}, the log says {detail}")

    ok, detail = verdict_m5m6(log, "8.1")
    width, error = res["p8"]["p8_hold"]["final_width"]
    sigma = math.hypot(error, 0.00008)
    start = res["p8"]["p8_hold"]["W"][0]
    d = seen_normal(3 * sigma, sigma)
    R.row("8.1 'hold': the final width of healed runs is the zero-temperature average", ok, detail,
          f"{3 * sigma:.5f} ({100 * 3 * sigma / start:.3f}%)", f"{d:.5f} ({100 * d / start:.3f}%)",
          f"In brackets: share of the width a hot start has above the zero-temperature value, {start:.2f}.")
    for name, entry in raw["odd"].items():
        ok, detail = verdict_m5m6(log, f"8.2 '{name}'")
        largest, half, most = 0.0, [], []
        for key in ("odd (1,0)", "odd (0,1)", "index - 2.5"):
            m, s = np.array(entry[key]["mean"]), np.array(entry[key]["error"])
            good = s > 0
            largest = max(largest, float(np.abs(m[good] / s[good]).max()))
            half.append(f"{key} {4 * s.min():.2g} to {4 * s.max():.2g}")
            most.append(f"{key} {seen_normal(4 * s.min(), s.min()):.2g} to {seen_normal(4 * s.max(), s.max()):.2g}")
        if f"{largest:.1f}" not in detail:
            raise ValueError(f"8.2 {name}: the runs made again give {largest:.1f}, the log says {detail}")
        R.row(f"8.2 '{name}': the odd quantities average to zero at every reading", ok, detail, "; ".join(half), "; ".join(most),
              f"A mean that differs from zero at one reading (smallest to largest over its {len(entry['sweeps'])} readings). For comparison: "
              f"the ideal cell has odd (1,0) = +0.97. Runs made again: largest {largest:.1f}, as in the log.")
    return R


# ------------------------------------------------------------------ M7
def m7():
    log = (LOGS["m7"] / "exit_test.log").read_text()
    res = json.loads((LOGS["m7"] / "results.json").read_text())
    raw = json.loads((LOGS["m7"] / "visible_difference.json").read_text())
    R = Report("M7. Log read: docs/m7/logs/exit_test.log")
    R("\n  1.1 (three lines) compares counts of the same runs, seed by seed: one run that ends otherwise fails it.")

    def shares(number, contains, what, old, new):
        ok, _ = verdict_m7(log, number, contains)
        share = old[0] / old[1]
        half, most = seen_two_shares(share, old[1], new[1], 3.0, 0.5), seen_two_shares(share, old[1], new[1], 3.0)
        R.row(f"{number} {what}", ok, f"{old[0]}/{old[1]} against {new[0]}/{new[1]}",
              f"{percent(share)} against {percent(half[0])} or {percent(half[1])}",
              f"{percent(share)} against {percent(most[0])} or {percent(most[1])}")

    def ranks(number, contains, what, a, b):
        ok, line = verdict_m7(log, number, contains)
        a, b = np.array(a), np.array(b)
        p = stats.mannwhitneyu(a, b, alternative="two-sided").pvalue
        if f"p = {p:.3f}" not in line:
            raise ValueError(f"{number}: the runs made again give p = {p:.3f}; {line}")
        R.row(f"{number} {what}", ok, f"rank test p = {p:.3f} (runs made again from their seeds, as in the log)",
              f"all times longer by the factor {seen_ratio(a, b, 0.0027, 0.5):.2f}",
              f"all times longer by the factor {seen_ratio(a, b, 0.0027):.2f}")

    for tiles in ("521", "1364"):
        r = res["p1"][tiles]
        shares("1.2", f"on {tiles} tiles", f"{tiles} tiles: stuck share of the two samplers", r["stuck_m6"], r["stuck_m7"])
        ranks("1.3", f"on {tiles} tiles", f"{tiles} tiles: times to heal of the two samplers", *raw[tiles].values())
    shares("1.4", "", "healed share after cooling of the two samplers", res["p1"]["cool"]["healed_m6"], res["p1"]["cool"]["healed_m7"])
    shares("3.2", "", "clean row of the table against part 1 (other seeds)", res["p1"]["cool"]["healed_m7"], res["p3"]["clean"]["fast"]["at_ref"])
    for name, row in res["p4"].items():
        for beta in ("2.0", "3.0"):
            hot, ideal = row[beta]["E_hot"], row[beta]["E_ideal"]
            sigma = math.hypot(hot[1], ideal[1])
            ok, _ = verdict_m7(log, "4.1", f"{name}, beta {beta}:")
            d = seen_normal(3 * sigma, sigma)
            R.row(f"4.1 {name}, beta {beta}: hot and ideal starts give the same mean energy", ok,
                  f"{hot[0]:.2f}({hot[1]:.2f}) against {ideal[0]:.2f}({ideal[1]:.2f})",
                  f"{3 * sigma:.2f} ({300 * sigma / ideal[0]:.1f}%)", f"{d:.2f} ({100 * d / ideal[0]:.1f}%)")
    ranks("6.1", "", "clean control: time to energy 2 against part 1", raw["part 6"], raw["1364"]["M7's sampler"])
    return R


def main(argv):
    for name, runs, make in (("m5", None, m5), ("m6", m6_runs, m6), ("m7", m7_runs, m7)):
        if runs and ("--again" in argv or not (LOGS[name] / "visible_difference.json").exists()):
            runs()
        make().save(LOGS[name] / "visible_difference.log")
        print()


if __name__ == "__main__":
    main(sys.argv[1:])
