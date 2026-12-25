"""Tests of stage L4 of the lab studio: the annealing console (src/lab/console.py).

The acceptance test of the stage (master plan, lab stages table): "a scripted run and the same
run driven from the lab give identical results for the same seed". Here the lab side is an
``AnnealRun`` driven in random pieces with brushes and plan changes, as the page drives it;
the scripted side uses M6's functions only."""

import json
import math
import random
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.annealing import schedules as S  # noqa: E402
from src.annealing.runner import WindowCounter, anneal, disc_zone, make_sampler  # noqa: E402
from src.lab.console import (AnnealRun, array_hash, check_events, compare, preset,  # noqa: E402
                             replay, scripted)
from src.lab.session import dumps, open_source  # noqa: E402
from src.measures.perp import window_report  # noqa: E402
from src.measures.violations import violation_census  # noqa: E402
from src.sampler import fast  # noqa: E402

# The console makes its runs with M5's compiled sampler.
needs_compiler = pytest.mark.skipif(not fast.available(), reason="needs a C compiler")


def drive(run, rng, steer=True):
    """Drive a run as the page does: pieces of random length, a paint brush and a plan change
    part-way."""
    n = run.n
    brushed = changed = False
    while not run.finished:
        run.advance(rng.randint(1, 40))
        if steer and not brushed and run.attempts > 120 * n:
            v = run.positions()[rng.randrange(n)]
            run.brush({"mode": "paint", "points": [[float(v[0]), float(v[1])], [float(v[0]) + 1, float(v[1])]],
                       "radius": 2.0}, hot_beta=0.3, sweeps=12)
            brushed = True
        if steer and not changed and run.attempts > 260 * n:
            rest = run.remaining()
            rest[0]["sweeps"] += 3
            run.set_plan(rest + [{"beta": "inf", "sweeps": 30}])
            changed = True
    return run


PLAN = (S.linear_beta(1, 4, 7, 420).then(S.quench(60)))


def plan_json():
    return preset("linear_beta", beta_start=1, beta_end=4, steps=7, sweeps=420)["stages"] + \
        preset("quench", sweeps=60)["stages"]


@needs_compiler
@pytest.mark.parametrize("cell,seed,start,rule", [(29, 3, "ideal", "metropolis"), (199, 7, "hot", "metropolis"),
                                                  (76, 5, "half-turn", "heat_bath")])
def test_lab_driven_run_equals_the_scripted_run(cell, seed, start, rule):
    run = AnnealRun(cell=cell, seed=seed, start=start, hot_sweeps=15, rule=rule, stages=plan_json())
    run.brush({"mode": "disc", "x": 2.0, "y": 1.0, "fraction": 0.3}, hot_beta=0.0, sweeps=20)
    drive(run, random.Random(seed))
    rec = json.loads(dumps(run.record()))
    sc = scripted(rec)
    assert sc["readings"] == rec["readings"]
    assert sc["passages"] == rec["passages"]
    assert sc["hash"] == rec["final"]["hash"]
    assert sc["stage_energies"] == [s["energy"] for s in rec["stage_log"]]
    again = replay(rec)
    assert again["ok"], again["differences"]


@needs_compiler
def test_brush_at_the_start_equals_one_uncut_m6_anneal():
    """Disc damage then the plan, as one M6 schedule run in one call (no cuts at all)."""
    run = AnnealRun(cell=199, seed=11, stages=plan_json())
    zid, slots = run.brush({"mode": "disc", "x": 0.0, "y": 0.0, "fraction": 0.3}, hot_beta=0.0, sweeps=20,
                           rest_beta=4.0)
    centre = run.zones[zid]["how"]["centre_slot"]
    drive(run, random.Random(2), steer=False)
    s = make_sampler(open_source("cell-199", ROOT), 11)
    zone = disc_zone(s, 0.3, centre_slot=centre)
    assert sorted(np.flatnonzero(zone).tolist()) == slots
    counter = WindowCounter(s)
    sched = S.damage(0.0, 20, beta_rest=4.0).then(PLAN)
    grid = list(range(0, sched.sweeps * s.n + 1, s.n))
    res = anneal(s, sched, target=None, zone=zone, readings=grid,
                 observe=lambda x: (x.attempts, x.energy, round(float(x.width()), 12), counter.outside(x)))
    lab = [(r[0], r[2], r[3], r[4]) for r in run.readings]
    assert lab == [tuple(o) for o in res["observed"]]
    assert array_hash(s) == array_hash(run.sampler)


