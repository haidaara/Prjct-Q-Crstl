"""M7: a map of local positional order from a few chosen Bragg peaks.

After Wang et al. (2025), supplement Sec. 2.6: they keep a small window round each of twenty
bright peaks of the Fourier transform, transform back, and take the absolute value; places
that follow the order the peaks stand for come out bright. A window in Fourier space is a
smoothing in real space, so for point scatterers the same quantity is, for a peak Q,

    A_Q(x) = | sum_j g(x - r_j) exp(i Q . r_j) |  /  sum_j g(x - r_j),

the local average of the phase factor exp(i Q . r_j) with a Gaussian weight g of width
``width`` (in edge lengths). It is 1 where all vertices near x scatter in phase and falls
where the phase drifts, which a phason strain does (Q . r differs from 2 pi m . n by the
perpendicular part, Tang and Jaric Eq. 2.16-2.22). ``local_order`` averages A_Q over the
chosen peaks. It needs no reference tiling and does not change when the tiling is shifted
as a whole. It is the local form of the peak heights of M2 (``measures.fourier``).

The peaks used are two complete stars of ten (``penrose_peaks``): the star of
m = (-1, -1, 1, 1, 0), |Q| = 7.73, and the star of m = (-2, -1, 1, 2, 0), |Q| = 12.51, larger
by the factor tau, each with its five turns by 72 degrees (cyclic shifts of m). In the ideal
tiling their heights I(Q)/N are 0.21 and 0.58; ``bright_peaks`` is the search over all m with
entries -3..3 that showed them to be among the brightest (two brighter or equal stars at
|Q| = 20.25 and 17.23 are left out: their wavelength is under a third of an edge).
"""

from __future__ import annotations

import itertools

import numpy as np

from ..lattice.obstacles import wrap
from .fourier import peak_vector, structure_factor


def bright_peaks(ideal_state, count=10):
    """The ``count`` brightest peaks (one of each pair +Q, -Q) among m in {-3..3}^4 x {0}.
    Returns [(m, Q, height)] sorted by height; height is I(Q)/N of the ideal state."""
    seen, rows = set(), []
    for m4 in itertools.product(range(-3, 4), repeat=4):
        m = m4 + (0,)
        if not any(m) or tuple(-x for x in m) in seen:
            continue
        seen.add(m)
        rows.append(m)
    qs = np.array([peak_vector(ideal_state, m) for m in rows])
    heights = structure_factor(ideal_state, qs)
    # several m can name the same wave vector (they differ by a period of the cell): keep one
    out, used = [], []
    for k in np.argsort(-heights):
        q = qs[k]
        if any(np.hypot(*(q - u)) < 1e-6 or np.hypot(*(q + u)) < 1e-6 for u in used):
            continue
        used.append(q)
        out.append((rows[k], q, float(heights[k])))
        if len(out) == count:
            break
    return out


STARS = ((-1, -1, 1, 1, 0), (-2, -1, 1, 2, 0))


def penrose_peaks(state):
    """The ten wave vectors (one of each pair +Q, -Q) of the two stars, for this state's cell
    (or for an open patch)."""
    out = []
    for m in STARS:
        for shift in range(5):
            out.append(peak_vector(state, m[-shift:] + m[:-shift] if shift else m))
    return np.array(out)


def local_order(points, wavevectors, at=None, width=3.0, periods=None):
    """Mean over the wave vectors of A_Q(x) at the places ``at`` (default: the points
    themselves). ``points``: vertex positions (N x 2); on a periodic cell pass ``periods``
    so that the weight uses the nearest image."""
    points = np.asarray(points, dtype=float)
    at = points if at is None else np.asarray(at, dtype=float)
    out = np.zeros(len(at))
    weights = np.empty((len(at), len(points)))
    for k, x in enumerate(at):
        d = wrap(points - x, periods)
        weights[k] = np.exp(-(d * d).sum(axis=1) / (2 * width * width))
    norm = weights.sum(axis=1)
    for q in wavevectors:
        phase = np.exp(1j * (points @ np.asarray(q)))
        out += abs(weights @ phase) / norm
    return out / len(wavevectors)


__all__ = ["STARS", "bright_peaks", "local_order", "penrose_peaks"]
