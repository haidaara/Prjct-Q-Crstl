"""Hot starts of the gates of M8 (gates/protocols/m8.md). Each is the ideal tiling of a cell after a number of sweeps
at infinite temperature (beta 0), kept in data/gates/m8/<set>/hot/<k>.npz (nb, idx, coord; not in git).

  g53    G53: cell w55 (21, 13) x (55, 34) with M8's strip of half width 4, 288,000 sweeps; seeds gates/m8/G53/hot/<k>
  strip  G56 a: the same cell, strip of half width 8, 72,000 sweeps; seeds gates/m8/G56/hot/strip8/<k>
  tall   G56 b: cell (21, 13) x (89, 55), strip of half width 4, 190,000 sweeps; seeds gates/m8/G56/hot/tall/<k>
  g51    G51 A: cell w55 without a strip, 20,000 sweeps with M5's FastSampler; seeds gates/m8/G51/hot/<k>

The protocol names the seeds of G53 and G51; those of G56 are named here, before the run.

Run:  python gates/m8_hot_starts.py SET [WORKERS]        (40 starts; a finished start is not made again)
"""
import os
import sys
import time
from multiprocessing import Pool
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.lattice.long_cells import long_cell  # noqa: E402
from src.measures import ribbons as R  # noqa: E402
from src.sampler.fast import FastSampler  # noqa: E402
from src.sampler.fast.front import FrontSampler  # noqa: E402

STORE = Path(os.environ.get("G_M8_STORE", ROOT / "data" / "gates" / "m8"))
STARTS = 40
W55, TALL = ((21, 13), (55, 34)), ((21, 13), (89, 55))
#        periods, half width of the strip, sweeps, seed, folder
SETS = {"g53": (W55, 4.0, 288_000, "gates/m8/G53/hot", "G53/hot"),
        "strip": (W55, 8.0, 72_000, "gates/m8/G56/hot/strip8", "G56/hot/strip8"),
        "tall": (TALL, 4.0, 190_000, "gates/m8/G56/hot/tall", "G56/hot/tall"),
        "g51": (W55, None, 20_000, "gates/m8/G51/hot", "G51/hot")}


def new(name, seed):
    """The ideal tiling of the set's cell in the set's sampler, at beta 0."""
    periods, strip = SETS[name][:2]
    state = long_cell(*periods)
    return FastSampler(state, 0.0, seed=seed) if strip is None else FrontSampler(state, 0.0, seed=seed, seed_strip=strip)


def path(name, k):
    return STORE / SETS[name][4] / f"{k}.npz"


def make(job):
    name, k = job
    target = path(name, k)
    if target.exists():
        return k, None, 0.0
    t0 = time.time()
    s = new(name, f"{SETS[name][3]}/{k}")
    s.run(SETS[name][2])
    if s.verify() != s.energy:
        raise AssertionError(f"{name} {k}: the energy does not add up.")
    target.parent.mkdir(parents=True, exist_ok=True)
    temp = target.with_suffix(f".{os.getpid()}.tmp.npz")
    np.savez_compressed(temp, nb=s.nb, idx=s.idx, coord=s.coord)
    os.replace(temp, target)
    return k, s.energy, time.time() - t0


def load(name, k, sampler):
    """Put hot start k of the set into a sampler made on the same cell."""
    with np.load(path(name, k)) as z:
        sampler.nb[:], sampler.idx[:], sampler.coord[:] = z["nb"], z["idx"], z["coord"]
    sampler.energy = int(sampler._lib.qc_total_energy(sampler.n, sampler.nb, sampler.idx))
    return sampler


if __name__ == "__main__":
    name, workers = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 4
    probe = new(name, "probe")
    bound = R.lower_bound(R.ribbons(probe.faces(), probe.periods, probe.index_offset))
    print(f"{name}: {probe.n} vertices, {probe.n_tiles} tiles, energy {probe.energy}, ribbon bound {bound}, index {probe.idx.min()} to {probe.idx.max()}; "
          f"{STARTS} starts of {SETS[name][2]:,} sweeps", flush=True)
    if probe.energy != bound or probe.idx.min() < 1 or probe.idx.max() > 4:
        raise SystemExit("Not a tiling of the four-level model at its ribbon bound.")
    with Pool(workers) as pool:
        for k, energy, seconds in pool.imap_unordered(make, [(name, k) for k in range(STARTS)], chunksize=1):
            print(f"{name} {k}: " + ("kept" if energy is None else f"energy {energy}, {seconds:.0f} s"), flush=True)
