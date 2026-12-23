"""Production runs of the model choice pilot. Protocol: docs/model-choice/pilot-protocol.md.

Run: python scripts/model_choice/run_pilot.py [cells|patch]
Writes docs/model-choice/logs/pilot_cells.json (or pilot_patch.json) and the energy series as .npz.
"""
import json
import math
import sys
import time
from fractions import Fraction
from multiprocessing import Pool
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.model_choice.pilot import FourLevelSampler, blocking, scramble, total_energy  # noqa: E402
from src.lattice import checks  # noqa: E402
from src.lattice.approximant import make_approximant  # noqa: E402
from src.lattice.json_io import load_legacy  # noqa: E402

LOGS = ROOT / "docs/model-choice/logs"
REFERENCE = ROOT / "data/sample_example/processed/penrose_tiling_energy_initialized.json"
BETA = 1.0
OTHER_SHIFTS = (Fraction(1, 7), Fraction(2, 11), Fraction(-3, 13), Fraction(5, 17))
TARGETS = {76: 0.1462, 199: 0.1542}
TOLERANCE = 0.003


def one_run(job):
    name, kind, seed, start, discard, measure = job
    t0 = time.time()
    if kind == "patch":
        state = load_legacy(REFERENCE, four_level=True)
    else:
        p, q, shifts = kind
        state = make_approximant(p, q, shifts)
    n = state.n_tiles
    e_start = total_energy(state)
    if start == "scrambled":
        e_start = scramble(state, 500 if kind != "patch" else 300, 10_000 + seed)
    sampler = FourLevelSampler(state, BETA, seed)
    burn = sampler.run(discard)
    sampler.counts.clear()
    series = sampler.run(measure)
    assert sampler.energy == total_energy(state), "running energy differs from recount"
    checks.check_tables(state)
    assert checks.outside_four_levels(state) == 0
    mean, err, plateau, table = blocking([e / n for e in series])
    half = len(series) // 2
    picks = sum(sampler.counts.values())
    return {"name": name, "tiles": n, "seed": seed, "start": start, "energy_at_start": e_start,
            "discarded_sweeps": discard, "measured_sweeps": measure,
            "e": mean, "error": err, "plateau": plateau,
            "e_first_half": sum(series[:half]) / half / n, "e_second_half": sum(series[half:]) / half / n,
            "e_burn_first_100": sum(burn[:100]) / 100 / n,
            "variance_of_E": float(np.var(series)),
            "outcomes": {k: v / picks for k, v in sorted(sampler.counts.items())},
            "blocking": [[b, est, unc] for b, est, unc in table],
            "seconds": round(time.time() - t0, 1), "series": series}


def combine(runs):
    means = [r["e"] for r in runs]
    k = len(means)
    mean = sum(means) / k
    err = math.sqrt(sum(r["error"] ** 2 for r in runs)) / k
    scatter = math.sqrt(sum((m - mean) ** 2 for m in means) / (k - 1) / k) if k > 1 else float("nan")
    return mean, err, scatter


def summarise(name, runs):
    n = runs[0]["tiles"]
    mean, err, scatter = combine(runs)
    out = {"name": name, "tiles": n, "runs": len(runs), "e": mean, "error_blocking": err,
           "error_from_scatter_of_runs": scatter,
           "all_plateaus": all(r["plateau"] for r in runs)}
    for start in ("low", "scrambled"):
        sub = [r for r in runs if r["start"] == start]
        if sub:
            m, e, _ = combine(sub)
            out[f"e_{start}"], out[f"error_{start}"] = m, e
    if "e_low" in out and "e_scrambled" in out:
        out["starts_differ_in_sigma"] = (out["e_low"] - out["e_scrambled"]) / math.hypot(
            out["error_low"], out["error_scrambled"])
    # specific heat per tile, c = beta^2 (<E^2> - <E>^2) / N (Tang and Jaric Eq. 6.13)
    out["specific_heat_per_tile"] = BETA ** 2 * sum(r["variance_of_E"] for r in runs) / len(runs) / n
    out["outcomes"] = {k: sum(r["outcomes"].get(k, 0) for r in runs) / len(runs)
                       for k in sorted({k for r in runs for k in r["outcomes"]})}
    if name in ("cell_76", "cell_199"):
        out["target"] = TARGETS[n]
        out["difference"] = mean - TARGETS[n]
        out["tolerance"] = TOLERANCE
        out["agrees"] = abs(mean - TARGETS[n]) <= TOLERANCE and err < 0.0005
    return out


def main(which):
    if which == "cells":
        discard, measure = 2000, 2 ** 16
        jobs = []
        for name, kind in (("cell_76", (3, 2, None)), ("cell_199", (5, 3, None))):
            for seed in range(1, 9):
                jobs.append((name, kind, seed, "low" if seed <= 4 else "scrambled", discard, measure))
        jobs.append(("cell_76_other_shifts", (3, 2, OTHER_SHIFTS), 21, "low", discard, measure))
        jobs.append(("cell_76_other_shifts", (3, 2, OTHER_SHIFTS), 22, "scrambled", discard, measure))
    else:
        jobs = [("patch_4406", "patch", seed, "low" if seed <= 2 else "scrambled", 500, 2048)
                for seed in range(1, 5)]
    jobs.sort(key=lambda j: -(199 if "199" in j[0] else 76))
    with Pool(4) as pool:
        results = pool.map(one_run, jobs, chunksize=1)
    series = {f"{r['name']}_seed{r['seed']}": np.array(r.pop("series"), dtype=np.int32) for r in results}
    np.savez_compressed(LOGS / f"pilot_{which}_series.npz", **series)
    names = sorted({r["name"] for r in results})
    report = {"beta": BETA, "summary": [summarise(n, [r for r in results if r["name"] == n]) for n in names],
              "runs": sorted(results, key=lambda r: (r["name"], r["seed"]))}
    (LOGS / f"pilot_{which}.json").write_text(json.dumps(report, indent=1))
    for s in report["summary"]:
        print(json.dumps(s, indent=1))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "cells")
