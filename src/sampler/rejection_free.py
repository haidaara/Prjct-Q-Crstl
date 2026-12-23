"""M4: the rejection-free form of the uniform-pick Metropolis dynamics.

Same Markov chain as ``MetropolisSampler``, without the attempts that change nothing. In a
state with n_d allowed flips of cost d, one Metropolis attempt moves the state with probability

    Q = (1/N) * sum over d of n_d * min(1, exp(-beta d)),        N = number of vertices.

The number m of attempts up to and including the first one that moves is geometric,
P(m) = (1 - Q)**(m - 1) * Q, with mean 1/Q, and that move is a flip of class d with probability
n_d min(1, exp(-beta d)) / (N Q), uniform inside the class (Bortz, Kalos and Lebowitz 1975,
Eq. 5 and Appendix B; Newman and Barkema, Sec. 2.4 and 10.3.2, in the discrete form). The
plain chain records the state it leaves m times: once on arrival and once for each of the
m - 1 attempts that changed nothing.

Two clocks (``clock=``):

* "geometric": m is drawn. The attempt number ``time`` is then an integer with exactly the
  law it has in a plain run, the state can be read at any attempt number (``advance``), and a
  rejection-free run and a plain run can be laid on one time axis. Use it wherever a time is
  measured (M6 to M9).
* "mean": nothing is drawn; a state gets the weight 1/Q, the expectation of m. Averages
  weighted this way have the same expectation as with the drawn count and less noise. Use it
  for equilibrium averages. ``time`` is then a float and is a mean, not a sample.

A change of temperature (``set_beta``) cuts the wait in progress: the geometric count has no
memory, so a fresh count drawn from the moment of the change with the new Q is exact.

In a state from which no flip is possible at this temperature (Q = 0, which needs beta = inf
or a state with no allowed flip) the chain stays for ever: ``step`` returns None.

Streams: "choice" (two numbers per move: the class, the member) and "clock" (one number per
move in the geometric clock, none in the mean clock), so both clocks visit the same states.
"""

from __future__ import annotations

import math
import warnings

from ..lattice.arguments import whole
from ..lattice.checks import check_start
from ..lattice.json_io import from_native, to_native
from .classes import FlipClasses
from .metropolis import (CHECKPOINT_FORMAT, CHECKPOINT_VERSION, acceptance, check_checkpoint,
                         describe_energy, validate_beta)
from .streams import Stream

INF = math.inf
CLOCKS = ("geometric", "mean")


