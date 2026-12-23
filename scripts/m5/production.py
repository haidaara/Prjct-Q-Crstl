"""M5 production runs. Protocol: docs/m5/exit-test.md, Sec. 2 (fixed before the first chain).

Stages (each skips chains that are already in the store, so it can be run again after a
restart of the machine):

  python scripts/m5/production.py times     one pilot chain per cell and temperature; measures
                                            the correlation times and writes docs/m5/logs/times.json
  python scripts/m5/production.py scan      eight chains per cell and temperature
  python scripts/m5/production.py small     the 29-tile cell on a fine grid (exact targets)

Chains of one point: seeds 0, 1 start from the ideal tiling of the cell, seeds 2, 3 from its
half-turn image (both "heating": from the lowest energy), seeds 4 to 7 from a random tiling
(``hot_start`` sweeps at beta = 0 first: "cooling").
"""
import json
import math
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts.m5.common import BASIC, ROOT, run_chain, run_chain_job  # noqa: E402
from scripts.m5.targets import BETAS  # noqa: E402
from src.sampler.errors import tau_int  # noqa: E402

TIMES = ROOT / "docs" / "m5" / "logs" / "times.json"
SUPERCELLS = (304, 684, 796)
CHAINS = 8
SAMPLES, SAMPLES_REDUCED = 10_000, 4_000
PILOT_SAMPLES = 8_000
PER_TAU = 4                      # readings per slowest correlation time
# first guess of the slowest correlation time in sweeps per tile, from the exploration of
# 11 December (docs/m5/research-note.md, Sec. 4); used for the pilot chains only
GUESS = {0.0: 0.07, 0.25: 0.06, 0.5: 0.05, 0.75: 0.04, 1.0: 0.035, 1.25: 0.035, 1.5: 0.035,
         1.75: 0.04, 2.0: 0.045, 2.25: 0.06, 2.5: 0.08, 3.0: 0.13, 3.5: 0.35, 4.0: 0.95}
SMALL_BETAS = BETAS + (5.0, 6.0)


def points():
    """(tiles, beta) of the scan. The 3,571-tile cell is not run at beta = 4 (cost; Tang and
    Jaric call the range beyond 4 out of reach, p. 4539)."""
    out = [(n, b) for n in BASIC for b in BETAS if not (n == 3571 and b == 4.0)]
    out += [(n, 1.0) for n in SUPERCELLS]
    return out


def reduced(tiles, beta):
    return beta >= 3.5 and tiles >= 1364


def pilot_job(point):
    """Correlation times of one point. A series read every d sweeps cannot show a time below
    d / 2 (tau_int is 1/2 in units of the spacing for independent readings), so the pilot is
    repeated with a closer spacing until the slowest time is at least two spacings, or the
    spacing is one sweep."""
    tiles, beta = point
    guess = max(4.0, GUESS[beta] * tiles)
    every = max(1, round(guess / 2))
    rounds = []
    while True:
        data = run_chain(tiles, beta, seed=100, samples=PILOT_SAMPLES, every=every,
                         discard=max(2000, int(30 * guess)))
        series = {"E": data["E"], "W2": data["W2"]}
        series.update({f"P{k}": data["power"][:, k] for k in range(data["power"].shape[1])})
        taus = {}
        for name, x in series.items():
            t = tau_int(x)
            taus[name] = {"tau": t["tau_int"] * every, "error": t["tau_error"] * every, "ok": t["ok"]}
        slow = max(v["tau"] for v in taus.values())
        rounds.append([every, slow])
        if every == 1 or slow >= 2 * every or len(rounds) == 6:
            break
        every = max(1, round(slow / 4))
    return {"tiles": tiles, "beta": beta, "every": every, "taus": taus, "slowest": slow,
            "which": max(taus, key=lambda k: taus[k]["tau"]), "rounds": rounds,
            "length_in_slowest": PILOT_SAMPLES * every / slow, "seconds": float(data["seconds"])}


def stage_times(pool):
    out = []
    todo = sorted(points(), key=lambda p: GUESS[p[1]] * p[0] ** 2)
    for row in pool.imap_unordered(pilot_job, todo):
        out.append(row)
        print(f"  N {row['tiles']:>5} beta {row['beta']:<5}: slowest {row['slowest']:8.1f} sweeps "
              f"({row['which']}), energy {row['taus']['E']['tau']:7.1f}, W2 {row['taus']['W2']['tau']:7.1f}; "
              f"pilot = {row['length_in_slowest']:.0f} slowest times, read every {row['every']} sweeps", flush=True)
    out.sort(key=lambda r: (r["tiles"], r["beta"]))
    TIMES.parent.mkdir(parents=True, exist_ok=True)
    TIMES.write_text(json.dumps(out, indent=1))


def load_times():
    return {(r["tiles"], r["beta"]): r for r in json.loads(TIMES.read_text())}


def chain_settings(tiles, beta, seed, times):
    slow = times[(tiles, beta)]["slowest"]
    # sweeps at beta = 0 that make the random start: ten slowest times of the cell at beta = 0
    # (a supercell has no pilot there: 0.08 sweeps per tile, the largest ratio of the exploration)
    hot = times[(tiles, 0.0)]["slowest"] if (tiles, 0.0) in times else 0.08 * tiles
    return dict(tiles=tiles, beta=beta, seed=seed,
                samples=SAMPLES_REDUCED if reduced(tiles, beta) else SAMPLES,
                every=max(1, math.ceil(slow / PER_TAU)), discard=max(2000, int(30 * slow)),
                turned=seed in (2, 3), hot_start=max(200, int(10 * hot)) if seed >= 4 else 0)


def all_chain_settings():
    times = load_times()
    return [chain_settings(tiles, beta, seed, times) for tiles, beta in points() for seed in range(CHAINS)]


def cost(s):
    return s["tiles"] * (s["samples"] * s["every"] + s["discard"] + s["hot_start"])


def stage_scan(pool):
    jobs = sorted(all_chain_settings(), key=cost)
    total = sum(cost(s) for s in jobs)
    print(f"{len(jobs)} chains, {total:.3g} attempts", flush=True)
    done, t0 = 0, time.time()
    for k, data in enumerate(pool.imap_unordered(run_chain_job, jobs), 1):
        done += 1
        if k % 40 == 0 or k == len(jobs):
            print(f"  {k} of {len(jobs)} chains, {time.time() - t0:.0f} s", flush=True)


def small_settings():
    """29-tile cell: 8 chains per beta, energy every 2 sweeps (the exact correlation time of
    the energy stays near 1.3 sweeps at every temperature, M4); 400,000 readings each, two
    million at beta = 5 and 6, where a reading above the lowest level is rare."""
    out = []
    for beta in SMALL_BETAS:
        for seed in range(CHAINS):
            out.append(dict(tiles=29, beta=beta, seed=seed, samples=2_000_000 if beta > 4 else 400_000,
                            every=2, discard=2000, turned=seed in (2, 3),
                            hot_start=200 if seed >= 4 else 0, phason=False))
    return out


def stage_small(pool):
    jobs = sorted(small_settings(), key=cost)
    for k, _ in enumerate(pool.imap_unordered(run_chain_job, jobs), 1):
        if k % 16 == 0:
            print(f"  {k} of {len(jobs)} chains", flush=True)


if __name__ == "__main__":
    stage = sys.argv[1]
    with Pool(4) as pool:
        {"times": stage_times, "scan": stage_scan, "small": stage_small}[stage](pool)
