"""Tests of the lab engine (src/lab/session.py), stages L1 and L3 of the lab studio.

Since L3 the Monte Carlo decisions are the M4 sampler's and an event stores no sentence (the
page writes it from the numbers, template qlab-why/1); the L1 checks below still hold."""

import json
import math
import random
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.lab.session import (LabSession, checksum, edge_kind, fnv1a, open_source,  # noqa: E402
                             replay_run, state_from_snapshot)
from src.lattice.checks import corner_angle  # noqa: E402
from src.lattice.state import FlipStatus  # noqa: E402
from src.measures.violations import violation_census  # noqa: E402


def pilot_rule(state):
    """The model choice pilot's count (independent of M2's arrows): an edge from an index-2
    vertex to an index-3 vertex whose two tiles disagree (acute / obtuse) at its low end."""
    n = 0
    for (low, family), tiles in state.edge_tiles.items():
        if len(tiles) != 2 or sum(low) + state.index_offset != 2:
            continue
        acute = []
        for s in tiles:
            k = state.tile_corners[s].index(low)
            acute.append(corner_angle(state.tile_i[s], state.tile_j[s], 1 - 2 * (k & 1), 1 - (k & 2)) < 2.5)
        n += acute[0] != acute[1]
    return n


@pytest.mark.parametrize("name,temperature", [("cell-29", 1.0), ("cell-199", 2.0), ("reference-4406", 1.0)])
def test_local_energy_change_equals_full_recount(name, temperature):
    st = open_source(name, ROOT)
    lab = LabSession(st, name, seed=3, temperature=temperature)
    assert lab.energy == pilot_rule(st)
    for ev in lab.trials_batch(3000):
        if ev["changed"] or ev.get("outcome") == "rejected":
            census = violation_census(st)
            assert set(census["single"]) == lab.mismatches
            assert lab.energy == len(census["single"]) == pilot_rule(st)
            assert census["counts"]["double"] == census["counts"]["mixed"] == 0


def test_lowest_cell_has_two_mismatches_and_reference_none():
    assert LabSession(open_source("cell-199", ROOT)).energy == 2
    assert LabSession(open_source("cell-1364", ROOT)).energy == 2
    assert LabSession(open_source("reference-4406", ROOT)).energy == 0


def test_event_fields_and_metropolis_rule():
    lab = LabSession(open_source("cell-199", ROOT), seed=11, temperature=0.7)
    kinds = set()
    for ev in lab.trials_batch(4000):
        json.dumps(ev)
        kinds.add(ev["status"])
        st = FlipStatus[ev["status"]]
        if st is not FlipStatus.DONE:
            assert not ev["changed"] and ev["outcome"] in ("no-hexagon", "refused")
            assert ("moves" in ev) is False
            continue
        assert ev["dE"] == len(ev["mismatch_after"]) - len(ev["mismatch_before"])
        if ev["dE"] <= 0:
            assert ev["outcome"] == "accepted" and ev["draw"] is None and ev["p_accept"] == 1.0
        else:
            assert ev["p_accept"] == pytest.approx(math.exp(-ev["dE"] / 0.7))
            assert (ev["outcome"] == "accepted") == (ev["draw"] < ev["p_accept"])
        assert ev["changed"] == (ev["outcome"] == "accepted")
        assert ev["E"] == ev["e_before"] + (ev["dE"] if ev["changed"] else 0)
    assert {"DONE", "NOT_THREEFOLD", "FORBIDDEN"} <= kinds


def test_forbidden_only_for_short_hexagons_with_centre_index_2_or_3():
    lab = LabSession(open_source("cell-521", ROOT), seed=5, temperature=3.0)
    seen = 0
    for ev in lab.trials_batch(6000):
        if ev["status"] == "FORBIDDEN":
            seen += 1
            assert ev["index"] in (2, 3) and ev["new_index"] in (0, 5)
            thick = sum((j - i) % 5 in (1, 4) for _, i, j in ev["cube"]["tiles"])
            assert thick == 1  # short hexagon: two thin tiles and one thick
    assert seen > 0


