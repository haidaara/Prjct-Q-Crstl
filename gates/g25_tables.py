"""G25, the tables asked for by the gates thread after its verdict (23 December 2026).

1. gates/records/G25_systematics.md, table 1: per analysis the bias of the estimate in percent and in units
   of the quoted error, the median of the estimate, the coverage of the quoted interval, and the
   published number it feeds. Bias: gates/diagnostics/g25_bias.py (1,000 sets; the unit is the median quoted
   error). Coverage: the gate itself, the repeat with 4,000 sets where there was one.
2. Published medians and 90% times of M6 and M7 whose runs end before twice the quoted value, with the
   run length over the value. Medians taken over healed runs only (M6 parts 1 and 7) are no quantiles
   of `quantile_time` and are not listed.
3. Published means over few events (below 20 in all runs together): the exact Poisson interval beside
   the published error. An event is one step of the energy above its reference: 2 units (a pair of
   mismatches) in a cell without open edges, 1 unit where a pore or a free border allows odd energies.
   The interval takes the events as independent; several in one run are counted as several. A mean with no
   event also gets its one-sided upper limits, -ln(1 - level) events.
4. Lines of the gate that passed on 1,000 sets but fall below p 0.001 on the 4,000 sets drawn because
   another line of the same entry was repeated. Notes only: the rule judges failed lines again, no others.

  python gates/g25_tables.py
"""
import json
import math

from scipy.stats import chi2

from common import P_LINE, RECORDS, ROOT
from scripts.m6 import parts as P6
from scripts.m7 import parts as P7

FEW = 20
FEEDS = {
    "blocking": "error of every M4 and M5 mean", "tau_int": "correlation times of M4 and M5",
    "m2 K of one wave": "M2: K per wave", "m2": "M2: slope 0.2079 of W2 against ln N, K = 0.766",
    "m5 K at beta 0": "M5: K at infinite temperature", "m5 K thermal": "M5: K exp(-2 beta), thermal part",
    "m5 common slope": "M5: slope -1.40 of Fig. 17", "m5 e(inf)": "M5: e(infinite) at 14 temperatures",
    "m5 entropy 29": "M5: entropy 0.20946 of the 29-tile cell", "m5 entropy": "M5: entropy 0.3914",
    "m5 inner rings": "M5: 0.161 beyond nine edge lengths", "m5 point": "every M5 point",
    "m5 slope W0": "M5: slope x exp(2 beta) with W0, Fig. 22", "m5 slope ideal": "M5: Fig. 22 line of the exit test",
    "m5 three cells": "M5: 0.16010, three largest cells", "m5 zero strain": "M5: 0.1601 at zero strain",
    "m6 exponent": "M6: N^1.08 sweeps, N^1.61 moves", "m6 odd time": "M6: odd-mode times 102, 254, 663",
    "m6 slope of ln(odd time)": "M6: slope 1.87 of ln(odd time)", "m6 trap time": "M6: escape times from traps",
    "m7 like for like": "M7: density ratios next to pins and pores", "quantile M6": "M6 part 3: healing times",
    "quantile M7": "M7 parts 1 and 6: healing times", "quantile, runs cut": "a check of the tool, see table 2",
    "run mean, healing": "M6 part 1: mean healing sweeps", "run mean, mismatches": "M6 part 4, M7 table: mismatches left",
    "wilson": "healed and stuck shares of M6 and M7", "kaplan_meier": "healing curves of M6 and M7",
}


def load(path):
    return json.loads((ROOT / path).read_text().replace("Infinity", "1e999"))


def feeds(name):
    return FEEDS[max((k for k in FEEDS if name.startswith(k)), key=len)]


def systematics():
    bias, rows = json.loads((RECORDS / "G25_bias.json").read_text()), []
    for r in json.loads((RECORDS / "G25.json").read_text())["table"]:
        name, last = r["entry"], r["repeat"] or r["first"]
        b = bias.get(name)
        relative = f"{100 * b['bias'] / b['truth']:+.2f}%" if b and b["truth"] else "truth is 0" if b else "not measured"
        rows.append(f"| {name} | {relative} | {'' if not b else format(b['bias'] / b['error'], '+.2f')} | "
                    f"{'' if not b or not b['truth'] else format(100 * (b['median'] / b['truth'] - 1), '+.2f') + '%'} | {last['mean_pull']:+.2f} | "
                    f"{format(last['covered'], '.3f') + ' of ' + str(last['asked']) if 'covered' in last else 'no interval'} | {last['sets']} | {feeds(name)} |")
    return rows


def short_runs():
    m6, m7 = load("docs/m6/logs/results.json"), load("docs/m7/logs/results.json")
    found = []
    for n, row in m6["p3"].items():
        for b, v in row.items():
            found += [(f"M6 part 3, {n} tiles, beta {b}, {q}", v[q], P6.CAP * int(n), v["healed"], v["runs"]) for q in ("median", "q90")]
    for name, v in m6["p6"].items():
        if not name.startswith("p6_"):
            continue
        n = int(name.split("_")[2])
        found.append((f"M6 part 6, {name[3:]}, median", v["median"], P6.CAP * n, v["healed"], v["runs"]))
    for n in ("521", "1364"):
        found += [(f"M7 part 1, {n} tiles, {s}, median", m7["p1"][n][f"median_{s}"], P7.CAP * int(n), None, None) for s in ("m6", "m7")]
    for lay, levels in m7["p6"].items():
        for level, v in levels.items():
            found.append((f"M7 part 6, {lay}, energy {level}, median", v["median"], P7.CAP * P7.size(lay), *v["reached"]))
    rows, missing = [], []
    for name, (value, lo, hi), length, healed, runs in found:
        if value == math.inf:
            missing.append(name)
        elif length < 2 * value or hi == math.inf:
            rows.append(f"| {name} | {value:.0f} [{lo:.0f}, {'not reached' if hi == math.inf else format(hi, '.0f')}] | {length} | {length / value:.2f} | "
                        f"{'' if healed is None else f'{healed} of {runs}'} |")
    return rows, missing, len(found)


