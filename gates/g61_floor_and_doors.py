"""G61. M9's lemma, the floor and the door flags on full listings (gates/protocols/m9.md).

Layouts: the ideal 29-tile cell with every connected set of 1, 2 or 3 tiles (joined by shared edges) taken away, and with every
such set pinned, if obstacles.check_layout accepts it; more than 300 of them: 300 drawn with numpy.random.default_rng(61).
For each, exact.list_states lists every tiling flips can reach (absolute names) and every flip between two of them.
``pieces`` of src/measures/forced.py is read in every state. The arrow signs of the wall ends are made a second time by
the runner's own function (g58_child.wall_signs' rule: the one tile on an open 2-3 edge and ribbons.sigma).

A. Family, end rungs, number of tiles, D, least and door flags of every piece are the same in every state of a listing
   (closed ribbons without a fixed tile have no end rungs; they are compared as a list).
B. 2 net + exit - entry = D in every state for every piece. At a pinned end the mismatch on the shared rung is counted in net by
   M9, so there the pinned tile's sign stands in place of the end tile's. Beside: the mismatches of all pieces and those
   on edges between fixed tiles add up to the energy of the listing.
C. Sum of least, plus the mismatches no flip can change, is not above the lowest energy of the listing. Reported: how often it is
   reached.
D. A wall end whose sign differs between two states is flagged as a door, or is an end of a neck (two tiles between two walls, no
   single-arrow rung between them; found by g58_child.necks from the tiles alone). The signs of ``pieces`` equal the runner's own.
   Reported: flagged doors that never turn.
E. The number of values of net of a piece over a listing is at most its number of doors + 1; pieces of class M and Z (as
   scripts/m9/common.class_of) have one value.
F. Every flip between two listed states turns no wall end (even energy change), or one end flagged as a door (odd change), or the two
   ends of one neck (even change). (Corrected 25 December, before the run: "none turns two" was false.)
A listing beyond 2e6 states is left out and counted; more than a tenth left out: INCOMPLETE.

Run:  python gates/g61_floor_and_doors.py [WORKERS]
"""
import json
import sys
import time
from itertools import combinations
from multiprocessing import Pool

import numpy as np

import m8_tools as T
from common import Gate
from g58_child import necks

from src.energy.matching_rules import MatchingRuleEnergy
from src.lattice import obstacles as O
from src.lattice.approximant import make_approximant
from src.lattice.state import PeriodReducer
from src.measures import ribbons as R
from src.measures.forced import pieces
from src.sampler import exact

OUT = T.ROOT / "data" / "gates" / "m9" / "G61"
LIMIT, MOST = 2_000_000, 300


def connected_sets(state):
    """Sorted tuples of 1, 2 or 3 tiles joined by shared edges."""
    near = {t: set(state.neighbours(t)) - {t} for t in range(len(state.tile_base))}
    out = {(t,) for t in near}
    out |= {tuple(sorted((t, u))) for t in near for u in near[t]}
    out |= {tuple(sorted(c)) for t in near for a, b in combinations(near[t], 2) for c in [{t, a, b}] if len(c) == 3}
    return sorted(out, key=lambda c: (len(c), c))


def make(job):
    kind, tiles = job
    state = make_approximant(2, 1)
    for t in tiles:
        state.remove_tile(t) if kind == "pore" else state.pin(t)
    return state


def layouts():
    """(drawn layouts, number of valid ones, number of sets tried)."""
    sets, good = connected_sets(make_approximant(2, 1)), []
    for kind in ("pore", "pin"):
        for tiles in sets:
            try:
                O.check_layout(make((kind, tiles)))
                good.append((kind, tiles))
            except ValueError:
                pass
    if len(good) > MOST:
        pick = np.random.default_rng(61).choice(len(good), MOST, replace=False)
        return [good[k] for k in sorted(pick)], len(good), 2 * len(sets)
    return good, len(good), 2 * len(sets)


def edge_signs(faces, reduce):
    """{(lower vertex, family): [arrow sign asked for by each tile there]} on the edges from index 2 to 3."""
    seen = {}
    for t, (base, i, j) in enumerate(faces):
        for a, b in ((i, j), (j, i)):
            far = list(base)
            far[b] += 1
            for low, at_base in ((base, True), (tuple(far), False)):
                if sum(low) == 2:
                    seen.setdefault((reduce(tuple(low)), a), []).append((t, R.sigma(a, b, rung_at_base=at_base)))
    return seen


