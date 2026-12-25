"""G31. Entropy sum rule (gates/protocols/stage4.md)

Law: d ln Z / d beta = -<E>, ln Z(0) = ln(number of states), and for large beta ln Z = -beta E0 +
ln(number of lowest states). Hence
    integral from 0 to infinity of (<E> - E0) d beta = ln(Omega_all / Omega_0),
and for any beta, with p0(beta) the measured share of time in the lowest level,
    ln Omega_all = ln Omega_0 - beta E0 - ln p0(beta) + integral from 0 to beta of <E>.
(Newman and Barkema Sec. 1.2, Eq. 1.9, and Sec. 3.5, Eqs. 3.45-3.47 with footnote 13; Landau and
Binder Sec. 5.8; thermodynamic integration.) Grid: beta = 0 to 6 in steps of 0.1 (rejection-free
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

Amendments (gates thread, 23 December 2026, 11:40 UTC, before the run; stage4.md): the line "step" is
withdrawn (a correct run fails it in 46% of the cases per cell). A: the simulation is compared with the
same Simpson sum and tail rule applied to the exact <E>, z by Welch's law; the exact mesh-and-tail bias is
printed. B: p from resampled chains, chi-square p beside it. On 76 and 199 tiles the mesh bias is
estimated as (coarse - fine) / 15 with its paired error; if that is resolved (p < 0.001) and above a quarter
of the statistical error, the line is UNJUDGED and the grid is halved. C counts states as `list_states` names
them, shifted copies merged. A common wrong Omega_0 would pass B; Omega_0 is tested by G32 line 0.
Runner, same time, before the run: at beta 3.5 and above an excited moment is so rare (a share of 4e-4 of
the time on 76 tiles at beta 6) that single readings would find chains without any and flag them. There a
chain holds 10,000 readings on every cell, and each reading is the average over so many sub-readings one
interval apart that the chain is expected to spend 250 sweeps above the lowest level (first-level counts
over lowest counts of G18, G20 and G32); the share of time in the lowest level is averaged in the same way.
Runner, 23 December 2026, 15:50 UTC, first run stopped before a chain was finished: the loops over the readings run in C
(`chain_loop.py`); the numbers of a chain are the same (checked against the loop in Python, `same_chain`).
Runner, same day, 16:00 UTC, before any result (rule U3 after G24c: at least five of the slowest times are dropped, from
every start): on 76 and 199 tiles from beta 3.5 up the chains drop 5 exp(2 beta) sweeps where that is more than M5's rule
gives. A random start is a quench to beta, and some of them end in one of M6's traps, a tiling above the lowest level with
no way out that costs less than 2; one way out opens once in exp(2 beta) sweeps. Measured on 200 quenches a point: after
M5's 2,000 sweeps 20 (76 tiles) and 28 (199) had not yet seen the lowest level at beta 5, and 33 and 40 at beta 6; after
exp(2 beta) sweeps 1 on each cell at beta 6 and none at beta 5; after 2 exp(2 beta) sweeps none of the 800. The cells of
11 to 29 tiles have no such trap (0 of 400 later than 18 sweeps).

  python gates/g31_entropy_sum_rule.py
"""
import math
from multiprocessing import Pool

from stage4_tools import Sum, add_to_record, m5_times, mean_of, rejected, run_jobs, start_state, verdict, why_of

import numpy as np

import chain_loop as loop
import g18_exact_counts as G
import g20_supercells as S
from common import P_LINE, Gate
from src.lattice.approximant import make_approximant
from src.sampler import errors
from src.sampler.fast import FastSampler
from src.sampler.fast.open import OpenSampler

STEP, LAST, CHAINS, TURN = 0.05, 6.0, 16, 3.5
GRID = [round(k * STEP, 10) for k in range(round(LAST / STEP) + 1)]
SMALL, LARGE, OMEGA_0 = ("cell11", "cell29", "s2u"), (76, 199), {76: 98, 199: 288}
EXCITED = {"cell11": 10 / 8, "cell29": 356 / 32, "s2u": 132 / 28, 76: 5754 / 98, 199: 69812 / 288}      # Omega_1 / Omega_0
CONSTANT_AT = (2.5, 3.0, 3.5, 4.0)


def first_state(cell):
    if cell == "s2u":
        return S.build("s2u")
    return start_state(cell) if isinstance(cell, int) else make_approximant(*{"cell11": (1, 1), "cell29": (2, 1)}[cell])


def settings(cell, beta):
    """(slow time, reading interval, sweeps to drop, sweeps at beta 0 of a random start, readings, sub-readings)"""
    slow, every, discard, hot = m5_times(cell, beta) if isinstance(cell, int) else (None, 2, 2000, 200)
    if beta >= TURN:
        if isinstance(cell, int):
            discard = max(discard, math.ceil(5 * math.exp(2 * beta)))
        return slow, every, discard, hot, 10_000, math.ceil(250 / (EXCITED[cell] * math.exp(-2 * beta) * 10_000 * every))
    return slow, every, discard, hot, 10_000 if isinstance(cell, int) else 40_000, 1


