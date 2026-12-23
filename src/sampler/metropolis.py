"""M4: the plain Metropolis sampler with a uniform pick over all vertices.

The move of Tang and Jaric (PRB 41, 4524 (1990), Sec. VI A, Eq. 6.1): pick one vertex uniformly
from the full vertex list; if it is the centre of a hexagon whose flip is allowed, flip it
with probability min(1, exp(-beta dE)); otherwise nothing happens. One sweep is N attempts, N
being the number of vertices (their p. 4538).

Why no correction is needed. The vertex list has the same length in every state (a flip
replaces one vertex by one vertex), and the flip at c is undone by the flip at the new centre
c'. So the move mu -> nu and its reverse are both picked with probability 1/N, and the
Metropolis acceptance alone gives detailed balance (Newman and Barkema, Eqs. 2.14-2.17 and
3.7). A pick that is not a hexagon, is pinned, or would leave the model changes nothing and is
a self-loop in both directions.

What an attempt is, as a transaction:
1. one number of the pick stream chooses the vertex;
2. the core says whether the flip is possible (``flip_plan``), the energy says what it costs;
3. only if the cost is positive, one number of the accept stream is drawn;
4. the flip is carried out by ``state.flip``, which decides afresh; then the counters move.
A refused move draws nothing more and changes nothing. If anything raises in between, both
streams are put back to where the attempt began (``Stream.rewind``) and no counter has moved,
so the attempt can be repeated on the same numbers.

The clock is ``attempts``. The core's ``flip_count`` is not used for anything here.
"""

from __future__ import annotations

import math

from ..lattice.arguments import need, temperature, whole
from ..lattice.checks import check_start
from ..lattice.json_io import from_native, to_native
from ..lattice.state import FlipStatus
from .classes import delta_function
from .streams import Stream

DONE = FlipStatus.DONE
INF = math.inf
OUTCOMES = ("ACCEPTED", "THERMAL", "NOT_THREEFOLD", "OPEN", "PINNED", "FORBIDDEN")
CHECKPOINT_FORMAT = "qcrstl-sampler-checkpoint"
CHECKPOINT_VERSION = 1


def validate_beta(beta):
    """beta = 1/T as a float; zero (infinite temperature) and math.inf (zero temperature) are
    allowed; negative values, NaN and anything that is not a real number are refused."""
    return temperature(beta)


def acceptance(beta, delta):
    """Metropolis acceptance probability min(1, exp(-beta delta))."""
    if delta <= 0:
        return 1.0
    if beta == INF:
        return 0.0
    return math.exp(-beta * delta)


def describe_energy(energy):
    """What a checkpoint stores about the rule in force."""
    out = {"name": getattr(energy, "name", type(energy).__name__),
           "convention": getattr(energy, "convention", None)}
    weights = getattr(energy, "weights", None)
    if weights is not None:
        out["weights"] = {k: ("inf" if v == INF else v) for k, v in weights.items()}
        out["source"] = getattr(energy, "source", None)
    return out


