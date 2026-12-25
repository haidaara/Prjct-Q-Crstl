"""Tests of stage L5 of the lab studio: the obstacle editor and the ribbon view
(src/lab/obstacle_lab.py).

The acceptance test of the stage (master plan, lab stages table): "the ribbon counts on screen
equal those computed in M7". ``lab-studio/tools/check-l5.cjs`` reads the screen; here the numbers
the engine sends are compared with M7's scripts (``scripts/m7/common.py``) for the same layouts,
seeds and stages."""

import json
import random
import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.m7 import common as M7  # noqa: E402
from scripts.m7 import parts  # noqa: E402
from src.lab import obstacle_lab as L  # noqa: E402
from src.lab.session import dumps  # noqa: E402
from src.sampler import fast  # noqa: E402

# Ribbons are read from M7's compiled sampler, and M7's own layouts are checked with it.
needs_compiler = pytest.mark.skipif(not fast.available(), reason="needs a C compiler")
PORE = {"kind": "pore", "shape": ["disc", 0.5, 0.5, 2.2]}
PIN = {"kind": "pin", "shape": ["ellipse", 0.1, 0.1, 2.6, 1.4, 30]}
STAGES = [{"beta": 1.0, "sweeps": 12}, {"beta": 3.0, "sweeps": 25}, {"beta": "inf", "sweeps": 20}]


def m7_layout(name):
    return next(l for l in L.m7_layouts() if l["name"] == name)


def saved(run):
    return json.loads(dumps(run.record()))


# ------------------------------------------------------------------ equal to M7
@needs_compiler
def test_every_m7_layout_is_built_the_same():
    assert len(L.m7_layouts()) == len(M7.LAYOUTS) == 16
    for spec in L.m7_layouts():
        lab, m7 = L.Layout(spec["base"], spec["obstacles"]), M7.layout(spec["name"])
        assert lab.state.signature() == m7.state.signature(), spec["name"]
        assert (lab.counts, lab.invariants, lab.bound, lab.n) == (m7.counts, m7.invariants, m7.bound, m7.n)
        assert lab.hot_sweeps == M7.hot_sweeps(m7), spec["name"]
        for schedule in ("fast", "slow"):
            assert [[s["beta"], s["sweeps"]] for s in L.m7_cooling(lab.size, schedule)] == parts.cooling(spec["name"], schedule)


@needs_compiler
@pytest.mark.parametrize("name,schedule", [("pore_521", "fast"), ("pin_521", "fast"), ("clean_521", "fast"), ("patch_pore", "fast")])
def test_a_production_run_of_m7_comes_out_the_same(name, schedule):
    seed, spec = f"m7/p2/cool_{schedule}_{name}/1", m7_layout(name)
    lab = L.ObstacleRun(spec["base"], spec["obstacles"], seed, read_every=0, stages=[])
    lab.set_plan(L.m7_cooling(lab.layout.size, schedule))
    lab.advance(10_000)
    m7 = M7.one_run({"layout": name, "seed": seed, "stages": parts.cooling(name, schedule)})
    assert [r[2] for r in lab.readings] == [m7["hot_energy"], *m7["stage_energy"]]
    assert lab.sampler.moves == m7["moves"] and all(m7["checks"].values())
    totals = lab.read[2]
    for key, value in m7["final"]["ribbons"].items():
        assert totals[key] == value, key


@needs_compiler
def test_damage_at_the_walls_is_m7s_damage():
    spec, seed = m7_layout("pore_521"), "test-l5/damage"
    stages = [{"beta": 3.5, "sweeps": 30}, {"beta": "inf", "sweeps": 40}]
    lab = L.ObstacleRun(spec["base"], spec["obstacles"], seed, start="ideal", read_every=0, stages=stages)
    _, zone = lab.damage(4.0, 25, "inf")
    lab.advance(100)
    m7 = M7.one_run({"layout": "pore_521", "seed": seed, "start": "ideal", "stages": [[3.5, 30], ["inf", 40]],
                     "damage": {"reach": 4.0, "sweeps": 25, "rest": "inf"}})
    assert len(zone) == m7["damage_vertices"] > 100
    assert [r[2] for r in lab.readings[1:]] == [m7["damage_energy"], *m7["stage_energy"]]
    assert lab.sampler.moves == m7["moves"]
    assert all(lab.read[2][k] == v for k, v in m7["final"]["ribbons"].items())


