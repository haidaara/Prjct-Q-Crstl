"""`stage3_chains.chain` for the compiled samplers with the reading loop in C (gates/chain_loop.c).

The Python loop spends 60 to 80 microseconds per reading on passing arguments, the kernel two. The moves, the random
numbers and the readings are the same, number for number (`same_as_python`)."""
import ctypes
import os
import subprocess
import tempfile
from pathlib import Path

import numpy as np

import g18_exact_counts as G
import stage3_chains as S
from src.sampler.fast import FastSampler
from src.sampler.fast.open import OpenSampler

_LOOP = None


def library():
    global _LOOP
    if _LOOP is None:
        out = Path(tempfile.gettempdir()) / f"chain_loop_{os.getpid()}.so"
        subprocess.run(["cc", "-O2", "-shared", "-fPIC", "-o", str(out), str(Path(__file__).with_suffix(".c"))], check=True)
        _LOOP = ctypes.CDLL(str(out))
        out.unlink()
        for f in (_LOOP.loop_plain, _LOOP.loop_open, _LOOP.loop_free):
            f.restype = ctypes.c_longlong
    return _LOOP


def _at(array):
    return ctypes.c_void_p(array.ctypes.data)


def chain(fixture, beta, seed, samples, every, discard):
    """{"energy", "flippable", "index"} as `stage3_chains.chain(..., kind="fast")`."""
    plain = fixture in G.PERIODIC_CLEAN
    s = (FastSampler if plain else OpenSampler)(S.start(fixture), beta, seed=seed)
    s.run(discard) if plain else s.run_plain(discard * s.n)
    if plain:
        e, f, m = plain_series(s, every, samples)
    else:
        e, f, m = (np.empty(samples) for _ in range(3))
        long = ctypes.c_longlong
        s.energy = library().loop_open(
            ctypes.cast(s._lib.qc7_run_plain, ctypes.c_void_p), ctypes.cast(s._lib.qc7_build, ctypes.c_void_p), s.n, _at(s.nb),
            _at(s.sect), _at(s.idx), _at(s.coord), _at(s.frozen), _at(s.zone), s.zones, _at(s._table), _at(s._cls), _at(s._pos),
            _at(s._members), _at(s._count), len(s._count), _at(s.streams["pick"]), _at(s.streams["accept"]), _at(s._counts),
            long(s.energy), long(every), long(samples), _at(e), _at(f), _at(m))
        s.time += samples * every * s.n
    s.verify()
    return {"energy": e, "flippable": f, "index": m}


def plain_series(s, every, samples):
    """(energy, flippable places, mean index) after each ``s.run(every)``; ``s`` is a `FastSampler`."""
    e, f, m = (np.empty(samples) for _ in range(3))
    long = ctypes.c_longlong
    s.energy = library().loop_plain(
        ctypes.cast(s._lib.qc_run, ctypes.c_void_p), ctypes.cast(s._lib.qc_flippable, ctypes.c_void_p), s.n, _at(s.nb), _at(s.idx),
        _at(s.coord), _at(s._pacc), _at(s.pick), _at(s.accept), _at(s._counts), long(s.energy), long(every), long(samples), _at(e),
        _at(f), _at(m))
    s.attempts += samples * every * s.n
    return e, f, m


def free_bins(s, step, per, bins, ground):
    """(sums of energy - ground, number of readings at ``ground``) in ``bins`` bins of ``per`` readings, each after
    ``s.advance(step)``; ``s`` is an `OpenSampler`."""
    total, low = np.empty(bins, dtype=np.int64), np.empty(bins, dtype=np.int64)
    time = ctypes.c_longlong(s.time)
    long = ctypes.c_longlong
    s.energy = library().loop_free(
        ctypes.cast(s._lib.qc7_run, ctypes.c_void_p), s.n, _at(s.nb), _at(s.sect), _at(s.idx), _at(s.coord), _at(s.frozen),
        _at(s.zone), s.zones, _at(s._table), _at(s._cls), _at(s._pos), _at(s._members), _at(s._count), ctypes.byref(time),
        _at(s.streams["clock"]), _at(s.streams["choice"]), _at(s._counts), long(s.energy), long(ground), long(step), long(per),
        long(bins), _at(total), _at(low))
    s.time = int(time.value)
    return total, low


def same_as_python(fixture, beta, samples=3000, every=1):
    """Do both loops give the same series for one seed?"""
    a = chain(fixture, beta, "chain_loop/check", samples, every, 50)
    b = S.chain(fixture, beta, "chain_loop/check", samples, every, 50, "fast")
    return all(np.array_equal(a[k], b[k]) for k in b)
