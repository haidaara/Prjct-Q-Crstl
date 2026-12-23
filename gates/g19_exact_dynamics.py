"""G19. Exact dynamics from the same tables: the law in time, not only in equilibrium.

All on the exact Metropolis tables of G18 (uniform pick, one attempt = one matrix step).
Start: a fixed state of the cell (the first listed state of energy 12 on the 29-tile cell,
of energy 6 on the 11-tile cell), so the exact law at t = 0 is one point.

A. Cooling schedule against the annealing runner (src/annealing/runner.anneal on the compiled
   sampler, started with runner.make_sampler on the start state). Schedules: linear_beta
   0.5 -> 3 in 5 steps over 100 sweeps, and stepwise (1, 2, 4) over 60 sweeps, on 29 tiles;
   linear_beta 0.5 -> 4 in 4 steps over 40 sweeps on 11 tiles. Exact law: the start vector
   times the product of the stage matrices P(beta)^attempts. 4,000 runs each.
   Lines: energy-level law at the end of each stage (chi-square); first-passage time to the
   target energy 2 binned at the exact deciles plus "not reached" (chi-square), and its mean
   over the runs that reached it is not tested separately (the bins carry it).
B. Holding temperature, first time the energy reaches 2 (FastSampler.run_until) against the
   absorbing chain: 29 tiles at beta 1, 3 and infinity (zero temperature, moves of cost <= 0),
   11 tiles at beta 2. 4,000 runs each, capped where the exact survival falls below 1e-5.
   Lines: first-passage time binned at the exact deciles (chi-square); mean first-passage
   time (z test, exact mean = sum of the survival curve; runs at the cap are none or few,
   their share against the exact survival at the cap).
C. The rejection-free clock. Law of the energy level after t attempts from the start state,
   t = 50 sweeps at beta 2 and 20 sweeps at beta 4 on 29 tiles: Python rejection-free with
   the geometric clock (advance(t)), the open kernel (advance(t)), and the compiled plain
   kernel as control; 3,000 runs each (Python: 1,500). Chi-square against start x P^t.
A level, or "not reached", that the exact law gives an expected count below 0.001 but the runs
show fails the line at once (pooled chi-square would merge it away; see G12).
Pass lines (fixed before the run): every line inside rule 4 (p > 0.001, else one repeat with
fresh seeds and four times the runs at p > 0.01).
Sources: Bortz-Kalos-Lebowitz 1975; Newman-Barkema Sec. 2.4.
"""
import math
import sys
from collections import Counter
from multiprocessing import Pool

import numpy as np
import scipy.sparse as sp

from common import Gate, P_LINE, P_REPEAT
from g18_exact_counts import listing, rows, FOUR
from src.annealing import schedules
from src.annealing.runner import anneal, make_sampler
from src.sampler import errors
from src.sampler.fast import FastSampler
from src.sampler.fast.open import OpenSampler
from src.sampler.rejection_free import RejectionFreeSampler

TARGET = 2


def start_index(fixture):
    lst = listing(fixture)
    e = 12 if fixture == "cell29" else 6
    return lst.energies.index(e)


_MATS = {}


def matrix_T(fixture, beta):
    """Transpose of the transition matrix (so that v_next = M @ v)."""
    key = (fixture, beta)
    if key not in _MATS:
        lst = listing(fixture)
        r = rows(lst, beta, "metropolis")
        i_, j_, v_ = [], [], []
        for i, row in enumerate(r):
            for j, p in row.items():
                i_.append(j)
                j_.append(i)
                v_.append(p)
        _MATS[key] = sp.csr_matrix((v_, (i_, j_)), shape=(len(r), len(r)))
    return _MATS[key]


def level_law(fixture, v):
    lst = listing(fixture)
    out = Counter()
    for e, p in zip(lst.energies, v):
        out[e] += p
    return dict(sorted(out.items()))


def exact_schedule(fixture, schedule, n):
    """Level laws at stage ends and the first-passage law (per attempt) under the schedule."""
    lst = listing(fixture)
    v = np.zeros(len(lst))
    v[start_index(fixture)] = 1.0
    target = np.array([e <= TARGET for e in lst.energies])
    w = v.copy()                    # mass not yet absorbed
    hit = []
    ends = []
    for stage in schedule.stages:
        m = matrix_T(fixture, stage.beta)
        for _ in range(stage.sweeps * n):
            v = m @ v
            w = m @ w
            hit.append(float(w[target].sum()))
            w[target] = 0.0
        ends.append(level_law(fixture, v))
    return ends, np.array(hit), float(w.sum())