def chain(cell, beta, seed, every, discard, hot, samples, sub, in_python=False):
    s = (OpenSampler if beta >= TURN else FastSampler)(first_state(cell), 0.0, seed=f"G31/{cell}/{beta}/{seed}")
    if seed % 2:
        s.run(hot)
    s.set_beta(beta)
    s.run(discard)
    if in_python:
        e, low = np.empty(samples), 0
        for k in range(samples):
            total = 0
            for _ in range(sub):
                s.run(every)
                total += s.energy
                low += s.energy == 2
            e[k] = total / sub
    elif beta >= TURN:
        above, lowest = loop.free_bins(s, every * s.n, sub, samples, 2)
        e, low = (above + 2 * sub) / sub, int(lowest.sum())
    else:                                                            # one sub-reading only
        e = loop.plain_series(s, every, samples)[0]
        low = int((e == 2).sum())
    s.verify()
    return {"E": e, "p0": low / (samples * sub), "min": e.min()}


def same_chain(cell, beta, sub):
    """Do the loops in C and in Python give one chain?"""
    a, b = (chain(cell, beta, 1, 2, 100, 50, 300, sub, in_python=p) for p in (False, True))
    return np.array_equal(a["E"], b["E"]) and a["p0"] == b["p0"]


def simpson(n, h):
    """Weights on n + 1 points: Simpson's rule, the last three intervals by the 3/8 rule if n is odd."""
    w = np.zeros(n + 1)
    even = n if n % 2 == 0 else n - 3
    for k in range(0, even, 2):
        w[k:k + 3] += np.array([1, 4, 1]) * h / 3
    if n % 2:
        w[even:] += np.array([1, 3, 3, 1]) * 3 * h / 8
    return w


