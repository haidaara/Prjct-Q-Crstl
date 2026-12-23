"""F2 (follow-up of G21, finding 2). What the slow modes of a cell with an obstacle are.

Background. G21 found that on the 29-tile cell with a three-tile pore the slowest modes (1,428,
364 and 287 sweeps at beta 3; the clean cell has one slow mode of 125 sweeps) are followed by
none of the twelve monitors of M5 and M6.

Finding of the gates thread (22 Dec 2026), made by looking at the exact modes of pore29 and
pin29 (an exploration: lines 1 are therefore NOT a blind test). On a clean periodic cell a
tiling shifted as a whole is the same state. An obstacle fixes the frame, so the position of the
tiling relative to the obstacle becomes a degree of freedom: the mean perpendicular coordinate
x of the vertices (`perp_width(state)["mean"]`, not reduced by shifts). The 64 lowest states of
pore29 fall into four groups (24 + 8 + 8 + 24) that differ in x; the three slow modes are the
passages between the groups, each over a barrier of 2 (their times grow by 6.8 to 7.3 per unit
of beta). The hexagon pore is mapped onto itself by the half turn about its centre, so two of
the three modes are odd under it and cannot enter any even quantity there; a pore of general
shape has no such protection.

Lines 1 (recorded as found): pore29 and pin29, beta 2 and 3: the slowest mode has
|correlation| > 0.9 with one component of x, and the five terms x1, x2, x1 x2, x1^2, x2^2
together reach > 0.9 on the three slowest modes of pore29 except its second one (0.85).

Lines 2 (BLIND: fixed and committed before these fixtures were ever listed):
  star29  the 29-tile cell with the tiles round its vertex of highest degree removed
          (`scripts/m7/exact_small.systems`, never used in a gate so far);
  pin1    the 29-tile cell with one tile pinned (serial 0): the smallest obstacle that fixes
          the frame.
  Prediction, each at beta 2 and 3: the slowest mode is much slower than the clean cell's
  (17.4 and 124.6 sweeps) or equal to it within a factor 2, and it is followed by x: the five
  terms together reach a multiple correlation >= 0.9, and the best single component of x
  reaches >= 0.7. A fixture with more than 300,000 states is skipped and said so.
A failed blind line means x is not the general monitor and the finding holds only for the
hexagon obstacle.
"""
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "gates"))

from common import Gate  # noqa: E402
import g18_exact_counts as g18  # noqa: E402
from g21_slow_modes import corr  # noqa: E402
from src.energy.matching_rules import MatchingRuleEnergy  # noqa: E402
from src.lattice.approximant import make_approximant  # noqa: E402
from src.measures.perp import perp_width  # noqa: E402
from src.sampler import exact  # noqa: E402

FOUR = MatchingRuleEnergy.four_level()
CLEAN = {2.0: 17.4, 3.0: 124.6}


def blind_listing(name):
    if name == "star29":
        from scripts.m7.exact_small import systems
        start = [s for n, s in systems() if "round one vertex" in n][0].copy()
    else:
        start = make_approximant(2, 1)
        start.pin(0)
    saved = exact.state_key
    exact.state_key = g18.absolute_key
    try:
        return exact.list_states(start, FOUR, limit=300_000)
    finally:
        exact.state_key = saved


def modes_of(lst, beta, k=3):
    import scipy.sparse as sp
    import scipy.sparse.linalg as spl
    r = g18.rows(lst, beta, "metropolis")
    p = np.array(lst.probabilities(beta))
    s = np.sqrt(p)
    i_, j_, v_ = [], [], []
    for i, row in enumerate(r):
        for j, q in row.items():
            i_.append(i)
            j_.append(j)
            v_.append(s[i] * q / s[j])
    m = sp.csr_matrix((v_, (i_, j_)), shape=(len(r), len(r)))
    m = (m + m.T) / 2
    if len(r) < 2000:
        w, y = np.linalg.eigh(m.toarray())
    else:
        w, y = spl.eigsh(m, k=k + 1, which="LA", tol=1e-12)
    order = np.argsort(-w)
    return p, [(float(w[i]), y[:, i] / s) for i in order[1:k + 1]]


def study(lst, beta):
    n = len(lst)
    x = np.array([perp_width(lst.state(i))["mean"] for i in range(n)])
    p, modes = modes_of(lst, beta)
    d = x - p @ x
    terms = [d[:, 0], d[:, 1], d[:, 0] * d[:, 1], d[:, 0] ** 2, d[:, 1] ** 2]
    a = np.column_stack([np.ones(n)] + terms)
    w = np.sqrt(p)
    out = []
    for lam, f in modes:
        sweeps = -1 / math.log(abs(lam)) / lst.n_vertices
        coef, *_ = np.linalg.lstsq(a * w[:, None], f * w, rcond=None)
        fit = a @ coef
        multiple = math.sqrt(max(0.0, 1 - (p @ (f - fit) ** 2) / (p @ (f - p @ f) ** 2)))
        single = max(abs(corr(p, terms[0], f)), abs(corr(p, terms[1], f)))
        out.append((sweeps, single, multiple))
    return out


if __name__ == "__main__":
    gate = Gate("F2", "The slow modes of a cell with an obstacle follow the tiling's position x")
    for fixture in ("pore29", "pin29"):
        lst = g18.listing(fixture)
        for beta in (2.0, 3.0):
            res = study(lst, beta)
            gate.line(f"1 {fixture} beta {beta}: slowest mode follows one component of x (> 0.9)",
                      res[0][1] > 0.9,
                      "; ".join(f"mode {k + 1}: {s:.1f} sweeps, best component {a:.2f}, five terms {m:.2f}"
                                for k, (s, a, m) in enumerate(res)))
    for fixture in ("star29", "pin1"):
        try:
            lst = blind_listing(fixture)
        except Exception as e:      # noqa: BLE001
            gate.line(f"2 {fixture}: listed", False, f"not listed: {e!r}"[:200])
            continue
        for beta in (2.0, 3.0):
            res = study(lst, beta)
            s, a, m = res[0]
            gate.line(f"2 {fixture} beta {beta} (blind): slowest mode followed by x "
                      f"(five terms >= 0.9, one component >= 0.7)",
                      m >= 0.9 and a >= 0.7 and s > CLEAN[beta] / 2,
                      f"{len(lst)} states, lowest energy {min(lst.energies)}; " +
                      "; ".join(f"mode {k + 1}: {s_:.1f} sweeps, best component {a_:.2f}, five terms {m_:.2f}"
                                for k, (s_, a_, m_) in enumerate(res)) +
                      f"; clean cell {CLEAN[beta]} sweeps")
    gate.close()
