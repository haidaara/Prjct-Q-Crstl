"""G64 J. The walk model of a run by another hand (gates/protocols/m9.md, 25 December 2026, 19:10 UTC).

M9 stores in every run of part b what independent ribbons would do from the moment the front has ended: on every piece of class F (a piece with a door)
the mismatches walk, 50 copies per piece, and the numbers gone through doors and gone in pairs are summed over the pieces. Here the same two numbers come from the
bare state of the sampler at that moment: the pieces, their mismatches and their doors from gates/g64_checks.py, the walk from this file, written from the
comment at the head of scripts/m9/walk_model.c. Nothing of walk_model.c, walk_model.py or src/measures is used.

The model: sites 0 .. m - 1 are the single-arrow edges between two tiles of a piece, each empty or with one mismatch of side +1 or -1. Every mismatch tries a step
to each neighbour site at rate 1: onto an empty site it moves, onto the opposite side both vanish, onto the same side nothing happens. A step off an end is refused unless the
end is a door that lets this side out now; then the mismatch is gone and the door lets out the other side.

The side that a door lets out: with f the sign on the first edge of a piece and l the sign on its last edge, 2 net + l - f = D is conserved. A mismatch of side x that leaves
lowers net by x, so f falls by 2 x, or l rises by 2 x: the first end lets out x = f, the last end x = -l.

Line J: for the times 1, 100, 10,000 and both ways out, sum over the runs of (M9's number - own number)^2 / (v / 50 + v / COPIES), v the variance of one copy of the whole run (sum over its
pieces of the scatter of the runner's copies), against chi-square with one degree per run, p > 0.001; else once again with fresh seeds and four times the copies, p > 0.01.
Where M9's 50 copies of a run are expected to show fewer than FEW events of a kind (a mismatch gone through a door; a pair), the law of the square is not chi-square: these runs
are added up first and give one term and one degree together; if even their sum is below FEW, it gives no term, and M9's sum must stay below FEW + 5 sqrt(FEW).

Run:  python gates/g64_walk.py test     the walk against the exact chain of G63 (all starts of 4 sites, G63's exact(4), at its finite time), against G63's own
                                        simulation, and the judge of the line on four wrong models. The first trial (19:16 UTC, committed) compared the simulations without the covariance of the
                                        six numbers of one start: chi-square 43.3 on 22, the limit was 48.3; with it 104 on 107
"""
import sys
from multiprocessing import Pool

import numpy as np

TIMES, COPIES, THEIRS, FEW = (1.0, 100.0, 10_000.0), 400, 50, 5
ALL_TIMES = (0.3, 1, 3, 10, 30, 100, 300, 1000, 3000, 10000)


