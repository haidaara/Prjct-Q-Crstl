"""An exact calculation for a small cell whose temperature depends on place and time.

Every tiling that flips can reach from the ideal one is listed with its absolute tiles (with a
pinned strip two tilings that differ by a shift are different states). The rules are written
again here in Python from M1 (flips), M3 (energy) and the formula of the profile, without the
kernel: which vertex is picked, what the flip costs, where its hexagon is, what the
temperature is there and then. The probability of every state is then carried forward attempt
by attempt, with no random number.
"""
import math

import numpy as np

from src.energy.matching_rules import MatchingRuleEnergy
from src.lattice.state import E_PAR, FlipStatus

E = np.array(E_PAR)


def beta_formula(profile, height, y, time):
    """The profile as the design note states it."""
    if profile.kind == 0:
        return profile.cold
    if profile.kind == 1:
        x = 1.0 if profile.ramp == 0 else time / profile.ramp
    else:
        front = profile.start + profile.speed * time
        if profile.ramp == 0:
            x = 1.0 if y <= front else 0.0
        else:
            x = (front + profile.ramp - y) / profile.ramp
    return profile.hot + (profile.cold - profile.hot) * min(1.0, max(0.0, x))


class Listing:
    """All states, their energies, and all moves (from, to, cost, distance of the hexagon
    centre from the seed line)."""

    def __init__(self, state, frozen_labels, normal, height):
        energy = MatchingRuleEnergy.four_level()
        start = state.copy()
        names = {frozenset(start.face_set()): 0}
        states, self.energies = [start], [energy.total(start)]
        moves, places = [], []
        k = 0
        while k < len(states):
            here = states[k]
            for c in list(here.vert_tiles):
                if c in frozen_labels or here.can_flip(c) is not FlipStatus.DONE:
                    continue
                tiles = sorted(here.vert_tiles[c])
                centre = hexagon_centre(here, c, tiles)
                there = here.copy()
                there.flip(c)
                name = frozenset(there.face_set())
                if name not in names:
                    names[name] = len(states)
                    states.append(there)
                    self.energies.append(energy.total(there))
                s = float(centre @ normal)
                y = abs(s - height * math.floor(s / height + 0.5))
                moves.append((k, names[name], self.energies[names[name]] - self.energies[k], y))
                places.append(centre)
            states[k] = None                     # free the memory, the name is enough
            k += 1
        self.n_states = len(states)
        self.energies = np.array(self.energies, dtype=float)
        a = np.array(moves)
        self.centres = np.array(places)
        self.src, self.dst = a[:, 0].astype(int), a[:, 1].astype(int)
        self.cost, self.y = a[:, 2], a[:, 3]
        self.height = height

    def rates(self, profile, time, n, heat_bath=False):
        values = {y: beta_formula(profile, self.height, y, time) for y in np.unique(self.y)}
        beta = np.array([values[y] for y in self.y])
        if heat_bath:
            return 1.0 / (1.0 + np.exp(beta * self.cost)) / n
        return np.minimum(1.0, np.exp(-beta * self.cost)) / n

    def step(self, p, rate):
        flow = p[self.src] * rate
        return p + np.bincount(self.dst, flow, len(p)) - np.bincount(self.src, flow, len(p))


def hexagon_centre(state, c, tiles):
    """Centre of the hexagon round c, from the centres of its three tiles, each taken in the
    image that touches c."""
    total = np.zeros(2)
    at = np.array(c, dtype=float) @ E
    for t in tiles:
        base, i, j = state.face(t)
        steps = [(0, 0), (1, 0), (0, 1), (1, 1)]
        which = [k for k, corner in enumerate(state.corners_of(base, i, j)) if corner == c]
        assert len(which) == 1
        si, sj = steps[which[0]]
        total += at - si * E[i] - sj * E[j] + 0.5 * (E[i] + E[j])
    # the three tile centres lie round the vertex; the hexagon centre is c + (sum of its three
    # edges) / 2, and the tile centres are c + (pairs of them) / 2: their sum is 3c + that sum
    return at + (total - 3 * at) / 2