@needs_compiler
def test_healing_time_is_m6s_first_passage_after_the_damage():
    run = AnnealRun(cell=76, seed=4, stages=[{"beta": 3.0, "sweeps": 400}])
    run.brush({"mode": "disc", "x": 0.0, "y": 0.0, "fraction": 1.0}, hot_beta=0.0, sweeps=30)
    drive(run, random.Random(9), steer=False)
    s = make_sampler(open_source("cell-76", ROOT), 4)
    anneal(s, S.damage(0.0, 30, beta_rest=3.0), target=None, zone=np.ones(s.n, dtype=np.int32))
    start = s.attempts
    heal = anneal(s, S.hold(3.0, 400))
    assert run.passages[0] == {"from": 0, "at": 0, "moves": 0, "energy_before_damage": None}         # the ideal start is healed
    assert run.passages[1]["from"] == start
    assert run.passages[1]["at"] == start + heal["first_passage"]
    assert run.passages[1]["moves"] == heal["first_passage_moves"]
    assert run.passages[1]["energy_before_damage"] == 2                  # healed before the damage


@needs_compiler
def test_stage_cut_by_a_brush_keeps_its_own_start_and_late_mean():
    """Independent review L4, F1: hold at beta 3 for 1,000 sweeps on 76 tiles, a brush at
    sweep 700 for 200 sweeps. The hold began at 0 and its late mean holds only its own readings."""
    run = AnnealRun(cell=76, seed=3, start="hot", stages=[{"beta": 3.0, "sweeps": 1000}])
    run.advance(700)
    run.brush({"mode": "disc", "x": 0.0, "y": 0.0, "fraction": 0.4}, hot_beta=0.0, sweeps=200)
    run.advance(10_000)
    assert run.finished
    brush_log, hold_log = run.stage_log
    assert brush_log["stage"].get("zone") and hold_log["stage"]["beta"] == 3.0
    assert hold_log["from"] == 0 and hold_log["to"] == 1200 * run.n
    assert hold_log["own_attempts"] == 1000 * run.n
    n = run.n
    own = [r for r in run.readings if r[7] is None and 0 < r[0] <= 1200 * n]
    assert len(own) == 1000
    late = [r[2] for k, r in enumerate(own) if k + 1 > 500]          # the hold's own second half
    assert hold_log["late_readings"] == 500
    assert hold_log["late_mean_energy"] == pytest.approx(sum(late) / len(late))
    assert all(r[7] is None for r in run.readings if r[0] > 900 * n)   # the brush ended at sweep 900


@needs_compiler
def test_brush_after_a_plan_that_ended_hot_rests_at_that_beta():
    """Independent review L4, F2: rest beta after a finished plan ending at beta 0 is 0, not inf."""
    run = AnnealRun(cell=29, seed=2, stages=[{"beta": 0.0, "sweeps": 5}])
    run.advance(5)
    run.brush({"mode": "disc", "x": 0.0, "y": 0.0, "fraction": 0.5}, hot_beta=0.0, sweeps=3)
    assert run.queue[0]["beta"] == 0.0
    fresh = AnnealRun(cell=29, seed=2, stages=[])
    fresh.brush({"mode": "disc", "x": 0.0, "y": 0.0, "fraction": 0.5}, hot_beta=0.0, sweeps=3)
    assert math.isinf(fresh.queue[0]["beta"])


@needs_compiler
def test_replay_catches_a_changed_reading_and_refuses_unknown_kinds():
    run = AnnealRun(cell=29, seed=1, stages=[{"beta": 2.0, "sweeps": 50}])
    run.advance(50)
    rec = json.loads(dumps(run.record()))
    assert replay(rec)["ok"]
    bad = json.loads(dumps(rec))
    bad["readings"][10][2] += 2
    out = replay(bad)
    assert not out["ok"] and "readings[10]" in out["differences"][0]
    bad = json.loads(dumps(rec))
    bad["keyframes"][0]["tiles"][0][0] += 1
    assert not replay(bad)["ok"]
    for kind in ("pin", "pore", "front", "zap"):
        bad = json.loads(dumps(rec))
        bad["events"].append({"kind": kind, "attempt": 0})
        with pytest.raises(ValueError, match="does not know"):
            check_events(bad)


