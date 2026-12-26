"""G50. The law of the moves of the front sampler under uniform cooling, by a second exact route
(gates/protocols/m8.md).

Exact: M4's listing of the 29-tile cell (exact.list_states: 13,888 tilings and every flip between them; no pinned strip,
nothing of tests/m8). The probability of each tiling is carried forward attempt by attempt. One attempt picks each of
the n = 29 vertices with probability 1/n; a flip of energy change d is accepted with min(1, exp(-beta d)) (Metropolis)
or 1 / (1 + exp(beta d)) (heat bath). Start: the ideal tiling, 20 sweeps at beta 0. Then attempt k = 0, 1, 2, ... reads
beta = 3 min(1, k / (30 n)).
Runs: 20,000 of FrontSampler(seed_strip=0) for each rule, 20 sweeps at flat(0), then uniform_ramp(3, 30), energy read
at 15, 30 and 60 sweeps. Seeds gates/m8/G50/<rule>/<number>.

Lines (p > 0.001; else once again with fresh seeds and 80,000 runs at p > 0.01): chi-square of the law of the energy,
levels with an expectation below 5 merged (errors.pooled_chi2), at each of the three times for both rules: six lines.
Seventh: the same at t = 0, after the hot part; both rules have a hot part of their own, so the line is the sum of the
two chi-squares. A level that the exact law gives less than 0.001 expected runs but the runs show fails a line at once
(as G19). Checked beside: the probabilities add up to 1.

Run:  python gates/g50_exact_cooling.py [WORKERS]            (about two minutes)
"""
import math
import sys
from collections import Counter
from multiprocessing import Pool

import numpy as np
import scipy.sparse as sp

from common import Gate, P_LINE, P_REPEAT

from src.energy.matching_rules import MatchingRuleEnergy
from src.lattice.approximant import make_approximant
from src.sampler import errors, exact
from src.sampler.fast.front import FrontSampler, flat, uniform_ramp

HOT, RAMP, COLD, TIMES, RUNS = 20, 30, 3.0, (15, 30, 60), 20_000
RULES = ("metropolis", "heat_bath")


def accept(rule, beta, d):
    return 1.0 / (1.0 + math.exp(beta * d)) if rule == "heat_bath" else min(1.0, math.exp(-beta * d))


def exact_laws(listing):
    """{rule: [law at t = 0, 15, 30, 60]}, a law being {energy: probability}."""
    size, n = len(listing), listing.n_vertices
    energies = np.array(listing.energies)
    flips = {}
    for i, moves in enumerate(listing.moves):
        for j, d in moves:
            flips.setdefault(d, ([], []))
            flips[d][0].append(i)
            flips[d][1].append(j)
    into = {d: sp.csr_matrix((np.ones(len(i)), (j, i)), shape=(size, size)) for d, (i, j) in flips.items()}
    out_of = {d: np.bincount(i, minlength=size).astype(float) for d, (i, _) in flips.items()}

    def law(v):
        return {int(e): float(v[energies == e].sum()) for e in np.unique(energies)}

    laws, sums = {}, []
    for rule in RULES:
        v = np.zeros(size)
        v[0] = 1.0                      # the start of the listing is the ideal tiling

        def attempt(v, beta):
            new = v.copy()
            for d in into:
                new += accept(rule, beta, d) / n * (into[d] @ v - out_of[d] * v)
            return new

        for _ in range(HOT * n):
            v = attempt(v, 0.0)
        laws[rule] = [law(v)]
        for k in range(max(TIMES) * n):
            v = attempt(v, COLD * min(1.0, k / (RAMP * n)))
            if k + 1 in [t * n for t in TIMES]:
                laws[rule].append(law(v))
        sums.append(float(v.sum()))
    return laws, sums


def chunk(job):
    rule, tag, numbers = job
    state = make_approximant(2, 1)
    profile, out = uniform_ramp(COLD, RAMP), [Counter() for _ in range(1 + len(TIMES))]
    for k in numbers:
        f = FrontSampler(state, 0.0, seed=f"gates/m8/G50/{tag}{rule}/{k}", seed_strip=0.0, rule=rule)
        f.run_profile(HOT * f.n, flat(0.0))
        out[0][f.energy] += 1
        f.begin()
        for i, t in enumerate(TIMES):
            f.run_to(t, profile)
            out[i + 1][f.energy] += 1
    return rule, out


def runs(pool, tag, number):
    jobs = [(rule, tag, range(a, min(a + 250, number))) for rule in RULES for a in range(0, number, 250)]
    total = {rule: [Counter() for _ in range(1 + len(TIMES))] for rule in RULES}
    for rule, part in pool.imap_unordered(chunk, jobs):
        for a, b in zip(total[rule], part):
            a.update(b)
    return total


def compare(law, seen, number):
    levels = sorted(set(law) | set(seen))
    if any(seen[e] and number * law.get(e, 0.0) < 1e-3 for e in levels):
        return math.inf, 0, 0.0
    return errors.pooled_chi2([seen[e] for e in levels], [number * law.get(e, 0.0) for e in levels])


def judge(laws, seen, number):
    out = {}
    first = [compare(laws[r][0], seen[r][0], number) for r in RULES]
    chi2, dof = sum(x[0] for x in first), sum(x[1] for x in first)
    out["t = 0 (after the hot part), both rules"] = (chi2, dof, errors.chi2_probability(chi2, dof) if math.isfinite(chi2) else 0.0)
    for rule in RULES:
        for i, t in enumerate(TIMES):
            out[f"{rule}, t = {t}"] = compare(laws[rule][i + 1], seen[rule][i + 1], number)
    return out


def main(workers):
    g = Gate("G50", "The law of the moves under uniform cooling by a second exact route (29 tiles)")
    listing = exact.list_states(make_approximant(2, 1), MatchingRuleEnergy.four_level())
    laws, sums = exact_laws(listing)
    print(f"{len(listing)} tilings; probabilities add up to 1 within {max(abs(s - 1) for s in sums):.1e}")
    if max(abs(s - 1) for s in sums) > 1e-9:
        raise SystemExit("The carried probabilities do not add up to 1.")
    mean = lambda law, number=1: sum(e * p for e, p in law.items()) / number      # noqa: E731
    with Pool(workers) as pool:
        seen = runs(pool, "", RUNS)
        result, again = judge(laws, seen, RUNS), {}
        if any(p <= P_LINE for _, _, p in result.values()):
            seen4 = runs(pool, "repeat/", 4 * RUNS)
            again = judge(laws, seen4, 4 * RUNS)
    for name, (chi2, dof, p) in result.items():
        text = f"chi2 {chi2:.1f}, dof {dof}, p {p:.3g}"
        good = p > P_LINE
        if not good:
            c, d, q = again[name]
            good, text = q > P_REPEAT, text + f"; repeat with {4 * RUNS:,} runs: chi2 {c:.1f}, dof {d}, p {q:.3g}"
        if "," in name and "both" not in name:
            rule, i = name.split(",")[0], 1 + TIMES.index(int(name.split("=")[1]))
            text += f"; mean energy {mean(seen[rule][i], RUNS):.4f}, exact {mean(laws[rule][i]):.4f}"
        g.line(name, good, text)
    g.close()


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 4)
