"""Record line for G30, asked by the gates thread on 23 December 2026, after the run had started, not judged:
the mean energy of the chains from random tilings minus that of the chains from the ideal tiling, at each
temperature of G30 from beta 3.5 up.

A quench can end in one of M6's traps (life about exp(2 beta) sweeps, 4,447 at beta 4.2), and G30 drops
M5's 2,000 sweeps. The chains are G30's own, read from its store (a missing one is made again); four of each start per temperature. Errors:
`stage4_tools.mean_of` (the larger of the scatter and the chains' own errors), p by Welch's law.

  python gates/diagnostics/g30_starts.py        after gates/g30_histogram_ratio.py, on the same machine
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import g30_histogram_ratio as g
from stage4_tools import Sum, mean_of, stored

import numpy as np

if __name__ == "__main__":
    path = Path(__file__).resolve().parents[1] / "records" / "G30.json"
    record = json.loads(path.read_text())
    out = []
    for row in record["rows"]:
        for beta in (row["b0"], row["b1"]):
            if beta < 3.5:
                continue
            chains = [np.asarray(stored("g30", g.states, dict(tiles=row["tiles"], beta=beta, seed=s, spacing=row["spacing"], count=g.STATES))["E"], float)
                      for s in range(g.CHAINS)]
            starts = [mean_of([c for s, c in enumerate(chains) if s % 2 == odd], f"G30 {row['tiles']} {beta} {odd}") for odd in (1, 0)]
            d = Sum([(1, starts[0]), (-1, starts[1])])
            early = 0.2 * 2000 / (g.STATES * row["spacing"])         # an excess of 0.2 for the 2,000 sweeps after the drop
            out.append({"tiles": row["tiles"], "beta": beta, "random": starts[0][:2], "ideal": starts[1][:2], "difference": [d.value, d.error],
                        "z": d.z, "p": d.p, "sweeps": g.STATES * row["spacing"]})
            print(f"{row['tiles']} tiles, beta {beta}: random {starts[0].value:.4f}({starts[0].error:.4f}), ideal {starts[1].value:.4f}"
                  f"({starts[1].error:.4f}), difference {d.value:+.4f}({d.error:.4f}), {d}; expected of the start-up +{early:.4f}"
                  + (f"; flags: {d.why}" if d.why else ""), flush=True)
    chi2 = sum(r["z"] ** 2 for r in out)
    print(f"sum of z^2 {chi2:.1f} over {len(out)} temperatures")
    path.write_text(json.dumps(record | {"starts": out}, indent=1))
