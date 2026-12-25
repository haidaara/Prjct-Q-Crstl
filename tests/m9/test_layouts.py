"""How the layouts of M9 are built and how the runs are carried out and stored (scripts/m9/common.py, production.py):
every tile that is pinned, removed or left alone is worked out here from the geometry."""
import json
import math
from itertools import product

import numpy as np
import pytest

from scripts.m9 import common as C
from scripts.m9 import parts as P
from scripts.m9 import production
from src.sampler import fast

needs_compiler = pytest.mark.skipif(not fast.available(), reason="needs a C compiler")
E = np.array([[math.cos(2 * math.pi * k / 5), -math.sin(2 * math.pi * k / 5)] for k in range(5)])      # edge k at -72 k degrees (M1)
U, V = (np.array(p, float) @ E for p in C.BASE.periods)
ALONG = U / math.hypot(*U)
AWAY = np.array([-ALONG[1], ALONG[0]])
HEIGHT = abs(V @ AWAY)
KINDS = ("pore", "pin", "ghost")
FORMS = [("disc", 3.0), ("disc", 6.0), ("disc", 10.0), ("ellipse", 12.0, 4.0, 0.0), ("ellipse", 12.0, 4.0, 90.0)]


@pytest.fixture(scope="module", autouse=True)
def short(tmp_path_factory):
    with pytest.MonkeyPatch.context() as patch:
        for name, value in (("HOT", 60), ("STARTS", tmp_path_factory.mktemp("hot")), ("STATES", tmp_path_factory.mktemp("states")),
                            ("RUNS", tmp_path_factory.mktemp("runs")), ("WALL_TIME", 40), ("HOLD", (0, 20))):
            patch.setattr(C, name, value)
        yield


def centre(state, t):
    base, i, j = state.face(t)
    return np.array(base, float) @ E + (E[i] + E[j]) / 2


def seen_from(x, middle):
    return min((x - middle + i * U + j * V for i, j in product(range(-3, 4), repeat=2)), key=lambda d: math.hypot(*d))


def in_strip(state):
    """Tiles whose centre lies within 4 edge lengths of the seed line, on either side, through the origin or an image of it."""
    out = set()
    for t in range(len(state.tile_base)):
        y = centre(state, t) @ AWAY
        if min(abs(y - k * HEIGHT) for k in range(-3, 4)) <= 4:
            out.add(t)
    return out


def flags(state):
    return ({t for t, x in enumerate(state.tile_pinned) if x and state.tile_present[t]}, {t for t, x in enumerate(state.tile_present) if not x})


def middle_of(shape):
    return shape[1] * U + shape[2] * V


def test_the_cell():
    assert len(C.BASE.tile_base) == 9349 and C.BREADTH == pytest.approx(math.hypot(*U)) == pytest.approx(55.2, abs=0.05)
    assert C.HEIGHT == pytest.approx(HEIGHT) == pytest.approx(137.5, abs=0.05)
    assert C.E_ALONG == pytest.approx(ALONG) and C.E_ACROSS == pytest.approx(AWAY)
    assert flags(C.BASE) == (set(), set())


def test_the_strip():
    """Pinned is the whole strip, 8 wide, and nothing else."""
    state = C.BASE.copy()
    strip = in_strip(state)
    assert C.pin_strip(state) is state and flags(state) == (strip, set())
    assert len(strip) / 9349 == pytest.approx(8 / HEIGHT, rel=0.05)
    both = [min((centre(state, t) @ AWAY - k * HEIGHT for k in range(-3, 4)), key=abs) for t in strip]
    assert min(both) < -3.5 and max(both) > 3.5


@pytest.mark.parametrize("form", FORMS, ids=str)
def test_the_obstacle(form):
    """The first place that is drawn, 30 edge lengths from the seed line. A pore: the tiles are gone; a pin: the same tiles
    are pinned; a ghost: nothing is changed. The strip is pinned in all three, and the tiling handed in is left as it was."""
    for label in ("one", "two"):
        want = C.number(label).uniform(0, C.BREADTH) * ALONG + 30 * AWAY
        made = {kind: C.place_obstacle(C.BASE, form, kind, C.number(label)) for kind in KINDS}
        assert flags(C.BASE) == (set(), set())
        strip = in_strip(C.BASE)
        for state, shape in made.values():
            assert shape[0] == form[0] and shape[3:] == form[1:]
            assert math.hypot(*seen_from(middle_of(shape), want)) < 1e-9
        gone = flags(made["pore"][0])[1]
        assert flags(made["pore"][0]) == (strip, gone)
        assert flags(made["pin"][0]) == (strip | gone, set())
        assert flags(made["ghost"][0]) == (strip, set())
        inside, off = set(), {}
        for t in range(9349):
            x, y = seen_from(centre(C.BASE, t), want)
            if form[0] == "disc":
                r = math.hypot(x, y) / form[1]
            else:
                a = math.radians(form[3])
                r = math.hypot((x * math.cos(a) + y * math.sin(a)) / form[1], (y * math.cos(a) - x * math.sin(a)) / form[2])
            off[t] = (r - 1) * (form[1] if form[0] == "disc" else form[2])
            if r < 1:
                inside.add(t)
        area = math.pi * (form[1] ** 2 if form[0] == "disc" else form[1] * form[2])
        assert inside <= gone and len(inside) == pytest.approx(area * 9349 / (HEIGHT * C.BREADTH), rel=0.2)
        assert all(off[t] < 1.5 for t in gone - inside)                            # loose tiles at the wall go with it
        assert not gone & strip


