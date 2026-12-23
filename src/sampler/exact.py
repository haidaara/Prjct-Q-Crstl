"""M4: every state of a small system, and the exact table of transition probabilities.

``list_states`` follows allowed flips from a start state and lists every state they reach, with
its energy and, for every vertex whose flip is allowed, where that flip leads. On a periodic
cell states are named up to a shift of the whole tiling (``src/lattice/shift.py``). The list
is one flip-connected group; whether it is ALL states of the system is a separate question,
answered by a census made without flips (``scripts/m4``).

From the list the move rule gives the table of transition probabilities exactly:

uniform pick (the sampler of this project)
    P(mu -> nu) = (k / N) * min(1, x**dE),  x = exp(-beta), k = number of vertices of mu whose
    flip leads to nu, N = number of vertices. Picks that lead to the same state are added
    together. Every pick that changes nothing (no hexagon, open, pinned, forbidden, refused
    by temperature) stays on the diagonal.
flippable pick (the old engine)
    P(mu -> nu) = (k / F_mu) * min(1, x**dE), F_mu = number of allowed flips of mu; with the
    Hastings factor, min(1, (F_mu / F_nu) x**dE).

With x a ``Fraction`` every entry is an exact rational number, and detailed balance
w_mu P(mu -> nu) = w_nu P(nu -> mu) can be checked by arithmetic with no sampling and no
rounding. Energies must be integers for that (they are in the benchmark).
"""

from __future__ import annotations

import math
from collections import Counter, deque
from fractions import Fraction

from ..lattice.shift import has_finer_lattice, self_shifts, state_key
from ..lattice.state import FlipStatus, TilingState
from .classes import delta_function

DONE = FlipStatus.DONE
INF = math.inf


class Listing:
    """All states reached by flips from a start state. Index 0 is the start state."""

    _shifts = None             # filled by ``shifts`` when first asked for

    def __init__(self, start):
        self._periods = start.periods
        self._offset = start.index_offset
        self._range = start.index_range
        self._present = list(start.tile_present)
        self._pinned = list(start.tile_pinned)
        self._arrows = list(start.tile_arrow)
        self.n_vertices = start.n_vertices
        self.n_tiles = start.n_tiles
        self.keys = []
        self.index = {}
        self.faces = []        # per state: the face of every serial number
        self.energies = []
        self.moves = []        # per state: [(target state, energy change)], one entry per allowed flip
        self.blocked = []      # per state: Counter of the picks that change nothing, by reason

    def __len__(self):
        return len(self.keys)

    def state(self, i):
        """A fresh TilingState of state number i (pins, pores and stored arrows as at the start)."""
        new = TilingState(list(self.faces[i]), periods=self._periods, index_offset=self._offset,
                          present=self._present, pinned=self._pinned, arrows=self._arrows)
        new.index_range = self._range
        return new

    def levels(self):
        return dict(sorted(Counter(self.energies).items()))

    def flippable(self, i):
        return len(self.moves[i])

    def targets(self, i):
        """{target: (number of picks, energy change)} for state i."""
        out = {}
        for j, delta in self.moves[i]:
            k, d = out.get(j, (0, delta))
            if d != delta:
                raise AssertionError("Two flips between the same pair of states differ in energy.")
            out[j] = (k + 1, delta)
        return out

    # -- Boltzmann distribution
    def shifts(self):
        """Per state, the number k of shifts that carry the tiling onto itself
        (``self_shifts``). A state stands for all its shifted copies, and one with k > 1 has k
        times fewer of them, so its weight carries 1/k. All are 1 except on supercells."""
        if self._shifts is None:
            if self._periods is None or not has_finer_lattice(self._periods):
                self._shifts = [1] * len(self)
            else:
                self._shifts = [self_shifts(self.state(i)) for i in range(len(self))]
        return self._shifts

    def weights(self, x):
        """Unnormalised weights x**E / k (x = exp(-beta); a Fraction gives exact weights; k: see
        ``shifts``)."""
        e0 = min(self.energies)
        return [x ** (e - e0) if k == 1 else x ** (e - e0) / k for e, k in zip(self.energies, self.shifts())]

    def probabilities(self, beta):
        e0 = min(self.energies)
        w = [math.exp(-beta * (e - e0)) / k for e, k in zip(self.energies, self.shifts())]
        z = math.fsum(w)
        return [v / z for v in w]

    def mean(self, values, beta):
        """Exact Boltzmann average of a quantity given per state."""
        p = self.probabilities(beta)
        return math.fsum(a * b for a, b in zip(p, values))

    def level_probabilities(self, beta):
        p = self.probabilities(beta)
        out = {}
        for e, v in zip(self.energies, p):
            out[e] = out.get(e, 0.0) + v
        return dict(sorted(out.items()))

    def mean_energy(self, beta):
        return self.mean(self.energies, beta)

    def energy_variance(self, beta):
        m = self.mean_energy(beta)
        return self.mean([(e - m) ** 2 for e in self.energies], beta)


