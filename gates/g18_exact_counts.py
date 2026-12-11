"""G18. Every sampler and rule against the exact table, state by state.

Fixtures (every state listed by following flips; Listing of src/sampler/exact.py):
  cell11   the 11-tile cell (20 states), periodic, states named up to zero-sum shifts
  cell29   the 29-tile cell (13,888 states), the same
  patch36  the 36-tile patch of the reference tiling (fixed outline; 3,930 states)
  pore29   29-tile cell with the three tiles of one hexagon removed (M7 exact_small)
  pin29    the same three tiles pinned (M7 exact_small)
  On pore29 and pin29 a state is named by its ABSOLUTE faces (reduced by the periods): a pore
  or a pin breaks the shift symmetry (Independent review of M7, F1: names up to shifts merge
  states there). The listing is made with that name.
Samplers and rules:
  fast            compiled plain Metropolis (periodic cells only)
  fast_general    compiled general form, Metropolis rule
  fast_heat_bath  compiled general form, heat-bath rule
  fast_zones      compiled general form, two zones (slot parity) at beta and beta/4; tested
                  attempt by attempt against the exact law of the next outcome given the state
                  (outcome = refused kind, or accepted with energy change d in zone z): the
                  zone sits on a vertex slot, which the state names do not carry
  open_plain      compiled open kernel, attempt by attempt (Metropolis)
  open_heat_bath  compiled open kernel with rule "heat_bath", attempt by attempt
  open_rf         compiled open kernel, rejection-free (moves, and the waits between them)
  py_metropolis   Python Metropolis
  py_rf_geometric Python rejection-free, geometric clock (moves, and the waits)
  py_rf_mean      Python rejection-free, mean clock (moves, and weight = 1/Q exactly)
Lines (fixed before the run; statistics under rule 4: p > 0.001, else one repeat with fresh
seeds and four times the data at p > 0.01):
  T  transitions at beta 0.5 and 2: grouped chi-square of the observed (state -> state)
     counts against the rows of the exact table (src/sampler/errors.grouped_chi2: one group per
     visited state). Rejection-free kernels: rows without the diagonal, renormalised; the wait
     of the geometric clocks: sum of (wait - 1/Q) against its standard deviation (z test).
     Any transition the table does not allow fails at once.
  L  level occupations at beta 0, 0.5, 1, 2, 4: samples spaced by five exact relaxation times
     (ten for heat bath), 1,500 samples (Python: 400; Python Metropolis at most 4e7 attempts,
     at least 60 samples), chi-square against the exact level probabilities; the mean clock:
     weighted mean energy against the exact mean (z test). Any sampled state not in the list
     fails at once.
Sources: Newman-Barkema Sec. 1.3 and 3.7 (test against exact enumeration first).
AMENDMENT 1 (after the first run, log first-runs/G18-run1.log; before the rerun of the lines it
touches): the mean-clock L lines paired step()'s weight with the state arrived at, but the weight
belongs to the state left (rejection_free.step docstring). Fixed in task_levels; the 25 L lines
of py_rf_mean are rerun with gates/g18_amend1.py and replace their first-run lines in G18.json.
"""
import math
import os
import pickle
import random
import sys
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spl

from common import Gate, P_LINE, P_REPEAT, ROOT
import src.sampler.exact as exact
from src.energy.matching_rules import MatchingRuleEnergy
from src.lattice.approximant import make_approximant
from src.lattice.shift import state_key
from src.sampler import errors
from src.sampler.fast import FastSampler, acceptance_table
from src.sampler.fast.open import OpenSampler
from src.sampler.metropolis import MetropolisSampler
from src.sampler.rejection_free import RejectionFreeSampler

sys.path.insert(0, str(ROOT))
FOUR = MatchingRuleEnergy.four_level()
CACHE = Path(os.environ.get("GATES_CACHE", "/tmp/gates_cache"))
PERIODIC_CLEAN = ("cell11", "cell29")
KINDS = {"cell11": ["fast", "fast_general", "fast_heat_bath", "fast_zones", "open_plain", "open_heat_bath",
                    "open_rf", "py_metropolis", "py_rf_geometric", "py_rf_mean"]}
