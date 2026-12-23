"""G37. Steps in time and in size (gates/protocols/stage4.md)

- A. Splitting a run changes nothing: 1,000 random splittings of 10^6 attempts into 1 to 50 calls (plain,
  general, open plain): the final state is that of one call. The compiled rejection-free sampler draws
  the rest of a cut wait anew: its law is tested on pore29 (20,000 runs of 40 sweeps in 1 call and in 10).
- B. Schedule steps. Linear cooling beta 0 to 4 over N sweeps on 521 tiles (M6's standard has 17
  steps): 9, 17, 33, 65 and 129 steps, 1,000 runs each: the share of runs ending at the lowest energy.
  Line: 17 steps against 129 steps, binomial z. If it fails it is S3, not a code fault.
- C. Size. E / N at beta 1 and 2 on 76 to 3,571 tiles from M5's chains: fit e_inf + a / N; the
  9,349-tile value predicted from the fit, z line. Beta 3: reported only.
- D. Reading interval. On 521 tiles at beta 2 the mean and error of E, W2 from readings every 1, 5, 20 and
  100 sweeps of the same chains agree (the means exactly where the readings coincide; the errors
  within 15%).

Choices of the runner (22 December 2026, fixed before the run):
- A: cells of 199 tiles, beta 2. The law of the rejection-free sampler with cut calls is line E of
  G15 (amendment 1 there, passed 22 December 2026); it is not run twice.
- B: M6's own schedule and run function: the cooling is followed by 2 N sweeps at zero temperature.
- C: M5's stored chains are gone with their machine (data/ is not in git). They are made again with M5's
  own settings and seeds, energy only, so they are the same chains; the energies of the exit test are
  the check. 9,349 tiles: eight chains, 4,000 readings, slowest time taken as 0.034 sweeps per tile (the
  largest ratio of M5's pilots at beta 1 and 2 is 0.036).
- D, WHAT THE TEXT ASKS CANNOT HOLD at 20 and 100 sweeps, and this is arithmetic, not a fault: readings
  further apart than the correlation time (7 sweeps for E, 18 for W2) carry less information, and the
  error of the mean must grow. The line therefore compares the ratio of the errors with the one that the
  autocorrelation of the one-sweep series demands, sqrt(d (1/2 + sum rho(k d)) / (1/2 + sum rho(k))),
  within 15%; the plain ratio is printed. The means: four runs of one seed, read every 1, 5, 20 and 100
  sweeps, give the same value at every sweep where they are all read.

Amendment (gates thread, 22 December 2026, 18:30 UTC, before any production; stage4.md): C is judged
on the fit through 521, 1,364 and 3,571 tiles (chi-square p > 0.001) and its prediction of the 9,349-tile
value, at beta 1 and 2; the fit through all five cells is a record (M5's own chi-square for it at beta 2
is 126 on 2 without the 76-tile cell). A failure is S3. D as written above.

Amendment (gates thread, 23 December 2026, 11:40 UTC, before the run; stage4.md):
- E (record, from M5's stored chains). The core names a random stream by seed and label only, so M5's chains
  of seed 0 to 7 use the same random numbers on every cell and at every temperature. For every pair of
  neighbouring temperatures on one cell and of neighbouring cells at one temperature: the correlation of the
  eight chain means of the energy across the seeds; the mean over all pairs with its error (null 0, a pair
  scatters by 1 / sqrt(7) = 0.38). If it is resolved from 0 (p < 0.001), C is judged on seed-paired residuals.
- C is judged by Student's law (Welch) and the fit by resampled chains, two lines per beta. Paired form: for
  each seed the straight line through its own three chains (the weights of the fit) and the residual at 9,349
  tiles; the mean of the eight residuals, 7 degrees of freedom. Both forms are printed.
- D: the ratio of the errors is quoted with its interval over the 16 chains (jackknife, 95%, Student). Wholly
  inside 15% passes, wholly outside fails, a boundary inside the interval is "inconclusive" (UNJUDGED).
- B: "ends at the lowest energy" means after the closing quench of 2 N sweeps at zero temperature.
Runner, same time, before the run: M5's chains exist again (made on 23 December with M5's settings; its exit
test repeats digit for digit), so C and E read them from the store; the 9,349-tile chains are new and have
seed names of their own.

  python gates/g37_steps.py
"""
import math
import random
from multiprocessing import Pool

