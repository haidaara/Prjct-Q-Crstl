"""The run script of M9 on short histories: what is read, what a reading leaves untouched, how losses are
booked, and that pore, pin and ghost of one start stand at one place."""
import math
from collections import namedtuple

import numpy as np
import pytest

from scripts.m9 import common as C
from scripts.m9 import parts as P
from src.sampler import fast

needs_compiler = pytest.mark.skipif(not fast.available(), reason="needs a C compiler")

Ends = namedtuple("Ends", "free start end")


@pytest.fixture(scope="module", autouse=True)
def short(tmp_path_factory):
    """Hot starts of 60 sweeps in a folder of their own, short holds."""
    old, states = (C.HOT, C.STARTS, C.HOLD, C.COLD_TIMES), C.STATES
    C.STATES = tmp_path_factory.mktemp("states")
    C.HOT, C.STARTS, C.HOLD, C.COLD_TIMES = 60, tmp_path_factory.mktemp("hot"), (0, 20, 60), (0, 1, 10, 100)
    yield
    C.HOT, C.STARTS, C.HOLD, C.COLD_TIMES = old
    C.STATES = states


def spec(**change):
    return {"what": "run", "seed": "m9/test/run/0", "hot": "test", "place": "test", "kind": "pore", "wall": "cut",
            "form": ("disc", 6.0), "v": 1.0, "cold": 4.0, "path": "bent", "history": "front", "then": "hold", **change}


def test_classes():
    want = {((False, False), "pin", "pin"): "M", ((False, False), "closed", "closed"): "M",
            ((False, False), "wall", "pin"): "Z", ((True, False), "wall", "pin"): "F",
            ((False, True), "wall", "wall"): "F", ((True, True), "wall", "wall"): "F"}
    assert {k: C.class_of(Ends(*k)) for k in want} == want


@needs_compiler
def test_a_reading_does_not_touch_the_run():
    """The energies at the cold side are those of a run that is never settled in between."""
    got = C.one_run(spec())
    assert all(got["checks"].values()), got["checks"]
    s, shape, names = C.layout(spec())
    C.cool(s, spec())
    s.set_beta(4.0)
    plain = []
    for a, b in zip((0, *C.HOLD), C.HOLD):
        s.advance((b - a) * s.n)
        plain.append(s.energy)
    assert [h["E"] for h in got["hold"]] == plain
    assert all(h["settled"] <= h["E"] for h in got["hold"])
    assert all(h["settled"] == sum(c[1] for c in h["classes"].values()) for h in got["hold"])


@needs_compiler
def test_losses_are_booked_with_what_came_in_taken_off():
    """Zero temperature after a quench. Only class F loses through doors, so its losses minus those through
    doors come in pairs; the door count is the net one of the run."""
    got = C.one_run(spec(seed="m9/test/run/1", history="none", then="cold"))
    assert all(got["checks"].values())
    first = got["cold"][0]["classes"]
    assert got["cold"][0]["door"] == 0
    for h in got["cold"][1:]:
        lost = {c: first[c][1] - h["classes"][c][1] for c in C.CLASSES}
        assert lost["M"] % 2 == 0 and lost["Z"] % 2 == 0 and (lost["F"] - h["door"]) % 2 == 0
        assert 0 <= h["door"] <= lost["F"]
    assert got["cold"][-1]["door"] > 0
    walk = np.array(got["walk"])
    assert (np.diff(walk, axis=0) >= 0).all() and walk[-1].sum() <= first["F"][1]


def test_what_came_in_is_taken_off():
    assert C.out_through_doors({-2: 9, -1: 7, 0: 100, 1: 3, 2: 4}) == 4
    assert C.out_through_doors({1: 2}) == -2 and C.out_through_doors({}) == 0


@needs_compiler
def test_door_count_after_a_hot_history_starts_at_zero():
    """Before the reading begins doors have let thousands in and out: none of that may enter."""
    got = C.one_run(spec(seed="m9/test/run/2", then="cold"))
    lost = got["cold"][0]["classes"]["F"][1] - got["cold"][-1]["classes"]["F"][1]
    assert 0 <= got["cold"][-1]["door"] <= lost


@needs_compiler
def test_pore_pin_and_ghost_of_one_start_stand_at_one_place():
    made = {}
    for kind in ("pore", "pin", "ghost"):
        s, shape, names = C.layout(spec(kind=kind))
        made[kind] = shape
        if kind == "pore":
            classes = {(p.family, p.ends): C.class_of(p) for p in s.pieces()}
        if kind == "pin":
            assert names == classes
            assert {names.get((p.family, p.ends), "M") for p in s.pieces()} == set("MZF")
            assert not any(any(p.free) for p in s.pieces())
    assert made["pore"] == made["pin"] == made["ghost"]


