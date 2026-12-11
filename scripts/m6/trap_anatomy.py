"""M6 diagnostic (no pass/fail): what holds a trap together?

A trap is a set of states joined by free flips in which no flip lowers the energy. This
script looks at the traps found by zero-temperature quenches on the 76-tile cell and asks
one question: do the flips that the four index levels forbid stand in the way? For every
state it counts the hexagons whose flip is forbidden by the index rule and that touch a
mismatched edge (one of the hexagon's twelve edges is mismatched), and compares traps with
the lowest states (energy 2), where the two mismatches are known to move freely.

Run after the production runs: python scripts/m6/trap_anatomy.py
Log: docs/m6/logs/trap_anatomy.log
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts.m6 import parts as P  # noqa: E402
from scripts.m6.common import LOGS, Log, free_plateau, rebuild, run_condition, start_state  # noqa: E402
from src.sampler.fast import FastSampler  # noqa: E402


def bad_edges(nb, idx):
    """Mismatched edges as a set of (u, d) with d even (the end where the edge runs along +e)."""
    out = set()
    n = len(idx)
    for u in range(n):
        for d in range(0, 10, 2):
            w = nb[u, d]
            if w < 0 or {int(idx[u]), int(idx[w])} != {2, 3}:
                continue
            k1 = next(k for k in range(1, 11) if nb[u, (d + k) % 10] >= 0)
            k2 = next(k for k in range(1, 11) if nb[u, (d - k) % 10] >= 0)
            if (k1 >= 3) != (k2 >= 3):
                out.add((u, d))
    return out


def edge_name(u, d, nb):
    """The same edge named from its +e end."""
    return (u, d) if d % 2 == 0 else (int(nb[u, d]), (d + 5) % 10)


def hexagons(nb, idx):
    """[(centre, forbidden?, set of its twelve edges)] for every vertex with three edges."""
    out = []
    for c in range(len(idx)):
        dirs = [d for d in range(10) if nb[c, d] >= 0]
        if len(dirs) != 3:
            continue
        target = int(idx[c]) + sum(1 if d % 2 == 0 else -1 for d in dirs)
        edges = set()
        for m, d in enumerate(dirs):
            a = int(nb[c, d])
            edges.add(edge_name(c, d, nb))
            for k, d2 in enumerate(dirs):
                if k != m:
                    edges.add(edge_name(a, d2, nb))
        out.append((c, not 1 <= target <= 4, edges))
    return out


def describe(states):
    """Over the states of one plateau: forbidden hexagons touching a mismatch (mean per
    state), share of states with at least one, number of states."""
    touching, any_touch = [], 0
    for _, (nb, idx, coord) in states.values():
        bad = bad_edges(nb, idx)
        count = sum(1 for _, forbidden, edges in hexagons(nb, idx) if forbidden and edges & bad)
        touching.append(count)
        any_touch += count > 0
    return float(np.mean(touching)), any_touch / len(states), len(states)


def main():
    log = Log()
    log.say("M6 diagnostic: do the flips forbidden by the four index levels hold the traps? (76 tiles)")
    specs = P.conditions("p1")["p1_quench_76"]
    results = run_condition("p1_quench_76", specs)
    rows = {}
    for spec, r in zip(specs, results):
        if r["final_energy"] == 2:
            continue
        sampler = rebuild(spec)
        states, lowering, complete = free_plateau(sampler)
        if lowering or not complete:
            continue
        rows.setdefault((r["final_energy"], len(states)), []).append(describe(states))
    for (energy, size), items in sorted(rows.items()):
        log.say(f"  traps at energy {energy} with {size} states ({len(items)} runs): forbidden hexagons touching a mismatch, "
                f"mean per state {np.mean([i[0] for i in items]):.2f}; share of states with at least one "
                f"{np.mean([i[1] for i in items]):.2f}")
    for turned in (False, True):
        states, _, _ = free_plateau(FastSampler(start_state(76, turned), 1.0))
        d = describe(states)
        log.say(f"  lowest states, set {'B' if turned else 'A'} ({d[2]} states): forbidden hexagons touching a mismatch, mean per "
                f"state {d[0]:.2f}; share of states with at least one {d[1]:.2f}")
    # all hexagons of a typical state, for scale
    s = FastSampler(start_state(76), 1.0)
    hx = hexagons(s.nb, s.idx)
    log.say(f"  for scale: the ideal 76-tile cell has {len(hx)} hexagons, {sum(1 for h in hx if h[1])} of them forbidden by the index rule")
    forbidden_in_traps = 0
    for spec, r in zip(specs, results):
        if r["final_energy"] != 2:
            sampler = rebuild(spec)
            forbidden_in_traps += sum(1 for h in hexagons(sampler.nb, sampler.idx) if h[1])
    hot = FastSampler(start_state(76), 0.0, seed="m6/pilot/anatomy")
    hot.run(200)
    log.say(f"  forbidden hexagons in the final states of all stuck runs together: {forbidden_in_traps}; in one hot state "
            f"(beta = 0): {sum(1 for h in hexagons(hot.nb, hot.idx) if h[1])} of {len(hexagons(hot.nb, hot.idx))}")
    log.save(LOGS / "trap_anatomy.log")


if __name__ == "__main__":
    main()
