"""Work done by G58 in a process of its own.

  python g58_child.py doors              every bad argument in the list must be refused; prints the accepted ones
  python g58_child.py fuzz A E SEED      random histories until A attempts and E rejection-free events are reached (line C),
                                         with the parity of every wall end against the ledger at the end of each (line H)
  python g58_child.py digest             one line per case: state, streams, counters and door ledger after a run (line E)
  python g58_child.py ledger             the ledger counted a second time, flip by flip (line H)
"""
import hashlib
import json
import math
import random
import sys
import time
from pathlib import Path

for place in (Path.cwd(), Path(__file__).resolve().parent.parent):
    if (place / "src").exists():
        sys.path.insert(0, str(place))
        break

import numpy as np  # noqa: E402

from src.lattice import arrival as A  # noqa: E402
from src.lattice import obstacles as O  # noqa: E402
from src.lattice.approximant import make_approximant  # noqa: E402
from src.lattice.long_cells import long_cell  # noqa: E402
from src.lattice.state import PeriodReducer  # noqa: E402
from src.measures import ribbons as R  # noqa: E402
from src.sampler.fast.arrival import ArrivalSampler, flat, moving_front, uniform_ramp  # noqa: E402

LONG, SQUARE = ((5, 3), (21, 13)), (8, 5)
KINDS = ("none", "pore", "pin", "both")
_LAYOUTS = {}


def layout(cell, kind):
    """(state, shape of the obstacle nearest to the seed line or None). Discs of radius 2.6 to 4 where they fit."""
    if (cell, kind) in _LAYOUTS:
        state, shape = _LAYOUTS[(cell, kind)]
        return state.copy(), shape
    state = long_cell(*LONG) if cell == "long" else make_approximant(*SQUARE)
    _, _, _, height = A.frame(state.periods)
    places = {"none": [], "pore": [("pore", 0.22)], "pin": [("pin", 0.22)], "both": [("pore", 0.22), ("pin", 0.72)]}[kind]
    shape = None
    for what, across in places:
        for step in range(40):
            radius = 3.4 if cell == "long" else 2.6
            one = _disc(state.periods, across * height + 0.13 * step, 0.31 * step, radius)
            test = state.copy()
            tiles = O.tidy_tiles(test, O.obstacle_tiles(test, [one])[0])
            for t in tiles:
                test.remove_tile(t) if what == "pore" else test.pin(t)
            try:
                O.check_layout(test)
            except ValueError:
                continue
            state, shape = test, shape or one
            break
        else:
            raise RuntimeError(f"no place for a {what} in {cell}")
    _LAYOUTS[(cell, kind)] = state, shape
    return state.copy(), shape


def _disc(periods, across, along, radius):
    e, normal, _, _ = A.frame(periods)
    f = (across * normal + along * e) @ np.linalg.inv(O.cell_vectors(periods))
    return "disc", float(f[0]), float(f[1]), radius


def maps(cell, kind, bent):
    state, shape = layout(cell, kind)
    if bent and shape is not None:
        try:
            return A.arrival_map(state.periods, "bent", shape)
        except ValueError:                            # reaches the seed line: this cell takes the straight map
            pass
    return A.arrival_map(state.periods)


def wall_signs(s, reduce):
    """{(lower vertex, family): arrow sign of the only tile there} for every open edge with a single arrow."""
    seen = {}
    for base, i, j in s.faces():
        for a, b in ((i, j), (j, i)):
            far = list(base)
            far[b] += 1
            for low, at_base in ((base, True), (tuple(far), False)):
                key = (reduce(tuple(low)), a)
                seen.setdefault(key, []).append((sum(low) + s.index_offset, a, b, at_base))
    return {k: R.sigma(v[0][1], v[0][2], rung_at_base=v[0][3]) for k, v in seen.items() if len(v) == 1 and v[0][0] == 2}


