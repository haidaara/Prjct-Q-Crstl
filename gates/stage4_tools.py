"""Shared by the stage 4 gates: stored jobs, chains in the M5 settings, combined values, z lines.

Rule of every z line (gates/protocols/stage4.md): |z| < 3.29, else one repeat with fresh seeds and
four times the chains at |z| < 2.58 (p > 0.01). A chi-square line: p > 0.001, repeat p > 0.01.

Amendment (gates thread, 23 December 2026, before any of the nine gates ran; found by ChatGPT's review
R3): chains are combined by the group rule of the revised error tool, without weights. Before, a zero
error of a frozen chain became 1e-300 and its weight 1/0. A group with a frozen chain is judged with its
scatter error. The flags of every group, and the groups with a frozen chain, go into the gate's record
("groups", written by `add_to_record`). Stored chains stay valid.

Amendments of 23 December 2026, 11:40 UTC (gates thread, after review R3; end of stage4.md; before any of
the nine gates ran). They replace the rule above:
- A z whose error comes from the scatter of R chains is judged by Student's law (`p_of_z`): R - 1 degrees
  of freedom against an exact number, Welch's rule (`Sum`) for a difference or a weighted sum of groups;
  p > 0.001, repeat p > 0.01.
- A sum of squared z's is judged by 20,000 resamples of the chains, centred (`fit_test`), with the
  chi-square p beside it.
- A line whose group is frozen, rare or short, or whose number is undefined, is UNJUDGED (`verdict`).
- Specific heat: a chain holds at least 4,000 energy times ("c short" if not), so `readings` lengthens a
  chain of 10,000 readings where M5's pilot asks for it (runner's choice: 4,800 pilot times).
"""
import hashlib
import json
import math
import os
import time
from typing import NamedTuple

os.environ["OMP_NUM_THREADS"] = os.environ["OPENBLAS_NUM_THREADS"] = "1"      # one thread per worker

import numpy as np
from scipy.stats import t as student

from common import P_LINE, P_REPEAT, RECORDS, ROOT
from scripts.m5.common import CELLS, start_state  # noqa: F401  (the gates take them from here)
from scripts.m5.production import load_times
from src.sampler import errors

DATA = ROOT / "data" / "gates"
Z_LINE, Z_REPEAT = 3.29, 2.58
BETAS = (0.0, 0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0, 2.25, 2.5, 3.0, 3.5, 4.0)


def pilot_time(tiles, beta, read):
    """The longer of ``read(row)`` over the rows of M5's pilot nearest in beta (beyond beta 4 the pilot at
    4). A supercell takes its times at beta 1 and otherwise those of the next larger basic cell."""
    times = load_times()
    cell = tiles if (tiles, 2.0) in times else min(n for n in (76, 199, 521, 1364, 3571) if n >= tiles)
    if (tiles, beta) in times:
        cell = tiles
    near = min(abs(b - beta) for b in BETAS if (cell, b) in times)
    return max(read(times[(cell, b)]) for b in BETAS if (cell, b) in times and abs(abs(b - beta) - near) < 1e-9)


def m5_times(tiles, beta):
    """(slowest correlation time, reading interval, sweeps to drop, sweeps at beta = 0 of a random
    start) by M5's rules, from its pilot."""
    times = load_times()
    slow = pilot_time(tiles, beta, lambda r: r["slowest"])
    hot = int(10 * times[(tiles, 0.0)]["slowest"]) if (tiles, 0.0) in times else int(0.8 * tiles)
    return slow, max(1, math.ceil(slow / 4)), max(2000, int(30 * slow)), max(200, hot)


def readings(tiles, beta):
    """Readings per chain at M5's interval: 10,000, or 4,800 energy times where that is longer."""
    every = m5_times(tiles, beta)[1]
    return max(10_000, math.ceil(4800 * pilot_time(tiles, beta, lambda r: r["taus"]["E"]["tau"]) / every))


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


