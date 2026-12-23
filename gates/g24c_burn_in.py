"""G24c. How long a chain must run before its readings count: exact bias against burn-in and length.

Protocol: gates/protocols/error-tool-revision.md, Sec. 12, point R4-4 (gates thread, 23 December 2026). A table for rule
U3, no pass line and no sampling: the start distribution is carried through the exact transition matrix (uniform pick,
Metropolis) of a cell whose states are all listed.

Cells: pin29 and pore29 (29-tile cell with three tiles pinned or removed, states by their absolute faces) and the clean
29-tile cell, at beta 2, 3 and 4.
Quantities: the energy; the wall count of F2 and M7 (mismatched edges nearer than 2 edge lengths to an edge of the
obstacle); x1 and x2, the mean perpendicular coordinate of the vertices. On the clean cell a state stands for all its
shifted copies, so neither x nor a place has a value there; instead the slowest mode itself is followed, scaled to
variance 1. It is odd under the half turn and stands for the worst quantity such a cell can have.
Starts: "ideal", the one state of `scripts/m7/exact_small.systems`; "hot" as M7 makes it, 200 sweeps at beta 0 and 100
sweeps at each of 0, 0.25, ... below beta, from the ideal state; "half", 16 chains of each as in M7's table.
Burn-in: 0, 0.25, 0.5, 1, 2, 5, 10 and 20 times the slowest time of the matrix; readings kept: 0.5, 2, 10 and 50 slowest
times, one per sweep. And M7's own setting: 2,000 sweeps, then 200 readings 20 sweeps apart.

For each: the bias of a chain's mean, E[mean] - exact; the standard deviation of a chain's mean in equilibrium; the ratio
|bias| / SD for one chain and for a group of 32, whose error is SD / sqrt(32). Then the smallest burn-in of the list from
which on the bias of the group stays below 0.1 of its error.

Method: with S = D^(1/2) P D^(-1/2) and v = D^(1/2) (a - mean), bias and variance are v's matrix elements of functions of
S, taken from a Lanczos basis built on v with full reorthogonalisation. Every value at M7's setting is computed a second
time by applying P 174,000 times to the start distributions; the two must agree within 1e-6 of the SD.

Correction before the first complete run (23 December 2026): the first start stopped with 0/0 at an eigenvalue 1
brought in by rounding; the stationary vector is now taken out of the basis.

  python gates/g24c_burn_in.py        (gates/records/G24c_burn_in.txt and .json)
"""
import json
import math
import os
import sys
from multiprocessing import Pool
from pathlib import Path

os.environ["OMP_NUM_THREADS"] = os.environ["OPENBLAS_NUM_THREADS"] = "1"      # one thread per worker

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "gates"))

import numpy as np
import scipy.linalg as la
import scipy.sparse as sp
import scipy.sparse.linalg as spl

import g18_exact_counts as g18
from src.energy.matching_rules import MatchingRuleEnergy
from src.lattice.obstacles import E_PAR, walls, wrap
from src.measures.perp import perp_width

CELLS, BETAS = ("pin29", "pore29", "cell29"), (2.0, 3.0, 4.0)
BURN = (0, 0.25, 0.5, 1, 2, 5, 10, 20)
KEPT = (0.5, 2, 10, 50)
CHAINS, NEAR, LIMIT = 32, 2.0, 0.1
M7 = (2000, 20, 200)                                  # burn-in, sweeps between readings, readings
STARTS = ("ideal", "hot", "half")
OUT = ROOT / "gates" / "records" / "G24c_burn_in"


def matrix(lst, beta):
    rows = g18.rows(lst, beta, "metropolis")
    i, j, v = zip(*((a, b, q) for a, row in enumerate(rows) for b, q in row.items()))
    return sp.csr_matrix((v, (i, j)), shape=(len(rows), len(rows)))