# ------------------------------------------------------------------ the ribbons
@needs_compiler
def test_a_ribbon_keeps_its_ends_its_line_and_its_side_of_the_pore():
    run = L.ObstacleRun("cell-199", [PORE, PIN], "test-l5/ends", stages=STAGES, read_every=4)
    layout, start = run.layout, run.start_frame
    pinned = Counter(t[6] for t in start["tiles"])
    first = {q[4:6].__str__(): q[:3] for q in start["ends"]}
    tiles0 = Counter(r for t in start["tiles"] for r in t[4:6])
    while not run.finished:
        run.advance(1)
        frame = run.frame()
        assert {q[4:6].__str__(): q[:3] for q in frame["ends"]} == first        # the ends do not move
        assert Counter(r for t in frame["tiles"] for r in t[4:6]) == tiles0     # nor does a length change
        assert Counter(t[6] for t in frame["tiles"]) == pinned
        for row, (plus, minus, net, entry, exit_) in zip(layout.names, frame["ribbons"]):
            assert net == plus - minus and 2 * net + exit_ - entry == row["D"]
            assert not row["closed"] or net == row["net_at_start"]
        assert sum(r[0] + r[1] for r in frame["ribbons"]) == len(frame["mismatches"]) == frame["energy"]
    assert run.sampler.moves > 2000
    assert run.sampler.verify() == run.sampler.energy


@needs_compiler
def test_names_are_family_and_line_and_the_pore_splits_a_line():
    whole, cut = L.Layout("cell-521"), L.Layout("cell-521", [dict(PORE, shape=["disc", 0.5, 0.5, 3.7])])
    assert [r["name"] for r in whole.names] == [f"{a}:{k}" for a in range(5) for k in range(whole.lines[a])]
    assert all(r["closed"] for r in whole.names)
    lines = Counter((r["family"], r["line"]) for r in cut.names)
    assert set(lines) == {(r["family"], r["line"]) for r in whole.names}        # every line is still there
    assert sum(2 for r in cut.names if not r["closed"]) == len(cut.wall_edges[0])
    for r in cut.names:                                                          # joined before the cut
        if r["closed"]:
            assert r["after"] is None and r["before"] is None
            continue
        (after, *gap), (back, *same) = r["after"], cut.names[r["after"][0]]["before"]
        assert back == r["id"] and gap == same and cut.names[after]["line"] == r["line"]
        assert all(cut.owner[t] == 0 for t in gap)
    by_line = Counter()
    for r in cut.names:
        by_line[r["family"], r["line"]] += r["tiles"] + (len(r["after"]) - 1 if r["after"] else 0)
    assert by_line == {(r["family"], r["line"]): r["tiles"] for r in whole.names}


# ------------------------------------------------------------------ driving and replay
@needs_compiler
def test_how_the_page_drives_a_run_changes_nothing():
    rng, runs = random.Random(5), []
    for steps in (lambda: 1, lambda: rng.randint(1, 9), lambda: 1000):
        run = L.ObstacleRun("cell-199", [PORE, PIN], "test-l5/drive", stages=STAGES, read_every=3)
        while not run.finished:
            run.advance(steps())
        runs.append(saved(run))
    assert runs[0] == runs[1] == runs[2]


@needs_compiler
def test_a_steered_run_replays_and_a_changed_file_does_not():
    run = L.ObstacleRun("cell-199", [PORE, PIN], "test-l5/replay", stages=STAGES, read_every=4)
    run.advance(5)
    run.damage(2.0, 6, 4.0)
    run.advance(3)
    run.set_plan([{"beta": 2.0, "sweeps": 9}, {"beta": "inf", "sweeps": 9}])
    run.advance(100)
    rec = saved(run)
    assert [e["kind"] for e in rec["events"]] == ["pore", "pin", "plan", "brush", "plan"]
    again = L.replay(rec)
    assert again["ok"], again["differences"]
    for change in (lambda r: r["readings"][3].__setitem__(5, r["readings"][3][5] + 1),
                   lambda r: r["keyframes"][1]["ribbons"][0].__setitem__(0, 9),
                   lambda r: r["final"].__setitem__("hash", "0" * 16)):
        bad = json.loads(json.dumps(rec))
        change(bad)
        assert not L.replay(bad)["ok"]
    for change, words in ((lambda r: r["events"].append({"kind": "front", "attempt": 5}), "does not know"),
                          (lambda r: r["events"].append(dict(r["events"][0], attempt=r["final"]["attempt"])), "before the run starts"),
                          (lambda r: r["events"][0]["tiles"].pop(), "not those of its shape"),
                          (lambda r: r["events"][3]["slots"].pop(), "damage zone"),
                          (lambda r: r["config"].__setitem__("seed", "another"), "damage zone"),
                          (lambda r: r.__setitem__("format", "qlab-anneal/1"), "Not an obstacle run")):
        bad = json.loads(json.dumps(rec))
        change(bad)
        with pytest.raises(ValueError, match=words):
            L.replay(bad)