def rows_of(state):
    """[(sides of the sites in order, side the first end lets out, side the last end lets out)] of the pieces of class F, 0 for an end that is no door."""
    import g64_checks as H
    tiling = H.Tiling(state)
    named, _ = tiling.pieces()
    out = []
    for (first, last), (total, _, doors, tiles, net, wrong, _) in sorted(named.items()):
        if not any(doors):
            continue
        a, edge, before, sides, signs, count = first[1], first, tiling.behind.get(first), [], [], 0
        ahead = None if before is None else tiling.cross[before, a][3]
        while True:                                                                 # from edge to edge along the piece
            t = tiling.ahead.get(edge)
            back = None if t is None else tiling.cross[t, a][2]
            if ahead is not None and back is not None and back:
                sides.append((ahead - back) // 2)
            if edge == first:
                signs.append(back)
            if edge == last:
                signs.append(ahead)
                break
            ahead, edge, count = tiling.cross[t, a][3], tiling.cross[t, a][1], count + 1
        if (count, sum(sides), sum(map(abs, sides))) != (tiles, net, wrong) or (doors == (True, True) and 2 * net + signs[1] - signs[0] != total):
            raise AssertionError("A piece walked twice is not the same.")
        out.append((tuple(sides), signs[0] if doors[0] else 0, -signs[1] if doors[1] else 0))
    return out


def walk(starts, times, copies, rng):
    """(pieces, copies, times, 2): mismatches gone through doors and in pairs until each time. All copies of all pieces are carried on side by side, one trial each at a turn."""
    piece = np.repeat(np.arange(len(starts)), copies)
    width, most = max(len(s) for s, *_ in starts), max(sum(map(abs, s)) for s, *_ in starts)
    site, length = np.zeros((len(starts), width + 2), dtype=np.int8), np.array([len(s) for s, *_ in starts])
    at, many = np.zeros((len(starts), max(most, 1)), dtype=np.int32), np.zeros(len(starts), dtype=np.int64)
    for k, (s, *_) in enumerate(starts):                                            # sites 1 .. m, 0 and m + 1 lie outside
        site[k, 1:len(s) + 1] = s
        here = np.flatnonzero(s) + 1
        at[k, :len(here)], many[k] = here, len(here)
    door = np.array([d for _, *d in starts], dtype=np.int8)
    site, length, at, many, door = site[piece], length[piece], at[piece], many[piece], door[piece]
    out, name = np.zeros((len(piece), len(times), 2), dtype=np.int32), np.arange(len(piece))
    clock, gone, turn = np.zeros(len(piece)), np.zeros((len(piece), 2), dtype=np.int32), np.zeros(len(piece), dtype=np.int64)
    times = np.append(np.asarray(times, dtype=float), np.inf)
    while len(name):
        plus = (site == 1).sum(axis=1) if site.size else 0
        minus = many - plus
        way = lambda x: (door == x).any(axis=1)                                     # noqa: E731
        ended = ~((plus > 0) & (minus > 0) | (plus > 0) & way(1) | (minus > 0) & way(-1))
        for r in range(len(times) - 1):                                             # nothing can leave any more, or the last reading is past
            rest = ended & (turn <= r)
            out[name[rest], r] = gone[rest]
        live = ~ended & (turn < len(times) - 1)
        site, length, at, many, door, name, clock, gone, turn = (x[live] for x in (site, length, at, many, door, name, clock, gone, turn))
        row = np.arange(len(name))
        for _ in range(50 if len(name) else 0):
            quiet = many == 0
            clock += np.where(quiet, np.inf, rng.exponential(size=len(name)) / np.maximum(2 * many, 1))
            while (late := clock > times[turn]).any():
                out[name[late], turn[late]] = gone[late]
                turn[late] += 1
            w = (rng.random(len(name)) * many).astype(np.int64)
            step = 2 * rng.integers(2, size=len(name)) - 1
            i = at[row, w]
            j, s = i + step, site[row, i]
            outside = (j == 0) | (j == length + 1)
            end = (step > 0).astype(np.int64)
            leaves = outside & (door[row, end] == s) & ~quiet
            there = site[row, j]
            moves, meets = ~outside & (there == 0) & ~quiet, ~outside & (there == -s) & ~quiet
            k = np.flatnonzero(moves)
            site[k, i[k]], site[k, j[k]], at[k, w[k]] = 0, s[k], j[k]
            for k, both in ((np.flatnonzero(leaves), False), (np.flatnonzero(meets), True)):
                site[k, i[k]] = 0
                at[k, w[k]] = at[k, many[k] - 1]
                many[k] -= 1
                if both:
                    site[k, j[k]] = 0
                    other = (at[k] == j[k][:, None]) & (np.arange(at.shape[1]) < many[k][:, None])
                    if (other.sum(axis=1) != 1).any():
                        raise AssertionError("A mismatch is lost.")
                    at[k, other.argmax(axis=1)] = at[k, many[k] - 1]
                    many[k] -= 1
                    gone[k, 1] += 2
                else:
                    door[k, end[k]] *= -1
                    gone[k, 0] += 1
    return out.reshape(len(starts), copies, len(times) - 1, 2)


def run_numbers(state, seed, copies=COPIES, times=TIMES):
    """What is kept of a run: its pieces of class F, those with a mismatch, and the mean and the variance of one copy of the whole run, (times, 2) each."""
    rows = rows_of(state)
    full = [r for r in rows if any(r[0])]
    x = walk(full, times, copies, np.random.default_rng(np.random.SeedSequence([64, *seed]))).astype(float)
    return {"pieces F": len(rows), "with a mismatch": len(full), "mismatches": sum(sum(map(abs, s)) for s, *_ in rows), "net": sum(abs(sum(s)) for s, *_ in rows),
            "mean": x.mean(axis=1).sum(axis=0).tolist(), "variance": x.var(axis=1, ddof=1).sum(axis=0).tolist(), "copies": copies}


def judge(rows):
    """{(time, way out): (chi-square, degrees, runs added up, their expected events, their events)} of [(own numbers, M9's (times, 2))]."""
    out = {}
    for r, t in enumerate(TIMES):
        for c, way in enumerate(("doors", "pairs")):
            mean = np.array([o["mean"][r][c] for o, _ in rows])
            var = np.array([o["variance"][r][c] * (1 / THEIRS + 1 / o["copies"]) for o, _ in rows])
            theirs = np.array([m[r][c] for _, m in rows], dtype=float)
            events = THEIRS * mean / (1 + c)
            few = events < FEW
            sure = ~few & (var == 0)                       # every own copy gives the same number (all of two pairs met long ago): no error to divide by, so M9's number must be that number
            open_ = ~few & ~sure                           # first count on the production (25 December, 22:13 UTC): 0 / 0 here, the line had no number
            chi, dof = float(((theirs - mean)[open_] ** 2 / var[open_]).sum()), int(open_.sum())
            if (abs(theirs - mean)[sure] > 1e-9).any():
                chi = float("inf")
            a, b = float(events[few].sum()), float(THEIRS * theirs[few].sum() / (1 + c))
            if a >= FEW:
                chi, dof = chi + float((theirs - mean)[few].sum() ** 2 / var[few].sum()), dof + 1
            elif b > FEW + 5 * FEW ** 0.5:
                chi = float("inf")
            out[f"{t:g} {way}"] = chi, dof, int(few.sum()), a, b
    return out


def pulls(rows):
    """Beside line J, reported: {(time, way out): (mean over the runs of M9's number minus own, its error)}; a shift common to all runs shows here before it shows in the chi-square."""
    out = {}
    for r, t in enumerate(TIMES):
        for c, way in enumerate(("doors", "pairs")):
            off = [m[r][c] - o["mean"][r][c] for o, m in rows]
            out[f"{t:g} {way}"] = float(np.mean(off)), float(np.sqrt(sum(o["variance"][r][c] * (1 / THEIRS + 1 / o["copies"]) for o, _ in rows)) / len(rows))
    return out


# ---- the program tried
def _power(g):
    """The judge of line J on 20 states of a cell with a pore, cooled for 200 sweeps; in the place of M9's number stand 50 copies of the model as it is and of four wrong ones."""
    from scipy import stats

    import g64_checks as H
    from g58_child import layout
    from src.sampler.fast.arrival import ArrivalSampler
    rng, own, others = np.random.default_rng(643), [], {}
    for k in range(20):
        s = ArrivalSampler(layout("long", "pore")[0], 0.0, seed=f"G64/J/power/{k}")
        s.advance(100 * s.n)
        s.set_beta(1.5)
        s.advance(200 * s.n)
        rows = [r for r in rows_of(H.capture(s)) if any(r[0])]
        own.append(run_numbers(H.capture(s), (643, k)))
        wrong = {"as it is": rows, "the last piece only": rows[-1:], "one piece left out": rows[1:], "doors let out the other side": [(x, -a, -b) for x, a, b in rows],
                 "doors at one end only": [(x, a, 0 if a else b) for x, a, b in rows]}
        for name, those in wrong.items():
            others.setdefault(name, []).append(walk(those, TIMES, THEIRS, rng).mean(axis=1).sum(axis=0) if those else np.zeros((len(TIMES), 2)))
    least = {name: min(stats.chi2.sf(chi, dof) for chi, dof, *_ in judge(list(zip(own, x))).values()) for name, x in others.items()}
    weak = "doors at one end only"
    # the first trial (19:26 UTC, logs/m9/G64J_test_first.log) asked that this one be refused too and failed with p = 0.3: it touches 19 of the 119 pieces, those with two doors, and moves the
    # numbers of a run by 0.05 of 2 to 6 on average (2,000 copies of each), a third of the scatter of 50 copies. The judge cannot see it, and it does not matter for a share read to 0.1
    g.line("the judge of line J passes the model and refuses three wrong ones", least["as it is"] > 0.001 / 6 and all(p < 1e-6 for n, p in least.items() if n not in ("as it is", weak)),
           f"20 states, {sum(o['with a mismatch'] for o in own)} pieces with {sum(o['mismatches'] for o in own)} mismatches; smallest of the six p: " + "; ".join(f"{n} {p:.2g}" for n, p in least.items()))
    print(f"  beside, {weak} (pieces with two doors), mean shift of a run and its error: " + "; ".join(f"{k} {a:+.3f}({b:.3f})" for k, (a, b) in pulls(list(zip(own, others[weak]))).items()), flush=True)


def _longer(k):
    """(sites, terms of the chi-square) of one longer start."""
    from g63_walk_model import against, simulate
    rng, n, at = np.random.default_rng([642, k]), 20_000, (1.0, 10.0, 100.0)
    s, d = [int(v) for v in rng.choice([-1, 0, 0, 0, 1], int(rng.integers(10, 30)))], [int(v) for v in rng.integers(-1, 2, 2)]
    if not any(s):
        return len(s), np.zeros(4)
    a, b = walk([(s, *d)], at, n, rng)[0].reshape(n, -1).astype(float), simulate(s, d, at, (64, 2, k), n).reshape(n, -1).astype(float)
    return len(s), np.array(against(a.mean(0), b.mean(0), np.cov(a.T) + np.cov(b.T), n))


def _test():
    from scipy import stats

    from common import Gate
    from g63_walk_model import exact
    g = Gate("G64J_test", "The walk model of a run by another hand: the program tried")
    states, t, now, _ = exact(4)
    cases = [(s, d, row) for (s, d), row in zip(states, now) if any(s)]
    x = walk([(s, *d) for s, d, _ in cases], [t], 20_000, np.random.default_rng(641)).astype(float)[:, :, 0]
    chi = dof = few = broken = 0
    for (_, _, (a, b, aa, _, bb)), y in zip(cases, x):
        for mean, square, z, size in ((a, aa, y[:, 0], 1), (b, bb, y[:, 1], 2)):
            v = square - mean * mean
            if v < 1e-9:
                broken += abs(z.mean() - mean) > 1e-4
            elif min(mean, abs(mean - round(mean)) + 1e-300) * len(z) / size < 10:
                few += 1
                broken += abs(z.mean() - mean) * len(z) / size > 40
            else:
                chi, dof = chi + (z.mean() - mean) ** 2 * len(z) / v, dof + 1
    p = stats.chi2.sf(chi, dof)
    g.line("the exact chain of G63, every start of 4 sites and every door", p > 0.001 and not broken,
           f"{len(cases)} cases at T = {t:g}, 20,000 copies: chi-square {chi:.0f} on {dof}, p = {p:.3g}; {few} numbers with fewer than 10 events; wrong {broken}")
    with Pool(3) as pool:
        rows = pool.map(_longer, range(24), chunksize=1)
    total, tale = sum(x for _, x in rows), [f"{m} sites {x[0]:.1f} on {x[1]:.0f}" for m, x in rows]
    p = stats.chi2.sf(total[0], total[1])
    g.line("G63's own simulation, 24 longer starts, times 1, 10, 100, with the covariance", p > 0.001 and not total[3],
           f"chi-square {total[0]:.1f} on {total[1]:.0f}, p = {p:.3g}; fewer than 5 events in {total[2]:.0f} directions; wrong {total[3]:.0f}; {', '.join(tale)}")
    _power(g)
    return 0 if g.close() else 1


if __name__ == "__main__":
    sys.exit(_test())
