"""Door fixes 1, 2, 3 and 9: no overlapping, empty or damaged tiling gets in."""

import copy
import json

import numpy as np
import pytest

from src.energy.matching_rules import MatchingRuleEnergy
from src.lattice import approximant
from src.lattice.approximant import approximant_faces, make_approximant, period_vectors
from src.lattice.checks import full_check
from src.lattice.json_io import from_native, to_native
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
    for key in ("tiles", "periods", "index_offset", "rule", "present", "pinned", "arrows", "vertex_order", "flip_count"):
        with pytest.raises(ValueError, match=key):
            from_native({k: v for k, v in data.items() if k != key})
    with pytest.raises(ValueError, match="range"):
        from_native(dict(data, rule={"name": "index_range"}))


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
        for key in node:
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
