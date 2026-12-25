"""Every kind of production run of M9 written out a second time, with the numbers of docs/m9/exit-test.md in
place of the names of the script, on short times. What the script stores must be the same to the last digit."""
import hashlib
import math
from itertools import product

import numpy as np
import pytest

from scripts.m9 import common as C
from scripts.m9 import parts as P
from scripts.m9 import walk_model
from src.lattice import arrival as A
from src.sampler import fast
from src.sampler.fast.arrival import ArrivalSampler, moving_front, uniform_ramp

PRODUCTION = {k: getattr(C, k) for k in ("HOT", "HOLD", "COLD_TIMES", "WALL_TIME", "SETTLE", "RAMP", "STRIP", "DISTANCE")}
needs_compiler = pytest.mark.skipif(not fast.available(), reason="needs a C compiler")
HOLD, COLD_TIMES = (0, 20, 60), (0, 1, 10, 100)


@pytest.fixture(scope="module", autouse=True)
def short(tmp_path_factory):
    with pytest.MonkeyPatch.context() as patch:
        for name, value in (("HOT", 60), ("STARTS", tmp_path_factory.mktemp("hot")), ("STATES", tmp_path_factory.mktemp("states")), ("HOLD", HOLD),
                            ("COLD_TIMES", COLD_TIMES), ("WALL_TIME", 40)):
            patch.setattr(C, name, value)
        yield


def spec(**change):
    return {"what": "run", "seed": "m9/test/hand", "hot": "test", "place": "test", "kind": "pore", "wall": "cut",
            "form": ("disc", 6.0), "v": 1.0, "cold": 4.0, "path": "bent", "history": "front", "then": "hold", **change}


def test_the_times_and_lengths_are_those_of_the_protocol():
    assert PRODUCTION == {"HOT": 72000, "HOLD": (0, 100, 300, 1000, 3000, 10000, 30000), "COLD_TIMES": (0, 1, 10, 100, 1000, 5000),
                          "WALL_TIME": 4000, "SETTLE": 300, "RAMP": 10.0, "STRIP": 4.0, "DISTANCE": 30.0}


def test_the_conditions_are_those_of_the_table():
    """Section 2.1: kind, wall, radius, speed, cold side, path, history, rule and what follows, and the number of runs."""
    normal = {"what": "run", "kind": "pore", "wall": "cut", "form": ("disc", 6.0), "v": 0.3, "cold": 4.0, "path": "bent", "history": "front", "then": "hold"}
    doors = {f"doors_r{r}_{tag}": (n, {"form": ("disc", float(r)), "then": "cold", **more}) for r in (6, 10) for tag, n, more in (
        ("v0.03", 160, {"v": 0.03}), ("v0.3", 40, {}), ("quench", 40, {"history": "none"}))}
    held = {"pore": (80, {}), "pin": (80, {"kind": "pin"}), "ghost": (80, {"kind": "ghost"}), "pore_fit": (40, {"wall": "fit"}),
            "pin_fit": (40, {"wall": "fit", "kind": "pin"}), "pore_v0.03": (40, {"v": 0.03}), "pore_v1": (40, {"v": 1.0}),
            "pore_straight": (40, {"path": "straight"}), "pore_uniform": (40, {"history": "uniform"}), "pore_freeze": (40, {"freeze": True}),
            "pore_r3": (40, {"form": ("disc", 3.0)}), "pore_r10": (40, {"form": ("disc", 10.0)}), "pore_c3": (40, {"cold": 3.0}),
            "pore_c5": (40, {"cold": 5.0}), "pore_heatbath": (40, {"rule": "heat_bath"})}
    for part, want in (("b", doors), ("c", held)):
        got = P.conditions(part)
        assert set(got) == set(want)
        for name, (runs, change) in want.items():
            assert len(got[name]) == runs
            for k, one in enumerate(got[name]):
                assert one == {**normal, **change, "seed": f"m9/{part}/{name}/{k}", "hot": k % 40, "place": k}
    walls = P.conditions("a")
    assert {name: {s["wall_beta"] for s in specs} for name, specs in walls.items()} == {f"walls_b{b}": {float(b)} for b in range(4)}
    assert all([s["hot"] for s in specs] == list(range(40)) and s["forms"] == (
        ("disc", 2.0), ("disc", 3.0), ("disc", 6.0), ("disc", 10.0), ("disc", 14.0), ("ellipse", 12.0, 4.0, 0.0), ("ellipse", 12.0, 4.0, 90.0))
        for specs in walls.values() for s in specs)
    long = P.conditions("d")
    assert {name: [(s["hot"], s["place"], s["sweeps"], s["what"]) for s in specs] for name, specs in long.items()} == {
        "anneal_3000": [(k, k, 3000, "anneal") for k in range(20)],
        "anneal_30000": [(k, k, 30000, "anneal") for k in range(20) for _ in range(3)]}