def few_events():
    m6, m7 = load("docs/m6/logs/results.json"), load("docs/m7/logs/results.json")
    means = []
    for name, rows in m6["p4"].items():
        if name.startswith("weighting"):
            means += [(f"M6 part 4, {name}, {k}: mismatches left", *v[0], v[2], 2) for k, v in rows.items()]
        else:
            means += [(f"M6 part 4, {name}, total {r['total']:g}: mismatches left", *r["left"], r["runs"], 2) for r in rows]
    means += [(f"M6 part 7, {k}, {rule}: mismatches left", *v, 400, 2) for k, row in m6["p7"].items() if k.startswith("cool") for rule, v in row.items()]
    for name, r in m7["p3"].items():
        if not isinstance(r, dict) or "fast" not in r:
            continue
        for kind in ("fast", "slow"):
            step = 1 if any((int(e) - r["E_ref"]) % 2 for e in r[kind]["levels"]) else 2
            means.append((f"M7 part 3, {name}, {kind}: energy above {r['E_ref']}", r[kind]["E"][0] - r["E_ref"], r[kind]["E"][1], r[kind]["runs"], step))
            means.append((f"M7 part 3, {name}, {kind}: pairs", *r[kind]["pairs"], r[kind]["runs"], 1))
    for name, r in m7["p5"].items():
        ref = m7["p3"][name]
        step = 1 if any((int(e) - ref["E_ref"]) % 2 for kind in ("fast", "slow") for e in ref[kind]["levels"]) else 2
        means.append((f"M7 part 5, {name}: energy above {ref['E_ref']} after the damage", r["E"][0] - ref["E_ref"], r["E"][1], r["back"][1], step))
    rows, zero, limits = [], [], []
    for name, mean, error, runs, step in means:
        events = mean * runs / step
        if abs(events - round(events)) > 1e-6:
            raise SystemExit(f"{name}: {events} events is no whole number")
        events = round(events)
        if events >= FEW:
            continue
        cells = []
        for level in (0.6827, 0.9545):
            tail = (1 - level) / 2
            low = chi2.ppf(tail, 2 * events) / 2 if events else 0.0
            cells.append(f"{low * step / runs:.4f} to {chi2.ppf(1 - tail, 2 * events + 2) / 2 * step / runs:.4f}")
        if not events:
            limits.append(f"| {name} | {runs} | {-math.log(1 - 0.6827) * step / runs:.4f} | {-math.log(1 - 0.9545) * step / runs:.4f} |")
        (rows if events else zero).append(f"| {name} | {mean:.4f} ({error:.4f}) | {events} in {runs} runs | {cells[0]} | {cells[1]} |")
    return rows + zero, limits, len(means)


def notes():
    rows = []
    for r in json.loads((RECORDS / "G25.json").read_text())["table"]:
        for line in "AB":
            if r["repeat"] and line in r["first"] and r["first"][line] > P_LINE >= r["repeat"][line]:
                rows.append(f"| {line} {r['entry']} | {r['first'][line]:.2g} | {r['repeat'][line]:.2g} | {r['repeat']['mean_pull']:+.2f} | {r['repeat']['covered']:.3f} of {r['repeat']['asked']} |")
    return rows


if __name__ == "__main__":
    one, (two, missing, asked), (three, limits, means) = systematics(), short_runs(), few_events()
    text = ["# G25: systematic errors of the analyses", "", "Made by `gates/g25_tables.py`.", "", "## 1. Bias and coverage of each analysis", "",
            "The data are drawn from the model that the analysis assumes. Bias over error uses the median quoted error (a quarter of a 95% interval).", "",
            "| Analysis | Bias of the mean | Bias over quoted error | Bias of the median | Mean pull | Coverage | Sets | Feeds |", "| --- | --- | --- | --- | --- | --- | --- | --- |", *one, "",
            "## 2. Healing times quoted from runs shorter than twice the value, or with an open upper end", "",
            f"{len(two)} of {asked} published medians and 90% times. G25 measured a bias of -4.4% for a median with runs of 1.5 times its length.", "",
            "| Published number | Value [95% interval], sweeps | Run length, sweeps | Run length over value | Reached |", "| --- | --- | --- | --- | --- |", *two, "",
            f"Not reached within the runs, so quoted without a value ({len(missing)}): {'; '.join(missing)}.", "",
            f"## 3. Means over fewer than {FEW} events", "", f"{len(three)} of {means} published means.", "",
            "| Published number | Mean (published error) | Events | Exact interval, 68.27% | Exact interval, 95.45% |", "| --- | --- | --- | --- | --- |", *three, "",
            "Upper limits of the means with no event (one-sided), to be quoted in place of 0(0):", "",
            "| Published number | Runs | Below, 68.27% | Below, 95.45% |", "| --- | --- | --- | --- |", *limits, "",
            "## 4. Notes: lines below p 0.001 on the larger set only", "", "| Line | p, 1,000 sets | p, 4,000 sets | Mean pull | Coverage |",
            "| --- | --- | --- | --- | --- |", *notes(), ""]
    (RECORDS / "G25_systematics.md").write_text("\n".join(text))
    print(f"{len(one)} analyses; {len(two)} short healing times, {len(missing)} not reached; {len(three)} means of few events of {means}")