@needs_compiler
def test_frame_counts_are_the_engines():
    run = AnnealRun(cell=199, seed=2, start="hot", hot_sweeps=5, stages=[{"beta": 1.5, "sweeps": 10}])
    run.advance(10)
    f = run.frame()
    st = run.sampler.to_state()
    assert len(f["mismatches"]) == f["energy"] == len(violation_census(st, "index")["single"])
    assert len(f["tiles"]) == 199 and len(f["perp"]) == len(f["vertices"]) == run.n
    assert f["outside"] == run.counter.outside(run.sampler) == window_report(st, "mean")["outside"]
    # phason field: mean over the tile's corners of |h~ - mean|, recomputed from the M1 state
    h, _ = run.perp_points()
    dist = np.hypot(h[:, 0], h[:, 1])
    slot = {tuple(int(x) for x in c): k for k, c in enumerate(run.sampler.coord)}
    t = run.sampler.tiles()
    for k in (0, 50, 198):
        u, i, j = (int(x) for x in t[k])
        base = run.sampler.coord[u].astype(int)
        corners = [base, base + np.eye(5, dtype=int)[i], base + np.eye(5, dtype=int)[j],
                   base + np.eye(5, dtype=int)[i] + np.eye(5, dtype=int)[j]]
        vals = [dist[slot[tuple(int(x) for x in c)]] for c in corners]
        assert abs(sum(vals) / 4 - f["phason"][k]) < 1e-3
    # every tile drawn inside the cell: its centre reduced into the parallelogram
    r = np.array(run.info()["cell"]).T
    e = np.array(run.info()["basis"])
    for x, y, i, j in f["tiles"]:
        c = np.array([x, y]) + (e[i] + e[j]) / 2
        frac = np.linalg.solve(r, c)
        assert (-1e-6 <= frac).all() and (frac <= 1 + 1e-6).all()


@needs_compiler
def test_compare_removes_a_shift_of_the_whole_tiling():
    a = AnnealRun(cell=76, seed=1, start="hot", hot_sweeps=4, stages=[])
    b = AnnealRun(cell=76, seed=1, start="hot", hot_sweeps=4, stages=[])
    assert compare(a, b)["different"] == 0
    d = np.array([1, -1, 0, 0, 0], dtype=np.int32)       # zero sum: every vertex keeps its index
    b.sampler.coord += d
    out = compare(a, b)
    assert out["different"] == 0 and out["same"] == 76 and len(out["only_b"]) == 0
    c = AnnealRun(cell=76, seed=2, start="hot", hot_sweeps=4, stages=[])
    out = compare(a, c)
    assert out["different"] > 0 and out["different"] == len(out["only_a"])


def test_presets_are_m6_schedules():
    p = preset("linear_beta", beta_start=0, beta_end=4, steps=9, sweeps=1600)
    sched = S.linear_beta(0, 4, 9, 1600)
    assert [(st["beta"], st["sweeps"]) for st in p["stages"]] == [(s.beta, s.sweeps) for s in sched.stages]
    q = preset("quench", sweeps=10)["stages"]
    assert q == [{"beta": "inf", "sweeps": 10}]
    tj = preset("tang_jaric", sweeps_per_step=5)["stages"]
    assert [st["beta"] for st in tj] == list(S.TANG_JARIC_BETAS)
    heat = preset("tang_jaric_heating", sweeps_per_step=5)["stages"]
    assert [st["beta"] for st in heat] == list(reversed(S.TANG_JARIC_BETAS))


@needs_compiler
def test_paint_zone_is_every_vertex_within_the_radius_of_a_point():
    run = AnnealRun(cell=199, seed=1, stages=[])
    pos = run.positions(reduced=False)
    p = pos[17]
    slots, how = run.zone_slots({"mode": "paint", "points": [[float(p[0]), float(p[1])]], "radius": 1.5})
    assert 17 in slots
    near = [k for k in range(run.n) if np.hypot(*(pos[k] - p)) <= 1.5]
    assert set(near) <= set(slots)
    with pytest.raises(ValueError):
        run.zone_slots({"mode": "paint", "points": [], "radius": 1.0})
    with pytest.raises(ValueError):
        run.brush({"mode": "disc", "x": 0, "y": 0, "fraction": 0}, 0.0, 5)


