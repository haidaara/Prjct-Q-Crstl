"""M9: what independent ribbons would do: walkers on every piece (``walk_model.c``), started from the
mismatches of a real tiling. No fitted number enters how many leave through doors and how many
in pairs; the time scale of the model (steps per site and unit time) only says when."""
import ctypes
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
if str(HERE.parents[1]) not in sys.path:
    sys.path.insert(0, str(HERE.parents[1]))

from src.sampler.fast import build_library, stream_seed  # noqa: E402

_LIB = None


def library():
    global _LIB
    if _LIB is None:
        lib = ctypes.CDLL(str(build_library(HERE / "walk_model.c", "walk_model", "-lm")))
        i32 = np.ctypeslib.ndpointer(np.int32, flags="C_CONTIGUOUS")
        f64 = np.ctypeslib.ndpointer(np.float64, flags="C_CONTIGUOUS")
        lib.walk_seed.argtypes, lib.walk_seed.restype = [ctypes.c_uint64], None
        lib.walk_piece.argtypes = [ctypes.c_int, i32, i32, ctypes.c_int, f64, ctypes.c_int, f64]
        lib.walk_piece.restype = None
        _LIB = lib
    return _LIB


def door_signs(piece):
    """The side each end would let out now; 0 where there is no door. Letting out +1 lowers net by one:
    ``entry`` must fall from +1 to -1, or ``exit`` rise from -1 to +1."""
    return np.array([piece.entry if piece.free[0] else 0, -piece.exit if piece.free[1] else 0], dtype=np.int32)


def walk(piece, times, seed, copies=200):
    """Mean number of mismatches of the piece gone (through doors, in pairs) by each time."""
    lib = library()
    lib.walk_seed(stream_seed(seed, "walk"))
    times = np.ascontiguousarray(times, dtype=np.float64)
    out = np.zeros(2 * len(times))
    side = np.array(piece.sides, dtype=np.int32)
    if side.any():
        lib.walk_piece(len(side), side, door_signs(piece), len(times), times, copies, out)
    return out.reshape(len(times), 2)
