"""G63. The walk model behind "without a fitted number" (gates/protocols/m9.md). Written from the comments at the head of
scripts/m9/walk_model.c and walk_model.py, not from their code.

The model as the comment states it: sites 0 .. m - 1, each empty or with a walker of side +1 or -1. Every walker tries a step to
each neighbour site at rate 1: onto an empty site it moves, onto the opposite side both vanish, onto the same side nothing happens. A
step off an end is refused unless the end is a door that lets this side out now; then the walker leaves and the door lets out the other side.
Read: walkers gone through doors, walkers gone in pairs (two for each pair).

A. Every start of 1 to 5 sites with 1 to 4 walkers, every setting of the two doors (none, lets out +, lets out -): 326 x 9 cases. The
   runner's generator Q on all (sides, doors) of m sites; first and second moments of the two numbers from the backward equations
   (d/dt F = Q F + reward), at time infinity by a linear solve on the states from which something can still leave, and at a time T by
   expm. The model cannot be read at infinity: T is the first of 25, 50, 100, .. at which every expected number is within 1e-5 of
   infinity. walk_model.walk, 100,000 copies, seed gates/m9/G63/a/<case>. One chi-square over all cases from the exact covariance;
   directions without scatter must agree to 1e-9 beyond the 1e-5; those with less than 5 expected events stand outside the chi-square
   and must agree within 30 events (FEW; added 25 December after the first run of the line, which only counted them; the first
   record is kept as logs/m9/G63_first.log). Every case with its exact and its measured numbers: logs/m9/G63_a_second.csv.
B. 20 starts drawn at random (8 to 12 sites, each site empty with probability 1/2, sides and doors at random), times 1, 10, 100, against
   the runner's own simulation in numpy (uniformised: site and direction tried at rate 2 m), 100,000 copies each; chi-square with the
   covariance of the runner's copies.
C. door_signs against listings of G61: 50 states (5 of each of 10 layouts of G61, drawn), every F piece with a door end. Followed
   flip by flip through the listing (breadth first) without turning this end, the first flips that turn it at energy change -1: the side that
   left, net before minus net after, is the side that door_signs named in the state we started from.
Lines A and B: p > 0.001, else once again with fresh seeds and four times the copies at p > 0.01.

The first record, G63.json, was made with the rare directions only counted. ``second`` judges them too, with fresh seeds everywhere in A and B, and
writes G63b.json; the first stays (gates thread, 25 December, 14:32 UTC).

Run:  python gates/g63_walk_model.py [WORKERS] [second]
"""
import itertools
import sys
from collections import deque
from multiprocessing import Pool
from types import SimpleNamespace

import numpy as np
from scipy import stats
from scipy.sparse import bmat, csr_matrix
from scipy.sparse.linalg import expm_multiply

from common import P_LINE, P_REPEAT, ROOT, Gate

from scripts.m9 import walk_model as W

COPIES, TIMES, FEW = 100_000, (1.0, 10.0, 100.0), 30
TABLE = ROOT / "gates" / "records" / "logs" / "m9" / "G63_a.csv"


def as_piece(sides, doors):
    """A stand-in for forced.Piece: a door at the start lets out +1 while entry is +1, one at the end lets out +1 while exit is -1."""
    return SimpleNamespace(sides=tuple(sides), free=(doors[0] != 0, doors[1] != 0), entry=doors[0] or 1, exit=-doors[1] or 1)


def model(sides, doors, times, seed, copies):
    """Mean numbers (through doors, in pairs), one row per time."""
    return np.asarray(W.walk(as_piece(sides, doors), list(times), seed, copies=copies), dtype=float).reshape(len(times), 2)


# ---- the exact chain
def generator(m):
    """All (sides, doors) of m sites, and the moves (from, to, gone, paired), each at rate 1."""
    states = [(s, d) for s in itertools.product((-1, 0, 1), repeat=m) for d in itertools.product((-1, 0, 1), repeat=2)]
    number, moves = {x: k for k, x in enumerate(states)}, []
    for (s, d), k in number.items():
        for i in range(m):
            for j in (i - 1, i + 1) if s[i] else ():
                new, doors, gone, paired = list(s), list(d), 0, 0
                if 0 <= j < m:
                    if s[j] == s[i]:
                        continue
                    new[i], new[j], paired = 0, s[i] if s[j] == 0 else 0, 2 * (s[j] != 0)
                else:
                    end = int(j == m)
                    if d[end] != s[i]:
                        continue
                    new[i], doors[end], gone = 0, -d[end], 1
                moves.append((k, number[tuple(new), tuple(doors)], gone, paired))
    return states, np.array(moves)


