"""G30, extension (gates/protocols/stage4.md, last section; fixed by the gates thread on 23 December 2026 before the run)

The first run of G30 left one line unjudged (199 tiles, beta 4.0 and 4.2: two levels, no degree of freedom for
the fit) and its record line of the starts leaned to one side (random minus ideal: five of six differences
negative). Same cell and pair, new seed names, four times the states (160,000 per temperature), half of the
chains from the ideal tiling and half from a random one, G30's spacing, and 5 exp(2 beta) sweeps dropped from
every start.
- 1. "A fit": at least three levels with 100 counts in both histograms, chi-square p > 0.001. With only two
  levels the line is waived on line B of the pair, which uses all levels.
- 2. "starts": random minus ideal mean energy at beta 4.0 and at 4.2, Student's law with Welch's degrees of
  freedom, p > 0.001 each. Prediction: no difference.
Slope and line B are records. The first run stays; gates/records/G30.json gains the key "extension".

Choice of the runner, before the run: 32 chains of 5,000 states per temperature (four times the chains of the first
run, each as long), not 8 chains of 20,000. The states are as many and the errors the same, but the start line
then has about 30 degrees of freedom instead of 6 (p = 0.001 at |z| = 3.65 instead of 5.96), and a memory of the start
shows at least as clearly in the shorter chains.

  python gates/g30_extension.py        about five minutes beside another gate; after gates/g30_histogram_ratio.py
"""
import json
import math
from multiprocessing import Pool

from stage4_tools import RECORDS, Sum, m5_times, mean_of, run_jobs, start_state, verdict

import numpy as np

import g30_histogram_ratio as g
from common import Gate
from src.sampler.fast.open import OpenSampler

TILES, PAIR, CHAINS = 199, (4.0, 4.2), 32


def states(tiles, beta, seed, spacing, count, drop):
    _, _, _, hot = m5_times(tiles, beta)
    s = OpenSampler(start_state(tiles), 0.0, seed=f"G30x/{tiles}/{beta}/{seed}")
    if seed % 2:
        s.run(hot)
    s.set_beta(beta)
    s.run(drop)
    return {"E": g.energies(s, spacing, count)}


if __name__ == "__main__":
    path = RECORDS / "G30.json"
    spacing = next(r["spacing"] for r in json.loads(path.read_text())["rows"] if (r["tiles"], r["b0"]) == (TILES, PAIR[0]))
    drop = {b: max(m5_times(TILES, b)[2], math.ceil(5 * math.exp(2 * b))) for b in PAIR}
    print(f"  {CHAINS} chains of {g.STATES} states per temperature, a state every {spacing} sweeps, sweeps dropped {drop}", flush=True)
    gate = Gate("G30x", "Extension of G30: 199 tiles at beta 4.0 and 4.2, four times the states")
    jobs = [dict(tiles=TILES, beta=b, seed=s, spacing=spacing, count=g.STATES, drop=drop[b]) for b in PAIR for s in range(CHAINS)]
    with Pool(4) as pool:
        got = run_jobs(pool, "g30x", states, jobs)
    runs = {b: got[i * CHAINS:(i + 1) * CHAINS] for i, b in enumerate(PAIR)}
    hists = {b: g.histogram(r) for b, r in runs.items()}
    pair = g.compare(hists[PAIR[0]], hists[PAIR[1]], *PAIR)
    parts, name = g.parts(pair), f"{TILES} tiles, beta {PAIR[0]} and {PAIR[1]}"
    if pair["levels"] > 2:
        verdict(gate, f"A fit, {name}", *parts["A fit"][:2])
    else:
        verdict(gate, f"A fit, {name}: two levels only, waived on line B", *parts["B"][:2])
    print(f"  record: {parts['A slope'][1]}; line B {parts['B'][1]}; counts " + "; ".join(f"beta {b}: {h}" for b, h in hists.items()), flush=True)
    starts = {}
    for b in PAIR:
        random, ideal = (mean_of([np.asarray(r["E"], float) for s, r in enumerate(runs[b]) if s % 2 == odd], f"G30x {b} {odd}") for odd in (1, 0))
        d = Sum([(1, random), (-1, ideal)])
        starts[str(b)] = {"random": random[:2], "ideal": ideal[:2], "difference": [d.value, d.error], "z": d.z, "p": d.p, "dof": d.dof}
        verdict(gate, f"starts, {TILES} tiles, beta {b}: random and ideal starts have one mean energy", d.p,
                f"random {random.value:.4f}({random.error:.4f}), ideal {ideal.value:.4f}({ideal.error:.4f}), difference {d.value:+.4f}({d.error:.4f}), {d}", d.why)
    gate.close()
    own = RECORDS / "G30x.json"
    extension = json.loads(own.read_text()) | {"pair": pair, "histograms": hists, "starts": starts, "drop": drop, "chains": CHAINS}
    path.write_text(json.dumps(json.loads(path.read_text()) | {"extension": extension}, indent=1, default=float))
    own.unlink()
