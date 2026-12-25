"""G60. The law of the moves of M9's sampler and its door ledger against an exact chain (gates/protocols/m9.md). Written without
tests/m9.

Systems: M7's (scripts/m7/exact_small.py, ``systems``): the 29-tile cell with its 3-tile pore (28 vertices), and with
the same three tiles pinned (29 vertices). exact.list_states lists every tiling flips can reach, named by absolute position,
and every flip between them with its energy change. The probabilities are carried forward attempt by attempt: each of the
n vertices is picked with probability 1/n, a flip of energy change d is accepted with min(1, exp(-beta d)) (Metropolis) or
1 / (1 + exp(beta d)) (heat bath). Start: the ideal tiling.

A. run_profile: 20 sweeps at flat(0), then uniform_ramp(3, 30); law of the energy at 15, 30 and 60 sweeps; both rules, pore and pin:
   12 lines. 20,000 runs each, seeds gates/m9/G60/ramp/<system>/<rule>/<k>.
B. advance at beta 2 (Metropolis) from the ideal tiling; law of the energy at 5, 20 and 80 sweeps, pore and pin: 6 lines. 20,000
   runs, seeds gates/m9/G60/advance/<system>/<k>. (Stopping ``advance`` at a reading and going on is exact in law.)
C. In the runs of B with the pore: mean number booked as left and as came in, over all doors, by 20 and by 80 sweeps, against the
   sum over all attempts of the exact rate of accepted flips of energy change -1 and +1: 4 lines, z-test.
Lines p > 0.001; those that miss it once again with fresh seeds and four times the runs at p > 0.01. Levels with an
expectation below 5 are merged; a level that cannot occur fails its line at once.

Run:  python gates/g60_exact_obstacles.py [WORKERS]
"""
import importlib.util
import math
import sys
from collections import Counter
from multiprocessing import Pool

import numpy as np
import scipy.sparse as sp
from scipy import stats

from common import P_LINE, P_REPEAT, ROOT, Gate
from g50_exact_cooling import accept, compare

from src.energy.matching_rules import MatchingRuleEnergy
from src.sampler import exact
from src.sampler.fast.arrival import ArrivalSampler, flat, uniform_ramp

HOT, RAMP, COLD, TIMES = 20, 30, 3.0, (15, 30, 60)
BETA, LATER, BOOKED = 2.0, (5, 20, 80), (20, 80)
RULES, RUNS = ("metropolis", "heat_bath"), 20_000


