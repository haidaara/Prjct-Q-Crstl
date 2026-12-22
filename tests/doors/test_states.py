"""Door fixes 1, 2, 3 and 9: no overlapping, empty or damaged tiling gets in."""

import copy
import json
from pathlib import Path

import numpy as np
import pytest

import scripts.m5.common as m5
from src.energy.matching_rules import MatchingRuleEnergy
from src.lattice import approximant, obstacles
from src.lattice.approximant import approximant_faces, make_approximant, period_vectors
from src.lattice.checks import full_check
from src.lattice.json_io import from_native, to_native
from src.lattice.shift import state_key
from src.lattice.state import TilingState
from src.sampler import fast
from src.sampler.fast.open import OpenSampler
from src.sampler.metropolis import MetropolisSampler
from src.sampler.rejection_free import RejectionFreeSampler
from src.sampler.variants import FlippablePickSampler

ENERGY = MatchingRuleEnergy.four_level()


# ---- 1. the generator
@pytest.mark.parametrize("p, q", [(1, 2), (2, 3), (0, 1), (3, 5), (3, -1), (-2, 1), (0, 0)])
def test_the_generator_refuses_cells_that_are_no_tiling(p, q):
    with pytest.raises(ValueError):
        make_approximant(p, q)
    with pytest.raises(ValueError):
        approximant_faces(*period_vectors(p, q))


def test_the_generator_keeps_every_good_cell():
    for p in range(1, 7):
        for q in range(p + 1):
            full_check(make_approximant(p, q))
    assert make_approximant(np.int64(2), np.int64(1)).faces == make_approximant(2, 1).faces


@pytest.mark.parametrize("p, q", [(2.0, 1), (2, 1.0), ("2", 1), (True, 1), (2.5, 1)])
def test_the_generator_refuses_numbers_that_are_not_integers(p, q):
    with pytest.raises(TypeError):
        make_approximant(p, q)


# ---- 3. saved states and checkpoints
def _saved():
    return json.loads(json.dumps(to_native(make_approximant(3, 2))))


def test_a_state_outside_its_index_rule_is_refused():
    data = _saved()
    from_native(data)
    for shift in (-1, 1, 5):
        with pytest.raises(ValueError, match="outside"):
            from_native(dict(data, index_offset=data["index_offset"] + shift))


def test_a_missing_field_of_a_state_is_named():
    data = _saved()
    for key in ("tiles", "periods", "index_offset", "rule", "present", "pinned", "arrows", "vertex_order"):
        with pytest.raises(ValueError, match=key):
            from_native({k: v for k, v in data.items() if k != key})
    with pytest.raises(ValueError, match="range"):
        from_native(dict(data, rule={"name": "index_range"}))


@pytest.mark.parametrize("commit", ["ef0800f", "0a3d63d"])
def test_a_state_file_written_in_m1_still_loads(commit):
    """29-tile cell after six flips, saved by to_native of M1's head and of its
    first commit (which stored ``index_range`` where later files have ``rule``)."""
    data = json.loads((Path(__file__).parent / f"state_file_{commit}.json").read_text())
    state, _ = from_native(data)
    full_check(state)
    assert state.index_range == (1, 4) and state.flip_count == data["flip_count"] == 6
    assert [list(b) + [i, j] for b, i, j in state.signature()["faces"]] == data["tiles"]
    del data["flip_count"]                       # never asked for: older readers took 0
    assert from_native(data)[0].flip_count == 0


@pytest.mark.parametrize("cls", [MetropolisSampler, RejectionFreeSampler])
def test_a_missing_field_of_a_checkpoint_is_named(cls):
    sampler = cls(make_approximant(2, 1), ENERGY, 1.0)
    sampler.run(5)
    data = json.loads(json.dumps(sampler.checkpoint()))
    cls.restore(copy.deepcopy(data), ENERGY)
    places = [()] + [("streams",)] + [("streams", k) for k in data["streams"]] + ([("counts",)] if "counts" in data else [])
    for place in places:
        node = data
        for k in place:
            node = node[k]
        for key in set(node) - {"table_order"}:      # without that one it is an old checkpoint (test_restore.py)
            damaged = copy.deepcopy(data)
            target = damaged
            for k in place:
                target = target[k]
            del target[key]
            with pytest.raises(ValueError):
                cls.restore(damaged, ENERGY)


