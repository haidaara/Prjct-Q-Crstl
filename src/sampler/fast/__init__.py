"""M5: a compiled copy of the uniform-pick Metropolis sampler for the four-level model on a
periodic cell, and array versions of the measures it is run with.

Why. Tang and Jaric's cells go up to 3,571 tiles and the slowest phason wave relaxes in a
number of sweeps proportional to the number of tiles (Henley 1991, Sec. 6.5), so the runs of
M5 need 1e10 to 1e11 attempts. The M4 sampler does 1e5 attempts a second; ``kernel.c`` does
about 2e7. Equilibrium results may come from any valid algorithm (plan, M4), so M5 uses this
one, after it has passed the same exact tests as the M4 sampler (tests/m5, exit test part 1).

What it is. ``kernel.c`` stores the tiling as a graph of vertices and counts the energy from
tile angles: a second implementation of the model, written without the M1 face tables or the
M3 two-edge rule. Agreement with them is therefore a test of both. It knows periodic cells
without pins or pores and the four-level energy only. It has no checkpoint file format of its
own: ``snapshot`` and ``restore`` return and take plain arrays.

The library is built with the C compiler on first use and kept in ``_build`` beside this file
(not in git): ``cc`` on Linux and macOS; on Windows GCC (MinGW-w64) or the compiler of the Python
package ``ziglang``. Without a compiler ``available()`` is False and the M4 sampler must be used.
"""

from __future__ import annotations

import ctypes
import hashlib
import importlib.util
import math
import os
import shutil
import subprocess
import sys
import sysconfig
import tempfile
from pathlib import Path

import numpy as np

from ...lattice.arguments import temperature, whole
from ...lattice.checks import check_start
from ...lattice.state import E_PAR, TilingState
from ...measures.perp import cell_matrix, perp_map, strain_from_periods
from ..streams import check_seed

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "kernel.c"
WINDOWS = os.name == "nt"
_LIB = None
MAX_DELTA = 12


class NoCompiler(OSError):
    """No C compiler was found, so the compiled samplers cannot be built."""


def _windows_commands():
    """The compile commands to try on Windows, best first: GCC of the MinGW-w64 family if it is
    on the PATH and builds for the processor type of this Python, then the compiler of the
    Python package ``ziglang`` (Clang; ``pip install ziglang`` needs no administrator).

    ``-static`` puts GCC's own support code into the library, so it loads without the compiler's
    folder on the PATH; ziglang does so by itself (with ``-static`` it makes no DLL). The
    processor type is named and contraction of a*b+c is off, so the arithmetic does not depend
    on the computer the library was built on."""
    cpu = {"win-amd64": "x86_64", "win-arm64": "aarch64", "win32": "i686"}.get(sysconfig.get_platform())
    flags = ["-O2", "-ffp-contract=off", "-shared"]
    commands = []
    for name in ("gcc", "cc"):
        path = shutil.which(name)
        if path is None:
            continue
        machine = subprocess.run([path, "-dumpmachine"], capture_output=True, text=True).stdout.strip()
        if cpu and machine.startswith(cpu) and "mingw" in machine:
            commands.append([path, *flags, "-static"])
    if cpu and importlib.util.find_spec("ziglang") is not None:
        target = {"i686": "x86"}.get(cpu, cpu) + "-windows-gnu"
        commands.append([sys.executable, "-m", "ziglang", "cc", "-target", target, *flags])
    return commands


def _compile_on_windows(source, target, libraries):
    """Build in a folder of its own, because the compilers leave side files (.pdb, .lib) beside
    the library, then move the library into place."""
    failures = []
    for command in _windows_commands():
        with tempfile.TemporaryDirectory(prefix=f"{target.stem}-", suffix=".tmp", dir=target.parent) as folder:
            made = Path(folder) / target.name
            done = subprocess.run([*command, "-o", str(made), str(source), *libraries],
                                  capture_output=True, text=True, errors="replace")
            if done.returncode == 0 and made.exists():
                try:
                    os.replace(made, target)
                except PermissionError:      # another process built it first and has it loaded
                    if not target.exists():
                        raise
                return
            failures.append(f"{command[0]}: {done.stderr.strip()[-400:]}")
    if failures:
        raise NoCompiler("The compiled sampler could not be built. " + " | ".join(failures))
    raise NoCompiler("The compiled sampler needs a C compiler and none was found. Install one with: "
                     f'"{sys.executable}" -m pip install ziglang')


