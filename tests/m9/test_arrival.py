"""M9 unit tests: the arrival map, the sampler with a front that passes pores and pins, and the
mismatches forced by fixed parts."""
import math
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "m8"))

from exact_profile import E, Listing  # noqa: E402
from src.energy.matching_rules import MatchingRuleEnergy  # noqa: E402
from src.lattice import arrival as A  # noqa: E402
from src.lattice import obstacles as O  # noqa: E402
from src.lattice.approximant import make_approximant  # noqa: E402
from src.lattice.long_cells import long_cell, long_periods  # noqa: E402
from src.measures import ribbons as R  # noqa: E402
from src.measures.forced import least, state_pieces  # noqa: E402
from src.sampler import fast  # noqa: E402
from src.sampler.exact import list_states  # noqa: E402
from src.sampler.fast import stream_seed  # noqa: E402

pytestmark = pytest.mark.skipif(not fast.available(), reason="no C compiler")
if fast.available():
    from src.sampler.fast.arrival import ArrivalSampler, flat, moving_front, uniform_ramp  # noqa: E402
    from src.sampler.fast.front import FrontSampler  # noqa: E402
    from src.sampler.fast.open import OpenSampler  # noqa: E402

ENERGY = MatchingRuleEnergy.four_level()


def with_strip(state, half_width):
    """Pins the tiles whose centre lies within ``half_width`` of the seed line (M8's strip)."""
    _, normal, _, height = A.frame(state.periods)
    s = O.tile_centres(state) @ normal
    for t in np.flatnonzero(np.abs(s - height * np.floor(s / height + 0.5)) <= half_width):
        state.pin(int(t))
    return state


def long_layout(shape=None, kind="pore", strip=1.5):
    """A cell of 1,364 tiles, 21 edge lengths along the front and 55 across, with a pore or pin."""
    state = with_strip(long_cell((8, 5), (21, 13)), strip)
    if shape is not None:
        for t in O.tidy_tiles(state, O.obstacle_tiles(state, [shape])[0]):
            state.remove_tile(t) if kind == "pore" else state.pin(t)
    O.check_layout(state)
    return state


def place(periods, across, along=None):
    """Fractions of the cell of the point at this distance from the seed line."""
    e, normal, breadth, _ = A.frame(periods)
    f = np.linalg.solve(O.cell_vectors(periods).T, across * normal + (breadth / 2 if along is None else along) * e)
    return float(f[0]), float(f[1])


SHAPE = ("disc", *place(long_periods((8, 5), (21, 13)), 13.0), 4.0)


# ---------------------------------------------------------------- the arrival map
def disc_formula(x, y, centre, radius):
    """Shortest way from the line y = 0 to (x, y) round a disc at (0, centre), by geometry."""
    d = y - centre
    r = math.hypot(x, d)
    if abs(x) >= radius or d < 0 or r <= radius:
        return y
    turn = math.atan2(d, abs(x)) - math.acos(radius / r)          # from the side of the disc to the tangent point
    return centre + radius * turn + math.sqrt(r * r - radius * radius)


def test_bent_map_of_a_disc_is_the_way_round_it():
    periods = long_periods((8, 5), (21, 13))
    m = A.arrival_map(periods, "bent", SHAPE, spacing=0.2)
    s = ArrivalSampler(long_layout(SHAPE), 0.0, seed=0, arrival=m)
    e, normal, breadth, height = A.frame(periods)
    rng = np.random.default_rng(5)
    x, y = rng.uniform(-breadth / 2, breadth / 2, 4000), rng.uniform(0.3, height / 2 - 0.5, 4000)
    keep = np.hypot(x, y - 13.0) > 4.3
    x, y = x[keep], y[keep]
    points = (breadth / 2 + x)[:, None] * e + y[:, None] * normal
    f = points @ np.linalg.inv(O.cell_vectors(periods))
    got = np.zeros(len(f))
    s._moving.qc9_arrival(len(f), np.ascontiguousarray(f).ravel(), s._arrival, *s._table_shape, got)
    want = np.array([disc_formula(a, b, 13.0, 4.0) for a, b in zip(x, y)])
    want = np.minimum(want, height - y)
    assert (want > y + 0.5).sum() > 50                            # the shadow is there
    assert np.abs(got - want).max() < 0.12                        # kinks are blurred by one grid step
    assert np.median(np.abs(got - want)) < 0.005


