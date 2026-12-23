"""Helpers shared by the M6 scripts: one run from a plain description, and a store of runs.

A run is described by a dict of plain values (``spec``), so that it can be written into the
record, sent to a worker process and used as the key of the store. Finished runs are kept in
``data/m6/runs/<condition>.jsonl`` (not in git), one line per run; a script stopped by a
restart of the machine picks them up when it is run again.

Seeds. The seed of a run is the text "m6/<part>/<condition>/<number>"; the compiled sampler
hashes it into its two streams. Pilot runs use the part name "pilot", so no production run
shares a seed with a run that was looked at while the protocol was written.
"""
import json
import math
import os
import pickle
import sys
import time
from multiprocessing import Pool
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.m5.common import CELLS, Log, start_state  # noqa: E402,F401
from src.annealing import schedules as S  # noqa: E402
from src.annealing.runner import WindowCounter, anneal, disc_zone, make_sampler  # noqa: E402
from src.lattice.shift import state_key  # noqa: E402
from src.measures.torus import Torus  # noqa: E402
from src.sampler.fast import FastSampler  # noqa: E402

DATA = ROOT / "data" / "m6"
RUNS = DATA / "runs"
LOGS = ROOT / "docs" / "m6" / "logs"
SIZES = (76, 199, 521, 1364, 3571)
SET_SIZES = (29, 76, 199, 521, 1364, 3571)     # cells whose two sets of lowest states are listed
ODD_M = ((1, 0), (0, 1))                # the two shortest reciprocal vectors of the torus

_TORUS, _SETS, _COUNTER = {}, {}, {}


def hot_sweeps(tiles):
    """Sweeps at beta = 0 that make a start "hot": the slowest wave of a cell relaxes in
    about 0.08 sweeps per tile there (M5), so one sweep per tile is twelve of its times."""
    return max(200, tiles)


def torus(tiles):
    if tiles not in _TORUS:
        _TORUS[tiles] = Torus(start_state(tiles))
    return _TORUS[tiles]


_REDUCERS = {}