def test_another_distance():
    _, shape = C.place_obstacle(C.BASE, ("disc", 3.0), "pore", C.number("x"), across=41.0)
    assert seen_from(middle_of(shape), 41 * AWAY + C.number("x").uniform(0, C.BREADTH) * ALONG) == pytest.approx([0, 0], abs=1e-9)


@pytest.mark.parametrize("kind", KINDS)
def test_a_place_that_does_not_do_is_drawn_again(kind, monkeypatch):
    """Two places are refused, the third is taken, by the pore, the pin and the ghost alike; after 50 it is given up."""
    draw, calls, check = C.number("again"), [], C.O.check_layout
    want = [draw.uniform(0, C.BREADTH) for _ in range(3)][2]

    def refuse(state):
        calls.append(flags(state))
        if len(calls) < 3:
            raise ValueError
        return check(state)
    monkeypatch.setattr(C.O, "check_layout", refuse)
    state, shape = C.place_obstacle(C.BASE, ("disc", 6.0), kind, C.number("again"))
    assert len(calls) == 3 and math.hypot(*seen_from(middle_of(shape), want * ALONG + 30 * AWAY)) < 1e-9
    assert (len(flags(state)[1]) > 0) == (kind == "pore") and in_strip(C.BASE) <= flags(state)[0]
    assert all((len(gone) > 0) == (kind != "pin") for _, gone in calls)             # the ghost is judged as the pore it stands for

    def never(state):
        calls.append(0)
        raise ValueError
    calls.clear()
    monkeypatch.setattr(C.O, "check_layout", never)
    with pytest.raises(RuntimeError):
        C.place_obstacle(C.BASE, ("disc", 6.0), kind, C.number("again"))
    assert len(calls) == 50


def test_perimeters_and_numbers():
    t = np.linspace(0, 2 * math.pi, 200001)
    for a, b in ((12.0, 4.0), (5.0, 5.0)):
        length = np.hypot(np.diff(a * np.cos(t)), np.diff(b * np.sin(t))).sum()
        assert C.perimeter(("ellipse", a, b, 30.0)) == pytest.approx(length, rel=1e-3)
    assert C.perimeter(("disc", 5.0)) == pytest.approx(10 * math.pi)
    assert C.number("a").random() == C.number("a").random() != C.number("b").random()
    assert C.number("ab").random() != C.number("ba").random()


@needs_compiler
def test_a_hot_start_leaves_the_strip_alone_and_shakes_the_rest():
    """72,000 sweeps in production, 60 here: number of attempts, strip as in the ideal tiling, starts that differ."""
    strip = {C.BASE.face(t) for t in in_strip(C.BASE)}
    counted, plain = [], C.ArrivalSampler.run_plain
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(C.ArrivalSampler, "run_plain", lambda s, attempts: counted.append((attempts, s.n, s.beta)) or plain(s, attempts))
        a, b = (C.hot_clean(k) for k in ("a", "b"))
        again = C.hot_clean("a")
    assert counted == [(60 * 9349, 9349, 0.0)] * 2                                   # the third came from the file
    reduce = C.ArrivalSampler(C.BASE.copy(), 0.0, seed=0)._face_name
    names = lambda state: {reduce(state.face(t)) for t in range(len(state.tile_base))}     # noqa: E731
    assert {reduce(f) for f in strip} <= names(a) & names(b)
    assert names(a) == names(again) != names(b) and len(names(a) & names(C.BASE)) < 0.7 * 9349