@needs_compiler
def test_a_front_goes_on_until_it_has_passed_every_place():
    s, _, _ = C.layout(spec())
    C.cool(s, spec())
    late = s.flip_reads
    profile = C.moving_front(4.0, 1.0, C.RAMP, start=C.STRIP - C.RAMP)
    time = (s.time - s._begin) / s.n
    betas = [r[1] for r in (late(k, profile, time) for k in range(s.n)) if r is not None]
    assert min(betas) == pytest.approx(4.0, abs=1e-3)


def test_conditions():
    """Seeds are all different; run k starts from hot start k mod 40 and has place k; a fitting obstacle has the
    place of its hot start."""
    runs = [s for part in P.PARTS for specs in P.conditions(part).values() for s in specs]
    assert len({s["seed"] for s in runs}) == len(runs)
    for s in runs:
        k = int(s["seed"].split("/")[3])
        assert s["hot"] == k % P.HOT_STARTS and s["place"] == k
        assert s.get("wall") != "fit" or s["place"] == s["hot"]


def test_perimeter():
    a, b = 12.0, 4.0
    t = np.linspace(0, 2 * math.pi, 200001)
    x, y = a * np.cos(t), b * np.sin(t)
    assert C.perimeter(("ellipse", a, b, 0.0)) == pytest.approx(np.hypot(np.diff(x), np.diff(y)).sum(), rel=1e-3)
    assert C.perimeter(("disc", 3.0)) == pytest.approx(6 * math.pi)


@needs_compiler
def test_every_check_can_fail():
    """The checks are judged from stored numbers. Each number that must agree or vanish is spoilt in turn, and
    exactly the check it belongs to fails."""
    got = C.one_run(spec(seed="m9/test/run/2", history="none", then="cold"))
    assert got["checks"] == C.judge(got["evidence"]) and all(got["checks"].values())
    assert set(got["evidence"]) == {"recount", "tiles", "still", "doors_free", "doors_sum", "count", "pieces", "closed", "turnstile", "floor"}
    assert got["evidence"]["pieces"][1] == got["evidence"]["pieces"][2] > 50 and got["evidence"]["still"][1] > 50
    for name, numbers in got["evidence"].items():
        spoilt = {**got["evidence"], name: [numbers[0] + 1, *numbers[1:]]}
        assert [k for k, ok in C.judge(spoilt).items() if not ok] == [name]
    out = got["evidence"]["doors_sum"]
    assert not C.judge({"doors_sum": [*out[:2], out[2] + 1, out[3]]})["doors_sum"]


@needs_compiler
def test_every_violation_is_counted():
    """The numbers behind the checks: one thing is made wrong at a time, and the count of violations rises by
    one in the check it belongs to and in no other (a lost piece counts in two)."""
    s, shape, names = C.layout(spec(seed="m9/test/run/3"))
    reader = C.Reader(s, shape, names)
    C.cool(s, spec())
    clean = reader.evidence(s)
    assert all(C.judge(clean).values())
    first, doors, still, pieces = dict(reader.first), set(reader.doors), reader.still.copy(), s.pieces()

    def failed(*want):
        got = reader.evidence(s)
        assert {k for k, ok in C.judge(got).items() if not ok} == set(want)
        assert all(got[k][0] == 1 for k in want)
        assert all(got[k] == clean[k] for k in clean if k not in want)
        reader.first, reader.doors, reader.still = dict(first), set(doors), still.copy()

    reader.still[3, 1] += 1
    failed("still")
    reader.doors = doors - {next(iter(s.doors()))}
    got = reader.evidence(s)["doors_free"]
    assert got[0] == 1 and not C.judge({"doors_free": got})["doors_free"]
    reader.doors = set(doors)
    for p in (next(p for p in pieces if any(p.free)), next(p for p in pieces if p.ends and not any(p.free))):
        key = p.family, p.ends
        reader.first[key] = first[key]._replace(least=first[key].least + 1)
        failed("pieces")
        reader.first[key] = first[key]._replace(net=p.net + sum(p.free) + 1)
        got = reader.evidence(s)["turnstile"]
        assert got[0] == 1 and got[2] >= sum(p.free) + 1
        reader.first[key] = first[key]._replace(net=p.net + sum(p.free))
        assert reader.evidence(s)["turnstile"][0] == 0
        del reader.first[key]
        got = reader.evidence(s)
        assert got["pieces"][0] == got["turnstile"][0] == 1
        reader.first = dict(first)
    shut = next(i for i, p in enumerate(pieces) if p.ends and not any(p.free) and "pin" not in (p.start, p.end))
    wrong = [*pieces]
    wrong[shut] = wrong[shut]._replace(least=abs(wrong[shut].net) + 1)
    s.pieces = lambda: wrong
    got = reader.evidence(s)
    assert got["floor"][0] == 1 and not C.judge(got)["floor"]