from stage4_tools import (Z_LINE, Z_REPEAT, Sum, add_to_record, combine, fit_test, fit_text, mean_of, p_of_z, run_jobs,
                          start_state, verdict, why_of)

import numpy as np

from scipy.stats import t as student

from common import P_LINE, Gate
from scripts.m5.common import BASIC, run_chain
from scripts.m5.production import CHAINS, chain_settings, load_times, points
from scripts.m6.common import one_run
from scripts.m6.parts import SETTLE, stages_of
from src.annealing import schedules
from src.sampler import errors
from src.sampler.fast import FastSampler
from src.sampler.fast.open import OpenSampler

STEPS, RUNS, EVERY, SWEEPS = (9, 17, 33, 65, 129), 1000, (1, 5, 20, 100), 100_000


def splittings(kind, first, count):
    """Number of splittings (of ``count``) whose end differs from that of one call."""
    def end(cuts):
        s = (OpenSampler if kind == "open plain" else FastSampler)(start_state(199), 2.0, seed="G37/A")
        run = {"plain": s.run_attempts if kind == "plain" else None, "general": getattr(s, "run_general", None),
               "open plain": getattr(s, "run_plain", None)}[kind]
        for a, b in zip([0, *cuts], [*cuts, 1_000_000]):
            run(b - a)
        s.verify()
        return s.nb.tobytes(), s.idx.tobytes(), s.coord.tobytes(), s.energy, str(s.counts)

    whole, wrong = end([]), 0
    for k in range(first, first + count):
        rng = random.Random(f"G37/{kind}/{k}")
        wrong += end(sorted(rng.sample(range(1, 1_000_000), rng.randint(0, 49)))) != whole
    return {"wrong": wrong}


def coolings(steps, first, count):
    tiles = 521
    schedule = schedules.linear_beta(0.0, 4.0, steps, tiles).then(schedules.quench(SETTLE * tiles))
    return {"final": [one_run(dict(tiles=tiles, seed=f"G37/{steps}/{k}", start="hot", stages=stages_of(schedule)))["final_energy"]
                      for k in range(first, first + count)]}


def energies(**settings):
    """Energy of one chain; M5's own chains (whole-number seeds) come from its store."""
    return {"E": run_chain(**settings, store=isinstance(settings["seed"], int))["E"]}


def chain_mean(settings):
    return float(run_chain(**settings)["E"].mean())


def shared_streams(means):
    """Line E: {kind of pair: (mean correlation, its error, pairs)}; ``means``: {(tiles, beta): eight chain means}."""
    kinds = {"neighbouring temperatures": [], "neighbouring cells": []}
    for n in BASIC:
        betas = sorted(b for m, b in means if m == n)
        kinds["neighbouring temperatures"] += [((n, a), (n, b)) for a, b in zip(betas, betas[1:])]
    for b in sorted({b for _, b in means}):
        cells = [n for n in BASIC if (n, b) in means]
        kinds["neighbouring cells"] += [((m, b), (n, b)) for m, n in zip(cells, cells[1:])]
    kinds["all pairs"] = kinds["neighbouring temperatures"] + kinds["neighbouring cells"]
    out = {}
    for kind, pairs in kinds.items():
        r = np.array([np.corrcoef(means[a], means[b])[0, 1] for a, b in pairs])
        out[kind] = float(r.mean()), 1 / math.sqrt(CHAINS - 1) / math.sqrt(len(r)), len(r), float(r.std(ddof=1))
    return out


