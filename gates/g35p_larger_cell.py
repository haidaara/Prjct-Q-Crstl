"""G35P. The samplers on 1,364 tiles (gates/protocols/plan-gaps.md)

1,364 tiles, beta 1 and 3, energy, specific heat and width of four samplers: the compiled Metropolis ("plain"), heat bath and rejection-free (`OpenSampler`)
with 16 chains each, by the rules of G35 (its ``chain``: M5's reading interval, sweeps to drop and starts, half of the chains from a random tiling, 10,000 readings or
4,800 energy times), and the Python sampler with two hours of processor time per temperature. Choices of the runner before the run:
- Python: the form that covers more sweeps in two hours, Metropolis at beta 1 and rejection-free at beta 3 (M4, part 10). The two hours are four
  chains of 30 minutes, so that G35's error rules hold (the larger of the chains' own errors and their scatter; the tool refuses a single chain). Each starts from
  a state in equilibrium at its own temperature, made by the compiled sampler (random start, M5's sweeps to drop) and handed over as a state, so none of the
  two hours is spent on settling. It stops by its own processor clock, so its number of readings differs from machine to machine; it is in the record.
- Lines: every pair of the four, three quantities, two temperatures: 36 lines, z with Welch's law (`stage4_tools.Sum`), p > 0.001; one repeat at a missed
  temperature with new seeds and four times the chains, p > 0.01.
- A pair whose difference has three errors above 2% of the value is marked weak and counted; a weak line can fail but its pass says little.
- A quantity whose chains are too short by G35's rules of use (800 slow times, 4,000 energy times for the specific heat) is unjudged, Python's too.
- Added at 20:42 UTC on 25 December, before the run, after the audit of G35 (gates/protocols/plan-gaps.md, G35y): a line is unjudged also where fewer than three in four
  chains of one of its two samplers are trusted by the tool. G35 had printed that and judged the line all the same.

Run:  python gates/g35p_larger_cell.py [WORKERS]
"""
import sys
import time
from multiprocessing import Pool

import numpy as np

import g35_seven_samplers as g
from common import Gate
from scripts.m5.common import start_state
from src.energy.matching_rules import MatchingRuleEnergy
from src.sampler.fast import FastSampler
from src.sampler.metropolis import MetropolisSampler
from src.sampler.rejection_free import RejectionFreeSampler
from stage4_tools import Sum, add_to_record, heat_of, m5_times, mean_of, readings, rejected, run_jobs, verdict

TILES, BETAS, KINDS, HOURS, PARTS = 1364, (1.0, 3.0), ("plain", "heat bath", "open rejection-free"), 2.0, 4
QUANTITIES = ("E/N", "c", "W2")


def python_chain(beta, seed, hours):
    """Readings of energy and width of one Python chain that stops after ``hours`` of its own processor time."""
    _, every, discard, hot = m5_times(TILES, beta)
    name = f"G35P/python/{beta}/{seed}"
    s = FastSampler(start_state(TILES), 0.0, seed=name + "/start")
    s.run(hot)
    s.set_beta(beta)
    s.run(discard)
    state, four = s.to_state(), MatchingRuleEnergy.four_level()
    n, columns = len(state.slot_vert), s._columns
    p = (MetropolisSampler if beta < 2 else RejectionFreeSampler)(state, four, beta, seed=name)
    out, t0 = [], time.process_time()
    while time.process_time() - t0 < 3600 * hours:
        p.run(every) if beta < 2 else p.advance(every * n)
        h = np.array(list(state.slot_vert)) @ columns
        h = h - h.mean(axis=0)
        out.append((p.energy, (h * h).sum() / len(h)))
    return {"x": np.array(out), "every": every}


def work(**job):
    return python_chain(job["beta"], job["seed"], job["hours"]) if job["kind"] == "python" else g.chain(**{k: v for k, v in job.items() if k != "hours"})


