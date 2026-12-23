"""M4: the selection rule of the old engine, and its two textbook corrections.

The old engine picks uniformly among the F vertices that can flip now and applies the plain
Metropolis acceptance. F differs from state to state, so the selection is not symmetric:
mu -> nu is proposed with probability 1/F_mu and nu -> mu with 1/F_nu.

correction="none"      the old rule as it stands. The chain is reversible with respect to
                       F * exp(-beta E), not exp(-beta E): tilings with many flippable places
                       are visited too often, by exactly the factor F.
correction="hastings"  acceptance min(1, (F_old / F_new) exp(-beta dE)) (Newman and Barkema,
                       Eq. 2.17; Hastings 1970; Bodini, Fernique and Regnault for flips).
                       Samples exp(-beta E).
correction="weight"    the old rule, with every step weighted by 1/F in the clock and in all
                       averages (Newman and Barkema, Sec. 10.3.1). Averages are Boltzmann
                       averages, and the weighted clock runs like the uniform-pick clock.

This module exists to measure the bias and to show the cures. Production runs use
``MetropolisSampler`` and ``RejectionFreeSampler``.
"""

from __future__ import annotations

import math

from ..lattice.checks import check_start
from .classes import FlipClasses
from .metropolis import acceptance, validate_beta
from .streams import Stream

CORRECTIONS = ("none", "hastings", "weight")


class FlippablePickSampler:
    """Pick among the flippable vertices. One ``step`` is one proposal."""

    def __init__(self, state, energy, beta, seed=0, generator="mt19937", correction="none"):
        if correction not in CORRECTIONS:
            raise ValueError(f"Unknown correction {correction!r}; choose one of {CORRECTIONS}.")
        check_start(state)
        self.state, self.model, self.correction = state, energy, correction
        self.energy = energy.total(state)
        self.beta = validate_beta(beta)
        self.classes = FlipClasses(state, energy)
        self.pick_stream = Stream(seed, "pick", generator)
        self.accept_stream = Stream(seed, "accept", generator)
        self.proposals = 0
        self.accepted = 0

    def _pick(self):
        r = self.pick_stream.below(self.classes.total)
        for delta in sorted(self.classes.members):
            members = self.classes.members[delta]
            if r < len(members):
                return members[r], delta
            r -= len(members)
        raise RuntimeError("Empty class lists.")

    def step(self):
        """One proposal. Returns the weight of the state held BEFORE this proposal in a time
        average: 1, or 1/F for correction="weight". None when no flip is possible."""
        f_old = self.classes.total
        if f_old == 0:
            return None
        weight = 1.0 / f_old if self.correction == "weight" else 1.0
        vertex, delta = self._pick()
        self.proposals += 1
        if self.correction == "hastings":
            _, new_centre = self.classes.flip(vertex)
            f_new = self.classes.total
            p = min(1.0, (f_old / f_new) * math.exp(-self.beta * delta)) if self.beta != math.inf \
                else (0.0 if delta > 0 else min(1.0, f_old / f_new))
            if p < 1.0 and self.accept_stream.uniform() >= p:
                self.classes.flip(new_centre)      # undo
                return weight
        else:
            p = acceptance(self.beta, delta)
            if p < 1.0 and self.accept_stream.uniform() >= p:
                return weight
            self.classes.flip(vertex)
        self.energy += delta
        self.accepted += 1
        return weight


__all__ = ["CORRECTIONS", "FlippablePickSampler"]
