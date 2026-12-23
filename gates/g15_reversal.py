"""G15. Reversal, repeatability, cut-and-restore, and agreement of the plain kernels.

Pass lines (fixed before the run):
  A. Undo. On each Fibonacci cell of 11 to 1,364 tiles, 20 random sequences of 2,000 flips by
     hand (compiled sampler: flip(slot); Python core: TilingState.flip(c), undone by flipping
     the returned new centre), undone in reverse order. The state (compiled: neighbour table,
     index and label arrays; core: faces, vertex slots) and the energy return exactly.
  B. Same seed twice. Every sampler (compiled plain, compiled general with heat bath and two
     zones, open plain, open rejection-free, Python Metropolis, Python rejection-free with
     both clocks) run twice from the same seed gives bit-equal states, energies and counts.
  C. Cut and restore. A run of 2T is equal to a run of T, a snapshot (compiled) or checkpoint
     (Python, open kernel), a restore into a NEW sampler, and T more.
  D. Shared streams. On every Fibonacci cell from 11 to 9,349 tiles, the three plain kernels
     (FastSampler.run_attempts, FastSampler.run_general with the default Metropolis rule,
     OpenSampler.run_plain) from the same seed and beta agree move for move: same state and
     energy after every block of attempts, and equal counts of accepted moves.

Amendment 1 (22 December 2026, agreed with the gates thread after the rerun on the fixed tree;
first run and that rerun are kept in gates/records/first-runs/): the compiled rejection-free
sampler drops a wait that reaches beyond the end of a call and draws the rest anew at the next
call. That is exact in law (a geometric wait has no memory) but not in path, so in C its
restored run is compared with an uncut run that was also stopped at T. New line:
  E. Law of cut runs of that sampler: on the exact fixture pore29 at beta 2 and 3, 20,000 runs of
     40 sweeps made in 1 call and 20,000 made in 10 calls of random lengths: the final states of
     each against the exact law after that time (`pooled_chi2`), and the two against each other;
     p > 0.001, else one repeat with four times the runs at p > 0.01.
"""
import math
import random
from collections import Counter
from multiprocessing import Pool

import numpy as np
import scipy.sparse as sp

import g18_exact_counts as g18
from common import Gate
from src.energy.matching_rules import MatchingRuleEnergy
from src.lattice.approximant import make_approximant
from src.lattice.state import FlipStatus
from src.sampler import errors
from src.sampler.fast import FastSampler
from src.sampler.fast.open import OpenSampler
from src.sampler.metropolis import MetropolisSampler
from src.sampler.rejection_free import RejectionFreeSampler

FOUR = MatchingRuleEnergy.four_level()
FIB = [(1, 1), (2, 1), (3, 2), (5, 3), (8, 5), (13, 8)]
ALL_FIB = FIB + [(21, 13), (34, 21)]
rng = random.Random("G15")


def fast_arrays(s):
    return (s.nb.tobytes(), s.idx.tobytes(), s.coord.tobytes(), int(s.energy))


def core_signature(st):
    return (tuple(sorted(st.faces)), tuple(st.slot_vert))


def part_a(gate):
    bad, done = [], 0
    for pq in FIB:
        base = make_approximant(*pq)
        for r in range(20):
            s = FastSampler(base.copy(), 1.0, seed=("G15A", pq, r))
            s.run(5)
            before = fast_arrays(s)
            slots = []
            for _ in range(2000):
                slot = rng.randrange(s.n)
                if isinstance(s.flip(slot), int):
                    slots.append(slot)
            for slot in reversed(slots):
                s.flip(slot)
            if fast_arrays(s) != before:
                bad.append(f"compiled {pq} run {r}")
            st = base.copy()
            e0 = FOUR.total(st)
            sig0 = core_signature(st)
            undo = []
            for _ in range(2000):
                c = st.slot_vert[rng.randrange(len(st.slot_vert))]
                status, new = st.flip(c)
                if status is FlipStatus.DONE:
                    undo.append(new)
            for c in reversed(undo):
                status, _ = st.flip(c)
                if status is not FlipStatus.DONE:
                    bad.append(f"core {pq} run {r}: undo refused")
                    break
            if core_signature(st) != sig0 or FOUR.total(st) != e0:
                bad.append(f"core {pq} run {r}")
            done += 2
    gate.line("A. 2,000 flips undone in reverse restore the state exactly", not bad,
              f"{done} sequences on cells of 11 to 1,364 tiles; wrong: {bad[:4]}")


