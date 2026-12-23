"""Random-number streams of the samplers (M4).

A sampler uses several streams with different jobs (which vertex is picked, whether an uphill
move is accepted, how long a wait lasts). Each stream has its own generator, seeded from the
run's seed and the stream's label, so that a change in how often one job draws a number
cannot shift the numbers of another job.

A stream hands out numbers from a block drawn in advance. This gives two things the plan asks
for at no cost per number:

* a step that fails can be retried on the same numbers: ``mark`` at the start of a step,
  ``rewind`` if it fails;
* a checkpoint stores the generator and the numbers of the block that are not used yet, and
  a run restarted from it continues with exactly the same numbers.

Two generator families are offered, because a sampler has to be tested together with its
generator (Landau and Binder, Sec. 5.9.7): "mt19937" (Python's ``random``, Mersenne Twister)
and "pcg64" (NumPy's default, needs NumPy).
"""

from __future__ import annotations

import hashlib
import random

from ..lattice.arguments import need

BLOCK = 2048
GENERATORS = ("mt19937", "pcg64")


def check_seed(seed):
    """Refuse a seed whose ``repr`` is not the same on every machine (the streams are hashed
    from it). Allowed: a text, an int, and tuples built from text, int and float. Refused:
    bool, a bare float (1, 1.0 and True are equal but would give three different runs), and
    NumPy scalars anywhere, whose repr changed between NumPy 1 and 2. Returns the seed."""
    def plain(x):
        return type(x) in (str, int, float) or (type(x) is tuple and all(plain(y) for y in x))

    if type(seed) is float or not plain(seed):
        raise TypeError(f"A seed is a text, an int, or a tuple of text, int and float, not {seed!r} "
                        f"({type(seed).__name__}). Convert NumPy numbers with int() or float().")
    return seed


def _seed_integer(seed, label):
    check_seed(seed)
    digest = hashlib.sha256(f"{seed!r}/{label}".encode()).digest()
    return int.from_bytes(digest[:16], "big")


class Stream:
    """Uniform numbers in [0, 1) with mark/rewind and exact save/restore."""

    def __init__(self, seed, label, generator="mt19937"):
        if generator not in GENERATORS:
            raise ValueError(f"Unknown generator {generator!r}; choose one of {GENERATORS}.")
        self.seed, self.label, self.generator = seed, label, generator
        self._make(_seed_integer(seed, label))
        self._buf = []
        self._pos = 0
        self._mark = 0
        self.drawn = 0          # numbers handed out since the start of the run

    def _make(self, integer):
        if self.generator == "mt19937":
            self._rng = random.Random(integer)
        else:
            import numpy

            self._rng = numpy.random.Generator(numpy.random.PCG64(integer))

    def _block(self):
        if self.generator == "mt19937":
            rnd = self._rng.random
            return [rnd() for _ in range(BLOCK)]
        return self._rng.random(BLOCK).tolist()

    # -- drawing
    def uniform(self):
        pos = self._pos
        buf = self._buf
        if pos >= len(buf):
            # keep what was handed out since the mark, so that a rewind stays possible
            # (a step uses a handful of numbers; an older mark is no longer a step in progress)
            keep = self._mark if pos - self._mark <= 64 else pos
            buf = self._buf = buf[keep:] + self._block()
            pos -= keep
            self._mark = 0
        self._pos = pos + 1
        self.drawn += 1
        return buf[pos]

    def below(self, n):
        """An integer in 0 .. n-1. Uses one 53-bit number: the bias is below n * 2**-53."""
        return int(self.uniform() * n)

    # -- one step as a transaction
    def mark(self):
        self._mark = self._pos

    def rewind(self):
        self.drawn -= self._pos - self._mark
        self._pos = self._mark

    # -- checkpoints
    def save(self):
        if self.generator == "mt19937":
            version, internal, gauss = self._rng.getstate()
            state = [version, list(internal), gauss]
        else:
            state = self._rng.bit_generator.state
        return {"seed": repr(self.seed), "label": self.label, "generator": self.generator,
                "state": state, "unused": list(self._buf[self._pos:]), "drawn": self.drawn}

    @classmethod
    def load(cls, data):
        need(data, ("seed", "label", "generator", "state", "unused", "drawn"), "A stored random stream")
        if data["generator"] not in GENERATORS:
            raise ValueError(f"Unknown generator {data['generator']!r}; choose one of {GENERATORS}.")
        stream = cls.__new__(cls)
        stream.seed, stream.label, stream.generator = data["seed"], data["label"], data["generator"]
        stream._make(0)
        if stream.generator == "mt19937":
            version, internal, gauss = data["state"]
            stream._rng.setstate((version, tuple(internal), gauss))
        else:
            stream._rng.bit_generator.state = data["state"]
        stream._buf = [float(x) for x in data["unused"]]
        stream._pos = stream._mark = 0
        stream.drawn = data["drawn"]
        return stream


__all__ = ["BLOCK", "GENERATORS", "Stream", "check_seed"]
