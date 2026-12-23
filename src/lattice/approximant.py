"""Periodic cells of Tang and Jaric (PRB 41, 4524 (1990), Sec. VI B) by de Bruijn's grid method.

The dual grid is the trace of the lattice planes n_a = const of Z^5 on the plane spanned by
the two integer vectors (their Eq. 6.3)

    u = (P, 0, -P, -Q, Q),   v = (0, P, Q, -Q, -P).

Write a point of that plane as s*u + t*v. Grid family a is the set of lines
u_a*s + v_a*t + gamma_a = integer, and the picture repeats with period 1 in s and in t.
Following de Bruijn (1981, Eqs. 4.3-4.5 and 5.2), every crossing of a line of family a with a
line of family b gives one tile with edge families (a, b), whose lowest corner is
K_c = ceil(u_c*s + v_c*t + gamma_c) at the crossing. Going once round the cell adds u or v to
K, so u and v are the period vectors of the tiling in Z^5.

Everything is done in exact rational arithmetic. The five shifts must add up to zero, which
keeps the vertex index sum(K) within 1..4 (de Bruijn Sec. 5; Tang and Jaric, Appendix), and no
three grid lines may pass through one point (a regular grid).
"""

from fractions import Fraction
from math import ceil, floor

from .arguments import whole
from .checks import check_edge_to_edge
from .state import TilingState

# Default shifts: small, sum zero, no symmetry. Any regular choice gives a valid cell.
DEFAULT_SHIFTS = (Fraction(3, 37), Fraction(7, 41), Fraction(-11, 43), Fraction(13, 47))


class SingularGrid(ValueError):
    """Three grid lines meet in one point: the shifts do not define a single tiling."""


def period_vectors(p, q):
    return (p, 0, -p, -q, q), (0, p, q, -q, -p)


def expected_tile_count(u, v):
    return sum(abs(u[a] * v[b] - u[b] * v[a]) for a in range(5) for b in range(a + 1, 5))


def fibonacci_cell(k):
    """(P, Q) = (F_k, F_(k-1)) of Tang and Jaric Eq. 6.7, with F_0 = 0, F_1 = 1."""
    a, b = 0, 1
    for _ in range(k - 1):
        a, b = b, a + b
    return b, a


def full_shifts(shifts=None):
    shifts = DEFAULT_SHIFTS if shifts is None else tuple(Fraction(x) for x in shifts)
    if len(shifts) == 4:
        shifts = shifts + (-sum(shifts),)
    if len(shifts) != 5 or sum(shifts) != 0:
        raise ValueError("Give four shifts, or five that add up to zero.")
    return shifts


def approximant_faces(u, v, shifts=None):
    """Faces (base, i, j) of the periodic tiling with period vectors u and v.

    Not every pair of integer vectors gives one: when the strain they stand for is so large
    that some tiles turn over (every P < Q, and negative P or Q), the grid method returns a
    set of tiles that lie on top of each other. The result is therefore checked edge by edge
    and vertex by vertex, and refused with a ValueError if tiles overlap.
    """
    gamma = full_shifts(shifts)
    u, v = (tuple(whole(x, f"{name}[{a}]", low=None) for a, x in enumerate(vector))
            for name, vector in (("u", u), ("v", v)))
    if len(u) != 5 or len(v) != 5:
        raise ValueError("A period vector has five components.")
    if sum(u) != 0 or sum(v) != 0:
        raise ValueError("Period vectors must be normal to (1,1,1,1,1).")
    faces = set()
    for a in range(5):
        for b in range(a + 1, 5):
            det = u[a] * v[b] - u[b] * v[a]
            if det == 0:
                continue
            # Lines u_a s + v_a t = ka - gamma_a and u_b s + v_b t = kb - gamma_b.
            # Over the unit square the left sides stay within these integer bounds.
            ranges = []
            for c in (a, b):
                low = min(0, u[c]) + min(0, v[c]) + gamma[c]
                high = max(0, u[c]) + max(0, v[c]) + gamma[c]
                ranges.append(range(floor(low), ceil(high) + 1))
            for ka in ranges[0]:
                ra = ka - gamma[a]
                for kb in ranges[1]:
                    rb = kb - gamma[b]
                    s = Fraction(ra * v[b] - rb * v[a], det)
                    t = Fraction(u[a] * rb - u[b] * ra, det)
                    if not (0 <= s < 1 and 0 <= t < 1):
                        continue
                    base = [0] * 5
                    for c in range(5):
                        if c == a:
                            base[c] = ka
                        elif c == b:
                            base[c] = kb
                        else:
                            value = u[c] * s + v[c] * t + gamma[c]
                            if value.denominator == 1:
                                raise SingularGrid(f"families {a}, {b}, {c} meet at s={s}, t={t}")
                            base[c] = ceil(value)
                    faces.add((tuple(base), a, b))
    faces = sorted(faces, key=lambda f: (f[1], f[2], f[0]))
    if not faces:
        raise ValueError(f"The period vectors {u}, {v} span no area.")
    try:
        check_edge_to_edge(TilingState(faces, periods=(u, v)))
    except AssertionError as error:
        raise ValueError(f"The period vectors {u}, {v} give no tiling: {error}") from None
    return faces


def make_approximant(p, q, shifts=None, four_level=True):
    """TilingState of the (P, Q) cell. Indices are 1..4 with index_offset = 0.
    ValueError for P, Q that give no tiling (see ``approximant_faces``); every P >= Q >= 0
    except (0, 0) that was tried does (gate G04)."""
    p, q = whole(p, "P", low=None), whole(q, "Q", low=None)
    u, v = period_vectors(p, q)
    faces = approximant_faces(u, v, shifts)
    state = TilingState(faces, periods=(u, v), index_offset=0, four_level=four_level,
                        metadata={"generator": "tang_jaric_1990_eq_6_3", "P": p, "Q": q,
                                  "shifts": [str(x) for x in full_shifts(shifts)]})
    if state.n_tiles != expected_tile_count(u, v):
        raise RuntimeError(f"Generated {state.n_tiles} tiles, expected {expected_tile_count(u, v)}.")
    return state
