"""M6: one run of a schedule on the compiled sampler, and the pieces around it.

``anneal`` carries a schedule out stage by stage. Time is the sampler's count of attempts.
The temperature changes only at the attempt numbers of ``Schedule.boundaries``; readings
are taken only at attempt numbers given beforehand. The attempt at which the energy first
reaches the target is recorded at the flip where it happens (the compiled run stops there
and is then continued), so a healing time does not depend on how often anything is read.
A run cut in pieces this way makes the same moves as an uncut run (tested).

Starts: the ideal cell, its half-turn image, or either after a number of sweeps at infinite
temperature ("hot"). Regions: ``disc_zone`` marks the vertices of a disc for a stage that
heats only them.
"""

from __future__ import annotations

import math

import numpy as np

from ..lattice.arguments import whole
from ..lattice.state import E_PAR
from ..measures.perp import _half_planes, cell_matrix, window_polygons
from ..sampler.fast import FastSampler

LOWEST_PERIODIC = 2     # lowest energy of a Tang-Jaric cell in the four-level model (M5)


def make_sampler(state, seed, hot_sweeps=0):
    """A compiled sampler on ``state``; with ``hot_sweeps`` it is first run that many sweeps
    at beta = 0, and its attempt counter then starts again from zero."""
    sampler = FastSampler(state, 0.0, seed=seed)
    if hot_sweeps:
        sampler.run(hot_sweeps)
        sampler.attempts = 0
        sampler._counts[:] = 0
    return sampler


def disc_zone(sampler, fraction, centre_slot=0):
    """Zone array (0 outside, 1 inside) marking the round(fraction * N) vertices nearest to
    vertex ``centre_slot``, distances taken to the nearest periodic image. A vertex keeps its
    slot when it flips and moves by less than two edge lengths, so the disc stays a disc."""
    n = sampler.n
    count = int(round(fraction * n))
    if not 0 <= count <= n:
        raise ValueError("fraction must lie between 0 and 1.")
    r = np.array(cell_matrix(sampler.periods), dtype=float)        # columns = the two periods
    pos = sampler.coord.astype(float) @ np.array(E_PAR)
    rel = pos - pos[centre_slot]
    frac = np.linalg.solve(r, rel.T).T
    frac -= np.round(frac)
    best = None
    for a in (-1, 0, 1):                 # the nearest image need not be the reduced one in a skew cell
        for b in (-1, 0, 1):
            d = np.hypot(*((frac + (a, b)) @ r.T).T)
            best = d if best is None else np.minimum(best, d)
    zone = np.zeros(n, dtype=np.int32)
    zone[np.argsort(best, kind="stable")[:count]] = 1
    return zone


class WindowCounter:
    """Number of vertices outside their window with the window at the mean of h~ (M2's
    ``window_report(state, "mean")["outside"]``, on the arrays of the compiled sampler)."""

    def __init__(self, sampler):
        polygons = window_polygons([tuple(c) for c in sampler._columns])
        self.planes = {k: np.array([[nx, ny, c] for nx, ny, c in _half_planes(p)]) for k, p in polygons.items()}

    def outside(self, sampler, eps=1e-9):
        h = sampler.perp()
        h = h - h.mean(axis=0)
        count = 0
        for k, planes in self.planes.items():
            pts = h[sampler.idx == k]
            if len(pts):
                excess = (pts @ planes[:, :2].T - planes[:, 2]).max(axis=1)
                count += int((excess > eps).sum())
        return count


def anneal(sampler, schedule, target=LOWEST_PERIODIC, rule="metropolis", zone=None, readings=(),
           observe=None):
    """Carry ``schedule`` out on ``sampler``, starting at its present attempt count.

    target    energy that counts as healed (None: no first-passage time is taken).
    rule      "metropolis" or "heat_bath".
    zone      per-vertex zone array for stages that have a ``hot_beta``.
    readings  attempt numbers, counted from the start of the schedule, at which
              ``observe(sampler)`` is called; its results are returned in order. A reading at
              attempt t sees the state after t attempts. 0 reads the start.

    Returns a dict: ``first_passage`` (attempts from the start of the schedule to the flip
    that first brought the energy to the target or below; 0 if it starts there; None if it
    never happened), ``first_passage_moves`` (accepted moves up to and including that flip:
    the clock of Bodini, Fernique and Regnault, who count flips made), ``stage_energy``
    (energy at the end of each stage), ``final_energy``, ``attempts`` (length of the
    schedule), ``moves`` (accepted moves in the whole schedule), ``observed``.
    """
    n = sampler.n
    start = sampler.attempts
    bounds = schedule.boundaries(n)
    total = bounds[-1] if bounds else 0
    readings = sorted(whole(t, "reading", low=None) for t in readings)
    if readings and (readings[0] < 0 or readings[-1] > total):
        raise ValueError("A reading lies outside the schedule.")
    first = 0 if (target is not None and sampler.energy <= target) else None
    first_moves = 0 if first == 0 else None
    moves_at_start = sampler.counts["ACCEPTED"]
    observed, stage_energy = [], []
    r = 0
    while r < len(readings) and readings[r] == 0:
        observed.append(observe(sampler))
        r += 1
    stage_start = 0
    for stage, stage_end in zip(schedule.stages, bounds):
        if stage.hot_beta is not None:
            if zone is None:
                raise ValueError("A stage with hot_beta needs a zone.")
            kwargs = {"betas": [stage.beta, stage.hot_beta], "zone": zone}
        else:
            kwargs = {"betas": [stage.beta]}
        now = stage_start
        while now < stage_end:
            stop = readings[r] if r < len(readings) and readings[r] < stage_end else stage_end
            while now < stop:
                watching = target is not None and first is None
                before = sampler.attempts
                hit = sampler.run_general(stop - now, rule=rule, target=target if watching else None, **kwargs)
                now += sampler.attempts - before
                if watching and hit:
                    first = sampler.attempts - start
                    first_moves = sampler.counts["ACCEPTED"] - moves_at_start
            while r < len(readings) and readings[r] == now:
                observed.append(observe(sampler))
                r += 1
        stage_energy.append(sampler.energy)
        stage_start = stage_end
    return {"first_passage": first, "first_passage_moves": first_moves, "stage_energy": stage_energy,
            "final_energy": sampler.energy, "attempts": total,
            "moves": sampler.counts["ACCEPTED"] - moves_at_start, "observed": observed}


__all__ = ["LOWEST_PERIODIC", "WindowCounter", "anneal", "disc_zone", "make_sampler"]