def values(kind, beta, runs, slow):
    m = min(len(r["x"]) for r in runs)                   # the Python chains stop by the clock: cut to the shortest
    name, xs = f"{kind}, beta {beta}", [r["x"][:m] for r in runs]
    return {"E/N": mean_of([x[:, 0] for x in xs], f"{name}: E", slow).times(1 / TILES), "W2": mean_of([x[:, 1] for x in xs], f"{name}: W2", slow),
            "c": heat_of([x[:, 0] for x in xs], beta, TILES, f"{name}: c", slow), "held": m / slow}


def measure(workers, betas, first, scale):
    jobs = [dict(kind="python", tiles=TILES, beta=b, seed=first + k, samples=0, hours=HOURS / PARTS) for b in betas for k in range(PARTS * scale)]
    jobs += [dict(kind=k, tiles=TILES, beta=b, seed=first + s, samples=readings(TILES, b), part="P/", hours=0) for b in betas for k in KINDS for s in range(16 * scale)]
    with Pool(workers) as pool:
        got = run_jobs(pool, "g35p", work, jobs, cost=lambda j: j["hours"] * 1e6 + j["beta"])
    tables = {}
    for b in betas:
        slow = m5_times(TILES, b)[0] / m5_times(TILES, b)[1]
        tables[b] = {k: values(k, b, [r for j, r in zip(jobs, got) if (j["kind"], j["beta"]) == (k, b)], slow * (2 if k == "heat bath" else 1)) for k in (*KINDS, "python")}
        print(f"  beta {b}: each Python chain holds {tables[b]['python']['held']:.0f} slow times ({'Metropolis' if b < 2 else 'rejection-free'})", flush=True)
        for q in QUANTITIES:
            print(f"    {q}: " + "; ".join(f"{k} {m[q].value:.6f}({m[q].error:.6f})" for k, m in tables[b].items()), flush=True)
    return tables


def lines(b, table):
    """{name: (p, text, reason not to judge, weak)}"""
    out, kinds = {}, (*KINDS, "python")
    for q in QUANTITIES:
        for i, a in enumerate(kinds):
            for c in kinds[i + 1:]:
                d, value = Sum([(1, table[a][q]), (-1, table[c][q])]), abs(table[a][q].value)
                weak = 3 * d.error > 0.02 * value
                few = ", ".join(f"few trusted chains: {k} {table[k][q].trusted}/{table[k][q].chains}" for k in (a, c) if table[k][q].trusted < 0.75 * table[k][q].chains)
                out[f"beta {b}, {q}: {a} against {c}"] = (d.p, f"{table[a][q].value:.6f} and {table[c][q].value:.6f}, {d}; three errors are {300 * d.error / value:.2f}% of the value"
                                                          + (" (weak)" if weak else ""), ", ".join(x for x in (d.why, few) if x), weak)
    return out


if __name__ == "__main__":
    gate = Gate("G35P", "The samplers on 1,364 tiles at beta 1 and 3")
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 2
    tables = measure(workers, BETAS, 0, 1)
    judged = {b: lines(b, tables[b]) for b in BETAS}
    bad = [b for b in BETAS if any(rejected(p, why) for p, _, why, _ in judged[b].values())]
    again = {b: lines(b, t) for b, t in (measure(workers, bad, 1000, 4) if bad else {}).items()}
    for b in BETAS:
        for name, (p, text, why, _) in judged[b].items():
            verdict(gate, name, p, text, why, again[b][name][:3] if b in again else None)
    weak = sum(w for b in BETAS for *_, w in judged[b].values())
    print(f"  weak lines: {weak} of {sum(map(len, judged.values()))}")
    gate.close()
    add_to_record("G35P", weak=weak, held={str(b): t["python"]["held"] for b, t in tables.items()}, tables={str(b): {k: {q: m[q][:5] for q in QUANTITIES} for k, m in t.items()} for b, t in tables.items()})