@needs_compiler
def test_bad_input_is_refused():
    with pytest.raises(ValueError):
        AnnealRun(cell=3571)
    with pytest.raises(ValueError):
        AnnealRun(cell=29, stages=[{"beta": -1, "sweeps": 3}])
    with pytest.raises(ValueError):
        AnnealRun(cell=29, stages=[{"beta": 1, "sweeps": 2.5}])
    with pytest.raises(ValueError):
        AnnealRun(cell=29, stages=[{"beta": 1, "sweeps": 3, "hot_beta": 0, "zone": "z9"}])
    run = AnnealRun(cell=29, stages=[{"beta": "inf", "sweeps": 3}])
    with pytest.raises(ValueError):
        run.advance(-1)
    assert run.remaining() == [{"beta": "inf", "sweeps": 3}]
    run.advance(5)
    assert run.finished and run.attempts == 3 * run.n
    assert json.loads(dumps(run.record()))["readings"][-1][1] == "inf"
    assert run.stage_log[0]["stage"]["beta"] == "inf" and math.isinf(run.sampler.beta) is False


@needs_compiler
def test_peak_ratios_of_the_ideal_cell_are_one_and_fall_with_q_perp_when_hot():
    from src.lab.console import peaks, spot_phase
    ideal = AnnealRun(cell=521, seed=1, stages=[])
    out = peaks(ideal)["peaks"]
    assert len(out) >= 10
    # the ideal cell: 1 within 5 % for the strong peaks; the weak ones of large |Q_perp| carry
    # a finite-cell offset (I0 is computed for windows filled evenly), up to 15 % on 521 tiles
    assert all(abs(p["ratio"] - 1) < 0.05 for p in out if p["qperp2"] < 4)
    assert all(abs(p["ratio"] - 1) < 0.2 for p in out)
    hot = AnnealRun(cell=521, seed=1, start="hot", hot_sweeps=30, stages=[])
    by = {}
    for p in peaks(hot)["peaks"]:
        by.setdefault(round(p["qperp2"], 2), []).append(p["ratio"])
    means = [sum(v) / len(v) for k, v in sorted(by.items())]
    assert means == sorted(means, reverse=True) and means[-1] < 0.6
    # spot phase: nearly one phase on the ideal cell, spread out on the hot one
    m = out[0]["m"]

    def spread(run):
        ph = np.array([t[0] for t in spot_phase(run, m)["tiles"]])
        return float(np.hypot(np.cos(ph).mean(), np.sin(ph).mean()))      # 1 = all in phase
    assert spread(ideal) > 0.95 and spread(hot) < spread(ideal)
    with pytest.raises(ValueError):
        spot_phase(ideal, m, radius=40)


@needs_compiler
@pytest.mark.parametrize("label", ["A", "B"])
def test_the_committed_demo_runs_replay_on_this_core(label):
    rec = json.loads((ROOT / "lab-studio" / "runs" / f"anneal-demo-{label}.json").read_text(encoding="utf-8"))
    result = replay(rec)
    assert result["ok"], result["differences"]


@needs_compiler
def test_a_zone_replays_with_either_of_two_equally_near_vertices_and_no_other():
    """On another computer rounding may pick another of the vertices at the disc's rim."""
    run = AnnealRun(cell=199, seed=3, stages=[{"beta": 2.0, "sweeps": 10}])
    pos = run.positions(reduced=False)[0]
    x, y = float(pos[0]), float(pos[1])
    dist = run._nearest_slot(x, y)[1]
    order = np.argsort(dist, kind="stable")
    tied = next(k for k in range(20, run.n - 1) if abs(dist[order[k]] - dist[order[k - 1]]) < 1e-9)
    far = next(k for k in range(tied, run.n) if dist[order[k]] - dist[order[tied]] > 1e-3)
    how = {"mode": "disc", "x": x, "y": y, "fraction": tied / run.n}
    _, slots = run.brush(how, hot_beta=0.0, sweeps=5)
    before = [int(k) for k in order[:tied - 1]]
    assert run.is_zone(how, slots)
    assert run.is_zone(how, before + [int(order[tied])])        # the other vertex of the pair
    wrong = sorted(before + [int(order[far])])
    assert not run.is_zone(how, wrong)
    assert not run.is_zone(how, before) and not run.is_zone(how, before + before[:1])
    run.advance(15)
    rec = json.loads(dumps(run.record()))
    assert replay(rec)["ok"]
    rec["events"][1]["slots"] = wrong
    assert not replay(rec)["ok"]
