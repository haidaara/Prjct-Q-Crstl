"""G31. Entropy sum rule (gates/protocols/stage4.md)

Law: d ln Z / d beta = -<E>, ln Z(0) = ln(number of states), and for large beta ln Z = -beta E0 +
ln(number of lowest states). Hence
    integral from 0 to infinity of (<E> - E0) d beta = ln(Omega_all / Omega_0),
and for any beta, with p0(beta) the measured share of time in the lowest level,
    ln Omega_all = ln Omega_0 - beta E0 - ln p0(beta) + integral from 0 to beta of <E>.
(Newman and Barkema Sec. 1.2.1 and Eq. 3.60.) Grid: beta = 0 to 6 in steps of 0.1 (rejection-free
sampler from beta 3.5 up); Simpson's rule, repeated on the grid of step 0.2: the two must differ by less
than the statistical error, else halve the step. The tail beyond beta 6 is 0.5 x (<E> - E0) at beta 6.
- A (exact). 11- and 29-tile cells, and the 22-tile supercell s2u of G20 (weights 1/k): the integral
  against the exact ln(Omega_all / Omega_0), z line each.
- B (large cells, no table). 76 and 199 tiles: ln Omega_all from the second formula at beta = 2.5, 3,
  3.5 and 4 are four values of one constant: chi-square with 3 degrees of freedom.
- C (record). Entropy per tile ln(Omega_all) / N of the 76- and 199-tile cells with its error.

Choices of the runner (22 December 2026, fixed before the run):
- The step is 0.05 from the start (the first halving), compared with 0.1: between 2.5, 3, 3.5 and 4 a
  step of 0.1 leaves an odd number of intervals, and the chains are cheap. An odd number of intervals
  is closed by the 3/8 rule on the last three. Line "step": the two grids differ by less than the
  statistical error of the integral, on every cell; if not, the gate stops there and the step is halved.
- 16 chains per temperature, 10,000 readings each (40,000 on the cells of 11 to 29 tiles, every
  2 sweeps); M5's interval and sweeps to drop on 76 and 199 tiles; half of the chains from the ideal
  tiling, half from a random one. Errors: the larger of the chains' scatter and their own errors.
- B: y_i = -beta_i E0 - ln p0(beta_i) + integral from 2.5 to beta_i of <E>, i = 1 .. 4, has a full
  covariance: neighbours share stretches of the integral, and p0 comes from the same chains as <E> at its
  beta. The covariance is taken from the chain values at each temperature, and the chi-square is the
  generalised one about the best constant.
- C: a state is a tiling up to the shifts of the cell (as in the exact tables), so the number of placed
  tilings is N times larger; both entropies are printed. Omega_0 = 98 and 288 (G32).

  python gates/g31_entropy_sum_rule.py
"""
import math
from multiprocessing import Pool

from stage4_tools import Z_LINE, Z_REPEAT, add_to_record, combine, m5_times, run_jobs, start_state

import numpy as np

import g18_exact_counts as G
import g20_supercells as S
from common import P_LINE, P_REPEAT, Gate
from src.lattice.approximant import make_approximant
from src.sampler import errors
from src.sampler.fast import FastSampler
from src.sampler.fast.open import OpenSampler

STEP, LAST, CHAINS, TURN = 0.05, 6.0, 16, 3.5
GRID = [round(k * STEP, 10) for k in range(round(LAST / STEP) + 1)]
SMALL, LARGE, OMEGA_0 = ("cell11", "cell29", "s2u"), (76, 199), {76: 98, 199: 288}
CONSTANT_AT = (2.5, 3.0, 3.5, 4.0)


def first_state(cell):
    if cell == "s2u":
        return S.build("s2u")
    return start_state(cell) if isinstance(cell, int) else make_approximant(*{"cell11": (1, 1), "cell29": (2, 1)}[cell])