def necks(faces, reduce, offset=0):
    """Pairs of wall ends {(lower vertex, family), (lower vertex, family)} of all necks: two tiles that share an edge of family a and
    whose other a-edges both carry a single arrow and belong to one tile only. No single-arrow rung lies between the two tiles
    (the lower index goes 2, 1 or 3, 2), so both ends can turn in one flip and nothing passes."""
    on = {}
    for t, (base, i, j) in enumerate(faces):
        for a, b in ((i, j), (j, i)):
            far = list(base)
            far[b] += 1
            for low in (base, tuple(far)):
                on.setdefault((reduce(tuple(low)), a), []).append((t, sum(low) + offset))
    rungs = {}
    for key, tiles in on.items():
        for t, level in tiles:
            rungs.setdefault((t, key[1]), []).append((key, level, len(tiles)))
    out = set()
    for key, tiles in on.items():
        if len(tiles) == 2 and tiles[0][1] != 2:
            ends = [next(r for r in rungs[(t, key[1])] if r[0] != key) for t, _ in tiles]
            if all(level == 2 and many == 1 for _, level, many in ends):
                out.add(frozenset(r[0] for r in ends))
    return out


def flagged(s):
    """Wall ends that M9 calls doors."""
    return {(tuple(r[0]), r[1]) for p in s.pieces() if p.ends is not None for r, f in zip(p.ends, p.free) if f}


def digest(s):
    h = hashlib.sha256()
    for a in (s.nb, s.sect, s.idx, s.coord, *(s.streams[k] for k in sorted(s.streams)), s._counts, s._doors):
        h.update(np.ascontiguousarray(a).tobytes())
    return f"{h.hexdigest()[:20]} E {s.energy} t {s.time} stopped {s._stopped}"