def build_library(source, stem, *libraries):
    """Compile ``source`` into ``_build`` beside it, once per version of the source; returns the
    path. The temporary file has a name of its own in every process and call, and the finished
    file is moved into place in one step, so workers that build at once do not disturb each
    other (until 22 December 2026 forked workers shared one temporary name)."""
    code = source.read_bytes()
    suffix = ".dll" if WINDOWS else ".so"
    target = source.parent / "_build" / f"{stem}-{hashlib.sha256(code).hexdigest()[:16]}{suffix}"
    if not target.exists():
        target.parent.mkdir(exist_ok=True)
        if WINDOWS:
            _compile_on_windows(source, target, libraries)
            return target
        handle, temp = tempfile.mkstemp(prefix=f"{stem}-", suffix=".tmp", dir=target.parent)
        os.close(handle)
        try:
            subprocess.run(["cc", "-O2", "-shared", "-fPIC", "-o", temp, str(source), *libraries], check=True)
            os.chmod(temp, 0o755)
            os.replace(temp, target)
        finally:
            if os.path.exists(temp):
                os.unlink(temp)
    return target


def library():
    global _LIB
    if _LIB is None:
        lib = ctypes.CDLL(str(build_library(SOURCE, "kernel")))
        i32 = np.ctypeslib.ndpointer(np.int32, flags="C_CONTIGUOUS")
        u64 = np.ctypeslib.ndpointer(np.uint64, flags="C_CONTIGUOUS")
        i64 = np.ctypeslib.ndpointer(np.int64, flags="C_CONTIGUOUS")
        f64 = np.ctypeslib.ndpointer(np.float64, flags="C_CONTIGUOUS")
        lib.qc_seed.argtypes = [ctypes.c_uint64, u64]
        lib.qc_seed.restype = None
        lib.qc_total_energy.argtypes = [ctypes.c_int, i32, i32]
        lib.qc_total_energy.restype = ctypes.c_longlong
        lib.qc_run.argtypes = [ctypes.c_int, i32, i32, i32, f64, ctypes.c_longlong, u64, u64, i64,
                               ctypes.c_longlong]
        lib.qc_run.restype = ctypes.c_longlong
        lib.qc_run_general.argtypes = [ctypes.c_int, i32, i32, i32, i32, f64, ctypes.c_longlong, u64,
                                       u64, i64, ctypes.POINTER(ctypes.c_longlong), ctypes.c_longlong]
        lib.qc_run_general.restype = ctypes.c_longlong
        lib.qc_flip.argtypes = [i32, i32, i32, ctypes.c_int, ctypes.c_int]
        lib.qc_flip.restype = ctypes.c_int
        lib.qc_draw.argtypes = [ctypes.c_int, u64, u64, ctypes.c_int, i32, ctypes.c_int, f64]
        lib.qc_draw.restype = None
        lib.qc_tiles.argtypes = [ctypes.c_int, i32, i32]
        lib.qc_tiles.restype = ctypes.c_int
        lib.qc_flippable.argtypes = [ctypes.c_int, i32, i32]
        lib.qc_flippable.restype = ctypes.c_int
        _LIB = lib
    return _LIB


def available():
    try:
        library()
        return True
    except (OSError, subprocess.CalledProcessError):
        return False


def direction(family, sign):
    """Slot of the edge along sign * e_family: the angle is 36 degrees times the slot."""
    return 2 * family if sign > 0 else (2 * family + 5) % 10


def stream_seed(seed, name):
    """A 64-bit seed for one named stream of one run, from a hash (as M4's streams do).
    Which seeds are allowed: ``streams.check_seed``."""
    check_seed(seed)
    return int.from_bytes(hashlib.sha256(f"{seed!r}/{name}".encode()).digest()[:8], "little")


