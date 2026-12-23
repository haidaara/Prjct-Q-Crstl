"""G35. Seven samplers, one answer (gates/protocols/stage4.md)

199 tiles at beta 1, 2, 3: compiled plain, compiled general with one zone, `OpenSampler` plain and
rejection-free (periodic cell, no obstacle), Python Metropolis, Python rejection-free, and the heat-bath
variant. 521 tiles: the four compiled ones. 16 chains each (Python: 8, shorter).
- A. For E / N, the specific heat, W2, F and the mean of s_b: chi-square of the samplers' values about
  their weighted mean, one line per quantity, cell and beta.
- B. Dynamics where they must agree: tau_E in attempts of compiled plain, compiled general and Python
  Metropolis agree (z lines); rejection-free time in the same clock agrees.

Choices of the runner (22 December 2026, fixed before the run):
- The protocol looks for the heat bath in `variants.py`; it is not there. It is the rule "heat_bath" of
  the compiled general kernel (`run_general`), and that is what runs. `variants.py` holds the old
  engine's pick among the flippable places with its textbook corrections; its "hastings" form also draws
  from exp(-beta E) and is added as an eighth sampler on 199 tiles.
- Lengths: compiled 16 chains of the M5 length (10,000 readings); Python 8 chains of 4,000 readings at
  the same interval, so their errors are about 2.2 times larger ("hastings", which tries its moves on
  the Python state and is seven times slower: 1,500 readings, 3.7 times larger). Half of the chains start from the
  ideal tiling, half from a random one (made by the compiled sampler, handed over as a state).
- "hastings" is read every 3 N / 10 proposals per sweep of interval (about three in ten vertices are
  flippable); its time has no meaning here and it is left out of B, as is the heat bath.
- W2, F and s_b are computed from the vertex labels by one piece of code for all samplers, F by the
  sampler's own count. The error of a sampler's value: the larger of the chains' scatter and their own.
- B: tau_E = `errors.tau_int` of each chain times the interval, combined over chains; every pair of the
  plain-clock samplers against compiled plain: z lines (Python Metropolis and both rejection-free forms
  on their attempt clocks, general and open plain).

Amendment (gates thread, 23 December 2026, 11:40 UTC, before the run; stage4.md): a quantity is judged only
where its rule of use holds: means on chains of 800 slow times, the specific heat on 4,000 energy times;
otherwise the chains are lengthened or the line is UNJUDGED. The Hastings form gets its own pilot. Trust
counts are kept. A: p from resampled chains, chi-square p beside it. B: Welch's law; the integrated times are
compared at the same reading interval and duration.
Runner, same time, before the run: every sampler, Python too, now has `readings` (10,000 or 4,800 energy
times); the slowest time of M5's pilot holds for all rules but two: the heat bath accepts at least half as
often (time taken twice as long), the Hastings form is measured (four chains of 2,000 readings) and runs
1,000 slow and 4,800 energy times.
Record only (gates thread, 23 December 2026, 16:05 UTC, before the run): M5's slowest time covers even quantities. The
lines of the odd s_b print its own measured time and the length of a chain in those times.

  python gates/g35_seven_samplers.py
"""
import math
from multiprocessing import Pool

from stage4_tools import (Sum, add_to_record, combine, fit_test, fit_text, heat_of, m5_times, mean_of, readings, rejected,
                          run_jobs, start_state, verdict, why_of)

import numpy as np

from common import Gate
from scripts.m6.common import torus
from src.energy.matching_rules import MatchingRuleEnergy
from src.sampler import errors
from src.sampler.fast import FastSampler
from src.sampler.fast.open import OpenSampler
from src.sampler.metropolis import MetropolisSampler
from src.sampler.rejection_free import RejectionFreeSampler
from src.sampler.variants import FlippablePickSampler

COMPILED = ("plain", "general", "open plain", "open rejection-free")
PYTHON = ("Python Metropolis", "Python rejection-free", "Python hastings")
KINDS = {199: COMPILED + ("heat bath",) + PYTHON, 521: COMPILED}
CLOCK = ("general", "open plain", "open rejection-free", "Python Metropolis", "Python rejection-free")
BETAS, HASTINGS = (1.0, 2.0, 3.0), "Python hastings"
QUANTITIES = ("E/N", "c", "W2", "F", "s_b")


