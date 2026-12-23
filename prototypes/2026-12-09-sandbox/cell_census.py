"""Integer census of the Tang-Jaric periodic cells (no tiling is built).

Period vectors in the five-dimensional lattice, for a pair (P, Q) of neighbouring
Fibonacci numbers:  u = (P, 0, -P, -Q, Q),  v = (0, P, Q, -Q, -P).
D_ij = |u_i v_j - u_j v_i| is the number of rhombi with edge directions i and j
in one cell. Tiles with |i - j| = 1 or 4 are one shape, |i - j| = 2 or 3 the other.
b_i = |D_{i,i+1} + D_{i,i+3} - D_{i,i+2} - D_{i,i+4}| / 2 is the imbalance of
ribbon family i; the sum over i is the number of mismatches no flip can remove
(Tang and Jaric 1990, Eq. 3.3). Formula proposed in the ChatGPT review of
9 December 2026, recomputed here.

The last column is log10 of exp(0.393 N): the state count from the infinite-temperature entropy 0.393 per tile of the
four-level model, an order of magnitude only.
"""
from itertools import combinations
from math import log

def cell(P, Q):
    u = (P, 0, -P, -Q, Q)
    v = (0, P, Q, -Q, -P)
    D = [[abs(u[i] * v[j] - u[j] * v[i]) for j in range(5)] for i in range(5)]
    N = sum(D[i][j] for i, j in combinations(range(5), 2))
    near = sum(D[i][j] for i, j in combinations(range(5), 2) if (j - i) in (1, 4))
    far = N - near
    b = [abs(D[i][(i + 1) % 5] + D[i][(i + 3) % 5]
             - D[i][(i + 2) % 5] - D[i][(i + 4) % 5]) // 2 for i in range(5)]
    return N, near, far, b

# In this project's convention a tile is thick when its two edge families are neighbours.
print(f"{'P,Q':>7} {'tiles':>6} {'thick':>6} {'thin':>6} {'b':>16} {'forced':>7} {'log10 states':>13}")
for P, Q in [(1, 1), (2, 1), (3, 2), (5, 3), (8, 5), (13, 8), (21, 13)]:
    N, near, far, b = cell(P, Q)
    print(f"{P:>3},{Q:<3} {N:>6} {near:>6} {far:>6} {str(tuple(b)):>16} {sum(b):>7} {0.393 * N / log(10):>13.1f}")
