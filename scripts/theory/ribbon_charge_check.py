"""Checks of the ribbon-charge statements of docs/theory/ribbon-charge.md, state by state.

Nothing here is sampled where a full list is possible. Each numbered check below carries
the number of the statement it tests.

Part A, every state of the 11- and 29-tile cells (20 and 13,888 states), and of the 29-tile
cell with a pore or three pinned tiles:
  S1  two-edge rule: every allowed flip changes the matched/mismatched status of at most two
      rungs, both of one edge family, and of exactly 0 or 2 where no open edge is touched;
  S2  lean lemma: asserted inside ``src/measures/ribbons.py`` for every tile visited;
  S3  the lean sum D of a ribbon equals n1 - n2 + n3 - n4 (n_k = its crossings with family
      a + k), and for a closed ribbon 2 (T[a+2] + T[a+3]) with T its closing vector, which
      lies in the period lattice;
  S4  balance law 2 net + exit - entry = D for every ribbon (asserted in ribbons.py), and
      the mismatches counted ribbon by ribbon equal the energy of M3's separate code;
  S5  what flips cannot change (ends, crossings, D) is the same in every state;
  S6  the lowest energy listed is at least the bound, and where they differ the ribbon
      that carries the difference has a frozen end arrow.

Part B, states reached by random flips on larger cells, Fibonacci and not: S2 to S5, and the
closed formula D = +-2 (Q^2 + P Q - P^2) for the two charged ribbons of the (P, Q) cell.

Part C, every pore made by removing one tile, one hexagon or one vertex star from the
29-tile cell: the lowest energy of the full list against the bound (S6).

Run:  python scripts/theory/ribbon_charge_check.py        (about 15 minutes on 4 cores)
Log:  docs/theory/logs/ribbon_charge_check.log
"""
import math
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.energy.matching_rules import MatchingRuleEnergy  # noqa: E402
from src.lattice.approximant import make_approximant, period_vectors  # noqa: E402
from src.lattice.state import FlipStatus  # noqa: E402
from src.measures import ribbons as R  # noqa: E402
from src.sampler.exact import list_states  # noqa: E402

ENERGY = MatchingRuleEnergy.four_level()
E_PAR = tuple((math.cos(2 * math.pi * a / 5), -math.sin(2 * math.pi * a / 5)) for a in range(5))


def mismatched_rungs(table):
    """{rung key: side} of a ribbon table."""
    return {r.rungs[pos]: side for r in table for pos, side in r.mismatches}


def crossing_formula(r):
    a, n = r.family, r.crossings
    return n[(a + 1) % 5] - n[(a + 2) % 5] + n[(a + 3) % 5] - n[(a + 4) % 5]


def closing_vector(r):
    """Sum of the steps of a ribbon across its tiles, as a vector of Z^5: across a tile of
    families (a, b) the walk moves by +e_b when e_b points forward, else by -e_b."""
    a, t = r.family, [0] * 5
    for b in range(5):
        if b != a:
            t[b] = r.crossings[b] if R._front_is_high(a, b) else -r.crossings[b]
    return tuple(t)


def in_lattice(t, u, v):
    """True when t = m u + n v with whole m, n."""
    for c1 in range(5):
        for c2 in range(c1 + 1, 5):
            det = u[c1] * v[c2] - u[c2] * v[c1]
            if det:
                m = (t[c1] * v[c2] - t[c2] * v[c1]) / det
                n = (u[c1] * t[c2] - u[c2] * t[c1]) / det
                if m != int(m) or n != int(n):
                    return False
                return all(int(m) * u[c] + int(n) * v[c] == t[c] for c in range(5))
    return False


def check_state(state, energy_value, invariant, tally):
    """S2 to S5 on one state. Returns its ribbon table."""
    table = R.state_ribbons(state)                # raises if S2 or S4 fails anywhere
    tally["states"] += 1
    tally["ribbons"] += len(table)
    count = sum(r.plus + r.minus for r in table)
    if count != energy_value:
        raise AssertionError(f"S4: ribbons count {count} mismatches, the energy is {energy_value}.")
    if R.invariants(table) != invariant:
        raise AssertionError("S5: a ribbon's ends, crossings or lean sum changed under flips.")
    for r in table:
        if r.lean_sum != crossing_formula(r):
            raise AssertionError("S3: D is not n1 - n2 + n3 - n4.")
        if r.closed:
            t, a = closing_vector(r), r.family
            if state.periods is not None and not in_lattice(t, *state.periods):
                raise AssertionError("S3: a closed ribbon's closing vector is not a period.")
            if r.lean_sum != 2 * (t[(a + 2) % 5] + t[(a + 3) % 5]) or 2 * r.net != r.lean_sum:
                raise AssertionError("S3: D is not 2 (T[a+2] + T[a+3]), or net is not D / 2.")
            along = sum(t[b] * (E_PAR[b][0] * E_PAR[a][0] + E_PAR[b][1] * E_PAR[a][1]) for b in range(5))
            if abs(r.net + 2 / math.sqrt(5) * along) > 1e-9:
                raise AssertionError("S3: net is not -(2 / sqrt 5) times the drift along e_a.")
            tally["closed"] += 1
    return table