@needs_compiler
def test_keyframes_are_thinned_by_number_of_readings_only():
    run = L.ObstacleRun("cell-76", [], "test-l5/frames", start="ideal", stages=[{"beta": 1.0, "sweeps": 130}], read_every=1)
    run.advance(1000)
    frames = saved(run)["keyframes"]
    assert [f["reading"] for f in frames] == [*range(0, 131, 4), 130]
    assert all(f["energy"] == run.readings[f["reading"]][2] for f in frames)


# ------------------------------------------------------------------ what is refused
def test_layouts_that_make_no_sense_are_refused():
    for base, obstacles, words in (
            ("cell-1000", [], "Unknown tiling"),
            ("cell-199", [{"kind": "front", "shape": ["disc", .5, .5, 2]}], "a pore or a pin"),
            ("cell-199", [{"kind": "pore", "shape": ["star", 1]}], "Unknown shape"),
            ("cell-199", [{"kind": "pore", "shape": ["disc", .5, .5, 50]}], "radius"),
            ("cell-199", [{"kind": "pore", "shape": ["ellipse", .5, .5, 1, 3, 0]}], "long half axis first"),
            ("cell-199", [{"kind": "pore", "shape": ["tiles", 199]}], "does not exist"),
            ("cell-199", [{"kind": "pore", "shape": ["disc", .5, .5, 7]}], "at most 60%"),
            ("cell-199", [PORE, dict(PORE)], "holds no tile"),
            ("cell-199", [PORE] * 13, "At most 12")):
        with pytest.raises(ValueError, match=words):
            L.Layout(base, obstacles)
    with pytest.raises(ValueError, match="fast"):
        L.m7_cooling(521, "medium")


@needs_compiler
def test_runs_that_make_no_sense_are_refused():
    for kwargs, words in (({"seed": 5}, "text"), ({"seed": ""}, "text"), ({"start": "warm"}, "hot"),
                          ({"read_every": -1}, "Readings"), ({"read_every": 2.5}, "Readings"), ({"hot_sweeps": -3}, "hot start")):
        with pytest.raises(ValueError, match=words):
            L.ObstacleRun("cell-76", **kwargs)
    run = L.ObstacleRun("cell-76", stages=STAGES)
    with pytest.raises(ValueError, match="no wall"):
        run.damage(3, 10, 4.0)


def test_a_tile_exactly_on_the_outline_may_fall_on_either_side_and_no_other():
    """The outline is a comparison of rounded numbers, which Linux and Windows may round
    differently; a recorded run keeps its own tiles, but only such ties are allowed."""
    plain = L.Layout("cell-199")
    centres = L.O.tile_centres(plain.state)
    c = L.O.shape_centre(["disc", 0.5, 0.5, 1], plain.cell_periods)
    d = L.O.wrap(centres - c, plain.periods)
    far = sorted((float(x), k) for k, x in enumerate((d * d).sum(axis=1)))
    radius = far[20][0] ** 0.5                                    # passes through tile centre 20
    shape = {"kind": "pore", "shape": ["disc", 0.5, 0.5, radius]}
    hit = {k for x, k in far if x < radius ** 2 - 1e-6}
    tie = {k for x, k in far if abs(x - radius ** 2) < 1e-9}
    assert tie
    for extra in (set(), tie):
        chosen = sorted(L.O.tidy_tiles(plain.state, sorted(hit | extra)))
        assert L.Layout("cell-199", [shape], recorded=[chosen]).obstacles[0]["tiles"] == chosen
    with pytest.raises(ValueError, match="not those of its shape"):
        L.Layout("cell-199", [shape], recorded=[chosen[1:]])


# ------------------------------------------------------------------ the demo runs
@needs_compiler
@pytest.mark.parametrize("name", ["pore", "pin"])
def test_the_committed_demo_runs_replay_on_this_core(name):
    rec = json.loads((ROOT / "lab-studio" / "runs" / f"obstacle-demo-{name}.json").read_text(encoding="utf-8"))
    result = L.replay(rec)
    assert result["ok"], result["differences"]
    m7 = M7.one_run({"layout": f"{name}_521", "seed": rec["config"]["seed"], "stages": parts.cooling(f"{name}_521", "fast")})
    totals = rec["keyframes"][-1]["totals"]
    assert all(totals[k] == v for k, v in m7["final"]["ribbons"].items())