def acceptance_table(beta, rule="metropolis"):
    """Probability of accepting a move of energy change -12 .. 12 (25 numbers)."""
    beta = temperature(beta)
    out = []
    for d in range(-MAX_DELTA, MAX_DELTA + 1):
        if rule == "metropolis":
            out.append(1.0 if d <= 0 else (0.0 if beta == math.inf else math.exp(-beta * d)))
        elif rule == "heat_bath":
            if beta == math.inf:
                out.append(1.0 if d < 0 else (0.5 if d == 0 else 0.0))
            else:
                x = beta * d
                out.append(1.0 / (1.0 + math.exp(x)) if x < 700 else 0.0)
        else:
            raise ValueError(f"Unknown acceptance rule {rule!r}.")
    return out


def zone_array(zone, n):
    """A zone number per vertex slot as the kernels take it. Numbers that are not integers are
    refused, not cut."""
    zone = np.asarray(zone)
    if zone.dtype.kind not in "iu":
        raise TypeError(f"zone must hold integers, not {zone.dtype}.")
    if zone.shape != (n,) or zone.min() < 0 or zone.max() >= 1 << 31:
        raise ValueError(f"zone needs one small non-negative integer for each of the {n} vertices.")
    return np.ascontiguousarray(zone, dtype=np.int32)


