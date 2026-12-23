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

  python gates/g35_seven_samplers.py
"""
from multiprocessing import Pool

from stage4_tools import Z_LINE, Z_REPEAT, add_to_record, combine, m5_times, mean_of, run_jobs, start_state, z_of

import numpy as np

from common import P_LINE, P_REPEAT, Gate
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
BETAS, SAMPLES, SAMPLES_PY, SAMPLES_HASTINGS = (1.0, 2.0, 3.0), 10_000, 4_000, 1_500
QUANTITIES = ("E/N", "c", "W2", "F", "s_b")


def make(kind, tiles, beta, seed, random_start, hot):
    """(advance by so many sweeps, energy, vertex labels, F) of a sampler."""
    four, name = MatchingRuleEnergy.four_level(), f"G35/{kind}/{tiles}/{beta}/{seed}"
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


def chain(kind, tiles, beta, seed):
    _, every, discard, hot = m5_times(tiles, beta)
    s, run, labels, flippable = make(kind, tiles, beta, seed, seed % 2 == 1, hot)
    columns, where = FastSampler(start_state(tiles), beta)._columns, torus(tiles)
    run(discard)
    out = np.empty((SAMPLES_HASTINGS if kind == "Python hastings" else SAMPLES_PY if kind in PYTHON else SAMPLES, 4))
    for k in range(len(out)):
        run(every)
        h = labels() @ columns
        x = h.mean(axis=0)
        h = h - x
        out[k] = s.energy, (h * h).sum() / len(h), flippable(), where.odd(x, (1, 0))
    return {"x": out, "every": every}


def values(runs, tiles, beta):
    """{quantity: (mean, error)} and tau_E in sweeps of one sampler."""
    out = {}
    for name, column, scale in (("E/N", 0, tiles), ("W2", 1, 1), ("F", 2, 1), ("s_b", 3, 1)):
        mean, error, _ = mean_of([r["x"][:, column] for r in runs], f"{tiles} tiles, beta {beta}: {name}")
        out[name] = [mean / scale, error / scale]
    heat = [errors.specific_heat(r["x"][:, 0].tolist(), beta, tiles) for r in runs]
    out["c"] = list(combine([v for v, _ in heat], [e for _, e in heat], f"{tiles} tiles, beta {beta}: specific heat"))
    taus = [errors.tau_int(r["x"][:, 0].tolist()) for r in runs]
    every = int(runs[0]["every"])
    out["tau_E"] = [every * v for v in combine([t["tau_int"] for t in taus], [t["tau_error"] for t in taus], f"{tiles} tiles, beta {beta}: tau_E")]
    return out


def agreement(table, quantity):
    """(chi2, degrees of freedom, p, weighted mean) of the samplers' values."""
    v = np.array([row[quantity] for row in table.values()])
    w = 1 / v[:, 1] ** 2
    mean = (w * v[:, 0]).sum() / w.sum()
    chi2 = float((w * (v[:, 0] - mean) ** 2).sum())
    return chi2, len(v) - 1, errors.chi2_probability(chi2, len(v) - 1), float(mean)


if __name__ == "__main__":
    gate = Gate("G35", "Seven samplers, one answer")

    def measure(pool, points, first, scale):
        jobs = [dict(kind=k, tiles=n, beta=b, seed=s) for n, b in points for k in KINDS[n]
                for s in range(first, first + scale * (8 if k in PYTHON else 16))]
        got = run_jobs(pool, "g35", chain, jobs, cost=lambda j: (j["kind"] in PYTHON) * 1e6 + j["tiles"])
        return {(n, b): {k: values([r for j, r in zip(jobs, got) if (j["kind"], j["tiles"], j["beta"]) == (k, n, b)], n, b)
                         for k in KINDS[n]} for n, b in points}

    points = [(n, b) for n in KINDS for b in BETAS]
    with Pool(4) as pool:
        tables = measure(pool, points, 0, 1)
        bad = [p for p in points if any(agreement(tables[p], q)[2] <= P_LINE for q in QUANTITIES)
               or any(abs(z_of(*tables[p][k]["tau_E"], *tables[p]["plain"]["tau_E"])) >= Z_LINE
                      for k in CLOCK if k in tables[p])]
        more = measure(pool, bad, 1000, 4) if bad else {}
    for point in points:
        name, table = f"{point[0]} tiles, beta {point[1]}", tables[point]
        for q in QUANTITIES:
            chi2, dof, p, mean = agreement(table, q)
            ok, detail = p > P_LINE, f"mean {mean:.5f}, chi2 {chi2:.1f} on {dof}, p {p:.3g}"
            if not ok:
                chi2, dof, p, mean = agreement(more[point], q)
                ok = p > P_REPEAT
                detail += f"; repeat: mean {mean:.5f}, chi2 {chi2:.1f}, p {p:.3g}"
            gate.line(f"A {name}: {q}", ok, detail)
        for k in CLOCK:
            if k not in table:
                continue
            z = z_of(*table[k]["tau_E"], *table["plain"]["tau_E"])
            ok, detail = abs(z) < Z_LINE, "tau_E {:.3f} +- {:.3f} against {:.3f} +- {:.3f} sweeps, z {:.2f}".format(
                *table[k]["tau_E"], *table["plain"]["tau_E"], z)
            if not ok:
                z = z_of(*more[point][k]["tau_E"], *more[point]["plain"]["tau_E"])
                ok, detail = abs(z) < Z_REPEAT, detail + f"; repeat: z {z:.2f}"
            gate.line(f"B {name}: energy correlation time, {k}", ok, detail)
    gate.close()
    add_to_record("G35", tables={f"{n}/{b}": t for (n, b), t in tables.items()},
                  repeats={f"{n}/{b}": t for (n, b), t in more.items()})
