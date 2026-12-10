"""Fourier measures: phason fluctuation spectrum and diffraction (Tang and Jaric 1990, Sec. II C-D).

Fluctuation spectrum. The square-gradient free energy of Eq. 2.26,
    beta F = integral d2r (K/2) [(grad h~_1)^2 + (grad h~_2)^2],
gives for the continuous field <|h~_j(q)|^2> = A / (K q^2) per component (A = area). Sampled
on the N vertices, S_j(q) = sum_r (h~_j(r) - mean_j) exp(-i q.r), this reads

    <|S_j(q)|^2> = N rho / (K q^2),   rho = N / A,   so   K = 2 N rho / (q^2 <|S_1|^2 + |S_2|^2>).

Summing it over the modes gives back Eq. 2.30, W2 = ln N / (2 pi K) + const, which is the
check of the normalisation (docs/m2/research-note.md). Henley (Random tiling models, Sec.
8.4.2, Eq. 8.3) prefers this to the fit of W2 against ln N because W2 is "polluted" by short
wavelengths. The mean is subtracted first, so a shift of the whole tiling changes nothing.
One state gives one noisy sample of each mode: averages over a run belong to M5.

Diffraction. S_N(Q) = sum_r exp(i Q.r), I_N(Q) = |S_N(Q)|^2 / N (Eqs. 2.23-2.24), with a peak
for every integer vector m (Eq. 2.16): on an open patch at Q = (4 pi / 5) sum m_a e_par_a
(Eq. 2.17, a = 1); on a periodic cell at the reciprocal vector of the cell that the same m
selects, Q.r(u) = 2 pi m.u and Q.r(v) = 2 pi m.v (the shifted position of Eqs. 2.18-2.22,
taken from the integers). |S|^2 does not change under any translation.
"""

from functools import lru_cache
from math import pi

import numpy as np

from ..lattice.state import E_PAR
from .perp import (cell_matrix, perp_map, polygon_area_and_moment, resolve_strain,
                   window_polygons)

_EPAR = np.array(E_PAR)


def vertex_arrays(state, strain="auto"):
    """(labels N x 5, positions N x 2, h~ N x 2) in slot order."""
    labels = np.array(state.slot_vert, dtype=float)
    columns = np.array(perp_map(resolve_strain(state, strain)))
    return labels, labels @ _EPAR, labels @ columns


def cell_area(state):
    r = cell_matrix(state.periods)
    return abs(r[0][0] * r[1][1] - r[0][1] * r[1][0])


def reciprocal_basis(state):
    """2 x 2 array whose rows b1, b2 satisfy b_i . r(period_j) = 2 pi delta_ij."""
    if state.periods is None:
        raise ValueError("Reciprocal vectors need a periodic cell.")
    return 2 * pi * np.linalg.inv(np.array(cell_matrix(state.periods)))


def small_wavevectors(state, max_index=2):
    """[(m1, m2), q] for the non-zero reciprocal vectors with |m1|, |m2| <= max_index, one of
    each pair +q, -q, sorted by length."""
    basis = reciprocal_basis(state)
    out = []
    for m1 in range(0, max_index + 1):
        for m2 in range(-max_index, max_index + 1):
            if m1 == 0 and m2 <= 0:
                continue
            out.append(((m1, m2), m1 * basis[0] + m2 * basis[1]))
    out.sort(key=lambda item: float(item[1] @ item[1]))
    return out


def mode_power(h, r, q):
    """|S_1(q)|^2 + |S_2(q)|^2 with S_j(q) = sum_r h_j(r) exp(-i q.r), for arrays h (N x 2,
    mean already removed) and r (N x 2)."""
    s = (h * np.exp(-1j * (r @ np.asarray(q, dtype=float)))[:, None]).sum(axis=0)
    return float((abs(s) ** 2).sum())