KINDS["cell29"] = KINDS["cell11"]
for f in ("patch36", "pore29", "pin29"):
    KINDS[f] = ["open_plain", "open_heat_bath", "open_rf", "py_metropolis", "py_rf_geometric", "py_rf_mean"]


def absolute_key(state):
    return tuple(sorted(state.faces))


def keyer(fixture):
    return state_key if fixture in PERIODIC_CLEAN or fixture == "patch36" else absolute_key


def build(fixture):
    if fixture == "cell11":
        return make_approximant(1, 1)
    if fixture == "cell29":
        return make_approximant(2, 1)
    if fixture == "patch36":
        from scripts.m4.common import reference_patch
        return reference_patch(3.0)
    from scripts.m7.exact_small import systems
    named = dict(systems())
    return named["pore: one hexagon (3 tiles) removed" if fixture == "pore29" else "pin: the same 3 tiles pinned"].copy()


_LISTINGS = {}


def listing(fixture):
    if fixture in _LISTINGS:
        return _LISTINGS[fixture]
    path = CACHE / f"G18_{fixture}.pkl"
    if path.exists():
        _LISTINGS[fixture] = pickle.loads(path.read_bytes())
        return _LISTINGS[fixture]
    saved = exact.state_key
    exact.state_key = keyer(fixture)
    try:
        out = exact.list_states(build(fixture), FOUR)
    finally:
        exact.state_key = saved
    CACHE.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(pickle.dumps(out))
    tmp.replace(path)
    _LISTINGS[fixture] = out
    return out


def acceptance(rule, beta, d):
    if rule == "heat_bath":
        if beta == math.inf:
            return 1.0 if d < 0 else (0.5 if d == 0 else 0.0)
        x = beta * d
        return 1.0 / (1.0 + math.exp(x)) if x < 700 else 0.0
    return 1.0 if d <= 0 else math.exp(-beta * d)


def rows(lst, beta, rule):
    n = lst.n_vertices
    out = []
    for i in range(len(lst)):
        row = {}
        for j, (k, d) in lst.targets(i).items():
            if j != i:
                row[j] = k * acceptance(rule, beta, d) / n
        row[i] = 1.0 - math.fsum(row.values())
        out.append(row)
    return out


def relaxation_attempts(lst, beta, rule):
    """Slowest relaxation time (attempts) of the exact chain, from the symmetrised matrix."""
    r = rows(lst, beta, rule)
    p = np.array(lst.probabilities(beta))
    s = np.sqrt(p)
    i_, j_, v_ = [], [], []
    for i, row in enumerate(r):
        for j, q in row.items():
            i_.append(i)
            j_.append(j)
            v_.append(s[i] * q / s[j])
    m = sp.csr_matrix((v_, (i_, j_)), shape=(len(r), len(r)))
    m = (m + m.T) / 2
    if len(r) < 400:
        w = np.linalg.eigvalsh(m.toarray())
    else:
        w = np.concatenate([spl.eigsh(m, k=3, which="LA", return_eigenvectors=False, tol=1e-10),
                            spl.eigsh(m, k=2, which="SA", return_eigenvectors=False, tol=1e-10)])
    w = sorted(abs(x) for x in w)
    lam = w[-2]
    return -1.0 / math.log(lam) if 0 < lam < 1 else 1.0


