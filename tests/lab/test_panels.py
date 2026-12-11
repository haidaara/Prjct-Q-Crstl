"""Tests of the L2 panel data (src/lab/panels.py): arrows, perpendicular space, diffraction."""

import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.lab.panels import (POLY_EDGES, _corner_points, all_arrows, diffraction_panel,  # noqa: E402
                            perp_panel, tile_arrows)
from src.lab.session import LabSession, edge_kind, open_source  # noqa: E402
from src.lattice.state import is_thick  # noqa: E402
from src.measures.perp import perp_width, window_report  # noqa: E402
from src.measures.summary import measure_all  # noqa: E402

SOURCES = ["cell-11", "cell-199", "reference-4406"]


def angle_at(pts, p):
    a, b, c = pts[(p - 1) % 4], pts[p], pts[(p + 1) % 4]
    u, v = (a[0] - b[0], a[1] - b[1]), (c[0] - b[0], c[1] - b[1])
    return math.degrees(math.acos((u[0] * v[0] + u[1] * v[1]) / math.hypot(*u) / math.hypot(*v)))


def edge_arrows(state):
    """{edge key: [(serial, code), ...]} with each code turned into the head's end point
    (as a vertex label) so that two tiles can be compared."""
    out = {}
    for s, codes in enumerate(all_arrows(state)):
        if codes is None:
            continue
        corners = state.tile_corners[s]
        fam = {"i": state.tile_i[s], "j": state.tile_j[s]}
        for k, (corner, f, _, _) in enumerate(POLY_EDGES):
            edge = (corners[corner], fam[f])
            out.setdefault(edge, []).append((s, abs(codes[k]), codes[k] > 0))
    return out


def disorder(name, flips=60, seed=5):
    lab = LabSession(open_source(name, ROOT), name, seed=seed, temperature=3.0)
    lab.trials_batch(40 * lab.state.n_vertices, until_flips=flips)
    return lab


@pytest.mark.parametrize("name", SOURCES)
def test_arrows_as_in_the_1990_figures(name):
    """Double arrows meet at the apex (72 degrees thick, 144 thin); single arrows point to
    the end of their edge where the tile is obtuse: away from the opposite corner in a thick
    tile, into it in a thin one (References, brain map note 14)."""
    st = disorder(name).state
    for s, codes in enumerate(all_arrows(st)):
        pts = _corner_points(st, s)
        thick = is_thick(st.tile_i[s], st.tile_j[s])
        heads = {}
        for k, code in enumerate(codes):
            _, _, lo, hi = POLY_EDGES[k]
            head, tail = (hi, lo) if code > 0 else (lo, hi)
            heads.setdefault(abs(code), []).append((head, tail))
            if abs(code) == 2:
                assert angle_at(pts, head) > 90 > angle_at(pts, tail)
        assert len(heads[1]) == len(heads[2]) == 2
        apex = {h for h, _ in heads[1]}
        assert len(apex) == 1                                   # both double arrows meet
        assert round(angle_at(pts, apex.pop())) == (72 if thick else 144)
        tails, heads2 = {t for _, t in heads[2]}, {h for h, _ in heads[2]}
        if thick:
            assert len(tails) == 1                              # both leave corner O
        else:
            assert len(heads2) == 1                             # both point into corner O


@pytest.mark.parametrize("name", ["cell-29", "cell-199", "reference-4406"])
def test_drawn_arrows_disagree_exactly_on_red_edges(name):
    lab = disorder(name)
    st = lab.state
    assert lab.energy > (2 if st.periods is not None else 0)
    for edge, pair in edge_arrows(st).items():
        kind = edge_kind(st, edge)
        if len(pair) < 2:
            assert kind == "open"
            continue
        (_, k0, h0), (_, k1, h1) = pair
        assert k0 == k1                                         # no mixed edge in the four-level model
        assert (h0 != h1) == (kind == "single") == (edge in lab.mismatches)


def test_lowest_states_show_no_disagreement_but_two_on_a_cell():
    for name, expected in (("reference-4406", 0), ("cell-199", 2), ("cell-1364", 2)):
        st = open_source(name, ROOT)
        reversed_pairs = sum(1 for pair in edge_arrows(st).values()
                             if len(pair) == 2 and pair[0][2] != pair[1][2])
        assert reversed_pairs == expected


@pytest.mark.parametrize("name", SOURCES + ["cell-1364"])
def test_perfect_tiling_every_point_inside_its_window(name):
    p = perp_panel(open_source(name, ROOT))
    assert p["outside"] == 0 and p["excess"] < 0
    assert all(pt[4] < 0 for pt in p["points"])
    assert {pt[1] for pt in p["points"]} == {1, 2, 3, 4}


