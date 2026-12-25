"""The analysis of M9 (scripts/m9/exit_test.py) on made-up runs whose answers can be worked out by hand."""
import math

import numpy as np
import pytest

from scripts.m9 import common as C
from scripts.m9 import exit_test as X
from scripts.m9 import parts as P


@pytest.fixture(autouse=True)
def fresh(monkeypatch):
    monkeypatch.setattr(X, "LINES", [])
    monkeypatch.setattr(X, "FIRST", [])
    monkeypatch.setattr(X, "RESULTS", {"verdicts": {}, "first_form": {}, "machine": {}, "store": {}})


def test_error_of_a_mean_is_the_textbook_one():
    """With one run per hot start the jackknife error of a mean is s / sqrt(n), also for a difference of pairs."""
    x, y = np.random.default_rng(1).normal(size=(2, 40))
    v, e = X.jack(np.mean, x)
    assert (v, e) == (pytest.approx(x.mean()), pytest.approx(x.std(ddof=1) / 40 ** 0.5))
    y = x + 0.1 * y
    v, e = X.jack(lambda a, b: a.mean() - b.mean(), x, y)
    assert e == pytest.approx((x - y).std(ddof=1) / 40 ** 0.5) and e < 0.05


def test_runs_of_one_hot_start_are_left_out_together():
    """Run k starts from hot start k mod 40: four equal copies of 40 runs tell no more than the 40."""
    x = np.random.default_rng(2).normal(size=40)
    assert X.jack(np.mean, np.tile(x, 4))[1] == pytest.approx(X.jack(np.mean, x)[1])
    assert X.jack(np.mean, np.repeat(x, 4))[1] < 0.8 * X.jack(np.mean, x)[1]
    assert X.jack(lambda a, b: a.mean() - b.mean(), np.tile(x, 2), x) == (pytest.approx(0), pytest.approx(0))


@pytest.mark.parametrize("v, e, ok", [(1.0, 0.01, True), (1.1, 0.01, True), (0.9, 0.033, True), (1.101, 0.03, False), (0.899, 0.03, False),
                                      (1.0, 0.034, False)])
def test_an_equality(v, e, ok):
    """Inside the band, and three errors not above it: a miss is not forgiven, ignorance is no pass."""
    X.equal("x", v, 1, 0.1000001, e, "", "what")
    assert X.LINES == [("x", ok)] and X.RESULTS["x"] == {"what": [v, e]} and X.RESULTS["verdicts"]["x"] == {"what": ok}


def test_shares():
    """Ten of forty lost through doors. The model has 2 + 2 gone at one time and 4 + 12 at the next: when 10 have gone, 3 went through doors."""
    lost, door = np.array([30.0, 10.0]), np.array([4.0, 6.0])
    assert X.share(lost, door) == 0.25 and X.share(np.zeros(2), np.zeros(2)) == 0
    walk = np.array([[[0, 0], [1, 1], [2, 6]], [[0, 0], [1, 1], [2, 6]]], float)
    assert X.model_share(np.array([6.0, 4.0]), walk) == pytest.approx(0.3)
    assert X.model_share(np.array([50.0, 50.0]), walk) == pytest.approx(4 / 16)       # the model has no more to lose


def test_half_time():
    """Excess 10 at first, 8 after 1,000 sweeps, 4 after 3,000: half is reached at three quarters of the way in the logarithm."""
    x = np.array([[10, 10, 9, 8, 4, 2, 1], [10, 10, 9, 8, 4, 2, 1]], float)
    assert X.log_half(x) == pytest.approx(3 + 0.75 * math.log10(3))
    assert X.log_half(np.full((2, 7), 5.0)) == pytest.approx(math.log10(30000))


def test_strips_behind_the_obstacle():
    """The line is 10 wide, from 5 to 30 behind the wall; the two strips beside it, 9 to 14 off, have the same area."""
    on, beside = [[11.1, 0], [35.9, 4.9], [20, -4.9]], [[20, 9.1], [20, -13.9]]
    neither = [[10.9, 0], [36.1, 0], [20, 5.1], [20, -8.9], [20, 14.1], [-20, 0]]
    assert X.seam([np.array(on + beside + neither), np.zeros((0, 2))]).tolist() == [[3, 2], [0, 0]]


