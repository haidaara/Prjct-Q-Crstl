"""Door fix 10: a rejection-free run that is cut and restored follows the path of the uncut run."""

import json
import warnings

import pytest

from src.energy.matching_rules import MatchingRuleEnergy
from src.lattice.approximant import make_approximant
from src.lattice.shift import state_key
from src.sampler import fast
from src.sampler.fast.open import OpenSampler
from src.sampler.rejection_free import RejectionFreeSampler

ENERGY = MatchingRuleEnergy.four_level()


@pytest.mark.parametrize("clock", ["geometric", "mean"])
@pytest.mark.parametrize("cell", [(2, 1), (3, 2), (5, 3)])
def test_python_checkpoint(cell, clock):
    def sampler():
        return RejectionFreeSampler(make_approximant(*cell), ENERGY, 1.0, seed="cut", clock=clock)

    whole, part = sampler(), sampler()
    path = []
    for _ in range(6000):
        whole.step()
        path.append(whole.energy)
    for _ in range(1500):
        part.step()
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        again = RejectionFreeSampler.restore(json.loads(json.dumps(part.checkpoint())), ENERGY)
    for k in range(1500, 6000):
        again.step()
        assert again.energy == path[k], f"the paths part after {k} moves"
    assert again.time == whole.time and state_key(again.state) == state_key(whole.state)
    a, b = again.checkpoint(), whole.checkpoint()
    assert all(a[k] == b[k] for k in ("classes", "table_order", "state", "moves_by_delta", "next"))


def test_an_old_checkpoint_still_loads():
    sampler = RejectionFreeSampler(make_approximant(3, 2), ENERGY, 1.0, seed=1)
    sampler.run_moves(200)
    data = sampler.checkpoint()
    del data["table_order"]
    with pytest.warns(UserWarning, match="not on the path"):
        again = RejectionFreeSampler.restore(data, ENERGY)
    again.run_moves(50)
    again.verify()


def test_a_table_order_of_another_state_is_refused():
    a = RejectionFreeSampler(make_approximant(3, 2), ENERGY, 1.0, seed=1)
    data = a.checkpoint()
    a.run_moves(100)
    data["table_order"] = a.checkpoint()["table_order"]
    with pytest.raises(ValueError):
        RejectionFreeSampler.restore(data, ENERGY)


@pytest.mark.skipif(not fast.available(), reason="needs a C compiler")
@pytest.mark.parametrize("cell", [(1, 1), (3, 2), (5, 3)])
def test_open_snapshot(cell):
    state = make_approximant(*cell)
    zone = [k % 2 for k in range(state.n_vertices)]

    def sampler():
        s = OpenSampler(state, 0.0, seed="cut")
        s.set_zones(zone, [1.0, 2.0])
        return s

    whole, part = sampler(), sampler()
    whole.run(300)
    whole.run(500)
    part.run(300)
    again = sampler()
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        again.restore(part.snapshot())
    again.run(500)
    again.verify()
    assert (again.coord == whole.coord).all() and again.counts == whole.counts and again.energy == whole.energy


@pytest.mark.skipif(not fast.available(), reason="needs a C compiler")
def test_open_snapshots_without_or_with_wrong_lists():
    s = OpenSampler(make_approximant(3, 2), 1.0, seed=1)
    first = s.snapshot()
    s.run(50)
    snap = s.snapshot()
    old = {k: v for k, v in snap.items() if k not in ("classes", "zone")}
    with pytest.warns(UserWarning, match="not on the path"):
        s.restore(old)
    s.verify()
    with pytest.raises(ValueError):
        s.restore(dict(snap, classes=first["classes"]))
