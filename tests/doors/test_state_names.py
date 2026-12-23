"""Door fix 13: a pinned or a missing tile fixes the frame, so shifted copies are different states."""
from collections import Counter

import pytest

from scripts.m7.exact_small import lowest_groups, systems
from src.energy.matching_rules import MatchingRuleEnergy
from src.lattice.approximant import make_approximant
from src.lattice.shift import shift_class_key, state_key
from src.sampler import exact

ENERGY = MatchingRuleEnergy.four_level()
SYSTEMS = dict(systems())


def absolute(state):
    return tuple(sorted(state.faces))


def test_the_pinned_cell_keeps_shifted_copies_apart():
    listing = exact.list_states(SYSTEMS["pin: the same 3 tiles pinned"].copy(), ENERGY)
    assert len(listing) == 6624
    assert lowest_groups(listing) == (2, [16, 8, 8])


@pytest.mark.parametrize("cell, states", [((1, 1), 20), ((2, 1), 13888)])
def test_clean_cells_are_still_named_by_their_shift_class(cell, states):
    start = make_approximant(*cell)
    assert state_key(start) == shift_class_key(start)
    assert len(exact.list_states(start, ENERGY)) == states


@pytest.mark.parametrize("name", [n for n in SYSTEMS if n.startswith("pore")])
def test_a_pore_cell_has_the_same_listing_by_either_name(name, monkeypatch):
    new = exact.list_states(SYSTEMS[name].copy(), ENERGY)
    monkeypatch.setattr(exact, "state_key", shift_class_key)
    old = exact.list_states(SYSTEMS[name].copy(), ENERGY)
    assert len(new) == len(old) and new.energies == old.energies
    assert [Counter(m) for m in new.moves] == [Counter(m) for m in old.moves]


def test_the_name_of_an_obstacle_state_is_its_faces():
    for name in list(SYSTEMS)[1:]:
        assert state_key(SYSTEMS[name]) == absolute(SYSTEMS[name])