# ---- 2. the samplers' doors
def _python(cls):
    return lambda state: cls(state, ENERGY, 1.0)


SAMPLERS = {"metropolis": _python(MetropolisSampler), "rejection_free": _python(RejectionFreeSampler),
            "flippable_pick": _python(FlippablePickSampler), "fast": lambda s: fast.FastSampler(s, 1.0),
            "open": lambda s: OpenSampler(s, 1.0)}
CORNER = [((0, 0, 0, 0, 0), 0, 1), ((-1, 0, 0, -1, 0), 0, 3)]        # overlap at one corner, no common edge


def _generator_before_the_fix(p, q, monkeypatch):
    """What the generator returned for P < Q: tiles on top of each other, every edge shared."""
    with monkeypatch.context() as m:
        m.setattr(approximant, "check_edge_to_edge", lambda state: None, raising=False)
        return make_approximant(p, q)


def _displaced_tile():
    good = make_approximant(2, 1)
    faces = [good.face(t) for t in range(len(good.tile_base))]
    faces[3] = (tuple(x + d for x, d in zip(faces[3][0], (1, 0, 0, 0, -1))), *faces[3][1:])
    return TilingState(faces, periods=good.periods, index_offset=0, four_level=True)


@pytest.mark.parametrize("name", list(SAMPLERS))
def test_no_sampler_takes_a_bad_state(name, monkeypatch):
    if name in ("fast", "open") and not fast.available():
        pytest.skip("needs a C compiler")
    periods = make_approximant(2, 1).periods
    bad = {"P < Q": _generator_before_the_fix(1, 2, monkeypatch), "a tile out of place": _displaced_tile(),
           "empty cell": TilingState([], periods=periods, four_level=True)}
    if name != "fast":
        bad["empty patch"] = TilingState([], four_level=True)
        bad["overlap at a corner"] = TilingState(CORNER, index_offset=3, four_level=True)
    for what, state in bad.items():
        with pytest.raises(ValueError):
            SAMPLERS[name](state)
            pytest.fail(f"{name} took: {what}")
    SAMPLERS[name](make_approximant(2, 1))


# ---- 9. pores and zones of the open sampler, names of stored chains
@pytest.mark.skipif(not fast.available(), reason="needs a C compiler")
def test_the_open_sampler_hands_out_a_whole_state_with_its_pore():
    state = make_approximant(5, 3)
    for tiles in obstacles.obstacle_tiles(state, [("disc", 0.4, 0.5, 2.5)]):
        for t in tiles:
            state.remove_tile(t)
    absent = {state.face(t) for t in range(len(state.tile_base)) if not state.tile_present[t]}
    assert len(absent) > 5
    sampler = OpenSampler(state, 1.0, seed=3)
    assert state_key(sampler.to_state()) == state_key(state)
    sampler.run(20)
    out = sampler.to_state()
    full_check(out)
    assert {out.face(t) for t in range(len(out.tile_base)) if not out.tile_present[t]} == absent
    assert out.n_tiles == sampler.n_tiles and ENERGY.total(out) == sampler.energy
    assert OpenSampler(out, 1.0).energy == sampler.energy


@pytest.mark.skipif(not fast.available(), reason="needs a C compiler")
def test_the_open_sampler_starts_with_two_zones():
    state = make_approximant(3, 2)
    zone = [k % 2 for k in range(state.n_vertices)]
    assert OpenSampler(state, 1.5, zone=zone).betas == [1.5, 1.5]
    assert OpenSampler(state, [3.0, 0.0], zone=zone).betas == [3.0, 0.0]
    with pytest.raises(ValueError):
        OpenSampler(state, [3.0], zone=zone)


@pytest.mark.skipif(not fast.available(), reason="needs a C compiler")
def test_the_chain_store_takes_a_text_seed_with_a_slash(tmp_path, monkeypatch):
    monkeypatch.setattr(m5, "STORE", tmp_path)
    job = dict(tiles=11, beta=1.0, samples=20, every=1, discard=5, phason=False)
    a, b = m5.run_chain(seed="a/b", **job), m5.run_chain(seed="a-b", **job)
    assert len(list(tmp_path.iterdir())) == 2 and list(a["E"]) != list(b["E"])
    assert list(m5.run_chain(seed="a/b", **job)["E"]) == list(a["E"])
    old = {"tiles": 29, "beta": 0.5, "seed": 3}
    assert m5.chain_name(old).startswith("N29_b0.5_s3_")
