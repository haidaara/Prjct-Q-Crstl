"""G36. Kinetics: activation and zero temperature (gates/protocols/stage4.md)

Law: every flip costs -2, 0 or +2 (G11), so the slowest relaxation time grows as exp(2 beta) at low
temperature: the slope of ln(tau) against beta tends to 2 (Arrhenius; M6 record).
- A (exact). 29-tile cell: tau_slow from the exact table at beta = 4, 5, 6, 7, 8: the local slopes rise
  or fall monotonically to 2 and the last one is within 0.01 of 2.
- B. 76 and 199 tiles: tau of the odd quantity s_b from its autocorrelation, beta = 3, 3.5, 4, 4.5
  (rejection-free; runs of at least 200 tau, 16 chains): slope of ln tau against beta = 2, z line, with
  the prediction that the slope lies BELOW 2 by the amount seen on 29 tiles at the same betas (state
  that amount before the run).
- C. Zero temperature. Quench from beta 0 on 76 tiles, 2,000 runs each with compiled plain, compiled
  rejection-free and Python Metropolis at beta = infinity, and compiled plain at beta = 40: the
  distribution of final energies agrees among the four, and the time to the last move, in attempts,
  agrees between compiled plain at infinity and at 40 (Kolmogorov-Smirnov). The share of stuck runs is
  compared with M6's recorded shares (binomial).

THE AMOUNT, stated before the run (22 December 2026, exact, 29 tiles): tau_slow = 124.6201, 337.7610,
917.1441 and 2,492.0725 sweeps at beta 3, 3.5, 4 and 4.5; local slopes 1.9942, 1.9978, 1.9992; the
straight line through the four has slope 1.9972. So the prediction for B is 1.997.
NOT blind: M6's record has the decay time of s_b on 76 tiles as 103(5), 259(11) and 658(35) sweeps at beta 3,
3.5 and 4, that is a slope of 1.85 +- 0.07. A more precise run may well find a slope that is visibly
below 2 because beta 3 is not yet low for this cell. The local slopes are therefore printed too, and a
failed line B is for the gates thread to weigh.

Choices of the runner (22 December 2026, fixed before the run):
- A: the slow eigenvalue from the generator (I - P, symmetrised) with the equilibrium vector projected
  out, refined by the Rayleigh quotient; the residual is printed.
- B: s_b has mean zero by the half turn, so its autocovariance is taken without subtracting a mean, for
  the two shortest reciprocal vectors together, at 81 lags of tau_pilot / 20. tau = (t2 - t1) /
  ln(C(t1) / C(t2)) with t1 = tau_pilot / 2 and t2 = 3 tau_pilot / 2: the decay time of the slow mode, not
  the integrated time, which mixes in the fast modes with a weight that changes with beta. Pooled over the 16
  chains, error by the jackknife over chains. Each chain is 400 tau_pilot long (the pilot: eight chains,
  four times longer until they hold 100 tau). The first 10 tau are dropped.
- C: "move" is a move that lowers the energy, because free moves go on for ever on the lowest level. Cap 8 N
  sweeps as in M6; a run stops at energy 2, below which there is nothing. Final energies: each sampler
  against the other three together, a two-row chi-square (levels with an expected count below 5 joined to
  the next), because the pooled list is itself a sample. Stuck shares: Fisher's exact test of the 8,000
  runs together against M6's 48 of 400 (Metropolis).

Amendment (gates thread, 22 December 2026, 18:30 UTC, before any production; stage4.md): the slope
reaches 2 only where (Omega_1 / Omega_0) exp(-2 beta) is small. Judged line of B: the slope between beta
4 and 4.5 is 2, on each cell; on 76 tiles beta 5 is added and the slope between 4.5 and 5 is judged. The
line through all betas is a record. Prediction on record: the local slope rises towards 2 from below.

Amendment (gates thread, 23 December 2026, before the run; found by ChatGPT's review R3): in the pilot of
B, a first crossing at reading 11 to 16 fell at reading 3 to 4 in the next, four times longer round and
stopped the gate. Now a crossing at reading 4 or earlier keeps the length and halves the reading interval
(not below 1 sweep) until it falls later. The pilot sets lengths only; no pass line changes.

Amendment (gates thread, 23 December 2026, 11:40 UTC, before the run; stage4.md): B is a record, not a z line
against 2, because a barrier of 2 gives slope 2 only in the limit. Recorded: the local slopes between beta 4 and
4.5 on both cells and between 4.5 and 5 on 76 tiles, with 68%, 95% and 99.9% intervals (Student, Welch) and a
second lag window (tau_pilot to 2 tau_pilot). Prediction on record: below 2 and rising towards it. A 99.9%
interval wholly above 2 or wholly below 1.5 is a finding for the gates thread. An undefined logarithm: all
chains of the point are made four times longer, twice at most, and the line is UNJUDGED if that does not
help. C is unchanged; the comparison with M6's 48 of 400 stuck runs is a line of its own, and its repeat
renews our side only, so a confirmed rejection is a finding without a class.

  python gates/g36_kinetics.py
"""
import math
from multiprocessing import Pool

