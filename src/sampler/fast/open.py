"""M7: the compiled sampler for tilings with open edges and pinned tiles (``kernel_open.c``).

``OpenSampler`` takes any four-level ``TilingState``: a periodic cell or a patch with a fixed
outline, with or without pores (absent tiles) and pins. Open edges cost nothing (M3). It
offers the same uniform-pick dynamics in two forms: ``run_plain`` (attempt by attempt; on a
periodic cell without obstacle it repeats ``FastSampler.run_general`` move for move) and the
rejection-free form used for all M7 runs (``advance``, ``run_until``), whose clock is the
attempt number of the plain form, drawn from the geometric law (M4, Bortz et al. 1975).

Temperatures are per zone: ``zone`` gives every vertex slot a small integer and ``betas``
one beta per zone. A vertex keeps its slot, and so its zone, when it flips.
"""

from __future__ import annotations

import ctypes
import math
import warnings
from pathlib import Path

import numpy as np

from ...lattice.arguments import temperature, whole
from ...lattice.checks import check_start
from ...lattice.state import E_PAR, TilingState
from . import MAX_DELTA, acceptance_table, build_library, direction, stream_seed, zone_array

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "kernel_open.c"
_LIB = None
N_COUNTS = 6 + 2 * MAX_DELTA + 1 + 1
STATUS = {1002: "NOT_THREEFOLD", 1003: "FORBIDDEN", 1004: "OPEN", 1005: "PINNED"}


def library():
    global _LIB
    if _LIB is None:
        lib = ctypes.CDLL(str(build_library(SOURCE, "kernel_open", "-lm")))
        i32 = np.ctypeslib.ndpointer(np.int32, flags="C_CONTIGUOUS")
        u64 = np.ctypeslib.ndpointer(np.uint64, flags="C_CONTIGUOUS")
        i64 = np.ctypeslib.ndpointer(np.int64, flags="C_CONTIGUOUS")
        f64 = np.ctypeslib.ndpointer(np.float64, flags="C_CONTIGUOUS")
        ll, ci = ctypes.c_longlong, ctypes.c_int
        pll = ctypes.POINTER(ll)
        lib.qc7_seed.argtypes = [ctypes.c_uint64, u64]
        lib.qc7_seed.restype = None
        lib.qc7_total_energy.argtypes = [ci, i32, i32, i32]
        lib.qc7_total_energy.restype = ll
        lib.qc7_bad_edges.argtypes = [ci, i32, i32, i32, i32, ci]
        lib.qc7_bad_edges.restype = ci
        lib.qc7_flip.argtypes = [ci, i32, i32, i32, i32, i32, ci, ci]
        lib.qc7_flip.restype = ci
        lib.qc7_tiles.argtypes = [ci, i32, i32, i32]
        lib.qc7_tiles.restype = ci
        lib.qc7_run_plain.argtypes = [ci, i32, i32, i32, i32, i32, i32, f64, ll, u64, u64, i64, pll, ll]
        lib.qc7_run_plain.restype = ll
        lib.qc7_build.argtypes = [ci, i32, i32, i32, i32, i32, i32, ci, i32, i32, i32, i32]
        lib.qc7_build.restype = None
        lib.qc7_check.argtypes = [ci, i32, i32, i32, i32, i32, i32, ci, i32, i32, i32, i32]
        lib.qc7_check.restype = ci
        lib.qc7_run.argtypes = [ci, i32, i32, i32, i32, i32, i32, ci, f64, i32, i32, i32, i32,
                                pll, ll, u64, u64, i64, pll, ll]
        lib.qc7_run.restype = ci
        _LIB = lib
    return _LIB


