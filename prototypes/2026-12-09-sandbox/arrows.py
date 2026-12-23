import sys, json, itertools
from collections import Counter, defaultdict
import numpy as np
ref = json.load(open("/tmp/qc/desktop/data/sample_example/processed/penrose_tiling_energy_initialized.json"))
tiles = ref["tiles"]
def corners(t):
    n = np.array(t["lattice_coords"], dtype=int)
    f0, f1 = sorted(int(s["family"]) for s in t["strips"])
    e = np.eye(5, dtype=int)
    up = n; lo = n - e[f0] - e[f1]; a = n - e[f0]; b = n - e[f1]
    return tuple(lo), tuple(a), tuple(b), tuple(up), (f0, f1)
allsum = Counter()
T = []
for t in tiles:
    lo, a, b, up, fam = corners(t)
    for v in (lo, a, b, up): allsum[sum(v)] += 1
    T.append((lo, a, b, up, fam, t["type"]))
print("vertex index sums (raw):", dict(allsum))
C = 1 - min(allsum)
print("upper-corner sums:", Counter(sum(x[3]) for x in T))
# shape vs family difference
print("type vs family gap:", Counter((x[5], min((x[4][1]-x[4][0])%5, (x[4][0]-x[4][1])%5)) for x in T))
print("K vs type:", Counter((sum(x[0])+C, x[5]) for x in T))
# edge map
def tile_edges(x, conv):
    lo, a, b, up, fam, typ = x
    K = sum(lo) + C
    thick = (typ == "THICK")
    out = []
    for special, kind in ((lo, "single" if K == 1 else "double"), (up, "double" if K == 1 else "single")):
        for side in (a, b):
            c = conv[("T" if thick else "N") + kind[0]]
            head = special if c > 0 else side
            out.append((frozenset((special, side)), kind, head))
    return out
res = {}
for td, ts, nd, ns in itertools.product((1, -1), repeat=4):
    conv = {"Td": td, "Ts": ts, "Nd": nd, "Ns": ns}
    em = defaultdict(list)
    for i, x in enumerate(T):
        for key, kind, head in tile_edges(x, conv):
            em[key].append((i, kind, head))
    shared = [v for v in em.values() if len(v) == 2]
    over = sum(1 for v in em.values() if len(v) > 2)
    typemis = sum(1 for v in shared if v[0][1] != v[1][1])
    dirmis = sum(1 for v in shared if v[0][1] == v[1][1] and v[0][2] != v[1][2])
    dm_single = sum(1 for v in shared if v[0][1] == v[1][1] == "single" and v[0][2] != v[1][2])
    dm_double = dirmis - dm_single
    res[(td, ts, nd, ns)] = (len(shared), over, typemis, dm_single, dm_double)
for k, v in sorted(res.items(), key=lambda kv: kv[1][3] + kv[1][4]):
    print("conv Td,Ts,Nd,Ns =", k, " shared edges %d, >2 owners %d, type mismatches %d, single-dir mismatches %d, double-dir mismatches %d" % v)
# adjacency census on double edges
conv = {"Td": 1, "Ts": 1, "Nd": 1, "Ns": 1}
em = defaultdict(list)
for i, x in enumerate(T):
    for key, kind, head in tile_edges(x, conv):
        em[key].append((i, kind))
cen = Counter()
for v in em.values():
    if len(v) == 2:
        (i, k1), (j, k2) = v
        A = (T[i][5][:2], sum(T[i][0]) + C); B = (T[j][5][:2], sum(T[j][0]) + C)
        cen[(k1,) + tuple(sorted((A, B)))] += 1
for k, v in sorted(cen.items()): print(k, v)