class Mean(NamedTuple):
    """One quantity over independent chains."""
    value: float
    error: float                 # the larger of the scatter error and the chains' own errors
    trusted: int
    chains: int
    flags: list
    values: list                 # one per chain
    internal: float              # from the chains' own errors; 0 if a chain is frozen

    @property
    def why(self):
        """Reason not to judge a line on this quantity, or an empty string."""
        return ", ".join(f for f in self.flags if f in ("frozen", "rare", "short", "c short"))

    def times(self, factor):
        return self._replace(value=self.value * factor, error=self.error * abs(factor), internal=self.internal * abs(factor),
                             values=[v * factor for v in self.values])


def combine(values, own_errors=None, name="", trusted=None, flags=()):
    """`Mean` of one value per chain. With a frozen chain (own error 0) the error is the scatter error."""
    values, flags = [float(v) for v in values], list(flags)
    c, internal = errors.combine_runs(values), 0.0
    if own_errors is not None:
        own = [float(e) for e in own_errors]
        if min(own) > 0:
            internal = math.sqrt(math.fsum(e * e for e in own)) / len(own)
        elif "frozen" not in flags:
            flags.append("frozen")
    out = Mean(c["mean"], max(c["error"], internal), len(values) if trusted is None else trusted, len(values), flags, values, internal)
    GROUPS.append({"name": name, "trusted": out.trusted, "chains": out.chains, "flags": flags})
    return out


def mean_of(series_list, name="", slow=None):
    """`Mean` of one quantity over independent chains; ``slow``: its slowest time in readings."""
    c = errors.combine_series([np.asarray(x, float).tolist() for x in series_list], slow_time=slow)
    frozen = any(p["frozen"] for p in c["chains"])
    out = Mean(c["value"], c["error_scatter"] if frozen else c["error"], sum(p["trusted"] for p in c["chains"]), c["runs"],
               c["flags"], [p["mean"] for p in c["chains"]], 0.0 if frozen else c["error_internal"])
    GROUPS.append({"name": name, "trusted": out.trusted, "chains": out.chains, "flags": out.flags})
    return out


def heat_of(series_list, beta, tiles, name="", slow=None):
    """`Mean` of the specific heat by `errors.combine_specific_heat`; flag "c short" if the chains hold fewer
    than 4,000 energy times. ``trusted``: chains whose correlation time was found."""
    lists = [np.asarray(x, float).tolist() for x in series_list]
    c, taus = errors.combine_specific_heat(lists, beta, tiles, slow), [errors.tau_int(x) for x in lists]
    held = len(lists[0]) / float(np.mean([t["tau_int"] for t in taus]))
    out = Mean(c["value"], c["error"], sum(bool(t["ok"]) for t in taus), c["runs"], c["flags"] + (["c short"] if held < 4000 else []),
               [v for v, _ in c["chains"]], c["error_internal"] or 0.0)
    GROUPS.append({"name": name, "trusted": out.trusted, "chains": out.chains, "flags": out.flags})
    return out


def p_of_z(z, dof):
    """Two-sided probability of a z whose error has ``dof`` degrees of freedom."""
    return float(2 * student.sf(abs(z), dof))


class Sum:
    """constant + sum of weight x `Mean`, groups independent: value, error, Welch's degrees of freedom."""

    def __init__(self, terms, constant=0.0):
        self.terms = list(terms)
        parts = [(w * m.error) ** 2 for w, m in self.terms]
        self.value = constant + math.fsum(w * m.value for w, m in self.terms)
        self.error = math.sqrt(math.fsum(parts))
        self.dof = self.error ** 4 / math.fsum(p * p / (m.chains - 1) for p, (_, m) in zip(parts, self.terms)) if self.error else 1.0
        self.z = self.value / self.error if self.error else math.nan
        self.p = p_of_z(self.z, self.dof)
        self.why = ", ".join(sorted({m.why for _, m in self.terms} - {""}))
        self.trusted = min((m.trusted / m.chains, m.trusted, m.chains) for _, m in self.terms)[1:]

    def __str__(self):
        return f"z {self.z:+.2f}, p {self.p:.3g} on {self.dof:.0f}; at least {self.trusted[0]} of {self.trusted[1]} chains trusted"