class MetropolisSampler:
    """Uniform-pick Metropolis dynamics on a TilingState with any M3 energy object."""

    name = "metropolis, uniform pick over all vertices (Tang and Jaric 1990, Eq. 6.1)"

    def __init__(self, state, energy, beta, seed=0, generator="mt19937"):
        check_start(state)
        self.state = state
        self.model = energy
        self.energy = energy.total(state)       # raises OutsideModel for a state outside the model
        if self.energy == INF:
            raise ValueError("The start state has infinite energy: it is outside the model.")
        self._delta = delta_function(energy)
        self.seed, self.generator = seed, generator
        self.pick_stream = Stream(seed, "pick", generator)
        self.accept_stream = Stream(seed, "accept", generator)
        self.attempts = 0
        self.counts = dict.fromkeys(OUTCOMES, 0)
        self.accepted_by_delta = {}
        self.last = None      # (vertex, outcome, delta, number drawn or None, new centre or None)
        self.set_beta(beta)

    # -- temperature
    def set_beta(self, beta):
        self.beta = validate_beta(beta)
        self._accept = {}

    # -- one attempt
    def step(self):
        """One attempt. Returns the outcome name; details are left in ``self.last``."""
        state = self.state
        picks, accepts = self.pick_stream, self.accept_stream
        picks.mark()
        accepts.mark()
        try:
            slots = state.slot_vert
            c = slots[picks.below(len(slots))]
            status, plan = state.flip_plan(c)
            if status is not DONE:
                outcome, delta, u, new_centre = status.name, None, None, None
            else:
                delta = self._delta(state, c, plan)
                u = new_centre = None
                if delta == INF:
                    outcome = "FORBIDDEN"
                else:
                    go = True
                    if delta > 0:
                        p = self._accept.get(delta)
                        if p is None:
                            p = self._accept[delta] = acceptance(self.beta, delta)
                        u = accepts.uniform()
                        go = u < p
                    if go:
                        done, new_centre = state.flip(c)
                        if done is not DONE:
                            raise RuntimeError(f"The core refused a planned flip at {c} ({done.name}).")
                        outcome = "ACCEPTED"
                    else:
                        outcome = "THERMAL"
        except Exception:
            picks.rewind()
            accepts.rewind()
            raise
        if outcome == "ACCEPTED":
            self.energy += delta
            self.accepted_by_delta[delta] = self.accepted_by_delta.get(delta, 0) + 1
        self.attempts += 1
        self.counts[outcome] += 1
        self.last = (c, outcome, delta, u, new_centre)
        return outcome

    def sweep(self):
        step = self.step
        for _ in range(len(self.state.slot_vert)):
            step()

    def run(self, sweeps, measure=None, every=1):
        """Run ``sweeps`` sweeps. Returns the series of ``measure(self)`` taken after every
        ``every``-th sweep (default: the energy)."""
        out = []
        n = len(self.state.slot_vert)
        sweeps, every = whole(sweeps, "sweeps"), whole(every, "every", low=1)
        whole(self.attempts + sweeps * n, "the clock after this run")
        step = self.step
        for k in range(1, sweeps + 1):
            for _ in range(n):
                step()
            if k % every == 0:
                out.append(self.energy if measure is None else measure(self))
        return out

    @property
    def sweeps(self):
        return self.attempts / len(self.state.slot_vert)

    def acceptance_rate(self):
        return self.counts["ACCEPTED"] / self.attempts if self.attempts else 0.0

    def verify(self):
        """Recount the energy from scratch and compare with the running total."""
        fresh = self.model.total(self.state)
        if fresh != self.energy:
            raise AssertionError(f"Running energy {self.energy} differs from a recount {fresh}.")
        return fresh

    # -- checkpoints
    def checkpoint(self):
        """Everything needed to continue this run: the state, the rule in force, the
        temperature, the clock, the counters and every random stream."""
        return {
            "format": CHECKPOINT_FORMAT, "version": CHECKPOINT_VERSION, "sampler": "metropolis",
            "beta": "inf" if self.beta == INF else self.beta,
            "energy_model": describe_energy(self.model), "energy": self.energy,
            "attempts": self.attempts, "counts": dict(self.counts),
            "accepted_by_delta": [[d, n] for d, n in sorted(self.accepted_by_delta.items())],
            "seed": repr(self.seed), "generator": self.generator,
            "streams": {"pick": self.pick_stream.save(), "accept": self.accept_stream.save()},
            "state": to_native(self.state),
        }

    @classmethod
    def restore(cls, data, energy):
        """Continue a run from ``checkpoint()``. ``energy`` must be the rule that was in force."""
        check_checkpoint(data, "metropolis", energy, ("attempts", "counts", "accepted_by_delta"), ("pick", "accept"))
        need(data["counts"], OUTCOMES, "The counters of the checkpoint")
        state, _ = from_native(data["state"])
        sampler = cls.__new__(cls)
        sampler.state, sampler.model = state, energy
        sampler.energy = energy.total(state)
        if sampler.energy != data["energy"]:
            raise ValueError("The stored energy does not match a recount of the stored state.")
        sampler._delta = delta_function(energy)
        sampler.seed, sampler.generator = data["seed"], data["generator"]
        sampler.pick_stream = Stream.load(data["streams"]["pick"])
        sampler.accept_stream = Stream.load(data["streams"]["accept"])
        sampler.attempts = data["attempts"]
        sampler.counts = dict(data["counts"])
        sampler.accepted_by_delta = {d: n for d, n in data["accepted_by_delta"]}
        sampler.last = None
        sampler.set_beta(INF if data["beta"] == "inf" else data["beta"])
        return sampler


def check_checkpoint(data, kind, energy, keys=(), streams=()):
    """Refuse what is not a complete checkpoint of this sampler and rule. ``keys`` and
    ``streams``: what this kind stores besides the fields all kinds have."""
    if data.get("format") != CHECKPOINT_FORMAT or data.get("version") != CHECKPOINT_VERSION:
        raise ValueError("Not a sampler checkpoint of a version this code reads.")
    if data.get("sampler") != kind:
        raise ValueError(f"This checkpoint belongs to a {data.get('sampler')!r} sampler, not {kind!r}.")
    need(data, ("beta", "energy_model", "energy", "seed", "generator", "streams", "state", *keys), "The checkpoint")
    need(data["streams"], streams, "The random streams of the checkpoint")
    if describe_energy(energy) != data["energy_model"]:
        raise ValueError("The energy given is not the rule that was in force at the checkpoint: "
                         f"{describe_energy(energy)} against {data['energy_model']}.")


__all__ = ["CHECKPOINT_FORMAT", "MetropolisSampler", "OUTCOMES", "acceptance", "check_checkpoint",
           "describe_energy", "validate_beta"]