@lru_cache(maxsize=4096)
def smoothing_factor(q_length, radius=2.0):
    """Fourier transform of the smearing kernel of Jeong and Steinhardt (PRB 48, 9394 (1993),
    Eq. 15, read on the page): K(x) = Theta(radius - r) / (2 pi radius r), which is
    1/(4 pi r) inside r < 2 for their radius 2. It integrates to 1, and its transform is
    (1/(q R)) * integral_0^(qR) J_0(t) dt. Radius 0 means no smoothing."""
    x = q_length * radius
    if x < 1e-9:
        return 1.0
    t = np.linspace(0.0, x, 400)
    theta = np.linspace(0.0, pi, 400)
    # J_0(t) = (1/pi) integral_0^pi cos(t sin theta) d theta, trapezoid rule (end values are 1)
    j0 = (np.cos(np.outer(t, np.sin(theta))).sum(axis=1) - 1.0) / 399
    return float(((j0[:-1] + j0[1:]) / 2).sum() * (t[1] - t[0]) / x)


def _f0(a):
    """integral_0^1 exp(-i a s) ds."""
    small = abs(a) < 1e-6
    safe = np.where(small, 1.0, a)
    return np.where(small, 1 - 0.5j * a, (1 - np.exp(-1j * safe)) / (1j * safe))


def _f1(a):
    """integral_0^1 s exp(-i a s) ds."""
    small = abs(a) < 1e-4
    safe = np.where(small, 1.0, a)
    return np.where(small, 0.5 - 1j * a / 3, (np.exp(-1j * safe) * (1j * safe + 1) - 1) / safe ** 2)


def surface_arrays(state):
    """Per present tile: position of the base, the two edge vectors, h~ at the base and its
    two edge steps, and the area. h~ is affine on a tile, so these define the whole surface."""
    columns = np.array(perp_map(resolve_strain(state, "auto")))
    serials = [t for t in range(len(state.tile_base)) if state.tile_present[t]]
    base = np.array([state.tile_base[t] for t in serials], dtype=float)
    ti = np.array([state.tile_i[t] for t in serials])
    tj = np.array([state.tile_j[t] for t in serials])
    ei, ej = _EPAR[ti], _EPAR[tj]
    area = abs(ei[:, 0] * ej[:, 1] - ei[:, 1] * ej[:, 0])
    return base @ _EPAR, ei, ej, base @ columns, columns[ti], columns[tj], area


def surface_power(arrays, q, radius=0.0):
    """|h~_1(q)|^2 + |h~_2(q)|^2 for the continuous surface, h~(q) = integral d2r h~(r)
    exp(-i q.r), done exactly tile by tile and multiplied by the smoothing factor.

    The surface is the piecewise-linear interpolation of h~ over the tiles (h~ is affine on
    each rhombus). On a periodic cell and a reciprocal vector q a constant added to h~ drops
    out by itself, so nothing has to be subtracted.
    """
    r0, ei, ej, h0, gi, gj, area = arrays
    q = np.asarray(q, dtype=float)
    a, b = ei @ q, ej @ q
    f0a, f0b, f1a, f1b = _f0(a), _f0(b), _f1(a), _f1(b)
    weight = area * np.exp(-1j * (r0 @ q))
    total = ((weight * f0a * f0b)[:, None] * h0 + (weight * f1a * f0b)[:, None] * gi
             + (weight * f0a * f1b)[:, None] * gj).sum(axis=0)
    total = total * smoothing_factor(float(np.hypot(*q)), radius)
    return float((abs(total) ** 2).sum())