def test_a_nearly_round_ellipse_gives_the_map_of_the_disc_which_is_nowhere_a_shorter_way():
    periods = long_periods((8, 5), (21, 13))
    disc = A.arrival_map(periods, "bent", SHAPE).table
    almost = A.arrival_map(periods, "bent", ("ellipse", SHAPE[1], SHAPE[2], 4.0, 3.9999, 30.0)).table
    straight = A.arrival_map(periods).table
    f1, f2 = np.meshgrid(*(np.arange(g) / g for g in disc.shape), indexing="ij")
    points = np.stack([f1.ravel(), f2.ravel()], axis=1) @ O.cell_vectors(periods)
    outside = ~O.inside(SHAPE, points, periods).reshape(disc.shape)       # inside, only the rim is ever read
    assert np.abs(disc - almost)[outside].max() < 1e-3
    # the longest delay is at the back of the disc: a quarter of the rim instead of the radius. The arms can
    # therefore reach the middle of the cell after the other front would have, and A can pass H / 2 a little.
    delay = (disc - straight)[outside]
    longest = 4.0 * (np.pi / 2 - 1)
    assert delay.min() >= -1e-9 and longest - 0.25 < delay.max() <= longest + 1e-9


# ---------------------------------------------------------------- against the older kernels
@pytest.mark.parametrize("rule", ["metropolis", "heat_bath"])
def test_without_a_pore_it_repeats_the_front_sampler_move_for_move(rule):
    state = with_strip(long_cell((8, 5), (21, 13)), 1.5)
    new = ArrivalSampler(state, 0.0, seed="same", arrival=A.arrival_map(state.periods), rule=rule)
    old = FrontSampler(long_cell((8, 5), (21, 13)), 0.0, seed="same", seed_strip=1.5, rule=rule)
    assert np.array_equal(new.frozen, old.frozen)
    history = [(flat(0.0), 30.0), (uniform_ramp(3.0, 40.0), 60.0), (moving_front(4.0, 0.3, 5.0, start=-3.5), 80.0),
               (flat(math.inf), 5.0)]
    for profile, sweeps in history:
        for f in (new, old):
            f.begin()
            f.run_to(sweeps, profile)
        assert new.energy == old.energy == new.verify()
        # the arrival length is interpolated: it may differ from the distance by rounding only
        assert np.array_equal(new.coord, old.coord) and np.array_equal(new.nb, old.nb)
        assert np.array_equal(new.streams["pick"], old.pick) and np.array_equal(new.streams["accept"], old.accept)


@pytest.mark.parametrize("kind", ["pore", "pin"])
def test_at_one_temperature_it_repeats_the_open_sampler(kind):
    a = ArrivalSampler(long_layout(SHAPE, kind), 0.0, seed="open")
    b = OpenSampler(long_layout(SHAPE, kind), 0.0, seed="open")
    for beta in (0.0, 1.5, 3.0):
        b.set_beta(beta)
        a.run_profile(a.n * 40, flat(beta))
        b.run_plain(b.n * 40)
        assert np.array_equal(a.coord, b.coord) and a.energy == b.energy == a.verify()
        assert np.array_equal(a._counts, b._counts)
    a.set_beta(3.0)
    a.advance(a.n * 50)                          # the rejection-free form goes on from there
    b.advance(b.n * 50)
    assert np.array_equal(a.coord, b.coord) and a.time == b.time and a.verify() == b.energy


# ---------------------------------------------------------------- temperature of a flip
def test_a_flip_and_its_reverse_read_the_same_place():
    s = ArrivalSampler(long_layout(SHAPE), 0.0, seed="reverse",
                       arrival=A.arrival_map(long_periods((8, 5), (21, 13)), "bent", SHAPE))
    p = moving_front(3.0, 0.0, 20.0, start=2.0)
    s.run(100)
    tried = 0
    for slot in range(s.n):
        here = s.flip_reads(slot, p)
        if here is None:
            continue
        s.flip(slot)
        there = s.flip_reads(slot, p)
        s.flip(slot)
        assert there == pytest.approx(here, abs=1e-9)
        tried += 1
    assert tried > 200


