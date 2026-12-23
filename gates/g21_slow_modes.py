"""G21. Every slow mode has a monitor, and very long runs show no drift.

Monitors (the quantities M5 and M6 watch, twelve): energy E, width W2, number of flippable
places F, mean index, the four index counts n1..n4, and the odd quantity of M5 (s_b on the
torus of perpendicular positions, src/measures/torus.py) for b = (1,0), (0,1), (1,1), (1,-1).

A. Exact slow modes. Fixtures cell11, cell29 (periodic) and pore29 (29-tile cell with a
   hexagon removed; states named by absolute faces), each at beta 2 and 3. The five slowest
   modes of the exact Metropolis table (eigenvectors of the symmetrised matrix next to 1).
   For each mode: its relaxation time in sweeps, its symmetry under the half turn (even, odd,
   or none where the turn is not a symmetry of the fixture), and the largest |correlation|
   (Boltzmann weighted) with one of the twelve monitors.
   Pass line: every slow mode has a monitor with |correlation| above 0.5.
B. Long runs. 20 runs on the 76-tile cell at beta 3 (hot start: 100 sweeps at beta 0), each
   1,200,000 sweeps = 100 x the length of an M5 chain at that point (10,000 readings + 2,000
   sweeps discarded), the twelve monitors read every 20 sweeps, the first 10% dropped.
   Drift: for each run and monitor, mean of the first quarter minus mean of the last quarter
   of what is kept, over its error (src/sampler/errors.mean_with_error of each quarter).
   Pass line per monitor: sum of z^2 over the 20 runs against chi-square with 20 degrees of
   freedom, rule 4 (p > 0.001, else one repeat with fresh seeds and four times the runs at
   p > 0.01).
Sources: Landau-Binder Sec. 4.8 advice 6 (a few very long runs), Sec. 4.2.4.4.
"""
import math
import sys
from multiprocessing import Pool

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spl

from common import Gate, P_LINE, P_REPEAT
from g18_exact_counts import listing, rows, keyer
from src.lattice.approximant import make_approximant
from src.lattice.checks import index_histogram
from src.lattice.shift import half_turn, mean_index
from src.measures.perp import perp_width
from src.measures.torus import Torus
from src.sampler import errors
from src.sampler.fast import FastSampler

ODD_B = [(1, 0), (0, 1), (1, 1), (1, -1)]
NAMES = ["E", "W2", "F", "mean index", "n1", "n2", "n3", "n4"] + [f"s_b{b}" for b in ODD_B]


def monitors_of(state, torus, energy):
    w = perp_width(state)
    h = index_histogram(state)
    x = np.array(w["mean"])
    return [energy, w["W2"], state.count_flippable(), mean_index(state)] + [h.get(k, 0) for k in range(1, 5)] + \
        [float(torus.odd(x, b)) for b in ODD_B]


def slow_modes(fixture, beta, k=5):
    lst = listing(fixture)
    r = rows(lst, beta, "metropolis")
    p = np.array(lst.probabilities(beta))
    s = np.sqrt(p)
    i_, j_, v_ = [], [], []
    for i, row in enumerate(r):
        for j, q in row.items():
            i_.append(i)
            j_.append(j)
            v_.append(s[i] * q / s[j])
    m = sp.csr_matrix((v_, (i_, j_)), shape=(len(r), len(r)))
    m = ((m + m.T) / 2).toarray() if len(r) < 2000 else (m + m.T) / 2
    if isinstance(m, np.ndarray):
        w, y = np.linalg.eigh(m)
    else:
        w, y = spl.eigsh(m, k=k + 1, which="LA", tol=1e-12)
    order = np.argsort(-w)
    out = []
    for idx in order[1:k + 1]:
        f = y[:, idx] / s                      # right eigenvector, a function of the state
        out.append((float(w[idx]), f))
    return lst, p, out


def corr(p, a, f):
    a = np.asarray(a, float)
    a = a - p @ a
    f = f - p @ f
    na, nf = math.sqrt(p @ (a * a)), math.sqrt(p @ (f * f))
    return 0.0 if na == 0 or nf == 0 else float(p @ (a * f)) / (na * nf)