def start(kind="pore", radius=6.0, bent=True, rule="metropolis", seed="m9/test/hand"):
    """(sampler, centre of the obstacle, class of every piece with an end): the pore layout gives the classes."""
    base, form = C.hot_clean("test"), ("disc", radius)
    state, shape = C.place_obstacle(base, form, kind, C.number("m9/place/test"))
    pore = C.place_obstacle(base, form, "pore", C.number("m9/place/test"))[0]
    names = {(p.family, p.ends): "F" if True in p.free else "Z" if "wall" in (p.start, p.end) else "M"
             for p in ArrivalSampler(pore, 0.0, seed=0).pieces() if p.ends}
    arrival = A.arrival_map(C.BASE.periods, "bent", shape) if bent else A.arrival_map(C.BASE.periods)
    centre = shape[1] * np.array(C.BASE.periods[0]) @ C.O._E + shape[2] * np.array(C.BASE.periods[1]) @ C.O._E
    return ArrivalSampler(state, 0.0, seed=seed, rule=rule, arrival=arrival), centre, names if kind != "ghost" else {}


def classes(s, names):
    out = {"M": [0, 0, 0, 0], "Z": [0, 0, 0, 0], "F": [0, 0, 0, 0]}
    for p in s.pieces():
        row = out[names.get((p.family, p.ends), "M")]
        row[0] += 1
        row[1] += sum(1 for x in p.sides if x)
        row[2] += p.least
        row[3] += p.net if p.net > 0 else -p.net
    return out


def images():
    """The nine shifts to the neighbouring images of the cell: (in the plane, in the perpendicular plane)."""
    turn = np.array([[math.cos(4 * math.pi * k / 5), math.sin(4 * math.pi * k / 5)] for k in range(5)])
    u, v = (np.array(p, float) for p in C.BASE.periods)
    return [((i * u + j * v) @ C.O._E, (i * u + j * v) @ turn) for i, j in product((-2, -1, 0, 1, 2), repeat=2)], turn


def nearest(place, centre):
    """The image of a place nearest to the centre, seen from there, and the shift in the perpendicular plane."""
    return min(((place + d - centre, w) for d, w in images()[0]), key=lambda x: np.hypot(*x[0]))


def axes():
    """Along the seed line, and away from it: the line runs along the first period."""
    a = np.array(C.BASE.periods[0], float) @ C.O._E
    a = a / math.hypot(*a)
    return a, np.array([-a[1], a[0]])


def points(s, centre):
    along, away = axes()
    seen = [nearest(p, centre)[0] for p in s.bad_edge_points()]
    return sorted([round(float(x @ away), 1), round(float(x @ along), 1)] for x in seen if math.hypot(*x) < 45)


def close(got, want):
    assert len(got) == len(want) > 0
    assert np.abs(np.array(sorted(got)) - np.array(want)).max() < 0.11


HISTORIES = {
    "normal": {}, "straight, cold side 3": {"path": "straight", "cold": 3.0}, "uniform, cold side 5": {"history": "uniform", "cold": 5.0},
    "stopped": {"freeze": True}, "slower": {"v": 0.5}, "heat bath": {"rule": "heat_bath"}, "pin": {"kind": "pin"}, "ghost": {"kind": "ghost"},
    "radius 10": {"form": ("disc", 10.0)}, "none": {"history": "none"}}