def exact(m):
    """states, T and the moments (gone, paired, gone^2, gone paired, paired^2) at T and at infinity, one row per state."""
    states, moves = generator(m)
    n = len(states)
    i, j, a, b = moves.T
    q = np.zeros((n, n))
    np.add.at(q, (i, j), 1.0)
    q -= np.diag(q.sum(1))
    live = np.zeros(n, dtype=bool)                                    # something can still leave
    live[i[(a + b) > 0]] = True
    while True:
        more = live.copy()
        more[i[live[j]]] = True
        if (more == live).all():
            break
        live = more
    # F = (1, gone, paired, gone^2, gone paired, paired^2) one below the other: d/dt F = L F, a move adds (a, b) to later numbers
    parts = [(r, r, None) for r in range(6)] + [(1, 0, a), (2, 0, b), (3, 0, a * a), (3, 1, 2 * a), (4, 0, a * b), (4, 1, b), (4, 2, a), (5, 0, b * b), (5, 2, 2 * b)]
    blocks = {(r, c): csr_matrix(q) if w is None else csr_matrix((w.astype(float), (i, j)), shape=(n, n)) for r, c, w in parts}
    whole = csr_matrix(bmat([[blocks.get((r, c)) if (r, c) in blocks else csr_matrix((n, n)) for c in range(6)] for r in range(6)]))
    end = np.zeros((6, n))
    end[0] = 1.0
    keep = np.nonzero(live)[0]
    solve = np.linalg.inv(q[np.ix_(keep, keep)])
    for r in range(1, 6):
        source = sum(blocks[r, c] @ end[c] for c in range(r) if (r, c) in blocks)
        end[r, keep] = -solve @ source[keep]
    now, t, here = np.zeros((6, n)), 25.0, 0.0
    now[0] = 1.0
    while True:
        now, here = expm_multiply(whole * (t - here), now.reshape(-1)).reshape(6, n), t
        if np.abs(now[1:3] - end[1:3]).max() < 1e-5:
            return states, t, now[1:].T, end[1:].T
        t *= 2


def cases_a():
    """[(sides, doors, T, moments at T)], largest |T - infinity|."""
    out, gap = [], 0.0
    for m in range(1, 6):
        states, t, now, end = exact(m)
        print(f"  {m} sites: {len(states)} states, T = {t:g}", flush=True)
        for (s, d), row, last in zip(states, now, end):
            if 1 <= sum(map(abs, s)) <= 4:
                out.append((s, d, t, row))
                gap = max(gap, float(np.abs(row[:2] - last[:2]).max()))
    return out, gap


def one_a(job):
    number, (s, d, t, row), tag, copies = job
    return number, model(s, d, [t], f"gates/m9/G63/a/{tag}{number}", copies)[0]


def against(mean, expected, cov, copies):
    """(chi-square, degrees of freedom, directions outside it, broken) of one case; cov: covariance of one copy."""
    values, vectors = np.linalg.eigh(cov)
    off = vectors.T @ (mean - expected)
    chi = dof = out = broken = 0
    for v, x in zip(values, off):
        if v < 1e-9:
            broken += abs(x) > 1e-9 + 2e-5
        elif v * copies < 5:
            out += 1
            broken += abs(x) * copies > 2 * FEW                       # an event moves a number by 2 at most (a pair)
        else:
            chi, dof = chi + x * x * copies / v, dof + 1
    return chi, dof, out, broken


