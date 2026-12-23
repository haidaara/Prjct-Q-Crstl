"""Check for G34, asked by the gates thread on 23 December 2026: are the axes of the anisotropy the same on all cells?

a(N) = (M_11 - M_22) / (M_11 + M_22) changes its sign from cell to cell at beta 2. That must not come from the axes. For
each cell: the unit vector along the mirror line (axis 1, the column of family 4 with the strain taken out), the one across
it, the largest error of the mirror on the five columns (families 1 with 2, 3 with 5, 4 with itself), the direction of the
unstrained column of family 4, and the strain in these axes. A turn of an axis by 180 degrees changes nothing in a.

  python gates/diagnostics/g34_axes.py        a second; appended to gates/records/logs/G34.log
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import g34_isotropy as g
from stage4_tools import CELLS, start_state

import numpy as np

from src.lattice.state import E_PAR
from src.measures.perp import perp_map
from src.sampler.fast import FastSampler

if __name__ == "__main__":
    free = np.array(perp_map(np.zeros((2, 2))))
    first = None
    for n in g.CELLS:
        s = FastSampler(start_state(n), 1.0)
        turn = g.axes(s._columns)
        seen = s._columns @ turn.T
        wrong = abs(seen[list(g.SWAP)] - seen * [1, -1]).max()
        first = turn if first is None else first
        along = np.array(E_PAR[3])                                    # family 4 in physical space
        strain = turn @ np.array(s._strain) @ np.array([along, [-along[1], along[0]]]).T
        print(f"{n} tiles, periods (P, Q) = {CELLS[n]}: axis 1 ({turn[0][0]:+.9f}, {turn[0][1]:+.9f}), axis 2 ({turn[1][0]:+.9f}, {turn[1][1]:+.9f}); "
              f"largest difference from the first cell {abs(turn - first).max():.1g}; mirror error {wrong:.1g}; against the unstrained family 4 "
              f"{abs(turn[0] - free[3] / np.linalg.norm(free[3])).max():.1g}; strain {strain[0][0]:+.6f} {strain[0][1]:+.6f} / "
              f"{strain[1][0]:+.6f} {strain[1][1]:+.6f}")