class OpenSampler:
    """Four-level model with open edges and pins; time is the count of Metropolis attempts."""

    name = ("compiled uniform-pick Metropolis with open edges and pins, rejection-free form "
            "(Tang and Jaric 1990, Eq. 6.1; Bortz, Kalos and Lebowitz 1975)")

    def __init__(self, state, beta=0.0, seed=0, zone=None, rule="metropolis"):
        if state.index_range != (1, 4):
            raise ValueError("The compiled sampler is the four-level model: index range (1, 4).")
        check_start(state)
        self.periods = state.periods
        self.index_offset = state.index_offset
        vertices = list(state.slot_vert)
        slot = {v: k for k, v in enumerate(vertices)}
        n = self.n = len(vertices)
        self.nb = np.full((n, 10), -1, dtype=np.int32)
        self.sect = np.zeros(n, dtype=np.int32)
        self.frozen = np.zeros(n, dtype=np.int32)
        canonical = state.canonical
        for (low, family), tiles in state.edge_tiles.items():
            high = list(low)
            high[family] += 1
            a, b = slot[canonical(low)], slot[canonical(tuple(high))]
            for vertex, d, other in ((a, direction(family, 1), b), (b, direction(family, -1), a)):
                if self.nb[vertex, d] != -1:
                    raise ValueError("Two edges leave one vertex in the same direction.")
                self.nb[vertex, d] = other
        self.n_tiles = 0
        self._pores = [state.face(k) for k in range(len(state.tile_base)) if not state.tile_present[k]]
        for serial in range(len(state.tile_base)):
            if not state.tile_present[serial]:
                continue
            self.n_tiles += 1
            i, j = state.tile_i[serial], state.tile_j[serial]
            for k, vertex in enumerate(state.tile_corners[serial]):
                v = slot[vertex]
                di, dj = direction(i, 1 - 2 * (k & 1)), direction(j, 1 - (k & 2))
                start = di if (dj - di) % 10 <= 4 else dj
                if self.sect[v] >> start & 1:
                    raise ValueError("Two tiles in one corner sector.")
                self.sect[v] |= 1 << start
                if state.tile_pinned[serial]:
                    self.frozen[v] = 1
        self.coord = np.array(vertices, dtype=np.int32)
        self.idx = (self.coord.sum(axis=1) + state.index_offset).astype(np.int32)
        if self.idx.min() < 1 or self.idx.max() > 4:
            raise ValueError("The start state is outside the four index levels.")
        self._lib = library()
        self.energy = int(self._lib.qc7_total_energy(n, self.nb, self.sect, self.idx))
        self.seed = seed
        self.streams = {}
        for name in ("pick", "accept", "clock", "choice"):
            self.streams[name] = np.zeros(4, dtype=np.uint64)
            self._lib.qc7_seed(stream_seed(seed, name), self.streams[name])
        self._counts = np.zeros(N_COUNTS, dtype=np.int64)
        self.time = 0
        self.rule = rule
        self._epar = np.array(E_PAR)
        # ``beta``: one number for every zone, or a list with one per zone
        self.set_zones(np.zeros(n, dtype=np.int32) if zone is None else zone, beta)

    # -- zones, temperature
    def set_zones(self, zone, betas):
        self.zone = zone = zone_array(zone, self.n)
        self.zones = int(zone.max()) + 1
        nc = self.zones * 25
        self._cls = np.full(self.n, -1, dtype=np.int32)
        self._pos = np.zeros(self.n, dtype=np.int32)
        self._members = np.zeros(nc * self.n, dtype=np.int32)
        self._count = np.zeros(nc, dtype=np.int32)
        self._lib.qc7_build(self.n, self.nb, self.sect, self.idx, self.coord, self.frozen, self.zone,
                            self.zones, self._cls, self._pos, self._members, self._count)
        self.set_beta(betas)

    def set_beta(self, betas):
        """One beta for all zones, or one per zone."""
        if not isinstance(betas, (list, tuple, np.ndarray)) or np.ndim(betas) == 0:
            betas = [betas] * self.zones
        betas = [temperature(b) for b in betas]
        if len(betas) != self.zones:
            raise ValueError(f"{self.zones} zones need {self.zones} betas.")
        self.betas = betas
        self._table = np.ascontiguousarray([acceptance_table(b, self.rule) for b in betas]).ravel()

    @property
    def beta(self):
        return self.betas[0]

    # -- running
    def _run(self, t_end, target):
        t = ctypes.c_longlong(self.time)
        e = ctypes.c_longlong(self.energy)
        floor = -(1 << 62) if target is None else whole(target, "target", low=None)
        result = self._lib.qc7_run(self.n, self.nb, self.sect, self.idx, self.coord, self.frozen,
                                   self.zone, self.zones, self._table, self._cls, self._pos,
                                   self._members, self._count, ctypes.byref(t), int(t_end),
                                   self.streams["clock"], self.streams["choice"], self._counts,
                                   ctypes.byref(e), floor)
        self.time, self.energy = int(t.value), int(e.value)
        return result

    def _clock_after(self, attempts):
        return whole(self.time + whole(attempts, "attempts"), "the clock after this run")

    def advance(self, attempts):
        """Let ``attempts`` attempts pass. A wait that reaches beyond the end of the call is
        dropped, and the next call draws a new one: exact in law (a geometric wait has no memory),
        but the path of a run depends on where it is cut into calls."""
        """Let ``attempts`` Metropolis attempts pass (rejection-free)."""
        self._run(self._clock_after(attempts), None)

    def run(self, sweeps):
        self.advance(whole(sweeps, "sweeps") * self.n)

    def run_until(self, target, max_attempts):
        """Run until the energy is ``target`` or below, at most ``max_attempts`` attempts.
        True if reached; ``time`` is then the attempt at which it happened."""
        return self._run(self._clock_after(max_attempts), target) == 1

    def run_plain(self, attempts, target=None):
        """The same dynamics attempt by attempt (for tests and for the control against M6)."""
        attempts = self._clock_after(attempts) - self.time
        e = ctypes.c_longlong(self.energy)
        floor = -(1 << 62) if target is None else whole(target, "target", low=None)
        done = int(self._lib.qc7_run_plain(self.n, self.nb, self.sect, self.idx, self.coord,
                                           self.frozen, self.zone, self._table, attempts,
                                           self.streams["pick"], self.streams["accept"],
                                           self._counts, ctypes.byref(e), floor))
        self.energy = int(e.value)
        self.time += done
        self._lib.qc7_build(self.n, self.nb, self.sect, self.idx, self.coord, self.frozen, self.zone,
                            self.zones, self._cls, self._pos, self._members, self._count)
        return target is not None and self.energy <= target

    def flip_cost(self, slot):
        return self._flip(slot, 0)

    def flip(self, slot):
        """A move by hand, whatever it costs; not an attempt."""
        out = self._flip(slot, 1)
        if not isinstance(out, str):
            self._lib.qc7_build(self.n, self.nb, self.sect, self.idx, self.coord, self.frozen,
                                self.zone, self.zones, self._cls, self._pos, self._members, self._count)
        return out

    def _flip(self, slot, apply):
        slot = whole(slot, "slot", low=None)
        if not 0 <= slot < self.n:
            raise IndexError(slot)
        out = int(self._lib.qc7_flip(self.n, self.nb, self.sect, self.idx, self.coord, self.frozen,
                                     slot, apply))
        if out >= 1000:
            return STATUS[out]
        if apply:
            self.energy += out
        return out

    @property
    def sweeps(self):
        return self.time / self.n

    @property
    def moves(self):
        return int(self._counts[0])

    @property
    def moves_by_delta(self):
        return {d: int(self._counts[6 + MAX_DELTA + d]) for d in range(-MAX_DELTA, MAX_DELTA + 1)
                if self._counts[6 + MAX_DELTA + d]}

    @property
    def counts(self):
        c = self._counts
        return {"ACCEPTED": int(c[0]), "THERMAL": int(c[1]), "NOT_THREEFOLD": int(c[2]),
                "FORBIDDEN": int(c[3]), "OPEN": int(c[4]), "PINNED": int(c[5])}

    def class_counts(self):
        """{(zone, energy change): number of vertices whose flip is allowed and costs that}."""
        out = {}
        for c in np.nonzero(self._count)[0]:
            out[(int(c) // 25, int(c) % 25 - MAX_DELTA)] = int(self._count[c])
        return out

    def verify(self):
        fresh = int(self._lib.qc7_total_energy(self.n, self.nb, self.sect, self.idx))
        if fresh != self.energy:
            raise AssertionError(f"Running energy {self.energy} differs from a recount {fresh}.")
        wrong = int(self._lib.qc7_check(self.n, self.nb, self.sect, self.idx, self.coord, self.frozen,
                                        self.zone, self.zones, self._cls, self._pos, self._members,
                                        self._count))
        if wrong:
            raise AssertionError(f"{wrong} vertices stand in the wrong class list.")
        return fresh

    # -- state out
    def tiles(self):
        out = np.zeros((self.n_tiles + 8, 3), dtype=np.int32)
        count = self._lib.qc7_tiles(self.n, self.nb, self.sect, out)
        if count != self.n_tiles:
            raise AssertionError(f"{count} tiles found, {self.n_tiles} expected.")
        return out[:count]

    def faces(self):
        return [(tuple(int(x) for x in self.coord[u]), int(i), int(j)) for u, i, j in self.tiles()]

    def to_state(self):
        """The present tiling as a TilingState. The tiles of the pores come last, marked absent
        (their outline never moves), so the state passes ``checks.full_check``. Pins are not
        carried over."""
        faces = self.faces()
        return TilingState(faces + self._pores, periods=self.periods, index_offset=self.index_offset,
                           present=[True] * len(faces) + [False] * len(self._pores), four_level=True)

    def bad_edges(self):
        """Mismatched edges as an array of (vertex slot, family): the edge runs from the vertex
        along +e_family."""
        out = np.zeros((self.energy + 8, 2), dtype=np.int32)
        count = self._lib.qc7_bad_edges(self.n, self.nb, self.sect, self.idx, out, len(out))
        if count != self.energy:
            raise AssertionError("The list of mismatched edges disagrees with the energy.")
        out = out[:count].copy()
        out[:, 1] //= 2
        return out

    def bad_edge_points(self):
        """Midpoints of the mismatched edges in the plane (the image stored with the vertex)."""
        bad = self.bad_edges()
        if not len(bad):
            return np.zeros((0, 2))
        return self.coord[bad[:, 0]] @ self._epar + 0.5 * self._epar[bad[:, 1]]

    def positions(self):
        return self.coord @ self._epar

    def snapshot(self):
        return {"nb": self.nb.copy(), "sect": self.sect.copy(), "idx": self.idx.copy(),
                "coord": self.coord.copy(), "streams": {k: v.copy() for k, v in self.streams.items()},
                "counts": self._counts.copy(), "time": self.time, "energy": self.energy,
                "betas": list(self.betas), "zone": self.zone.copy(),
                # the class lists: their order decides which member the next numbers draw
                "classes": {"cls": self._cls.copy(), "pos": self._pos.copy(), "count": self._count.copy(),
                            "members": [self._members[c * self.n:c * self.n + self._count[c]].copy()
                                        for c in range(25 * self.zones)]}}

    def restore(self, snap):
        self.nb[:], self.sect[:], self.idx[:], self.coord[:] = (snap["nb"], snap["sect"], snap["idx"],
                                                                snap["coord"])
        for k, v in snap["streams"].items():
            self.streams[k][:] = v
        self._counts[:] = snap["counts"]
        self.time, self.energy = int(snap["time"]), int(snap["energy"])
        self._lib.qc7_build(self.n, self.nb, self.sect, self.idx, self.coord, self.frozen, self.zone,
                            self.zones, self._cls, self._pos, self._members, self._count)
        lists = snap.get("classes")
        if lists is None or not np.array_equal(snap["zone"], self.zone):
            warnings.warn("The snapshot has no class lists for the zones of this sampler: the run continues "
                          "correctly, but not on the path of the uncut run.", stacklevel=2)
        else:
            self._cls[:], self._pos[:], self._count[:] = lists["cls"], lists["pos"], lists["count"]
            for c, members in enumerate(lists["members"]):
                self._members[c * self.n:c * self.n + len(members)] = members
            if self._lib.qc7_check(self.n, self.nb, self.sect, self.idx, self.coord, self.frozen, self.zone,
                                   self.zones, self._cls, self._pos, self._members, self._count):
                raise ValueError("The class lists of the snapshot do not belong to its state.")
        self.set_beta(snap["betas"])


__all__ = ["OpenSampler", "library"]
