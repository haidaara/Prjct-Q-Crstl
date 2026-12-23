"""M5, before any production run: the error tools on real chains with exact answers.

Asked by the plan (M5, rev 260) after the reviews of M4:
  1. the plateau rule of ``blocking`` is calibrated on real chains, with the exact tables of
     the small cells as fixtures, and run lengths are set from that calibration;
  2. the fallback for a run without a plateau uses levels of at least 32 blocks;
  3. the windowed correlation time, which read 5% low on the 36-tile patch, is repaired.

Fixtures: the 11- and 29-tile cells (compiled sampler) and the 36-tile patch with a fixed
outline (M4 sampler). For each quantity the exact mean, variance and integrated correlation
time come from the full table of the chain (src/sampler/exact.py), so the true error of the
mean of n readings is known: sqrt(2 tau_int variance / n).

Run: python scripts/m5/error_tools.py [--quick]. Log: docs/m5/logs/error_tools.log.
"""
import argparse
import math
import os
import sys
from multiprocessing import Pool
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import numpy as np  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts.m4.common import reference_patch  # noqa: E402
from scripts.m5.common import ROOT, Log, start_state  # noqa: E402
from src.energy.matching_rules import MatchingRuleEnergy  # noqa: E402
from src.lattice.shift import mean_index  # noqa: E402
from src.measures.perp import perp_width  # noqa: E402
from src.sampler.errors import blocking, tau_int  # noqa: E402
from src.sampler.exact import exact_tau_int, list_states  # noqa: E402
from src.sampler.fast import FastSampler  # noqa: E402
from src.sampler.metropolis import MetropolisSampler  # noqa: E402

ENERGY = MatchingRuleEnergy.four_level()
# (name of the system, beta, quantity)
FIXTURES = [("cell11", 1.0, "E"), ("cell29", 1.0, "E"), ("cell29", 2.0, "E"), ("cell29", 1.0, "W2"),
            ("cell29", 2.0, "index"), ("cell29", 3.0, "index"), ("patch36", 1.0, "E"), ("patch36", 0.5, "E")]
LENGTHS = (300, 1000, 3000, 10000, 30000)        # run lengths in exact correlation times


def system(name):
    return {"cell11": lambda: start_state(11), "cell29": lambda: start_state(29),
            "patch36": lambda: reference_patch(3.0)}[name]()


def exact_values(fixtures):
    """{fixture: (mean, variance, tau_int in sweeps)} from the full tables."""
    out, listings, values = {}, {}, {}
    for name, beta, quantity in fixtures:
        if name not in listings:
            listings[name] = list_states(system(name), ENERGY)
        listing = listings[name]
        key = (name, quantity)
        if key not in values:
            if quantity == "E":
                values[key] = listing.energies
            else:
                states = (listing.state(i) for i in range(len(listing)))
                f = (lambda s: perp_width(s)["W2"]) if quantity == "W2" else mean_index
                values[key] = [f(s) for s in states]
        tau, variance, _ = exact_tau_int(listing, beta, values[key])
        out[(name, beta, quantity)] = (listing.mean(values[key], beta), variance, tau)
    return out


def series(job):
    """One series of n readings, one sweep apart, after 200 sweeps and 20 slow times."""
    name, beta, quantity, n, seed, discard = job
    if name == "patch36":
        sampler = MetropolisSampler(system(name), ENERGY, beta, seed=("m5-error-tools", seed))
        sampler.run(discard)
        return np.array(sampler.run(n), dtype=float)
    sampler = FastSampler(system(name), beta, seed=("m5-error-tools", name, beta, quantity, n, seed))
    sampler.run(discard)
    read = {"E": lambda: sampler.energy, "W2": sampler.width, "index": sampler.mean_index}[quantity]
    out = np.zeros(n)
    for k in range(n):
        sampler.run(1)
        out[k] = read()
    return out


def analyse(job):
    x = series(job)
    old, new, b = tau_int(x, tail=False), tau_int(x), blocking(x)
    return {"job": job, "mean": float(x.mean()), "old": (old["tau_int"], old["tau_error"]),
            "new": (new["tau_int"], new["tau_error"], new["ok"], new["window"], new["wolff_window"]),
            "window_error": new["error"],
            "block": (b["error"], b["plateau"], b["naive"])}


