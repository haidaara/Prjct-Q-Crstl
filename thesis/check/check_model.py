"""Checks the closed formulas of Chapter 3 against the project's own geometry code.

  python thesis/check/check_model.py

For every cell (P, Q) with P >= Q >= 0, P > 0, up to a limit:
  number of tiles         N   = 4 P^2 + 6 P Q + Q^2
  number of ribbons       P, P, gcd(P, Q), Q, gcd(P, Q) in the five directions
  lean sums per direction D   = (0, 0, 2 s, 0, -2 s), s = P^2 - P Q - Q^2
  mismatches of the generated tiling = lower bound 2 |s|
  each ribbon of direction a: D / 2 from the period on which it closes (Proposition 3.7),
    so gcd(P, Q) ribbons in directions 2 and 4 with |D| / 2 = |s| / gcd(P, Q)
  the bound of Tang and Jaric, Phys. Rev. B 41, 4524 (1990), Eq. 3.3, direction by direction
and for a random walk of flips on small cells: the net side of every ribbon stays D / 2.
It also counts the worms used in Section 6.2 (function worms) and gives the energy of one worm.
"""
import random
import sys
from collections import Counter, defaultdict
from math import cos, exp, gcd, pi, sin, sqrt
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from src.energy.matching_rules import toggled_edges  # noqa: E402
from src.lattice.approximant import fibonacci_cell, make_approximant  # noqa: E402
from src.lattice.state import FlipStatus  # noqa: E402
from src.measures.ribbons import lower_bound, state_ribbons  # noqa: E402
from src.measures.violations import violation_counts  # noqa: E402


def lean_sums(state):
    sums = [0] * 5
    for r in state_ribbons(state):
        sums[r.family] += r.lean_sum
    return sums


def closing_charge(p, q, a):
    """D / 2 of a ribbon of direction a from its closing period, up to the sense of walking."""
    u, v = (p, 0, -p, -q, q), (0, p, q, -q, -p)
    m, n = v[a], -u[a]                      # m u + n v has no component a
    g = gcd(m, n)
    period = [(m * x + n * y) // g for x, y in zip(u, v)]
    drift = sum(t * cos(2 * pi * (b - a) / 5) for b, t in enumerate(period))
    charge = period[(a + 2) % 5] + period[(a + 3) % 5]
    assert abs(charge + 2 / sqrt(5) * drift) < 1e-9, (p, q, a)
    return charge


def tang_jaric_bound(p, q):
    """N times Eq. 3.3 with energy 1 per mismatch, one term for each direction."""
    u, v = (p, 0, -p, -q, q), (0, p, q, -q, -p)

    def image(t, k):                        # k = 1: position in the plane, k = 2: perpendicular space
        return (sum(x * cos(2 * pi * k * b / 5) for b, x in enumerate(t)),
                sum(x * sin(2 * pi * k * b / 5) for b, x in enumerate(t)))

    (rx, ry), (sx, sy) = image(u, 1), image(v, 1)
    hu, hv = image(u, 2), image(v, 2)
    area = rx * sy - ry * sx
    terms = []
    for a in range(5):
        c, s = cos(4 * pi * a / 5), sin(4 * pi * a / 5)
        x, y = c * hu[0] + s * hu[1], c * hv[0] + s * hv[1]
        w = ((sy * x - ry * y) / area, (-sx * x + rx * y) / area)      # E^T e_perp
        cross = cos(2 * pi * a / 5) * w[1] - sin(2 * pi * a / 5) * w[0]
        terms.append(4 * abs(area) / (5 * sqrt(5)) * abs(cross))
    return terms


def worms(state):
    """Number of worms by length. Two hexagons are neighbours on a worm if their flips turn
    over the same edge; a worm is a connected chain of them."""
    on_edge = defaultdict(list)
    root = {}
    for centre in list(state.flippable_vertices()):
        root[centre] = centre
        for edge in toggled_edges(state, state.flip_plan(centre)[1]):
            on_edge[edge].append(centre)

    def find(x):
        while root[x] != x:
            x = root[x]
        return x

    for chain in on_edge.values():
        assert len(chain) <= 2
        root[find(chain[0])] = find(chain[-1])
    return dict(sorted(Counter(Counter(find(x) for x in root).values()).items()))


def worm_energy(h, beta):
    """Mean number of mismatches on one worm of h hexagons, Eq. (6.5) of the thesis."""
    x = exp(-beta)
    r = (1 - x) / (1 + x)
    return x * (h + 1) * (1 - r ** h) / ((1 + x) * (1 + r ** (h + 1)))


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
            assert all(abs(r.lean_sum) == 2 * abs(closing_charge(p, q, r.family)) for r in table), (p, q)
            assert all(sum(r.family == a for r in table) == gcd(p, q) for a in (2, 4)), (p, q)
            published = tang_jaric_bound(p, q)
            assert all(abs(x - abs(y) / 2) < 1e-9 for x, y in zip(published, d)), (p, q, published)
            cells += 1
    print(f"{cells} cells (P, Q), P up to {limit}: tiles 4P^2+6PQ+Q^2, lean sums and lowest energy 2|P^2-PQ-Q^2| confirmed")
    print("  the charge of every ribbon follows from its closing period; Tang and Jaric's Eq. 3.3 gives the same bound")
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
