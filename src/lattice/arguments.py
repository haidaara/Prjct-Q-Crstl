"""Checks of plain arguments at the doors of the core (acceptance gates, December 2026).

A wrong call must be refused, not reinterpreted: ``int(10.7)`` is 10 and ``float("1")`` is 1.0,
and either would run something the caller did not ask for. TypeError: the wrong kind of
thing. ValueError: the right kind with a value that has no meaning here. NumPy scalars of the
right kind are accepted.
"""

from __future__ import annotations

import math
import numbers
from operator import index

try:
    from numpy import bool_ as numpy_bool, ndarray
except ImportError:          # the core runs without NumPy
    numpy_bool = ndarray = ()


class WrongType(TypeError, ValueError):
    """An argument of the wrong kind. Also a ValueError, because callers written before
    December 2026 catch that for a temperature that is not a number."""


LARGEST = 1 << 62          # clocks and counts stay below this (they live in 64-bit integers)


def whole(value, name, low=0, high=LARGEST):
    """``value`` as an int with low <= value < high. Refuses bool and every kind of float,
    also one that holds a whole number."""
    try:
        if isinstance(value, (bool, numpy_bool, ndarray)):
            raise TypeError
        out = index(value)
    except TypeError:
        raise WrongType(f"{name} must be an integer, not {value!r}.") from None
    if low is not None and out < low:
        raise ValueError(f"{name} = {out} is too small: it must be {low} or more.")
    if high is not None and out >= high:
        raise ValueError(f"{name} = {out} is too large: it must be below {high}.")
    return out


def temperature(value, name="beta"):
    """An inverse temperature as a float: a real number, zero or positive; math.inf (zero
    temperature) is allowed."""
    if isinstance(value, (bool, numpy_bool)) or not isinstance(value, numbers.Real):
        raise WrongType(f"{name} must be a number, not {value!r}.")
    out = float(value)
    if out != out or out < 0:
        raise ValueError(f"{name} = {out} is not a temperature: it must be zero or positive.")
    return out


def need(data, keys, what):
    """Refuse a stored dictionary that lacks one of ``keys``, by name."""
    if not isinstance(data, dict):
        raise ValueError(f"{what} should be a dictionary, not {type(data).__name__}.")
    missing = [str(k) for k in keys if k not in data]
    if missing:
        raise ValueError(f"{what} lacks {', '.join(repr(k) for k in missing)}: it is damaged or incomplete.")


def finite(values, name):
    """The numbers of a sequence as a list of floats; refuses NaN and infinity."""
    out = [float(v) for v in values]
    for k, v in enumerate(out):
        if not math.isfinite(v):
            raise ValueError(f"{name}[{k}] = {v}: only finite numbers have an average.")
    return out


__all__ = ["LARGEST", "WrongType", "finite", "need", "temperature", "whole"]