class FastSampler:
    """Uniform-pick Metropolis dynamics of the four-level model on a periodic cell (compiled).

    ``attempts`` is the clock, as in M4; one sweep is N attempts, N the number of vertices.
    ``counts`` has the outcomes ACCEPTED, THERMAL, NOT_THREEFOLD, FORBIDDEN.
    """

    name = "compiled metropolis, uniform pick over all vertices (Tang and Jaric 1990, Eq. 6.1)"

    def __init__(self, state, beta, seed=0):
        if state.periods is None:
            raise ValueError("The compiled sampler knows periodic cells only.")
        if any(state.tile_pinned) or not all(state.tile_present):
            raise ValueError("The compiled sampler knows no pins and no pores.")
        if state.index_range != (1, 4):
            raise ValueError("The compiled sampler is the four-level model: index range (1, 4).")
        check_start(state)
        self.periods = state.periods
        self.index_offset = state.index_offset
        vertices = list(state.slot_vert)
        slot = {v: k for k, v in enumerate(vertices)}
        n = self.n = len(vertices)
        self.nb = np.full((n, 10), -1, dtype=np.int32)
        canonical = state.canonical
        for (low, family), tiles in state.edge_tiles.items():
            if len(tiles) != 2:
                raise ValueError("Every edge of a periodic cell must have two tiles.")
            high = list(low)
            high[family] += 1
            a, b = slot[canonical(low)], slot[canonical(tuple(high))]
            for vertex, d, other in ((a, direction(family, 1), b), (b, direction(family, -1), a)):
                if self.nb[vertex, d] != -1:
                    raise ValueError("Two edges leave one vertex in the same direction.")
                self.nb[vertex, d] = other
        self.coord = np.array(vertices, dtype=np.int32)
        self.idx = (self.coord.sum(axis=1) + state.index_offset).astype(np.int32)
        if self.idx.min() < 1 or self.idx.max() > 4:
            raise ValueError("The start state is outside the four index levels.")
        self.n_tiles = state.n_tiles
        self._lib = library()
        self.energy = int(self._lib.qc_total_energy(n, self.nb, self.idx))
        self.seed = seed
        self.pick = np.zeros(4, dtype=np.uint64)
        self.accept = np.zeros(4, dtype=np.uint64)
        self._lib.qc_seed(stream_seed(seed, "pick"), self.pick)
        self._lib.qc_seed(stream_seed(seed, "accept"), self.accept)
        self._counts = np.zeros(4 + 2 * MAX_DELTA + 1, dtype=np.int64)
        self._zone0 = np.zeros(n, dtype=np.int32)
        self.attempts = 0
        self.set_beta(beta)
        # geometry that never changes during a run
        self._strain = strain_from_periods(self.periods)
        self._columns = np.array(perp_map(self._strain))          # 5 x 2: label -> h~
        self._epar = np.array(E_PAR)
        r = cell_matrix(self.periods)
        self.area = abs(r[0][0] * r[1][1] - r[0][1] * r[1][0])
        self._recip = 2 * math.pi * np.linalg.inv(np.array(r))

    # -- temperature and time
    def set_beta(self, beta):
        beta = self.beta = temperature(beta)
        self._pacc = np.array([1.0] + [0.0 if beta == math.inf else math.exp(-beta * k)
                                       for k in range(1, MAX_DELTA + 1)])

    def _attempts(self, attempts):
        attempts = whole(attempts, "attempts")
        whole(self.attempts + attempts, "the clock after this run")
        return attempts

    def run_attempts(self, attempts):
        attempts = self._attempts(attempts)
        self.energy = int(self._lib.qc_run(self.n, self.nb, self.idx, self.coord, self._pacc,
                                           attempts, self.pick, self.accept, self._counts,
                                           self.energy))
        self.attempts += attempts

    def run(self, sweeps):
        self.run_attempts(whole(sweeps, "sweeps") * self.n)

    # -- M6: stop at a target energy, other acceptance rules, zones of different temperature
    def run_general(self, attempts, betas=None, rule="metropolis", zone=None, target=None):
        """``attempts`` attempts of the same uniform-pick dynamics, with the additions of M6.

        ``target``: stop after the attempt that brings the energy to ``target`` or below; the
        return value says whether it was reached, and ``attempts`` is then the number of the
        attempt at which it happened. ``rule``: "metropolis", min(1, exp(-beta dE)), or
        "heat_bath", 1 / (1 + exp(beta dE)) (a free move is then accepted half the time).
        ``zone`` (one small integer per vertex slot) and ``betas`` (one beta per zone): the
        picked vertex decides the temperature of the move. Without them the sampler's own
        beta is used everywhere. With the defaults the moves are those of ``run_attempts``.
        """
        if zone is None:
            zone = self._zone0
            betas = [self.beta] if betas is None else betas
        zone = zone_array(zone, self.n)
        if zone.max() >= len(betas):
            raise ValueError("zone needs one entry per vertex, each below the number of betas.")
        attempts = self._attempts(attempts)
        table = np.ascontiguousarray([acceptance_table(b, rule) for b in betas])
        e = ctypes.c_longlong(self.energy)
        floor = -(1 << 62) if target is None else whole(target, "target", low=None)
        done = int(self._lib.qc_run_general(self.n, self.nb, self.idx, self.coord, zone, table,
                                            attempts, self.pick, self.accept, self._counts,
                                            ctypes.byref(e), floor))
        self.energy = int(e.value)
        self.attempts += done
        return target is not None and self.energy <= target

    def run_until(self, target, max_attempts, rule="metropolis"):
        """Run until the energy is ``target`` or below, at most ``max_attempts`` attempts.
        True if it was reached; ``attempts`` then is the attempt at which it happened."""
        return self.run_general(max_attempts, rule=rule, target=target)

    def flip_cost(self, slot):
        """Energy change of the flip at vertex slot ``slot`` without doing it; "NOT_THREEFOLD"
        or "FORBIDDEN" if there is none."""
        return self._flip(slot, 0)

    def flip(self, slot):
        """Flip the hexagon at vertex slot ``slot`` whatever it costs (a move by hand: it is
        not an attempt and moves no counter). Returns the energy change or the refusal."""
        return self._flip(slot, 1)

    def _flip(self, slot, apply):
        slot = whole(slot, "slot", low=None)
        if not 0 <= slot < self.n:
            raise IndexError(slot)
        out = int(self._lib.qc_flip(self.nb, self.idx, self.coord, slot, apply))
        if out >= 1000:
            return {1002: "NOT_THREEFOLD", 1003: "FORBIDDEN"}[out]
        if apply:
            self.energy += out
        return out

    @property
    def sweeps(self):
        return self.attempts / self.n

    @property
    def counts(self):
        c = self._counts
        return {"ACCEPTED": int(c[0]), "THERMAL": int(c[1]), "NOT_THREEFOLD": int(c[2]),
                "FORBIDDEN": int(c[3])}

    @property
    def accepted_by_delta(self):
        return {d: int(self._counts[4 + MAX_DELTA + d]) for d in range(-MAX_DELTA, MAX_DELTA + 1)
                if self._counts[4 + MAX_DELTA + d]}

    def verify(self):
        fresh = int(self._lib.qc_total_energy(self.n, self.nb, self.idx))
        if fresh != self.energy:
            raise AssertionError(f"Running energy {self.energy} differs from a recount {fresh}.")
        return fresh

    # -- state out and in
    def tiles(self):
        """(base vertex slot, i, j) per tile as an array of shape (tiles, 3)."""
        out = np.zeros((self.n_tiles + 8, 3), dtype=np.int32)
        count = self._lib.qc_tiles(self.n, self.nb, out)
        if count != self.n_tiles:
            raise AssertionError(f"{count} tiles found in the graph, {self.n_tiles} expected.")
        return out[:count]

    def faces(self):
        t = self.tiles()
        return [(tuple(int(x) for x in self.coord[u]), int(i), int(j)) for u, i, j in t]

    def to_state(self):
        """The present tiling as a TilingState of the M1 core (for the M2 measures, the M3
        energy and the state names of M4)."""
        return TilingState(self.faces(), periods=self.periods, index_offset=self.index_offset,
                           four_level=True)

    def snapshot(self):
        return {"nb": self.nb.copy(), "idx": self.idx.copy(), "coord": self.coord.copy(),
                "pick": self.pick.copy(), "accept": self.accept.copy(),
                "counts": self._counts.copy(), "attempts": self.attempts, "energy": self.energy,
                "beta": self.beta}

    def restore(self, snap):
        self.nb[:], self.idx[:], self.coord[:] = snap["nb"], snap["idx"], snap["coord"]
        self.pick[:], self.accept[:] = snap["pick"], snap["accept"]
        self._counts[:] = snap["counts"]
        self.attempts, self.energy = int(snap["attempts"]), int(snap["energy"])
        self.set_beta(float(snap["beta"]))

    # -- measures on the arrays (each is tested against the M2 function of the same name)
    def flippable(self):
        return int(self._lib.qc_flippable(self.n, self.nb, self.idx))

    def mean_index(self):
        return float(self.idx.mean())

    def index_counts(self):
        return np.bincount(self.idx, minlength=5)[1:5]

    def perp(self):
        """h~ of every vertex (N x 2): perpendicular coordinate with the strain of the cell
        taken out (Tang and Jaric Eq. 2.21)."""
        return self.coord @ self._columns

    def width(self):
        """W2 = (1/N) sum |h~ - mean|^2 (Tang and Jaric Eq. 2.30)."""
        h = self.perp()
        h = h - h.mean(axis=0)
        return float((h * h).sum() / self.n)

    def wavevectors(self, max_index=2):
        """[((m1, m2), q)] as ``measures.fourier.small_wavevectors``."""
        out = []
        for m1 in range(0, max_index + 1):
            for m2 in range(-max_index, max_index + 1):
                if m1 == 0 and m2 <= 0:
                    continue
                out.append(((m1, m2), m1 * self._recip[0] + m2 * self._recip[1]))
        out.sort(key=lambda item: float(item[1] @ item[1]))
        return out

    def surface_arrays(self):
        t = self.tiles()
        base = self.coord[t[:, 0]].astype(float)
        ei, ej = self._epar[t[:, 1]], self._epar[t[:, 2]]
        area = abs(ei[:, 0] * ej[:, 1] - ei[:, 1] * ej[:, 0])
        return (base @ self._epar, ei, ej, base @ self._columns, self._columns[t[:, 1]],
                self._columns[t[:, 2]], area)

    def surface_powers(self, qs):
        """|h~(q)|^2 of the interpolated surface for each wave vector (M2's estimator, without
        smoothing). K = 2 A / (q^2 <power>)."""
        from ...measures.fourier import surface_power
        arrays = self.surface_arrays()
        return [surface_power(arrays, q) for q in qs]


__all__ = ["FastSampler", "NoCompiler", "acceptance_table", "available", "build_library", "direction", "library", "stream_seed",
           "zone_array"]