def systems():
    spec = importlib.util.spec_from_file_location("m7_exact_small", ROOT / "scripts/m7/exact_small.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    found = {name.split(":")[0]: state for name, state in module.systems() if "one hexagon" in name or "same 3 tiles" in name}
    if set(found) != {"pore", "pin"}:
        raise SystemExit("The two systems of M7 are not found.")
    return found


class Chain:
    """The exact chain on a listing."""

    def __init__(self, state):
        self.listing = exact.list_states(state, MatchingRuleEnergy.four_level())
        self.n, self.size, self.energies = state.n_vertices, len(self.listing), np.array(self.listing.energies)
        flips = {}
        for i, moves in enumerate(self.listing.moves):
            for j, d in moves:
                a, b = flips.setdefault(d, ([], []))
                a.append(i)
                b.append(j)
        self.into = {d: sp.csr_matrix((np.ones(len(i)), (j, i)), shape=(self.size, self.size)) for d, (i, j) in flips.items()}
        self.out_of = {d: np.bincount(i, minlength=self.size).astype(float) for d, (i, _) in flips.items()}

    def start(self):
        v = np.zeros(self.size)
        v[0] = 1.0
        return v

    def attempt(self, v, rule, beta):
        """(probabilities after one attempt, accepted flips of energy change -1, of +1 expected in it)."""
        new, rate = v.copy(), {}
        for d in self.into:
            p = accept(rule, beta, d) / self.n
            new += p * (self.into[d] @ v - self.out_of[d] * v)
            rate[d] = p * float(self.out_of[d] @ v)
        return new, rate.get(-1, 0.0), rate.get(1, 0.0)

    def law(self, v):
        return {int(e): float(v[self.energies == e].sum()) for e in np.unique(self.energies)}


def exact_laws(name, state):
    c, out = Chain(state), {}
    for rule in RULES:
        v = c.start()
        for _ in range(HOT * c.n):
            v, _, _ = c.attempt(v, rule, 0.0)
        for k in range(max(TIMES) * c.n):
            v, _, _ = c.attempt(v, rule, COLD * min(1.0, k / (RAMP * c.n)))
            if (k + 1) % c.n == 0 and (k + 1) // c.n in TIMES:
                out[f"A {name}, {rule}, t = {(k + 1) // c.n}"] = c.law(v)
        assert abs(v.sum() - 1) < 1e-9
    v, left, came, booked = c.start(), 0.0, 0.0, {}
    for k in range(max(LATER) * c.n):
        v, a, b = c.attempt(v, "metropolis", BETA)
        left, came = left + a, came + b
        if (k + 1) % c.n == 0 and (k + 1) // c.n in LATER:
            t = (k + 1) // c.n
            out[f"B {name}, t = {t}"] = c.law(v)
            booked[t] = (left, came)
    return len(c.listing), c.n, out, booked


def chunk(job):
    what, name, rule, tag, numbers = job
    state = chunk.states[name]
    seen, books = {}, []
    for k in numbers:
        if what == "ramp":
            s = ArrivalSampler(state, 0.0, seed=f"gates/m9/G60/ramp/{tag}{name}/{rule}/{k}", rule=rule)
            s.run_profile(HOT * s.n, flat(0.0))
            s.begin()
            for t in TIMES:
                s.run_to(t, uniform_ramp(COLD, RAMP))
                seen.setdefault(f"A {name}, {rule}, t = {t}", Counter())[s.energy] += 1
        else:
            s = ArrivalSampler(state, BETA, seed=f"gates/m9/G60/advance/{tag}{name}/{k}")
            row = []
            for t in LATER:
                s.advance(t * s.n - s.time)
                seen.setdefault(f"B {name}, t = {t}", Counter())[s.energy] += 1
                if t in BOOKED:
                    table = s.doors().values()
                    row += [sum(x for _, x in table), sum(x for x, _ in table)]
            books.append(row)
    return name, seen, books


def runs(pool, tag, number):
    jobs = [("ramp", name, rule, tag, range(a, a + 500)) for name in chunk.states for rule in RULES for a in range(0, number, 500)]
    jobs += [("advance", name, "metropolis", tag, range(a, a + 500)) for name in chunk.states for a in range(0, number, 500)]
    seen, books = {}, {name: [] for name in chunk.states}
    for name, part, rows in pool.imap_unordered(chunk, jobs):
        for key, counter in part.items():
            seen.setdefault(key, Counter()).update(counter)
        books[name] += rows
    return seen, books


def judge(laws, booked, seen, books, number):
    out = {}
    for key, law in laws.items():
        chi2, dof, p = compare(law, seen[key], number)
        mean = sum(e * k for e, k in seen[key].items()) / number
        out[key] = p, f"chi2 {chi2:.1f}, dof {dof}, p {p:.3g}; mean energy {mean:.4f}, exact {sum(e * q for e, q in law.items()):.4f}"
    table = np.array(books["pore"], float)
    for i, t in enumerate(BOOKED):
        for j, word in enumerate(("left", "came in")):
            x = table[:, 2 * i + j]
            error = x.std(ddof=1) / math.sqrt(len(x))
            z = (x.mean() - booked["pore"][t][j]) / error
            p = float(2 * stats.norm.sf(abs(z)))
            out[f"C pore, {word} by {t} sweeps"] = p, f"{x.mean():.4f}({error:.4f}), exact {booked['pore'][t][j]:.4f}, z {z:+.2f}, p {p:.3g}"
    return out


def main(workers):
    g = Gate("G60", "The law of the moves and the door ledger against an exact chain (29 tiles, pore and pin)")
    states = systems()
    laws, booked = {}, {}
    with Pool(2) as pool:
        for name, (size, n, law, book) in zip(states, pool.starmap(exact_laws, states.items())):
            print(f"{name}: {size:,} tilings, {n} vertices")
            laws |= law
            booked[name] = book
    if any(sum(b) for b in booked["pin"].values()):
        raise SystemExit("A flip next to pinned tiles alone changes the energy by one.")
    chunk.states = states
    with Pool(workers) as pool:
        first = judge(laws, booked, *runs(pool, "", RUNS), RUNS)
        again = judge(laws, booked, *runs(pool, "repeat/", 4 * RUNS), 4 * RUNS) if any(p <= P_LINE for p, _ in first.values()) else {}
    for key in sorted(first):
        p, text = first[key]
        good = p > P_LINE
        if not good:
            good, text = again[key][0] > P_REPEAT, text + f"; repeat with {4 * RUNS:,} runs: " + again[key][1]
        g.line(key, good, text)
    if len(first) != 22:
        raise SystemExit(f"{len(first)} lines, 22 expected")
    g.close()


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 4)