# ---------------------------------------------------------------- line B
def doors():
    state, shape = layout("long", "pore")
    clean = long_cell(*LONG)
    straight = A.arrival_map(state.periods)
    s = ArrivalSampler(state, 0.0, seed="G58/doors", arrival=straight)
    front = moving_front(6.0, 0.1, 10.0, 0.0)
    nan, inf, m = math.nan, math.inf, A.ArrivalMap
    other = A.arrival_map(make_approximant(*SQUARE).periods)
    with_nan = straight.table.copy()
    with_nan[3, 4] = nan
    from src.lattice.approximant import make_approximant as ma
    patch = O.round_patch(ma(8, 5), (0.5, 0.5), 6.0)
    patch = patch[0] if isinstance(patch, tuple) else patch
    bad = {
        "beta nan": lambda: ArrivalSampler(state, nan), "beta negative": lambda: ArrivalSampler(state, -1.0),
        "beta text": lambda: ArrivalSampler(state, "2"), "beta bool": lambda: ArrivalSampler(state, True),
        "rule": lambda: ArrivalSampler(state, 0.0, rule="glauber").run_profile(10, flat(1.0)),
        "state without periods": lambda: ArrivalSampler(patch, 0.0),
        "map of another cell": lambda: ArrivalSampler(state, 0.0, arrival=other),
        "table with nan": lambda: ArrivalSampler(state, 0.0, arrival=m(straight.periods, with_nan)),
        "table with inf": lambda: ArrivalSampler(state, 0.0, arrival=m(straight.periods, np.full((4, 4), inf))),
        "table of one point": lambda: ArrivalSampler(state, 0.0, arrival=m(straight.periods, np.zeros((1, 1)))),
        "table of one row": lambda: ArrivalSampler(state, 0.0, arrival=m(straight.periods, np.zeros(9))),
        "empty table": lambda: ArrivalSampler(state, 0.0, arrival=m(straight.periods, np.zeros((0, 0)))),
        "table in place of a map": lambda: ArrivalSampler(state, 0.0, arrival=straight.table),
        "front without a map": lambda: ArrivalSampler(state, 0.0).run_profile(10, front),
        "place without a map": lambda: ArrivalSampler(state, 0.0).arrival_of([[0, 0, 0, 0, 0]]),
        "speed text": lambda: moving_front(6.0, "0.1", 10.0, 0.0), "speed bool": lambda: moving_front(6.0, True, 10.0, 0.0),
        "speed negative": lambda: moving_front(6.0, -0.1, 10.0, 0.0), "speed nan": lambda: moving_front(6.0, nan, 10.0, 0.0),
        "ramp negative": lambda: moving_front(6.0, 0.1, -1.0, 0.0), "ramp text": lambda: moving_front(6.0, 0.1, "10", 0.0),
        "start nan": lambda: moving_front(6.0, 0.1, 10.0, nan), "cold text": lambda: moving_front("6", 0.1, 10.0, 0.0),
        "cold infinite": lambda: moving_front(inf, 0.1, 10.0, 0.0), "duration negative": lambda: uniform_ramp(6.0, -1.0),
        "duration nan": lambda: uniform_ramp(6.0, nan), "duration text": lambda: uniform_ramp(6.0, "9"),
        "hot negative": lambda: uniform_ramp(6.0, 1.0, hot=-1.0), "flat nan": lambda: flat(nan), "flat text": lambda: flat("6"),
        "freeze negative": lambda: s.run_profile(10, front, freeze=-1.0), "freeze nan": lambda: s.run_profile(10, front, freeze=nan),
        "freeze text": lambda: s.run_profile(10, front, freeze="1"), "freeze bool": lambda: s.run_profile(10, front, freeze=True),
        "freeze infinite": lambda: s.run_profile(10, front, freeze=inf),
        "attempts negative": lambda: s.run_profile(-1, front), "attempts half": lambda: s.run_profile(1.5, front),
        "attempts text": lambda: s.run_profile("9", front), "attempts nan": lambda: s.run_profile(nan, front),
        "attempts bool": lambda: s.run_profile(True, front),
        "back in time": lambda: (s.begin(), s.run_to(2.0, front), s.run_to(1.0, front)),
        "clock nan": lambda: s.run_to(nan, front), "clock text": lambda: s.run_to("9", front),
        "advance negative": lambda: s.advance(-5), "advance text": lambda: s.advance("5"), "advance half": lambda: s.advance(0.5),
        "slot too large": lambda: s.flip_reads(s.n, front), "slot negative": lambda: s.flip_reads(-1, front),
        "slot text": lambda: s.flip_reads("3", front), "slot half": lambda: s.flip_reads(2.7, front),
        "time of flip nan": lambda: s.flip_reads(0, front, time=nan), "time of flip text": lambda: s.flip_reads(0, front, time="1"),
        "set_beta nan": lambda: s.set_beta(nan), "set_beta two values": lambda: s.set_beta([1.0, 2.0]),
        "place of four numbers": lambda: s.arrival_of([[0, 0, 0, 0]]), "place nan": lambda: s.arrival_of([[nan, 0, 0, 0, 0]]),
        "map kind": lambda: A.arrival_map(state.periods, "round"), "bent without a shape": lambda: A.arrival_map(state.periods, "bent"),
        "straight with a shape": lambda: A.arrival_map(state.periods, "straight", shape),
        "spacing zero": lambda: A.arrival_map(state.periods, spacing=0.0), "spacing nan": lambda: A.arrival_map(state.periods, spacing=nan),
        "spacing text": lambda: A.arrival_map(state.periods, spacing="1"),
        "shape across the seed line": lambda: A.arrival_map(state.periods, "bent", _disc(state.periods, 2.0, 0.0, 4.0)),
        "shape wider than the cell": lambda: A.arrival_map(state.periods, "bent", _disc(state.periods, 13.0, 0.0, 9.0)),
        "shape unknown": lambda: A.arrival_map(state.periods, "bent", ("square", 0.1, 0.2, 3.0)),
        "radius negative": lambda: A.arrival_map(state.periods, "bent", _disc(state.periods, 13.0, 0.0, -3.0)),
        "radius nan": lambda: A.arrival_map(state.periods, "bent", _disc(state.periods, 13.0, 0.0, nan)),
        "map without periods": lambda: A.arrival_map(None),
    }
    only = sys.argv[2:] or list(bad)
    accepted, odd = [], []
    for name in only:
        try:
            bad[name]()
            accepted.append(name)
        except (ValueError, TypeError, NotImplementedError, IndexError):
            pass
        except Exception as error:                                          # noqa: BLE001
            odd.append(f"{name}: {type(error).__name__}")
    s.verify()
    assert clean.n_vertices
    print(json.dumps({"count": len(only), "names": only, "accepted": accepted, "other errors": odd}))


# ---------------------------------------------------------------- lines C and H (parity)
def random_profile(rng, reach):
    kind = rng.randrange(3)
    if kind == 0:
        return flat(rng.choice([0.0, 1.0, 3.3, 6.0, 40.0, math.inf]))
    cold, hot = rng.choice([0.0, 0.7, 4.0, 6.0, 50.0]), rng.choice([0.0, 0.0, 0.5, 6.0])
    if kind == 1:
        return uniform_ramp(cold, rng.choice([0.0, 1e-3, 3.0, 200.0]), hot)
    return moving_front(cold, rng.choice([0.0, 0.003, 0.3, 10.0, 1e4]), rng.choice([0.0, 1e-6, 2.0, 30.0, 1e3]), rng.uniform(-30, reach), hot)