def test_losses():
    run = {"cold": [{"classes": {"F": [9, 12, 5, 5], "M": [1, 50, 0, 0]}, "door": 0}, {"classes": {"F": [9, 5, 5, 5], "M": [1, 1, 0, 0]}, "door": 3}],
           "walk": [[1, 2], [2, 4]]}
    lost, door, walk = X.losses([run])
    assert (lost.tolist(), door.tolist(), walk.tolist()) == ([7], [3], [[[0, 0], [1, 2], [2, 4]]])


def held(settled, near, inside, floor=20, unpaired=22):
    """One held run, the same at every reading: mismatches in the cell, within 8 of the wall of radius 6, within 45 of the centre."""
    pts = [[10.0, 0.0]] * near + [[30.0, 20.0]] * (inside - near)
    return {"hold": [{"settled": settled, "points": pts, "classes": {"M": [1, settled - 30, 0, 2], "Z": [1, 10, 5, 5], "F": [1, 20, floor - 5, unpaired - 7]}}
                     for _ in C.HOLD]}


def test_where_counts_the_whole_cell_at_the_same_places():
    """Pore 60 in the cell, 40 near; ghost 10 and 2 at the first 40 places, 50 and 30 at the others, which no other condition has."""
    c = {n: [held(60, 40, 50) for _ in range(40)] for n in ("pore_r3", "pore_r10", "pore_fit")}
    c["pore"] = [held(60, 40, 50) for _ in range(80)]
    c["ghost"] = [held(10, 2, 8) for _ in range(40)] + [held(50, 30, 40) for _ in range(40)]
    X.where(c)
    assert X.RESULTS["6.1"]["pore_r10"][0] == pytest.approx(38 / 50)
    assert X.RESULTS["6.1"]["pore"][0] == pytest.approx((40 - 16) / (60 - 30))


def test_unpaired_numbers_are_compared_at_the_same_places():
    """The normal case has 22 unpaired at the first 40 places and 100 at the others; the variant has 23 there."""
    c = {n: [held(60, 40, 50, unpaired=23) for _ in range(40)] for n in ("pore_v0.03", "pore_v1", "pore_straight", "pore_uniform")}
    c["pore"] = [{**held(60, 40, 50, unpaired=22 if k < 40 else 100), "place": k} for k in range(80)]
    d = {"anneal_30000": [{"hot": k, "classes": {"M": [0, 0, 0, 1], "Z": [0, 0, 0, 5], "F": [0, 0, 0, 14 + j]}} for k in range(20) for j in (1, 2, 3)]}
    X.no_part(c, d)
    assert all(X.RESULTS["3.2"][n] == [pytest.approx(23 / 22), pytest.approx(0)] for n in ("pore_v0.03", "pore_v1", "pore_straight", "pore_uniform"))
    assert X.RESULTS["3.1"]["pore_v1"] == [pytest.approx(23 / 20 - 1), pytest.approx(0)]
    assert X.RESULTS["3.3"]["pore over anneal_30000"][0] == pytest.approx(22 / 22)


def test_a_stored_verdict_that_its_numbers_do_not_bear_out_stops_the_analysis():
    good = {"seed": "a", "evidence": {"recount": [5, 5]}, "checks": {"recount": True}, "orientations": 10}
    bad = {"seed": "b", "evidence": {"recount": [5, 6]}, "checks": {"recount": False}, "orientations": 10}
    X.machine({"x": [good, bad]})
    assert X.LINES == [("1.1", False), ("1.2", True)] and X.RESULTS["machine"]["recount"] == {"runs": 2, "passed": 1, "sums": [10, 11]}
    with pytest.raises(AssertionError):
        X.machine({"x": [good, {**bad, "checks": {"recount": True}}]})


