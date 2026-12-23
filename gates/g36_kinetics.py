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

  python gates/g36_kinetics.py
"""
import math
from multiprocessing import Pool

from stage4_tools import Z_LINE, Z_REPEAT, add_to_record, run_jobs, start_state

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spl
from scipy.stats import fisher_exact, ks_2samp

import g18_exact_counts as G
from common import P_LINE, P_REPEAT, Gate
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
    return (t2 - t1) * every / math.log(c[t1] / c[t2]) if c[t1] > c[t2] > 0 else math.inf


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


def measure_tau(pool, points, pilot, first, chains):
    jobs = [dict(tiles=n, beta=b, seed=s, every=max(1, round(pilot[(n, b)] / 20)),
                 sweeps=int(400 * pilot[(n, b)]), discard=int(10 * pilot[(n, b)]))
            for n, b in points for s in range(first, first + chains)]
    got = run_jobs(pool, "g36", odd_chain, jobs, cost=lambda j: j["tiles"] * j["sweeps"])
    out = {}
    for i, p in enumerate(points):
        c, every = np.array([r["C"] for r in got[i * chains:(i + 1) * chains]]), jobs[i * chains]["every"]
        t1, t2 = round(pilot[p] / 2 / every), round(1.5 * pilot[p] / every)
        logs = [math.log(decay_time((c.sum(axis=0) - row), every, t1, t2)) for row in c]
        full = math.log(decay_time(c.sum(axis=0), every, t1, t2))
        out[p] = [full, math.sqrt((chains - 1) / chains * sum((x - np.mean(logs)) ** 2 for x in logs))]
    return out


def slope_of(logs, tiles):
    """Local slopes, the judged one (the last), and the line through all betas (record)."""
    betas = [b for n, b in sorted(logs) if n == tiles]
    local = [((logs[(tiles, b)][0] - logs[(tiles, a)][0]) / (b - a), math.hypot(logs[(tiles, a)][1], logs[(tiles, b)][1]) / (b - a))
             for a, b in zip(betas, betas[1:])]
    out = {"slope": local[-1][0], "error": local[-1][1], "between": betas[-2:], "local": local, "z": (local[-1][0] - 2) / local[-1][1]}
    if len(betas) > 2:
        par, err, _, _, p = wls(betas, [logs[(tiles, b)][0] for b in betas], [logs[(tiles, b)][1] for b in betas])
        out["all_betas"] = [float(par[1]), float(err[1]), p]
    return out


def text(r):
    text = f"slope between beta {r['between'][0]} and {r['between'][1]}: {r['slope']:.4f} +- {r['error']:.4f}, z {r['z']:.2f}"
    if "all_betas" in r:
        a, e, p = r["all_betas"]
        text += ("; local slopes " + ", ".join(f"{x:.3f}({y:.3f})" for x, y in r["local"])
                 + f"; line through all betas (record) {a:.4f}({e:.4f}), p {p:.3g}, 1.997 on 29 tiles")
    return text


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
        logs = measure_tau(pool, points, pilot, 0, CHAINS)
        fits = {n: slope_of(logs, n) for n in BETAS}
        more = {}
        for n in BETAS:
            r, ok = fits[n], abs(fits[n]["z"]) < Z_LINE
            detail = text(r) + "; tau " + ", ".join(f"{math.exp(logs[(n, b)][0]):.1f}({math.exp(logs[(n, b)][0]) * logs[(n, b)][1]:.1f})" for b in BETAS[n])
            if not ok:
                more[n] = slope_of(measure_tau(pool, [(n, b) for b in BETAS[n][-2:]], pilot, 1000, 4 * CHAINS), n)
                ok, detail = abs(more[n]["z"]) < Z_REPEAT, detail + "; repeat: " + text(more[n])
            gate.line(f"B {n} tiles: ln tau of the odd quantity rises with slope 2", ok, detail)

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

        data = quenches(0, RUNS)
        finals, ks = compare(data)
        if ks <= P_LINE or min(v[2] for v in finals.values()) <= P_LINE:
            finals2, ks2 = compare(quenches(100_000, 4 * RUNS))
    for k in QUENCHES:
        chi2, dof, p = finals[k]
        ok, detail = p > P_LINE, f"chi2 {chi2:.1f} on {dof}, p {p:.3g}; stuck {(data[k]['final'] > 2).mean():.4f}"
        if not ok:
            ok, detail = finals2[k][2] > P_REPEAT, detail + f"; repeat p {finals2[k][2]:.3g}"
        gate.line(f"C final energies, {k} against the other three", ok, detail)
    gate.line("C time to the last lowering move, infinity against beta 40", ks > P_LINE or ks2 > P_REPEAT,
              f"Kolmogorov-Smirnov p {ks:.3g}" + (f"; repeat p {ks2:.3g}" if ks <= P_LINE else ""))
    others = {k: float(ks_2samp(data["compiled plain"]["last"], data[k]["last"]).pvalue) for k in QUENCHES[1:3]}
    print("  record: the same against compiled plain: " + ", ".join(f"{k} p {p:.3g}" for k, p in others.items()), flush=True)
    stuck = int(sum((d["final"] > 2).sum() for d in data.values()))
    p = float(fisher_exact([[stuck, 4 * RUNS - stuck], [48, 352]])[1])
    gate.line("C stuck share against M6's 48 of 400", p > P_LINE, f"{stuck} of {4 * RUNS} = {stuck / 4 / RUNS:.4f}, p {p:.3g}")
    gate.close()
    add_to_record("G36", exact=dict(zip(map(str, EXACT_BETAS), tau)), pilot={f"{n}/{b}": v for (n, b), v in pilot.items()},
                  log_tau={f"{n}/{b}": v for (n, b), v in logs.items()}, slopes=fits, repeats=more, ks_record=others)