@needs_compiler
@pytest.mark.parametrize("change", HISTORIES.values(), ids=HISTORIES)
def test_a_held_run(change):
    """The front starts with its cold end 6 edge lengths before the seed line and ends when that end has passed the
    last place; then the cold side goes on, and a copy settles for 300 sweeps at zero temperature at each reading."""
    got = C.one_run(spec(**change))
    do = spec(**change)
    s, centre, names = start(do["kind"], do["form"][1], do["path"] == "bent", do.get("rule", "metropolis"))
    assert got["hot_energy"] == s.energy and got["tiles"] == len(s.tiles()) and got["orientations"] == 10
    assert (got["seed"], got["hot"], got["place"]) == ("m9/test/hand", "test", "test")
    assert np.allclose(np.array(got["centre"]) @ np.array(C.BASE.periods, float) @ C.O._E, centre)
    assert got["doors"] == sum(sum(p.free) for p in s.pieces() if p.ends)
    shape = ("disc", *got["centre"], do["form"][1])
    assert got["position_hot"] == C.Reader(s, shape).position(s)
    v, cold, last = do["v"], do["cold"], s.arrival.table.max()
    s.begin()
    if do["history"] == "front":
        s.run_to((last + 6) / v, moving_front(cold, v, 10.0, start=-6.0), freeze=0.0 if "freeze" in do else None)
    elif do["history"] == "uniform":
        s.run_to((last + 6) / v, uniform_ramp(cold, 10.0 / v))
    s.set_beta(cold)
    frozen = s.energy - sum(sum(1 for x in p.sides if x) for p in s.pieces())
    now = 0
    for h, t in zip(got["hold"], HOLD, strict=True):
        s.advance((t - now) * s.n)
        now, snap = t, s.snapshot()
        assert (h["t"], h["E"], h["position"]) == (t, s.energy, C.Reader(s, shape).position(s))
        s.set_beta(math.inf)
        s.advance(300 * s.n)
        assert h["settled"] == s.energy - frozen
        assert h["classes"] == classes(s, names)
        close(h["points"], points(s, centre))
        s.restore(snap)


@needs_compiler
def test_a_run_at_zero_temperature():
    """Part b: straight to zero temperature behind the front; the pieces at the time of the reading."""
    got = C.one_run(spec(then="cold"))
    s, centre, names = start()
    s.begin()
    s.run_to(s.arrival.table.max() + 6, moving_front(4.0, 1.0, 10.0, start=-6.0))
    assert got["cold"][0] == {"t": 0, "classes": classes(s, names), "door": 0}
    model = np.zeros((10, 2))                          # the walk model from the same mismatches, 50 copies of every piece with a door
    for i, p in enumerate(s.pieces()):
        if True in p.free:
            model += walk_model.walk(p, (0.3, 1, 3, 10, 30, 100, 300, 1000, 3000, 10000), f"m9/test/hand/walk/{i}", copies=50)
    assert got["walk"] == np.round(model, 3).tolist() and model[-1].sum() > 5
    before = dict(s.moves_by_delta)
    s.set_beta(math.inf)
    now = 0
    for h, t in zip(got["cold"][1:], COLD_TIMES[1:], strict=True):
        s.advance((t - now) * s.n)
        now, m = t, s.moves_by_delta
        alone = (m.get(-1, 0) - before.get(-1, 0)) - (m.get(1, 0) - before.get(1, 0))
        assert h == {"t": t, "classes": classes(s, names), "door": alone}
    close(got["points"], points(s, centre))


@needs_compiler
@pytest.mark.parametrize("beta", [0.0, 2.0])
def test_a_wall_scan(beta):
    """Part a: the hot tiling, cooled in half of the time to the wall's temperature and held there for the other half;
    then every form is cut from it, 25 to 45 edge lengths from the seed line."""
    forms = (("disc", 3.0), ("disc", 10.0), ("ellipse", 12.0, 4.0, 90.0))
    got = C.wall_scan({"seed": "m9/test/walls", "hot": "test", "wall_beta": beta, "forms": forms})
    s = C._load(C.make_hot(("test", None)), ArrivalSampler(C.pin_strip(C.BASE.copy()), 0.0, seed="m9/test/walls"))   # same order of vertices
    if beta:
        s.run_profile(40 * s.n, uniform_ramp(beta, 20))
    assert got["energy"] == s.energy
    draw, away = C.number("m9/test/walls"), axes()[1]
    for form, wall in zip(forms, got["walls"], strict=True):
        state, shape = C.place_obstacle(s.to_state(), form, "pore", draw, across=draw.uniform(25, 45))
        assert wall["form"] == form and wall["centre"] == [shape[1], shape[2]]
        place = shape[1] * np.array(C.BASE.periods[0]) @ C.O._E + shape[2] * np.array(C.BASE.periods[1]) @ C.O._E
        assert 25 <= place @ away <= 45
        want = {"M": [0, 0], "Z": [0, 0], "F": [0, 0]}
        for p in ArrivalSampler(state, 0.0, seed=0).pieces():
            k = "F" if True in p.free else "Z" if "wall" in (p.start, p.end) else "M"
            want[k][0] += p.least
            want[k][1] += [p.start, p.end].count("wall")
        assert wall["classes"] == want


