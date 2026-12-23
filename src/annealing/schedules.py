"""M6: the schedule library.

A schedule is a list of stages. A stage holds the temperature fixed for a whole number of
sweeps; one sweep is N attempts, N the number of vertices (Tang and Jaric 1990, Eq. 6.1).
The temperature therefore changes only at attempt numbers that are known before the run
starts (``Schedule.boundaries``), which is the condition under which the law of the sampler
across a change of temperature was tested in M4 (exit test, part 11).

The "annealing schedule" in the sense of Kirkpatrick, Gelatt and Vecchi (1983) is exactly
this: the sequence of temperatures and the number of moves attempted at each.

A stage may carry a second temperature, ``hot_beta``, for the vertices of a region (see
``runner.disc_zone``); this is how a region is damaged while the rest stays cold.

beta = math.inf is zero temperature: with the Metropolis rule only moves that do not raise
the energy are made, the simplified process of Bodini, Fernique and Regnault with the clock
of a uniform pick.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from ..lattice.arguments import LARGEST, temperature, whole

MAX_STEPS = 1_000_000      # longest ramp


def _sweeps(value, name="total_sweeps"):
    return whole(value, name, high=LARGEST + 1)


@dataclass(frozen=True)
class Stage:
    beta: float
    sweeps: int
    hot_beta: float | None = None      # temperature of the vertices in zone 1, if any

    def __post_init__(self):
        _sweeps(self.sweeps, "sweeps")
        temperature(self.beta)
        if self.hot_beta is not None:
            temperature(self.hot_beta, "hot_beta")


@dataclass(frozen=True)
class Schedule:
    name: str
    stages: tuple

    @property
    def sweeps(self):
        return sum(s.sweeps for s in self.stages)

    def boundaries(self, n):
        """Attempt numbers, counted from the start of the schedule, at which each stage ends."""
        out, t = [], 0
        for s in self.stages:
            t += s.sweeps * n
            out.append(t)
        return out

    def then(self, other, name=None):
        return Schedule(name or f"{self.name} + {other.name}", self.stages + other.stages)

    def describe(self):
        def b(x):
            return "inf" if x == math.inf else f"{x:g}"
        return [[b(s.beta), s.sweeps] + ([b(s.hot_beta)] if s.hot_beta is not None else [])
                for s in self.stages]


def _ramp(steps, total):
    """Checked before the list of temperatures is built: two billion steps would fill the memory."""
    whole(steps, "steps", low=2, high=MAX_STEPS + 1)          # a ramp needs two steps or more
    _sweeps(total)


def _split(total, steps):
    """``total`` sweeps over ``steps`` stages, as evenly as whole numbers allow (the first
    stages get the extra sweeps)."""
    base, extra = divmod(_sweeps(total), whole(steps, "steps", low=1))
    return [base + (1 if k < extra else 0) for k in range(steps)]


def _finite(value, name):
    value = temperature(value, name)
    if value == math.inf:
        raise ValueError(f"{name} is infinite: a ramp cannot reach it in equal steps.")
    return value


def _above_zero(t_start, t_end, steps, total):
    _ramp(steps, total)
    out = _finite(t_start, "t_start"), _finite(t_end, "t_end")
    if min(out) <= 0:
        raise ValueError("A ramp in T needs temperatures above zero.")
    return out


def hold(beta, sweeps, name=None):
    """One temperature for ``sweeps`` sweeps."""
    return Schedule(name or f"hold beta {beta:g}", (Stage(temperature(beta), sweeps),))


def quench(sweeps, name="quench"):
    """Zero temperature for ``sweeps`` sweeps."""
    return Schedule(name, (Stage(math.inf, sweeps),))


def stepwise(betas, total_sweeps, name="stepwise"):
    """The given temperatures in order, the sweeps shared evenly among them."""
    betas = [temperature(b) for b in betas]
    return Schedule(name, tuple(Stage(b, s) for b, s in zip(betas, _split(total_sweeps, len(betas)))))


def linear_beta(beta_start, beta_end, steps, total_sweeps, name=None):
    """beta rises in equal steps from ``beta_start`` to ``beta_end`` (both included)."""
    _ramp(steps, total_sweeps)
    beta_start, beta_end = _finite(beta_start, "beta_start"), _finite(beta_end, "beta_end")
    betas = [beta_start + (beta_end - beta_start) * k / (steps - 1) for k in range(steps)]
    return stepwise(betas, total_sweeps, name or f"linear in beta {beta_start:g} to {beta_end:g}")


def linear_temperature(t_start, t_end, steps, total_sweeps, name=None):
    """T falls in equal steps from ``t_start`` to ``t_end`` (both included, both above zero)."""
    t_start, t_end = _above_zero(t_start, t_end, steps, total_sweeps)
    temps = [t_start + (t_end - t_start) * k / (steps - 1) for k in range(steps)]
    return stepwise([1.0 / t for t in temps], total_sweeps, name or f"linear in T {t_start:g} to {t_end:g}")


def geometric_temperature(t_start, t_end, steps, total_sweeps, name=None):
    """T falls by a constant factor per step from ``t_start`` to ``t_end`` (both included):
    the schedule of Kirkpatrick, Gelatt and Vecchi (their example uses the factor 0.9)."""
    t_start, t_end = _above_zero(t_start, t_end, steps, total_sweeps)
    ratio = (t_end / t_start) ** (1.0 / (steps - 1))
    temps = [t_start * ratio ** k for k in range(steps)]
    return stepwise([1.0 / t for t in temps], total_sweeps, name or f"geometric in T {t_start:g} to {t_end:g}")


TANG_JARIC_BETAS = tuple([0.25 * k for k in range(0, 11)] + [3.0, 3.5, 4.0])


def tang_jaric_cooling(sweeps_per_step=2000):
    """The temperatures of Tang and Jaric's four-vertex runs (p. 4539: beta = 4 to 2.5 in
    steps of 0.5 and 2.5 to 0 in steps of 0.25), taken in the cooling direction, with the
    same number of sweeps at each. Their heating runs waited 2,000 sweeps and then measured
    for 20,000 to 50,000 at each temperature."""
    return Schedule(f"Tang-Jaric temperatures, {sweeps_per_step} sweeps each",
                    tuple(Stage(b, sweeps_per_step) for b in TANG_JARIC_BETAS))


def damage(beta_hot, sweeps, beta_rest=None, name=None):
    """Heat for ``sweeps`` sweeps. Without ``beta_rest`` the whole sample is at ``beta_hot``;
    with it, only the vertices of zone 1 are, and the rest is held at ``beta_rest``."""
    if beta_rest is None:
        return Schedule(name or f"heat all to beta {beta_hot:g}", (Stage(temperature(beta_hot), sweeps),))
    return Schedule(name or f"heat region to beta {beta_hot:g}",
                    (Stage(temperature(beta_rest), sweeps, hot_beta=temperature(beta_hot)),))


__all__ = ["Schedule", "Stage", "TANG_JARIC_BETAS", "damage", "geometric_temperature", "hold",
           "linear_beta", "linear_temperature", "quench", "stepwise", "tang_jaric_cooling"]