def line_a(g, workers, turn=""):
    cases, gap = cases_a()

    def test(tag, copies):
        total, table = np.zeros(4), {}
        with Pool(workers) as pool:
            for k, mean in pool.imap_unordered(one_a, [(k, c, tag, copies) for k, c in enumerate(cases)], chunksize=8):
                x, y, xx, xy, yy = cases[k][3]
                table[k] = f"{k},{' '.join(map(str, cases[k][0]))},{cases[k][1][0]} {cases[k][1][1]},{cases[k][2]:g},{x:.7f},{mean[0]:.5f},{y:.7f},{mean[1]:.5f},{xx - x * x:.12g},{yy - y * y:.12g},{xy - x * y:.12g}"
                total += against(mean, np.array([x, y]), np.array([[xx - x * x, xy - x * y], [xy - x * y, yy - y * y]]), copies)
        TABLE.with_stem("G63_a" + "".join("_" + x for x in tag.split("/") if x)).write_text(f"case,sides,doors,T,exact gone,measured gone,exact paired,measured paired,variance gone,variance paired,covariance ({copies} copies)\n"
                                                                  + "\n".join(table[k] for k in sorted(table)) + "\n")
        return stats.chi2.sf(total[0], total[1]), total

    p, total = test(turn, COPIES)
    text = f"{len(cases)} cases (exact numbers at T within {gap:.1g} of infinity), chi-square {total[0]:.0f} on {total[1]:.0f}, p = {p:.3g}; " \
           f"fewer than 5 events expected in {total[2]:.0f} directions; wrong in those or without scatter {total[3]:.0f}"
    good = p > P_LINE and total[3] == 0
    if not good and total[3] == 0:
        p, total = test(turn + "again/", 4 * COPIES)
        good, text = p > P_REPEAT and total[3] == 0, text + f"; repeated with 4 times the copies p = {p:.3g}"
    g.line("A exact, every small start", good, text)


# ---- the runner's own simulation
def simulate(sides, doors, times, seed, copies):
    """(copies, times, 2) numbers of walkers gone through doors and in pairs. Every (site, direction) is tried at rate 1."""
    rng, m = np.random.default_rng(np.random.SeedSequence([63, *seed])), len(sides)
    out = np.zeros((copies, len(times), 2), dtype=np.int16)
    at, door = np.tile(np.array(sides, dtype=np.int8), (copies, 1)), np.tile(np.array(doors, dtype=np.int8), (copies, 1))
    count, before = np.zeros((copies, 2), dtype=np.int16), 0.0
    for r, t in enumerate(times):
        tries = rng.poisson(2 * m * (t - before), copies)
        before = t
        for k in range(tries.max()):
            c = np.nonzero(tries > k)[0]
            i, right = rng.integers(m, size=len(c)), rng.integers(2, size=len(c))
            s = at[c, i]
            c, i, right, s = (x[s != 0] for x in (c, i, right, s))
            j = i + 2 * right - 1
            off = (j < 0) | (j == m)
            leave = off & (door[c, right] == s)
            at[c[leave], i[leave]] = 0
            door[c[leave], right[leave]] *= -1
            count[c[leave], 0] += 1
            c, i, j, s = (x[~off] for x in (c, i, j, s))
            there = at[c, j]
            free, pair = there == 0, there == -s
            at[c[free | pair], i[free | pair]] = 0
            at[c[free], j[free]] = s[free]
            at[c[pair], j[pair]] = 0
            count[c[pair], 1] += 2
        out[:, r] = count
    return out


def one_b(job):
    number, tag, copies = job
    rng = np.random.default_rng(np.random.SeedSequence([63, 2, number]))
    sides = [0]
    while not any(sides):
        sides = [int(x) for x in rng.choice([-1, 0, 0, 1], int(rng.integers(8, 13)))]
    doors = tuple(int(x) for x in rng.integers(-1, 2, 2))
    own = simulate(sides, doors, TIMES, (3, number, ["", "again/", "second/", "second/again/"].index(tag)), copies).reshape(copies, -1).astype(float)
    mean = model(sides, doors, TIMES, f"gates/m9/G63/b/{tag}{number}", copies).reshape(-1)
    return number, sides, doors, own.mean(0), mean, against(mean, own.mean(0), 2 * np.cov(own.T), copies)


