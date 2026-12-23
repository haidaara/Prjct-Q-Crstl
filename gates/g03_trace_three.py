"""G03 clean-up (22 December 2026): a log line for each of the three M1-M2 record numbers that
G03 could not trace.

  python gates/g03_trace_three.py > gates/records/logs/G03_trace_three.log

  1. M1 "about 2,100" (old engine against new core, timed call by call): read from the committed
     log docs/m1/logs/compare_with_old_engine.log.
  2. M1 "1,063 random shift sets": a count made by the References thread with its own script
     (project files, brain-map/11-m1-crosscheck.md, section 2). The sum of its parts is redone,
     and the same statement is recounted here with the core on as many fresh shift sets.
  3. M2 "patch size: 0.093": 2 pi x 0.89 / L with L the side of the reference patch; L is
     measured from its vertices.
"""
import math
import random
import re
from fractions import Fraction

import numpy as np

from common import ROOT
from src.energy.matching_rules import MatchingRuleEnergy
from src.lattice.approximant import make_approximant
from src.lattice.json_io import load_legacy
from src.lattice.state import E_PAR, project

SETS = (((1, 1), 300), ((2, 1), 300), ((3, 2), 300), ((5, 3), 120), ((8, 5), 40), ((21, 13), 3))
REFERENCE = ROOT / "data/sample_example/processed/penrose_tiling_energy_initialized.json"

if __name__ == "__main__":
    text = (ROOT / "docs/m1/logs/compare_with_old_engine.log").read_text()
    print("1. M1 'about 2,100': docs/m1/logs/compare_with_old_engine.log says:",
          re.search(r"time per flip.*", text).group(0))

    print(f"2. M1 '1,063 random shift sets': {' + '.join(str(n) for _, n in SETS)} = {sum(n for _, n in SETS)}"
          " (parts as written in brain-map/11-m1-crosscheck.md)")
    four, rng, energies, refused = MatchingRuleEnergy.four_level(), random.Random("G03/shifts"), {}, 0
    for (p, q), count in SETS:
        done = 0
        while done < count:
            shifts = [Fraction(rng.randrange(1, 10 ** 6), 10 ** 6 + 3) for _ in range(4)]
            try:
                state = make_approximant(p, q, shifts=shifts)
            except ValueError:            # a singular set: three grid lines through one point
                refused += 1
                continue
            energies[four.total(state)] = energies.get(four.total(state), 0) + 1
            tiles, done = state.n_tiles, done + 1
        print(f"   ({p}, {q}), {tiles} tiles: {count} sets; energy -> sets so far {energies}", flush=True)
    print(f"   recount with the core: {sum(energies.values())} regular shift sets, energy -> sets {energies}; "
          f"singular sets drawn again: {refused}")

    state = load_legacy(REFERENCE)
    xy = np.array([project(v, E_PAR) for v in state.slot_vert])
    sides = xy.max(axis=0) - xy.min(axis=0)
    print(f"3. M2 'patch size: 0.093': reference patch {sides[0]:.2f} by {sides[1]:.2f} edge lengths; "
          f"2 pi x 0.89 / 60 = {2 * math.pi * 0.89 / 60:.4f}; with the measured sides "
          f"{2 * math.pi * 0.89 / sides[0]:.4f} and {2 * math.pi * 0.89 / sides[1]:.4f}")
