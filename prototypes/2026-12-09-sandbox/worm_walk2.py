# Four-level model (Tang-Jaric energy in de Bruijn's arrow-free form) on the 4,406-tile reference:
# what does a mismatch cost when it moves along a worm by successive single flips?
# Energy H = number of shared edges between an index-2 and an index-3 vertex whose two rhombi
# disagree (one acute, one obtuse) at the same end. Flips that would create an index outside 1..4 are forbidden.
import json, sys
from collections import Counter
ref = json.load(open("/tmp/qc/desktop/data/sample_example/processed/penrose_tiling_energy_initialized.json"))
def add(v, f, s=1): return tuple(v[i] + (s if i == f else 0) for i in range(5))
tiles = set()
for t in ref["tiles"]:
    n = tuple(int(x) for x in t["lattice_coords"])
    f0, f1 = sorted(int(s["family"]) for s in t["strips"])
    tiles.add((add(add(n, f0, -1), f1, -1), f0, f1))
def corners(t):
    lo, f0, f1 = t
    return (lo, add(lo, f0), add(lo, f1), add(add(lo, f0), f1))
def thick(t): return min((t[2] - t[1]) % 5, (t[1] - t[2]) % 5) == 1
vt = {}
for t in tiles:
    for c in corners(t): vt.setdefault(c, set()).add(t)
C = 1 - min(sum(v) for v in vt)
def idx(v): return sum(v) + C
def mismatch(p, q):
    ip, iq = idx(p), idx(q)
    if {ip, iq} != {2, 3}: return 0
    ts = vt.get(p, set()) & vt.get(q, set())
    if len(ts) != 2: return 0
    hi = p if ip > iq else q
    ac = []
    for t in ts:
        cs = corners(t)
        ac.append(thick(t) if hi in (cs[0], cs[3]) else (not thick(t)))
    return int(ac[0] != ac[1])
def hexagon(v):
    """If v is the centre of a closed hexagon of three rhombi, return (p, (a,b,c), bits of v); else None."""
    ts = vt.get(v, ())
    if len(ts) != 3: return None
    fams = sorted({f for t in ts for f in t[1:]})
    if len(fams) != 3: return None
    a, b, c = fams
    p = tuple(min(t[0][i] for t in ts) for i in range(5))
    d = tuple(v[i] - p[i] for i in range(5))
    bits = (d[a], d[b], d[c])
    if any(x not in (0, 1) for x in bits) or sum(abs(x) for x in d) != sum(bits): return None
    want = {(add(p, c, bits[2]), a, b), (add(p, a, bits[0]), b, c), (add(p, b, bits[1]), a, c)}
    return (p, (a, b, c), bits) if want == set(ts) else None
def faces(p, fam, bits):
    a, b, c = fam
    return [(add(p, c, bits[2]), a, b), (add(p, a, bits[0]), b, c), (add(p, b, bits[1]), a, c)]
def local_edges(p, fam):
    a, b, c = fam
    vs = {}
    for x in (0, 1):
        for y in (0, 1):
            for z in (0, 1):
                vs[(x, y, z)] = add(add(add(p, a, x), b, y), c, z)
    out = []
    ks = list(vs)
    for i in range(8):
        for j in range(i + 1, 8):
            if sum(abs(ks[i][k] - ks[j][k]) for k in range(3)) == 1: out.append((vs[ks[i]], vs[ks[j]]))
    return out
def flip(v, h=None):
    """Flip the hexagon centred at v. Returns (new centre, dE) or None if not a hexagon or index-forbidden."""
    h = h or hexagon(v)
    if h is None: return None
    p, fam, bits = h
    nb = tuple(1 - x for x in bits)
    a, b, c = fam
    v2 = add(add(add(p, a, nb[0]), b, nb[1]), c, nb[2])
    if not 1 <= idx(v2) <= 4: return "forbidden"
    es = local_edges(p, fam)
    e0 = sum(mismatch(x, y) for x, y in es)
    for t in faces(p, fam, bits):
        tiles.discard(t)
        for cnr in corners(t):
            vt[cnr].discard(t)
            if not vt[cnr]: del vt[cnr]
    for t in faces(p, fam, nb):
        tiles.add(t)
        for cnr in corners(t): vt.setdefault(cnr, set()).add(t)
    e1 = sum(mismatch(x, y) for x, y in es)
    return v2, e1 - e0
def kind(h):
    p, fam, bits = h
    n_thick = sum(thick((p, x, y)) for x, y in ((fam[0], fam[1]), (fam[1], fam[2]), (fam[0], fam[2])))
    return "D" if n_thick == 2 else "Q"      # D: 2 thick + 1 thin, Q: 2 thin + 1 thick
def ring(h):
    p, fam, bits = h
    a, b, c = fam
    return [add(add(add(p, a, x), b, y), c, z) for x in (0, 1) for y in (0, 1) for z in (0, 1)]