def test_flips_stop_behind_the_front_when_asked():
    m = A.arrival_map(long_periods((8, 5), (21, 13)), "bent", SHAPE)
    s = ArrivalSampler(long_layout(SHAPE), 0.0, seed="freeze", arrival=m)
    s.run(100)
    s.begin()
    p = moving_front(4.0, 0.2, 3.0, start=-1.5)
    s.run_to(80.0, p, freeze=0.0)                # cold end at 14.5
    before = s.coord.copy()
    behind = s.arrival_of(before) < 14.5 - 1.7   # a hexagon centre lies within 1.7 of its vertex
    s.run_profile(s.n * 30, moving_front(4.0, 0.0, 3.0, start=14.5), freeze=0.0)
    assert np.array_equal(s.coord[behind], before[behind]) and not np.array_equal(s.coord, before)
    assert s.counts["STOPPED"] > 0 and s.verify() == s.energy


# ---------------------------------------------------------------- against an exact calculation
@pytest.mark.parametrize("kind", ["pore", "pin"])
def test_a_front_past_an_obstacle_follows_the_exact_probabilities(kind):
    """The 29-tile cell with a pinned strip and three tiles removed or pinned: every state, its
    probability carried forward attempt by attempt with a front along an uneven arrival table, and
    4,000 runs."""
    state = with_strip(make_approximant(2, 1), 0.4)
    free = [t for t in range(29) if not state.tile_pinned[t]]
    hexagon = next(list(state.vert_tiles[v]) for v in state.slot_vert if len(state.vert_tiles[v]) == 3
                   and state.can_flip(v) == 0 and set(state.vert_tiles[v]) <= set(free))
    for t in hexagon:
        state.remove_tile(t) if kind == "pore" else state.pin(t)
    # a table with no symmetry, so that a wrong place cannot go unseen
    g1, g2 = 14, 10
    table = 2.0 + 1.5 * np.sin(2 * math.pi * np.arange(g1) / g1 + 0.4)[:, None] + np.cos(2 * math.pi * np.arange(g2) / g2)
    m = A.ArrivalMap(tuple(tuple(int(c) for c in p) for p in state.periods), table)
    s = ArrivalSampler(state, 0.0, seed="exact", arrival=m)
    frozen = {tuple(int(x) for x in s.coord[k]) for k in np.flatnonzero(s.frozen)}
    listing = Listing(state, {state.canonical(v) for v in frozen}, np.array([0.0, 1.0]), 1e9)
    inverse = np.linalg.inv(O.cell_vectors(state.periods))
    centres = listing.centres if hasattr(listing, "centres") else None
    if centres is None:
        pytest.skip("the listing of M8 does not hand out hexagon centres")
    listing.y = interpolate(table, centres @ inverse)
    profile = moving_front(2.5, 0.08, 2.0, start=-2.0)
    n, sweeps, runs = s.n, 40, 4000
    p = np.zeros(listing.n_states)
    p[0] = 1.0
    for t in range(10 * n):
        p = listing.step(p, listing.rates(flat(0.0), 0.0, n))
    for t in range(sweeps * n):
        p = listing.step(p, listing.rates(profile, t / n, n))
    clean = s.snapshot()
    seen = []
    for k in range(runs):
        s.restore(clean)
        for name in ("pick", "accept"):
            s._lib.qc7_seed(stream_seed(f"m9/test/{kind}/{k}", name), s.streams[name])
        s.run_profile(10 * n, flat(0.0))
        s.begin()
        s.run_to(sweeps, profile)
        seen.append(s.energy)
    levels = np.unique(listing.energies)
    want = np.array([p[listing.energies == e].sum() for e in levels]) * runs
    got = np.array([np.sum(np.array(seen) == e) for e in levels])
    assert want.sum() == pytest.approx(runs) and got.sum() == runs
    keep = want > 5
    chi2 = float(((got - want)[keep] ** 2 / want[keep]).sum())
    assert chi2 < keep.sum() - 1 + 4 * math.sqrt(2 * max(1, keep.sum() - 1)), (kind, chi2, got, want)


def interpolate(table, fractions):
    """Linear in each direction, written here again."""
    out = []
    g = np.array(table.shape)
    for f in fractions:
        at = (f - np.floor(f)) * g
        k = np.floor(at).astype(int)
        r = at - k
        out.append(sum(table[(k[0] + a) % g[0], (k[1] + b) % g[1]] * (r[0] if a else 1 - r[0]) * (r[1] if b else 1 - r[1])
                       for a in (0, 1) for b in (0, 1)))
    return np.array(out)


