"""G24, line H. Audit of the published error bars with L*.

Protocol (gates/protocols/stage3.md, line H): for every mean with an error bar published in the M4 to M7
records, the length of its series divided by the slowest time known for that quantity and condition (the
exact table on small cells; on large cells the largest measured tau_int among the monitors of the same
symmetry, and for layouts with an obstacle also the position x of F2). List every number whose series is
shorter than L* slow times: "error bar not certified". The gates thread decides between requoting (S1)
and leaving it (S3). L* comes from the record of line G (gates/records/G24G.json).

Choices of the runner (22 December 2026, fixed before L* was known):
- A row is one group of numbers that share a series length and a slow time; length = readings x interval
  of ONE chain, because the error tool sees one chain at a time.
- Small cells: the slowest time of the whole exact chain. It is odd under the half turn on the 29-tile
  cell and cannot enter an even quantity (energy, c, width, flippable places), so a row that misses L*
  with it is judged again with the slowest even mode, which on that cell is at most the second slowest of
  all, 2.4 sweeps at beta 2 to 5 (inverse iteration, 22 December 2026); both are printed.
- Large cells: M5's pilots (`slowest`: energy, width, six waves). Mean index, odd: M6's decay times on
  76 tiles; larger cells have no measured odd time before G36, and are listed as "no time known".
- The 4,406-tile patch of M4 has no measured slow time: M5's largest ratio at beta 1, 0.034 sweeps per
  tile, is used.
- Numbers of M6 and the annealing parts of M7 are means over independent runs with the scatter of the
  runs as error. No series enters and L* does not apply; they are named once and not listed.
- M7's equilibrium numbers: scatter of 32 independent runs over 4,000 sweeps, so the error bar itself is
  safe, but a run shorter than the time of x keeps the memory of its start: the ratio to the time of x is
  printed for the gates thread beside F2's lines, not judged here.

Decision of the gates thread (22 December 2026, on the first table with L* = 800): the five short rows are
class S3, not S1. Each is already named as not trusted in its own record (M4's exit-test.md on part 9: runs
of 1,200 sweeps are too short for a plateau; M5's exit-test.md on the mean index of 76 tiles from beta 3
on, with the odd-mode times), and no published physics number rests on them.

  python gates/g24_audit.py
"""
import json
import math

from common import RECORDS, ROOT, Gate

import g18_exact_counts as G
import stage3_chains as S
from scripts.m5 import addendum, rerun_untrusted, zero_temperature
from scripts.m5.production import chain_settings, load_times, points, small_settings

EVEN_29 = 2.4                                # sweeps, slowest even mode of the 29-tile cell
ODD_76 = {3.0: 103.0, 3.5: 259.0, 4.0: 662.0}  # M6 exit test, part 2


def rows():
    """(milestone, numbers, length in sweeps of one chain, slow time, slow time of the even modes or None)."""
    m4 = json.loads((ROOT / "docs/m4/logs/exit_test.json").read_text())
    for r in m4["histograms"]:
        t = m4[r["system"]]["times"][str(r["beta"])]["relaxation_sweeps"]
        yield "M4", f"part 5, {r['system']}, beta {r['beta']}, {r['kind']}, {r['generator']}", r["samples"] * r["spacing_sweeps"], t, None
    for name, vertices in (("cell11", 11), ("cell29", 29), ("patch36", 52)):
        for beta in (0.5, 1.0, 2.0):
            lst = G.listing(name)
            rate = lst.mean([1 - row[i] for i, row in enumerate(G.rows(lst, beta, "metropolis"))], beta)
            t = m4[name]["times"][str(beta)]["relaxation_sweeps"]
            yield "M4", f"part 6, mean clock, {name}, beta {beta}", 200_000 / (vertices * rate), t, EVEN_29 if name == "cell29" else None
    for r in m4["old_rule"]:
        x = S.exact_values(r["name"], r["beta"])
        yield "M4", f"part 8, old rule, {r['name']}, {r['correction']}", 1_500_000 / x["flippable"], x["tau_slow"], None
    times, seen = load_times(), set()
    for r in m4["big"]:
        key = (r["tiles"], r["beta"], r["kind"])
        if key in seen:
            continue
        seen.add(key)
        reference = r["system"] == "reference"
        t = 0.034 * r["tiles"] if reference else times[key[:2]]["slowest"]
        yield "M4", f"part 9, {r['tiles']} tiles{' (patch)' if reference else ''}, beta {r['beta']}, {r['kind']}", 1200 if reference else 16384, t, None
    for tiles, beta in points():
        s = chain_settings(tiles, beta, 0, times)
        yield "M5", f"scan, {tiles} tiles, beta {beta}: E, c, W2, waves", s["samples"] * s["every"], times[(tiles, beta)]["slowest"], None
        if tiles == 76 and beta in ODD_76:
            yield "M5", f"scan, 76 tiles, beta {beta}: mean index (odd)", s["samples"] * s["every"], ODD_76[beta], None
    for s in {json.dumps({k: s[k] for k in ("beta", "samples", "every")}): s for s in small_settings()}.values():
        yield "M5", f"29 tiles, beta {s['beta']}: E, c", s["samples"] * s["every"], exact_time(s["beta"]), EVEN_29
    for r in json.loads((ROOT / "docs/m5/logs/times_9349.json").read_text()):
        yield "M5", f"addendum, 9,349 tiles, beta {r['beta']}", addendum.SAMPLES * max(1, math.ceil(r["slowest"] / 4)), r["slowest"], None


