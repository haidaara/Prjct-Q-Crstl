"""M6: three readings of the stored production runs made AFTER the exit test (no criteria).

  python scripts/m6/after_the_fact.py   ->  docs/m6/logs/after_the_fact.log

1. Escape time from the traps at a fixed temperature (76 and 199 tiles): runs of part 3
   still above energy 2 long after an untrapped run has healed are taken as trapped; their
   further waiting time is fitted by one exponential (unfinished runs kept), and compared
   with the odd-mode time of part 2.
2. Share of runs standing at energy 2 when the beta = 4 step of the published schedule
   ends, against exp(-excess / 2): thermal mismatches as independent pairs.
3. Local exponent of the number of accepted moves of healed zero-temperature quenches.
"""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
RUNS = ROOT / "data" / "m6" / "runs"
LOG = ROOT / "docs" / "m6" / "logs" / "after_the_fact.log"


def load(name):
    out = {}
    for line in (RUNS / f"{name}.jsonl").read_text().splitlines():
        try:
            r = json.loads(line)
        except json.JSONDecodeError:
            continue
        out[r["seed"]] = r
    return list(out.values())


def main():
    lines = ["M6, readings made after the exit test (no pass/fail)"]
    results = json.loads((ROOT / "docs/m6/logs/results.json").read_text().replace("Infinity", "1e999"))
    lines.append("\n1. Escape from traps at fixed temperature: runs above energy 2 after the cut, time constant of their wait")
    for tiles, cut in ((76, 60), (199, 150)):
        for beta in ("3.0", "3.5", "4.0", "4.5", "5.0"):
            runs = load(f"p3_hold_{tiles}_{beta}")
            n, cap = runs[0]["n"], 8 * tiles
            t = [None if r["first_passage"] is None else r["first_passage"] / n for r in runs]
            risk = [x for x in t if x is None or x > cut]
            events = [x for x in risk if x is not None]
            exposure = sum((cap if x is None else x) - cut for x in risk)
            if events:
                tau = exposure / len(events)
                lines.append(f"  {tiles:4d} tiles, beta {beta}: {len(risk)} of {len(runs)} runs above energy 2 after {cut} sweeps, "
                             f"{len(events)} of them heal before {cap}; time constant {tau:.0f}({tau / math.sqrt(len(events)):.0f}) sweeps")
    odd = {b: v["set"] for b, v in results.get("p2", {}).items() if isinstance(v, dict) and "set" in v}
    if odd:
        lines.append("  odd-mode times of part 2 (76 tiles): " + "; ".join(f"beta {b}: {v[0]:.0f}({v[1]:.0f})" for b, v in odd.items()))
    lines.append("\n2. Published schedule: share at energy 2 when the beta = 4 step ends, against exp(-mean excess / 2)")
    for name in ("tj2000_76", "tj2000_199", "tj2000_521", "tj2000_1364", "tj2000_3571", "tj22000_76", "tj22000_521", "tj22000_3571"):
        runs = load(f"p5_{name}")
        excess = sum(r["final_energy"] - 2 for r in runs) / len(runs)
        at2 = sum(r["final_energy"] == 2 for r in runs)
        n = runs[0]["n"]
        lines.append(f"  {name:13s}: {at2}/{len(runs)} = {at2 / len(runs):.3f}; exp(-excess/2) = {math.exp(-excess / 2):.3f}; "
                     f"excess {excess:.2f} = {excess / (n * math.exp(-8)):.2f} N exp(-8)")
    lines.append("\n3. Healed zero-temperature quenches: mean accepted moves and local exponent between neighbouring sizes")
    last = None
    for tiles in (29, 76, 199, 521, 1364, 3571):
        m = [r["first_passage_moves"] for r in load(f"p1_quench_{tiles}") if r["first_passage"] is not None]
        mean = sum(m) / len(m)
        text = f"  {tiles:5d} tiles: {mean:9.1f} moves over {len(m)} healed runs"
        if last:
            text += f"; local exponent {math.log(mean / last[1]) / math.log(tiles / last[0]):.2f}"
        lines.append(text)
        last = (tiles, mean)
    LOG.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()


def end_sets():
    """5. Is the uneven end-set split on 521 tiles (98 / 138) chance? New seeds, 1,200
    quenches scrambled from the ideal cell and 1,200 scrambled from its half-turn image."""
    from scripts.m6.common import hot_sweeps, run_condition, seeds, stages_of
    from src.annealing import schedules as S
    tiles = 521
    lines = ["\n5. End sets of healed zero-temperature quenches on 521 tiles, new seeds (m6/after/...)"]
    total = {"A": 0, "B": 0}
    for start in ("ideal", "turned"):
        name = f"after_endset_{tiles}_{start}"
        specs = [dict(tiles=tiles, seed=s, start=start, damage=stages_of(S.hold(0.0, hot_sweeps(tiles))),
                      stages=stages_of(S.quench(8 * tiles)), final=("set",)) for s in seeds("after", name, 1200)]
        res = [r for r in run_condition(name, specs) if r["final_energy"] == 2]
        a = sum(r["final"]["set"] == "A" for r in res)
        b = sum(r["final"]["set"] == "B" for r in res)
        total["A"] += a
        total["B"] += b
        lines.append(f"  scrambled from the {start} cell: healed {len(res)} of 1200; end set A / B / neither: {a} / {b} / {len(res) - a - b}")
    n = total["A"] + total["B"]
    z = (total["A"] - n / 2) / math.sqrt(n / 4)
    lines.append(f"  together: A {total['A']}, B {total['B']}; A minus half, in standard errors: {z:+.2f}")
    with open(LOG, "a") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__" and "sets" in sys.argv[1:]:
    end_sets()


def hot_memory():
    """6. Does the hot start (max(200, N) sweeps at beta = 0 from the ideal cell) forget its
    start? Mean of the odd torus quantities over 4,000 runs on 521 tiles at 0, N/4, N/2, N,
    2 N, 4 N sweeps at beta = 0 (exact mean in equilibrium: 0)."""
    from scripts.m6.common import run_condition, seeds, stages_of
    from src.annealing import schedules as S
    tiles = 521
    marks = (0, 0.25, 0.5, 1, 2, 4)
    name = f"after_hotmemory_{tiles}"
    specs = [dict(tiles=tiles, seed=s, start="ideal", target=None, stages=stages_of(S.hold(0.0, 4 * tiles)),
                  readings=[int(m * tiles) * tiles for m in marks], what=("odd", "index")) for s in seeds("after", name, 4000)]
    res = run_condition(name, specs)
    lines = [f"\n6. Memory of the start through the scrambling at beta = 0 on {tiles} tiles ({len(res)} runs from the ideal cell)"]
    for k, m in enumerate(marks):
        cols = []
        for label, get in (("odd (1,0)", lambda o: o["odd"][0]), ("odd (0,1)", lambda o: o["odd"][1]),
                           ("mean index - 2.5", lambda o: o["index"] - 2.5)):
            v = [get(r["observed"][k]) for r in res]
            mean = sum(v) / len(v)
            err = math.sqrt(sum((x - mean) ** 2 for x in v) / (len(v) - 1) / len(v))
            cols.append(f"{label} {mean:+.4f}({err:.4f})")
        lines.append(f"  after {m:4} N sweeps: " + "; ".join(cols))
    with open(LOG, "a") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__" and "memory" in sys.argv[1:]:
    hot_memory()
