"""Test (c) on the clean cell of M7 at beta 4: a virtual wall at a random place in every chain.

Asked by the gates thread (23 December 2026, 12:04 UTC), stated before the run. The hot starts of tests (a) are heated
from one ideal tiling and x hardly moves, so all of them measure the wall zone at nearly one position of the tiling.
Here 96 chains: clean layout, beta 4, hot start, length and analysis as in (a), new seed names; each chain has
its virtual wall (disc of radius 6) centred on its own random vertex of the cell, drawn from the seed; the edge counts of
the zones are those of that chain's start state.
Prediction: the mean of wall over bulk agrees with 1.000, Student two-sided p > 0.001. Below 1 at p < 0.001: a finding.
Record only: the scatter of the chains against 0.082 at the fixed centre, and the correlation of a chain's ratio
with the zone's share of the single-arrow edges of families 2 and 4 in the start state.

  python gates/diagnostics/m7_clean_random.py        (adds its lines to gates/records/M7_clean_ratio.txt)
"""
import math
import random
import sys
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np

import f2_m7_layouts as F2
from requote_m7 import C, O
from stage4_tools import Sum, combine

CHAINS, BETA, TAG = 96, 4.0, "clean96"


def place(k):
    """Name of the layout of chain ``k``, with its virtual wall at a random vertex."""
    name = f"clean_at_{k}"
    if name not in C.LAYOUTS:
        state = C.start_state(1364)
        vertex = random.Random(f"{TAG}/centre/{k}").choice(sorted(state.slot_vert))
        u, v = O.cell_vectors(state.periods)
        a, b = np.linalg.solve(np.array([u, v]).T, np.array(vertex, float) @ np.array(O.E_PAR)) % 1.0
        C.LAYOUTS[name] = (1364, None, "none", (C.disc(6.0, (float(a), float(b))),))
    return name


def one(k):
    lay = C.layout(place(k))
    _, rows = F2.chain((lay.name, BETA, "hot", k, F2.SWEEPS, TAG))
    rows = rows[int(F2.DROP * F2.SWEEPS / F2.EVERY):]
    wall, _, bulk = lay.edges_by_zone
    density = rows[:, 1].mean()
    plane = np.array(O.E_PAR)
    single = [(low, f) for low, f in lay.state.edge_tiles if f in (2, 4) and sum(low) + lay.state.index_offset == 2]
    near = lay.distances(np.array([np.array(low, float) @ plane + 0.5 * plane[f] for low, f in single]))[0] < C.NEAR
    return density / ((rows[:, 0].mean() - density * wall) / bulk), near.mean() / (wall / (wall + bulk)), wall


if __name__ == "__main__":
    with Pool(4) as pool:
        got = np.array(pool.map(one, range(CHAINS), chunksize=1))
    new = combine(got[:, 0], name="wall over bulk, random places")
    gap = Sum([(1, new)], -1.0)
    lines = ["", "Added by gates/diagnostics/m7_clean_random.py (protocol in its docstring)",
             f"(c) {CHAINS} hot starts at beta 4, each with its wall at a random vertex: wall over bulk {new.value:.4f}({new.error:.4f}) against 1: "
             f"z {gap.z:+.2f}, p {gap.p:.3g}: {'agrees' if gap.p > 1e-3 else 'DIFFERS'}; against 0.9973: z {(new.value - 0.99734) / math.hypot(new.error, 0.00138):+.2f}",
             f"(c) record: scatter of a chain {got[:, 0].std(ddof=1):.3f} (fixed centre 0.082); edges in the zone {got[:, 2].min():.0f} to {got[:, 2].max():.0f}; "
             f"correlation with the zone's share of single-arrow edges of families 2 and 4: {np.corrcoef(got[:, 0], got[:, 1])[0, 1]:+.2f} (error {1 / math.sqrt(CHAINS - 1):.2f})"]
    print("\n".join(lines))
    path = Path(__file__).resolve().parents[1] / "records" / "M7_clean_ratio.txt"
    path.write_text(path.read_text() + "\n".join(lines) + "\n")