@needs_compiler
def test_a_long_anneal():
    """Part d: beta from 1 to 5 in 81 equal steps, then 300 sweeps at zero temperature."""
    got = C.anneal(spec(sweeps=81))
    s, _, names = start()
    for k in range(81):
        s.set_beta(1 + k / 20)
        s.advance(s.n)
    s.set_beta(math.inf)
    s.advance(300 * s.n)
    assert got["classes"] == classes(s, names)
    assert got["settled"] == sum(row[1] for row in got["classes"].values())
    assert all(got["checks"].values())


@needs_compiler
def test_the_place_of_the_tiling_relative_to_the_wall():
    """Mean perpendicular place of the vertices up to 6 edge lengths outside the wall, minus that of the strip."""
    s, centre, _ = start()
    shape = C.place_obstacle(C.hot_clean("test"), ("disc", 6.0), "pore", C.number("m9/place/test"))[1]
    away, turn = axes()[1], images()[1]
    seed = centre - 30 * away
    ring, strip = [], []
    for x, c in zip(s.positions(), s.coord):
        near, shift = nearest(x, centre)
        if 6 < math.hypot(*near) < 12:
            ring.append(c @ turn + shift)
        near, shift = nearest(x, seed)
        if abs(near @ away) < 4:
            strip.append(c @ turn + shift)
    want = np.mean(ring, axis=0) - np.mean(strip, axis=0)
    assert len(ring) > 100 and len(strip) > 300
    assert C.Reader(s, shape).position(s) == pytest.approx(want.tolist(), abs=1e-4)
    assert C.one_run(spec(history="none"))["position_hot"] == pytest.approx(want.tolist(), abs=1e-4)


@needs_compiler
@pytest.mark.parametrize("kind", ["pore", "pin"])
def test_a_wall_that_fits(kind):
    """The obstacle is cut from the ideal tiling and stays in place while the rest is shaken at infinite temperature."""
    form = ("disc", 6.0)
    state, shape = C.place_obstacle(C.BASE, form, kind, C.number("m9/place/test"))
    hot = ArrivalSampler(state, 0.0, seed=f"m9/hot/{(kind, *form)}/test")
    hot.run_plain(60 * hot.n)
    s, where, names = C.layout(spec(wall="fit", kind=kind))
    assert where == shape and s.energy == hot.energy > 1000 and names is None
    for name in ("nb", "sect", "idx", "coord", "frozen"):
        assert np.array_equal(getattr(s, name), getattr(hot, name))
    assert np.array_equal(s.arrival.table, A.arrival_map(C.BASE.periods, "bent", shape).table)
    assert (len(s.tiles()) < 9349 - 50) == (kind == "pore") and (len(s.tiles()) == 9349) == (kind == "pin")
    with pytest.raises(ValueError):
        C.layout(spec(wall="fit", place="other"))


