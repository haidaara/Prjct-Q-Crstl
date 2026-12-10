"""Sandbox feasibility prototype (not project code): integer-lattice Penrose flip model
with carried arrow decorations, E = number of mismatched shared edges."""
import json, math, random, time, sys
from collections import defaultdict, Counter
import numpy as np

E5 = [tuple(1 if i == k else 0 for i in range(5)) for k in range(5)]
def add(v, k, s=1):
    l = list(v); l[k] += s; return tuple(l)

class Model:
    def __init__(self, path):
        ref = json.load(open(path))
        self.lo = []; self.fam = []; self.K0 = []; self.thick = []
        sums = Counter()
        raw = []
        for t in ref["tiles"]:
            n = tuple(int(x) for x in t["lattice_coords"])
            f0, f1 = sorted(int(s["family"]) for s in t["strips"])
            lo = add(add(n, f0, -1), f1, -1)
            raw.append((lo, (f0, f1), t["type"] == "THICK"))
            sums[sum(lo)] += 1
        base = min(sums)  # lower-corner index sums take two values -> K0 = 1 or 2
        for lo, fam, thick in raw:
            self.lo.append(lo); self.fam.append(fam); self.thick.append(thick); self.K0.append(sum(lo) - base + 1)
        self.N = len(self.lo)
        self.star = defaultdict(set)   # vertex -> tile ids
        self.edge = defaultdict(set)   # edge -> tile ids
        for i in range(self.N): self._insert(i)
        self.ref_faces = set(zip(self.lo, self.fam))
        self.verts = list(self.star.keys()); self.vpos = {v: i for i, v in enumerate(self.verts)}
        self.E = sum(self._mis(e) for e in self.edge)
    def corners(self, i):
        lo = self.lo[i]; f0, f1 = self.fam[i]
        a = add(lo, f0); b = add(lo, f1); up = add(a, f1)
        return lo, a, b, up
    def arrows(self, i):
        """(edge, kind, head) for the 4 edges, from the decoration the tile carries."""
        lo, a, b, up = self.corners(i)
        K = self.K0[i]; thick = self.thick[i]
        out = []
        for special, kind in ((lo, 's' if K == 1 else 'd'), (up, 'd' if K == 1 else 's')):
            toward = True if kind == 's' else thick     # verified convention: thick-double toward, thin-double away
            for side in (a, b):
                out.append((frozenset((special, side)), kind, special if toward else side))
        return out
    def _insert(self, i):
        for v in self.corners(i): self.star[v].add(i)
        for e, _, _ in self.arrows(i): self.edge[e].add(i)
    def _remove(self, i):
        for v in self.corners(i):
            s = self.star[v]; s.discard(i)
            if not s: del self.star[v]
        for e, _, _ in self.arrows(i):
            s = self.edge[e]; s.discard(i)
            if not s: del self.edge[e]
    def _mis(self, e):
        ts = self.edge.get(e)
        if not ts or len(ts) != 2: return 0
        i, j = tuple(ts)
        ai = next(x for x in self.arrows(i) if x[0] == e); aj = next(x for x in self.arrows(j) if x[0] == e)
        return 0 if (ai[1] == aj[1] and ai[2] == aj[2]) else 1
    def hexagon(self, v):
        """Return (tiles, steps) if v is a closed 3-valent interior vertex, else None."""
        ts = self.star.get(v)
        if ts is None or len(ts) != 3: return None
        steps = Counter()
        for i in ts:
            for c in self.corners(i):
                d = tuple(x - y for x, y in zip(c, v))
                if sum(abs(x) for x in d) == 1: steps[d] += 1
        if len(steps) != 3 or any(c != 2 for c in steps.values()): return None
        return tuple(ts), list(steps)
    def local_edges(self, ts):
        es = set()
        for i in ts:
            for e, _, _ in self.arrows(i): es.add(e)
        return es
    def flip(self, v, hexa=None):
        """Apply flip at v; returns (new_vertex, dE)."""
        ts, steps = hexa or self.hexagon(v)
        before = sum(self._mis(e) for e in self.local_edges(ts))
        moves = {}
        for i in ts:
            f0, f1 = self.fam[i]
            (d,) = [s for s in steps if s[f0] == 0 and s[f1] == 0]   # the step along the third family
            moves[i] = d
        for i in ts: self._remove(i)
        for i in ts: self.lo[i] = tuple(x + y for x, y in zip(self.lo[i], moves[i]))
        for i in ts: self._insert(i)
        after = sum(self._mis(e) for e in self.local_edges(ts))
        v2 = v
        for s in steps: v2 = tuple(x + y for x, y in zip(v2, s))
        k = self.vpos.pop(v); self.verts[k] = v2; self.vpos[v2] = k
        self.E += after - before
        return v2, after - before
    def sweep(self, T, rng):
        acc = 0
        n = len(self.verts)
        for _ in range(n):
            v = self.verts[rng.randrange(n)]
            h = self.hexagon(v)
            if h is None: continue
            v2, dE = self.flip(v, h)
            if dE > 0 and (T == 0 or rng.random() >= math.exp(-dE / T)):
                self.flip(v2)          # reject: flip back
            else: acc += 1
        return acc
    def missing(self): return len(self.ref_faces - set(zip(self.lo, self.fam)))
    def perp_var(self):
        V = np.array(list(self.star.keys()), dtype=float)
        k = np.arange(5)
        P = np.stack([np.cos(4*np.pi*k/5), -np.sin(4*np.pi*k/5)])
        w = V @ P.T
        return float(((w - w.mean(0))**2).sum(1).mean()), Counter(int(s) for s in V.sum(1))

if __name__ == "__main__":
    m = Model("/tmp/qc/desktop/data/sample_example/processed/penrose_tiling_energy_initialized.json")
    print("tiles", m.N, "vertices", len(m.verts), "E_ref (mismatched edges) =", m.E)
    flippable = [v for v in list(m.verts) if m.hexagon(v)]
    print("flippable vertices on reference:", len(flippable))
    dEs = Counter()
    for v in flippable:
        v2, dE = m.flip(v); dEs[dE] += 1
        _, back = m.flip(v2); assert back == -dE and m.E == 0
    print("single-flip dE (mismatches created) distribution:", dict(sorted(dEs.items())))
    pv, idx = m.perp_var(); print("reference: perp variance %.4f, index values %s, missing %d" % (pv, dict(sorted(idx.items())), m.missing()))