def exact_time(beta):
    """Slowest exact time of the 29-tile cell; beyond beta 3 by the law exp(2 beta) from 124.62 (G36: 917 at 4)."""
    return S.exact_values("cell29", beta)["tau_slow"] if beta <= 3 else 124.62 * math.exp(2 * (beta - 3))


if __name__ == "__main__":
    star = json.loads((RECORDS / "G24G.json").read_text())["L_star"]
    if star is None:
        raise SystemExit("Line G found no L*; line H cannot be judged.")
    gate, table = Gate("G24H", "Published error bars whose series is shorter than L* slow times"), []
    for milestone, name, length, slow, even in rows():
        used = length / slow
        kept = max(used, length / even) if even else used
        table.append({"milestone": milestone, "numbers": name, "sweeps": length, "slow_time": slow, "even_time": even,
                      "slow_times": used, "even_times": length / even if even else None, "certified": kept >= star})
        if not table[-1]["certified"]:
            print(f"  {milestone} {name}: {length:.0f} sweeps = {used:.0f} slow times of {slow:.1f}", flush=True)
    for milestone in ("M4", "M5"):
        mine = [r for r in table if r["milestone"] == milestone]
        short = [r for r in mine if not r["certified"]]
        gate.line(f"H {milestone}: every chain behind an error bar holds at least L* = {star} slow times", not short,
                  f"{len(mine) - len(short)} of {len(mine)} groups certified; shortest " + ", ".join(
                      f"{r['numbers']}: {r['slow_times']:.0f}" for r in sorted(mine, key=lambda r: r["slow_times"])[:4]))
    print("  M6, and M7's annealing parts: errors from the scatter of independent runs; L* does not apply.")
    f2 = RECORDS / "F2_M7.json"
    m7 = []
    if f2.exists():
        for r in json.loads(f2.read_text())["table"]:
            slow = max(r["tau_x1"]["median"], r["tau_x2"]["median"], r["tau_x1x2"]["median"])
            m7.append({"layout": r["layout"], "beta": r["beta"], "tau_x": slow, "run_in_tau_x": 4000 / slow, "waited_in_tau_x": 2000 / slow})
            print(f"  M7 {r['layout']}, beta {r['beta']}: 4,000 sweeps after 2,000 = {4000 / slow:.1f} after {2000 / slow:.1f} times of x ({slow:.0f} sweeps)")
    for r in table:
        if not r["certified"]:
            gate.finding("S3", f"G24 H: {r['milestone']} {r['numbers']}: series of {r['slow_times']:.0f} slow times (already named as not trusted in its own record)")
    gate.close()
    rec = json.loads((RECORDS / "G24H.json").read_text())
    rec.update(L_star=star, table=table, m7=m7)
    (RECORDS / "G24H.json").write_text(json.dumps(rec, indent=1))