def chain(cell, beta, seed):
    if isinstance(cell, int):
        _, every, discard, hot = m5_times(cell, beta)
        samples = 10_000
    else:
        every, discard, hot, samples = 2, 2000, 200, 40_000
    s = (OpenSampler if beta >= TURN else FastSampler)(first_state(cell), 0.0, seed=f"G31/{cell}/{beta}/{seed}")
    if seed % 2:
        s.run(hot)
    s.set_beta(beta)
    s.run(discard)
    e = np.empty(samples)
    for k in range(samples):
        s.run(every)
        e[k] = s.energy
    s.verify()
    a = errors.mean_with_error(e.tolist())
    return {"mean": a["mean"], "error": a["error"], "trusted": a["trusted"], "min": e.min(),
            "levels": np.array(np.unique(e, return_counts=True))}


def simpson(n, h):
    """Weights on n + 1 points: Simpson's rule, the last three intervals by the 3/8 rule if n is odd."""
    w = np.zeros(n + 1)
    even = n if n % 2 == 0 else n - 3
    for k in range(0, even, 2):
        w[k:k + 3] += np.array([1, 4, 1]) * h / 3
    if n % 2:
        w[even:] += np.array([1, 3, 3, 1]) * 3 * h / 8
    return w


def integral(e, e0, stride=1):
    """(integral of <E> - E0 to infinity, its error) on every ``stride``-th point of the grid."""
    points = e[::stride]
    w = simpson(len(points) - 1, STEP * stride)
    w[-1] += 0.5
    return float(w @ (points[:, 0] - e0)), float(np.sqrt(((w * points[:, 1]) ** 2).sum()))


def one_constant(means, shares, e0):
    """(chi2, values) of the four y_i; ``means`` and ``shares``: temperatures x chains."""
    at = [GRID.index(b) for b in CONSTANT_AT]
    cov, y = np.zeros((4, 4)), np.array([-GRID[k] * e0 - math.log(shares[k].mean()) for k in at])
    weight = np.zeros((4, len(GRID)))
    for i, k in enumerate(at[1:], 1):
        weight[i, at[0]:k + 1] = simpson(k - at[0], STEP)
    y += weight @ means.mean(axis=1)
    for k in range(at[0], at[-1] + 1):
        lean = np.outer(weight[:, k], means[k] - means[k].mean())
        if k in at:
            lean[at.index(k)] -= (shares[k] - shares[k].mean()) / shares[k].mean()
        cov += lean @ lean.T / (lean.shape[1] * (lean.shape[1] - 1))
    inverse = np.linalg.inv(cov)
    best = (inverse @ y).sum() / inverse.sum()
    return float((y - best) @ inverse @ (y - best)), y, np.sqrt(np.diag(cov))


def exact(cell):
    """(ln(Omega_all / Omega_0), E0) from the table; supercell states weigh 1 / k."""
    if cell == "s2u":
        lst, ks = S.fixture("s2u")
    else:
        lst = G.listing(cell)
        ks = [1] * len(lst)
    e0 = min(lst.energies)
    return math.log(sum(1 / k for k in ks) / sum(1 / k for e, k in zip(lst.energies, ks) if e == e0)), e0