def list_states(start, energy, limit=500_000):
    """Breadth-first listing of the states that allowed flips reach from ``start``.

    The energy of each new state is carried along by the local change of the flip; whenever
    a flip leads to a state already listed, the carried energy is compared with the listed
    one (AssertionError on a clash: the energy would not be a function of the state).
    """
    if start.rule is not None:
        raise ValueError("States with a rule hook are not listed.")
    delta_of = delta_function(energy)
    listing = Listing(start)

    def add(state, e):
        key = state_key(state)
        listing.index[key] = len(listing.keys)
        listing.keys.append(key)
        listing.faces.append(tuple(state.face(t) for t in range(len(state.tile_base))))
        listing.energies.append(e)
        listing.moves.append(None)
        listing.blocked.append(None)
        return len(listing.keys) - 1

    add(start, energy.total(start))
    queue = deque([0])
    while queue:
        i = queue.popleft()
        work = listing.state(i)
        here = listing.energies[i]
        moves, blocked = [], Counter()
        for vertex in list(work.slot_vert):
            status, plan = work.flip_plan(vertex)
            if status is not DONE:
                blocked[status.name] += 1
                continue
            delta = delta_of(work, vertex, plan)
            if delta == INF:
                blocked["FORBIDDEN"] += 1
                continue
            _, new_centre = work.flip(vertex)
            j = listing.index.get(state_key(work))
            if j is None:
                j = add(work, here + delta)
                queue.append(j)
                if len(listing.keys) > limit:
                    raise RuntimeError(f"More than {limit} states; the system is too large to list.")
            elif listing.energies[j] != here + delta:
                raise AssertionError("The energy carried along a flip disagrees with the listed one.")
            moves.append((j, delta))
            work.flip(new_centre)
        listing.moves[i] = moves
        listing.blocked[i] = blocked
    return listing


# ---------------------------------------------------------------------------- transition tables
def _power(x, delta):
    if delta <= 0:
        return 1
    if isinstance(x, Fraction) and delta != int(delta):
        raise ValueError("Exact tables need integer energy changes.")
    return x ** delta


def metropolis_table(listing, x):
    """Rows {target: probability} of the uniform-pick Metropolis chain, diagonal included."""
    n = listing.n_vertices
    one = Fraction(1) if isinstance(x, Fraction) else 1.0
    rows = []
    for i in range(len(listing)):
        row = {}
        for j, (k, delta) in listing.targets(i).items():
            if j == i:
                continue      # a flip that returns the same state is a pick that changes nothing
            row[j] = one * k * _power(x, delta) / n
        row[i] = one - sum(row.values())
        rows.append(row)
    return rows


