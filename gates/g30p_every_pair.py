"""G30P. Every pair of neighbouring temperatures (gates/protocols/plan-gaps.md).

As G30 (its functions, its lines): the ratio of the energy histograms at two temperatures is exp(-(b1 - b0) E) times a constant. Cells of 76 and 199 tiles,
the thirteen pairs of neighbours of M5's scan (0, 0.25), .. (2.25, 2.5), (2.5, 3), (3, 3.5), (3.5, 4); 40,000 states per temperature, eight chains, half of them from a
random tiling, states 5 tau_E apart (tau_E from a pilot, the larger of the two temperatures), rejection-free sampler at beta 4, plain sampler below.
Lines of each pair, p > 0.001 (one repeat with four times the states, p > 0.01):
  slope  of ln(P_b1 / P_b0) against E over the levels with 100 counts in both, against -(b1 - b0)
  fit    chi-square of that straight line
  B      chi-square of the counts at b1 against the histogram at b0 reweighted, over all levels, the ends pooled to 5 expected counts
Not judged, and counted: every line of a pair whose B has fewer than three levels after pooling, or whose pilot found no window in more than a quarter of its
chains; and a slope or a fit that has fewer than three levels with 100 counts in both histograms (gates thread, 15:05 UTC, before the run: unjudged, never passed).
Last line: not more than a fifth of the 26 pairs unjudged (a pair counts as unjudged if its B is).

Data: new chains, seeds G30P/<cell>/<pair>/<beta>/<chain>. M5's stored chains are not used here, although they hold the energies: chains of one seed number share
their random numbers at neighbouring temperatures (G37 E), and the lines need two independent histograms. A temperature that belongs to two pairs is run twice.

Run:  python gates/g30p_every_pair.py [WORKERS]        resumable (data/gates/g30p, g30p_pilot)
"""
import math
import sys
from multiprocessing import Pool

import g30_histogram_ratio as G
from stage4_tools import add_to_record, m5_times, run_jobs, start_state, verdict

from common import P_LINE, Gate
from scripts.m5.targets import BETAS
from src.sampler import errors
from src.sampler.fast import FastSampler
from src.sampler.fast.open import OpenSampler

CELLS, PAIRS = (76, 199), list(zip(BETAS, BETAS[1:]))


def ready(tiles, beta, seed, random_start):
    _, _, discard, hot = m5_times(tiles, beta)
    s = (OpenSampler if beta >= 4 else FastSampler)(start_state(tiles), 0.0, seed=seed)
    if random_start:
        s.run(hot)
    s.set_beta(beta)
    s.run(discard)
    return s


def pilot(tiles, beta, seed):
    every = 1
    while True:
        s = ready(tiles, beta, f"G30P/pilot/{tiles}/{beta}/{seed}/{every}", seed % 2 == 1)
        t = errors.tau_int(G.energies(s, every, 8000).tolist())
        if t["tau_int"] <= 200:
            return {"tau": t["tau_int"] * every, "ok": t["ok"], "every": every}
        every *= 4


def states(tiles, pair, beta, seed, spacing, count):
    return {"E": G.energies(ready(tiles, beta, f"G30P/{tiles}/{pair}/{beta}/{seed}", seed % 2 == 1), spacing, count)}


def main(workers):
    gate = Gate("G30P", "Two temperatures, one density of states: every neighbouring pair of M5's scan on 76 and 199 tiles")
    keys = [(n, pair) for n in CELLS for pair in PAIRS]
    with Pool(workers) as pool:
        jobs = [dict(tiles=n, beta=b, seed=s) for n in CELLS for b in BETAS for s in range(G.CHAINS)]
        pilots = run_jobs(pool, "g30p_pilot", pilot, jobs, cost=lambda j: j["tiles"] * math.exp(2 * j["beta"]))
        spacing, found = {}, {}
        for n, pair in keys:
            mine = [r for j, r in zip(jobs, pilots) if j["tiles"] == n and j["beta"] in pair]
            tau = max(float(r["tau"]) for r in mine)
            spacing[n, pair] = math.ceil(5 * tau)
            found[n, pair] = sum(bool(r["ok"]) for r in mine), len(mine)
            print(f"  {n} tiles, beta {pair}: tau_E at most {tau:.1f} sweeps, states every {spacing[n, pair]}; window found in {found[n, pair][0]} of {len(mine)}", flush=True)

        def histograms(wanted, first, scale):
            jobs = [dict(tiles=n, pair=f"{pair[0]}-{pair[1]}", beta=b, seed=s, spacing=spacing[n, pair], count=G.STATES * scale)
                    for n, pair in wanted for b in pair for s in range(first, first + G.CHAINS)]
            got = run_jobs(pool, "g30p", states, jobs, cost=lambda j: j["tiles"] * j["spacing"] * (0.05 if j["beta"] >= 4 else 1))
            return {(k, b): G.histogram([r for j, r in zip(jobs, got) if (j["tiles"], j["pair"], j["beta"]) == (k[0], f"{k[1][0]}-{k[1][1]}", b)]) for k in wanted for b in k[1]}

        def why(k, r):
            return "fewer than three levels" if r["dof_B"] < 2 else "" if found[k][0] >= 0.75 * found[k][1] else "the pilot found no window"

        hists = histograms(keys, 0, 1)
        rows = {k: G.compare(hists[k, k[1][0]], hists[k, k[1][1]], *k[1]) for k in keys}
        bad = [k for k in keys if not why(k, rows[k]) and any(p <= P_LINE and not w for p, _, w in G.parts(rows[k]).values())]
        more = histograms(bad, 1000, 4) if bad else {}
        again = {k: G.compare(more[k, k[1][0]], more[k, k[1][1]], *k[1]) for k in bad}
    unjudged = 0
    for k in keys:
        name, reason = f"{k[0]} tiles, beta {k[1][0]} and {k[1][1]}", why(k, rows[k])
        unjudged += bool(reason)
        for line, (p, detail, _) in G.parts(rows[k]).items():
            few = "" if line == "B" or rows[k]["levels"] >= 3 else "fewer than three levels above 100 counts"
            verdict(gate, f"{line}, {name}", p, f"{detail}; pilot windows {found[k][0]} of {found[k][1]}", reason or few, G.parts(again[k])[line] if k in again else None)
    gate.line("not more than a fifth of the pairs unjudged", 5 * unjudged <= len(keys), f"{unjudged} of {len(keys)}")
    gate.close()
    add_to_record("G30P", rows=[dict(tiles=k[0], spacing=spacing[k], **rows[k]) for k in keys], repeats=[dict(tiles=k[0], **again[k]) for k in bad])


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 4)