class RejectionFreeSampler:
    """Every step is a flip; the clock counts the Metropolis attempts it stands for."""

    name = "rejection-free form of uniform-pick Metropolis (Bortz, Kalos and Lebowitz 1975)"

    def __init__(self, state, energy, beta, seed=0, generator="mt19937", clock="geometric"):
        if clock not in CLOCKS:
            raise ValueError(f"Unknown clock {clock!r}; choose one of {CLOCKS}.")
        check_start(state)
        self.state = state
        self.model = energy
        self.energy = energy.total(state)
        if self.energy == INF:
            raise ValueError("The start state has infinite energy: it is outside the model.")
        self.clock = clock
        self.classes = FlipClasses(state, energy)
        self.seed, self.generator = seed, generator
        self.choice_stream = Stream(seed, "choice", generator)
        self.clock_stream = Stream(seed, "clock", generator)
        self.time = 0 if clock == "geometric" else 0.0   # Metropolis attempts
        self.arrived = self.time                         # time at which the present state began
        self.moves = 0
        self.moves_by_delta = {}
        self._next = None                                # geometric clock: attempt of the next move
        self.set_beta(beta)

    # -- temperature and rates
    def set_beta(self, beta):
        self.beta = validate_beta(beta)
        self._accept = {}
        self._next = None            # the wait in progress is cut; a new one is drawn when needed

    def _weights(self):
        """[(delta, n_d * acceptance)] in increasing delta, and their sum."""
        accept = self._accept
        out, total = [], 0.0
        for delta in sorted(self.classes.members):
            n = len(self.classes.members[delta])
            if not n:
                continue
            p = accept.get(delta)
            if p is None:
                p = accept[delta] = acceptance(self.beta, delta)
            w = n * p
            if w > 0.0:
                out.append((delta, w))
                total += w
        return out, total

    def move_probability(self):
        """Q: the probability that one Metropolis attempt changes the present state."""
        return self._weights()[1] / len(self.state.slot_vert)

    def _draw_wait(self, q):
        """Geometric number of attempts (1, 2, ...) with success probability q."""
        if q >= 1.0:
            return 1
        u = 1.0 - self.clock_stream.uniform()          # in (0, 1]
        return 1 + int(math.log(u) / math.log1p(-q))

    # -- one move
    def step(self):
        """Carry out the next move. Returns (delta, weight) or None when the state is frozen.

        ``weight`` is the number of attempts the state just left was held for, counted from
        its arrival (or from the start of the run): the drawn count in the geometric clock,
        1/Q in the mean clock. It is the weight of that state in every time average.
        """
        choice, clock = self.choice_stream, self.clock_stream
        choice.mark()
        clock.mark()
        saved_next = self._next
        try:
            weights, total = self._weights()
            if total <= 0.0:
                return None
            q = total / len(self.state.slot_vert)
            if self.clock == "geometric":
                if self._next is None:
                    self._next = self.time + self._draw_wait(q)
                when = self._next
            else:
                when = self.time + 1.0 / q
            r = choice.uniform() * total
            chosen = weights[-1][0]
            for delta, w in weights:
                if r < w:
                    chosen = delta
                    break
                r -= w
            members = self.classes.members[chosen]
            vertex = members[choice.below(len(members))]
            delta, _ = self.classes.flip(vertex)
        except Exception:
            choice.rewind()
            clock.rewind()
            self._next = saved_next
            raise
        weight = when - self.arrived
        self.time = self.arrived = when
        self._next = None
        self.energy += delta
        self.moves += 1
        self.moves_by_delta[delta] = self.moves_by_delta.get(delta, 0) + 1
        return delta, weight

    def advance(self, attempts):
        """Geometric clock only: let ``attempts`` Metropolis attempts pass and stop there.

        Moves whose attempt number falls inside the interval are carried out; a wait that
        reaches beyond it stays pending. Returns the number of moves made.
        """
        if self.clock != "geometric":
            raise ValueError("Only the geometric clock has a state at a given attempt number.")
        target = whole(self.time + whole(attempts, "attempts"), "the clock after this run")
        made = 0
        while True:
            if self._next is None:
                q = self.move_probability()
                if q <= 0.0:
                    break
                self.clock_stream.mark()
                self._next = self.time + self._draw_wait(q)
            if self._next > target:
                break
            self.step()
            made += 1
        self.time = target
        return made

    def run(self, sweeps, measure=None, every=1):
        """Geometric clock: the series of ``measure(self)`` (default: the energy) after every
        ``every``-th sweep, on the same time grid as ``MetropolisSampler.run``."""
        n = len(self.state.slot_vert)
        sweeps, every = whole(sweeps, "sweeps"), whole(every, "every", low=1)
        whole(sweeps * n, "the number of attempts")
        out = []
        for k in range(1, sweeps + 1):
            self.advance(n)
            if k % every == 0:
                out.append(self.energy if measure is None else measure(self))
        return out

    def run_moves(self, moves, measure=None):
        """Carry out up to ``moves`` moves. Returns (values, weights): ``measure(self)``
        (default: the energy) of every state left, and the weight of that state. The time
        average of the quantity is sum(v * w) / sum(w). Stops early in a frozen state."""
        values, weights = [], []
        for _ in range(whole(moves, "moves")):
            value = self.energy if measure is None else measure(self)
            result = self.step()
            if result is None:
                break
            values.append(value)
            weights.append(result[1])
        return values, weights

    @property
    def sweeps(self):
        return self.time / len(self.state.slot_vert)

    def verify(self):
        fresh = self.model.total(self.state)
        if fresh != self.energy:
            raise AssertionError(f"Running energy {self.energy} differs from a recount {fresh}.")
        self.classes.check()
        return fresh

    # -- checkpoints
    def checkpoint(self):
        return {
            "format": CHECKPOINT_FORMAT, "version": CHECKPOINT_VERSION, "sampler": "rejection_free",
            "clock": self.clock, "beta": "inf" if self.beta == INF else self.beta,
            "energy_model": describe_energy(self.model), "energy": self.energy,
            "time": self.time, "arrived": self.arrived, "next": self._next, "moves": self.moves,
            "moves_by_delta": [[d, n] for d, n in sorted(self.moves_by_delta.items())],
            "seed": repr(self.seed), "generator": self.generator,
            "streams": {"choice": self.choice_stream.save(), "clock": self.clock_stream.save()},
            "classes": self.classes.save(), "table_order": self.classes.save_order(),
            "state": to_native(self.state),
        }

    @classmethod
    def restore(cls, data, energy):
        check_checkpoint(data, "rejection_free", energy, ("clock", "time", "arrived", "next", "moves", "moves_by_delta", "classes"),
                         ("choice", "clock"))
        state, _ = from_native(data["state"])
        sampler = cls.__new__(cls)
        sampler.state, sampler.model = state, energy
        sampler.energy = energy.total(state)
        if sampler.energy != data["energy"]:
            raise ValueError("The stored energy does not match a recount of the stored state.")
        sampler.clock = data["clock"]
        sampler.classes = FlipClasses(state, energy)
        fresh = {v: d for v, (d, _) in sampler.classes.where.items()}
        if "table_order" in data:
            sampler.classes.load_order(data["table_order"])
        else:
            warnings.warn("This checkpoint was written before 22 December 2026 and lacks the order of the "
                          "tables: the run continues correctly, but not on the path of the uncut run.",
                          stacklevel=2)
        sampler.classes.load(data["classes"])     # the stored order decides which member is drawn
        if {v: d for v, (d, _) in sampler.classes.where.items()} != fresh:
            raise ValueError("The stored class lists do not belong to the stored state.")
        sampler.seed, sampler.generator = data["seed"], data["generator"]
        sampler.choice_stream = Stream.load(data["streams"]["choice"])
        sampler.clock_stream = Stream.load(data["streams"]["clock"])
        sampler.time, sampler.arrived = data["time"], data["arrived"]
        sampler.moves = data["moves"]
        sampler.moves_by_delta = {d: n for d, n in data["moves_by_delta"]}
        sampler.set_beta(INF if data["beta"] == "inf" else data["beta"])
        sampler._next = data["next"]
        return sampler


__all__ = ["CLOCKS", "RejectionFreeSampler"]