def flippable_table(listing, x, hastings=False):
    """Rows of the chain that picks among the flippable vertices (the old engine's rule)."""
    one = Fraction(1) if isinstance(x, Fraction) else 1.0
    rows = []
    for i in range(len(listing)):
        f_i = listing.flippable(i)
        row = {}
        for j, (k, delta) in listing.targets(i).items():
            if j == i:
                continue
            a = _power(x, delta) if delta > 0 else (one / _power(x, -delta) if hastings else one)
            if hastings:
                # min(1, (F_i / F_j) x**dE), with x**dE allowed to exceed 1 before the minimum
                a = min(one, a * f_i / listing.flippable(j))
            row[j] = one * k * a / f_i
        row[i] = one - sum(row.values())
        rows.append(row)
    return rows


def detailed_balance_violations(rows, weights):
    """Pairs (i, j) with w_i P_ij != w_j P_ji. Empty for a reversible chain (exact with Fractions;
    with floats a relative tolerance of 1e-12 is used)."""
    exact = isinstance(weights[0], (Fraction, int))
    bad = []
    for i, row in enumerate(rows):
        for j, p in row.items():
            if j <= i:
                continue
            left, right = weights[i] * p, weights[j] * rows[j].get(i, 0)
            if (left != right) if exact else (abs(left - right) > 1e-12 * max(abs(left), abs(right))):
                bad.append((i, j))
        for j in row:
            if j < i and i not in rows[j]:
                bad.append((j, i))
    return bad


def stationarity_defect(rows, weights):
    """max over states of |sum_i w_i P_ij - w_j| (exactly 0 for a stationary weight vector)."""
    flow = [0 * weights[0] for _ in rows]
    for i, row in enumerate(rows):
        for j, p in row.items():
            flow[j] += weights[i] * p
    return max(abs(a - b) for a, b in zip(flow, weights))


def row_sum_defect(rows):
    return max(abs(sum(row.values()) - 1) for row in rows)


# ---------------------------------------------------------------------------- exact correlation time
def exact_tau_int(listing, beta, values, lag=None, tolerance=1e-13, max_terms=2_000_000):
    """Exact integrated autocorrelation time of a quantity in the uniform-pick Metropolis chain.

    The series is the quantity read every ``lag`` attempts (default: one sweep = N attempts).
    tau_int = 1/2 + sum over t >= 1 of rho(t), rho(t) = <f P^(lag t) f> / <f f>, f the quantity
    minus its Boltzmann mean and < > the Boltzmann average (Wolff 2004, Eq. 25, for one
    quantity). The sum is carried out term by term with the sparse table until the terms fall
    below ``tolerance`` of the total. Returns (tau_int in units of ``lag`` attempts, variance of
    the quantity, [rho(1), rho(2), ...] as far as summed). Needs NumPy.
    """
    import numpy as np

    lag = listing.n_vertices if lag is None else int(lag)
    x = math.exp(-beta)
    rows = metropolis_table(listing, x)
    src, dst, val = [], [], []
    for i, row in enumerate(rows):
        for j, p in row.items():
            src.append(i)
            dst.append(j)
            val.append(p)
    src, dst, val = np.array(src), np.array(dst), np.array(val, dtype=float)
    n = len(rows)
    p = np.array(listing.probabilities(beta))
    f = np.array(values, dtype=float)
    f = f - float(p @ f)
    variance = float(p @ (f * f))
    if variance == 0.0:
        return 0.5, 0.0, []

    def apply(v):                       # (P v)_i = sum_j P_ij v_j
        return np.bincount(src, weights=val * v[dst], minlength=n)

    rho, total, g = [], 0.0, f.copy()
    for _ in range(max_terms):
        for _ in range(lag):
            g = apply(g)
        r = float(p @ (f * g)) / variance
        rho.append(r)
        total += r
        if abs(r) < tolerance * max(1.0, abs(total)) and len(rho) > 8:
            break
    return 0.5 + total, variance, rho


__all__ = ["Listing", "detailed_balance_violations", "exact_tau_int", "flippable_table",
           "list_states", "metropolis_table", "row_sum_defect", "stationarity_defect"]