# ---------------------------------------------------------------- forced mismatches
def cut_from_hot(tiles_pair, seed, size, kind):
    """A small cell shaken at infinite temperature, then a random connected set removed or pinned."""
    hot = OpenSampler(make_approximant(*tiles_pair), 0.0, seed=f"forced/{seed}")
    hot.run(200)
    state = hot.to_state()
    rng = np.random.default_rng(seed)
    chosen = {int(rng.integers(state.n_tiles))}
    while len(chosen) < size:
        chosen.add(int(rng.choice(state.neighbours(int(rng.choice(sorted(chosen)))))))
    chosen = O.tidy_tiles(state, chosen)
    if len(chosen) > 14:
        return None
    for t in chosen:
        state.remove_tile(t) if kind == "pore" else state.pin(t)
    try:
        O.check_layout(state)
    except ValueError:
        return None
    return state


def between_pins(state):
    """Mismatches on rungs whose two tiles are both pinned: no flip ever sees them."""
    faces, serials = R.faces_of(state)
    pinned = [state.tile_pinned[t] for t in serials]
    count = 0
    for r in R.ribbons(faces, state.periods, state.index_offset):
        m = len(r.tiles)
        for k, _ in r.mismatches:
            a, b = (r.tiles[k], r.tiles[(k + 1) % m]) if r.closed else (r.tiles[k - 1], r.tiles[k])
            count += pinned[a] and pinned[b]
    return count


@pytest.mark.parametrize("kind", ["pore", "pin"])
def test_forced_mismatches_against_every_state_of_a_small_cell(kind):
    """29-tile cells with a random obstacle cut from a hot tiling: the bound is never above the lowest
    energy of the full listing, and equals it in most."""
    gaps = []
    for seed in range(24):
        state = cut_from_hot((2, 1), 100 + seed, 3 + seed % 5, kind)
        if state is None:
            continue
        lowest = min(list_states(state, ENERGY).energies)
        gaps.append(lowest - between_pins(state) - sum(p.least for p in state_pieces(state)))
    assert len(gaps) >= 10 and min(gaps) >= 0
    assert gaps.count(0) >= 0.7 * len(gaps)


def test_forced_mismatches_of_m7():
    """Known values: 2 on the clean cell and with a pinned region, 1 for the radius-6 pore (References
    note 21; Independent review), 0 for the other pores."""
    from scripts.m7 import common as M7
    want = {"clean": 2, "pin_m": 2, "pin_l": 2, "pore_s": 0, "pore_m": 1, "pore_l": 0, "pore_4s": 0, "pore_ell": 0}
    assert {k: sum(p.least for p in state_pieces(M7.layout(k).state)) for k in want} == want


@pytest.mark.parametrize("kind", ["pore", "pin"])
def test_pieces_keep_what_flips_cannot_change(kind):
    s = ArrivalSampler(long_layout(SHAPE, kind), 0.0, seed="pieces")

    def reading():
        got = s.pieces()
        fixed = Counter((p.family, p.start, p.end, p.ends, p.lean_sum, p.least, len(p.tiles)) for p in got)
        return fixed, sum(p.least for p in got), sum(abs(p.net) for p in got)

    first, bound, _ = reading()
    inside = s.energy - sum(abs(q) for p in s.pieces() for q in p.sides)      # between two pinned tiles
    assert inside == 0
    assert {p.start for p in s.pieces()} >= {"pin"} | ({"wall"} if kind == "pore" else set())
    for beta in (0.0, 0.0, 2.0, 5.0):
        s.set_beta(beta)
        s.run(60)
        now, again, unpaired = reading()
        assert now == first and again == bound
        assert unpaired >= bound and s.energy >= unpaired
        assert all(2 * p.net + p.exit - p.entry == p.lean_sum for p in s.pieces() if p.start == p.end == "wall")
        # every mismatch that a flip can change stands once in the rows of sides
        assert sum(abs(q) for p in s.pieces() for q in p.sides) + inside == s.energy