# ---------------------------------------------------------------- samplers
class Run:
    def __init__(self, fixture, kind, beta, seed):
        self.fixture, self.kind, self.beta = fixture, kind, beta
        self.key = keyer(fixture)
        st = build(fixture)
        self.rule = "heat_bath" if "heat_bath" in kind else "metropolis"
        if kind == "fast":
            self.s = FastSampler(st, beta, seed=seed)
        elif kind.startswith("fast"):
            self.s = FastSampler(st, beta, seed=seed)
            self.zone = np.arange(self.s.n, dtype=np.int32) % 2
            self.betas = [beta, beta / 4]
        elif kind.startswith("open"):
            self.s = OpenSampler(st, beta, seed=seed, rule=self.rule)
        elif kind == "py_metropolis":
            self.s = MetropolisSampler(st, FOUR, beta, seed=seed)
        else:
            self.s = RejectionFreeSampler(st, FOUR, beta, seed=seed, clock=kind.split("_")[-1])
        self.n = st.n_vertices

    def name(self):
        k = self.kind
        if k.startswith("py"):
            return self.key(self.s.state)
        return self.key(self.s.to_state())

    def accepted(self):
        k, s = self.kind, self.s
        if k.startswith("fast"):
            return s.counts["ACCEPTED"]
        if k.startswith("open"):
            return s.moves
        if k == "py_metropolis":
            return s.counts["ACCEPTED"]
        return s.moves

    def attempt(self):
        """One attempt (plain kinds). True if the state changed (a move was accepted)."""
        k, s = self.kind, self.s
        before = self.accepted()
        if k == "fast":
            s.run_attempts(1)
        elif k == "fast_general":
            s.run_general(1)
        elif k == "fast_heat_bath":
            s.run_general(1, rule="heat_bath")
        elif k == "fast_zones":
            s.run_general(1, betas=self.betas, zone=self.zone)
        elif k in ("open_plain", "open_heat_bath"):
            s.run_plain(1)
        elif k == "py_metropolis":
            s.step()
        return self.accepted() != before

    def move(self):
        """One move (rejection-free kinds): returns (attempts waited, weight)."""
        k, s = self.kind, self.s
        if k == "open_rf":
            t0, m0 = s.time, s.moves
            while s.moves == m0:
                s.advance(1)
            return s.time - t0, None
        t0 = s.time
        out = s.step()
        return (s.time - t0 if k == "py_rf_geometric" else None), out[1]

    def advance(self, attempts):
        k, s = self.kind, self.s
        if k == "fast":
            s.run_attempts(attempts)
        elif k == "fast_general":
            s.run_general(attempts)
        elif k == "fast_heat_bath":
            s.run_general(attempts, rule="heat_bath")
        elif k in ("open_plain", "open_heat_bath"):
            s.run_plain(attempts)
        elif k == "open_rf":
            s.advance(attempts)
        elif k == "py_metropolis":
            for _ in range(attempts):
                s.step()
        elif k == "py_rf_geometric":
            s.advance(attempts)

    def energy(self):
        return int(self.s.energy)


def task_transitions(args):
    fixture, kind, beta, seed, scale = args
    lst = listing(fixture)
    r = Run(fixture, kind, beta, seed)
    table = rows(lst, beta, r.rule)
    here = lst.index.get(r.name())
    seen, visits, unknown = Counter(), Counter(), 0
    wait_sum = wait_exp = wait_var = 0.0
    weight_bad = 0
    rf = kind in ("open_rf", "py_rf_geometric", "py_rf_mean")
    plain_steps = int((60_000 if kind.startswith("py") else 150_000) * scale)
    rf_steps = int((15_000 if kind.startswith("py") else 30_000) * scale)
    if kind == "fast_zones":
        return task_zones(r, lst, plain_steps)
    for _ in range(rf_steps if rf else plain_steps):
        if rf:
            q = 1.0 - table[here][here]
            wait, weight = r.move()
            if wait is not None:
                wait_sum += wait
                wait_exp += 1.0 / q
                wait_var += (1.0 - q) / (q * q)
            if weight is not None and kind == "py_rf_mean" and abs(weight - 1.0 / q) > 1e-9 * (1.0 / q):
                weight_bad += 1
            there = lst.index.get(r.name())
        else:
            there = lst.index.get(r.name()) if r.attempt() else here
        if there is None or here is None:
            unknown += 1
            break
        seen[(here, there)] += 1
        visits[here] += 1
        here = there
    groups, impossible = [], 0
    for (i, j) in seen:
        if j not in table[i] or (rf and i == j):
            impossible += 1
    for i, n in visits.items():
        q = 1.0 - table[i][i]
        obs, exp_ = [], []
        for j, p in table[i].items():
            if rf:
                if j == i:
                    continue
                p = p / q
            obs.append(seen.get((i, j), 0))
            exp_.append(n * p)
        groups.append((obs, exp_))
    chi2, dof, prob = errors.grouped_chi2(groups)
    z = (wait_sum - wait_exp) / math.sqrt(wait_var) if wait_var > 0 else 0.0
    p_wait = math.erfc(abs(z) / math.sqrt(2)) if wait_var > 0 else 1.0
    return {"chi2": chi2, "dof": dof, "p": prob, "visited": len(visits), "unknown": unknown,
            "impossible": impossible, "p_wait": p_wait, "z_wait": z, "weight_bad": weight_bad}


