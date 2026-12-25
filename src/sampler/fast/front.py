"""M8: the compiled sampler with a temperature that depends on place and time
(``kernel_front.c``): a cold front that moves through the cell, its matched uniform cooling,
and a pinned strip as the seed.

``FrontSampler`` is a ``FastSampler`` (same state arrays, streams, moves and measures) whose
moves go through ``run_profile``. With a flat profile and no seed strip it repeats
``FastSampler.run_general`` move for move (tested).

Geometry. The front line runs along the first period u of the cell. ``height`` is the
extent of the cell across it, ``breadth`` the length of u. ``across(points)`` is the distance
from the seed line s = 0, round the cell, between 0 and height / 2: two mirror fronts run
outward from the seed line and meet at height / 2.

Time in a profile is counted in sweeps from the start of that profile (``begin``).
"""

from __future__ import annotations

import ctypes
import hashlib
import math
import numbers
from collections import namedtuple
from pathlib import Path

import numpy as np

from ...lattice.arguments import WrongType, temperature, whole
from ...lattice.obstacles import tile_centres
from . import MAX_DELTA, SOURCE as BASE_SOURCE, FastSampler, build_library

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "kernel_front.c"
_LIB = None
N_COUNTS = 4 + 2 * MAX_DELTA + 1 + 1

# kind: number in the kernel; start, speed, ramp, hot, cold: see kernel_front.c
Profile = namedtuple("Profile", "kind start speed ramp hot cold")


def _number(value, name):
    """A finite real number as a float; text and bool are refused, not converted."""
    if isinstance(value, (bool, np.bool_)) or not isinstance(value, numbers.Real):
        raise WrongType(f"{name} must be a number, not {value!r}.")
    if not math.isfinite(value):
        raise ValueError(f"{name} = {value}: it must be finite.")
    return float(value)


def flat(beta):
    """One temperature everywhere (math.inf allowed)."""
    return Profile(0, 0.0, 0.0, 0.0, 0.0, temperature(beta))


def uniform_ramp(cold, duration, hot=0.0):
    """The whole cell cooled together, linearly in beta from ``hot`` to ``cold`` in
    ``duration`` sweeps, then held. Duration 0 is an instant quench."""
    return _checked(Profile(1, 0.0, 0.0, duration, hot, cold))


def moving_front(cold, speed, ramp, start, hot=0.0):
    """Two mirror fronts: beta = ``cold`` up to the distance Y = start + speed * time from the
    seed line, ``hot`` from Y + ramp on, linear in between. ``speed`` in edge lengths per
    sweep. A place at distance y is cooled during ramp / speed sweeps, like the cell under
    ``uniform_ramp(cold, ramp / speed)``."""
    return _checked(Profile(2, start, speed, ramp, hot, cold))


def _checked(p):
    start, speed, ramp = _number(p.start, "start"), _number(p.speed, "speed"), _number(p.ramp, "ramp")
    hot, cold = temperature(p.hot, "hot"), temperature(p.cold, "cold")
    if not math.isfinite(hot) or not math.isfinite(cold):
        raise ValueError("hot and cold must be finite here; use flat(math.inf) for zero temperature.")
    if ramp < 0 or speed < 0:
        raise ValueError("speed and ramp must be zero or positive.")
    return Profile(p.kind, start, speed, ramp, hot, cold)


def library():
    global _LIB
    if _LIB is None:
        # kernel_front.c includes kernel.c, so the name of the library carries both versions
        base = hashlib.sha256(BASE_SOURCE.read_bytes()).hexdigest()[:8]
        lib = ctypes.CDLL(str(build_library(SOURCE, f"kernel_front-{base}", "-lm")))
        i32 = np.ctypeslib.ndpointer(np.int32, flags="C_CONTIGUOUS")
        u64 = np.ctypeslib.ndpointer(np.uint64, flags="C_CONTIGUOUS")
        i64 = np.ctypeslib.ndpointer(np.int64, flags="C_CONTIGUOUS")
        f64 = np.ctypeslib.ndpointer(np.float64, flags="C_CONTIGUOUS")
        ll, ci = ctypes.c_longlong, ctypes.c_int
        lib.qc8_run.argtypes = [ci, i32, i32, i32, i32, ci, f64, ci, ll, ll, u64, u64, i64, ll]
        lib.qc8_run.restype = ll
        lib.qc8_beta.argtypes = [i32, i32, i32, ci, ci, f64, ctypes.c_double]
        lib.qc8_beta.restype = ctypes.c_double
        lib.qc8_bad_edges.argtypes = [ci, i32, i32, i32, ci]
        lib.qc8_bad_edges.restype = ci
        _LIB = lib
    return _LIB


