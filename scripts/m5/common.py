"""Helpers shared by the M5 scripts and tests: the cells, one chain, and its store.

A chain is one run of the compiled sampler (src/sampler/fast) at one temperature. Its series
are kept in ``data/m5/chains`` (not in git) under a name made from every setting, so a script
that is stopped by a restart of the machine picks up the finished chains when it is run again.
"""
import hashlib
import json
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")      # four worker processes, one thread each
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.lattice.approximant import make_approximant  # noqa: E402
from src.lattice.shift import half_turn  # noqa: E402
from src.sampler.fast import FastSampler  # noqa: E402

STORE = ROOT / "data" / "m5" / "chains"

# Tang and Jaric's cells (their Eqs. 6.7 and 6.9) and the two small ones with exact tables.
# Tiles: (P, Q). 304, 684 and 796 are 2 x 2 and 3 x 3 copies of the 76-tile cell and 2 x 2
# copies of the 199-tile cell (their Fig. 17).
CELLS = {11: (1, 1), 29: (2, 1), 76: (3, 2), 199: (5, 3), 521: (8, 5), 1364: (13, 8),
         3571: (21, 13), 304: (6, 4), 684: (9, 6), 796: (10, 6), 9349: (34, 21)}
BASIC = (76, 199, 521, 1364, 3571)
STRAIN_FAMILY = {76: 76, 304: 76, 684: 76, 199: 199, 796: 199, 521: 521, 1364: 1364, 3571: 3571}
N_MODES = 6      # the six shortest wave vectors of the cell (three stars of two at most)

_START = {}


def start_state(tiles, turned=False):
    """The ideal periodic tiling of the cell (lowest energy), or its half-turn image."""
    key = (tiles, turned)
    if key not in _START:
        state = make_approximant(*CELLS[tiles])
        _START[key] = half_turn(state) if turned else state
    return _START[key]


def chain_name(settings):
    text = json.dumps(settings, sort_keys=True)
    seed = str(settings["seed"]).replace("/", "-").replace("\\", "-")      # a text seed is no path; the hash keeps it
    return (f"N{settings['tiles']}_b{settings['beta']}_s{seed}_"
            f"{hashlib.sha256(text.encode()).hexdigest()[:10]}")


def run_chain(tiles, beta, seed, samples, every, discard, turned=False, hot_start=0,
              phason=True, schedule=None, store=True):
    """One chain. Returns a dict of arrays, one value per sample:

    E (total energy), W2 (width), flippable, index (mean vertex index), power (samples x
    N_MODES: |h~(q)|^2 of the interpolated surface for the shortest wave vectors), and the
    scalars q2 (N_MODES), area, n, seconds, counts.

    ``discard`` sweeps are run first at ``beta``; before them ``hot_start`` sweeps at beta = 0
    (a start from a random tiling) or, if ``schedule`` is given, its stretches
    [(beta, sweeps), ...] in order (the path by which a heating or cooling run got here).
    Then ``samples`` readings, ``every`` sweeps apart. ``phason=False`` reads the energy only.
    """
    settings = {"tiles": tiles, "beta": beta, "seed": seed, "samples": samples, "every": every,
                "discard": discard, "turned": turned, "hot_start": hot_start, "phason": phason,
                "schedule": schedule, "version": 1}
    path = STORE / (chain_name(settings) + ".npz")
    if store and path.exists():
        with np.load(path, allow_pickle=False) as data:
            return {k: data[k] for k in data.files}
    t0 = time.time()
    sampler = FastSampler(start_state(tiles, turned), 0.0 if hot_start else beta, seed=seed)
    if hot_start:
        sampler.run(hot_start)
    for b, sweeps in schedule or ():
        sampler.set_beta(b)
        sampler.run(sweeps)
    sampler.set_beta(beta)
    sampler.run(discard)
    modes = sampler.wavevectors(2)[:N_MODES]
    qs = [q for _, q in modes]
    energy = np.zeros(samples)
    width, flippable, index = np.zeros(samples), np.zeros(samples), np.zeros(samples)
    power = np.zeros((samples, N_MODES if phason else 0))
    for k in range(samples):
        sampler.run(every)
        energy[k] = sampler.energy
        if phason:
            width[k] = sampler.width()
            flippable[k] = sampler.flippable()
            index[k] = sampler.mean_index()
            power[k] = sampler.surface_powers(qs)
    sampler.verify()
    c = sampler.counts
    out = {"E": energy, "W2": width, "flippable": flippable, "index": index, "power": power,
           "q2": np.array([float(q @ q) for q in qs]), "area": np.array(sampler.area),
           "n": np.array(sampler.n), "seconds": np.array(time.time() - t0),
           "counts": np.array([c["ACCEPTED"], c["THERMAL"], c["NOT_THREEFOLD"], c["FORBIDDEN"]])}
    if store:
        STORE.mkdir(parents=True, exist_ok=True)
        temp = path.with_suffix(".tmp.npz")
        np.savez(temp, **out)
        temp.replace(path)
    return out


def run_chain_job(kwargs):
    return run_chain(**kwargs)


class Log:
    """Prints and keeps the lines of a record; ``line`` adds a pass/fail line."""

    def __init__(self):
        self.lines, self.passed, self.failed = [], 0, 0

    def say(self, text=""):
        print(text, flush=True)
        self.lines.append(text)

    def line(self, text, ok, detail=""):
        ok = bool(ok)
        self.passed += ok
        self.failed += not ok
        self.say(f"  [{'PASS' if ok else 'FAIL'}] {text}" + (f" :: {detail}" if detail else ""))
        return ok

    def save(self, path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text("\n".join(self.lines) + "\n")