def quantities(cell, lst):
    """{name: value in every state}, for the cells with an obstacle."""
    energy = np.array(lst.energies, float)
    if cell == "cell29":
        return {"energy": energy}
    ideal, pin = g18.build("cell29"), g18.build("pin29")
    middle = walls(ideal, [[t for t, held in enumerate(pin.tile_pinned) if held]])[0]["midpoints"]
    e_par, four = np.array(E_PAR), MatchingRuleEnergy.four_level()
    count, x = np.zeros(len(lst)), np.zeros((len(lst), 2))
    for k in range(len(lst)):
        state = lst.state(k)
        bad = four.census(state)["single"]
        if len(bad) != lst.energies[k]:
            raise AssertionError("The mismatched edges do not add up to the energy.")
        points = np.array([np.array(low, float) @ e_par + 0.5 * e_par[f] for low, f in bad])
        d = wrap((points[:, None] - middle[None]).reshape(-1, 2), state.periods)
        count[k] = (np.hypot(d[:, 0], d[:, 1]).reshape(len(points), -1).min(axis=1) < NEAR).sum()
        x[k] = perp_width(state)["mean"]
    return {"energy": energy, "wall count": count, "x1": x[:, 0], "x2": x[:, 1]}


def lanczos(s, v, root, most=2500):
    """(theta, weights in the first vector, basis times vectors) of s on the space built from v. The stationary
    vector ``root`` is taken out of every step: rounding would bring it back as an eigenvalue 1."""
    v = v - root * (root @ v)
    size, a, b = np.linalg.norm(v), [], []
    basis = np.zeros((min(most, len(v)) + 1, len(v)))
    basis[0] = v / size
    for k in range(min(most, len(v))):
        w = s @ basis[k]
        a.append(float(w @ basis[k]))
        for _ in range(2):
            w -= basis[:k + 1].T @ (basis[:k + 1] @ w)
            w -= root * (root @ w)
        norm = float(np.linalg.norm(w))
        if norm < 1e-13:
            break
        b.append(norm)
        basis[k + 1] = w / norm
    n = len(a)
    theta, y = la.eigh_tridiagonal(np.array(a), np.array(b[:n - 1])) if n > 1 else (np.array(a), np.ones((1, 1)))
    return theta, size * y[0], basis[:n].T @ y


def bias(theta, first, elements, burn, every, readings):
    """E[mean of the readings] - exact; ``burn`` and ``every`` in attempts; the first reading is ``every`` after the burn-in."""
    r = theta ** every
    series = np.where(abs(1 - r) > 1e-12, r * (1 - r ** readings) / np.where(r == 1, 1, 1 - r), readings) / readings
    return float((elements * first * theta ** burn * series).sum())


def deviation(theta, first, every, readings):
    """Standard deviation of the mean of ``readings`` readings in equilibrium."""
    r, m = theta ** every, readings
    return math.sqrt(float((first ** 2 * (m * (1 + r) / (1 - r) - 2 * r * (1 - r ** m) / (1 - r) ** 2)).sum())) / m


def one(job):
    cell, beta = job
    lst = g18.listing(cell)
    n, size = lst.n_vertices, len(lst)
    p = np.array(lst.probabilities(beta))
    root = np.sqrt(p)
    move = matrix(lst, beta)
    s = sp.diags(root) @ move @ sp.diags(1 / root)
    s = ((s + s.T) / 2).tocsr()
    values, vectors = spl.eigsh(s, k=2, which="LA", tol=1e-13, ncv=60, maxiter=200000)
    top = int(np.argmin(values))
    slowest = -1 / math.log(values[top]) / n
    what = quantities(cell, lst)
    if cell == "cell29":
        what["slowest mode"] = vectors[:, top] / root

    ideal = np.zeros(size)
    ideal[0] = 1.0                                       # the listing begins with the start state
    hot = ideal.copy()
    back = matrix(lst, 0.0).T.tocsr()
    for _ in range(200 * n):
        hot = back @ hot
    for k in range(round(beta / 0.25)):
        back = matrix(lst, 0.25 * k).T.tocsr()
        for _ in range(100 * n):
            hot = back @ hot
    start = {"ideal": ideal, "hot": hot / hot.sum(), "half": (ideal + hot / hot.sum()) / 2}

    # M7's setting by applying the matrix
    back, both = move.T.tocsr(), np.column_stack([start["ideal"], start["hot"]])
    for _ in range(M7[0] * n):
        both = back @ both
    total = np.zeros_like(both)
    for _ in range(M7[2]):
        for _ in range(M7[1] * n):
            both = back @ both
        total += both
    total /= M7[2]
    direct = {"ideal": total[:, 0], "hot": total[:, 1], "half": total.mean(axis=1)}

    out = {"cell": cell, "beta": beta, "states": size, "slowest": slowest, "quantities": {}}
    for name, a in what.items():
        mean = float(p @ a)
        theta, first, ritz = lanczos(s, root * (a - mean), root)
        rec = {"exact": mean, "sd": math.sqrt(float(p @ (a - mean) ** 2)), "basis": len(theta), "starts": {}, "disagreement": 0.0}
        rec["sd_mean"] = {str(t): deviation(theta, first, n, max(1, round(t * slowest))) for t in KEPT}
        rec["sd_mean"]["M7"] = deviation(theta, first, M7[1] * n, M7[2])
        for label, mu in start.items():
            el = (mu / root) @ ritz
            table = {str(t): [bias(theta, first, el, round(b * slowest) * n, n, max(1, round(t * slowest))) for b in BURN] for t in KEPT}
            table["M7"] = bias(theta, first, el, M7[0] * n, M7[1] * n, M7[2])
            other = float(direct[label] @ a) - mean
            rec["disagreement"] = max(rec["disagreement"], abs(other - table["M7"]) / rec["sd_mean"]["M7"])
            rec["starts"][label] = table
        if rec["disagreement"] > 1e-6:
            raise AssertionError(f"{cell} beta {beta} {name}: Lanczos and direct differ by {rec['disagreement']:.2g} of the SD.")
        out["quantities"][name] = rec
    return out