def redraw(m, rng, count=20_000):
    """(means, errors) of ``count`` centred resamples of the chains of a `Mean`."""
    v = np.array(m.values)
    x = (v - v.mean())[rng.integers(0, len(v), (count, len(v)))]
    return x.mean(axis=1), np.maximum(np.maximum(x.std(axis=1, ddof=1) / math.sqrt(len(v)), m.internal), 1e-3 * m.error)


def sum_test(sums, name="sums"):
    """(sum of z^2, its p from resampled chains) of several `Sum`s that share no chains."""
    rng, total = np.random.default_rng(int.from_bytes(name.encode()[:16], "big")), 0.0
    for s in sums:
        value = variance = 0.0
        for w, m in s.terms:
            x, e = redraw(m, rng)
            value, variance = value + w * x, variance + (w * e) ** 2
        total = total + value ** 2 / variance
    seen = sum(s.z ** 2 for s in sums)
    return seen, float((1 + (total >= seen).sum()) / (1 + len(total)))


def fit_test(design, groups, name="fit"):
    """Weighted least squares of the groups' means on the columns of ``design``: parameters as `Sum`s,
    chi-square, degrees of freedom, its p from the law and from resampled chains (None without freedom)."""
    a, y, e = np.array(design, float), np.array([g.value for g in groups]), np.array([g.error for g in groups])

    def solve(y, e):
        """chi-square of rows of data ``y`` with errors ``e`` (count x points)."""
        w = 1 / e ** 2
        normal = np.einsum("ki,nk,kj->nij", a, w, a)
        par = np.linalg.solve(normal, np.einsum("ki,nk,nk->ni", a, w, y)[:, :, None])[:, :, 0]
        return (w * (y - par @ a.T) ** 2).sum(axis=1)

    w = 1 / e ** 2
    take = np.linalg.solve((a.T * w) @ a, a.T * w)               # parameters = take @ y
    out = {"parameters": [Sum(zip(row, groups)) for row in take], "chi2": float(solve(y[None], e[None])[0]), "dof": len(y) - a.shape[1]}
    if out["dof"] < 1:
        return out | {"p_chi2": None, "p": math.nan}
    rng = np.random.default_rng(int.from_bytes(name.encode()[:16], "big"))
    drawn = [redraw(g, rng) for g in groups]
    chi2 = solve(np.stack([d[0] for d in drawn], axis=1), np.stack([d[1] for d in drawn], axis=1))
    return out | {"p_chi2": errors.chi2_probability(out["chi2"], out["dof"]), "p": float((1 + (chi2 >= out["chi2"]).sum()) / (1 + len(chi2)))}


def fit_text(f):
    if not f["dof"]:
        return "no degree of freedom"
    return f"chi2 {f['chi2']:.1f} on {f['dof']}, p {f['p']:.3g} (resampled chains; chi-square law {f['p_chi2']:.3g})"


def why_of(groups):
    return ", ".join(sorted({g.why for g in groups} - {""}))


def rejected(p, why=""):
    """First run of a line: does it ask for the repeat?"""
    return not why and p <= P_LINE


def verdict(gate, name, p, detail, why="", again=None):
    """Judge one line. ``again``: (p, detail, why) of its repeat. Returns True, False or None (unjudged)."""
    if not why and rejected(p) and again:
        p2, more, why = again
        detail += "; REPEAT " + more
        ok = p2 > P_REPEAT
        p = p2
    else:
        ok = p > P_LINE
    if why or not math.isfinite(p):
        gate.unjudged(name, why or "no number to judge", detail)
        return None
    gate.line(name, ok, detail)
    return bool(ok)


def add_to_record(gate_id, **extra):
    path = RECORDS / f"{gate_id}.json"
    rec = json.loads(path.read_text())
    rec.update(extra)
    if GROUPS:
        rec["groups"] = GROUPS
    path.write_text(json.dumps(rec, indent=1, default=lambda x: x.tolist() if hasattr(x, "tolist") else str(x)))