def part_a(gate):
    bad, notes = [], []
    for fixture in ("cell11", "cell29", "pore29"):
        lst = listing(fixture)
        states = [lst.state(i) for i in range(len(lst))]
        torus = Torus(make_approximant(*((1, 1) if fixture == "cell11" else (2, 1))))
        mon = np.array([monitors_of(st, torus, e) for st, e in zip(states, lst.energies)])
        turned = None
        if fixture != "pore29":
            key = keyer(fixture)
            turned = np.array([lst.index[key(half_turn(st))] for st in states])
        for beta in (2.0, 3.0):
            _, p, modes = slow_modes(fixture, beta)
            for rank, (lam, f) in enumerate(modes):
                sweeps = -1.0 / math.log(abs(lam)) / lst.n_vertices if 0 < abs(lam) < 1 else math.inf
                if turned is None:
                    sym = "none"
                else:
                    c = corr(p, f[turned], f)
                    sym = "even" if c > 0.99 else "odd" if c < -0.99 else f"mixed ({c:.2f})"
                scores = [abs(corr(p, mon[:, k], f)) for k in range(len(NAMES))]
                best = int(np.argmax(scores))
                notes.append(f"{fixture} b{beta} mode {rank + 1}: {sweeps:.1f} sweeps, {sym}, best {NAMES[best]} {scores[best]:.2f}")
                if scores[best] <= 0.5:
                    bad.append(notes[-1])
    gate.line("A. every one of the five slowest modes has a monitor with |correlation| > 0.5", not bad,
              f"modes without a monitor {len(bad)}: {bad[:6]}; all: {notes}")
    return bad


def one_run(args):
    seed, sweeps, every = args
    st = make_approximant(3, 2)
    torus = Torus(st)
    s = FastSampler(st, 0.0, seed=seed)
    s.run(100)
    s.set_beta(3.0)
    rows_ = []
    for _ in range(sweeps // every):
        s.run(every)
        h = s.perp()
        x = h.mean(axis=0)
        hc = h - x
        counts = s.index_counts()
        rows_.append([s.energy, float((hc * hc).sum() / s.n), s.flippable(), s.mean_index()] +
                     [int(c) for c in counts] + [float(torus.odd(x, b)) for b in ODD_B])
    a = np.array(rows_, float)
    a = a[len(a) // 10:]
    q = len(a) // 4
    z = []
    for k in range(a.shape[1]):
        first, last = errors.mean_with_error(a[:q, k]), errors.mean_with_error(a[-q:, k])
        err = math.hypot(first["error"], last["error"])
        z.append((first["mean"] - last["mean"]) / err if err > 0 else 0.0)
    return z


def part_b(gate, pool):
    def run(tag, runs):
        zs = np.array(pool.map(one_run, [((tag, r), 1_200_000, 20) for r in range(runs)], chunksize=1))
        from scipy.stats import chi2
        return [float(chi2.sf((zs[:, k] ** 2).sum(), runs)) for k in range(zs.shape[1])], zs
    ps, zs = run("G21B", 20)
    repeat = None
    if min(ps) <= P_LINE:
        repeat, _ = run("G21B-repeat", 80)
    for k, name in enumerate(NAMES):
        ok = ps[k] > P_LINE or (repeat is not None and repeat[k] > P_REPEAT)
        detail = f"p {ps[k]:.3g}; largest |z| {np.abs(zs[:, k]).max():.2f}"
        if repeat is not None and ps[k] <= P_LINE:
            detail += f"; REPEAT (80 runs) p {repeat[k]:.3g}"
        gate.line(f"B. no drift in 20 runs of 1.2e6 sweeps, 76 tiles, beta 3: {name}", ok, detail)


if __name__ == "__main__":
    gate = Gate("G21", "Slow modes have monitors; no drift in very long runs")
    bad = part_a(gate)
    with Pool(4) as pool:
        part_b(gate, pool)
    for b in bad[:3]:
        gate.finding("S1", f"slow mode without a monitor: {b} (for the Fable thread to weigh)")
    for l in gate.lines[1:]:
        if not l["passed"]:
            gate.finding("S1", f"{l['name']}: {l['detail']} (for the Fable thread to weigh)")
    gate.close()
