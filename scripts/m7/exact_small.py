"""M7: the 29-tile cell with a pore or a pinned region, solved exactly.

Every state that flips reach is listed (M4, ``list_states``), the uniform-pick Metropolis
table is built, and its slowest modes are found. On the clean cell the slowest mode at low
temperature is odd under the half turn and has no overlap with the energy (M4). A pore or a
pin breaks the half turn; this script measures how much of the slow mode then shows in the
energy, and what the lowest energy and the lowest states are.

For each system and beta: the two longest relaxation times (sweeps), the correlation of each
mode with the energy (zero on the clean cell), and the exact integrated autocorrelation time
of the energy. Also: number of states, lowest energy, number of lowest states and the groups
that free flips (cost 0) make of them, and the ribbon bound.

Run:  python scripts/m7/exact_small.py     (log: docs/m7/logs/exact_small.log; about one minute)
      python scripts/m7/exact_small.py NAME.log     (another log in the same folder; the first one stays)
"""
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import scipy.sparse as sp  # noqa: E402
import scipy.sparse.linalg as spl  # noqa: E402

from src.energy.matching_rules import MatchingRuleEnergy  # noqa: E402
from src.lattice.approximant import make_approximant  # noqa: E402
from src.measures import ribbons as R  # noqa: E402
from src.sampler.exact import list_states  # noqa: E402

BETAS = (2.0, 3.0, 4.0)


def systems():
    """(name, start state). The obstacle is the three tiles of the first hexagon (in slot
    order) of the ideal cell that no mismatched edge touches."""
    energy = MatchingRuleEnergy.four_level()
    ideal = make_approximant(2, 1)
    bad = set()
    for low, family in energy.census(ideal)["single"]:
        bad.update(ideal.edge_tiles[(low, family)])
    hexagon = None
    for v in ideal.slot_vert:
        tiles = ideal.vert_tiles[v]
        if len(tiles) == 3 and ideal.can_flip(v) == 0 and not bad & set(tiles):
            hexagon = list(tiles)
            break
    out = [("clean 29-tile cell", ideal.copy())]
    pore = ideal.copy()
    for t in hexagon:
        pore.remove_tile(t)
    out.append(("pore: one hexagon (3 tiles) removed", pore))
    pin = ideal.copy()
    for t in hexagon:
        pin.pin(t)
    out.append(("pin: the same 3 tiles pinned", pin))
    star = ideal.copy()
    v = max(ideal.slot_vert, key=lambda v: (len(ideal.vert_tiles[v]), v))
    for t in list(ideal.vert_tiles[v]):
        star.remove_tile(t)
    out.append((f"pore: the {len(ideal.vert_tiles[v])} tiles round one vertex removed", star))
    return out


def modes(listing, beta, k=4):
    """Relaxation times (sweeps) of the k slowest modes, their correlation with the energy,
    and the exact integrated autocorrelation time of the energy (sweeps)."""
    n = len(listing)
    nv = listing.n_vertices
    x = np.exp(-beta)
    rows, cols, vals = [], [], []
    diag = np.ones(n)
    for i in range(n):
        for j, (count, delta) in listing.targets(i).items():
            if j == i:
                continue
            p = count * (x ** delta if delta > 0 else 1.0) / nv
            rows.append(i)
            cols.append(j)
            vals.append(p)
            diag[i] -= p
    energies = np.array(listing.energies, dtype=float)
    w = np.exp(-beta * (energies - energies.min()))
    w /= w.sum()
    root = np.sqrt(w)
    # symmetric form S = D^(1/2) P D^(-1/2)
    rows, cols, vals = np.array(rows), np.array(cols), np.array(vals)
    sym = sp.csr_matrix((vals * root[rows] / root[cols], (rows, cols)), shape=(n, n)) + sp.diags(diag)
    sym = (sym + sym.T) * 0.5
    values, vectors = spl.eigsh(sym, k=k + 1, which="LA", tol=1e-12, maxiter=200000)
    order = np.argsort(-values)
    values, vectors = values[order], vectors[:, order]
    e = (energies - w @ energies) * root
    out = []
    for m in range(1, k + 1):
        tau = -1.0 / np.log(values[m]) / nv
        corr = abs(vectors[:, m] @ e) / np.linalg.norm(e)
        out.append((tau, corr))
    # exact tau_int of the energy: 1/2 + sum over t >= 1 of rho(t), with rho from (I - S)
    # restricted to the complement of the stationary vector
    lin = sp.identity(n, format="csr") - sym + sp.csr_matrix(np.outer(root, root)) if n < 4000 else None
    if lin is not None:
        y = spl.spsolve(sp.csc_matrix(lin), e)
    else:
        op = spl.LinearOperator((n, n), matvec=lambda v: v - sym @ v + root * (root @ v))
        y, info = spl.cg(op, e, rtol=1e-12, maxiter=100000)
        if info:
            raise RuntimeError("The solve for the autocorrelation time did not converge.")
    tau_int = ((e @ y) / (e @ e) - 0.5) / nv          # in sweeps
    return out, tau_int


def lowest_groups(listing):
    low = min(listing.energies)
    members = [i for i, e in enumerate(listing.energies) if e == low]
    index = {i: k for k, i in enumerate(members)}
    parent = list(range(len(members)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for i in members:
        for j, delta in listing.moves[i]:
            if delta == 0 and j in index:
                parent[find(index[i])] = find(index[j])
    sizes = {}
    for k in range(len(members)):
        sizes[find(k)] = sizes.get(find(k), 0) + 1
    return low, sorted(sizes.values(), reverse=True)


def main():
    lines = []

    def log(text=""):
        print(text, flush=True)
        lines.append(text)

    energy = MatchingRuleEnergy.four_level()
    log("M7: exact tables of the 29-tile cell with and without an obstacle (scripts/m7/exact_small.py)")
    for name, start in systems():
        t0 = time.time()
        listing = list_states(start, energy)
        table = R.state_ribbons(start)
        low, groups = lowest_groups(listing)
        log(f"\n{name}: {start.n_tiles} tiles, {start.n_vertices} vertices, start energy "
            f"{listing.energies[0]}; {len(listing)} states, energies {listing.levels()}")
        log(f"   lowest energy {low} ({sum(groups)} states in {len(groups)} group(s) joined by free flips: "
            f"{groups[:8]}); ribbon bound {R.lower_bound(table)}; listing {time.time() - t0:.0f} s")
        invariant = R.invariants(table)
        same = all(R.invariants(R.state_ribbons(listing.state(i))) == invariant
                   for i in range(0, len(listing), max(1, len(listing) // 400)))
        log(f"   ribbon ends, crossings and lean sums the same in every state checked: {same}")
        for beta in BETAS:
            m, tau_int = modes(listing, beta)
            log(f"   beta {beta}: slowest modes (sweeps, |correlation with energy|): "
                + ", ".join(f"{tau:.2f} ({corr:.4f})" for tau, corr in m)
                + f"; tau_int of the energy {tau_int:.2f} sweeps; mean energy {listing.mean_energy(beta):.5f}")
    name = sys.argv[1] if len(sys.argv) > 1 else "exact_small.log"
    (ROOT / "docs" / "m7" / "logs" / name).write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