# 0. perfect tiling
E0 = 0
seen = set()
for t in tiles:
    cs = corners(t)
    for x, y in ((cs[0], cs[1]), (cs[0], cs[2]), (cs[1], cs[3]), (cs[2], cs[3])):
        k = frozenset((x, y))
        if k not in seen: seen.add(k); E0 += mismatch(x, y)
flippable0 = {v: hexagon(v) for v in list(vt) if hexagon(v)}
print("tiles", len(tiles), "energy of the reference", E0, "hexagon centres", len(flippable0),
      "by kind and centre index", sorted(Counter((kind(h), idx(v)) for v, h in flippable0.items()).items()))

# Neighbour hexagons: already flippable in the perfect tiling, outline shares an edge with the first one, no tile in common.
ringset = {v: set(ring(h)) - {v} for v, h in flippable0.items()}          # outline vertices (cube minus the centre; the antipode is absent from the tiling)
def outline_edges(v):
    h = flippable0[v]; p, fam, bits = h
    anti = add(add(add(p, fam[0], 1 - bits[0]), fam[1], 1 - bits[1]), fam[2], 1 - bits[2])
    return {frozenset(e) for e in local_edges(p, fam) if v not in e and anti not in e}
oe = {v: outline_edges(v) for v in flippable0}
by_edge = {}
for v, es in oe.items():
    for e in es: by_edge.setdefault(e, []).append(v)
nbrs = {v: set() for v in flippable0}
overlap = {v: set() for v in flippable0}
tiles_of = {v: set(vt[v]) for v in flippable0}
for e, vs in by_edge.items():
    for x in vs:
        for y in vs:
            if x != y:
                (overlap if tiles_of[x] & tiles_of[y] else nbrs)[x].add(y)
print("edge-sharing neighbour hexagons per hexagon:", sorted(Counter(len(s) for s in nbrs.values()).items()))
print("tile-sharing hexagons per hexagon:", sorted(Counter(len(s) for s in overlap.values()).items()))
def edge_idx(e):
    a, b = tuple(e); return tuple(sorted((idx(a), idx(b))))
one = Counter(); two = Counter(); three = Counter(); best = Counter(); chain = Counter()
for v in flippable0:
    hv = hexagon(v)
    v1, d1 = flip(v, hv)
    lows = 0
    for w in nbrs[v]:
        hw = hexagon(w)
        shared = sorted(edge_idx(e) for e in oe[v] & oe[w])
        w1, d2 = flip(w, hw)
        two[(kind(flippable0[v]), kind(flippable0[w]), tuple(shared), d1, d1 + d2)] += 1
        if d2 <= 0: lows += 1
        for u in nbrs[w]:
            if u == v or u in overlap[v] or u in nbrs[v]: continue
            hu = hexagon(u)
            if hu is None: continue
            u1, d3 = flip(u, hu)
            three[(d1, d1 + d2, d1 + d2 + d3)] += 1
            flip(u1)
        flip(w1)
    best[(d1, lows)] += 1
    flip(v1)
assert len(tiles) == len(ref["tiles"])
print("\nF. second flip at an edge-sharing neighbour hexagon: (first kind, second kind, index pairs of the shared edge(s), E after 1, E after 2) -> count")
for k, n in sorted(two.items()): print("  ", k, n)
print("\nG. per first flip: (E after 1, number of neighbours whose flip does not raise the energy) -> count")
for k, n in sorted(best.items()): print("  ", k, n)
print("\nH. third flip, at a neighbour of the second hexagon that does not touch the first: (E1, E2, E3) -> count")
for k, n in sorted(three.items()): print("  ", k, n)
# I. walk: from each first flip, keep flipping a not-yet-flipped neighbour that does not raise the energy; how far does it go and what are the energies?
import random
random.seed(1)
walk_len = Counter(); walk_E = Counter()
for v in flippable0:
    done = [v]; path = []
    v1, d = flip(v); E = d; undo = [v1]; seq = [E]
    cur = v
    while len(done) < 40:
        opts = []
        for w in nbrs[cur]:
            if w in done or hexagon(w) is None: continue
            w1, d2 = flip(w)
            if d2 <= 0: opts.append((w, d2))
            flip(w1)
        if not opts: break
        w, d2 = opts[0]
        w1, _ = flip(w); undo.append(w1); done.append(w); E += d2; seq.append(E); cur = w
    walk_len[len(done)] += 1
    walk_E[tuple(sorted(set(seq)))] += 1
    for x in reversed(undo): flip(x)
assert len(tiles) == len(ref["tiles"])
print("\nI. greedy walk (follow any neighbour whose flip does not raise the energy, up to 40 flips):")
print("   number of hexagons flipped -> count:", sorted(walk_len.items()))
print("   set of energies seen along the walk -> count:", sorted(walk_E.items()))
