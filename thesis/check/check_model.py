"""Checks the closed formulas of Chapter 3 against the project's own geometry code.

  python thesis/check/check_model.py

For every cell (P, Q) with P >= Q >= 0, P > 0, up to a limit:
  number of tiles         N   = 4 P^2 + 6 P Q + Q^2
  number of ribbons       P, P, gcd(P, Q), Q, gcd(P, Q) in the five directions
  lean sums per direction D   = (0, 0, 2 s, 0, -2 s), s = P^2 - P Q - Q^2
  mismatches of the generated tiling = lower bound 2 |s|
and for a random walk of flips on small cells: the net side of every ribbon stays D / 2.
"""
import random
import sys
from math import gcd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from src.lattice.approximant import fibonacci_cell, make_approximant  # noqa: E402
from src.lattice.state import FlipStatus  # noqa: E402
from src.measures.ribbons import lower_bound, state_ribbons  # noqa: E402
from src.measures.violations import violation_counts  # noqa: E402


def lean_sums(state):
    sums = [0] * 5
    for r in state_ribbons(state):
        sums[r.family] += r.lean_sum
    return sums


def main(limit=9):
    cells = 0
    for p in range(1, limit + 1):
        for q in range(0, p + 1):
            state = make_approximant(p, q)
            s = p * p - p * q - q * q
            assert state.n_tiles == 4 * p * p + 6 * p * q + q * q, (p, q)
            d = lean_sums(state)
            # The core's axes are the mirror image of the thesis's, which turns the sign of D.
            assert d == [0, 0, -2 * s, 0, 2 * s], (p, q, d)
            table = state_ribbons(state)
            assert len(table) == 2 * p + q + 2 * gcd(p, q), (p, q, len(table))
            assert violation_counts(state)["single"] == lower_bound(table) == 2 * abs(s), (p, q)
            cells += 1
    print(f"{cells} cells (P, Q), P up to {limit}: tiles 4P^2+6PQ+Q^2, lean sums and lowest energy 2|P^2-PQ-Q^2| confirmed")
    rng = random.Random(20261225)
    moves = 0
    for k in (3, 4, 5):
        state = make_approximant(*fibonacci_cell(k))
        for _ in range(4000):
            moves += state.flip(rng.choice(list(state.slot_vert)))[0] is FlipStatus.DONE
        assert all(r.closed and 2 * r.net == r.lean_sum for r in state_ribbons(state))
        assert lean_sums(state)[0] == 0
    print(f"{moves} random flips on 29, 76 and 199 tiles: net side of every ribbon = D/2")


if __name__ == "__main__":
    main()
