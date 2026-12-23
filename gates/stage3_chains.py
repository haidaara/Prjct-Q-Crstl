"""Shared by G24 and G27: exact values of the G18 fixtures and energy chains on them.

``exact_values(fixture, beta)`` (cached): from the exact table, in sweeps, the integrated
correlation time of the energy and of the other read quantities, the slowest relaxation time
of the chain, and the exact means. ``chain(...)``: one run read every ``every`` sweeps.
"""
import json
import math

import numpy as np

import g18_exact_counts as G
from src.lattice.shift import mean_index
from src.sampler.exact import exact_tau_int
from src.sampler.fast import FastSampler
from src.sampler.fast.open import OpenSampler
from src.sampler.metropolis import MetropolisSampler
from src.sampler.rejection_free import RejectionFreeSampler

FIXTURES = ("cell11", "cell29", "patch36", "pore29", "pin29")
_STATE = {}


def start(fixture):
    if fixture not in _STATE:
        _STATE[fixture] = G.build(fixture)
    return _STATE[fixture]


def exact_values(fixture, beta):
    path = G.CACHE / f"stage3_{fixture}_{beta}.json"
    if path.exists():
        return json.loads(path.read_text())
    lst = G.listing(fixture)
    n, tiles = lst.n_vertices, lst.n_tiles
    values = {"energy": [e / tiles for e in lst.energies],
              "flippable": [float(lst.flippable(i)) for i in range(len(lst))],
              "index": [mean_index(lst.state(i)) for i in range(len(lst))]}
    out = {"n": n, "tiles": tiles, "tau_slow": G.relaxation_attempts(lst, beta, "metropolis") / n,
           "c": beta * beta * lst.energy_variance(beta) / tiles, "tau": {},
           "move_rate": lst.mean([1 - row[i] for i, row in enumerate(G.rows(lst, beta, "metropolis"))], beta)}
    for name, v in values.items():
        out[name] = lst.mean(v, beta)
        # the correlation time of the mean index is close to tau_slow and sets no length
        if name != "index":
            out["tau"][name] = exact_tau_int(lst, beta, v, tolerance=1e-9)[0]
    G.CACHE.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(f".{fixture}.tmp")
    temp.write_text(json.dumps(out))
    temp.replace(path)
    return out


def chain(fixture, beta, seed, samples, every, discard, kind="fast", energy_only=False):
    """dict of series: "energy" (total), and unless ``energy_only`` "flippable" and "index".
    ``kind``: "fast" (compiled, plain attempts), "py_metropolis", or "py_rf" (Python
    rejection-free, mean clock: one entry per move, with "weights")."""
    state = start(fixture)
    if kind == "py_rf":
        s = RejectionFreeSampler(state.copy(), G.FOUR, beta, seed=seed, clock="mean")
        for _ in range(discard):
            s.step()
        energy, weights = np.empty(samples), np.empty(samples)
        for k in range(samples):
            energy[k] = s.energy                  # the weight of a step belongs to the state it leaves
            weights[k] = s.step()[1]
        return {"energy": energy, "weights": weights}
    if kind == "py_metropolis":
        s = MetropolisSampler(state.copy(), G.FOUR, beta, seed=seed)
        run, flips, index = s.run, s.state.count_flippable, lambda: mean_index(s.state)
    elif fixture in G.PERIODIC_CLEAN:
        s = FastSampler(state, beta, seed=seed)
        run, flips, index = s.run, s.flippable, s.mean_index
    else:
        s = OpenSampler(state, beta, seed=seed)
        run, flips, index = (lambda sweeps: s.run_plain(sweeps * s.n)), (lambda: int(s._count.sum())), (lambda: float(s.idx.mean()))
    run(discard)
    out = {"energy": np.empty(samples)}
    if not energy_only:
        out.update(flippable=np.empty(samples), index=np.empty(samples))
    for k in range(samples):
        run(every)
        out["energy"][k] = s.energy
        if not energy_only:
            out["flippable"][k] = flips()
            out["index"][k] = index()
    s.verify()
    return out


def sweeps_of(tau, times):
    return math.ceil(times * tau)
