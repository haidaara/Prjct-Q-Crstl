"""F1b. Supercells of M5: do different starts agree? (gates/protocols/stage4.md)

Background: `gates/f1_ribbon_order.py` and its record. The supercells of 304, 684 and 796 tiles have all
ten tile orientations, so the cause found there cannot act on them. What remains untested is whether
four-level flips connect their tilings; a listing is impossible, so starts are compared.
Cells (6,4), (9,6), (10,6); beta 1, 2, 3. Starts: (i) the generator's default; (ii) eight tilings from
`make_approximant` with random shifts (repeats of other small-cell tilings; ribbons per family 6,6,2,4,2 /
9,9,3,6,3 / 10,10,2,6,2); (iii) each of these after 200 sweeps at beta 0 (check that these are no longer
repeats of the small cell). 16 chains per start of the M5 length.
- A. E / N, the specific heat, W2 per start agree: chi-square about the weighted mean, per cell and beta.
- B. From every start the chain reaches the lowest energy of the cell (8, 18, 8; first check that
  `ribbons.lower_bound` gives the same number for every start) at beta 4 (rejection-free, cap 8 N
  sweeps), or the shares of runs that do agree between starts.
- C. `ribbons.invariants` of every start: the starts of one cell must have the same list of ribbons
  (family, crossings, lean sum). If two starts differ, report it and judge A and B per list.

Choices of the runner (22 December 2026, fixed before the run): 18 starts per cell (i, eight ii, and the
nine of iii). The 200 sweeps of (iii) use one seed per start; the 16 chains then have seeds of their own.
Every chain begins at its start at the temperature of the point, with M5's sweeps to drop. Reading interval
of a supercell: M5's pilot at beta 1; at beta 2 and 3 the pilot of the next larger basic cell (longer
than needed). "A repeat of the small cell": the set of faces is unchanged by a shift by (u + v) / k and by u / k.
B: 32 runs per start; if a start fails to reach the lowest energy in some run, the shares are compared by a
chi-square over the starts of (iii), since the generator's tilings already stand on the lowest level.

Amendment (gates thread, 23 December 2026, 11:40 UTC, before the run; stage4.md): starts that are one tiling up
to a shift (`state_key`; grid starts 4 and 6 on 684 tiles) count as one start with two replicates, their chains
together. The record holds ribbon counts, bound, energy and shift class of every start. A: p from resampled
chains, chi-square p beside it; frozen, rare or short groups and specific heats on fewer than 4,000 energy
times are UNJUDGED. On record: 32 hits of 32 runs still allow a miss rate of 19% at p = 0.001.

  python gates/f1b_supercell_starts.py
"""
import hashlib
import json
import math
from fractions import Fraction
from multiprocessing import Pool
from random import Random

from stage4_tools import CELLS, add_to_record, fit_test, fit_text, heat_of, m5_times, mean_of, readings, rejected, run_jobs, verdict, why_of

import numpy as np

from common import Gate
from src.lattice.approximant import make_approximant
from src.lattice.shift import state_key
from src.measures import ribbons
from src.sampler import errors
from src.sampler.fast import FastSampler
from src.sampler.fast.open import OpenSampler

TILES = {304: (2, 8, (6, 6, 2, 4, 2)), 684: (3, 18, (9, 9, 3, 6, 3)), 796: (2, 8, (10, 10, 2, 6, 2))}
BETAS, SHIFTS, CHAINS = (1.0, 2.0, 3.0), 8, 16
QUANTITIES = ("E/N", "c", "W2")
STARTS = [f"{kind}{k}" for kind in ("grid", "heated") for k in range(SHIFTS + 1)]     # grid0 is the default
_STATE = {}