def test_the_scar_per_length_of_wall():
    """Every wall forces 4 (the clean cell) + 0.6 per edge length, at beta 2 only 0.2: the mean and the ratio follow."""
    def walls(rate):
        return [{"walls": [{"classes": {"M": [4, 0], "Z": [0, 0], "F": [rate * C.perimeter(f), 3]}} for f in P.WALL_FORMS]} for _ in range(40)]
    a = {f"walls_b{b}": walls(r) for b, r in ((0, 0.6), (1, 0.4), (2, 0.2), (3, 0.1))}
    c = {n: [held(m, 0, 0) for _ in range(k)] for n, m, k in (("pore", 60, 80), ("ghost", 40, 80), ("pore_fit", 41, 40), ("pin_fit", 38, 40))}
    X.scar(a, c)
    assert X.RESULTS["2.3"]["mean"][0] == pytest.approx(0.6) and X.RESULTS["2.4"]["beta 0 over beta 2"][0] == pytest.approx(3)
    assert len(X.RESULTS["2.1"]) == 4 and len(X.RESULTS["2.2"]) == 2 and all(v[0] == pytest.approx(1) for k in ("2.1", "2.2") for v in X.RESULTS[k].values())
    assert {k: v[0] for k, v in X.RESULTS["2.5"].items()} == {"pore_fit": 1, "pin_fit": -2} and X.RESULTS["2.6"]["pore minus ghost"][0] == 20
    assert all(ok for _, ok in X.LINES)


def near(v, limit, band, e):
    return abs(v - limit) <= band and 3 * e <= band


RULES = {                       # Section 2 of docs/m9/exit-test.md, written out a second time
    "2.1": lambda v, e, _: near(v, 1, 0.25, e), "2.2": lambda v, e, _: near(v, 1, 0.25, e), "2.3": lambda v, e, _: near(v, 0.6, 0.12, e),
    "2.4": lambda v, e, _: v - 3 * e > 1.5, "2.5": lambda v, e, _: near(v, 0, 3, e), "2.6": lambda v, e, _: v - 3 * e > 0,
    "3.1": lambda v, e, _: v + 3 * e < 0.2, "3.2": lambda v, e, _: near(v, 1, 0.1, e), "3.3": lambda v, e, _: near(v, 1, 0.1, e),
    "4.1": lambda v, e, what: v + 3 * e < {"quench": 0.1, "v0.3": 0.25, "v0.03": 0.5}[what], "4.2": lambda v, e, _: v - 3 * e > 0,
    "4.3": lambda v, e, _: -0.05 <= v <= 0.15 and 3 * e <= 0.1, "5.1": lambda v, e, _: v - 3 * e > 2 / 3,
    "5.2": lambda v, e, _: v - 3 * e > 0, "5.3": lambda v, e, _: v <= 1.5 and 3 * e <= 0.5, "6.1": lambda v, e, _: v - 3 * e > 0.5,
    "6.2": lambda v, e, _: v + 3 * e < 2, "7.1": lambda v, e, _: near(v, 1, 0.2, e), "7.2": lambda v, e, _: near(v, 1, 0.1, e)}
FIRST_RULES = {                 # the lines that were changed, as commit baf1549 had them
    "2.3": lambda v, e: abs(v - 0.55) <= 0.11 + 3 * e, "3.1": lambda v, e: v <= 0.15 + 3 * e, "4.3": lambda v, e: -0.05 - 3 * e <= v <= 0.15 + 3 * e,
    "5.1": lambda v, e: 2 / 3 - 3 * e <= v <= 1.5 + 3 * e, "6.1": lambda v, e: v >= 0.6, "6.2": lambda v, e: v + 3 * e < 2,
    "7.1": lambda v, e: abs(v - 1) <= 0.2 + 3 * e}
HOW_MANY = {"1.1": 1, "1.2": 1, "2.1": 4, "2.2": 2, "2.3": 1, "2.4": 1, "2.5": 2, "2.6": 1, "3.1": 5, "3.2": 4, "3.3": 1, "4.1": 3, "4.2": 2, "4.3": 9,
            "5.1": 3, "5.2": 2, "5.3": 3, "6.1": 3, "6.2": 2, "7.1": 3, "7.2": 1}


