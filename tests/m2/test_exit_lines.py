"""The judged lines of scripts/m2/exit_test.py fail when the tiling or the record is wrong."""
import copy
import json

from scripts.m2 import exit_test as X
from src.lattice.approximant import make_approximant
from src.lattice.json_io import load_legacy
from src.measures import summary


def failed(lines):
    return [name.split()[0] for name, passed, _ in lines if not passed]


def run(part, capsys):
    X.VERDICTS.clear()
    part()
    capsys.readouterr()
    return [name.split()[0] for name, passed in X.VERDICTS if not passed]


def test_perfect_reference_passes_and_one_flip_is_seen(capsys, monkeypatch):
    assert run(X.part_1, capsys) == []

    def flipped(path):
        state = load_legacy(path)
        state.flip(state.flippable_vertices()[1000])
        return state
    monkeypatch.setattr(X, "load_legacy", flipped)
    assert "1.1" in run(X.part_1, capsys)

    def hot(path):
        state = load_legacy(path)
        X.scramble(state, 20, 1)
        return state
    monkeypatch.setattr(X, "load_legacy", hot)
    bad = run(X.part_1, capsys)
    assert {"1.1", "1.6", "1.7", "1.9", "1.10", "1.12"} <= set(bad)


def test_scrambled_lines_fail_when_nothing_was_scrambled():
    state = make_approximant(8, 5)
    ideal = summary.measure_all(state)
    X.scramble(state, 100, 3)
    hot = summary.measure_all(state)
    assert failed(X.judge_scrambled("3", "cell", ideal, hot)) == []
    assert failed(X.judge_scrambled("3", "cell", ideal, ideal)) == ["3a", "3b", "3c", "3d", "3e", "3f", "3g"]
    assert failed(X.judge_scrambled("3", "cell", ideal, hot, rule_on=False)) == ["3h"]


def test_cell_lines_see_a_wrong_cell():
    cell = {"violations": 2, "stored": 0, "minimax": 0, "excess": -0.01, "c_ratio": 0.9, "peaks": [(0.57, 0.575)]}
    cells = {11: {**cell, "c_ratio": 0.0}, 76: cell, 199: cell}
    spread = {"violations_single": [2, 2], "window_outside_minimax": [0, 0], "window_excess": [-0.05, -0.01]}
    assert failed(X.judge_cells(cells, spread)) == []
    for key, value, line in (("violations", 4, "2.1"), ("stored", 1, "2.2"), ("excess", 0.0, "2.2"), ("c_ratio", 1.1, "2.4"),
                             ("peaks", [(0.57, 0.59)], "2.3")):
        assert failed(X.judge_cells({**cells, 199: {**cell, key: value}}, spread)) == [line]
    assert failed(X.judge_cells(cells, {**spread, "violations_single": [2, 4]})) == ["2.5"]


def test_listing_lines_see_a_wrong_listing():
    counts = {2: 32, 4: 356, 6: 1478}
    inside = {2: 24, 4: 0, 6: 0}
    means = {"W2": {2: 0.81, 4: 0.85, 6: 0.90}, "excess": {2: -0.1, 4: 0.0, 6: 0.1}, "foreign": {2: 0.1, 4: 0.2, 6: 0.3},
             "peak": {2: 0.58, 4: 0.57, 6: 0.55}, "c": {2: 3.0, 4: 0.0, 6: 0.0}}
    assert failed(X.judge_listing(counts, inside, means, dict(counts))) == []
    assert failed(X.judge_listing(counts, inside, means, {**counts, 4: 355})) == ["4.1"]
    assert failed(X.judge_listing(counts, {**inside, 4: 1}, means, counts)) == ["4.2"]
    for name in means:
        turned = copy.deepcopy(means)
        turned[name][6] = turned[name][2]
        assert failed(X.judge_listing(counts, inside, turned, counts)) == ["4.3"]


def test_stored_runs_one_line_fails_and_stays_failed(capsys):
    """K from the vertex sum on 76 tiles, 0.695, is outside 0.740 +- 0.032. The record of 10 December
    said that both routes land inside; the line is reported as failed and must not turn silently."""
    X.VERDICTS.clear()
    assert X.main(["5"]) == 1
    assert "[FAIL] 5.2 76 tiles" in capsys.readouterr().out
    assert [name for name, passed in X.VERDICTS if not passed] == \
        ["5.2 76 tiles: K from the two longest waves (vertex sum) is inside the published error bar"]
    widths = json.loads((X.LOGS / "infinite_temperature_width.json").read_text())
    spectrum = json.loads((X.LOGS / "spectrum_methods_1364.json").read_text())
    widths["K_from_slope"] = 0.80
    for chain in widths["chains"]:
        if chain["N"] == 521:
            chain["W2_second_half"] += 0.1
    spectrum["rows"][2]["K"]["surface_0.0"][0] = 0.70
    assert failed(X.judge_infinite_temperature(widths, spectrum)) == ["5.1", "5.2", "5.3", "5.4"]