def start(tiles, name):
    if (tiles, name) not in _STATE:
        k = int(name[-1])
        rng = Random(f"F1b/{tiles}/{k}")
        shifts = [Fraction(rng.randrange(1, 10_007), 10_007) for _ in range(4)] if k else None
        state = make_approximant(*CELLS[tiles], shifts=shifts)
        if name.startswith("heated"):
            s = FastSampler(state, 0.0, seed=f"F1b/heat/{tiles}/{k}")
            s.run(200)
            state = s.to_state()
        _STATE[(tiles, name)] = state
    return _STATE[(tiles, name)]


def is_repeat(state, k):
    reduce, faces = state._reduce, set(state.faces)
    u, v = state.periods
    for d in ([x // k for x in u], [x // k for x in v]):
        if {(reduce(tuple(a + b for a, b in zip(base, d))), i, j) for base, i, j in faces} != faces:
            return False
    return True


def chain(tiles, start_name, beta, seed, samples):
    _, every, discard, _ = m5_times(tiles, beta)
    s = FastSampler(start(tiles, start_name), beta, seed=f"F1b/{tiles}/{start_name}/{beta}/{seed}")
    s.run(discard)
    x = np.empty((samples, 2))
    for k in range(samples):
        s.run(every)
        x[k] = s.energy, s.width()
    s.verify()
    return {"x": x}


def descents(tiles, start_name, first, count):
    """Attempt at which each run at beta 4 first stands on the lowest energy; -1 if it does not."""
    out = []
    for seed in range(first, first + count):
        s = OpenSampler(start(tiles, start_name), 4.0, seed=f"F1b/down/{tiles}/{start_name}/{seed}")
        out.append(s.time if s.energy <= TILES[tiles][1] or s.run_until(TILES[tiles][1], 8 * tiles * s.n) else -1)
        s.verify()
    return {"time": out}


def values(runs, tiles, beta, name):
    slow, every, _, _ = m5_times(tiles, beta)
    e, w = [r["x"][:, 0] for r in runs], [r["x"][:, 1] for r in runs]
    return {"E/N": mean_of(e, f"{name}: energy", slow / every).times(1 / tiles), "c": heat_of(e, beta, tiles, f"{name}: specific heat", slow / every),
            "W2": mean_of(w, f"{name}: W2", slow / every)}


if __name__ == "__main__":
    gate, lists, same, described = Gate("F1b", "Supercells of M5: do different starts agree?"), {}, {}, {}
    for tiles, (k, lowest, families) in TILES.items():
        tables = {n: ribbons.state_ribbons(start(tiles, n)) for n in STARTS}
        lists[tiles] = {n: json.dumps([(r[0], r[1], r[3], r[4]) for r in ribbons.invariants(t)]) for n, t in tables.items()}
        counts = {tuple(sum(r.family == a for r in t) for a in range(5)) for t in tables.values()}
        bounds = {ribbons.lower_bound(t) for t in tables.values()}
        energies = [FastSampler(start(tiles, n), 1.0).energy for n in STARTS]
        repeats = [is_repeat(start(tiles, n), k) for n in STARTS]
        classes = {n: hashlib.sha256(repr(state_key(start(tiles, n))).encode()).hexdigest()[:12] for n in STARTS}
        same[tiles] = {n: next(m for m in STARTS if classes[m] == classes[n]) for n in STARTS}               # name of the first copy
        described[tiles] = {n: {"ribbons": [sum(r.family == a for r in tables[n]) for a in range(5)], "bound": ribbons.lower_bound(tables[n]),
                                "energy": e, "shift_class": classes[n]} for n, e in zip(STARTS, energies)}
        print(f"  {tiles} tiles: {len(set(classes.values()))} different starts; copies: "
              + (", ".join(f"{n} = {m}" for n, m in same[tiles].items() if n != m) or "none"), flush=True)
        gate.line(f"0 {tiles} tiles: the starts are what they should be",
                  counts == {families} and bounds == {lowest} and all(repeats[:SHIFTS + 1]) and not any(repeats[SHIFTS + 1:]),
                  f"ribbons per family {sorted(counts)}, bounds {sorted(bounds)}, energies {energies}, repeats {repeats}")
        gate.line(f"C {tiles} tiles: all starts have one list of ribbons", len(set(lists[tiles].values())) == 1,
                  f"{len(set(lists[tiles].values()))} different lists among {len(STARTS)} starts")

    def measure(pool, points, first, chains):
        jobs = [dict(tiles=n, start_name=a, beta=b, seed=s, samples=readings(n, b)) for n, b in points for a in STARTS for s in range(first, first + chains)]
        got = iter(run_jobs(pool, "f1b", chain, jobs, cost=lambda j: j["tiles"] * m5_times(j["tiles"], j["beta"])[1]))
        out = {}
        for n, b in points:
            runs = {}
            for a in STARTS:                                         # copies of one tiling go together
                runs.setdefault(same[n][a], []).extend(next(got) for _ in range(chains))
            out[(n, b)] = {a: values(r, n, b, f"{n} tiles, beta {b}, {a}") for a, r in runs.items()}
        return out

    points = [(n, b) for n in TILES for b in BETAS]

    def worst(table, tiles, quantity):
        """(p, text, reason not to judge) of the least agreeing list of ribbons."""
        out = []
        for key in sorted(set(lists[tiles].values())):
            groups = [table[a][quantity] for a in table if lists[tiles][a] == key]
            if len(groups) > 1:
                f = fit_test([[1.0]] * len(groups), groups, f"F1b {tiles} {quantity}")
                trusted, chains = min((m.trusted / m.chains, m.trusted, m.chains) for m in groups)[1:]
                out.append((f["p"], f"{len(groups)} starts, mean {f['parameters'][0].value:.5f}, {fit_text(f)}; at least {trusted} of {chains} chains trusted", why_of(groups)))
        return min(out) if out else (math.nan, "no two starts with one list of ribbons", "nothing to compare")

    with Pool(4) as pool:
        tables = measure(pool, points, 0, CHAINS)
        first = {(p, q): worst(tables[p], p[0], q) for p in points for q in QUANTITIES}
        bad = [p for p in points if any(rejected(first[(p, q)][0], first[(p, q)][2]) for q in QUANTITIES)]
        more = measure(pool, bad, 1000, 4 * CHAINS) if bad else {}
        jobs = [dict(tiles=n, start_name=a, first=f, count=8) for n in TILES for a in STARTS for f in range(0, 32, 8)]
        got = run_jobs(pool, "f1b_down", descents, jobs, cost=lambda j: j["tiles"])
    for p in points:
        for q in QUANTITIES:
            verdict(gate, f"A {p[0]} tiles, beta {p[1]}: {q}", *first[(p, q)], worst(more[p], p[0], q) if p in more else None)
    reached = {}
    for n in TILES:
        reached[n] = {a: sum(int((r["time"] >= 0).sum()) for j, r in zip(jobs, got) if (j["tiles"], j["start_name"]) == (n, a)) for a in STARTS}
        heated = [reached[n][a] for a in STARTS if a.startswith("heated")]
        share = sum(heated) / (32 * len(heated))
        ok, detail = share == 1, "all runs"
        if not ok:
            chi2 = sum((x - 32 * share) ** 2 / (32 * share * (1 - share)) for x in heated) if share else 0.0
            p = errors.chi2_probability(chi2, len(heated) - 1)
            ok, detail = share > 0 and p > 1e-3, f"share {share:.3f}, chi2 {chi2:.1f} on {len(heated) - 1}, p {p:.3g}"
        ok = ok and all(reached[n][a] == 32 for a in STARTS if a.startswith("grid"))
        gate.line(f"B {n} tiles: every start reaches energy {TILES[n][1]} at beta 4", ok, detail + f"; runs of 32: {list(reached[n].values())}")
    gate.close()

    def plain(tables):
        return {f"{n}/{b}": {a: {q: m[:5] for q, m in row.items()} for a, row in t.items()} for (n, b), t in tables.items()}

    add_to_record("F1b", starts=described, tables=plain(tables), reached=reached, repeats=plain(more))