@needs_compiler
@pytest.mark.parametrize("wall", ["cut", "fit"])
@pytest.mark.parametrize("kind", KINDS)
def test_nothing_pinned_moves_in_a_run(kind, wall):
    """From the first tiling to the last: the strip is there, tile for tile, and with a pin the obstacle too."""
    do = {"what": "run", "seed": "m9/test/layout", "hot": "a", "place": "a", "kind": kind, "wall": wall, "form": ("disc", 6.0), "v": 1.0,
          "cold": 4.0, "path": "bent", "history": "front", "then": "hold"}
    s, shape, names = C.layout(do)
    base = C.BASE if wall == "fit" else C.hot_clean("a")
    state = C.place_obstacle(base, ("disc", 6.0), kind, C.number("m9/place/a"))[0]
    pinned = {s._face_name(state.face(t)) for t in flags(state)[0]}
    strip = {s._face_name(C.BASE.face(t)) for t in in_strip(C.BASE)}
    assert strip <= pinned and (len(pinned) > len(strip) + 50) == (kind == "pin") and s._pinned == pinned
    assert (len(s.tiles()) < 9349 - 50) == (kind == "pore") and (names is not None) == (kind == "pin" and wall == "cut")
    assert s.beta == 0.0 and s.arrival.table.max() > 60
    C.cool(s, do)
    now = {s._face_name(f) for f in s.faces()}
    assert pinned <= now and len(now) == len(s.tiles())


@needs_compiler
def test_runs_are_carried_out_once_and_stored(tmp_path, capsys):
    """Three runs of two conditions; a second call does nothing; a line cut by a restart is run again with the same result."""
    do = [{"what": "walls", "seed": f"m9/test/store/{k}", "hot": "a", "wall_beta": 0.0, "forms": (("disc", 3.0),)} for k in range(3)]
    plan = {"x": do[:2], "y": do[2:]}
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(C, "RUNS", tmp_path)
        done = list(C.run_all(plan, workers=2))
        assert sorted((name, r["seed"]) for name, r in done) == [("x", do[0]["seed"]), ("x", do[1]["seed"]), ("y", do[2]["seed"])]
        assert list(C.run_all(plan, workers=2)) == []
        first = C.results("x", do[:2])
        assert [r["seed"] for r in first] == [d["seed"] for d in do[:2]]
        path = tmp_path / "x.jsonl"
        lines = path.read_text().splitlines()
        path.write_text(lines[0] + "\n" + lines[1][:-30] + "\n")
        again = list(C.run_all(plan, workers=2))
        assert [r["seed"] for _, r in again] == [json.loads(lines[1])["seed"]]
        same = lambda runs: [{k: v for k, v in r.items() if k != "seconds"} for r in runs]      # noqa: E731
        assert same(C.results("x", do[:2])) == same(first)
        patch.setattr(C, "STORE_PREFIX", "dry_")
        assert C.stored("x") == (tmp_path / "dry_x.jsonl", {})


def test_the_production_script(monkeypatch, capsys):
    """All parts in order, or those named; a failed check is said aloud; the dry run has seeds and a store of its own."""
    asked = []

    def run_all(todo):
        asked.append(sorted(todo))
        for name, specs in todo.items():
            for s in specs:
                yield name, {"seed": s["seed"], "checks": {"recount": True, "still": not s["seed"].endswith("walls_b2/3")}}
    monkeypatch.setattr(C, "run_all", run_all)
    monkeypatch.setattr(P, "DRY", False)
    monkeypatch.setattr(C, "STORE_PREFIX", "")
    production.main([])
    assert asked == [sorted(P.conditions(p)) for p in "abcd"]
    out = capsys.readouterr().out
    assert out.count("FAILED CHECK") == 1 and "FAILED CHECK ['still'] in m9/a/walls_b2/3" in out
    assert "part c: 720 runs in 15 conditions" in out and C.STORE_PREFIX == "" and not P.DRY
    asked.clear()
    production.main(["c", "--dry"])
    assert len(asked) == 1 and P.DRY and C.STORE_PREFIX == "dry_"
    assert "part c: 72 runs in 15 conditions" in capsys.readouterr().out
    assert all(s["seed"].startswith("m9/pilot/dry/") and str(s["hot"]).startswith("pilot/dry/") for x in P.conditions("c").values() for s in x)


def test_which_hot_starts_are_made():
    clean = [{"hot": k, "kind": "pore", "form": ("disc", 6.0), "wall": "cut"} for k in (0, 1, 0)] + [{"hot": 1, "wall_beta": 0.0}]
    fit = [{"hot": 1, "kind": kind, "form": ("disc", 6.0), "wall": "fit"} for kind in ("pore", "pin", "pin")]
    assert sorted(C.hot_jobs(clean + fit), key=str) == sorted([(0, None), (1, None), (1, ("pore", "disc", 6.0)), (1, ("pin", "disc", 6.0))], key=str)
    paths = {C.hot_path(*job) for job in C.hot_jobs(clean + fit)}
    assert len(paths) == 4
