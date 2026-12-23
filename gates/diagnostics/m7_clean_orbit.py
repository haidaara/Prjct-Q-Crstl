"""Record (runner, 23 December 2026, after test (a) of m7_clean_hot.py): what wall over bulk of the clean M7 cell must be
when the tiling position x is spread over a given range.

Every single-arrow edge starts at a lattice site of index 2. By the shift symmetry all sites of one strained
perpendicular coordinate are used equally when x is spread evenly, so with x spread as a Gaussian about its start
the share of the edges of a family inside the wall zone is a weighted count of sites. Not a statement on beta 4,
where half of the mismatches sit on ribbons of two families and x moves less.

  python gates/diagnostics/m7_clean_orbit.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np

from requote_m7 import C, O
from f2_m7_layouts import perp_map, resolve_strain

RADIUS = 5.0

lay = C.layout("clean")
state, plane = lay.state, np.array(O.E_PAR)
columns = np.array(perp_map(resolve_strain(state)))
sites = [t for t in state.slot_vert if sum(t) + state.index_offset == 2]
x = (np.array(list(state.slot_vert)) @ columns).mean(axis=0)
steps = np.array([[(k == i) - (k == j) for k in range(5)] for i in range(5) for j in range(5) if i != j])
seen = {state._reduce(tuple(t)) for t in sites}
front = list(seen)
while front:                                          # all sites of index 2 within RADIUS of x, modulo the periods
    near = (np.array(front)[:, None, :] + steps[None]).reshape(-1, 5)
    near = near[((near @ columns - x) ** 2).sum(axis=1) < RADIUS ** 2]
    found = {state._reduce(t) for t in map(tuple, np.unique(near, axis=0).tolist())} - seen
    seen |= found
    front = list(found)
points = np.array(sorted(seen), float)
h = points @ columns - x
wall, _, bulk = lay.edges_by_zone
print(f"{len(points)} sites of index 2 within {RADIUS} of x = {x.round(3)}")
inside = [lay.distances(points @ plane + 0.5 * plane[f])[0] < C.NEAR for f in range(5)]
for spread in (0.7, 1.0, 1.5, 2.0, 2.5):
    w = np.exp(-(h ** 2).sum(axis=1) / 2 / spread ** 2)
    share = [float(w[i].sum() / w.sum()) for i in inside]
    a = np.mean(share)
    print(f"spread {spread}: share of the wall zone by family {np.round(share, 4)}, wall over bulk {(a / wall) / ((1 - a) / bulk):.4f}")