def exact_hold(fixture, beta, tail=1e-5, cap=3_000_000):
    lst = listing(fixture)
    m = matrix_T(fixture, beta)
    w = np.zeros(len(lst))
    w[start_index(fixture)] = 1.0
    target = np.array([e <= TARGET for e in lst.energies])
    hit = []
    while w.sum() > tail and len(hit) < cap:
        w = m @ w
        hit.append(float(w[target].sum()))
        w[target] = 0.0
    return np.array(hit), float(w.sum())


def decile_edges(hit):
    cdf = np.cumsum(hit)
    total = cdf[-1]
    edges = [int(np.searchsorted(cdf, total * q / 10)) + 1 for q in range(1, 10)]
    return sorted(set(edges))


def binned_test(times, hit, rest):
    """times: first-passage attempt (1-based) or None. Bins at the exact deciles + not reached."""
    edges = decile_edges(hit)
    cdf = np.concatenate([[0.0], np.cumsum(hit)])
    bounds = [0] + edges + [len(hit)]
    exp_p = [cdf[b] - cdf[a] for a, b in zip(bounds[:-1], bounds[1:])] + [rest]
    obs = [0] * len(exp_p)
    for t in times:
        if t is None or t > len(hit):
            obs[-1] += 1
        else:
            k = int(np.searchsorted(edges, t, side="left"))     # bin (a, b] holds t = b
            obs[k] += 1
    n = len(times)
    if obs[-1] and n * rest < 1e-3:
        return math.inf, 0, 0.0          # runs that never arrive where the exact law says all do
    return errors.pooled_chi2(obs, [n * p for p in exp_p])


def sched(name):
    if name == "lin29":
        return "cell29", schedules.linear_beta(0.5, 3.0, 5, 100)
    if name == "step29":
        return "cell29", schedules.stepwise([1.0, 2.0, 4.0], 60)
    return "cell11", schedules.linear_beta(0.5, 4.0, 4, 40)


def task_a(args):
    name, seed, runs = args
    fixture, schedule = sched(name)
    lst = listing(fixture)
    start = lst.state(start_index(fixture))
    ends, firsts = [], []
    for r in range(runs):
        s = make_sampler(start.copy(), seed=(seed, r))
        out = anneal(s, schedule, target=TARGET)
        ends.append(out["stage_energy"])
        firsts.append(out["first_passage"])
    return ends, firsts


def task_b(args):
    fixture, beta, seed, runs, cap = args
    lst = listing(fixture)
    start = lst.state(start_index(fixture))
    times = []
    for r in range(runs):
        s = FastSampler(start.copy(), beta, seed=(seed, r))
        times.append(s.attempts if s.run_until(TARGET, cap) else None)
    return times


def task_c(args):
    kind, beta, sweeps, seed, runs = args
    lst = listing("cell29")
    start = lst.state(start_index("cell29"))
    t = sweeps * lst.n_vertices
    out = Counter()
    for r in range(runs):
        if kind == "py_rf":
            s = RejectionFreeSampler(start.copy(), FOUR, beta, seed=(seed, r), clock="geometric")
            s.advance(t)
        elif kind == "open_rf":
            s = OpenSampler(start.copy(), beta, seed=(seed, r))
            s.advance(t)
        else:
            s = FastSampler(start.copy(), beta, seed=(seed, r))
            s.run_attempts(t)
        out[int(s.energy)] += 1
    return out


def law_test(counts, law):
    """Chi-square of observed level counts against an exact law. A level the law gives (almost)
    no weight but the runs reach fails at once: pooled_chi2 would merge it away (G12)."""
    n = sum(counts.values())
    if any(law.get(e, 0.0) * n < 1e-3 for e in counts):
        return 0.0
    keys = sorted(law)
    return errors.pooled_chi2([counts.get(e, 0) for e in keys], [n * law[e] for e in keys])[2]


def split(task, args_list, pool):
    return pool.map(task, args_list, chunksize=1)


