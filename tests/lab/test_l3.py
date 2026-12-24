"""Tests of stage L3 of the lab studio: the M4 sampler in the lab, the twelve-edge strip, the
mismatch names, the movie rows, the formats and the histogram (docs/lab/design-L3.md)."""

import json
import random
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.energy.matching_rules import MatchingRuleEnergy, four_level_delta  # noqa: E402
from src.lab.histogram import StateHistogram  # noqa: E402
from src.lab.microscope import (MismatchNames, check_strip, hexagon_edges,  # noqa: E402
                                strip_delta, tiles_after)
from src.lab.panels import perp_panel, run_placement, tile_arrows  # noqa: E402
from src.lab.session import (LabSession, checksum, dumps, open_source, paper_arrows,  # noqa: E402
                             replay_run, same_record)
from src.lattice.state import FlipStatus  # noqa: E402
from src.measures.perp import window_report  # noqa: E402
from src.measures.violations import violation_census  # noqa: E402
from src.sampler.metropolis import MetropolisSampler  # noqa: E402

E = MatchingRuleEnergy.four_level()
DONE = FlipStatus.DONE


@pytest.mark.parametrize("name", ["cell-11", "cell-29", "cell-199", "reference-4406"])
def test_strip_counts_the_same_energy_change_as_m3_and_obeys_the_two_edge_rule(name):
    st = open_source(name, ROOT)
    rng = random.Random(5)
    seen = 0
    for _ in range(1500):
        v = rng.choice(st.slot_vert)
        status, plan = st.flip_plan(v)
        if status is not DONE:
            continue
        rec = hexagon_edges(st, E, plan)
        assert [r["place"] for r in rec].count("outline") == 6
        check_strip(st, plan, rec)
        assert strip_delta(rec) == E.flip_cost(st, v).delta == four_level_delta(E, st, plan)
        assert all(r["before"] != "single" and r["after"] != "single" for r in rec if r["place"] != "outline")
        changed = [r for r in rec if r["before"] != r["after"] and r["place"] == "outline"]
        assert 0 < len(changed) <= 2 or all(r["before"] == "open" for r in rec if r["place"] == "outline")
        seen += 1
        if rng.random() < 0.5:       # wander, so that mismatches are around
            after = tiles_after(st, E, plan)
            st.flip(v)
            for s in plan[0]:
                assert paper_arrows(after[s]) == tile_arrows(st, s)
    assert seen > 200


