"""Shared by the stage 4 gates: stored jobs, chains in the M5 settings, combined values, z lines.

Rule of every z line (gates/protocols/stage4.md): |z| < 3.29, else one repeat with fresh seeds and
four times the chains at |z| < 2.58 (p > 0.01). A chi-square line: p > 0.001, repeat p > 0.01.

Amendment (gates thread, 23 December 2026, before any of the nine gates ran; found by ChatGPT's review
R3): chains are combined by the group rule of the revised error tool, without weights. Before, a zero
error of a frozen chain became 1e-300 and its weight 1/0. A group with a frozen chain is judged with its
scatter error. The flags of every group, and the groups with a frozen chain, go into the gate's record
("groups", written by `add_to_record`). Stored chains stay valid.
"""
import hashlib
import json
import math
import os
import time

os.environ["OMP_NUM_THREADS"] = os.environ["OPENBLAS_NUM_THREADS"] = "1"      # one thread per worker

import numpy as np

from common import RECORDS, ROOT
from scripts.m5.common import CELLS, start_state  # noqa: F401  (the gates take them from here)
from scripts.m5.production import load_times
from src.sampler import errors

DATA = ROOT / "data" / "gates"
Z_LINE, Z_REPEAT = 3.29, 2.58
BETAS = (0.0, 0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0, 2.25, 2.5, 3.0, 3.5, 4.0)


def m5_times(tiles, beta):
    """(slowest correlation time, reading interval, sweeps to drop, sweeps at beta = 0 of a random
    start) by M5's rules, from its pilot at the nearest beta of its grid (the longer of two at the
    same distance; beyond beta 4 the pilot at 4). A supercell takes its times at beta 1 and otherwise
    those of the next larger basic cell."""
    times = load_times()
    cell = tiles if (tiles, 2.0) in times else min(n for n in (76, 199, 521, 1364, 3571) if n >= tiles)
    near = min(abs(b - beta) for b in BETAS if (cell, b) in times)
    slow = max(times[(cell, b)]["slowest"] for b in BETAS
               if (cell, b) in times and abs(abs(b - beta) - near) < 1e-9)
    hot = max(200, int(10 * times[(cell, 0.0)]["slowest"]))
    return slow, max(1, math.ceil(slow / 4)), max(2000, int(30 * slow)), hot


def stored(gate, work, job):
    """The arrays of ``work(job)``, kept in data/gates/<gate> under the job's own name, so that a run
    that is cut is picked up again."""
    text = json.dumps(job, sort_keys=True)
    path = DATA / gate / f"{hashlib.sha256(text.encode()).hexdigest()[:20]}.npz"
    if path.exists():
        with np.load(path, allow_pickle=False) as data:
            return {k: data[k] for k in data.files}
    out = work(**job)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(f".{os.getpid()}.tmp.npz")
    np.savez(temp, **out)
    temp.replace(path)
    return {k: np.asarray(v) for k, v in out.items()}


def _call(args):
    gate, work, index, job = args
    return index, stored(gate, work, job)


def run_jobs(pool, gate, work, jobs, cost=None):
    """Results of all jobs, in their order. The dearest jobs start first."""
    t0, out, shown = time.time(), [None] * len(jobs), 0
    order = sorted(range(len(jobs)), key=lambda i: -(cost(jobs[i]) if cost else 0))
    for done, (i, result) in enumerate(pool.imap_unordered(_call, [(gate, work, i, jobs[i]) for i in order]), 1):
        out[i] = result
        if time.time() - shown > 60 or done == len(jobs):
            shown = time.time()
            print(f"  {gate}: {done} of {len(jobs)} jobs, {time.time() - t0:.0f} s", flush=True)
    return out


GROUPS = []                      # {"name", "frozen_chains", "flags"} of every group combined in this process


def combine(values, own_errors=None, name=""):
    """(plain mean, error) of independent chains. The error is the larger of the scatter error and
    sqrt(sum of the squared own errors) / R; with a frozen chain (own error 0) it is the scatter error."""
    values = [float(v) for v in values]
    c = errors.combine_runs(values)
    if own_errors is None:
        return c["mean"], c["error"]
    own = [float(e) for e in own_errors]
    frozen = sum(e <= 0 for e in own)
    if frozen:
        GROUPS.append({"name": name, "frozen_chains": frozen, "flags": ["frozen"]})
        return c["mean"], c["error"]
    return c["mean"], max(c["error"], math.sqrt(math.fsum(e * e for e in own)) / len(own))


def mean_of(series_list, name=""):
    """(mean, error, number of trusted chains) of one quantity over independent chains."""
    c = errors.combine_series([np.asarray(x, float).tolist() for x in series_list])
    frozen = sum(p["frozen"] for p in c["chains"])
    GROUPS.append({"name": name, "frozen_chains": frozen, "flags": c["flags"]})
    return c["value"], c["error_scatter"] if frozen else c["error"], sum(p["trusted"] for p in c["chains"])


def z_of(a, ea, b, eb):
    return (a - b) / math.hypot(ea, eb)


def add_to_record(gate_id, **extra):
    path = RECORDS / f"{gate_id}.json"
    rec = json.loads(path.read_text())
    rec.update(extra)
    if GROUPS:
        rec["groups"] = GROUPS
    path.write_text(json.dumps(rec, indent=1))