def interval_runs(seed):
    """E and W2 of one seed read every 1, 5, 20 and 100 sweeps."""
    out = {}
    for every in EVERY:
        s = FastSampler(start_state(521), 2.0, seed=f"G37/D/{seed}")
        s.run(2000)
        x = np.empty((SWEEPS // every, 2))
        for k in range(len(x)):
            s.run(every)
            x[k] = s.energy, s.width()
        out[f"x{every}"] = x
    return out


def expected_ratio(x, every):
    """Error of the mean from readings every ``every`` sweeps over that from all readings."""
    x = x - x.mean()
    n = 1 << (len(x) * 2).bit_length()
    c = np.fft.irfft(abs(np.fft.rfft(x, n)) ** 2, n)[:2000] / np.arange(len(x), len(x) - 2000, -1)
    rho = c / c[0]
    window = 300                                     # sweeps, about sixteen times the time of W2
    return math.sqrt(every * (0.5 + rho[every:window:every].sum()) / (0.5 + rho[1:window].sum()))


if __name__ == "__main__":
    gate = Gate("G37", "Steps in time and in size")
    with Pool(4) as pool:
        kinds = ("plain", "general", "open plain")
        jobs = [dict(kind=k, first=f, count=50) for k in kinds for f in range(0, 1000, 50)]
        got = run_jobs(pool, "g37_split", splittings, jobs)
        wrong = {k: sum(int(r["wrong"]) for j, r in zip(jobs, got) if j["kind"] == k) for k in kinds}
        gate.line("A 1,000 random splittings of a million attempts end where one call ends", not any(wrong.values()),
                  f"differing: {wrong}; rejection-free sampler: line E of G15")

        def shares(steps, first, runs):
            jobs = [dict(steps=n, first=f, count=50) for n in steps for f in range(first, first + runs, 50)]
            got = run_jobs(pool, "g37_cool", coolings, jobs)
            return {n: sum(int((r["final"] == 2).sum()) for j, r in zip(jobs, got) if j["steps"] == n) / runs for n in steps}

        def z_two(a, b, runs):
            p = (a + b) / 2
            return (a - b) / math.sqrt(2 * p * (1 - p) / runs)

        share = shares(STEPS, 0, RUNS)
        z = z_two(share[17], share[129], RUNS)
        ok, detail = abs(z) < Z_LINE, "; ".join(f"{n} steps {p:.3f}" for n, p in share.items()) + f"; 17 against 129: z {z:.2f}"
        if not ok:
            again = shares((17, 129), 100_000, 4 * RUNS)
            z = z_two(again[17], again[129], 4 * RUNS)
            ok, detail = abs(z) < Z_REPEAT, detail + f"; repeat {again[17]:.4f} against {again[129]:.4f}, z {z:.2f}"
        gate.line("B cooling in 17 steps, then 2 N sweeps at zero temperature, ends at the lowest energy as often as in 129", ok, detail)
        if not ok:
            gate.finding("S3", "G37 B: the healed shares of M6 belong to the 17-step schedule and must say so")

        times, betas, big = load_times(), (1.0, 2.0, 3.0), 9349
        stored = [(n, b) for n, b in points() if n in BASIC]
        got = pool.starmap(chain_mean, [(chain_settings(n, b, k, times),) for n, b in stored for k in range(CHAINS)], chunksize=8)
        shared = shared_streams({p: got[i * CHAINS:(i + 1) * CHAINS] for i, p in enumerate(stored)})
        for kind, (r, e, pairs, scatter) in shared.items():
            print(f"E {kind} (record): mean correlation across the eight seeds {r:+.3f} +- {e:.3f} over {pairs} pairs "
                  f"(scatter of a pair {scatter:.2f}, expected 0.38), p {math.erfc(abs(r / e) / math.sqrt(2)):.3g}", flush=True)
        r, e, _, _ = shared["all pairs"]
        paired = math.erfc(abs(r / e) / math.sqrt(2)) < P_LINE
        if paired:
            gate.finding("S1 or S3", f"G37 E: M5's chains of one seed are correlated across cells or temperatures, {r:+.3f} +- {e:.3f} (for the gates thread)")

        jobs = [dict(chain_settings(n, b, k, times)) for b in betas for n in BASIC for k in range(CHAINS)]
        slow = 0.034 * big
        jobs += [dict(tiles=big, beta=b, seed=f"G37/C/{big}/{b}/{k}", samples=4000, every=math.ceil(slow / 4), discard=int(30 * slow),
                      turned=k in (2, 3), hot_start=int(0.8 * big) if k >= 4 else 0, phason=False) for b in betas[:2] for k in range(CHAINS)]
        got = run_jobs(pool, "g37_size", energies, jobs, cost=lambda j: j["tiles"] * (j["samples"] * j["every"] + j["discard"]))
        size = {}
        for b in betas:
            for n in (*BASIC, big):
                mine = [(j, r["E"]) for j, r in zip(jobs, got) if (j["tiles"], j["beta"]) == (n, b)]
                if mine:
                    slowest = slow if n == big else times[(n, b)]["slowest"]
                    size[(n, b)] = mean_of([x for _, x in mine], f"C, {n} tiles, beta {b}: energy", slowest / mine[0][0]["every"]).times(1 / n)
        for b in betas:
            fits = {cells: fit_test([[1, 1 / n] for n in cells], [size[(n, b)] for n in cells], f"G37 C {b} {len(cells)}") for cells in (BASIC[2:], BASIC)}
            texts = [f"e_inf {f['parameters'][0].value:.6f}({f['parameters'][0].error:.6f}), a {f['parameters'][1].value:.4f}({f['parameters'][1].error:.4f}), {fit_text(f)}" for f in fits.values()]
            values = "; ".join(f"{n}: {size[(n, b)].value:.6f}({size[(n, b)].error:.6f}), {size[(n, b)].trusted} of {CHAINS} trusted" for n in (*BASIC, big) if (n, b) in size)
            print(f"  C beta {b}: {values}; record, all five cells: {texts[1]}", flush=True)
            if b == 3.0:
                print(f"  C beta 3 (reported only), three cells: {texts[0]}", flush=True)
                continue
            fit, new = fits[BASIC[2:]], size[(big, b)]
            line = [(p0 + p1 / big, m) for (p0, m), (p1, _) in zip(*(p.terms for p in fit["parameters"]))]
            predicted, gap = Sum(line), Sum([(-w, m) for w, m in line] + [(1, new)])
            left = combine(np.array(new.values) - sum(w * np.array(m.values) for w, m in line), name=f"C, beta {b}: seed-paired residuals")
            p_left = p_of_z(left.value / left.error, CHAINS - 1)
            detail = (f"predicted {predicted.value:.6f}({predicted.error:.6f}), found {new.value:.6f}({new.error:.6f}); independent chains: {gap}; "
                      f"seed-paired: {left.value:+.6f}({left.error:.6f}), p {p_left:.3g}; judged on the {'seed-paired' if paired else 'independent'} form")
            why = why_of([size[(n, b)] for n in (*BASIC[2:], big)])
            holds = verdict(gate, f"C beta {b}: e_inf + a / N describes 521, 1,364 and 3,571 tiles", fit["p"], texts[0], why)
            found = verdict(gate, f"C beta {b}: 9,349 tiles predicted from the three next smaller cells", p_left if paired else gap.p, detail, why)
            if holds is False or found is False:
                gate.finding("S3", f"G37 C beta {b}: the size correction of E / N is not a / N on 521 tiles and more (for the thesis)")

        runs = run_jobs(pool, "g37_interval", interval_runs, [dict(seed=s) for s in range(16)])
    same = all(np.array_equal(r[f"x{d}"], r["x1"][d - 1::d]) for r in runs for d in EVERY[1:])
    gate.line("D runs of one seed read every 1, 5, 20 and 100 sweeps agree exactly where they are read", same, "E and W2, 16 seeds")
    for column, name in ((0, "E"), (1, "W2")):
        error = {d: np.array([errors.mean_with_error(r[f"x{d}"][:, column].tolist())["error"] for r in runs]) for d in EVERY}
        for d in EVERY[1:]:
            want = np.array([expected_ratio(r["x1"][:, column], d) for r in runs])
            n = len(runs)

            def quotient(keep):
                return error[d][keep].mean() / error[1][keep].mean() / want[keep].mean()

            whole = quotient(np.arange(n))
            left = np.array([quotient(np.arange(n) != k) for k in range(n)])
            half = float(student.ppf(0.975, n - 1)) * math.sqrt((n - 1) / n * ((left - left.mean()) ** 2).sum())
            text = (f"error x {error[d].mean() / error[1].mean():.3f}, demanded {want.mean():.3f}; quotient {whole:.3f}, "
                    f"95% {whole - half:.3f} to {whole + half:.3f}")
            line = f"D error bar of {name}, read every {d} sweeps"
            inside, outside = 0.85 < whole - half and whole + half < 1.15, whole + half < 0.85 or whole - half > 1.15
            if inside or outside:
                gate.line(line, inside, text)
            else:
                gate.unjudged(line, "inconclusive, a boundary of 15% lies inside the interval", text)
    gate.close()
    add_to_record("G37", shares=share, shared_streams=shared, size={f"{n}/{b}": m[:5] for (n, b), m in size.items()})
