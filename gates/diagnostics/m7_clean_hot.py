"""The clean cell of M7 at beta 4: 48 more hot starts, and where its two unavoidable mismatches can stand.

Asked by the gates thread (23 December 2026), stated before the run.
(a) 48 hot-start chains of the clean layout at beta 4, new seed names ("clean48/..."), the length and the
analysis of the long runs of F2 and `gates/requote_m7.py`. Prediction: wall over bulk agrees with the pooled
value of beta 2 and 3, 0.9973(14); Student two-sided p > 0.001. A failure is a finding for the gates thread;
no repeat before it has been seen.
(b) Record, no run: the closed ribbons of the ideal start state whose net side is not zero, and the share
of their single-arrow rungs inside the wall zone, against the zone's share of all shared edges. Prediction:
about 0.12 against 0.146.

Outcome of (b), seen before (a): the share is 0.137, so the prediction 0.12 failed in size; the two ribbons
explain about 3% for the ideal starts, not the 8.6% seen (gates thread, 13:25 UTC).

  python gates/diagnostics/m7_clean_hot.py        (adds its lines to gates/records/M7_clean_ratio.txt)
"""
import math
import sys
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np

import f2_m7_layouts as F2
from requote_m7 import C, O
from stage4_tools import Sum, combine, p_of_z
from src.measures.ribbons import state_ribbons

POOLED, CHAINS, BETA = (0.99734, 0.00138), 48, 4.0


def unavoidable(say):
    lay = C.layout("clean")
    plane, state = np.array(O.E_PAR), lay.state
    everything = 0
    for r in state_ribbons(state):
        everything += 1
        if not r.closed or not r.net:
            continue
        single = [(low, a) for low, a in r.rungs if sum(low) + state.index_offset == 2]
        middles = np.array([np.array(low, float) @ plane + 0.5 * plane[a] for low, a in single])
        inside = int((lay.distances(middles)[0] < C.NEAR).sum())
        say(f"(b) ribbon of family {r.family}, {len(r.tiles)} tiles, net side {r.net:+d}: {len(single)} single-arrow rungs, "
            f"{inside} in the wall zone, share {inside / len(single):.4f}")
        yield inside, len(single)
    say(f"(b) {everything} closed ribbons in the cell; the wall zone holds {lay.edges_by_zone[0]} of {sum(lay.edges_by_zone)} shared edges, "
        f"share {lay.edges_by_zone[0] / sum(lay.edges_by_zone):.4f}")


if __name__ == "__main__":
    lines = []

    def say(text):
        print(text, flush=True)
        lines.append(text)

    say("\nAdded by gates/diagnostics/m7_clean_hot.py (protocol in its docstring)")
    found = list(unavoidable(say))
    say(f"(b) all of them together: {sum(a for a, _ in found)} of {sum(b for _, b in found)}, share {sum(a for a, _ in found) / sum(b for _, b in found):.4f}; "
        f"mean of the ribbons' shares {np.mean([a / b for a, b in found]):.4f}")
    if sys.argv[1:] != ["record"]:
        wall, _, bulk = C.layout("clean").edges_by_zone
        with Pool(4) as pool:
            rows = [r[int(F2.DROP * F2.SWEEPS / F2.EVERY):] for _, r in pool.imap_unordered(
                F2.chain, [("clean", BETA, "hot", k, F2.SWEEPS, "clean48") for k in range(CHAINS)], chunksize=1)]
        ratio = []
        for r in rows:                                           # columns: energy, wall density
            density = r[:, 1].mean()
            ratio.append(density / ((r[:, 0].mean() - density * wall) / bulk))
        new = combine(ratio, name="wall over bulk")
        gap = Sum([(1, new)], -POOLED[0])
        full = math.hypot(new.error, POOLED[1])
        dof = (CHAINS - 1) * (full / new.error) ** 4             # the pooled value's own error taken as known
        z = gap.value / full
        p = p_of_z(z, dof)
        say(f"(a) {CHAINS} hot starts, beta 4: wall over bulk {new.value:.4f}({new.error:.4f}) against {POOLED[0]:.4f}({POOLED[1]:.4f}): "
            f"z {z:+.2f}, p {p:.3g} on {dof:.0f} degrees of freedom: {'agrees' if p > 1e-3 else 'DIFFERS'}")
        path = Path(__file__).resolve().parents[1] / "records" / "M7_clean_ratio.txt"
        path.write_text(path.read_text() + "\n".join(lines) + "\n")