def part_a(gate, pool):
    for name in ("lin29", "step29", "lin11"):
        fixture, schedule = sched(name)
        n = listing(fixture).n_vertices
        laws, hit, rest = exact_schedule(fixture, schedule, n)

        def run(seed, runs):
            parts = split(task_a, [(name, (seed, k), runs // 4) for k in range(4)], pool)
            ends = [e for p in parts for e in p[0]]
            firsts = [f for p in parts for f in p[1]]
            ps = []
            for k, law in enumerate(laws):
                ps.append(law_test(Counter(e[k] for e in ends), law))
            ps.append(binned_test(firsts, hit, rest)[2])
            return ps
        ps = run(f"G19A/{name}", 4000)
        note = ""
        if min(ps) <= P_LINE:
            ps2 = run(f"G19A/{name}/repeat", 16000)
            note = f"; REPEAT p {[round(p, 4) for p in ps2]}"
            ok = min(ps2) > P_REPEAT
        else:
            ok = True
        gate.line(f"A {name}: stage-end level laws and first-passage law under the schedule", ok,
                  f"{schedule.describe() if hasattr(schedule, 'describe') else name}; p per stage end then first passage "
                  f"{[round(p, 4) for p in ps]}; exact P(not reached) {rest:.4f}{note}")


def part_b(gate, pool):
    for fixture, beta in (("cell29", 1.0), ("cell29", 3.0), ("cell29", math.inf), ("cell11", 2.0)):
        hit, rest = exact_hold(fixture, beta)
        cap = len(hit)
        t_axis = np.arange(1, cap + 1, dtype=float)
        exact_mean = float(np.sum(t_axis * hit)) + rest * cap          # runs at the cap count as cap
        exact_var = float(np.sum(t_axis ** 2 * hit)) + rest * cap ** 2 - exact_mean ** 2

        def run(seed, runs):
            parts = split(task_b, [(fixture, beta, (seed, k), runs // 4, cap) for k in range(4)], pool)
            times = [t for p in parts for t in p]
            p_bins = binned_test(times, hit, rest)[2]
            finished = [t for t in times if t is not None]
            vals = [t if t is not None else cap for t in times]
            z = (np.mean(vals) - exact_mean) / math.sqrt(exact_var / len(vals))
            return p_bins, math.erfc(abs(z) / math.sqrt(2)), float(np.mean(vals)), len(times) - len(finished)
        p1, p2, mean, unfinished = run(f"G19B/{fixture}/{beta}", 4000)
        note = ""
        ok = True
        if min(p1, p2) <= P_LINE:
            q1, q2, mean2, unf2 = run(f"G19B/{fixture}/{beta}/repeat", 16000)
            note = f"; REPEAT p {q1:.3g}, {q2:.3g}"
            ok = min(q1, q2) > P_REPEAT
        gate.line(f"B {fixture} beta {beta}: first passage to E = 2 (deciles, mean)", ok,
                  f"p bins {p1:.3g}, p mean {p2:.3g}; mean {mean:.1f} vs exact {exact_mean:.1f} attempts; "
                  f"cap {cap} attempts, not reached {unfinished} (exact share {rest:.2e}){note}")


def part_c(gate, pool):
    lst = listing("cell29")
    for beta, sweeps in ((2.0, 50), (4.0, 20)):
        m = matrix_T("cell29", beta)
        v = np.zeros(len(lst))
        v[start_index("cell29")] = 1.0
        for _ in range(sweeps * lst.n_vertices):
            v = m @ v
        law = level_law("cell29", v)
        for kind, runs in (("py_rf", 1500), ("open_rf", 3000), ("fast", 3000)):
            def run(seed, runs):
                parts = split(task_c, [(kind, beta, sweeps, (seed, k), runs // 4) for k in range(4)], pool)
                c = Counter()
                for p in parts:
                    c.update(p)
                return law_test(c, law)
            p = run(f"G19C/{kind}/{beta}", runs)
            note, ok = "", True
            if p <= P_LINE:
                p2 = run(f"G19C/{kind}/{beta}/repeat", 4 * runs)
                note, ok = f"; REPEAT p {p2:.3g}", p2 > P_REPEAT
            gate.line(f"C {kind} beta {beta}: level law after {sweeps} sweeps", ok, f"p {p:.3g}{note}")


if __name__ == "__main__":
    gate = Gate("G19", "Exact dynamics: schedules, first passage, rejection-free clock")
    with Pool(4) as pool:
        part_a(gate, pool)
        part_b(gate, pool)
        part_c(gate, pool)
    for l in gate.lines:
        if not l["passed"]:
            gate.finding("S1", f"{l['name']}: {l['detail'][:200]} (for the Fable thread to weigh)")
    gate.close()