def least(biases, sd):
    """Smallest burn-in of the list from which on a group's bias stays below LIMIT of its error."""
    ok = [abs(b) * math.sqrt(CHAINS) / sd < LIMIT for b in biases]
    good = [BURN[k] for k in range(len(BURN)) if all(ok[k:])]
    return good[0] if good else None


def report(results):
    lines = ["G24c: exact bias of a chain's mean against burn-in and length (gates/g24c_burn_in.py)",
             "Times in units of the slowest time of the cell. Each entry: bias / (|bias| over SD, one chain) / (group of 32).", ""]
    summary = []
    for r in results:
        lines.append(f"{r['cell']} beta {r['beta']:.0f}: {r['states']} states, slowest time {r['slowest']:.1f} sweeps")
        for name, q in r["quantities"].items():
            lines.append(f"  {name}: exact mean {q['exact']:.5f}, SD of a reading {q['sd']:.4f} (basis {q['basis']}, two routes agree to {q['disagreement']:.1g} SD)")
            lines.append("    SD of a chain's mean: " + ", ".join(f"length {t}: {q['sd_mean'][str(t)]:.5f}" for t in KEPT))
            for start in STARTS:
                table = q["starts"][start]
                lines.append(f"    start {start}: burn-in | " + " | ".join(f"length {t}" for t in KEPT))
                for k, b in enumerate(BURN):
                    cells = []
                    for t in KEPT:
                        x = table[str(t)][k]
                        ratio = abs(x) / q["sd_mean"][str(t)]
                        cells.append(f"{x:+.2e} / {ratio:.3f} / {ratio * math.sqrt(CHAINS):.3f}")
                    lines.append(f"      {b:>5} | " + " | ".join(cells))
                needed = [least(table[str(t)], q["sd_mean"][str(t)]) for t in KEPT]
                ratio = abs(table["M7"]) / q["sd_mean"]["M7"]
                summary.append((r["cell"], r["beta"], name, start, needed, table["M7"], q["sd_mean"]["M7"], ratio, ratio * math.sqrt(CHAINS)))
        lines.append("")
    lines.append(f"Smallest burn-in from which on the bias of a group of {CHAINS} stays below {LIMIT} of its error, for the lengths "
                 + ", ".join(str(t) for t in KEPT) + "; then M7's setting (2,000 sweeps, 200 readings 20 sweeps apart):")
    for cell, beta, name, start, needed, b, sd, one_chain, group in summary:
        text = ", ".join("> 20" if v is None else str(v) for v in needed)
        lines.append(f"  {cell} beta {beta:.0f} {name}, {start}: {text}; M7: bias {b:+.2e}, SD {sd:.2e}, ratio {one_chain:.3f}, group {group:.3f}")
    return lines


if __name__ == "__main__":
    for c in CELLS:
        g18.listing(c)                                   # once, before the workers start
    with Pool(int(os.environ.get("GATE_WORKERS", "4"))) as pool:
        found = pool.map(one, [(c, b) for c in CELLS for b in BETAS], chunksize=1)
    OUT.with_suffix(".json").write_text(json.dumps(found, indent=1))
    text = report(found)
    OUT.with_suffix(".txt").write_text("\n".join(text) + "\n")
    print("\n".join(text[text.index(next(x for x in text if x.startswith("Smallest"))):]))