def task_zones(r, lst, steps):
    """Fast zones: per attempt, the exact law of the outcome given the state (by flip_cost)."""
    s = r.s
    tables = [acceptance_table(b) for b in r.betas]
    expected, observed = Counter(), Counter()
    for _ in range(steps):
        costs = [s.flip_cost(slot) for slot in range(s.n)]
        for slot, c in enumerate(costs):
            if isinstance(c, str):
                expected[c] += 1.0 / s.n
            else:
                a = tables[r.zone[slot]][c + 12]
                expected[("acc", int(r.zone[slot]), c)] += a / s.n
                expected[("rej", int(r.zone[slot]), c)] += (1.0 - a) / s.n
        before = dict(s.counts)
        e0, coord0 = s.energy, s.coord.copy()
        s.run_general(1, betas=r.betas, zone=r.zone)
        after = s.counts
        kind = next(k for k in after if after[k] != before[k])
        if kind == "ACCEPTED":
            changed = np.nonzero((s.coord != coord0).any(axis=1))[0]
            slot = int(changed[0]) if len(changed) else -1
            observed[("acc", int(r.zone[slot]), s.energy - e0)] += 1
        elif kind == "THERMAL":
            # the zone and cost of a refused move are not reported; pool them by energy change only
            observed["THERMAL"] += 1
        else:
            observed[kind] += 1
    pooled_exp = Counter()
    for k, v in expected.items():
        pooled_exp["THERMAL" if isinstance(k, tuple) and k[0] == "rej" else k] += v
    keys = sorted(set(pooled_exp) | set(observed), key=str)
    if any(pooled_exp.get(k, 0) == 0 and observed.get(k, 0) > 0 for k in keys):
        return {"chi2": math.inf, "dof": 0, "p": 0.0, "visited": 0, "unknown": 0, "impossible": 1,
                "p_wait": 1.0, "z_wait": 0.0, "weight_bad": 0}
    chi2, dof, prob = errors.pooled_chi2([observed.get(k, 0) for k in keys], [pooled_exp.get(k, 0) for k in keys])
    return {"chi2": chi2, "dof": dof, "p": prob, "visited": len(keys), "unknown": 0, "impossible": 0,
            "p_wait": 1.0, "z_wait": 0.0, "weight_bad": 0}


def task_levels(args):
    fixture, kind, beta, seed, scale = args
    lst = listing(fixture)
    r = Run(fixture, kind, beta, seed)
    if kind == "py_rf_mean":
        values, weights, unknown = [], [], 0
        for _ in range(2_000):
            r.move()
        for _ in range(int(40_000 * scale)):
            # amendment 1: the weight step() returns belongs to the state it LEAVES, so the state
            # is named before the move (the first run named the state arrived at)
            i = lst.index.get(r.name())
            if i is None:
                unknown += 1
                break
            _, w = r.move()
            values.append(lst.energies[i])
            weights.append(w)
        mean, error = errors.weighted_mean(values, weights, n_blocks=40)
        exact_mean = lst.mean_energy(beta)
        z = (mean - exact_mean) / error if error > 0 else 0.0
        return {"p": math.erfc(abs(z) / math.sqrt(2)), "unknown": unknown, "detail": f"{mean:.4f}({error:.4f}) vs {exact_mean:.4f}"}
    tau = relaxation_attempts(lst, beta, r.rule)
    spacing = max(r.n, int(math.ceil((10 if r.rule == "heat_bath" else 5) * tau)))
    samples = 1500 if not kind.startswith("py") else 400
    if kind == "py_metropolis":      # Python attempts cost ~8 microseconds: at most ~4e7 per line
        samples = max(60, min(400, int(4e7 / spacing)))
    samples = int(samples * scale)
    r.advance(20 * spacing)
    counts, unknown = Counter(), 0
    for _ in range(samples):
        r.advance(spacing)
        i = lst.index.get(r.name())
        if i is None:
            unknown += 1
            break
        counts[lst.energies[i]] += 1
    probs = lst.level_probabilities(beta)
    keys = sorted(probs)
    extra = sum(v for e, v in counts.items() if e not in probs)
    chi2, dof, p = errors.pooled_chi2([counts.get(e, 0) for e in keys], [samples * probs[e] for e in keys])
    return {"p": p if not extra else 0.0, "unknown": unknown,
            "detail": f"chi2 {chi2:.1f}/{dof}, spacing {spacing} attempts (tau {tau:.0f}), samples {samples}"}