def quick_key(sampler):
    """A name of the sampler's state that is the same for all its shifted copies, computed on
    the arrays (several times faster than ``state_key`` of the M1 core, whose names it does
    not share). The faces are written relative to an anchor vertex, reduced by the periods
    and sorted; the anchors tried are the vertices of the rarest kind (index and set of edge
    directions), a choice that a shift cannot change. Two states have the same name exactly
    when one is a shifted copy of the other (tested against ``state_key``). Not to be used with
    pins or pores: they fix the frame, so there shifted copies are different states."""
    periods = sampler.periods
    if periods not in _REDUCERS:
        from src.lattice.state import PeriodReducer
        r = PeriodReducer(*periods)
        _REDUCERS[periods] = (r.c1, r.c2, np.array(r.b1, dtype=np.int64), np.array(r.b2, dtype=np.int64))
    c1, c2, b1, b2 = _REDUCERS[periods]
    t = sampler.tiles()
    base = sampler.coord[t[:, 0]].astype(np.int64)
    mask = ((sampler.nb >= 0) * (1 << np.arange(10))).sum(axis=1)
    kind = sampler.idx.astype(np.int64) * 1024 + mask
    values, counts = np.unique(kind, return_counts=True)
    rarest = int(values[np.lexsort((values, counts))[0]])
    best = None
    for a in np.nonzero(kind == rarest)[0]:
        v = sampler.coord[a].astype(np.int64)
        moved = base - v
        moved[:, 0] += v.sum()
        moved -= (moved[:, c1] // b1[c1])[:, None] * b1
        moved -= (moved[:, c2] // b2[c2])[:, None] * b2
        rows = np.column_stack([moved, t[:, 1], t[:, 2]])
        rows = rows[np.lexsort(rows.T[::-1])]
        key = rows.tobytes()
        if best is None or key < best:
            best = key
    return rarest, best


def free_plateau(sampler, limit=200000, stop_at_lowering=False):
    """Everything reached from the sampler's state by flips of cost 0.

    Returns (states, lowering, complete): ``states`` maps the name of each state to
    (energy-lowering flips it has, its arrays); ``lowering`` is the total number of lowering
    flips seen; ``complete`` is False if the listing stopped at ``limit`` states or, with
    ``stop_at_lowering``, at the first state that has a lowering flip. The sampler is left
    as it was found.
    """
    snap = sampler.snapshot()
    energy = sampler.energy

    def name():
        return quick_key(sampler)

    def arrays():
        return sampler.nb.copy(), sampler.idx.copy(), sampler.coord.copy()

    states = {name(): [0, arrays()]}
    stack = [next(iter(states))]
    lowering, complete = 0, True
    while stack:
        key = stack.pop()
        nb, idx, coord = states[key][1]
        for v in range(sampler.n):
            sampler.nb[:], sampler.idx[:], sampler.coord[:] = nb, idx, coord
            cost = sampler.flip_cost(v)
            if isinstance(cost, str):
                continue
            if cost < 0:
                states[key][0] += 1
                lowering += 1
            elif cost == 0:
                sampler.flip(v)
                k = name()
                if k not in states:
                    states[k] = [0, arrays()]
                    stack.append(k)
        if len(states) > limit or (stop_at_lowering and lowering):
            complete = False
            break
    sampler.restore(snap)
    sampler.energy = energy
    return states, lowering, complete


def way_down(sampler, extra, limit=100000):
    """Is a state of lower energy reached from the sampler's state without ever standing
    more than ``extra`` above its energy? Returns (found, states seen, complete): with
    found = False and complete = True the answer is a proven no. The sampler is left as it
    was found."""
    snap = sampler.snapshot()
    e0 = sampler.energy
    seen = {quick_key(sampler)}
    stack = [(sampler.nb.copy(), sampler.idx.copy(), sampler.coord.copy(), e0)]
    found = False
    while stack and not found and len(seen) <= limit:
        nb, idx, coord, e = stack.pop()
        for v in range(sampler.n):
            sampler.nb[:], sampler.idx[:], sampler.coord[:] = nb, idx, coord
            cost = sampler.flip_cost(v)
            if isinstance(cost, str):
                continue
            if e + cost < e0:
                found = True
                break
            if e + cost <= e0 + extra:
                sampler.flip(v)
                k = quick_key(sampler)
                if k not in seen:
                    seen.add(k)
                    stack.append((sampler.nb.copy(), sampler.idx.copy(), sampler.coord.copy(), e + cost))
    complete = found or not stack
    sampler.restore(snap)
    sampler.energy = e0
    return found, len(seen), complete


def lowest_sets(tiles):
    """Names of the lowest states of the cell reached by free flips from the ideal tiling
    (set "A") and from its half-turn image (set "B"). Listed once and kept on disk."""
    if tiles not in _SETS:
        path = DATA / f"lowest_sets_quick_{tiles}.pkl"
        if path.exists():
            _SETS[tiles] = pickle.loads(path.read_bytes())
        else:
            out = {}
            for label, turned in (("A", False), ("B", True)):
                states, lowering, complete = free_plateau(FastSampler(start_state(tiles, turned), 1.0))
                if lowering or not complete:
                    raise AssertionError("The lowest level has a lowering flip or is too large to list.")
                out[label] = frozenset(states)
            DATA.mkdir(parents=True, exist_ok=True)
            temp = path.with_suffix(f".{os.getpid()}.tmp")
            temp.write_bytes(pickle.dumps(out))
            temp.replace(path)
            _SETS[tiles] = out
    return _SETS[tiles]


def which_set(sampler, tiles):
    """"A", "B", or "other" for a sampler at the lowest energy; None above it or on a cell
    whose sets are not listed."""
    if sampler.energy != 2 or tiles not in SET_SIZES:
        return None
    key = quick_key(sampler)
    sets = lowest_sets(tiles)
    return "A" if key in sets["A"] else ("B" if key in sets["B"] else "other")


def observe(sampler, tiles, what):
    """One reading: the measures named in ``what``."""
    out = {"E": sampler.energy}
    if "W2" in what:
        out["W2"] = sampler.width()
    if "index" in what:
        out["index"] = sampler.mean_index()
    if "odd" in what:
        x = sampler.perp().mean(axis=0)
        out["odd"] = [float(torus(tiles).odd(x, m)) for m in ODD_M]
    if "outside" in what:
        if tiles not in _COUNTER:
            _COUNTER[tiles] = WindowCounter(sampler)
        out["outside"] = _COUNTER[tiles].outside(sampler)
    if "set" in what:
        out["set"] = which_set(sampler, tiles)
    return out


def build_schedule(stages):
    return S.Schedule("spec", tuple(S.Stage(math.inf if b == "inf" else float(b), int(n),
                                            None if h is None else (math.inf if h == "inf" else float(h)))
                                    for b, n, h in stages))


def stages_of(schedule):
    def b(x):
        return None if x is None else ("inf" if x == math.inf else x)
    return [[b(s.beta), s.sweeps, b(s.hot_beta)] for s in schedule.stages]


def one_run(spec):
    """Carry out one run. spec keys:

    tiles, seed (text), start ("hot" | "ideal" | "turned"), rule, target (default 2),
    disc (fraction of the vertices in the heated disc, or None),
    damage ([[beta, sweeps, hot_beta]]: stages run first, without watching the energy),
    stages ([[beta, sweeps, hot_beta]], "inf" for zero temperature): the schedule proper;
      the first-passage time is counted from its start,
    stop (True: the run ends at the flip that first reaches the target; for runs whose only
      result is that time),
    readings (attempt numbers from the start of the schedule), what (measures read at each),
    final (measures read at the end).
    """
    t0 = time.time()
    tiles = spec["tiles"]
    state = start_state(tiles, turned=spec.get("start") == "turned")
    sampler = make_sampler(state, spec["seed"], hot_sweeps=hot_sweeps(tiles) if spec.get("start", "hot") == "hot" else 0)
    rule = spec.get("rule", "metropolis")
    zone = disc_zone(sampler, spec["disc"]) if spec.get("disc") is not None else None
    what = spec.get("what", ())
    out = {}
    if spec.get("damage"):
        d = anneal(sampler, build_schedule(spec["damage"]), target=None, rule=rule, zone=zone)
        out["damage_energy"] = d["final_energy"]
        out["damage_attempts"] = d["attempts"]
    out["start_energy"] = sampler.energy
    schedule = build_schedule(spec["stages"])
    target = spec.get("target", 2)
    if spec.get("stop"):
        if len(schedule.stages) != 1 or schedule.stages[0].hot_beta is not None:
            raise ValueError("A run that stops at its first passage has one plain stage.")
        begin, moves = sampler.attempts, sampler.counts["ACCEPTED"]
        cap = schedule.boundaries(sampler.n)[0]
        hit = sampler.run_general(cap, betas=[schedule.stages[0].beta], rule=rule, target=target)
        out.update({"first_passage": sampler.attempts - begin if hit else None,
                    "first_passage_moves": sampler.counts["ACCEPTED"] - moves if hit else None,
                    "final_energy": sampler.energy, "attempts": cap, "stage_energy": [sampler.energy]})
    else:
        out.update(anneal(sampler, schedule, target=target, rule=rule, zone=zone,
                          readings=spec.get("readings", ()), observe=lambda s: observe(s, tiles, what)))
    sampler.verify()
    out["final"] = observe(sampler, tiles, spec.get("final", ()))
    out["by_delta"] = {str(k): v for k, v in sampler.accepted_by_delta.items()}
    out["seed"] = spec["seed"]
    out["n"] = sampler.n
    out["seconds"] = round(time.time() - t0, 3)
    return out


def rebuild(spec):
    """The sampler of a finished run, in its final state (the run is made again from its
    seed; runs are deterministic). Only for specs without ``stop``."""
    tiles = spec["tiles"]
    state = start_state(tiles, turned=spec.get("start") == "turned")
    sampler = make_sampler(state, spec["seed"], hot_sweeps=hot_sweeps(tiles) if spec.get("start", "hot") == "hot" else 0)
    zone = disc_zone(sampler, spec["disc"]) if spec.get("disc") is not None else None
    if spec.get("damage"):
        anneal(sampler, build_schedule(spec["damage"]), target=None, rule=spec.get("rule", "metropolis"), zone=zone)
    anneal(sampler, build_schedule(spec["stages"]), target=spec.get("target", 2), rule=spec.get("rule", "metropolis"), zone=zone)
    return sampler


STORE_PREFIX = ""       # "dry_" in a dry run of the analysis on pilot seeds


def run_condition(condition, specs, workers=4, log=None):
    """Run every spec (each with its own seed) and return the results in the order of the
    specs. Results already in the store are not run again."""
    RUNS.mkdir(parents=True, exist_ok=True)
    path = RUNS / f"{STORE_PREFIX}{condition}.jsonl"
    done = {}
    if path.exists():
        for line in path.read_text().splitlines():
            try:
                r = json.loads(line)
                done[r["seed"]] = r
            except json.JSONDecodeError:
                pass                              # a line cut off by a restart
    todo = [s for s in specs if s["seed"] not in done]
    if todo:
        t0 = time.time()
        with open(path, "a") as f, Pool(workers) as pool:
            for r in pool.imap_unordered(one_run, todo, chunksize=max(1, len(todo) // (workers * 8))):
                done[r["seed"]] = r
                f.write(json.dumps(r) + "\n")
                f.flush()
        if log:
            log.say(f"    [{condition}: {len(todo)} runs in {time.time() - t0:.0f} s]")
    return [done[s["seed"]] for s in specs]


def seeds(part, condition, count, first=0):
    return [f"m6/{part}/{condition}/{k}" for k in range(first, first + count)]


def healed(results):
    return sum(1 for r in results if r["final_energy"] == 2)
