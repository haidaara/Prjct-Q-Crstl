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

  python gates/g37_steps.py
"""
import json
import math
import random
from multiprocessing import Pool

from stage4_tools import Z_LINE, Z_REPEAT, add_to_record, mean_of, run_jobs, start_state

import numpy as np

from common import P_LINE, Gate, ROOT
from scripts.m5.analysis import wls
from scripts.m5.common import BASIC, run_chain
from scripts.m5.production import CHAINS, chain_settings, load_times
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
    return {"E": run_chain(**settings, store=False)["E"]}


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
        gate.line("B cooling in 17 steps heals as often as in 129", ok, detail)
        if not ok:
            gate.finding("S3", "G37 B: the healed shares of M6 belong to the 17-step schedule and must say so")

        times, betas = load_times(), (1.0, 2.0, 3.0)
        jobs = [dict(chain_settings(n, b, s, times), phason=False) for b in betas for n in BASIC for s in range(CHAINS)]
        big = 9349
        slow = 0.034 * big
        jobs += [dict(tiles=big, beta=b, seed=s, samples=4000, every=math.ceil(slow / 4), discard=int(30 * slow),
                      turned=s in (2, 3), hot_start=int(0.8 * big) if s >= 4 else 0, phason=False) for b in betas[:2] for s in range(CHAINS)]
        got = run_jobs(pool, "g37_size", energies, jobs, cost=lambda j: j["tiles"] * (j["samples"] * j["every"] + j["discard"]))
        size = {}
        for b in betas:
            for n in (*BASIC, big):
                runs = [r["E"] for j, r in zip(jobs, got) if (j["tiles"], j["beta"]) == (n, b)]
                if runs:
                    mean, error, trusted = mean_of(runs, f"C, {n} tiles, beta {b}: energy")
                    size[(n, b)] = (mean / n, error / n, trusted >= 6)
        recorded = json.loads((ROOT / "docs" / "m5" / "logs" / "exit_test.json").read_text())["part5"]["rows"]
        print("  M5's rows for comparison:", json.dumps([r for r in recorded if r.get("beta") in betas])[:1500], flush=True)
        for b in betas:
            par, err, chi2, dof, p = wls([1 / n for n in BASIC], [size[(n, b)][0] for n in BASIC], [size[(n, b)][1] for n in BASIC])
            record = f"record, all five cells: e_inf {par[0]:.6f}({err[0]:.6f}), chi2 {chi2:.1f} on {dof}"
            fit = BASIC[2:]
            par, err, chi2, dof, p = wls([1 / n for n in fit], [size[(n, b)][0] for n in fit], [size[(n, b)][1] for n in fit])
            detail = (f"e_inf {par[0]:.6f}({err[0]:.6f}), a {par[1]:.4f}({err[1]:.4f}), fit chi2 {chi2:.1f} on {dof}, p {p:.3g}; "
                      + ", ".join(f"{n}: {size[(n, b)][0]:.6f}({size[(n, b)][1]:.6f})" for n in (*BASIC, big) if (n, b) in size) + "; " + record)
            if b == 3.0:
                print("  C beta 3 (reported only):", detail, flush=True)
                continue
            a = np.array([[1, 1 / n] for n in fit]) / np.array([[size[(n, b)][1]] for n in fit])
            at = np.array([1, 1 / big])
            predicted, spread = float(at @ par), math.sqrt(at @ np.linalg.inv(a.T @ a) @ at)
            z = (size[(big, b)][0] - predicted) / math.hypot(spread, size[(big, b)][1])
            gate.line(f"C beta {b}: 9,349 tiles predicted from the three next smaller cells", abs(z) < Z_LINE and p > P_LINE,
                      f"predicted {predicted:.6f}({spread:.6f}), found {size[(big, b)][0]:.6f}({size[(big, b)][1]:.6f}), z {z:.2f}; " + detail)

        if not all(l["passed"] for l in gate.lines if l["name"].startswith("C ")):
            gate.finding("S3", "G37 C: the size correction of E / N is not a / N on 521 tiles and more (for the thesis)")

        runs = run_jobs(pool, "g37_interval", interval_runs, [dict(seed=s) for s in range(16)])
    same = all(np.array_equal(r[f"x{d}"], r["x1"][d - 1::d]) for r in runs for d in EVERY[1:])
    gate.line("D runs of one seed read every 1, 5, 20 and 100 sweeps agree exactly where they are read", same, "E and W2, 16 seeds")
    for column, name in ((0, "E"), (1, "W2")):
        error = {d: np.mean([errors.mean_with_error(r[f"x{d}"][:, column].tolist())["error"] for r in runs]) for d in EVERY}
        want = {d: float(np.mean([expected_ratio(r["x1"][:, column], d) for r in runs])) for d in EVERY[1:]}
        ratio = {d: error[d] / error[1] for d in EVERY[1:]}
        gate.line(f"D error bar of {name} against the reading interval", all(abs(ratio[d] / want[d] - 1) < 0.15 for d in ratio),
                  "; ".join(f"every {d}: error x {ratio[d]:.3f}, demanded {want[d]:.3f}" for d in ratio))
    gate.close()
    add_to_record("G37", shares=share, size={f"{n}/{b}": v for (n, b), v in size.items()})
