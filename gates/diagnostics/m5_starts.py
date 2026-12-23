"""Record, asked by the gates thread on 23 December 2026 (stage4.md, G30): do M5's own chains remember their start?

M5 has eight chains per point, four from ordered tilings (two of them turned by a half turn) and four from random ones. For
every cell at beta 3.5 and 4: the mean energy of the random starts minus that of the ordered ones as z, and the sum
of the z over the root of their number, with its sign. From the stored chains, no new run. Errors as in the gates
(`stage4_tools.mean_of`, Welch).

  python gates/diagnostics/m5_starts.py > gates/records/M5_starts.txt        needs data/m5/chains
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from stage4_tools import Sum, mean_of

import numpy as np
from scipy.stats import norm

from scripts.m5.common import BASIC, run_chain
from scripts.m5.production import CHAINS, chain_settings, load_times, points

if __name__ == "__main__":
    times, seen = load_times(), []
    for tiles, beta in points():
        if tiles not in BASIC or beta not in (3.5, 4.0):
            continue
        groups = {True: [], False: []}
        for k in range(CHAINS):
            settings = chain_settings(tiles, beta, k, times)
            groups[bool(settings["hot_start"])].append(np.asarray(run_chain(**settings)["E"], float))
        random, ordered = (mean_of(groups[hot], f"{tiles} {beta} {hot}", times[(tiles, beta)]["slowest"] / settings["every"]) for hot in (True, False))
        d = Sum([(1, random), (-1, ordered)])
        # with few degrees of freedom z is wider than normal: the normal score has the p of Welch's law and the sign of z
        seen.append((beta, d.z, math.copysign(norm.isf(d.p / 2), d.value)))
        print(f"{tiles} tiles, beta {beta}: random {random.value:.4f}({random.error:.4f}), ordered {ordered.value:.4f}({ordered.error:.4f}), "
              f"difference {d.value:+.4f}({d.error:.4f}), {d}" + (f"; flags: {d.why}" if d.why else ""))
    for name, chosen in (("beta 3.5", [3.5]), ("beta 4", [4.0]), ("both", [3.5, 4.0])):
        z, score = (np.array([r[i] for r in seen if r[0] in chosen]) for i in (1, 2))
        print(f"{name}: sum of z / root {len(z)} = {z.sum() / math.sqrt(len(z)):+.2f}; the same from normal scores of the Welch p {score.sum() / math.sqrt(len(z)):+.2f}")