def with_repeat(pool, task, jobs):
    """Run jobs; a job whose p fails rule 4 is repeated once with fresh seeds and 4x the data."""
    first = pool.map(task, jobs, chunksize=1)
    out = []
    redo = [k for k, res in enumerate(first) if min(res["p"], res.get("p_wait", 1.0)) <= P_LINE]
    second = pool.map(task, [jobs[k][:3] + ((jobs[k][3], "repeat"), 4) for k in redo], chunksize=1) if redo else []
    again = dict(zip(redo, second))
    for k, res in enumerate(first):
        hard = res["unknown"] or res.get("impossible") or res.get("weight_bad")
        if k in again:
            r2 = again[k]
            hard = hard or r2["unknown"] or r2.get("impossible") or r2.get("weight_bad")
            ok = not hard and min(r2["p"], r2.get("p_wait", 1.0)) > P_REPEAT
            out.append((jobs[k], res, r2, ok))
        else:
            out.append((jobs[k], res, None, not hard))
    return out


if __name__ == "__main__":
    gate = Gate("G18", "Every sampler and rule against the exact table, state by state")
    fixtures = ["cell11", "cell29", "patch36", "pore29", "pin29"]
    for f in fixtures:
        lst = listing(f)
        print(f"{f}: {len(lst)} states, levels {lst.levels()}", flush=True)
    sizes = {f: len(listing(f)) for f in fixtures}
    gate.line("fixtures listed", True, f"states per fixture {sizes} (pore29 and pin29 named by absolute faces)")
    t_jobs = [(f, k, b, ("G18T", f, k, b), 1) for f in fixtures for k in KINDS[f] for b in (0.5, 2.0)]
    l_jobs = [(f, k, b, ("G18L", f, k, b), 1) for f in fixtures for k in KINDS[f] if k != "fast_zones"
              for b in (0.0, 0.5, 1.0, 2.0, 4.0)]
    with Pool(4) as pool:
        t_res = with_repeat(pool, task_transitions, t_jobs)
        l_res = with_repeat(pool, task_levels, l_jobs)
    for (f, k, b, _, _), res, r2, ok in t_res:
        detail = (f"chi2 {res['chi2']:.1f}/{res['dof']} p {res['p']:.3g}; waits z {res['z_wait']:.2f}; "
                  f"states visited {res['visited']}; impossible {res['impossible']}; unknown {res['unknown']}; "
                  f"mean-clock weights wrong {res['weight_bad']}")
        if r2 is not None:
            detail += f"; REPEAT p {r2['p']:.3g}, waits p {r2['p_wait']:.3g}"
        gate.line(f"T {f} {k} beta {b}", ok, detail)
        if not ok:
            gate.finding("S1", f"G18 T {f} {k} beta {b}: {detail} (for the Fable thread to weigh)")
    for (f, k, b, _, _), res, r2, ok in l_res:
        detail = f"p {res['p']:.3g}; {res['detail']}; unknown states {res['unknown']}"
        if r2 is not None:
            detail += f"; REPEAT p {r2['p']:.3g} {r2['detail']}"
        gate.line(f"L {f} {k} beta {b}", ok, detail)
        if not ok:
            gate.finding("S1", f"G18 L {f} {k} beta {b}: {detail} (for the Fable thread to weigh)")
    gate.close()