def fuzz(attempts, events, seed):
    rng = random.Random(f"G58/fuzz/{seed}")
    tried = moved = pieces = histories = ends = passages = narrow = 0
    t0 = time.time()
    while tried < attempts or moved < events:
        cell, kind = rng.choice(("long", "square")), rng.choice(KINDS)
        state, _ = layout(cell, kind)
        table = maps(cell, kind, rng.random() < 0.6)
        s = ArrivalSampler(state, 0.0, seed=f"G58/{seed}/{histories}", arrival=table, rule=rng.choice(["metropolis", "heat_bath"]))
        reduce = PeriodReducer(*s.periods)
        rim = np.array([bin(int(m)).count("1") for m in s.sect]) != (s.nb >= 0).sum(axis=1)
        still = rim | (s.frozen == 1)
        held, before, walls = s.coord[still].copy(), wall_signs(s, reduce), None
        for _ in range(rng.randint(2, 7)):
            counts, deltas, energy = dict(s.counts), dict(s.moves_by_delta), s.energy
            if rng.random() < 0.5 or tried >= attempts:
                if rng.random() < 0.3:
                    s.set_beta(rng.choice([0.0, 0.0, 1.0, 2.5, 5.0, 30.0, math.inf]))
                n = rng.choice([0, 1, 17, s.n, 40 * s.n, 400 * s.n, 2000 * s.n])
                old = s.time
                s.advance(n)
                assert s.time == old + n
                new = {k: s.counts[k] - counts[k] for k in counts}
                assert all(v == 0 for k, v in new.items() if k != "ACCEPTED"), new
                moved += new["ACCEPTED"]
            else:
                if rng.random() < 0.7:
                    s.begin()
                n = rng.choice([0, 1, 17, s.n, 40 * s.n, 300 * s.n])
                s.run_profile(n, random_profile(rng, float(table.table.max())), freeze=rng.choice([None, None, 0.0, 1.5, 20.0]))
                new = {k: s.counts[k] - counts[k] for k in counts}
                assert sum(new.values()) == n, (new, n)
                tried += n + 1
            pieces += 1
            steps = {d: s.moves_by_delta.get(d, 0) - deltas.get(d, 0) for d in s.moves_by_delta}
            assert sum(steps.values()) == new["ACCEPTED"]
            assert sum(d * c for d, c in steps.items()) == s.energy - energy
            assert s.verify() == s.energy == len(s.bad_edges())
            assert set(np.unique(s.idx)) <= {1, 2, 3, 4}
            assert np.array_equal(s.coord[still], held)
        walls, ledger = wall_signs(s, reduce), s.doors()                    # doors() raises if the unnamed counter is not 0
        assert walls.keys() == before.keys() and set(ledger) <= flagged(s) <= set(walls)
        pairs = necks(s.faces(), reduce, s.index_offset)
        for one, two in pairs:
            assert walls[one] - walls[two] == before[one] - before[two] and not {one, two} & set(ledger), (one, two)
        narrow += len(pairs)
        for edge, sign in walls.items():
            if any(edge in pair for pair in pairs):
                continue
            came, left = ledger.get(edge, (0, 0))
            assert sign == before[edge] * (-1) ** (came + left), (edge, before[edge], sign, came, left)
            passages += came + left
        total = s.moves_by_delta
        assert sum(c for c, _ in ledger.values()) == total.get(1, 0) and sum(x for _, x in ledger.values()) == total.get(-1, 0)
        ends += len(walls)
        histories += 1
    print(json.dumps({"histories": histories, "pieces": pieces, "attempts": tried, "events": moved, "wall ends": ends, "passages": passages,
                      "necks": narrow, "seconds": round(time.time() - t0)}))


# ---------------------------------------------------------------- line H (second count)
def neck_layout(rng):
    """The 76-tile cell with a random connected hole of 25 to 45 tiles that leaves at least one neck."""
    for _ in range(3000):
        test = make_approximant(3, 2)
        hole, size = {rng.randrange(len(test.tile_base))}, rng.randint(25, 45)
        while len(hole) < size:
            hole.add(rng.choice([u for t in hole for u in test.neighbours(t) if u not in hole]))
        for t in hole:
            test.remove_tile(t)
        try:
            O.check_layout(test)
        except ValueError:
            continue
        s = ArrivalSampler(test, 0.0, seed="look")
        if necks(s.faces(), PeriodReducer(*s.periods), s.index_offset):
            return test
    raise RuntimeError("no layout with a neck")