def test_the_store(tmp_path):
    """Finished runs are found by their seed, in the order of the plan; a line cut by a restart is no run."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(C, "RUNS", tmp_path)
        (tmp_path / "some.jsonl").write_text('{"seed": "b", "x": 2}\n{"seed": "a", "x": 1}\n{"seed": "c", "x"')
        assert C.stored("some")[1] == {"a": {"seed": "a", "x": 1}, "b": {"seed": "b", "x": 2}}
        assert [r["x"] for r in C.results("some", [{"seed": "a"}, {"seed": "b"}])] == [1, 2]
        with pytest.raises(KeyError):
            C.results("some", [{"seed": "a"}, {"seed": "c"}])


def neighbours_from(z, when, reduce):
    """The neighbour table of the sampler, from the places and the directions of the edges alone."""
    coord, edges = z[f"{when}_coord"].astype(int), z[f"{when}_edges"]
    places = {reduce(tuple(map(int, c))): i for i, c in enumerate(coord)}
    assert len(places) == len(coord)
    nb = np.full((len(coord), 10), -1, dtype=np.int32)
    for i, (c, e) in enumerate(zip(coord, edges)):
        for d in range(10):
            if int(e) >> d & 1:                                   # direction d is 36 d degrees: +e_(d/2), or minus the opposite one
                step = np.zeros(5, int)
                step[(d if d % 2 == 0 else (d + 5) % 10) // 2] = 1 if d % 2 == 0 else -1
                nb[i, d] = places[reduce(tuple(map(int, c + step)))]
    return nb


@needs_compiler
@pytest.mark.parametrize("what", ["hold", "cold", "anneal", "walls"])
def test_the_states_that_are_kept(what):
    """The file holds the tiling the run started from and the one its last checks were read from, and the book of its doors."""
    walls = {"what": "walls", "seed": "m9/test/kept", "hot": "test", "wall_beta": 1.0, "forms": (("disc", 3.0),)}
    do = {"walls": walls, "anneal": spec(what="anneal", sweeps=81, seed="m9/test/kept")}.get(what) or spec(then=what, seed="m9/test/kept")
    ends, plain = [], C.keep_states
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(C, "keep_states", lambda seed, start, s, *more: ends.append(s) or plain(seed, start, s, *more))
        got = C.carry_out(do)
    s = ends[0]
    with np.load(C.STATES / got["states"]["file"]) as z:
        z = dict(z)
    hot = C._load(C.make_hot(("test", None)), ArrivalSampler(C.pin_strip(C.BASE.copy()), 0.0, seed=0)) if what == "walls" else C.layout(do)[0]
    for when, t in (("start", hot), ("end", s)):
        assert np.array_equal(z[f"{when}_coord"], t.coord) and np.array_equal(z[f"{when}_idx"], t.idx)
        assert np.array_equal(z[f"{when}_sect"], t.sect) and np.array_equal(z[f"{when}_frozen"], t.frozen)
        assert [[int(e) >> d & 1 for d in range(10)] for e in z[f"{when}_edges"]] == (t.nb >= 0).astype(int).tolist()
    for when in ("start", "end"):
        kept = b"".join(z[f"{when}_{k}"].tobytes() for k in ("coord", "sect", "idx", "frozen", "edges"))
        assert hashlib.sha256(kept).hexdigest() == got["states"][when]
        full, edge = ((z[f"{when}_{k}"][:, None] >> np.arange(10)) & 1 for k in ("sect", "edges"))
        assert full.sum() == 4 * len(s.tiles()) and edge[full == 1].all()          # every tile has four corners, each at its edge
        angles = [sum(next(k for k in range(1, 11) if e[(d + k) % 10]) for d in range(10) if f[d]) for f, e in zip(full, edge)]
        assert sum(angles) == 10 * len(s.tiles())                                  # 360 degrees a tile: no open angle is counted
        assert max(angles) == 10 and (min(angles) < 10) == (what != "walls")       # full turns, but for the wall of a pore
    assert not np.array_equal(z["start_coord"], z["end_coord"]) and got["states"]["start"] != got["states"]["end"]
    for when, t in (("start", hot), ("end", s)):                  # the file is enough to count the mismatches again
        nb = neighbours_from(z, when, s._reduce)
        assert np.array_equal(nb, t.nb.reshape(-1, 10))
        again = s._lib.qc7_total_energy(s.n, np.ascontiguousarray(nb.reshape(t.nb.shape)), z[f"{when}_sect"].astype(t.sect.dtype), z[f"{when}_idx"].astype(t.idx.dtype))
        assert again == t.energy
    assert {(tuple(x[:5]), x[5]): (x[6], x[7]) for x in z["used"].tolist()} == s.doors()
    if what != "walls":
        doors = {(tuple(x[:5]), x[5]) for x in z["doors"].tolist()}
        assert doors == C.Reader(hot, C.layout(do)[1]).doors and set(s.doors()) <= doors
        assert z["used"][:, 6:].sum(axis=0).tolist() == got["evidence"]["doors_sum"][::2]
        assert got["evidence"]["recount"][0] == s.energy