class FrontSampler(FastSampler):
    """Four-level model on a periodic cell with a space- and time-dependent temperature.

    ``seed_strip``: tiles whose centre lies within this distance of the seed line are pinned
    (every corner of such a tile is frozen). 0 pins nothing.
    """

    name = "compiled uniform-pick Metropolis with a moving temperature profile"

    def __init__(self, state, beta=0.0, seed=0, seed_strip=0.0, rule="metropolis"):
        super().__init__(state, beta, seed=seed)
        if rule not in ("metropolis", "heat_bath"):
            raise ValueError(f"Unknown acceptance rule {rule!r}.")
        self.rule = rule
        self._front = library()
        u, v = (np.array(p, dtype=float) @ self._epar for p in self.periods)
        self.breadth = float(np.hypot(*u))
        normal = np.array([-u[1], u[0]]) / self.breadth
        self.height = float(abs(v @ normal))
        self.axis = self._epar @ normal
        self.seed_strip = _number(seed_strip, "seed_strip")
        if not 0 <= self.seed_strip < self.height / 2:
            raise ValueError("seed_strip must be zero or positive and leave room for the fronts.")
        self.frozen = np.zeros(self.n, dtype=np.int32)
        if self.seed_strip > 0:
            slot = {v: k for k, v in enumerate(state.slot_vert)}
            centre = np.abs(self._wrap(np.array(tile_centres(state)) @ normal))
            for t in np.nonzero(centre <= self.seed_strip)[0]:
                for corner in state.corners_of(*state.face(int(t))):
                    self.frozen[slot[state.canonical(corner)]] = 1
        self._counts = np.zeros(N_COUNTS, dtype=np.int64)
        self._begin = 0

    # -- place
    def _wrap(self, s):
        return s - self.height * np.floor(s / self.height + 0.5)

    def signed_across(self, labels=None):
        """Signed distance from the seed line, -height/2 to height/2, of the vertices (or of
        the 5-component labels given)."""
        labels = self.coord if labels is None else np.asarray(labels, dtype=float)
        return self._wrap(labels @ self.axis)

    def across(self, labels=None):
        return np.abs(self.signed_across(labels))

    # -- runs
    def _vector(self, profile):
        return np.array([*self.axis, self.height, *profile[1:]], dtype=np.float64)

    def begin(self):
        """Set the clock of the next profile to zero."""
        self._begin = self.attempts

    def run_profile(self, attempts, profile):
        attempts = self._attempts(attempts)
        self.energy = int(self._front.qc8_run(
            self.n, self.nb, self.idx, self.coord, self.frozen, profile.kind, self._vector(profile),
            int(self.rule == "heat_bath"), self.attempts - self._begin, attempts, self.pick, self.accept,
            self._counts, self.energy))
        self.attempts += attempts

    def run_to(self, sweeps, profile):
        """Go on under ``profile`` until its clock stands at ``sweeps`` (rounded to a whole
        number of attempts)."""
        target = self._begin + int(round(_number(sweeps, "sweeps") * self.n))
        self.run_profile(target - self.attempts, profile)

    def run_attempts(self, attempts):
        self.run_profile(attempts, flat(self.beta))

    def run_general(self, *args, **kwargs):
        raise NotImplementedError("FrontSampler runs through run_profile, run_attempts and run.")

    def _flip(self, slot, apply):
        if 0 <= whole(slot, "slot", low=None) < self.n and self.frozen[slot]:
            return "PINNED"
        return super()._flip(slot, apply)

    @property
    def counts(self):
        return {**super().counts, "PINNED": int(self._counts[-1])}

    def flip_beta(self, slot, profile, time=0.0):
        """Inverse temperature the flip at ``slot`` would read at this time of the profile, or
        None if there is no allowed flip."""
        b = float(self._front.qc8_beta(self.nb, self.idx, self.coord, whole(slot, "slot", high=self.n),
                                       profile.kind, self._vector(profile), float(time)))
        return None if b < 0 else b

    # -- measures
    def bad_edges(self):
        """Mismatched edges as rows (vertex slot, family); the edge runs along +e_family."""
        out = np.zeros((max(self.energy, 1), 2), dtype=np.int32)
        count = self._front.qc8_bad_edges(self.n, self.nb, self.idx, out, len(out))
        if count != self.energy:
            raise AssertionError(f"{count} mismatched edges found, energy {self.energy}.")
        return out[:count]

    def mismatches_across(self):
        """Distance from the seed line of the midpoint of every mismatched edge."""
        e = self.bad_edges()
        return np.abs(self._wrap(self.coord[e[:, 0]] @ self.axis + 0.5 * self.axis[e[:, 1]]))

    def snapshot(self):
        return {**super().snapshot(), "begin": self._begin}

    def restore(self, snap):
        super().restore(snap)
        self._begin = int(snap["begin"])


__all__ = ["FrontSampler", "Profile", "flat", "library", "moving_front", "uniform_ramp"]