from stage4_tools import Sum, add_to_record, combine, rejected, run_jobs, start_state, verdict

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spl
from scipy.stats import fisher_exact, ks_2samp, t as student

import g18_exact_counts as G
from common import Gate
from scripts.m5.analysis import wls
from scripts.m6.common import ODD_M, hot_sweeps, torus
from src.energy.matching_rules import MatchingRuleEnergy
from src.sampler import errors
from src.sampler.fast import FastSampler
from src.sampler.fast.open import OpenSampler
from src.sampler.metropolis import MetropolisSampler

EXACT_BETAS, CHAINS, LAGS = (4.0, 5.0, 6.0, 7.0, 8.0), 16, 80
BETAS = {76: (3.0, 3.5, 4.0, 4.5, 5.0), 199: (3.0, 3.5, 4.0, 4.5)}
QUENCHES = ("compiled plain", "compiled rejection-free", "Python Metropolis", "compiled plain at beta 40")
RUNS, BLOCK = 2000, 50
JUDGED = ((76, 4.0, 4.5), (76, 4.5, 5.0), (199, 4.0, 4.5))
WINDOWS = {"tau/2 to 3 tau/2": (0.5, 1.5), "tau to 2 tau": (1.0, 2.0)}


def exact_tau(beta):
    """Slowest relaxation time of the 29-tile cell in sweeps, and the residual of its vector."""
    lst = G.listing("cell29")
    n, energy = lst.n_vertices, np.array(lst.energies, float)
    rows, cols, vals, out = [], [], [], np.zeros(len(lst))
    for i in range(len(lst)):
        for j, (k, d) in lst.targets(i).items():
            if j != i:
                out[i] += k * G.acceptance("metropolis", beta, d) / n
                rows.append(i), cols.append(j), vals.append(-k * math.exp(-beta * abs(d) / 2) / n)
    gen = sp.csr_matrix((vals, (rows, cols)), shape=(len(lst),) * 2) + sp.diags(out)
    s = np.exp(-beta * (energy - energy.min()) / 2)
    s /= np.linalg.norm(s)

    def apply(x):
        x = x.ravel() - s * (s @ x.ravel())
        y = x - gen @ x
        return y - s * (s @ y)

    _, v = spl.eigsh(spl.LinearOperator(gen.shape, matvec=apply, dtype=float), k=1, which="LA", tol=1e-13, ncv=40)
    v = v[:, 0] - s * (s @ v[:, 0])
    rate = float(v @ (gen @ v) / (v @ v))
    return {"tau": -1 / math.log1p(-rate) / n, "residual": float(np.linalg.norm(gen @ v - rate * v))}