@needs_compiler
def test_both_sides_of_every_check_are_read_for_themselves():
    """No check compares a number with itself (faults v7 and v10 to v15 of the gate runner): each side is
    changed alone, and the check it belongs to fails. A wrong energy or number of tiles ends the run."""
    s, shape, names = C.layout(spec(seed="m9/test/run/4"))
    reader = C.Reader(s, shape, names)
    C.cool(s, spec())
    pieces, used, tiles, energy = s.pieces(), s.doors(), s.tiles(), s.energy
    assert all(C.judge(reader.evidence(s)).values())

    ends = {r: f for p in pieces if p.ends for r, f in zip(p.ends, p.free)}
    assert reader.doors == {r for r, f in ends.items() if f} and 10 < len(reader.doors) < len(ends) - 10
    shut = next(r for r, f in ends.items() if not f)
    some = next(iter(used))

    def failed(name, change):
        with pytest.MonkeyPatch.context() as patch:
            change(patch)
            ok = C.judge(reader.evidence(s))
        assert not ok.pop(name) and all(ok.values())
        assert all(C.judge(reader.evidence(s)).values())

    failed("still", lambda patch: patch.setattr(reader, "still", reader.still[:-1]))
    failed("doors_free", lambda patch: patch.setattr(s, "doors", lambda: {**used, shut: (0, 0)}))
    came, went = used[some]
    failed("doors_sum", lambda patch: patch.setattr(s, "doors", lambda: {**used, some: (came + 1, went)}))
    failed("doors_sum", lambda patch: patch.setattr(s, "doors", lambda: {**used, some: (came, went + 1)}))
    failed("recount", lambda patch: patch.setattr(s, "verify", lambda: energy + 1))
    failed("tiles", lambda patch: (patch.setattr(s, "tiles", lambda: tiles[:-1]), patch.setattr(s, "pieces", lambda: pieces)))
    i = next(i for i, p in enumerate(pieces) if any(p.sides))
    k = next(k for k, x in enumerate(pieces[i].sides) if x)
    fewer = pieces[i]._replace(sides=(*pieces[i].sides[:k], 0, *pieces[i].sides[k + 1:]))
    failed("count", lambda patch: patch.setattr(s, "pieces", lambda: [*pieces[:i], fewer, *pieces[i + 1:]]))

    for name in ("energy", "n_tiles"):
        with pytest.MonkeyPatch.context() as patch:
            patch.setattr(s, name, getattr(s, name) + 1)
            with pytest.raises(AssertionError):
                reader.evidence(s)
    clean = reader.evidence(s)
    for name in ("still", "doors_free", "pieces", "closed", "turnstile", "floor"):          # -1: could not be compared
        assert not C.judge({name: [-1, *clean[name][1:]]})[name]


@needs_compiler
def test_a_piece_that_is_gone_is_missed():
    """Pieces and closed ribbons are for ever: one that is gone, doubled or exchanged for another at the end is
    seen, though the pieces that are left are all as they were (found by the gate runner by reading)."""
    s, shape, names = C.layout(spec(seed="m9/test/run/5"))
    reader = C.Reader(s, shape, names)
    C.cool(s, spec())
    pieces, clean = s.pieces(), reader.evidence(s)
    assert all(C.judge(clean).values())
    assert clean["pieces"][1] == clean["pieces"][2] == sum(p.ends is not None for p in pieces)
    assert clean["closed"][1] == clean["closed"][2] == sum(p.ends is None for p in pieces) > 0

    def with_pieces(changed):
        with pytest.MonkeyPatch.context() as patch:
            patch.setattr(s, "pieces", lambda: changed)
            got = reader.evidence(s)
        return got, C.judge(got)

    empty = next(i for i, p in enumerate(pieces) if p.ends and not any(p.sides) and not p.net)
    other = next(i for i, p in enumerate(pieces) if p.ends and i != empty and not any(p.sides))
    ring = next(i for i, p in enumerate(pieces) if p.ends is None)
    for i, name in ((empty, "pieces"), (ring, "closed")):
        got, ok = with_pieces(pieces[:i] + pieces[i + 1:])
        assert got[name] == [1, clean[name][2] - 1, clean[name][2]] and not ok[name]
        got, ok = with_pieces([*pieces, pieces[i]])
        assert got[name] == [0, clean[name][2] + 1, clean[name][2]] and not ok[name]
    got, ok = with_pieces([pieces[other] if i == empty else p for i, p in enumerate(pieces)])
    assert got["pieces"] == [1, *clean["pieces"][1:]] and not ok["pieces"]
    for change in ({"net": pieces[ring].net + 1}, {"lean_sum": pieces[ring].lean_sum + 1}, {"tiles": pieces[ring].tiles[1:]}):
        got, ok = with_pieces([p._replace(**change) if i == ring else p for i, p in enumerate(pieces)])
        assert got["closed"] == [1, *clean["closed"][1:]] and not ok["closed"]


