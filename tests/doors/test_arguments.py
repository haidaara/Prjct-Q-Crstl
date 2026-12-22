"""Door fixes 4 and 5: a wrong argument is refused, never reinterpreted."""

import numpy as np
import pytest

from src.sampler import fast
from src.sampler.streams import Stream

GOOD_SEEDS = {"m6/part/1": "text", 7: "int", ("m5-exit-1", 29, 0.5, 1): "tuple with a float"}
BAD_SEEDS = [True, 1.0, np.int64(1), np.float64(1.0), np.str_("a"), None, [1, 2], ("a", np.float64(0.5)),
             ("a", np.int64(3)), ("a", True)]

PICK = [2228703354566972515, 4335198228899140988, 7996076378069551262]
FIRST = [0.5207866078686085, 0.2368824499594031, 0.6733307715782529]


@pytest.mark.parametrize("seed", BAD_SEEDS, ids=repr)
def test_seeds_with_an_unsteady_repr_are_refused(seed):
    with pytest.raises(TypeError):
        fast.stream_seed(seed, "pick")
    with pytest.raises(TypeError):
        Stream(seed, "pick")


def test_the_hash_of_allowed_seeds_has_not_moved():
    """Values of the code before the fix: every stored run keeps its stream."""
    before = {("m6/part/1", "pick"): PICK[0], (7, "pick"): PICK[1], (("m5-exit-1", 29, 0.5, 1), "pick"): PICK[2]}
    for (seed, name), value in before.items():
        assert fast.stream_seed(seed, name) == value
    assert [Stream(seed, "pick").uniform() for seed in GOOD_SEEDS] == FIRST