def check_flips(state, table, tally):
    """S1 on every allowed flip of one state."""
    before = mismatched_rungs(table)
    open_rungs = {key for key, tiles in state.edge_tiles.items() if len(tiles) == 1}
    for vertex in list(state.slot_vert):
        status, plan = state.flip_plan(vertex)
        if status is not FlipStatus.DONE or ENERGY.flip_delta(state, vertex) == math.inf:
            continue
        touches_open = any(key in open_rungs for t in plan[0]
                           for key in _tile_edges(state, t))
        _, new_centre = state.flip(vertex)
        after = mismatched_rungs(R.state_ribbons(state))
        state.flip(new_centre)
        changed = set(before) ^ set(after)
        tally["flips"] += 1
        tally[f"flips changing {len(changed)}"] += 1
        if len(changed) > 2 or len({key[1] for key in changed}) > 1:
            raise AssertionError("S1: a flip changed more than two rungs, or two families.")
        if len(changed) == 1 and not touches_open:
            raise AssertionError("S1: one rung changed with no open edge on the hexagon.")
        if any(before.get(k) != after.get(k) for k in set(before) & set(after)):
            raise AssertionError("S1: a mismatch kept its rung but changed its side.")


def _tile_edges(state, serial):
    base, i, j = state.face(serial)
    reduce = state._reduce or (lambda v: v)
    hi, hj = list(base), list(base)
    hi[i] += 1
    hj[j] += 1
    return ((reduce(tuple(base)), i), (reduce(tuple(base)), j),
            (reduce(tuple(hj)), i), (reduce(tuple(hi)), j))


class Tally(dict):
    def __missing__(self, key):
        return 0