def odd_chain(tiles, beta, seed, every, sweeps, discard):
    """Autocovariance of s_b (mean zero) at lags 0 .. LAGS readings, summed over two vectors."""
    s = OpenSampler(start_state(tiles, seed % 2 == 1), beta, seed=f"G36/{tiles}/{beta}/{seed}/{sweeps}")
    s.run(discard)
    columns, where = FastSampler(start_state(tiles), beta)._columns, torus(tiles)
    n = sweeps // every
    x = np.empty((n, 2))
    for k in range(n):
        s.run(every)
        mean = (s.coord @ columns).mean(axis=0)
        x[k] = [where.odd(mean, m) for m in ODD_M]
    return {"C": [float((x[:n - k] * x[k:]).sum() / (n - k)) for k in range(LAGS + 1)]}


def decay_time(c, every, t1, t2):
    return (t2 - t1) * every / math.log(c[t1] / c[t2]) if c[t1] > c[t2] > 0 else math.nan


def quench(kind, first):
    """BLOCK quenches: final energy, and the attempt of the last move that lowered the energy."""
    final, last = [], []
    for k in range(first, first + BLOCK):
        name = f"G36/quench/{kind}/{k}"
        s = FastSampler(start_state(76), 0.0, seed=name)
        s.run(hot_sweeps(76))
        cap = 8 * 76 * s.n
        if kind == "Python Metropolis":
            s = MetropolisSampler(s.to_state(), MatchingRuleEnergy.four_level(), math.inf, seed=name)
            done, energy = 0, s.energy
            for t in range(1, cap + 1):
                s.step()
                if s.energy < energy:
                    done, energy = t, s.energy
                    if energy == 2:
                        break
        else:
            if kind == "compiled rejection-free":
                s = OpenSampler(s.to_state(), math.inf, seed=name)
                clock = lambda: s.time
            else:
                s.set_beta(40.0 if kind.endswith("40") else math.inf)
                clock = lambda: s.attempts
            zero = done = clock()
            while s.energy > 2 and s.run_until(s.energy - 1, cap - (clock() - zero)):
                done = clock()
            done -= zero
            s.verify()
        final.append(s.energy)
        last.append(done)
    return {"final": final, "last": last}


def two_rows(a, b):
    """p of a chi-square test that two lists of final energies come from one distribution."""
    rows = [[(a == e).sum(), (b == e).sum()] for e in sorted(set(a) | set(b))]
    share = len(a) / (len(a) + len(b))
    while len(rows) > 1 and sum(rows[-1]) * min(share, 1 - share) < 5:
        last = rows.pop()
        rows[-1] = [x + y for x, y in zip(rows[-1], last)]
    chi2 = 0.0
    for x, y in rows:
        chi2 += (x - (x + y) * share) ** 2 / ((x + y) * share * (1 - share))
    return float(chi2), len(rows) - 1, errors.chi2_probability(float(chi2), len(rows) - 1)


def measure_tau(pool, points, pilot):
    """{window: {point: `Mean` of ln tau (jackknife over the chains; one value per chain is its pseudo-value)}},
    and the length of the chains in pilot times."""
    out, length, todo = {w: {} for w in WINDOWS}, {}, {p: 400 for p in points}
    while todo:
        jobs = [dict(tiles=n, beta=b, seed=s, every=max(1, round(pilot[(n, b)] / 20)), sweeps=int(m * pilot[(n, b)]), discard=int(10 * pilot[(n, b)]))
                for (n, b), m in todo.items() for s in range(CHAINS)]
        got = run_jobs(pool, "g36", odd_chain, jobs, cost=lambda j: j["tiles"] * j["sweeps"])
        again = {}
        for i, (p, m) in enumerate(todo.items()):
            c, every = np.array([r["C"] for r in got[i * CHAINS:(i + 1) * CHAINS]]), jobs[i * CHAINS]["every"]
            for w, (a, b) in WINDOWS.items():
                t1, t2 = round(a * pilot[p] / every), round(b * pilot[p] / every)
                full = np.log(decay_time(c.sum(axis=0), every, t1, t2))
                left = np.log([decay_time(c.sum(axis=0) - row, every, t1, t2) for row in c])
                pseudo = CHAINS * full - (CHAINS - 1) * left
                if np.isfinite(pseudo).all():
                    mean = combine(pseudo, name=f"{p}, {w}: ln tau")
                    out[w][p] = mean._replace(value=float(full))
                elif w == next(iter(WINDOWS)) and m < 6400:
                    again[p] = 4 * m
            length[p] = m
        todo = again
    return out, length