# ---------------------------------------------------------------- doors
def test_doors_book_every_single_passage_and_no_other():
    """Energy changes only by pairs (even flips) and through doors (odd flips); each booked door is a wall
    end of a piece, and the net side of a piece moves only by what its own doors let through."""
    m = A.arrival_map(long_periods((8, 5), (21, 13)), "bent", SHAPE)
    s = ArrivalSampler(long_layout(SHAPE), 0.0, seed="doors", arrival=m)
    e0, first = s.energy, {(p.family, p.ends): p for p in s.pieces()}
    s.run(300)                                          # rejection-free
    s.begin()
    s.run_to(60.0, moving_front(3.0, 0.5, 5.0, start=-3.5))      # attempt by attempt
    moved, doors = s.moves_by_delta, s.doors()
    came, left = (sum(v[k] for v in doors.values()) for k in (0, 1))
    assert came == moved.get(1, 0) > 100 and left == moved.get(-1, 0) > 100
    assert s.energy - e0 == came - left + 2 * (moved.get(2, 0) - moved.get(-2, 0))
    ends = {}
    for (family, two), p in first.items():
        if two is not None:
            for rung, kind in zip(two, (p.start, p.end)):
                if kind == "wall":
                    ends[rung] = (family, two)
    assert set(doors) <= set(ends)
    for p in s.pieces():
        if p.ends is None:
            continue
        through = [doors.get(r, (0, 0)) for r, kind in zip(p.ends, (p.start, p.end)) if kind == "wall"]
        change = p.net - first[p.family, p.ends].net
        assert (change - sum(a + b for a, b in through)) % 2 == 0
        assert abs(change) <= sum(1 for a, b in through if (a + b) % 2)


def test_a_door_is_a_turnstile():
    """The sign of an open end rung is +1 or -1: the net side of a piece takes at most one value more than
    it has doors. ``free`` names the doors: only they are ever used, and at beta = 0 all of them are."""
    s = ArrivalSampler(long_layout(SHAPE), 0.0, seed="turnstile")
    nets, signs = {}, {}
    free = {rung for p in s.pieces() if p.ends for rung, f in zip(p.ends, p.free) if f}
    for k in range(200):
        s.run(5)
        for p in s.pieces():
            assert p.ends is None or free >= {r for r, f in zip(p.ends, p.free) if f}
            nets.setdefault((p.family, p.ends), (set(), p))[0].add(p.net)
            for rung, x in zip(p.ends or (), (p.entry, p.exit)):
                signs.setdefault(rung, set()).add(x)
    assert set(s.doors()) == free
    for values, p in nets.values():
        assert max(values) - min(values) <= sum(p.free)
    walls = [r for _, p in nets.values() if p.ends for r, kind in zip(p.ends, (p.start, p.end)) if kind == "wall"]
    assert len(free) < len(walls)                                   # some ends are frozen
    assert all(signs[r] == {-1, 1} if r in free else len(signs[r]) == 1 for r in walls)


def ragged_hole(cell, seed, least, most):
    """The cell shaken at infinite temperature, a random connected hole of ``least`` to ``most`` tiles cut out."""
    rng = np.random.default_rng(seed)
    hot = OpenSampler(cell, 0.0, seed=f"ragged/{seed}")
    hot.run(300)
    while True:
        state = hot.to_state()
        chosen, size = {int(rng.integers(state.n_tiles))}, int(rng.integers(least, most + 1))
        while len(chosen) < size:
            chosen.add(int(rng.choice(state.neighbours(int(rng.choice(sorted(chosen)))))))
        for t in O.tidy_tiles(state, chosen):
            state.remove_tile(t)
        try:
            O.check_layout(state)
            return state
        except ValueError:
            continue


@pytest.mark.parametrize("seed", range(8))
def test_doors_on_walls_cut_from_a_hot_tiling(seed):
    """Random connected holes of 3 to 40 tiles in a hot tiling, walls as ragged as they come: the ends that
    let mismatches through are all among those called free, and no net side moves by more than its doors.
    The converse is not a law: the wall angle can allow both signs where the rest of the tiling never does."""
    state = ragged_hole(make_approximant(5, 3), 500 + seed, 3, 40)
    s = ArrivalSampler(state, 0.0, seed=f"ragged/{seed}")
    free = {r for p in s.pieces() if p.ends for r, f in zip(p.ends, p.free) if f}
    nets = {}
    for _ in range(60):
        s.run(100)
        for p in s.pieces():
            nets.setdefault((p.family, p.ends), (set(), sum(p.free)))[0].add(p.net)
    assert set(s.doors()) <= free
    assert len(set(s.doors())) >= 0.7 * len(free)
    assert all(max(v) - min(v) <= doors for v, doors in nets.values())