def one(job):
    from scripts.m9.common import class_of
    t0, state = time.time(), make(job)
    try:
        listing = exact.list_states(state, MatchingRuleEnergy.four_level(), limit=LIMIT)
    except RuntimeError:
        return {"job": job, "left out": True}
    reduce = PeriodReducer(*state.periods)
    present = [t for t in range(len(state.tile_base)) if state.tile_present[t]]
    pinned = [bool(state.tile_pinned[t]) for t in present]
    out = {"job": job, "states": len(listing), "A": 0, "B": 0, "energy": 0, "D signs": 0, "D": 0, "E": 0, "F": 0, "flips": 0, "pieces": 0}
    first, nets, walls, fixed = None, {}, [], None
    for i in range(len(listing)):
        faces = [listing.faces[i][t] for t in present]
        now = pieces(faces, pinned, state.periods, state.index_offset)
        signs = edge_signs(faces, reduce)
        wall = {k: v[0][1] for k, v in signs.items() if len(v) == 1}
        still = sum(1 for v in signs.values() if len(v) == 2 and v[0][1] != v[1][1] and pinned[v[0][0]] and pinned[v[1][0]])
        named = {(p.family, p.ends): (p.start, p.end, len(p.tiles), p.lean_sum, p.least, p.free) for p in now if p.ends is not None}
        loose = sorted((p.family, len(p.tiles), p.lean_sum, p.least) for p in now if p.ends is None)
        if first is None:
            first, fixed = (named, loose), still
            low = min(listing.energies)
            out |= {"pieces": len(now), "floor": sum(p.least for p in now) + still, "lowest": low, "classes": {c: sum(class_of(p) == c for p in now) for c in "MZF"}}
        out["A"] += (named, loose) != first or len(named) + len(loose) != len(now) or still != fixed
        for p in now:
            ends = []
            for kind, rung, sign in ((p.start, 0, p.entry), (p.end, 1, p.exit)):
                key = None if p.ends is None else (tuple(p.ends[rung][0]), p.ends[rung][1])
                here = signs.get(key, [])
                if kind == "wall":
                    out["D signs"] += sign != wall.get(key, 0)
                elif kind == "pin":                              # the pinned tile's own sign on the shared rung
                    sign = next((s for t, s in here if pinned[t]), 0)
                ends.append(sign)
            out["B"] += 2 * p.net + ends[1] - ends[0] != p.lean_sum
            if p.ends is not None:
                nets.setdefault((p.family, p.ends), (set(), p))[0].add(p.net)
        out["energy"] += sum(sum(map(abs, p.sides)) for p in now) + still != listing.energies[i]
        walls.append(wall)
        if i == 0:
            pairs = necks(faces, reduce)
    names = sorted(walls[0])
    table = np.array([[w[k] for k in names] for w in walls], dtype=int).reshape(len(walls), len(names))
    turning = {k for c, k in enumerate(names) if len(set(table[:, c])) > 1}
    doors = {(tuple(r[0]), r[1]) for _, p in nets.values() for r, f in zip(p.ends, p.free) if f}
    narrow = {k for pair in pairs for k in pair}
    out["D"] = len(turning - doors - narrow) + len(doors & narrow)
    out |= {"wall ends": len(names), "doors": len(doors), "doors that never turn": len(doors - turning), "necks": len(pairs), "neck flips": 0}
    for values, p in nets.values():
        out["E"] += len(values) > sum(p.free) + 1 or (class_of(p) != "F" and len(values) != 1)
    for i, moves in enumerate(listing.moves):
        for j, d in moves:
            turned = [names[c] for c in np.nonzero(table[i] != table[j])[0]]
            neck = len(turned) == 2 and frozenset(turned) in pairs
            out["flips"] += 1
            out["neck flips"] += neck
            out["F"] += not (d % 2 == 0 if neck or not turned else len(turned) == 1 and d % 2 == 1 and turned[0] in doors)
    out["seconds"] = round(time.time() - t0, 1)
    return out


def main(workers):
    jobs, valid, tried = layouts()
    OUT.mkdir(parents=True, exist_ok=True)
    path, done = OUT / "layouts.jsonl", {}
    if path.exists():
        done = {(r["job"][0], tuple(r["job"][1])): r for r in map(json.loads, path.read_text().splitlines())}
    with Pool(workers) as pool, open(path, "a") as out:
        for r in pool.imap_unordered(one, [j for j in jobs if j not in done], chunksize=1):
            done[(r["job"][0], tuple(r["job"][1]))] = r
            out.write(json.dumps(r) + "\n")
            out.flush()
    rows = [done[j] for j in jobs]
    kept = [r for r in rows if not r.get("left out")]
    g = Gate("G61", "The lemma, the floor and the door flags on full listings")
    total = lambda key: sum(r[key] for r in kept)                                             # noqa: E731
    share = len(rows) - len(kept)
    base = (f"{len(kept)} layouts ({sum(j[0] == 'pore' for j in jobs)} pores, {sum(j[0] == 'pin' for j in jobs)} pins; {valid} valid of {tried} sets), "
            f"{total('states'):,} states")
    lines = {
        "A pieces are for ever": (total("A") == 0, f"{base}, {total('pieces')} pieces; states in which something differs: {total('A')}"),
        "B balance law": (total("B") == 0 and total("energy") == 0, f"broken for {total('B')} pieces; states whose mismatches do not add up to the energy: {total('energy')}"),
        "C floor": (all(r["floor"] <= r["lowest"] for r in kept), f"above the lowest energy in {sum(r['floor'] > r['lowest'] for r in kept)} layouts; reached in "
                    f"{sum(r['floor'] == r['lowest'] for r in kept)} of {len(kept)} (pores {sum(r['floor'] == r['lowest'] for r in kept if r['job'][0] == 'pore')}, pins "
                    f"{sum(r['floor'] == r['lowest'] for r in kept if r['job'][0] == 'pin')}); largest gap {max(r['lowest'] - r['floor'] for r in kept)}"),
        "D door flags": (total("D") == 0 and total("D signs") == 0, f"{total('wall ends')} single-arrow wall ends, {total('doors')} flagged as doors; {total('necks')} necks; ends that turn and are neither: {total('D')}; "
                         f"signs that differ from the runner's: {total('D signs')}; flagged doors that never turn: {total('doors that never turn')}"),
        "E turnstile": (total("E") == 0, f"pieces with too many values of net: {total('E')}; classes M, Z, F: " + ", ".join(str(sum(r["classes"][c] for r in kept)) for c in "MZF")),
        "F parity of the flips": (total("F") == 0, f"{total('flips'):,} flips, {total('neck flips'):,} of them turn a neck; broken {total('F')}")}
    for name, (good, text) in lines.items():
        if share > len(rows) / 10:
            g.unjudged(name, f"{share} of {len(rows)} listings pass the limit", text)
        else:
            g.line(name, good, text + (f"; {share} layouts left out" if share else ""))
    g.close()


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 4)