@pytest.mark.parametrize("name", ["cell-199", "reference-4406"])
def test_panel_numbers_are_the_m2_numbers(name):
    st = disorder(name, flips=120).state
    p = perp_panel(st)
    rep = window_report(st, "minimax")
    assert p["outside"] == rep["outside"] > 0
    assert p["excess"] == rep["excess"]
    assert p["W2"] == perp_width(st)["W2"]
    for label, index, x, y, e, _run in p["points"]:
        assert index == st.index(tuple(label))
        assert e == pytest.approx(rep["excess_by_vertex"][tuple(label)], abs=1e-9)
    m = measure_all(st, clusters=False)
    assert p["W2"] == m["W2"] and p["excess"] == m["window_excess"]
    assert p["fraction"] == m["window_outside_minimax"]
    d = diffraction_panel(st)
    for peak in d["tracked"]:
        assert peak["height"] == m[peak["name"]]


def test_points_are_unchanged_by_a_shift_of_the_whole_cell():
    """Window coordinates are relative to the minimax placement: a translation of the whole
    tiling (which flips can make on a cell) moves no point of the panel."""
    from src.lattice.approximant import fibonacci_cell, make_approximant
    from src.lattice.state import TilingState

    st = make_approximant(*fibonacci_cell(4))
    shift = (1, 0, 0, -1, 0)
    faces = [(tuple(b + d for b, d in zip(st.tile_base[s], shift)), st.tile_i[s], st.tile_j[s])
             for s in range(len(st.tile_base))]
    moved = TilingState(faces, periods=st.periods, index_offset=st.index_offset)
    a, b = perp_panel(st), perp_panel(moved)
    pa = sorted((round(x, 5), round(y, 5), i) for _, i, x, y, *_ in a["points"])
    pb = sorted((round(x, 5), round(y, 5), i) for _, i, x, y, *_ in b["points"])
    assert pa == pb


def test_diffraction_of_heated_cell_loses_bragg_weight():
    st = open_source("cell-199", ROOT)
    cold = diffraction_panel(st)
    hot = diffraction_panel(disorder("cell-199", flips=400).state)
    top = lambda d: sum(sorted((s[2] for s in d["spots"]), reverse=True)[:10])  # noqa: E731
    assert top(hot) < top(cold)
    assert cold["computed"] == hot["computed"] > 1000


def test_run_with_panel_keyframes_replays_and_checks_its_panels():
    import json

    from src.lab.session import replay_run

    lab = LabSession(open_source("cell-29", ROOT), "cell-29", seed=8, temperature=2.0)
    lab.click(next(v for v in lab.state.slot_vert if lab.state.flip_plan(v)[0] == 0))
    lab.trials_batch(600)
    run = json.loads(json.dumps(lab.run_record(keyframes=6)))
    assert run["format"] == "qlab-run/3"
    numbers = [p["n"] for p in run["panels"]]
    assert numbers[0] == -1 and numbers[-1] == run["events"][-1]["n"] and len(numbers) <= 6
    last = run["panels"][-1]
    now = lab.panel()
    assert last["perp"]["W2"] == now["perp"]["W2"] and last["perp"]["points"] == now["perp"]["points"]
    replay_run(run)                                  # recomputes events, arrows and panels
    run["panels"][1]["perp"]["W2"] += 1e-3
    with pytest.raises(AssertionError):
        replay_run(run)


def test_snapshot_and_events_carry_the_arrows_of_the_engine():
    lab = LabSession(open_source("cell-199", ROOT), "cell-199", seed=4, temperature=1.5)
    snap = lab.snapshot()
    assert snap["arrows"] == all_arrows(lab.state)
    for _ in range(800):
        ev = lab.trial()
        if ev["changed"]:
            for s, codes in ev["arrows"]:
                assert codes == tile_arrows(lab.state, s)
    assert lab.snapshot()["arrows"] == all_arrows(lab.state)


@pytest.mark.parametrize("name", ["cell-29", "cell-199", "reference-4406"])
def test_drawn_heads_agree_with_m2_arrow_on_edge(name):
    """The geometric obtuse end the lab draws equals M2's own arrow_on_edge on every edge of
    every tile (single arrows to the obtuse end since the M2 corrections of 10 December)."""
    from src.measures.violations import arrow_on_edge, tile_bit

    st = disorder(name).state
    for s, codes in enumerate(all_arrows(st)):
        bit = tile_bit(st, s)
        corners, fam = st.tile_corners[s], {"i": st.tile_i[s], "j": st.tile_j[s]}
        for k, (corner, f, _, _) in enumerate(POLY_EDGES):
            kind, head = arrow_on_edge(st, s, (corners[corner], fam[f]), bit)
            assert codes[k] == (1 if kind == "D" else 2) * (1 if head == "high" else -1)