def test_a_snapshot_brings_back_the_whole_run():
    """Moving front, then rejection-free: a run restored in either part ends where the uncut run ends, with
    the same streams, counters and doors."""
    profile = moving_front(3.0, 0.5, 5.0, start=-3.5)
    m = A.arrival_map(long_periods((8, 5), (21, 13)), "bent", SHAPE)

    def second_half(s):
        s.run_to(50.0, profile)
        s.set_beta(2.0)
        s.advance(20 * s.n)
        middle = s.snapshot()
        s.advance(20 * s.n)
        return middle

    def everything(s):
        return (s.coord.tolist(), s.energy, s.time, s.counts, s.moves_by_delta, s.doors(),
                {k: v.tolist() for k, v in s.streams.items()})

    s = ArrivalSampler(long_layout(SHAPE), 0.0, seed="snapshot", arrival=m)
    s.run(20)
    s.begin()
    s.run_to(20.0, profile)
    first = s.snapshot()
    second = second_half(s)
    end = everything(s)
    s.restore(first)
    assert everything(s) != end
    second_half(s)
    assert everything(s) == end
    s.restore(second)
    s.advance(20 * s.n)
    assert everything(s) == end


def test_a_neck_of_two_tiles_has_no_doors():
    """Two tiles between two walls, single arrows on both end rungs: one flip turns both ends, the energy stays,
    nothing passes (found by the Independent review)."""
    turned = 0
    for seed in range(12):
        state = ragged_hole(make_approximant(3, 2), 900 + seed, 40, 55)
        s = ArrivalSampler(state, 0.0, seed=f"neck/{seed}")
        necks = {p.ends: set() for p in s.pieces() if p.ends and not p.sides and p.start == p.end == "wall"}
        for _ in range(20 if necks else 0):
            s.run(20)
            for p in s.pieces():
                if p.ends in necks:
                    assert p.free == (False, False) and p.net == 0
                    necks[p.ends].add((p.entry, p.exit))
        assert not set(s.doors()) & {r for ends in necks for r in ends}
        turned += sum(len(v) == 2 for v in necks.values())
    assert turned > 0


# ---------------------------------------------------------------- bad arguments
NAN = float("nan")


@pytest.mark.parametrize("slot, time", [(10 ** 6, 0.0), (-1, 0.0), ("3", 0.0), (2.7, 0.0), (True, 0.0), (0, NAN), (0, "1"),
                                        (0, math.inf)])
def test_flip_reads_refuses(slot, time):
    s = ArrivalSampler(long_layout(SHAPE), 0.0, seed=0, arrival=A.arrival_map(long_periods((8, 5), (21, 13))))
    with pytest.raises((ValueError, TypeError)):
        s.flip_reads(slot, moving_front(3.0, 0.5, 5.0), time)


@pytest.mark.parametrize("labels", [[NAN, 0, 0, 0, 0], [math.inf, 0, 0, 0, 0], [0, 0, 0, 0], ["0", "0", "0", "0", "0"], [True] * 5,
                                    [[[0, 0, 0, 0, 0]]]])
def test_arrival_of_refuses(labels):
    s = ArrivalSampler(long_layout(SHAPE), 0.0, seed=0, arrival=A.arrival_map(long_periods((8, 5), (21, 13))))
    with pytest.raises((ValueError, TypeError)):
        s.arrival_of(labels)


@pytest.mark.parametrize("table", [np.zeros((1, 1)), np.zeros((0, 0)), np.zeros((1, 5)), np.zeros(4), np.full((3, 3), NAN)])
def test_a_bad_table_is_refused(table):
    with pytest.raises(ValueError):
        ArrivalSampler(long_layout(SHAPE), 0.0, seed=0, arrival=A.ArrivalMap(long_periods((8, 5), (21, 13)), table))


@pytest.mark.parametrize("change", [(3, -4.0), (3, 0.0), (3, NAN), (3, "4"), (1, math.inf), (3, True)])
def test_a_bad_obstacle_is_refused(change):
    shape = list(SHAPE)
    shape[change[0]] = change[1]
    with pytest.raises((ValueError, TypeError)):
        A.arrival_map(long_periods((8, 5), (21, 13)), "bent", tuple(shape))