def make(kind, tiles, beta, seed, random_start, hot, part=""):
    """(advance by so many sweeps, energy, vertex labels, F) of a sampler."""
    four, name = MatchingRuleEnergy.four_level(), f"G35/{part}{kind}/{tiles}/{beta}/{seed}"
    start = start_state(tiles)
    if random_start:
        s = FastSampler(start, 0.0, seed=name + "/start")
        s.run(hot)
        start = s.to_state()
    if kind in ("plain", "general", "heat bath"):
        s = FastSampler(start, beta, seed=name)
        zone = np.zeros(s.n, dtype=np.int32)
        run = {"plain": s.run, "general": lambda k: s.run_general(k * s.n, betas=[beta], zone=zone),
               "heat bath": lambda k: s.run_general(k * s.n, rule="heat_bath")}[kind]
        return s, run, lambda: s.coord, s.flippable
    if kind.startswith("open"):
        s = OpenSampler(start, beta, seed=name)
        run = s.run if kind == "open rejection-free" else (lambda k: s.run_plain(k * s.n))
        return s, run, lambda: s.coord, lambda: int(s._count.sum())
    state = start.copy()
    n = len(state.slot_vert)
    if kind == "Python Metropolis":
        s = MetropolisSampler(state, four, beta, seed=name)
        run = s.run
    elif kind == "Python rejection-free":
        s = RejectionFreeSampler(state, four, beta, seed=name)
        run = lambda k: s.advance(k * n)
    else:
        s = FlippablePickSampler(state, four, beta, seed=name, correction="hastings")

        def run(k):
            for _ in range(k * 3 * n // 10):
                s.step()
    return s, run, lambda: np.array(list(state.slot_vert)), state.count_flippable


def chain(kind, tiles, beta, seed, samples, part=""):
    _, every, discard, hot = m5_times(tiles, beta)
    s, run, labels, flippable = make(kind, tiles, beta, seed, seed % 2 == 1, hot, part)
    columns, where = FastSampler(start_state(tiles), beta)._columns, torus(tiles)
    run(discard)
    out = np.empty((samples, 4))
    for k in range(len(out)):
        run(every)
        h = labels() @ columns
        x = h.mean(axis=0)
        h = h - x
        out[k] = s.energy, (h * h).sum() / len(h), flippable(), where.odd(x, (1, 0))
    return {"x": out, "every": every}


def tau_of(runs, count, name):
    """`Mean` of the integrated time of the energy in sweeps, from the first ``count`` readings of each chain."""
    taus, every = [errors.tau_int(r["x"][:count, 0].tolist()) for r in runs], int(runs[0]["every"])
    return combine([every * t["tau_int"] for t in taus], [every * t["tau_error"] for t in taus], f"{name}: tau_E", sum(bool(t["ok"]) for t in taus))


def values(runs, tiles, beta, name, slow):
    """{quantity: `Mean`} of one sampler; ``slow``: its slowest time in readings."""
    out = {q: mean_of([r["x"][:, column] for r in runs], f"{name}: {q}", slow) for q, column in (("E/N", 0), ("W2", 1), ("F", 2), ("s_b", 3))}
    out["E/N"] = out["E/N"].times(1 / tiles)
    odd = float(np.mean([errors.tau_int(r["x"][:, 3].tolist())["tau_int"] for r in runs]))
    out["s_b time"] = (odd * int(runs[0]["every"]), len(runs[0]["x"]) / odd)                 # sweeps, chain length in it
    out["c"] = heat_of([r["x"][:, 0] for r in runs], beta, tiles, f"{name}: specific heat", slow)
    return out


def agreement(table, quantity):
    """(p, text, reason not to judge) of the samplers' values about their weighted mean."""
    groups = [row[quantity] for row in table.values()]
    f = fit_test([[1.0]] * len(groups), groups, f"G35 {quantity}")
    trust = ", ".join(f"{k} {m.trusted}/{m.chains}" for k, m in ((k, row[quantity]) for k, row in table.items()) if m.trusted < 0.75 * m.chains)
    own = ("; own time of s_b in sweeps and chain length in it: " + ", ".join(f"{k} {row['s_b time'][0]:.1f}, {row['s_b time'][1]:.0f}" for k, row in table.items())
           if quantity == "s_b" else "")
    return f["p"], (f"mean {f['parameters'][0].value:.5f}, {fit_text(f)}; "
                    + (f"few trusted chains: {trust}" if trust else "at least three in four chains trusted in every sampler") + own), why_of(groups)


def time_line(table, k):
    a, b = table[k]["tau_E"], table[k]["tau_E of plain"]
    s = Sum([(1, a), (-1, b)])
    return s.p, f"tau_E {a.value:.3f} +- {a.error:.3f} against {b.value:.3f} +- {b.error:.3f} sweeps, {s}", ""


if __name__ == "__main__":
    gate = Gate("G35", "Seven samplers, one answer")
    points = [(n, b) for n in KINDS for b in BETAS]
    with Pool(4) as pool:
        lengths = {(k, n, b): (readings(n, b), m5_times(n, b)[0] / m5_times(n, b)[1] * (2 if k == "heat bath" else 1)) for n, b in points for k in KINDS[n]}
        jobs = [dict(kind=HASTINGS, tiles=199, beta=b, seed=s, samples=2000, part="pilot/") for b in BETAS for s in range(4)]
        got = run_jobs(pool, "g35_pilot", chain, jobs)
        for i, b in enumerate(BETAS):
            taus = [np.mean([errors.tau_int(r["x"][:, c].tolist())["tau_int"] for r in got[4 * i:4 * i + 4]]) for c in range(4)]
            lengths[(HASTINGS, 199, b)] = math.ceil(max(1000 * max(taus), 4800 * taus[0])), float(max(taus))
        print("  readings and slowest time in readings:", {f"{k}/{n}/{b}": (m, round(t, 2)) for (k, n, b), (m, t) in lengths.items()}, flush=True)

        def measure(points, first, scale):
            jobs = [dict(kind=k, tiles=n, beta=b, seed=s, samples=lengths[(k, n, b)][0]) for n, b in points for k in KINDS[n]
                    for s in range(first, first + scale * (8 if k in PYTHON else 16))]
            got = run_jobs(pool, "g35", chain, jobs, cost=lambda j: (j["kind"] in PYTHON) * 1e6 + (j["kind"] == HASTINGS) * 1e6 + j["tiles"])
            out = {}
            for n, b in points:
                runs = {k: [r for j, r in zip(jobs, got) if (j["kind"], j["tiles"], j["beta"]) == (k, n, b)] for k in KINDS[n]}
                out[(n, b)] = {k: values(r, n, b, f"{k}, {n} tiles, beta {b}", lengths[(k, n, b)][1]) for k, r in runs.items()}
                for k in CLOCK:
                    if k in runs:
                        count = len(runs[k][0]["x"])
                        out[(n, b)][k] |= {"tau_E": tau_of(runs[k], count, f"{k}, {n} tiles, beta {b}"),
                                           "tau_E of plain": tau_of(runs["plain"], count, f"plain, {n} tiles, beta {b}, {count} readings")}
            return out

        def lines(point, table):
            """{line: (p, text, reason not to judge)}"""
            name = f"{point[0]} tiles, beta {point[1]}"
            return ({f"A {name}: {q}": agreement(table, q) for q in QUANTITIES}
                    | {f"B {name}: energy correlation time, {k}": time_line(table, k) for k in CLOCK if k in table})

        tables = measure(points, 0, 1)
        judged = {p: lines(p, tables[p]) for p in points}
        bad = [p for p in points if any(rejected(q, why) for q, _, why in judged[p].values())]
        more = measure(bad, 1000, 4) if bad else {}
    for point in points:
        again = lines(point, more[point]) if point in more else {}
        for name, (p, detail, why) in judged[point].items():
            verdict(gate, name, p, detail, why, again.get(name))
    gate.close()

    def plain(tables):
        return {f"{n}/{b}": {k: {q: m[:5] for q, m in row.items()} for k, row in t.items()} for (n, b), t in tables.items()}

    add_to_record("G35", tables=plain(tables), repeats=plain(more), lengths={"/".join(map(str, k)): v for k, v in lengths.items()})
