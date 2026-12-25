"""M9: the compiled sampler for a cold front that passes pores and pinned regions
(``kernel_arrival.c``).

``ArrivalSampler`` is an ``OpenSampler`` (pores, pins, open edges that cost nothing, the
rejection-free runs at one temperature, all measures) that can also run under a temperature that
depends on place and time. The place enters through an *arrival map* (``lattice/arrival.py``):
the length of the way a front has to go to reach it. The profiles are those of M8
(``front.flat``, ``uniform_ramp``, ``moving_front``) with that length in place of the distance
from the seed line. On a cell without a pore and with a straight map it repeats M8's
``FrontSampler`` move for move (tested).

The two ways of running share one clock and may follow one another: ``run_profile`` (attempt by
attempt, any profile) while the front moves, then ``set_beta`` and ``advance`` (rejection-free, the
same law) for the long relaxation behind it.
"""

from __future__ import annotations

import ctypes
import hashlib
import math
from pathlib import Path

import numpy as np

from ...lattice.arguments import whole
from ...lattice.state import PeriodReducer
from ...measures.forced import pieces
from . import MAX_DELTA, build_library
from .front import _number, flat, moving_front, uniform_ramp
from .open import SOURCE as BASE_SOURCE, OpenSampler

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "kernel_arrival.c"
_LIB = None


def library():
    global _LIB
    if _LIB is None:
        # kernel_arrival.c includes kernel_open.c, so the name of the library carries both versions
        base = hashlib.sha256(BASE_SOURCE.read_bytes()).hexdigest()[:8]
        lib = ctypes.CDLL(str(build_library(SOURCE, f"kernel_arrival-{base}", "-lm")))
        i32 = np.ctypeslib.ndpointer(np.int32, flags="C_CONTIGUOUS")
        u64 = np.ctypeslib.ndpointer(np.uint64, flags="C_CONTIGUOUS")
        i64 = np.ctypeslib.ndpointer(np.int64, flags="C_CONTIGUOUS")
        f64 = np.ctypeslib.ndpointer(np.float64, flags="C_CONTIGUOUS")
        ll, ci, real = ctypes.c_longlong, ctypes.c_int, ctypes.c_double
        lib.qc9_run.argtypes = [ci, i32, i32, i32, i32, i32, ci, f64, f64, ci, ci, ci, ll, ll, u64, u64, i64, i64, ll]
        lib.qc9_run.restype = ll
        pll = ctypes.POINTER(ll)
        lib.qc9_advance.argtypes = [ci, i32, i32, i32, i32, i32, i32, ci, f64, i32, i32, i32, i32,
                                    pll, ll, u64, u64, i64, i64, pll, ll]
        lib.qc9_advance.restype = ci
        lib.qc9_beta.argtypes = [ci, i32, i32, i32, i32, i32, ci, ci, f64, f64, ci, ci, real, f64]
        lib.qc9_beta.restype = ci
        lib.qc9_arrival.argtypes = [ci, f64, f64, ci, ci, f64]
        lib.qc9_arrival.restype = None
        _LIB = lib
    return _LIB