def cold_run(lost, door, tag=0):
    f = [[9, 30, 5, 5], [9, 30 - lost, 5, 5]]
    return {"cold": [{"classes": {"M": [1, 4, 0, 0], "Z": [1, 4, 0, 0], "F": x}, "door": d} for x, d in zip(f, (0, door))], "walk": [[1, 1], [6, 24]]}


def made(ok=True):
    """A whole store: every condition with as many runs as the plan has."""
    evidence = {"evidence": {"recount": [5, 5 if ok else 6]}, "checks": {"recount": ok}}
    rate = {0: 0.6, 1: 0.4, 2: 0.2, 3: 0.1}
    a = {f"walls_b{b}": [{"walls": [{"classes": {"M": [4, 0], "Z": [0, 0], "F": [r * C.perimeter(f), 3]}} for f in P.WALL_FORMS]} for _ in range(40)]
         for b, r in rate.items()}
    b = {name: [cold_run(20, 1 if "quench" in name else 3 if "v0.3" in name else 8) for _ in specs] for name, specs in P.conditions("b").items()}
    c = {name: [{**held(60 if "ghost" not in name else 40, 25, 30), "place": k} for k, _ in enumerate(specs)] for name, specs in P.conditions("c").items()}
    d = {name: [{"hot": s["hot"], "settled": 30, "classes": {"M": [1, 0, 0, 2], "Z": [1, 0, 5, 5], "F": [1, 0, 15, 15]}} for s in specs]
         for name, specs in P.conditions("d").items()}
    for part in (a, b, c, d):
        for runs in part.values():
            runs[:] = [{**r, **evidence, "orientations": 10} for r in runs]
    return {"a": a, "b": b, "c": c, "d": d}


@pytest.fixture
def analysis(monkeypatch, tmp_path):
    monkeypatch.setattr(C, "LOGS", tmp_path)
    monkeypatch.setattr(X, "store_files", lambda data: None)
    store = made()
    monkeypatch.setattr(X, "load", store.get)
    return store


def test_every_verdict_follows_the_rule_of_the_protocol(analysis, monkeypatch, capsys):
    """The whole analysis with made-up values and errors in place of the jackknife: each line's verdict is that of the rule
    above. The values are drawn close to the limits, so that every rule is met and missed many times on either side."""
    rng, seen, first_seen = np.random.default_rng(3), {}, {}
    marks = [0, 0.1, 0.15, 0.2, 0.25, 0.4, 0.48, 0.5, 0.55, 0.6, 0.66, 2 / 3, 0.72, 0.75, 0.8, 0.9, 1, 1.1, 1.2, 1.25, 1.5, 2, 3, -0.05, -3]
    draw = lambda *_: (float(rng.choice(marks) + rng.normal(0, 0.1) * rng.choice([0.1, 1, 3])), float(10 ** rng.uniform(-3.5, 0.2)))   # noqa: E731
    monkeypatch.setattr(X, "jack", draw)
    for _ in range(400):
        X.LINES.clear(), X.FIRST.clear()
        X.RESULTS.clear()
        X.RESULTS.update({"verdicts": {}, "first_form": {}, "machine": {}, "store": {}})
        code = X.main([])
        assert {k: len(v) for k, v in X.RESULTS["verdicts"].items()} == HOW_MANY and len(X.LINES) == sum(HOW_MANY.values())
        assert code == (0 if all(ok for _, ok in X.LINES) else 1)
        for name, rule in RULES.items():
            for what, (v, e) in X.RESULTS[name].items():
                assert X.RESULTS["verdicts"][name][what] == rule(v, e, what), (name, what, v, e)
                seen.setdefault((name, what), []).append(rule(v, e, what))
        for name, rule in FIRST_RULES.items():
            for what, (v, e, ok) in X.RESULTS["first_form"][name].items():
                assert ok == rule(v, e), (name, what, v, e)
                first_seen.setdefault(name, []).append(ok)
    few = {k: (sum(x), len(x)) for k, x in {**seen, **first_seen}.items() if not 5 < sum(x) < len(x) - 5}
    assert not few
    capsys.readouterr()


