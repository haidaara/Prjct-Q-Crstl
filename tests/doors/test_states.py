"""Door fixes 1, 2, 3 and 9: no overlapping, empty or damaged tiling gets in."""

import copy
import json

import numpy as np
import pytest

from src.lattice.approximant import approximant_faces, make_approximant, period_vectors
from src.lattice.checks import full_check
from src.lattice.json_io import from_native, to_native
from src.energy.matching_rules import MatchingRuleEnergy
from src.sampler.metropolis import MetropolisSampler
from src.sampler.rejection_free import RejectionFreeSampler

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