def phason_spectrum(state, max_index=2, method="vertices", radius=0.0):
    """One sample of the fluctuation spectrum on a periodic cell.

    method "vertices": plain sum over the vertices, S_j(q) = sum (h~_j - mean) exp(-i q.r);
        power = |S_1|^2 + |S_2|^2 and K = 2 N rho / (q2 power).
    method "surface": the interpolated surface (``surface_power``); K = 2 A / (q2 power).
        ``radius`` > 0 smears it with the kernel of Jeong and Steinhardt 1993 (their radius: 2).

    Measured at infinite temperature on the 1,364-tile cell (scripts/m2/spectrum_methods.py;
    published K = 0.740 +/- 0.032): the surface without smoothing gives 0.73 to 0.75 at every
    |q| up to 1.5; the vertex sum agrees below |q| = 0.5 and falls to 0.65 at 1 to 1.5, as
    Jeong and Steinhardt report for it; the smeared surface rises to 2.1, because the kernel
    damps the short waves and this estimator does not divide its transform out again. So the
    surface with radius 0 is the estimator to use, and the kernel is kept as an option.

    Returns a list of {"m", "q", "q2", "power", "K"}, K being what this single mode would give
    alone. Average ``power`` over independent states before turning it into K
    (``stiffness_from_power`` or ``stiffness_from_surface_power``).
    """
    area = cell_area(state)
    out = []
    if method == "vertices":
        _, r, h = vertex_arrays(state)
        h = h - h.mean(axis=0)
        n = len(r)
        scale = 2 * n * n / area
    elif method == "surface":
        arrays = surface_arrays(state)
        scale = 2 * area
    else:
        raise ValueError(f"Unknown method {method!r}.")
    for m, q in small_wavevectors(state, max_index):
        power = mode_power(h, r, q) if method == "vertices" else surface_power(arrays, q, radius)
        q2 = float(q @ q)
        out.append({"m": m, "q": (float(q[0]), float(q[1])), "q2": q2, "power": power,
                    "K": scale / (q2 * power) if power > 0 else float("inf")})
    return out


def stiffness_from_surface_power(q2, mean_power, area):
    """K from the averaged power of one mode of the continuous surface: K = 2 A / (q^2 <power>)."""
    return 2 * area / (q2 * mean_power)


def stiffness_from_power(q2, mean_power, n_vertices, area):
    """K from the averaged power of one mode: K = 2 N rho / (q^2 <power>)."""
    return 2 * n_vertices * (n_vertices / area) / (q2 * mean_power)


# ---------------------------------------------------------------------- diffraction
def peak_vector(state, m):
    """Wave vector of the peak with integer indices m = (m0, ..., m4)."""
    m = np.array(m, dtype=float)
    if state.periods is None:
        return (4 * pi / 5) * (m @ _EPAR)
    u, v = (np.array(p, dtype=float) for p in state.periods)
    return np.array([m @ u, m @ v]) @ reciprocal_basis(state)


def structure_factor(state, wavevectors):
    """I_N(Q)/N = |sum_r exp(i Q.r)|^2 / N^2 for each Q: 1 when all vertices scatter in phase."""
    _, r, _ = vertex_arrays(state)
    qs = np.atleast_2d(np.array(wavevectors, dtype=float))
    amplitude = np.exp(1j * (r @ qs.T)).sum(axis=0)
    return abs(amplitude) ** 2 / len(r) ** 2


def peak_height(state, m):
    return float(structure_factor(state, [peak_vector(state, m)])[0])


def _polygon_samples(polygon, n=40):
    """Points and equal weights for a quadrature over a convex polygon (fan of triangles
    from the centroid, each cut into n^2 small triangles, sampled at their centroids)."""
    _, (cx, cy), _ = polygon_area_and_moment(polygon)
    centre = np.array([cx, cy])
    pts, weights = [], []
    ii, jj = np.meshgrid(np.arange(n), np.arange(n), indexing="ij")
    keep = ii + jj < n
    lower = np.stack([(ii[keep] + 1 / 3) / n, (jj[keep] + 1 / 3) / n], axis=1)
    keep2 = ii + jj < n - 1
    upper = np.stack([(ii[keep2] + 2 / 3) / n, (jj[keep2] + 2 / 3) / n], axis=1)
    bary = np.concatenate([lower, upper])
    for k in range(len(polygon)):
        a = np.array(polygon[k]) - centre
        b = np.array(polygon[(k + 1) % len(polygon)]) - centre
        pts.append(centre + bary[:, :1] * a + bary[:, 1:] * b)
        area = abs(a[0] * b[1] - a[1] * b[0]) / 2
        weights.append(np.full(len(bary), area / len(bary)))
    return np.concatenate(pts), np.concatenate(weights)