def test_click_flips_by_hand_and_inverse_restores():
    st = open_source("cell-76", ROOT)
    lab = LabSession(st, seed=1)
    start = checksum(st)
    v = next(v for v in st.slot_vert if st.flip_plan(v)[0] is FlipStatus.DONE)
    ev = lab.click(v)
    assert ev["outcome"] == "flipped" and ev["changed"]
    back = lab.click(tuple(ev["new_vertex"]))
    assert back["dE"] == -ev["dE"] and checksum(st) == start and lab.energy == 2
    stuck = next(v for v in st.slot_vert if len(st.vert_tiles[v]) != 3)
    ev = lab.click(stuck)
    assert ev["outcome"] == "no-hexagon" and "why" not in ev and ev["n_tiles"] != 3


def test_snapshot_rebuilds_the_same_state_and_statuses():
    st = open_source("cell-199", ROOT)
    lab = LabSession(st, seed=2, temperature=2.0)
    lab.trials_batch(2000)
    snap = lab.snapshot()
    again = state_from_snapshot(json.loads(json.dumps(snap)))
    assert checksum(again) == snap["checksum"] == checksum(st)
    assert again.slot_vert == st.slot_vert
    for v, status, n in snap["vertices"]:
        assert int(st.flip_plan(tuple(v))[0]) == status and len(st.vert_tiles[tuple(v)]) == n


def test_saved_run_replays_and_a_changed_record_is_caught():
    st = open_source("cell-199", ROOT)
    lab = LabSession(st, seed=9, temperature=1.0)
    lab.trials_batch(1500)
    lab.click(next(v for v in st.slot_vert if st.flip_plan(v)[0] is FlipStatus.DONE))
    lab.trials_batch(1500, temperature=0.5)
    run = json.loads(json.dumps(lab.run_record()))
    final = replay_run(run)
    assert checksum(final) == checksum(st)
    replay_run(run, check_random=False)
    k = next(i for i, ev in enumerate(run["events"]) if ev.get("outcome") == "rejected")
    run["events"][k]["draw"] = 0.0
    with pytest.raises(AssertionError):
        replay_run(run)


def test_checksum_is_fnv1a():
    assert fnv1a("") == 0x811C9DC5
    assert fnv1a("a") == 0xE40C292C


def test_teaching_sampler_matches_exact_energy_on_11_tile_cell():
    """20 tilings up to translation: 8 at E = 2, 10 at E = 4, 2 at E = 6 (model choice pilot).
    At T = 1 the exact mean energy is 2.30386 (0.209442 per tile)."""
    w = {2: 8, 4: 10, 6: 2}
    z = sum(n * math.exp(-e) for e, n in w.items())
    exact = sum(e * n * math.exp(-e) for e, n in w.items()) / z
    assert exact / 11 == pytest.approx(0.209442, abs=2e-6)
    lab = LabSession(open_source("cell-11", ROOT), seed=2024, temperature=1.0)
    lab.trials_batch(11 * 500)
    total, count = 0, 0
    for _ in range(20000):
        lab.trials_batch(11)
        total += lab.energy
        count += 1
    assert total / count == pytest.approx(exact, abs=0.04)


def test_edge_kind_on_open_edges():
    st = open_source("reference-4406", ROOT)
    kinds = {edge_kind(st, e) for e in list(st.edge_tiles)[:3000]}
    assert kinds <= {"ok", "open"} and "open" in kinds


def test_undo_and_redo_moves_replay_and_restore():
    st = open_source("cell-199", ROOT)
    lab = LabSession(st, seed=4, temperature=1.0)
    start = checksum(st)
    flippable = lambda: [v for v in st.slot_vert if st.flip_plan(v)[0] is FlipStatus.DONE]
    a = lab.click(flippable()[0])
    b = lab.click(flippable()[3])
    ub = lab.click(tuple(b["new_vertex"]), "undo")
    ua = lab.click(tuple(a["new_vertex"]), "undo")
    assert ub["outcome"] == ua["outcome"] == "undone" and checksum(st) == start
    assert ua["kind"] == "undo" and lab.energy == 2
    ra = lab.click(tuple(ua["new_vertex"]), "redo")
    assert ra["outcome"] == "redone" and ra["new_vertex"] == a["new_vertex"]
    with pytest.raises(ValueError):
        lab.click(flippable()[0], "teleport")
    run = json.loads(json.dumps(lab.run_record()))
    assert checksum(replay_run(run)) == checksum(st)
