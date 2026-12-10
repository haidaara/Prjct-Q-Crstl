"""Exact check on the 11- and 29-tile cells: list every tiling that flips reach, then compare.

The states are found by a breadth-first search over allowed flips from the generated cell, so
this lists ONE flip-connected group only (the listing without flips is M4's test). Within that
group the Boltzmann average of the energy is exact, and the Metropolis run of pilot.py must
reproduce it. Also asked: do cells generated with other shifts fall in the same group?

Run: python scripts/model_choice/small_cells.py
"""
import json
import math
import sys
import time
from collections import Counter, deque
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.model_choice.pilot import FourLevelSampler, blocking, flip_energy_change, total_energy  # noqa: E402
from src.lattice import checks  # noqa: E402
from src.lattice.approximant import SingularGrid, make_approximant, period_vectors  # noqa: E402
from src.lattice.state import FlipStatus, TilingState  # noqa: E402

OUT = ROOT / "docs/model-choice/logs/small_cells.json"
SHIFT_SETS = [None,
              (Fraction(1, 7), Fraction(2, 11), Fraction(-3, 13), Fraction(5, 17)),
              (Fraction(-2, 9), Fraction(4, 19), Fraction(1, 23), Fraction(-5, 29)),
              (Fraction(11, 31), Fraction(-7, 37), Fraction(3, 41), Fraction(1, 43))]


def key_of(state):
    """The tiling up to a translation of the whole cell.

    In absolute lattice positions the number of states of a periodic cell is not finite: a
    closed sequence of flips can return the same tiling moved by a lattice vector that is not
    a period, and such vectors project densely into the cell. The energy and the flip rules
    do not see this drift, so states are compared after moving, in turn, each vertex of index
    k to the point (k,0,0,0,0) and keeping the smallest list of faces. (No single index value
    can serve alone: the cell can lose all its index-1 vertices.)
    """
    reduce = state._reduce
    best = None
    for anchor in state.slot_vert:
        t = (sum(anchor) - anchor[0], -anchor[1], -anchor[2], -anchor[3], -anchor[4])
        faces = tuple(sorted((reduce(tuple(a + b for a, b in zip(base, t))), i, j)
                             for (base, i, j) in state.faces))
        if best is None or faces < best:
            best = faces
    return best


def enumerate_group(start, limit=2_000_000):
    """All tilings (up to translation) reachable by allowed flips: {key: energy}, moves."""
    periods = start.periods
    energies = {key_of(start): total_energy(start)}
    queue = deque([key_of(start)])
    moves = 0
    while queue:
        key = queue.popleft()
        state = TilingState(list(key), periods=periods, index_offset=0, four_level=True)
        e = energies[key]
        for c in list(state.slot_vert):
            status, d, c_new = flip_energy_change(state, c)
            if status is not FlipStatus.DONE:
                continue
            state.apply_plan(c, state.flip_plan(c)[1])
            new = key_of(state)
            moves += 1
            if new not in energies:
                energies[new] = e + d
                queue.append(new)
                if len(energies) > limit:
                    raise RuntimeError("more states than the limit")
            else:
                assert energies[new] == e + d, "energy is not a function of the state"
            state.apply_plan(c_new, state.flip_plan(c_new)[1])
    return energies, moves


def main():
    report = {}
    for p, q in ((1, 1), (2, 1)):
        start = make_approximant(p, q)
        checks.full_check(start)
        n = start.n_tiles
        t0 = time.time()
        energies, moves = enumerate_group(start)
        levels = dict(sorted(Counter(energies.values()).items()))
        # spot check of the energies against a full recount
        for key in list(energies)[:: max(1, len(energies) // 200)]:
            s = TilingState(list(key), periods=start.periods, index_offset=0, four_level=True)
            assert total_energy(s) == energies[key]
            checks.check_edge_to_edge(s)
            assert checks.outside_four_levels(s) == 0
        beta = 1.0
        z = sum(g * math.exp(-beta * e) for e, g in levels.items())
        e_exact = sum(g * e * math.exp(-beta * e) for e, g in levels.items()) / z / n
        e_inf = sum(g * e for e, g in levels.items()) / len(energies) / n
        entry = {"tiles": n, "states_in_group": len(energies), "moves": moves,
                 "entropy_per_tile_T_inf": math.log(len(energies)) / n,
                 "levels": levels, "e_exact_beta1": e_exact, "e_exact_beta0": e_inf,
                 "seconds": round(time.time() - t0, 1), "other_shifts": []}
        for shifts in SHIFT_SETS[1:]:
            try:
                other = make_approximant(p, q, shifts)
            except SingularGrid as err:
                entry["other_shifts"].append({"shifts": [str(x) for x in shifts], "singular": str(err)})
                continue
            entry["other_shifts"].append({"shifts": [str(x) for x in shifts],
                                          "energy": total_energy(other),
                                          "in_group": key_of(other) in energies})
        runs = []
        for seed in (101, 102, 103, 104):
            sampler = FourLevelSampler(make_approximant(p, q), beta, seed)
            sampler.run(2000)
            series = sampler.run(2 ** 16)
            mean, err, plateau, _ = blocking([e / n for e in series])
            runs.append({"seed": seed, "e": mean, "error": err, "plateau": plateau})
        entry["mc_runs_beta1"] = runs
        m = sum(r["e"] for r in runs) / len(runs)
        s = math.sqrt(sum(r["error"] ** 2 for r in runs)) / len(runs)
        entry["mc_mean"], entry["mc_error"] = m, s
        entry["mc_minus_exact_in_sigma"] = (m - e_exact) / s
        report[f"{p},{q}"] = entry
        print(json.dumps(entry, indent=1))
    OUT.write_text(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
