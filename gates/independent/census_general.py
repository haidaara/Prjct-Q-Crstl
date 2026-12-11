"""Census of the four-level tilings of a periodic cell WITHOUT flips, for any period pair.

Copied from the Independent review of M2 (independent-review/m2/census_without_flips.py, which
only handled u = (P,0,-P,-Q,Q), v = (0,P,Q,-Q,-P)). Changes for G20, and nothing else:
  * the periods U, V are arguments (any integer zero-sum pair whose (0,1) block is invertible);
  * red() reduces coordinate 0 modulo d1 with w1 = aU + bV (first entry gcd(U0, V0)) and then
    coordinate 1 modulo d2 with w2 = (V0/g)U - (U0/g)V (first entry 0): a fundamental domain
    for any such lattice (Hermite form);
  * canonical() also returns k = the number of anchor vertices giving the canonical image,
    which is the number of zero-sum shifts (mod the periods) that map the tiling onto itself;
  * run(U, V) returns {canonical state: k}; no pickle is written.
Does not use the core (src/) or any flip.
"""
import sys
from math import cos, sin, pi

U = V = TYPES = NT = W1 = W2 = None


def setup(u, v):
    global U, V, TYPES, NT, W1, W2
    U, V = tuple(u), tuple(v)
    TYPES = {(a, b): abs(U[a] * V[b] - U[b] * V[a]) for a in range(5) for b in range(a + 1, 5)}
    NT = sum(TYPES.values())
    g, a, b = _egcd(U[0], V[0])
    w1 = [a * x + b * y for x, y in zip(U, V)]
    if w1[0] < 0:
        w1 = [-x for x in w1]
    w2 = [(V[0] // g) * x - (U[0] // g) * y for x, y in zip(U, V)]
    if w2[1] < 0:
        w2 = [-x for x in w2]
    assert w1[0] > 0 and w2[0] == 0 and w2[1] > 0
    W1, W2 = tuple(w1), tuple(w2)


def _egcd(x, y):
    if y == 0:
        return (abs(x), 1 if x >= 0 else -1, 0)
    g, a, b = _egcd(y, x % y)
    return (g, b, a - (x // y) * b)


def red(n):
    """Representative of n modulo the period lattice: 0 <= n0 < W1[0], then 0 <= n1 < W2[1]."""
    n = list(n)
    a = n[0] // W1[0]
    if a:
        n = [x - a * y for x, y in zip(n, W1)]
    b = n[1] // W2[1]
    if b:
        n = [x - b * y for x, y in zip(n, W2)]
    return tuple(n)


def direction(family, sign):
    """Direction of sign*e_family in units of 36 degrees; e_a at angle -72a degrees."""
    return (-2 * family + (0 if sign > 0 else 5)) % 10


DIR = {}
for f in range(5):
    for s in (1, -1):
        DIR[direction(f, s)] = (f, s)


def corners_with_sectors(base, i, j):
    """[(corner label, sector mask)] for the four corners of face (base, i, j)."""
    out = []
    for si, sj in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
        c = list(base)
        if si < 0:
            c[i] += 1
        if sj < 0:
            c[j] += 1
        d1, d2 = direction(i, si), direction(j, sj)
        w = (d2 - d1) % 10
        if w <= 4:
            start, width = d1, w
        else:
            start, width = d2, 10 - w
        mask = 0
        for k in range(width):
            mask |= 1 << ((start + k) % 10)
        out.append((tuple(c), mask))
    return out


FULL = (1 << 10) - 1


def search(k0):
    p0 = red((k0, 0, 0, 0, 0))
    cover = {p0: 0}
    faces = set()
    count = {t: 0 for t in TYPES}
    found = []

    def rec():
        if len(faces) == NT:
            if all(m == FULL for m in cover.values()):
                found.append(frozenset(faces))
            return
        # most covered incomplete vertex
        best = None
        for v, m in cover.items():
            if m != FULL:
                c = bin(m).count("1")
                if best is None or c > best[0]:
                    best = (c, v)
        if best is None:
            return
        v, m = best[1], cover[best[1]]
        if m == 0:
            # empty start vertex: some tile covers sector 0; try every (start, width) holding it
            options = [((-o) % 10, w) for o in range(4) for w in range(o + 1, 5)]
        else:
            d = next(d for d in range(10) if not (m >> d) & 1 and (m >> ((d - 1) % 10)) & 1)
            options = [(d, w) for w in range(1, 5)]
        for d, w in options:
            fa, sa = DIR[d]
            fb, sb = DIR[(d + w) % 10]
            if fb == fa:
                continue
            i, j = min(fa, fb), max(fa, fb)
            if count[(i, j)] >= TYPES[(i, j)]:
                continue
            base = list(v)
            if sa < 0:
                base[fa] -= 1
            if sb < 0:
                base[fb] -= 1
            idx = sum(base)
            if not (1 <= idx and idx + 2 <= 4):
                continue
            base = red(base)
            key = (base, i, j)
            if key in faces:
                continue
            cs = [(red(c), mk) for c, mk in corners_with_sectors(base, i, j)]
            # a corner may coincide with another after reduction only on tiny cells; merge masks
            merged = {}
            ok = True
            for c, mk in cs:
                if merged.get(c, 0) & mk:
                    ok = False
                    break
                merged[c] = merged.get(c, 0) | mk
            if not ok:
                continue
            if any(cover.get(c, 0) & mk for c, mk in merged.items()):
                continue
            new = [c for c in merged if c not in cover]
            for c, mk in merged.items():
                cover[c] = cover.get(c, 0) | mk
            faces.add(key)
            count[(i, j)] += 1
            rec()
            count[(i, j)] -= 1
            faces.discard(key)
            for c, mk in merged.items():
                cover[c] ^= mk
            for c in new:
                del cover[c]

    rec()
    return found


def vertices(fs):
    out = set()
    for base, i, j in fs:
        for c, _ in corners_with_sectors(base, i, j):
            out.add(red(c))
    return out


def canonical(fs):
    vs = vertices(fs)
    kmin = min(sum(v) for v in vs)
    p = (kmin, 0, 0, 0, 0)
    best = None
    for v in vs:
        if sum(v) != kmin:
            continue
        d = [a - b for a, b in zip(p, v)]
        img = tuple(sorted((red(tuple(x + y for x, y in zip(b, d))), i, j) for b, i, j in fs))
        if best is None or img < best:
            best, k = img, 1
        elif img == best:
            k += 1
    return best, k


def run(u, v):
    """{canonical state: k} over all four-level tilings of the cell with periods u, v."""
    setup(u, v)
    states = {}
    for k0 in (1, 2, 3, 4):
        for fs in search(k0):
            key, k = canonical(fs)
            if states.setdefault(key, k) != k:
                raise AssertionError("k differs between two roots of one state")
    for s in states:
        c = {}
        for _, i, j in s:
            c[(i, j)] = c.get((i, j), 0) + 1
        assert all(c.get(t, 0) == n for t, n in TYPES.items()), c
        assert len(vertices(s)) == NT
    return states