class ArrivalSampler(OpenSampler):
    """Four-level model with pores and pins under a moving front.

    ``arrival``: a table of arrival lengths over the cell (``lattice.arrival.ArrivalMap``), or None
    when only flat and uniform profiles are used.
    """

    name = "compiled uniform-pick sampler with open edges, pins and a front that follows an arrival map"

    def __init__(self, state, beta=0.0, seed=0, arrival=None, rule="metropolis"):
        if state.periods is None:
            raise ValueError("A front runs on a periodic cell; this state has a fixed outline.")
        super().__init__(state, beta, seed=seed, rule=rule)
        self._moving = library()
        cell = np.array(self.periods, dtype=float) @ self._epar
        self._frac = (self._epar @ np.linalg.inv(cell)).T.copy()          # 2 x 5
        self.arrival = arrival
        table = np.zeros((1, 1)) if arrival is None else np.asarray(arrival.table, dtype=np.float64)
        if table.ndim != 2 or (arrival is not None and min(table.shape) < 2) or not np.isfinite(table).all():
            raise ValueError("The arrival table must be a plane array of finite numbers, two or more each way.")
        if arrival is not None and tuple(map(tuple, arrival.periods)) != tuple(map(tuple, self.periods)):
            raise ValueError("The arrival map belongs to another cell.")
        self._table_shape = table.shape
        self._arrival = np.ascontiguousarray(table).ravel()
        self._stopped = 0
        self._begin = 0
        self._doors = np.zeros(10 * self.n + 1, dtype=np.int64)
        self._reduce = PeriodReducer(*self.periods)
        self._pinned = {self._face_name(state.face(t)) for t in range(len(state.tile_base))
                        if state.tile_present[t] and state.tile_pinned[t]}

    def _face_name(self, face):
        base, i, j = face
        return self._reduce(tuple(base)), i, j

    def pinned_flags(self, faces):
        """True for each face of the list that is a pinned tile."""
        return [self._face_name(f) in self._pinned for f in faces]

    def pieces(self):
        """The free pieces of all ribbons now (``measures.forced``)."""
        faces = self.faces()
        return pieces(faces, self.pinned_flags(faces), self.periods, self.index_offset)

    def doors(self):
        """Mismatches that passed the wall alone since the start, for every open edge where one did:
        {(lower vertex, family): (came in, left)}. The names are those of ``Piece.ends``."""
        if self._doors[-1]:
            raise AssertionError(f"{self._doors[-1]} odd flips do not fit the door rule.")
        table = self._doors[:-1].reshape(self.n, 5, 2)
        return {(self._reduce(tuple(int(x) for x in self.coord[v])), int(a)):
                (int(table[v, a, 0]), int(table[v, a, 1])) for v, a in np.argwhere(table.any(axis=2))}

    def _run(self, t_end, target):
        # the rejection-free run of OpenSampler with the doors booked
        t, e = ctypes.c_longlong(self.time), ctypes.c_longlong(self.energy)
        floor = -(1 << 62) if target is None else whole(target, "target", low=None)
        result = self._moving.qc9_advance(
            self.n, self.nb, self.sect, self.idx, self.coord, self.frozen, self.zone, self.zones, self._table,
            self._cls, self._pos, self._members, self._count, ctypes.byref(t), int(t_end), self.streams["clock"],
            self.streams["choice"], self._counts, self._doors, ctypes.byref(e), floor)
        self.time, self.energy = int(t.value), int(e.value)
        return result

    def begin(self):
        """Set the clock of the next profile to zero."""
        self._begin = self.time

    def _vector(self, profile, freeze):
        if profile.kind == 2 and self.arrival is None:
            raise ValueError("A moving front needs an arrival map.")
        freeze = math.inf if freeze is None else _number(freeze, "freeze")
        if freeze < 0:
            raise ValueError("freeze must be zero or positive.")
        return np.array([*self._frac.ravel(), *profile[1:], freeze], dtype=np.float64)

    def run_profile(self, attempts, profile, freeze=None):
        """``attempts`` attempts under ``profile``. ``freeze`` (fronts only): no flip happens any
        more at places the cold end has passed by this distance or more."""
        attempts = self._clock_after(attempts) - self.time
        counts = np.zeros(6 + 2 * MAX_DELTA + 1 + 1, dtype=np.int64)
        self.energy = int(self._moving.qc9_run(
            self.n, self.nb, self.sect, self.idx, self.coord, self.frozen, profile.kind,
            self._vector(profile, freeze), self._arrival, *self._table_shape, int(self.rule == "heat_bath"),
            self.time - self._begin, attempts, self.streams["pick"], self.streams["accept"], counts, self._doors,
            self.energy))
        self._stopped += int(counts[-1])
        self._counts[:-1] += counts[:-1]
        self.time += attempts
        self._lib.qc7_build(self.n, self.nb, self.sect, self.idx, self.coord, self.frozen, self.zone,
                            self.zones, self._cls, self._pos, self._members, self._count)

    def run_to(self, sweeps, profile, freeze=None):
        """Go on under ``profile`` until its clock stands at ``sweeps``."""
        target = self._begin + int(round(_number(sweeps, "sweeps") * self.n))
        self.run_profile(target - self.time, profile, freeze)

    @property
    def counts(self):
        return {**super().counts, "STOPPED": self._stopped}

    def flip_reads(self, slot, profile, time=0.0, freeze=None):
        """(arrival length, inverse temperature) that a flip at ``slot`` would read, or None if no
        flip is allowed there. The inverse temperature is -1 where the front has stopped the flips."""
        slot, time = whole(slot, "slot", high=self.n), _number(time, "time")
        out = np.zeros(2)
        status = self._moving.qc9_beta(self.n, self.nb, self.sect, self.idx, self.coord, self.frozen, slot,
                                       profile.kind, self._vector(profile, freeze), self._arrival,
                                       *self._table_shape, time, out)
        return None if status else (float(out[0]), float(out[1]))

    def arrival_of(self, labels):
        """Arrival length of points given by five-number labels (half numbers for midpoints)."""
        if self.arrival is None:
            raise ValueError("This sampler has no arrival map.")
        labels = np.atleast_2d(np.asarray(labels))
        if labels.dtype.kind not in "iuf" or labels.ndim != 2 or labels.shape[1] != 5 or not np.isfinite(labels).all():
            raise ValueError("Labels are rows of five finite numbers.")
        f = np.ascontiguousarray(labels.astype(float) @ self._frac.T)
        out = np.zeros(len(f))
        self._moving.qc9_arrival(len(f), f.ravel(), self._arrival, *self._table_shape, out)
        return out

    def snapshot(self):
        return {**super().snapshot(), "begin": self._begin, "stopped": self._stopped,
                "doors": self._doors.copy()}

    def restore(self, snap):
        super().restore(snap)
        self._begin, self._stopped = int(snap["begin"]), int(snap["stopped"])
        self._doors[:] = snap["doors"]


__all__ = ["ArrivalSampler", "flat", "library", "moving_front", "uniform_ramp"]