def ledger():
    """Attempt by attempt on the 29-, 76- and 199-tile cells: after every accepted flip the arrow signs of all wall ends are made
    anew. A flip turns no end (even energy change), or one end that is flagged as a door (energy change +1 or -1), or the two ends of one neck
    (even change). A ledger filled from the second kind alone (-1: left, +1: came in) must equal the sampler's, name by name."""
    flips = turned = histories = both = 0
    for number in range(60):
        rng = random.Random(f"G58/ledger/{number}")
        state = make_approximant(*rng.choice([(2, 1), (3, 2), (5, 3)]))
        tiles = neck_layout(rng) if number >= 45 else None   # 45 histories round a pore of one corner star, 15 with a neck
        for _ in range(0 if tiles else 200):                 # a random corner star as a pore, sometimes a second one pinned
            test = state.copy()
            v = rng.choice(list(test.slot_vert))
            for t in list(test.vert_tiles[v]):
                test.remove_tile(t)
            if rng.random() < 0.4:
                far = rng.choice(list(test.slot_vert))
                for t in list(test.vert_tiles[far]):
                    test.pin(t)
            try:
                O.check_layout(test)
                tiles = test
                break
            except ValueError:
                continue
        if tiles is None:
            raise RuntimeError("no layout")
        s = ArrivalSampler(tiles, 0.0, seed=f"G58/ledger/{number}", arrival=A.arrival_map(tiles.periods), rule=rng.choice(["metropolis", "heat_bath"]))
        reduce = PeriodReducer(*s.periods)
        now, own, pairs, doors_ = wall_signs(s, reduce), {}, necks(s.faces(), reduce, s.index_offset), flagged(s)
        profile = rng.choice([flat(0.0), flat(1.0), uniform_ramp(3.0, 30.0), moving_front(4.0, 0.2, 3.0, -3.0)])
        for step in range(1500):
            accepted, energy = s.moves, s.energy
            if step % 2:
                s.run_profile(1, profile)
            else:
                s.advance(1)
            if s.moves == accepted:
                continue
            new = wall_signs(s, reduce)
            turns = [k for k in new if new[k] != now[k]]
            delta = s.energy - energy
            if len(turns) == 2:
                assert frozenset(turns) in pairs and delta % 2 == 0, (delta, turns)
                both += 1
                turns = []
            assert len(turns) == abs(delta) % 2 and (len(turns) == 0 or abs(delta) == 1 and turns[0] in doors_), (delta, turns)
            for k in turns:
                came, left = own.get(k, (0, 0))
                own[k] = (came + (delta == 1), left + (delta == -1))
            now = new
            flips += 1
            turned += len(turns)
        assert own == s.doors(), (own, s.doors())
        histories += 1
    print(json.dumps({"histories": histories, "flips": flips, "passages": turned, "neck flips": both}))


# ---------------------------------------------------------------- line E
def digests():
    for cell in ("long", "square"):
        for kind in KINDS:
            for rule in ("metropolis", "heat_bath"):
                state, _ = layout(cell, kind)
                s = ArrivalSampler(state, 0.0, seed=f"G58/{cell}", arrival=maps(cell, kind, True), rule=rule)
                s.run_profile(20 * s.n, flat(0.0))
                s.begin()
                for label, profile, freeze in (("ramp", uniform_ramp(2.0, 60.0), None), ("front", moving_front(4.0, 0.3, 5.0, -8.0), None),
                                               ("stopped front", moving_front(4.0, 0.3, 5.0, -8.0), 2.0)):
                    s.begin()
                    s.run_to(120.0, profile, freeze=freeze)
                    print(f"{label} {cell} {kind} {rule}: {digest(s)}")
                s.set_beta(3.0)
                s.advance(3000 * s.n)
                s.set_beta(math.inf)
                s.advance(50 * s.n)
                print(f"advance {cell} {kind} {rule}: {digest(s)}")


if __name__ == "__main__":
    what = sys.argv[1]
    if what == "fuzz":
        fuzz(int(float(sys.argv[2])), int(float(sys.argv[3])), sys.argv[4] if len(sys.argv) > 4 else "0")
    else:
        {"doors": doors, "digest": digests, "ledger": ledger}[what]()