def rms(values):
    return math.sqrt(sum(v * v for v in values) / len(values)) if values else float("nan")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--quick", action="store_true")
    args = parser.parse_args()
    log = Log()
    runs_a, runs_b = (8, 40) if args.quick else (24, 200)
    lengths = LENGTHS[:3] if args.quick else LENGTHS
    log.say("M5 error tools on real chains with exact answers" + (" (quick)" if args.quick else ""))
    exact = exact_values(FIXTURES)
    log.say("\nExact values (mean, variance, tau_int in sweeps):")
    for key, (m, v, t) in exact.items():
        log.say(f"  {key[0]} beta {key[1]} {key[2]}: mean {m:.6f}, variance {v:.6f}, tau_int {t:.4f}")

    pool = Pool(4)
    # ---- A. windowed correlation time, 100,000 sweeps per run
    n = 20_000 if args.quick else 100_000
    log.say(f"\nA. Windowed correlation time, {runs_a} runs of {n} sweeps per fixture")
    jobs = [(name, beta, q, n, seed, 200 + int(20 * exact[(name, beta, q)][2]))
            for name, beta, q in FIXTURES for seed in range(runs_a)]
    results = pool.map(analyse, jobs, chunksize=1)
    z_old_all, z_new_all = [], []
    for fixture in FIXTURES:
        tau = exact[fixture][2]
        rs = [r for r in results if tuple(r["job"][:3]) == fixture]
        z_old = [(r["old"][0] - tau) / r["old"][1] for r in rs]
        z_new = [(r["new"][0] - tau) / r["new"][1] for r in rs]
        mean_old = sum(r["old"][0] for r in rs) / len(rs)
        mean_new = sum(r["new"][0] for r in rs) / len(rs)
        widened = sum(r["new"][3] > r["new"][4] for r in rs)
        not_ok = sum(not r["new"][2] for r in rs)
        log.say(f"  {fixture[0]} beta {fixture[1]} {fixture[2]}: exact {tau:.3f}; Wolff's window alone "
                f"{mean_old:.3f} ({100 * (mean_old / tau - 1):+.1f}%, rms z {rms(z_old):.2f}); with the tail "
                f"step {mean_new:.3f} ({100 * (mean_new / tau - 1):+.1f}%, rms z {rms(z_new):.2f}, largest "
                f"{max(abs(z) for z in z_new):.2f}); window widened in {widened} of {len(rs)}, "
                f"window not closed in {not_ok}")
        z_old_all += z_old
        z_new_all += z_new
        if fixture[2] == "E":
            log.line(f"{fixture[0]} beta {fixture[1]} energy: mean windowed time within 2% of the exact one",
                     abs(mean_new / tau - 1) < 0.02, f"{100 * (mean_new / tau - 1):+.2f}%")
    log.line("windowed correlation time agrees with the exact one on every fixture: rms z below 2, "
             "largest below 5 (the line that failed in M4)", rms(z_new_all) < 2 and max(abs(z) for z in z_new_all) < 5,
             f"{len(z_new_all)} runs, rms z {rms(z_new_all):.2f}, largest {max(abs(z) for z in z_new_all):.2f}; "
             f"without the tail step rms z {rms(z_old_all):.2f}, largest {max(abs(z) for z in z_old_all):.2f}")

    # ---- B. the plateau rule against run length
    log.say(f"\nB. Blocking: {runs_b} runs per fixture and length; length in exact correlation times")
    log.say("   columns: plateau found; error/true error and rms z where found; the same for the "
            "fallback (largest level of 32 blocks or more) where not found; rms z of the windowed error")
    table = {}
    for fixture in FIXTURES:
        name, beta, q = fixture
        if name == "patch36" and beta == 0.5:
            continue
        m, variance, tau = exact[fixture]
        for length in lengths:
            n = int(length * tau)
            runs = runs_b if name != "patch36" else max(8, runs_b // 5)
            if name == "patch36" and length > 3000:
                continue
            jobs = [(name, beta, q, n, 1000 + seed, 200 + int(20 * tau)) for seed in range(runs)]
            rs = pool.map(analyse, jobs, chunksize=4)
            true = math.sqrt(2 * tau * variance / n)
            found = [r for r in rs if r["block"][1]]
            missed = [r for r in rs if not r["block"][1]]
            row = {"found": len(found) / len(rs),
                   "ratio": np.mean([r["block"][0] / true for r in found]) if found else float("nan"),
                   "z": rms([(r["mean"] - m) / r["block"][0] for r in found]),
                   "fallback_ratio": np.mean([r["block"][0] / true for r in missed]) if missed else float("nan"),
                   "fallback_z": rms([(r["mean"] - m) / r["block"][0] for r in missed]),
                   "window_z": rms([(r["mean"] - m) / r["window_error"] for r in rs]),
                   "scatter": float(np.std([r["mean"] for r in rs], ddof=1)) / true}
            table[(fixture, length)] = row
            log.say(f"  {name} beta {beta} {q}, {length:>6} tau ({n} sweeps): plateau in "
                    f"{100 * row['found']:5.1f}%; found: error/true {row['ratio']:.2f}, rms z {row['z']:.2f}; "
                    f"not found: {row['fallback_ratio']:.2f}, rms z {row['fallback_z']:.2f}; windowed rms z "
                    f"{row['window_z']:.2f}; scatter of the means / true error {row['scatter']:.2f}")
    pool.close()
    longest = lengths[-1]
    cells = [f for f in FIXTURES if f[0] != "patch36"]
    log.line(f"at {longest} correlation times the plateau is found in at least 90% of the runs on every cell fixture",
             all(table[(f, longest)]["found"] >= 0.90 for f in cells),
             ", ".join(f"{100 * table[(f, longest)]['found']:.0f}%" for f in cells))
    enough = [row["z"] for row in table.values() if row["found"] * runs_b >= 50]
    log.line("where the plateau is found the error bar is right: rms z between 0.85 and 1.2 on every line "
             "with 50 or more such runs", bool(enough) and all(0.85 < z < 1.2 for z in enough),
             f"{min(enough, default=float('nan')):.2f} to {max(enough, default=float('nan')):.2f}")
    log.say(f"\n{log.passed} of {log.passed + log.failed} lines pass.")
    log.save(ROOT / "docs" / "m5" / "logs" / ("error_tools_quick.log" if args.quick else "error_tools.log"))
    return 0 if not log.failed else 1


if __name__ == "__main__":
    sys.exit(main())
