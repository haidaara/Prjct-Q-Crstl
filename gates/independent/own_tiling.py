"""Own four-level tiling on a Tang-Jaric periodic cell (independent review of M6).

No project code is used for the dynamics or the energy. A state is a set of faces
(base 5-vector reduced by the periods, i, j) with i < j. Index of a vertex = coordinate sum
(the periods have zero sum, so reduction keeps it). Energy (same rule as my M3 review): an edge
of family f whose LOW end has index 2 (high end 3) is bad when its two tiles disagree on whether
the tile is acute at that low end. A flip moves a threefold vertex v to v + d1 + d2 + d3 (its three
edge vectors) and is allowed only if the new index stays in 1..4 (four levels).
"""
from math import cos, sin, pi
import random

EPAR = [(cos(2 * pi * a / 5), sin(2 * pi * a / 5)) for a in range(5)]
E = [tuple(1 if k == a else 0 for k in range(5)) for a in range(5)]


def add(a, b, s=1):
    return tuple(x + s * y for x, y in zip(a, b))


class Cell:
    def __init__(self, P, Q, faces):
        self.P = P
        self.U = (P, 0, -P, -Q, Q)
        self.V = (0, P, Q, -Q, -P)
        self.faces = set()
        self.at = {}          # vertex -> set of faces touching it
        self.edges = {}       # (low end, family) -> {face: acute at low end}
        for f in faces:
            self._add_face((self.red(f[0]), f[1], f[2]))
        self.verts = sorted(self.at)
        self.slot = {v: k for k, v in enumerate(self.verts)}
        self.energy = sum(self._bad(k) for k in self.edges)

    def red(self, n):
        n = list(n)
        a = n[0] // self.P
        if a:
            n = [x - a * y for x, y in zip(n, self.U)]
        b = n[1] // self.P
        if b:
            n = [x - b * y for x, y in zip(n, self.V)]
        return tuple(n)

    def corners(self, f):
        b, i, j = f
        return [b, self.red(add(b, E[i])), self.red(add(b, E[j])), self.red(add(add(b, E[i]), E[j]))]

    def _edge_entries(self, f):
        """(key, acute-at-low-end) of the index-2-3 edges of face f."""
        b, i, j = f
        out = []
        for fam, other in ((i, j), (j, i)):
            for off in (0, 1):
                lo = add(b, E[other], off)
                if sum(lo) != 2:
                    continue
                d = EPAR[other] if off == 0 else (-EPAR[other][0], -EPAR[other][1])
                acute = EPAR[fam][0] * d[0] + EPAR[fam][1] * d[1] > 0
                out.append(((self.red(lo), fam), acute))
        return out

    def _add_face(self, f):
        self.faces.add(f)
        for c in self.corners(f):
            self.at.setdefault(c, set()).add(f)
        for k, a in self._edge_entries(f):
            self.edges.setdefault(k, {})[f] = a

    def _remove_face(self, f):
        self.faces.remove(f)
        for c in self.corners(f):
            s = self.at[c]
            s.discard(f)
            if not s:
                del self.at[c]
        for k, a in self._edge_entries(f):
            d = self.edges[k]
            del d[f]
            if not d:
                del self.edges[k]

    def _bad(self, k):
        d = self.edges.get(k)
        if not d or len(d) < 2:
            return 0
        a, b = d.values()
        return 1 if a != b else 0

    def hexagon(self, v):
        """The plan of a flip at v: (new vertex, old faces, new faces), or None."""
        fs = self.at.get(v, ())
        if len(fs) != 3:
            return None
        dirs = []
        for f in fs:
            b, i, j = f
            cs = self.corners(f)
            if cs.count(v) != 1:
                return None
            k = cs.index(v)
            di = E[i] if k in (0, 2) else tuple(-x for x in E[i])
            dj = E[j] if k in (0, 1) else tuple(-x for x in E[j])
            dirs += [di, dj]
        u = sorted(set(dirs))
        if len(u) != 3 or any(dirs.count(d) != 2 for d in u):
            return None
        fams = [next(a for a in range(5) if d[a]) for d in u]
        if len(set(fams)) != 3:
            return None
        nv = add(add(add(v, u[0]), u[1]), u[2])
        if not 1 <= sum(nv) <= 4:
            return "FORBIDDEN"
        new = []
        for x in range(3):
            for y in range(x + 1, 3):
                d1, d2 = tuple(-c for c in u[x]), tuple(-c for c in u[y])
                a, b = fams[x], fams[y]
                s1, s2 = d1[a], d2[b]
                base = add(add(nv, E[a], min(s1, 0)), E[b], min(s2, 0))
                i, j = (a, b) if a < b else (b, a)
                new.append((self.red(base), i, j))
        return self.red(nv), list(fs), new

    def flip(self, v, plan=None):
        """Carry out the flip at v; returns the energy change (or None if no flip)."""
        plan = plan or self.hexagon(v)
        if plan is None or plan == "FORBIDDEN":
            return None
        nv, old, new = plan
        keys = {k for f in old + new for k, _ in self._edge_entries(f)}
        before = sum(self._bad(k) for k in keys)
        for f in old:
            self._remove_face(f)
        for f in new:
            self._add_face(f)
        after = sum(self._bad(k) for k in keys)
        s = self.slot.pop(v)
        self.verts[s] = nv
        self.slot[nv] = s
        self.energy += after - before
        return after - before

    def recount(self):
        return sum(self._bad(k) for k in self.edges)

    def key(self):
        """Name of the state up to zero-sum shifts: faces moved so that an anchor vertex of the
        rarest kind sits at (sum, 0, 0, 0, 0), reduced and sorted; the least over anchors."""
        def kind(v):
            dirs = []
            for f in self.at[v]:
                k = self.corners(f).index(v)
                b, i, j = f
                dirs += [(i, 1 if k in (0, 2) else -1), (j, 1 if k in (0, 1) else -1)]
            return (sum(v), tuple(sorted(set(dirs))))
        kinds = {}
        for v in self.verts:
            kinds.setdefault(kind(v), []).append(v)
        anchors = min(kinds.values(), key=lambda vs: (len(vs), kind(vs[0])))
        best = None
        for a in anchors:
            shift = tuple(-x for x in a)
            shift = (shift[0] + sum(a),) + shift[1:]
            k = tuple(sorted((self.red(add(b, shift)), i, j) for b, i, j in self.faces))
            if best is None or k < best:
                best = k
        return best

    def copy(self):
        c = Cell.__new__(Cell)
        c.P, c.U, c.V = self.P, self.U, self.V
        c.faces = set(self.faces)
        c.at = {k: set(v) for k, v in self.at.items()}
        c.edges = {k: dict(v) for k, v in self.edges.items()}
        c.verts = list(self.verts)
        c.slot = dict(self.slot)
        c.energy = self.energy
        return c


def costs(cell):
    """{vertex: energy change} of every allowed flip, without changing the cell."""
    out = {}
    for v in list(cell.verts):
        plan = cell.hexagon(v)
        if plan is None or plan == "FORBIDDEN":
            continue
        c = cell.copy()
        out[v] = c.flip(v, plan)
    return out


def sweep_run(cell, attempts, beta, rng):
    """Uniform-pick Metropolis: pick a vertex slot, flip if allowed, accept with min(1, e^-beta dE).
    beta = None: infinite temperature; beta = 'inf': zero temperature (accept dE <= 0)."""
    import math
    n = len(cell.verts)
    for _ in range(attempts):
        v = cell.verts[rng.randrange(n)]
        plan = cell.hexagon(v)
        if plan is None or plan == "FORBIDDEN":
            continue
        if beta is None:
            cell.flip(v, plan)
            continue
        nv, old, new = plan
        keys = {k for f in old + new for k, _ in cell._edge_entries(f)}
        before = sum(cell._bad(k) for k in keys)
        d = cell.flip(v, plan)
        if d <= 0 or (beta != "inf" and rng.random() < math.exp(-beta * d)):
            continue
        # undo: flip back at the new vertex
        cell.flip(nv)
