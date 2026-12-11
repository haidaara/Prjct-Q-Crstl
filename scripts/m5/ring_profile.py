"""M5: energy per tile in rings at growing distance from a fixed outline.

The pilot (10 December) found 0.1469(4) per tile at beta = 1 for the whole 4,406-tile patch with
a fixed outline, against 0.160 for an infinite periodic sample, and left the explanation
untested: the outline is held and its open edges carry no energy. The profile tests it. If the
held rim is the reason, the energy per tile is low near the outline and rises to the bulk value
inside.

System: the reference tiling of 4,406 tiles with its 223 stored pins, as in the pilot; the
M4 sampler (the compiled one knows periodic cells only). Eight chains from the perfect tiling,
3,000 sweeps discarded, then 400 readings 30 sweeps apart. A mismatched edge is given to the
ring that holds its midpoint, a tile to the ring that holds its centre; the distance is the
one to the nearest open edge of the outline. Energy per tile of a ring = mismatches / tiles.

Run: python scripts/m5/ring_profile.py [--quick]    Log: docs/m5/logs/ring_profile.log
"""
import json
import math
import os
import sys
from multiprocessing import Pool
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import numpy as np  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts.m3.common import load_reference  # noqa: E402
from scripts.m5.common import ROOT, Log  # noqa: E402
from src.energy.matching_rules import MatchingRuleEnergy  # noqa: E402
from src.lattice.state import project, step  # noqa: E402
from src.sampler.errors import combine_runs, mean_with_error  # noqa: E402
from src.sampler.metropolis import MetropolisSampler  # noqa: E402

ENERGY = MatchingRuleEnergy.four_level()
BETA, WIDTH, RINGS = 1.0, 3.0, 8          # rings 3 edge lengths wide; the last one takes the rest
STORE = ROOT / "data" / "m5" / "rings"


def midpoint(edge):
    low, family = edge
    a, b = project(low), project(step(low, family, 1))
    return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)


def rim_points(state):
    return np.array([midpoint(edge) for edge, tiles in state.edge_tiles.items() if len(tiles) == 1])


def ring_of(points, rim):
    points = np.atleast_2d(points)
    d = np.sqrt(((points[:, None, :] - rim[None, :, :]) ** 2).sum(axis=2)).min(axis=1)
    return np.minimum((d / WIDTH).astype(int), RINGS - 1), d


def chain(args):
    seed, discard, samples, every = args
    path = STORE / f"ring_s{seed}_{discard}_{samples}_{every}.json"
    if path.exists():
        return json.loads(path.read_text())
    state = load_reference(pins=True)
    rim = rim_points(state)
    sampler = MetropolisSampler(state, ENERGY, BETA, seed=("m5-rings", seed))
    sampler.run(discard)
    tiles = np.zeros((samples, RINGS))
    bad = np.zeros((samples, RINGS))
    total = []
    for k in range(samples):
        sampler.run(every)
        centres = np.array([np.mean(state.tile_polygon(t), axis=0) for t in range(len(state.tile_base))])
        tiles[k] = np.bincount(ring_of(centres, rim)[0], minlength=RINGS)
        edges = ENERGY.census(state)["single"]
        if edges:
            bad[k] = np.bincount(ring_of(np.array([midpoint(e) for e in edges]), rim)[0], minlength=RINGS)
        total.append(sampler.energy)
    sampler.verify()
    out = {"seed": seed, "tiles": tiles.tolist(), "bad": bad.tolist(), "total": total,
           "n_tiles": state.n_tiles, "pinned": int(sum(state.tile_pinned)),
           "accept": sampler.acceptance_rate()}
    STORE.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out))
    return out


def main():
    quick = "--quick" in sys.argv
    settings = (300, 20, 10) if quick else (3000, 400, 30)
    log = Log()
    log.say("M5: energy per tile in rings from the fixed outline, 4,406-tile patch, beta = 1"
            + (" (quick)" if quick else ""))
    with Pool(4) as pool:
        runs = pool.map(chain, [(seed, *settings) for seed in range(2 if quick else 8)], chunksize=1)
    n = runs[0]["n_tiles"]
    log.say(f"  {n} tiles, {runs[0]['pinned']} pinned; {len(runs)} chains, {settings[0]} sweeps discarded, "
            f"{settings[1]} readings {settings[2]} sweeps apart; acceptance {np.mean([r['accept'] for r in runs]):.3f}")
    whole = [mean_with_error([e / n for e in r["total"]]) for r in runs]
    c = combine_runs([w["mean"] for w in whole], [w["error"] for w in whole])
    error = max(c["error"], c["error_internal"])
    log.say(f"  whole patch: {c['mean']:.5f}({error:.5f}) per tile; plateau in {sum(w['trusted'] for w in whole)} "
            f"of {len(runs)} chains; Q = {c['Q']:.2f}; tau_int {np.mean([w['tau_int'] for w in whole]) * settings[2]:.0f} sweeps")
    if not quick:
        log.line("whole patch within 3 combined standard errors of the pilot's 0.1469(4)",
                 abs(c["mean"] - 0.1469) < 3 * math.hypot(error, 0.0004), f"{c['mean'] - 0.1469:+.5f}")
    log.say("  ring (distance from the outline in edge lengths): tiles, energy per tile")
    profile = []
    for ring in range(RINGS):
        per_chain = []
        for r in runs:
            t, b = np.array(r["tiles"])[:, ring], np.array(r["bad"])[:, ring]
            per_chain.append(mean_with_error(list(b / t.mean())))
        cr = combine_runs([p["mean"] for p in per_chain], [p["error"] for p in per_chain])
        err = max(cr["error"], cr["error_internal"])
        count = float(np.mean([np.array(r["tiles"])[:, ring].mean() for r in runs]))
        profile.append((ring, count, cr["mean"], err))
        upper = f"{(ring + 1) * WIDTH:.0f}" if ring < RINGS - 1 else "centre"
        log.say(f"    {ring * WIDTH:4.0f} to {upper:>6}: {count:7.1f} tiles, {cr['mean']:.4f}({err:.4f})")
    inner = profile[-3:]
    w = [1 / p[3] ** 2 for p in inner]
    bulk = sum(a * p[2] for a, p in zip(w, inner)) / sum(w)
    log.say(f"  three innermost rings together: {bulk:.4f}({1 / math.sqrt(sum(w)):.4f}); periodic cells at "
            f"beta = 1: 0.1600 at infinite size and zero strain")
    log.save(ROOT / "docs" / "m5" / "logs" / ("ring_profile_quick.log" if quick else "ring_profile.log"))


if __name__ == "__main__":
    main()