def test_lab_trials_are_exactly_the_m4_samplers_moves():
    """Same seed, same start: the lab's trials pick the same vertices, draw the same numbers
    and end in the same state as a bare M4 sampler. The lab decides nothing itself."""
    st_lab, st_bare = open_source("cell-199", ROOT), open_source("cell-199", ROOT)
    lab = LabSession(st_lab, seed=77, temperature=0.8)
    bare = MetropolisSampler(st_bare, E, 1 / 0.8, seed=77)
    for k in range(3000):
        ev = lab.trial()
        bare.step()
        c, outcome, delta, u, new_centre = bare.last
        assert ev["vertex"] == list(c) and ev["attempt"] == bare.attempts
        if ev["status"] == "DONE":
            assert ev["dE"] == delta and ev["draw"] == u
            assert ev["outcome"] == {"ACCEPTED": "accepted", "THERMAL": "rejected"}[outcome]
        else:
            assert outcome == ev["status"]
    assert checksum(st_lab) == checksum(st_bare) and lab.energy == bare.energy == bare.verify()
    lab.movie(20000)
    bare.run(20000 // st_bare.n_vertices) if 20000 % st_bare.n_vertices == 0 else [bare.step() for _ in range(20000)]
    assert checksum(st_lab) == checksum(st_bare) and lab.energy == bare.energy


@pytest.mark.parametrize("name,temperature", [("cell-76", 2.0), ("reference-4406", 1.5)])
def test_movie_keeps_mismatches_names_and_dots_right(name, temperature):
    st = open_source(name, ROOT)
    lab = LabSession(st, name, seed=3, temperature=temperature)
    evs = lab.movie(30000)
    movie = next(e for e in evs if e["kind"] == "movie")
    assert movie["rows"] and movie["to"] - movie["from"] == 30000
    census = violation_census(st)
    assert set(census["single"]) == lab.mismatches and len(lab.mismatches) == lab.energy
    assert set(lab.names.names) == lab.mismatches
    assert sum(r[3] for r in movie["rows"]) == lab.energy - lab.initial["energy"]
    last = movie["rows"][-1]
    for slot, status, n in last[7]:
        v = st.slot_vert[slot]
        assert int(st.flip_plan(v)[0]) == status and len(st.vert_tiles[v]) == n
    for s, base in last[4]:
        assert list(st.tile_base[s]) == base


def test_mismatch_names_walk_are_born_and_vanish():
    names = MismatchNames([((0, 0, 0, 0, 0), 1), ((1, 0, 0, 0, 0), 2)])
    a, b = ((0, 0, 0, 0, 0), 1), ((1, 0, 0, 0, 0), 2)
    c, d = ((0, 1, 0, 0, 0), 3), ((0, 0, 1, 0, 0), 4)
    walk = names.apply([a], [c])
    assert walk == [[1, [0, 0, 0, 0, 0], 1, -1], [1, [0, 1, 0, 0, 0], 3, 1]]
    born = names.apply([], [d, a])
    assert sorted(x[0] for x in born) == [3, 4] and names.names[a] == 3
    gone = names.apply([b, d], [])
    assert {x[0] for x in gone} == {2, names.next - 1} and all(x[3] == -1 for x in gone)
    assert set(names.names) == {a, c}


def test_names_follow_a_mismatch_that_walks_in_the_lab():
    st = open_source("cell-199", ROOT)
    lab = LabSession(st, seed=2, temperature=1.0)
    walks = births = 0
    for ev in lab.trials_batch(20000):
        if ev.get("changed"):
            signs = sorted(x[3] for x in ev["mis"])
            ids = {x[0] for x in ev["mis"]}
            if ev["dE"] == 0 and signs == [-1, 1]:
                assert len(ids) == 1
                walks += 1
            if ev["dE"] == 2:
                assert signs == [1, 1] and len(ids) == 2
                births += 1
            if ev["dE"] == -2:
                assert signs == [-1, -1]
    assert walks > 10 and births > 5
    assert set(lab.names.names) == lab.mismatches


def test_movie_and_microscope_run_replays_and_tampering_is_caught():
    st = open_source("cell-29", ROOT)
    lab = LabSession(st, "cell-29", seed=12, temperature=1.0)
    lab.trials_batch(300)
    lab.movie(5000, temperature=2.5)
    lab.click(next(v for v in st.slot_vert if st.flip_plan(v)[0] is DONE))
    lab.trials_batch(200, temperature=0.7)
    for _ in range(40):
        lab.movie(2000)
    run = json.loads(dumps(lab.run_record(keyframes=5)))
    kinds = [e["kind"] for e in run["events"]]
    assert {"trial", "set-T", "movie", "click", "keyframe"} <= set(kinds)
    assert "why" not in json.dumps(run["events"][:400]).replace("why_template", "")
    assert checksum(replay_run(run)) == checksum(st)
    assert checksum(replay_run(run, check_random=False)) == checksum(st)
    bad = json.loads(json.dumps(run))
    k = next(i for i, e in enumerate(bad["events"]) if e["kind"] == "movie" and e["rows"])
    bad["events"][k]["rows"][0][3] += 2
    with pytest.raises(AssertionError):
        replay_run(bad)
    bad = json.loads(json.dumps(run))
    k = next(i for i, e in enumerate(bad["events"]) if e["kind"] == "set-T")
    bad["events"][k]["T"] = 3.0
    with pytest.raises(AssertionError):
        replay_run(bad)
    # a keyframe is compared whole (the page scrubs from it): a moved tile, a changed energy or
    # an edited name list are caught even though its checksum field is left as recorded
    for edit in ("tiles", "energy", "mismatch_names", "present"):
        bad = json.loads(json.dumps(run))
        snap = next(e for e in bad["events"] if e["kind"] == "keyframe")["snapshot"]
        if edit == "tiles":
            snap["tiles"][0], snap["tiles"][1] = snap["tiles"][1], snap["tiles"][0]
        elif edit == "energy":
            snap["energy"] += 2
        elif edit == "mismatch_names":
            snap["mismatch_names"][0][0] += 1000
        else:
            snap["present"][0] = not snap["present"][0]
        with pytest.raises(AssertionError, match="Keyframe"):
            replay_run(bad)
        with pytest.raises(AssertionError, match="Keyframe"):
            replay_run(bad, check_random=False)


@pytest.mark.parametrize("kind", ["pore", "brush", "teleport"])
def test_reserved_and_unknown_kinds_are_refused_not_skipped(kind):
    lab = LabSession(open_source("cell-11", ROOT), seed=1)
    lab.trials_batch(20)
    run = json.loads(dumps(lab.run_record()))
    run["events"].insert(5, {"n": 5, "kind": kind})
    with pytest.raises(ValueError, match="reserved|kept for stages|unknown"):
        replay_run(run)


def test_stage_l2_run_still_replays_with_its_own_draws():
    run = json.loads((ROOT / "tests/lab/data/l2-run-cell-29.json").read_text())
    assert run["format"] == "qlab-run/2"
    final = replay_run(run)
    assert checksum(final) == run["final_checksum"]
    run["events"][10]["vertex"] = run["events"][11]["vertex"]
    with pytest.raises(AssertionError):
        replay_run(run)


def test_temperature_change_is_an_event_at_its_attempt():
    lab = LabSession(open_source("cell-29", ROOT), seed=4, temperature=1.0)
    lab.trials_batch(100)
    out = lab.trials_batch(10, temperature=0.5)
    assert out[0]["kind"] == "set-T" and out[0]["attempt"] == 100 and out[0]["T"] == 0.5
    assert all(e["T"] == 0.5 for e in out[1:])
    assert lab.set_temperature(0.5) is None
    assert lab.sampler.beta == 2.0


def test_run_placement_count_is_m2s_count():
    for name, want in (("cell-199", "mean"), ("reference-4406", "stored")):
        st = open_source(name, ROOT)
        lab = LabSession(st, seed=6, temperature=3.0)
        lab.movie(4000)
        assert run_placement(st) == want
        p = perp_panel(st)
        rep = window_report(st, want)
        assert p["run_outside"] == rep["outside"] and p["run_excess"] == rep["excess"]
        for label, _, _, _, _, r in p["points"]:
            assert r == pytest.approx(rep["excess_by_vertex"][tuple(label)], abs=1e-9)


def test_histogram_passes_at_the_true_temperature_and_fails_at_a_wrong_one():
    st = open_source("cell-11", ROOT)
    lab = LabSession(st, "cell-11", seed=7, temperature=1.0)
    lab.histogram = StateHistogram.for_state(st, lab.model)
    assert len(lab.histogram.listing) == 20 and lab.histogram.per_state
    lab.movie(200 * 11)
    lab.histogram.restart(lab, "after 200 sweeps")
    lab.movie(15000 * 11)
    good = lab.histogram.report(1.0)
    assert good["sweeps"] == 15000 and good["unknown"] == 0
    assert good["p_corrected"] > 1e-3 and good["inefficiency"] >= 1
    assert sum(b["count"] for b in good["bars"]) == 15000
    wrong = lab.histogram.report(1.4)
    assert wrong["p_corrected"] < 1e-6
    lab.set_temperature(0.5)
    assert lab.histogram.report(0.5)["sweeps"] == 0     # a new temperature starts a new count


def test_the_committed_demo_run_replays_on_this_core():
    """Moves, random numbers and panel keyframes of the demo run against the core as it is now. A
    core change that moves a panel number needs the demo recorded again (tools/record_demo.py)."""
    replay_run(json.loads((ROOT / "lab-studio" / "runs" / "demo-cell-199.json").read_text(encoding="utf-8")))


def test_records_compare_whole_numbers_exactly_and_others_to_the_last_digits():
    a = {"E": 8, "pos": [[1.0, 2.0]], "name": "x"}
    assert same_record(a, {"E": 8, "pos": [[1.0 + 1e-13, 2]], "name": "x"})
    for bad in ({"E": 9, "pos": [[1.0, 2.0]], "name": "x"}, {"E": 8, "pos": [[1.0 + 1e-6, 2.0]], "name": "x"},
                {"E": 8, "pos": [[1.0]], "name": "x"}, {"E": 8, "pos": [[1.0, 2.0]]}):
        assert not same_record(a, bad)