def test_the_whole_analysis_on_a_store_that_is_known(analysis, capsys, tmp_path):
    """All runs of a condition alike, so every error is 0 and every value can be read off the made-up runs."""
    c = analysis["c"]
    settled = {"pore": (100, 90, 80, 70, 60, 50, 40), "pin": (100, 90, 80, 60, 50, 40, 35), "pore_c3": (100, 80, 60, 30, 20, 15, 10), "pore_c5": (100, 99, 98, 90, 80, 60, 30)}
    for name, row in settled.items():
        for r in c[name]:
            r["hold"] = [{**h, "classes": {"M": [1, 0, 0, 2], "Z": [1, 5, 5, 5], "F": [1, 15 + n, 15, 15]}} for h, n in zip(r["hold"], row, strict=True)]
    for name, last in (("pore_straight", 44), ("pore_uniform", 80), ("pore_heatbath", 20)):
        for r in c[name]:
            r["hold"][-1] = {**r["hold"][-1], "classes": {"M": [1, 0, 0, 3], "Z": [1, 5, 5, 5], "F": [1, last - 5, 15, 15]}}
    for r in c["ghost"]:
        r["hold"][0]["points"], r["hold"][3]["points"] = [[20, 0]] * 3 + [[20, 10]] * 2, [[20, 0]] * 1 + [[20, -10]] * 4
    assert X.main([]) == 1
    out = capsys.readouterr().out
    got = {k: {w: x[0] for w, x in v.items()} for k, v in X.RESULTS.items() if k in RULES}
    assert got["5.1"] == got["5.3"] == {"1000": pytest.approx(70 / 60), "3000": pytest.approx(60 / 50), "10000": pytest.approx(50 / 40)}
    half = {"pore": 4, "pore_c3": 2 + (10 / 30) * math.log10(3) + math.log10(3), "pore_c5": 4 + (10 / 30) * math.log10(3)}
    half["pore_c3"] = math.log10(300) + (10 / 30) * math.log10(1000 / 300)
    assert got["5.2"] == {"pore over pore_c3, log10": pytest.approx(half["pore"] - half["pore_c3"]), "pore_c5 over pore, log10": pytest.approx(half["pore_c5"] - half["pore"])}
    assert got["7.1"] == {"pore_straight": pytest.approx(44 / 60), "pore_uniform": pytest.approx(80 / 60), "pore_heatbath": pytest.approx(20 / 60)}
    assert got["7.2"] == {"pore_heatbath": pytest.approx(23 / 22)}
    assert got["4.1"] == {"quench": pytest.approx(1 / 20), "v0.3": pytest.approx(3 / 20), "v0.03": pytest.approx(8 / 20)}
    assert got["4.2"] == {"v0.3 minus quench": pytest.approx(2 / 20), "v0.03 minus v0.3": pytest.approx(5 / 20)}
    model = (1 + 5 * 18 / 28) / 20                      # 2 gone at the first time, 30 at the second: 20 are 18 / 28 of the way
    assert got["4.3"] == {k: pytest.approx(model - s) for k, s in (
        ("quench", 0.05), ("v0.3", 0.15), ("v0.03", 0.4), ("doors_r6_quench", 0.05), ("doors_r10_quench", 0.05), ("doors_r6_v0.3", 0.15),
        ("doors_r10_v0.3", 0.15), ("doors_r6_v0.03", 0.4), ("doors_r10_v0.03", 0.4))}
    assert got["6.2"] == {"0": pytest.approx(3 / 2), "1000": pytest.approx(1 / 4)}
    assert all(e == pytest.approx(0, abs=1e-9) for k in RULES for _, e in X.RESULTS[k].values())
    assert f"{sum(ok for _, ok in X.LINES)} of {len(X.LINES)} lines pass" in out
    assert (tmp_path / "results.json").exists()


def test_one_layout_without_all_ten_orientations_or_one_failed_check_fails_its_line(analysis, capsys):
    analysis["c"]["pin"][17]["orientations"] = 9
    analysis["b"]["doors_r6_quench"][3].update(evidence={"recount": [5, 6]}, checks={"recount": False})
    assert X.main([]) == 1
    assert X.RESULTS["verdicts"]["1.1"] == {"recount": False} and X.RESULTS["verdicts"]["1.2"] == {"orientations": False}
    capsys.readouterr()