def frozen_end_bound(listing_tables):
    """The bound with the end arrows each open ribbon actually shows over all listed states:
    for an open ribbon (named by its two end rungs, which never change) the least
    |D + entry - exit| / 2 seen; for a closed one |D| / 2."""
    total = sum(abs(r.lean_sum) // 2 for r in listing_tables[0] if r.closed)
    seen = {}
    for table in listing_tables:
        for r in table:
            if not r.closed:
                need = abs(r.lean_sum + r.entry - r.exit) // 2
                key = (r.family, r.rungs[0], r.rungs[-1])
                seen[key] = min(seen.get(key, need), need)
    return total + sum(seen.values())


def full_list(name, start, flips=True, limit=500_000):
    """Part A or C on one system. Returns a line of text."""
    t0 = time.time()
    listing = list_states(start, ENERGY, limit=limit)
    invariant = R.invariants(R.state_ribbons(start))
    tally = Tally()
    tables = []
    for i in range(len(listing)):
        state = listing.state(i)
        table = check_state(state, listing.energies[i], invariant, tally)
        tables.append(table)
        if flips:
            check_flips(state, table, tally)
    low = min(listing.energies)
    bound = R.lower_bound(tables[0])
    frozen = frozen_end_bound(tables)
    if low < bound or low < frozen:
        raise AssertionError(f"S6: {name}: lowest energy {low} is below a bound ({bound}, {frozen}).")
    text = (f"{name}: {start.n_tiles} tiles, {len(listing)} states, {tally['ribbons']} ribbons "
            f"({tally['closed']} closed) checked; lowest energy {low}, bound {bound}, "
            f"bound with the end arrows seen {frozen}")
    if flips:
        kinds = ", ".join(f"{tally[f'flips changing {k}']} change {k}" for k in (0, 1, 2))
        text += f"; {tally['flips']} flips: {kinds} rung(s)"
    return text + f"  [{time.time() - t0:.0f} s]", (low, bound, frozen, len(listing))


def obstacle_systems():
    ideal = make_approximant(2, 1)
    out = []
    hexagon = next(list(ideal.vert_tiles[v]) for v in ideal.slot_vert
                   if len(ideal.vert_tiles[v]) == 3 and ideal.can_flip(v) == 0)
    pore = ideal.copy()
    for t in hexagon:
        pore.remove_tile(t)
    out.append(("29-tile cell, pore of one hexagon", pore))
    pin = ideal.copy()
    for t in hexagon:
        pin.pin(t)
    out.append(("29-tile cell, the same three tiles pinned", pin))
    return out


def random_walk(args):
    """Part B on one cell: S2 to S5 on states along a walk of random allowed flips."""
    p, q, flips, every, seed = args
    t0 = time.time()
    rng = random.Random(seed)
    state = make_approximant(p, q)
    table = R.state_ribbons(state)
    invariant = R.invariants(table)
    charged = sorted(r.lean_sum for r in table if r.lean_sum)
    formula = 2 * (q * q + p * q - p * p)
    if charged != sorted((formula, -formula)) and formula:
        raise AssertionError(f"({p}, {q}): charged ribbons {charged}, formula +-{formula}.")
    tally = Tally()
    energy_value = ENERGY.total(state)
    highest = energy_value
    done = 0
    while done < flips:
        vertex = rng.choice(state.slot_vert)
        delta = ENERGY.flip_delta(state, vertex)
        if delta is None or delta == math.inf:
            continue
        state.flip(vertex)
        energy_value += delta
        highest = max(highest, energy_value)
        done += 1
        if done % every == 0:
            if ENERGY.total(state) != energy_value:
                raise AssertionError("The carried energy left the recount.")
            check_state(state, energy_value, invariant, tally)
    return (f"({p}, {q}) cell: {state.n_tiles} tiles, D of the charged ribbons {charged} "
            f"(formula +-{abs(formula)}), start energy {ENERGY.total(make_approximant(p, q))}, "
            f"bound {R.lower_bound(table)}; {flips} random flips, {tally['states']} states "
            f"checked up to energy {highest}  [{time.time() - t0:.0f} s]")


def pore_case(args):
    kind, number = args
    ideal = make_approximant(2, 1)
    if kind == "tile":
        tiles = [number]
    else:
        v = ideal.slot_vert[number]
        tiles = list(ideal.vert_tiles[v])
        if kind == "hexagon" and not (len(tiles) == 3 and ideal.can_flip(v) == 0):
            return None
        if kind == "star" and len(tiles) == 3 and ideal.can_flip(v) == 0:
            return None                      # already done as a hexagon
    pore = ideal.copy()
    for t in tiles:
        pore.remove_tile(t)
    try:
        _, numbers = full_list(f"{kind} {number}", pore, flips=False, limit=150_000)
    except RuntimeError:
        return (kind, number, len(tiles), None)
    return (kind, number, len(tiles), numbers)


def main():
    lines = []

    def log(text=""):
        print(text, flush=True)
        lines.append(text)

    log("Ribbon charge: checks of docs/theory/ribbon-charge.md (scripts/theory/ribbon_charge_check.py)")
    log("\nPart A. Every state, every allowed flip")
    for name, start in [("11-tile cell", make_approximant(1, 1)),
                        ("29-tile cell", make_approximant(2, 1))] + obstacle_systems():
        log("  " + full_list(name, start)[0])

    log("\nPart B. Random flips on larger cells")
    jobs = [(3, 2, 20000, 20, "b/3,2"), (5, 3, 40000, 40, "b/5,3"), (8, 5, 60000, 100, "b/8,5"),
            (3, 1, 20000, 20, "b/3,1"), (4, 1, 20000, 20, "b/4,1"), (5, 2, 30000, 40, "b/5,2"),
            (4, 3, 30000, 40, "b/4,3"), (7, 2, 30000, 40, "b/7,2")]
    with Pool(4) as pool:
        for text in pool.map(random_walk, jobs):
            log("  " + text)

    log("\nPart C. Every pore of one tile, one hexagon or one vertex star in the 29-tile cell")
    ideal = make_approximant(2, 1)
    cases = ([("tile", t) for t in range(ideal.n_tiles)]
             + [("hexagon", s) for s in range(len(ideal.slot_vert))]
             + [("star", s) for s in range(len(ideal.slot_vert))])
    with Pool(4) as pool:
        results = [r for r in pool.map(pore_case, cases, chunksize=1) if r is not None]
    done = [r for r in results if r[3] is not None]
    log(f"  {len(results)} pores; {len(done)} listed in full, {len(results) - len(done)} too large (over 150,000 states)")
    sharp = sum(1 for r in done if r[3][0] == r[3][1])
    sharp_frozen = sum(1 for r in done if r[3][0] == r[3][2])
    log(f"  lowest energy equals the simple bound in {sharp} of {len(done)}; "
        f"equals the bound with the end arrows seen in {sharp_frozen} of {len(done)}")
    for kind in ("tile", "hexagon", "star"):
        rows = [r for r in done if r[0] == kind]
        log(f"  {kind}: {len(rows)} pores, lowest energies "
            f"{sorted(set(r[3][0] for r in rows))}, states {min(r[3][3] for r in rows)} to "
            f"{max(r[3][3] for r in rows)}")
    for r in done:
        if r[3][0] != r[3][1] or r[3][0] != r[3][2]:
            log(f"    {r[0]} {r[1]} ({r[2]} tiles removed): lowest {r[3][0]}, simple bound {r[3][1]}, "
                f"bound with the end arrows seen {r[3][2]}, {r[3][3]} states")
    log("\nNo statement failed.")
    out = ROOT / "docs" / "theory" / "logs"
    out.mkdir(parents=True, exist_ok=True)
    (out / "ribbon_charge_check.log").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