def line_b(g, workers, turn=""):
    def test(tag, copies):
        with Pool(workers) as pool:
            rows = pool.map(one_b, [(k, tag, copies) for k in range(20)], chunksize=1)
        for r in rows:
            print("  B", *r[:3], np.round(r[3], 4), np.round(r[4], 4), np.round(r[5], 1), flush=True)
        total = np.sum([r[5] for r in rows], axis=0)
        return stats.chi2.sf(total[0], total[1]), total

    p, total = test(turn, COPIES)
    text = f"20 starts, chi-square {total[0]:.1f} on {total[1]:.0f}, p = {p:.3g}; fewer than 5 events expected in {total[2]:.0f} directions; wrong in those or without scatter {total[3]:.0f}"
    good = p > P_LINE and total[3] == 0
    if not good and total[3] == 0:
        p, total = test(turn + "again/", 4 * COPIES)
        good, text = p > P_REPEAT and total[3] == 0, text + f"; repeated with 4 times the copies p = {p:.3g}"
    g.line("B in time, longer rows", good, text)


# ---- door_signs
def one_c(job):
    """[(claimed side, sides seen leaving)] for the door ends of 5 states of one layout."""
    from g61_floor_and_doors import make
    from scripts.m9.common import class_of
    from src.energy.matching_rules import MatchingRuleEnergy
    from src.measures.forced import pieces
    from src.sampler import exact as listing_of
    number, layout = job
    state = make(layout)
    listing = listing_of.list_states(state, MatchingRuleEnergy.four_level(), limit=2_000_000)
    present = [t for t in range(len(state.tile_base)) if state.tile_present[t]]
    pinned = [bool(state.tile_pinned[t]) for t in present]
    seen = {}

    def read(i):
        if i not in seen:
            now = pieces([listing.faces[i][t] for t in present], pinned, state.periods, state.index_offset)
            seen[i] = {(p.family, p.ends): p for p in now if p.ends is not None}
        return seen[i]

    out = []
    for first in np.random.default_rng(np.random.SeedSequence([63, 4, number])).choice(len(listing), 5, replace=False):
        for name, piece in read(int(first)).items():
            for end in (0, 1):
                if class_of(piece) != "F" or not piece.free[end]:
                    continue
                sign = lambda p: (p.entry, p.exit)[end]                                       # noqa: E731
                left, queue, known = [], deque([int(first)]), {int(first)}
                while queue and not left:
                    i = queue.popleft()
                    for j, d in listing.moves[i]:
                        there = read(j)[name]
                        if sign(there) == sign(piece):
                            if j not in known:
                                known.add(j)
                                queue.append(j)
                        elif d == -1:
                            left.append(read(i)[name].net - there.net)
                out.append((int(W.door_signs(piece)[end]), left))
    return layout, out


def line_c(g, workers):
    from g61_floor_and_doors import layouts, make
    from src.measures.forced import pieces
    drawn, jobs = layouts()[0], []
    for k in np.random.default_rng(np.random.SeedSequence([63, 3])).permutation(len(drawn)):
        s = make(drawn[k])
        present = [t for t in range(len(s.tile_base)) if s.tile_present[t]]
        now = pieces([(s.tile_base[t], s.tile_i[t], s.tile_j[t]) for t in present], [bool(s.tile_pinned[t]) for t in present], s.periods, s.index_offset)
        if any(any(p.free) for p in now):
            jobs.append((len(jobs), drawn[k]))
        if len(jobs) == 10:
            break
    with Pool(workers) as pool:
        rows = pool.map(one_c, jobs, chunksize=1)
    ends = [e for _, r in rows for e in r]
    wrong = sum(any(x != claim for x in left) for claim, left in ends)
    never = sum(not left for _, left in ends)
    g.line("C door_signs against the listings", wrong == 0 and len(ends) > never,
           f"50 states of 10 layouts, {len(ends)} door ends of F pieces ({sum(c == 1 for c, _ in ends)} let out +, {sum(c == -1 for c, _ in ends)} let out -), "
           f"{sum(len(x) for _, x in ends)} leaving flips read, wrong {wrong}; ends through which nothing ever leaves {never}")


def main(workers, turn=""):
    g = Gate("G63b" if turn else "G63", "The walk model against exact chains and another simulation" + (", rare directions judged, fresh seeds" if turn else ""))
    line_a(g, workers, turn)
    line_b(g, workers, turn)
    line_c(g, workers)
    g.close()


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 4, "second/" if "second" in sys.argv[2:] else "")
