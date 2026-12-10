# Check of de Bruijn's single-arrow rule (part 1, Fig. 1 and Sec. 5) on the 4,406-tile reference.
# Rule: two rhombi sharing an edge between an index-2 and an index-3 vertex must have, at the same
# endpoint, angles that are both acute or both obtuse. Double-arrow edges (ending at index 1 or 4)
# point to that vertex and can never mismatch while the index stays in 1..4.
import json
from collections import Counter, defaultdict
import numpy as np
ref = json.load(open("/tmp/qc/desktop/data/sample_example/processed/penrose_tiling_energy_initialized.json"))
e = np.eye(5, dtype=int)
T = []
sums = Counter()
for t in ref["tiles"]:
    n = np.array(t["lattice_coords"], dtype=int)
    f0, f1 = sorted(int(s["family"]) for s in t["strips"])
    lo = tuple(n - e[f0] - e[f1]); a = tuple(n - e[f0]); b = tuple(n - e[f1]); up = tuple(n)
    gap = min((f1 - f0) % 5, (f0 - f1) % 5)
    thick = (gap == 1)               # angle at lo and up is 72 deg (thick) or 144 deg (thin)
    assert (t["type"] == "THICK") == thick
    T.append((lo, a, b, up, thick))
    for v in (lo, a, b, up): sums[sum(v)] += 1
C = 1 - min(sums)
print("index values:", sorted((k + C, v) for k, v in sums.items()))
edges = defaultdict(list)
for i, (lo, a, b, up, thick) in enumerate(T):
    K = sum(lo) + C
    for p, q, ang_p in ((lo, a, 'A'), (lo, b, 'A'), (a, up, 'B'), (b, up, 'B')):
        # interior angle at p: at lo/up it is 72 (thick) or 144 (thin); at a/b it is 108 (thick) or 36 (thin)
        acute_at = {}
        acute_lo_up = thick
        acute_at[p] = acute_lo_up if p in (lo, up) else (not thick)
        acute_at[q] = acute_lo_up if q in (lo, up) else (not thick)
        ip, iq = sum(p) + C, sum(q) + C
        edges[frozenset((p, q))].append((i, ip, iq, acute_at[p] if ip > iq else acute_at[q]))  # acute at the higher-index end?
kinds = Counter(); mism = Counter()
for key, lst in edges.items():
    if len(lst) != 2: continue
    (i, ip, iq, ac1), (j, _, _, ac2) = lst
    pair = tuple(sorted((ip, iq)))
    kinds[pair] += 1
    if pair == (2, 3) and ac1 != ac2: mism[pair] += 1
print("shared edges by index pair:", dict(kinds), "total", sum(kinds.values()))
print("single-arrow (2-3) edges violating de Bruijn's acute/obtuse rule:", mism.get((2, 3), 0))
# census of which tile kinds meet across 2-3 edges
cen = Counter()
for key, lst in edges.items():
    if len(lst) != 2: continue
    (i, ip, iq, ac1), (j, _, _, ac2) = lst
    if tuple(sorted((ip, iq))) != (2, 3): continue
    A = ("thick" if T[i][4] else "thin", sum(T[i][0]) + C); B = ("thick" if T[j][4] else "thin", sum(T[j][0]) + C)
    cen[tuple(sorted((A, B)))] += 1
for k, v in sorted(cen.items()): print("  ", k, v)