# ---------------------------------------------------------------- samplers for B and C
def make(kind, state, seed, beta=1.0):
    if kind in ("fast", "fast_heat_bath", "fast_zones"):
        return FastSampler(state, beta, seed=seed)
    if kind in ("open_plain", "open_rf"):
        return OpenSampler(state, beta, seed=seed)
    if kind == "py_metropolis":
        return MetropolisSampler(state, FOUR, beta, seed=seed)
    return RejectionFreeSampler(state, FOUR, beta, seed=seed, clock=kind.split("_")[-1])


def advance(kind, s, attempts):
    if kind == "fast":
        s.run_attempts(attempts)
    elif kind == "fast_heat_bath":
        s.run_general(attempts, rule="heat_bath")
    elif kind == "fast_zones":
        zone = np.arange(s.n, dtype=np.int32) % 2
        s.run_general(attempts, betas=[s.beta, 0.4], zone=zone)
    elif kind == "open_plain":
        s.run_plain(attempts)
    elif kind == "open_rf":
        s.advance(attempts)
    elif kind == "py_metropolis":
        for _ in range(attempts):
            s.step()
    else:
        for _ in range(attempts // 10):
            s.step()


def signature(kind, s):
    if kind.startswith("fast"):
        return fast_arrays(s) + (str(s.counts), s.attempts)
    if kind.startswith("open"):
        return (s.idx.tobytes(), s.coord.tobytes(), s.nb.tobytes(), s.energy, str(s.counts), s.time)
    return (core_signature(s.state), s.energy, str(s.counts) if hasattr(s, "counts") else "",
            getattr(s, "attempts", None), getattr(s, "time", None), getattr(s, "moves", None))


def cut(kind, s, state_builder, seed):
    """Snapshot or checkpoint of s, restored into a new sampler."""
    if kind.startswith("fast"):
        new = FastSampler(state_builder(), 1.0, seed="other")
        new.restore(s.snapshot())
        return new
    if kind.startswith("open"):
        new = OpenSampler(state_builder(), 1.0, seed="other")
        new.restore(s.snapshot())
        return new
    cls = MetropolisSampler if kind == "py_metropolis" else RejectionFreeSampler
    return cls.restore(s.checkpoint(), FOUR)


KINDS = ["fast", "fast_heat_bath", "fast_zones", "open_plain", "open_rf", "py_metropolis", "py_rf_geometric", "py_rf_mean"]


def part_b_c(gate):
    bad_b, bad_c, notes = [], [], []
    for pq in ((1, 1), (2, 1), (3, 2), (5, 3)):
        builder = lambda pq=pq: make_approximant(*pq)  # noqa: E731
        for kind in KINDS:
            t = 20_000 if not kind.startswith("py") else 3_000
            seed = ("G15B", pq, kind)
            a, b = make(kind, builder(), seed), make(kind, builder(), seed)
            for s in (a, b):
                for _ in range(2 if kind == "open_rf" else 1):       # amendment 1: stopped at T too
                    advance(kind, s, t if kind == "open_rf" else 2 * t)
            if signature(kind, a) != signature(kind, b):
                bad_b.append(f"{kind} {pq}")
            c = make(kind, builder(), seed)
            advance(kind, c, t)
            try:
                c2 = cut(kind, c, builder, seed)
            except Exception as error:
                bad_c.append(f"{kind} {pq}: restore failed {type(error).__name__} {str(error)[:60]}")
                continue
            advance(kind, c2, t)
            if signature(kind, c2) != signature(kind, a):
                bad_c.append(f"{kind} {pq}")
    gate.line("B. same seed twice gives bit-equal runs (8 samplers x 4 cells)", not bad_b, f"differ: {bad_b}")
    gate.line("C. a run cut by snapshot/checkpoint and restored equals the uncut run", not bad_c, f"differ: {bad_c}")


def part_d(gate):
    bad, notes = [], []
    for pq in ALL_FIB:
        base = make_approximant(*pq)
        for beta in (0.0, 1.0, 3.0, math.inf):
            seed = ("G15D", pq, beta)
            a = FastSampler(base.copy(), beta, seed=seed)
            g = FastSampler(base.copy(), beta, seed=seed)
            o = OpenSampler(base.copy(), beta, seed=seed)
            block = max(1, min(a.n, 20_000))
            blocks = 200 if a.n < 1000 else 30
            first = None
            for k in range(blocks):
                a.run_attempts(block)
                g.run_general(block)
                o.run_plain(block)
                same = (a.idx.tobytes() == g.idx.tobytes() == o.idx.tobytes()
                        and a.coord.tobytes() == g.coord.tobytes() == o.coord.tobytes()
                        and a.energy == g.energy == o.energy)
                if not same:
                    first = k
                    break
            acc = (a.counts["ACCEPTED"], g.counts["ACCEPTED"], o.moves)
            if first is not None or len(set(acc)) != 1:
                bad.append(f"{pq} beta {beta}: first differing block {first}, accepted {acc}")
            notes.append(f"{base.n_tiles}:{acc[0]}")
    gate.line("D. the three plain kernels agree move for move on every Fibonacci cell, 11 to 9,349 tiles",
              not bad, f"differ: {bad[:4]}; accepted moves per cell (beta 0 .. inf): {notes[:6]} ...")


def finals(job):
    """Counts of the final states (numbers of the exact table) of ``count`` runs of 40 sweeps."""
    beta, calls, tag, first, count = job
    lst, out = g18.listing("pore29"), Counter()
    for k in range(first, first + count):
        run = g18.Run("pore29", "open_rf", beta, seed=f"{tag}/{beta}/{calls}/{k}")
        total = 40 * run.s.n
        cuts = random.Random(f"{tag}/cuts/{beta}/{k}").sample(range(1, total), calls - 1)
        for a, b in zip([0, *sorted(cuts)], [*sorted(cuts), total]):
            run.s.advance(b - a)
        out[lst.index[run.name()]] += 1
    return beta, calls, out


def part_e(gate):
    lst = g18.listing("pore29")
    here = lst.index[g18.keyer("pore29")(g18.build("pore29"))]

    def test(pool, tag, runs):
        got = {}
        for beta, calls, out in pool.imap_unordered(finals, [(b, c, tag, k, 500) for b in (2.0, 3.0) for c in (1, 10) for k in range(0, runs, 500)]):
            got.setdefault((beta, calls), Counter()).update(out)
        p = {}
        for beta in (2.0, 3.0):
            rows = g18.rows(lst, beta, "metropolis")
            i, j, v = zip(*[(b, a, q) for a, row in enumerate(rows) for b, q in row.items()])
            m = sp.csr_matrix((v, (i, j)), shape=(len(lst), len(lst)))
            law = np.zeros(len(lst))
            law[here] = 1.0
            for _ in range(40 * lst.n_vertices):
                law = m @ law
            n = [[got[(beta, c)].get(s, 0) for s in range(len(lst))] for c in (1, 10)]
            for c, row in zip((1, 10), n):
                reach = law > 0
                p[f"beta {beta}, {c} calls against the law"] = errors.pooled_chi2(
                    [x for x, r in zip(row, reach) if r] + ([sum(x for x, r in zip(row, reach) if not r)] if not reach.all() else []),
                    list(runs * law[reach]) + ([0.0] if not reach.all() else []))[2]
            big = runs * law >= 5
            cells = [(a, b) for a, b, k in zip(*n, big) if k] + [(sum(a for a, k in zip(n[0], big) if not k), sum(b for b, k in zip(n[1], big) if not k))]
            cells = [c for c in cells if sum(c)]
            p[f"beta {beta}, 1 call against 10"] = errors.chi2_probability(sum((a - b) ** 2 / (a + b) for a, b in cells), len(cells) - 1)
        return p
    with Pool(4) as pool:
        p = test(pool, "G15E", 20_000)
        again = test(pool, "G15E/repeat", 80_000) if min(p.values()) <= 0.001 else {}
    ok = all(v > 0.001 or again[k] > 0.01 for k, v in p.items())
    gate.line("E. runs of the compiled rejection-free sampler in 1 call and in 10 calls follow the exact law (pore29)", ok,
              "; ".join(f"{k}: p {v:.3g}" for k, v in p.items()) + (f"; REPEAT {again}" if again else ""))


if __name__ == "__main__":
    gate = Gate("G15", "Reversal, repeatability, cut and restore, shared streams")
    part_a(gate)
    part_b_c(gate)
    part_d(gate)
    part_e(gate)
    for l in gate.lines:
        if not l["passed"]:
            gate.finding("S2", f"{l['name']}: {l['detail'][:200]}")
    gate.close()
