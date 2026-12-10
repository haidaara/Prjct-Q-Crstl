"""Model choice pilot: the four-level (four-vertex) model of Tang and Jaric at a fixed temperature.

Small and throwaway, as the plan asks. It sits on the M1 geometry core (src/lattice) and adds
only what the pilot needs:

* the energy: number of reversed single-arrow pairs (Tang and Jaric 1990, Sec. III A and
  VI D: eps_SS = 1, the other two energies infinite), counted without arrows as in
  ``checks.single_arrow_violations`` (de Bruijn 1981, lemma before Theorem 5.1);
* the Monte Carlo move of their Sec. VI A: pick one vertex uniformly among ALL vertices; if it
  is the centre of a hexagon whose flip is allowed, flip it with probability
  min(1, exp(-beta dE)) (their Eq. 6.1). One sweep = as many picks as there are vertices;
* the blocking error estimate of Flyvbjerg and Petersen (J. Chem. Phys. 91, 461 (1989), Sec. IV).

The energy model proper is M3 and the sampler proper is M4. Nothing here is meant to be kept.
"""

from __future__ import annotations

import math
import random
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.lattice.checks import corner_angle  # noqa: E402
from src.lattice.state import FlipStatus  # noqa: E402

DONE = FlipStatus.DONE


def edge_violated(state, low, family):
    """True when the edge (low, family) is a reversed single-arrow pair.

    Only an edge between an index-2 and an index-3 vertex with a tile on both sides can be
    one. It is violated when its two tiles disagree (one acute, one obtuse) at the same end.
    """
    tiles = state.edge_tiles[(low, family)]
    if len(tiles) != 2 or sum(low) + state.index_offset != 2:
        return False
    a, b = tiles
    ka = state.tile_corners[a].index(low)
    kb = state.tile_corners[b].index(low)
    acute_a = corner_angle(state.tile_i[a], state.tile_j[a], 1 - 2 * (ka & 1), 1 - (ka & 2)) < 2.5
    acute_b = corner_angle(state.tile_i[b], state.tile_j[b], 1 - 2 * (kb & 1), 1 - (kb & 2)) < 2.5
    return acute_a != acute_b


def total_energy(state):
    """Full recount over every edge of the tiling."""
    return sum(1 for (low, family) in state.edge_tiles if edge_violated(state, low, family))


def _local_energy(state, tiles):
    """Violations on the edges of the given tiles (the nine edges of a hexagon)."""
    edges = set()
    corners, ti, tj = state.tile_corners, state.tile_i, state.tile_j
    for s in tiles:
        c, i, j = corners[s], ti[s], tj[s]
        edges.add((c[0], i))
        edges.add((c[0], j))
        edges.add((c[2], i))
        edges.add((c[1], j))
    return sum(1 for (low, family) in edges if edge_violated(state, low, family))


def flip_energy_change(state, c):
    """(status, dE, new centre) of the flip at c; the state is left as it was.

    A flip changes the three tiles of the hexagon and removes its centre vertex; the index of
    every other vertex stays. So only the six outline edges and the three inner edges can
    change their state, and dE is the difference of the two local counts.
    """
    status, plan = state.flip_plan(c)
    if status is not DONE:
        return status, None, None
    before = _local_energy(state, plan[0])
    state.apply_plan(c, plan)
    after = _local_energy(state, plan[0])
    back = state.flip_plan(plan[2])
    state.apply_plan(plan[2], back[1])
    return status, after - before, plan[2]


class FourLevelSampler:
    """Metropolis sampler with uniform picks over all vertices (Tang and Jaric Sec. VI A)."""

    def __init__(self, state, beta, seed):
        self.state = state
        self.beta = float(beta)
        self.rng = random.Random(seed)
        self.energy = total_energy(state)
        self.counts = Counter()
        # Acceptance probabilities for dE = 1 .. 12 (dE is a small integer).
        self._boltz = [1.0] + [math.exp(-self.beta * d) for d in range(1, 13)]

    def pick(self):
        """One basic move. Returns the outcome as a short string (also counted)."""
        state = self.state
        slots = state.slot_vert
        c = slots[self.rng.randrange(len(slots))]
        status, plan = state.flip_plan(c)
        if status is not DONE:
            name = status.name
            self.counts[name] += 1
            return name
        tiles = plan[0]
        before = _local_energy(state, tiles)
        state.apply_plan(c, plan)
        d = _local_energy(state, tiles) - before
        if d > 0 and self.rng.random() >= self._boltz[d]:
            back = state.flip_plan(plan[2])
            state.apply_plan(plan[2], back[1])
            self.counts["THERMAL"] += 1
            return "THERMAL"
        self.energy += d
        self.counts["ACCEPTED"] += 1
        return "ACCEPTED"

    def sweep(self):
        for _ in range(len(self.state.slot_vert)):
            self.pick()

    def run(self, sweeps):
        """Run and return the energy after each sweep (rejected picks included in the clock)."""
        out = [0] * sweeps
        for k in range(sweeps):
            self.sweep()
            out[k] = self.energy
        return out


def blocking(series):
    """Flyvbjerg-Petersen blocking of a correlated series.

    Returns (mean, error, plateau_found, table). table holds, per halving level, the number
    of blocks n', the estimate sqrt(c0/(n'-1)) of the error of the mean, and the uncertainty
    of that estimate (their Eq. 28). The error reported is the first level whose estimate is
    not exceeded, beyond its own uncertainty, by any later level with at least 16 blocks; if
    there is none, the largest estimate is returned and plateau_found is False (a lower bound).
    """
    x = [float(v) for v in series]
    mean = sum(x) / len(x)
    table = []
    while len(x) >= 2:
        n = len(x)
        m = sum(x) / n
        c0 = sum((v - m) ** 2 for v in x) / n
        est = math.sqrt(c0 / (n - 1))
        table.append((n, est, est / math.sqrt(2 * (n - 1))))
        if n % 2:
            x = x[:-1]
        x = [(x[k] + x[k + 1]) / 2 for k in range(0, len(x), 2)]
    usable = [row for row in table if row[0] >= 16]
    for k, (n, est, unc) in enumerate(usable):
        if all(later[1] <= est + unc + later[2] for later in usable[k + 1:]):
            found = k < len(usable) - 1
            return mean, est, found, table
    best = max(row[1] for row in table)
    return mean, best, False, table


def scramble(state, sweeps, seed):
    """Infinite-temperature start: beta = 0 moves of the same model."""
    sampler = FourLevelSampler(state, 0.0, seed)
    sampler.run(sweeps)
    return sampler.energy