def grid_weights(stride=1):
    """Weights of the integral of <E> - E0 to infinity on every ``stride``-th point of the grid."""
    w = np.zeros(len(GRID))
    w[::stride] = simpson((len(GRID) - 1) // stride, STEP * stride)
    w[-1] += 0.5
    return w


def integral(e, e0, stride=1):
    """`Sum` of <E> - E0 over the grid; ``e``: one `Mean` per temperature."""
    w = grid_weights(stride)
    return Sum([(a, m) for a, m in zip(w, e) if a], constant=-e0 * float(w.sum()))


def one_constant(means, shares, e0, count=20_000):
    """(chi2, p from resampled chains, values, errors) of the four y_i; ``means`` and ``shares``: temperatures
    x chains. ``lean``: what each chain adds to the four values, to first order."""
    at = [GRID.index(b) for b in CONSTANT_AT]
    y = np.array([-GRID[k] * e0 - math.log(shares[k].mean()) for k in at])
    weight = np.zeros((4, len(GRID)))
    for i, k in enumerate(at[1:], 1):
        weight[i, at[0]:k + 1] = simpson(k - at[0], STEP)
    y += weight @ means.mean(axis=1)
    rng = np.random.default_rng(31)
    cov, cov_drawn, y_drawn = np.zeros((4, 4)), np.zeros((count, 4, 4)), np.zeros((count, 4))
    for k in range(at[0], at[-1] + 1):
        lean = np.outer(weight[:, k], means[k] - means[k].mean())
        if k in at:
            lean[at.index(k)] -= (shares[k] - shares[k].mean()) / shares[k].mean()
        r = lean.shape[1]
        cov += lean @ lean.T / (r * (r - 1))
        drawn = lean[:, rng.integers(0, r, (count, r))].transpose(1, 0, 2)            # resamples x 4 x chains
        middle = drawn.mean(axis=2, keepdims=True)
        y_drawn += middle[:, :, 0]
        cov_drawn += (drawn - middle) @ (drawn - middle).transpose(0, 2, 1) / (r * (r - 1))

    cov_drawn += 1e-6 * np.diag(np.diag(cov))                    # a draw may take one chain only

    def chi2(y, cov):
        inverse = np.linalg.inv(cov)
        best = (inverse @ y[:, :, None]).sum(axis=(1, 2)) / inverse.sum(axis=(1, 2))
        d = y - best[:, None]
        return np.einsum("ni,nij,nj->n", d, inverse, d)

    seen = float(chi2(y[None], cov[None])[0])
    return seen, float((1 + (chi2(y_drawn, cov_drawn) >= seen).sum()) / (1 + count)), y, np.sqrt(np.diag(cov))


def exact(cell):
    """(ln(Omega_all / Omega_0), E0, the grid's sum over the exact <E>) from the table; supercell states
    weigh 1 / k."""
    if cell == "s2u":
        lst, ks = S.fixture("s2u")
    else:
        lst = G.listing(cell)
        ks = [1] * len(lst)
    e0 = min(lst.energies)
    e, k = np.array(lst.energies, float) - e0, np.array(ks, float)
    mean = [float((e * np.exp(-b * e) / k).sum() / (np.exp(-b * e) / k).sum()) for b in GRID]
    return math.log((1 / k).sum() / (1 / k[e == 0]).sum()), e0, float(grid_weights() @ mean)


if __name__ == "__main__":
    if not all(same_chain(c, b, sub) for c in SMALL + LARGE for b, sub in ((0.0, 1), (2.0, 1), (3.5, 7), (5.0, 20))):
        raise SystemExit("The loop in C does not give the chain of the loop in Python.")
    gate = Gate("G31", "Entropy sum rule: the integral of the energy counts the states")

    def measure(pool, cells, first, chains):
        jobs = [dict(zip(("cell", "beta", "seed", "every", "discard", "hot", "samples", "sub"), (c, b, s, *settings(c, b)[1:])))
                for c in cells for b in GRID for s in range(first, first + chains)]
        got = run_jobs(pool, "g31", chain, jobs, cost=lambda j: (j["cell"] if isinstance(j["cell"], int) else 25)
                       * j["every"] * j["samples"] * j["sub"])
        out = {}
        for i, c in enumerate(cells):
            block = got[i * len(GRID) * chains:(i + 1) * len(GRID) * chains]
            by_beta = [block[k * chains:(k + 1) * chains] for k in range(len(GRID))]
            slow = [settings(c, b)[0] and settings(c, b)[0] / settings(c, b)[1] / settings(c, b)[5] for b in GRID]
            energy = [mean_of([r["E"] for r in rs], f"{c}, beta {b}: energy", t) for b, rs, t in zip(GRID, by_beta, slow)]
            out[c] = {"E": energy, "means": np.array([m.values for m in energy]),
                      "p0": np.array([[float(r["p0"]) for r in rs] for rs in by_beta]), "min": min(float(r["min"]) for r in block)}
        return out

    cells, record = list(SMALL) + list(LARGE), {}
    laws = {c: exact(c) for c in SMALL} | {c: (None, 2, None) for c in LARGE}

    def line_a(c, data):
        s = integral(data["E"], laws[c][1])
        d = Sum(s.terms, s.value - laws[c][2] - sum(w * m.value for w, m in s.terms))
        return d.p, (f"integral {s.value:.5f} +- {s.error:.5f}, the same sum over the exact energies {laws[c][2]:.5f} "
                     f"(exact ln ratio {laws[c][0]:.5f}, mesh and tail {laws[c][2] - laws[c][0]:+.2g}); {d}"), s.why

    def line_b(c, data):
        chi2, p, y, e = one_constant(data["means"], data["p0"], 2)
        fine = integral(data["E"], 2)
        mesh = Sum([(w, m) for w, m in zip((grid_weights(2) - grid_weights()) / 15, data["E"]) if w])
        coarse = mesh.p < P_LINE and abs(mesh.value) > fine.error / 4
        near = data["E"][GRID.index(CONSTANT_AT[0]):GRID.index(CONSTANT_AT[-1]) + 1]
        return p, (f"chi2 {chi2:.1f} on 3, p {p:.3g} (resampled chains; chi-square law {errors.chi2_probability(chi2, 3):.3g}); "
                   "ln Omega_all - ln Omega_0 - integral below 2.5: " + ", ".join(f"{a:.4f}({b:.4f})" for a, b in zip(y, e))
                   + f"; mesh bias {mesh.value:+.2g}({mesh.error:.1g}) against the error {fine.error:.2g} of the whole integral; lowest energy seen "
                   f"{data['min']:.0f}; at least {min(m.trusted for m in near)} of {near[0].chains} chains trusted"), "the grid is too coarse" if coarse else why_of(near)

    lines = {c: line_a for c in SMALL} | {c: line_b for c in LARGE}
    with Pool(4) as pool:
        data = measure(pool, cells, 0, CHAINS)
        first = {c: lines[c](c, data[c]) for c in cells}
        bad = [c for c in cells if rejected(first[c][0], first[c][2])]
        more = measure(pool, bad, 1000, 4 * CHAINS) if bad else {}
    for c in cells:
        p, detail, why = first[c]
        verdict(gate, f"A {c}" if c in SMALL else f"B {c} tiles: one constant from four temperatures", p, detail, why,
                lines[c](c, more[c]) if c in more else None)
    for c in LARGE:
        s, low = integral(data[c]["E"], 2), OMEGA_0[c]
        total = s.value + math.log(low)
        record[c] = {"ln_ratio": [s.value, s.error], "ln_omega_all": total, "per_tile": [total / c, s.error / c],
                     "per_tile_placed": (total + math.log(c)) / c, "flags": s.why}
        print(f"C {c} tiles: ln Omega_all = {total:.4f} +- {s.error:.4f}, per tile {total / c:.5f} +- {s.error / c:.5f}, states as "
              f"list_states names them (shifted copies merged); placed tilings (times N): {(total + math.log(c)) / c:.5f}"
              + (f"; flags: {s.why}" if s.why else ""), flush=True)
    gate.close()
    add_to_record("G31", entropy=record, curves={str(c): [m[:4] for m in data[c]["E"]] for c in cells}, grid=GRID)