def local_slope(logs, tiles, a, b):
    return Sum([(1 / (b - a), logs[(tiles, b)]), (-1 / (b - a), logs[(tiles, a)])]) if (tiles, a) in logs and (tiles, b) in logs else None


def interval(s, share):
    half = float(student.ppf((1 + share) / 2, s.dof)) * s.error
    return s.value - half, s.value + half


if __name__ == "__main__":
    gate = Gate("G36", "Kinetics: activation and zero temperature")
    G.listing("cell29")
    with Pool(4) as pool:
        exact = run_jobs(pool, "g36_exact", exact_tau, [dict(beta=b) for b in EXACT_BETAS])
        tau = [float(r["tau"]) for r in exact]
        local = [math.log(b / a) for a, b in zip(tau, tau[1:])]
        up = all(a <= b for a, b in zip(local, local[1:])) or all(a >= b for a, b in zip(local, local[1:]))
        gate.line("A 29 tiles, exact: local slopes go monotonically to 2", up and abs(local[-1] - 2) < 0.01,
                  "tau_slow " + ", ".join(f"{t:.6g}" for t in tau) + " sweeps; slopes " + ", ".join(f"{x:.6f}" for x in local)
                  + f"; largest residual {max(float(r['residual']) for r in exact):.1g}")
        points, pilot = [(n, b) for n in BETAS for b in BETAS[n]], {}
        todo = {p: (4000, 4) for p in points}                    # point: (sweeps, reading interval)
        while todo:
            now = list(todo)
            jobs = [dict(tiles=p[0], beta=p[1], seed=500 + s, every=todo[p][1], sweeps=todo[p][0], discard=todo[p][0] // 10)
                    for p in now for s in range(8)]
            got = run_jobs(pool, "g36_pilot", odd_chain, jobs)
            for i, p in enumerate(now):
                sweeps, every = todo[p]
                c = np.sum([r["C"] for r in got[8 * i:8 * i + 8]], axis=0)
                below = [k for k in range(1, LAGS + 1) if c[k] < c[1] * math.exp(-1)]
                if below and below[0] <= 4:
                    if every == 1:
                        raise AssertionError(f"The pilot reads too coarsely at {p}, also at every sweep.")
                    todo[p] = (sweeps, every // 2)
                elif below and below[0] * every * 100 <= sweeps:
                    pilot[p] = float(below[0] * every)
                    del todo[p]
                else:
                    todo[p] = (4 * sweeps, 4 * sweeps // 1000)
        print("  pilot decay times, sweeps:", pilot, flush=True)
        logs, length = measure_tau(pool, points, pilot)
        main, second = WINDOWS
        for n in BETAS:
            print(f"B {n} tiles (record): tau of the odd quantity, sweeps: " + "; ".join(
                f"beta {b}: " + ", ".join(f"{math.exp(logs[w][(n, b)].value):.1f}({math.exp(logs[w][(n, b)].value) * logs[w][(n, b)].error:.1f})" if (n, b) in logs[w] else "undefined"
                                          for w in WINDOWS) + f" on chains of {length[(n, b)]} pilot times" for b in BETAS[n]), flush=True)
            known = [b for b in BETAS[n] if (n, b) in logs[main]]
            if len(known) > 2:
                par, err, chi2, dof, _ = wls(known, [logs[main][(n, b)].value for b in known], [logs[main][(n, b)].error for b in known])
                print(f"    line through all betas {par[1]:.4f}({err[1]:.4f}), chi2 {chi2:.1f} on {dof}; 1.997 on 29 tiles", flush=True)
        slopes = {}
        for n, a, b in [(n, a, b) for n in BETAS for a, b in zip(BETAS[n], BETAS[n][1:])]:
            s, other = local_slope(logs[main], n, a, b), local_slope(logs[second], n, a, b)
            name = f"B {n} tiles, local slope of ln tau between beta {a} and {b}"
            if s is None:
                if (n, a, b) in JUDGED:
                    gate.unjudged(name, "undefined logarithm", f"chains of {length[(n, a)]} and {length[(n, b)]} pilot times")
                continue
            low, high = interval(s, 0.999)
            detail = (f"{s.value:.4f} +- {s.error:.4f} on {s.dof:.0f} degrees of freedom; 68% {interval(s, .6827)[0]:.3f} to {interval(s, .6827)[1]:.3f}, "
                      f"95% {interval(s, .95)[0]:.3f} to {interval(s, .95)[1]:.3f}, 99.9% {low:.3f} to {high:.3f}; window {second}: "
                      + (f"{other.value:.4f} +- {other.error:.4f}" if other else "undefined"))
            slopes[f"{n}: {a} to {b}"] = [s.value, s.error, s.dof, low, high] + ([other.value, other.error] if other else [])
            print(f"{name} ({'record' if (n, a, b) in JUDGED else 'record, warmer'}): {detail}", flush=True)
            if (n, a, b) in JUDGED and (low > 2 or high < 1.5):
                gate.finding("S3", f"G36 {name}: {detail} (a physics statement for the gates thread)")

        def quenches(first, count):
            jobs = [dict(kind=k, first=f) for k in QUENCHES for f in range(first, first + count, BLOCK)]
            got = run_jobs(pool, "g36_quench", quench, jobs, cost=lambda j: j["kind"] == "Python Metropolis")
            return {k: {key: np.concatenate([r[key] for j, r in zip(jobs, got) if j["kind"] == k]) for key in ("final", "last")}
                    for k in QUENCHES}

        def compare(data):
            out = {}
            for k in QUENCHES:
                rest = np.concatenate([data[o]["final"] for o in QUENCHES if o != k])
                out[k] = two_rows(data[k]["final"], rest)
            ks = ks_2samp(data["compiled plain"]["last"], data["compiled plain at beta 40"]["last"])
            return out, float(ks.pvalue)

        def stuck_share(data):
            stuck, runs = int(sum((d["final"] > 2).sum() for d in data.values())), sum(len(d["final"]) for d in data.values())
            p = float(fisher_exact([[stuck, runs - stuck], [48, 352]])[1])
            return p, f"{stuck} of {runs} = {stuck / runs:.4f} against 0.12, p {p:.3g}", ""

        def lines(data):
            """{line: (p, text, "")}"""
            finals, ks = compare(data)
            return ({f"C final energies, {k} against the other three": (p, f"chi2 {chi2:.1f} on {dof}, p {p:.3g}; stuck {(data[k]['final'] > 2).mean():.4f}", "")
                     for k, (chi2, dof, p) in finals.items()}
                    | {"C time to the last lowering move, infinity against beta 40": (ks, f"Kolmogorov-Smirnov p {ks:.3g}", ""),
                       "C stuck share against M6's 48 of 400": stuck_share(data)})

        data = quenches(0, RUNS)
        first = lines(data)
        again = lines(quenches(100_000, 4 * RUNS)) if any(rejected(p) for p, _, _ in first.values()) else {}
    for name, (p, detail, why) in first.items():
        if verdict(gate, name, p, detail, why, again.get(name)) is False and "M6" in name:
            gate.finding("for the gates thread", f"G36 {name}: the two shares differ; {again[name][1]}")
    others = {k: float(ks_2samp(data["compiled plain"]["last"], data[k]["last"]).pvalue) for k in QUENCHES[1:3]}
    print("  record: the same against compiled plain: " + ", ".join(f"{k} p {p:.3g}" for k, p in others.items()), flush=True)
    gate.close()
    add_to_record("G36", exact=dict(zip(map(str, EXACT_BETAS), tau)), pilot={f"{n}/{b}": v for (n, b), v in pilot.items()},
                  log_tau={w: {f"{n}/{b}": m[:5] for (n, b), m in v.items()} for w, v in logs.items()}, slopes=slopes, ks_record=others)
