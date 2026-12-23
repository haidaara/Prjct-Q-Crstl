"""G04. The cell generator on every (P, Q) from -3 to 13 with 20 shift sets each.

Pass line (fixed before the run): every call either returns a tiling that passes the full
check of src/lattice/checks.py (tables, single lift, edge-to-edge without overlap), has the
tile count of Tang and Jaric Eq. 6.9 and keeps every index within 1..4, or refuses with a
ValueError (SingularGrid is one). Any other exception, and any returned state that fails
a check, fails the line of its (P, Q).
"""
import random
from fractions import Fraction
from multiprocessing import Pool

from common import Gate
from src.lattice.approximant import DEFAULT_SHIFTS, expected_tile_count, make_approximant, period_vectors
from src.lattice.checks import full_check, index_histogram


def shift_sets():
    rng = random.Random("G04/shifts")
    sets = [None, (0, 0, 0, 0), (Fraction(1, 2),) * 4, (Fraction(1, 5),) * 4,
            (Fraction(1, 3), Fraction(-1, 3), 0, 0), tuple(-x for x in DEFAULT_SHIFTS)]
    while len(sets) < 20:
        sets.append(tuple(Fraction(rng.randint(-99, 99), rng.choice((7, 11, 13, 97, 101))) for _ in range(4)))
    return sets


def one(pq):
    p, q = pq
    valid = refused = 0
    bad = []
    for shifts in shift_sets():
        try:
            state = make_approximant(p, q, shifts)
        except ValueError:
            refused += 1
            continue
        except Exception as error:                       # any other exception is a failure
            bad.append(f"{type(error).__name__}: {str(error)[:60]}")
            continue
        try:
            full_check(state)
            assert state.n_tiles == expected_tile_count(*period_vectors(p, q))
            assert set(index_histogram(state)) <= {1, 2, 3, 4}
            valid += 1
        except AssertionError as error:
            bad.append(f"returned an invalid tiling: {str(error)[:60]}")
    return pq, valid, refused, bad


if __name__ == "__main__":
    gate = Gate("G04", "Cell generator: valid tiling or named refusal")
    grid = [(p, q) for p in range(-3, 14) for q in range(-3, 14)]
    with Pool(4) as pool:
        results = pool.map(one, grid, chunksize=4)
    wrong = [(pq, bad) for pq, _, _, bad in results if bad]
    for pq, valid, refused, bad in results:
        if bad:
            gate.line(f"(P, Q) = {pq}", False, f"{len(bad)} of 20 calls wrong; first: {bad[0]}")
    good = [r for r in results if not r[3]]
    gate.line("cells with every call valid or refused", not wrong,
              f"{len(good)} of {len(grid)}; valid tilings {sum(r[1] for r in good)}, refusals {sum(r[2] for r in good)}")
    if wrong:
        signs = sorted({(pq[0] > pq[1], pq[0] >= 0, pq[1] >= 0) for pq, _ in wrong})
        gate.finding("S2", f"make_approximant returns an invalid tiling without error on {len(wrong)} (P, Q) pairs "
                           f"(pattern P>Q, P>=0, Q>=0 among them: {signs}). No run of M1-M7 uses these cells.")
    gate.close()