if __name__ == "__main__":
    gate = Gate("G31", "Entropy sum rule: the integral of the energy counts the states")

    def measure(pool, cells, first, chains):
        jobs = [dict(cell=c, beta=b, seed=s) for c in cells for b in GRID for s in range(first, first + chains)]
        got = run_jobs(pool, "g31", chain, jobs, cost=lambda j: j["cell"] if isinstance(j["cell"], int) else 100)
        out = {}
        for i, c in enumerate(cells):
            block = got[i * len(GRID) * chains:(i + 1) * len(GRID) * chains]
            by_beta = [block[k * chains:(k + 1) * chains] for k in range(len(GRID))]
            out[c] = {"E": np.array([combine([r["mean"] for r in rs], [r["error"] for r in rs], f"{c}, beta {b}: energy") for b, rs in zip(GRID, by_beta)]),
                      "means": np.array([[float(r["mean"]) for r in rs] for rs in by_beta]),
                      "p0": np.array([[float(sum(n for e, n in r["levels"].T if e == 2) / r["levels"][1].sum()) for r in rs] for rs in by_beta]),
                      "min": min(float(r["min"]) for r in block), "trusted": min(sum(bool(r["trusted"]) for r in rs) for rs in by_beta)}
        return out

    cells, record = list(SMALL) + list(LARGE), {}
    laws = {c: exact(c) for c in SMALL} | {c: (None, 2) for c in LARGE}
    with Pool(4) as pool:
        data = measure(pool, cells, 0, CHAINS)
        steps, z, chis = {}, {}, {}
        for c in cells:
            fine, coarse = integral(data[c]["E"], laws[c][1]), integral(data[c]["E"], laws[c][1], 2)
            steps[c] = (fine, coarse)
            if c in SMALL:
                z[c] = (fine[0] - laws[c][0]) / fine[1]
            else:
                chis[c] = one_constant(data[c]["means"], data[c]["p0"], 2)
        bad = [c for c in SMALL if abs(z[c]) >= Z_LINE] + [c for c in LARGE if errors.chi2_probability(chis[c][0], 3) <= P_LINE]
        more = measure(pool, bad, 1000, 4 * CHAINS) if bad else {}
    gate.line("step: grids of step 0.05 and 0.1 differ by less than the statistical error",
              all(abs(f[0] - g[0]) < f[1] for f, g in steps.values()),
              "; ".join(f"{c}: {f[0]:.5f}({f[1]:.5f}) and {g[0]:.5f}" for c, (f, g) in steps.items()))
    for c in SMALL:
        f, ok = steps[c][0], abs(z[c]) < Z_LINE
        detail = f"integral {f[0]:.5f} +- {f[1]:.5f}, exact {laws[c][0]:.5f}, z {z[c]:.2f}; at least {data[c]['trusted']} of {CHAINS} chains trusted"
        if not ok:
            g = integral(more[c]["E"], laws[c][1])
            z2 = (g[0] - laws[c][0]) / g[1]
            ok, detail = abs(z2) < Z_REPEAT, detail + f"; repeat: {g[0]:.5f} +- {g[1]:.5f}, z {z2:.2f}"
        gate.line(f"A {c}", ok, detail)
    for c in LARGE:
        chi2, y, e = chis[c]
        p = errors.chi2_probability(chi2, 3)
        ok, detail = p > P_LINE, (f"chi2 {chi2:.1f} on 3, p {p:.3g}; ln Omega_all - ln Omega_0 - integral below 2.5: "
                                  + ", ".join(f"{a:.4f}({b:.4f})" for a, b in zip(y, e))
                                  + f"; lowest energy seen {data[c]['min']:.0f}; at least {data[c]['trusted']} of {CHAINS} chains trusted")
        if not ok:
            p = errors.chi2_probability(one_constant(more[c]["means"], more[c]["p0"], 2)[0], 3)
            ok, detail = p > P_REPEAT, detail + f"; repeat p {p:.3g}"
        gate.line(f"B {c} tiles: one constant from four temperatures", ok, detail)
    for c in LARGE:
        (value, error), low = steps[c][0], OMEGA_0[c]
        total = value + math.log(low)
        record[c] = {"ln_ratio": [value, error], "ln_omega_all": total, "per_tile": [total / c, error / c],
                     "per_tile_placed": (total + math.log(c)) / c}
        print(f"C {c} tiles: ln Omega_all = {total:.4f} +- {error:.4f}, per tile {total / c:.5f} +- {error / c:.5f}; "
              f"placed tilings (times N): {(total + math.log(c)) / c:.5f}", flush=True)
    gate.close()
    add_to_record("G31", entropy=record, curves={str(c): data[c]["E"].tolist() for c in cells}, grid=GRID)