@needs_compiler
def test_every_property_of_a_piece_and_every_kind_of_vertex_is_watched():
    """A piece is the same only with its lean, least number, doors and length; still must stand the vertices at the
    wall of a pore and those of the pinned strip, each for itself (found by the gate runner's second set of faults)."""
    s, shape, names = C.layout(spec(seed="m9/test/run/6"))
    reader = C.Reader(s, shape, names)
    first = dict(reader.first)
    for key, p in list(first.items())[::40]:
        for change in ({"lean_sum": p.lean_sum + 1}, {"least": p.least + 1}, {"tiles": p.tiles[1:]},
                       {"free": (not p.free[0], p.free[1])}, {"free": (p.free[0], not p.free[1])}):
            reader.first = {**first, key: p._replace(**change)}
            got = reader.evidence(s)
            assert got["pieces"][0] == 1 and not C.judge(got)["pieces"]
    reader.first = first
    away = np.hypot(*C.O.wrap(s.positions() - reader.centre, C.BASE.periods).T)
    strip = np.abs(C.O.wrap(s.positions() - reader.centre + 30 * C.E_ACROSS, C.BASE.periods) @ C.E_ACROSS)
    wall, pinned, free = np.argsort(away)[:5], np.argsort(strip)[:5], np.flatnonzero((away > 20) & (strip > 20))[:5]
    period = np.array(C.BASE.periods[0], dtype=np.int32)
    assert away.min() > 5
    for vertex, moved in [(v, 1) for v in (*wall, *pinned)] + [(v, 0) for v in free]:
        s.coord[vertex] += period                 # the next image: the same place to everything but this check
        assert reader.evidence(s)["still"][0] == moved
        s.coord[vertex] -= period
    assert all(C.judge(reader.evidence(s)).values())


@needs_compiler
@pytest.mark.parametrize("what", ["hold", "cold", "anneal"])
def test_harm_done_during_a_run_is_in_its_stored_verdict(what, monkeypatch):
    """A vertex of the wall moves (by a whole period, which nothing else notices) after the start: the run must say so."""
    plain, period, calls = C.ArrivalSampler.advance, np.array(C.BASE.periods[0], dtype=np.int32), []

    def advance(s, attempts):
        calls.append(attempts)
        if len(calls) == 3:                       # in a held run the second time at the cold side, not in a copy that settles
            middle = C.O.shape_centre(where[0], C.BASE.periods)
            s.coord[np.argmin(np.hypot(*C.O.wrap(s.positions() - middle, C.BASE.periods).T))] += period
        return plain(s, attempts)
    where, layout = [], C.layout

    def noted(do):
        got = layout(do)
        where.append(got[1])
        return got
    monkeypatch.setattr(C, "layout", noted)
    monkeypatch.setattr(C.ArrivalSampler, "advance", advance)
    got = C.carry_out(spec(what="anneal", sweeps=81) if what == "anneal" else spec(then=what))
    assert got["evidence"]["still"][0] == 1
    assert [k for k, ok in got["checks"].items() if not ok] == ["still"]


@needs_compiler
def test_a_wrong_energy_in_a_wall_scan_is_in_its_stored_verdict(monkeypatch):
    do = {"what": "walls", "seed": "m9/test/w", "hot": "test", "wall_beta": 0.0, "forms": (("disc", 3.0),)}
    good = C.carry_out(do)
    assert good["checks"] == {"recount": True} and good["evidence"] == {"recount": [good["energy"], good["energy"]]}
    monkeypatch.setattr(C.ArrivalSampler, "verify", lambda s: s.energy + 1)
    bad = C.carry_out(do)
    assert bad["checks"] == {"recount": False} and bad["evidence"] == {"recount": [good["energy"] + 1, good["energy"]]}