def ideal_peak_height(state, m, samples=40):
    """Height I_N/N the peak m would have if the vertices filled the four windows uniformly.

    For a vertex n, 2 pi m.n - Q.r(n) is linear in n and vanishes on the periods, so it is
    a.h~(n) + b*sum(n) for one vector a and one number b (zero strain: a = Q_perp of
    Eq. 2.20, b = 2 pi sum(m) / 5). The amplitude is then the transform of the windows:
    |sum_k f_k exp(-i b k) <exp(-i a.w)>_(W_k)|^2 with f_k the share of window k in area.
    The window phase only turns the amplitude, so it is left out.
    """
    strain = resolve_strain(state, "auto")
    columns = np.array(perp_map(strain))
    q = peak_vector(state, m)
    target = 2 * pi * np.array(m, dtype=float) - _EPAR @ q
    design = np.column_stack([columns, np.ones(5)])
    (ax, ay, b), residual, *_ = np.linalg.lstsq(design, target, rcond=None)
    if np.abs(design @ np.array([ax, ay, b]) - target).max() > 1e-8:
        raise RuntimeError("Peak phase is not a function of the perpendicular coordinates.")
    amplitude = 0j
    total = 0.0
    for k, polygon in window_polygons(tuple(map(tuple, columns))).items():
        pts, weights = _polygon_samples(polygon, samples)
        amplitude += np.exp(-1j * b * k) * (weights * np.exp(-1j * (pts @ np.array([ax, ay])))).sum()
        total += weights.sum()
    return float(abs(amplitude / total) ** 2)


def peak_profile(state, m, half_width, steps=20):
    """Scan I_N/N on a square grid of wave vectors round the peak m (open patches: on a
    periodic cell only the reciprocal vectors of the cell carry information).

    Returns {"Q", "height", "max_height", "max_offset", "fwhm_x", "fwhm_y"}: height at the
    nominal position, the largest value on the grid and where it is, and the full widths at
    half of ``max_height`` along x and y through the maximum (None when the scan is too
    narrow to reach half height). For an ideal patch the width is set by the patch size.
    """
    q0 = peak_vector(state, m)
    offsets = np.linspace(-half_width, half_width, 2 * steps + 1)
    gx, gy = np.meshgrid(offsets, offsets, indexing="ij")
    qs = np.stack([q0[0] + gx.ravel(), q0[1] + gy.ravel()], axis=1)
    values = structure_factor(state, qs).reshape(gx.shape)
    ix, iy = np.unravel_index(values.argmax(), values.shape)
    peak = values[ix, iy]

    def fwhm(line, centre):
        half = peak / 2
        left = right = None
        for k in range(centre, 0, -1):
            if line[k - 1] < half <= line[k]:
                left = offsets[k] - (line[k] - half) / (line[k] - line[k - 1]) * (offsets[k] - offsets[k - 1])
                break
        for k in range(centre, len(line) - 1):
            if line[k + 1] < half <= line[k]:
                right = offsets[k] + (line[k] - half) / (line[k] - line[k + 1]) * (offsets[k + 1] - offsets[k])
                break
        return None if left is None or right is None else float(right - left)

    return {"Q": (float(q0[0]), float(q0[1])), "height": float(values[steps, steps]),
            "max_height": float(peak), "max_offset": (float(offsets[ix]), float(offsets[iy])),
            "fwhm_x": fwhm(values[:, iy], ix), "fwhm_y": fwhm(values[ix, :], iy)}
