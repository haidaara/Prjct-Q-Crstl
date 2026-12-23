"""Checks of the model choice pilot before any measurement (docs/model-choice/pilot-protocol.md).

Run: python -m pytest tests/model_choice -q
"""
import math
import random
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.model_choice.pilot import (FourLevelSampler, blocking, flip_energy_change,  # noqa: E402
                                        scramble, total_energy)
from scripts.model_choice.small_cells import enumerate_group, key_of  # noqa: E402
from src.lattice import checks  # noqa: E402
from src.lattice.approximant import make_approximant  # noqa: E402
from src.lattice.state import FlipStatus, is_thick  # noqa: E402

CELLS = {(1, 1): 11, (2, 1): 29, (3, 2): 76, (5, 3): 199}


@pytest.mark.parametrize("pq", list(CELLS))
def test_cell_counts_and_two_forced_mismatches(pq):
    state = make_approximant(*pq)
    checks.full_check(state)
    assert state.n_tiles == state.n_vertices == CELLS[pq] and len(state.edge_tiles) == 2 * CELLS[pq]
    assert set(checks.index_histogram(state)) == {1, 2, 3, 4}
    assert total_energy(state) == len(checks.single_arrow_violations(state)) == 2
    if pq == (3, 2):
        assert checks.shape_counts(state) == {"thick": 47, "thin": 29}


@pytest.mark.parametrize("pq", [(3, 2), (5, 3)])
def test_every_flip_reverses_and_energy_change_matches_recount(pq):
    state = make_approximant(*pq)
    scramble(state, 20, 7)
    faces, energy = state.face_set(), total_energy(state)
    flips = 0
    for c in list(state.slot_vert):
        status, d, c_new = flip_energy_change(state, c)
        assert state.face_set() == faces, "flip_energy_change changed the state"
        if status is not FlipStatus.DONE:
            continue
        assert state.flip(c) == (FlipStatus.DONE, c_new)
        assert total_energy(state) == energy + d
        assert state.flip(c_new) == (FlipStatus.DONE, c)
        assert state.face_set() == faces and total_energy(state) == energy
        flips += 1
    assert flips > CELLS[pq] // 4


def test_refused_flip_is_a_short_hexagon_with_centre_2_or_3():
    state = make_approximant(3, 2)
    sampler = FourLevelSampler(state, 0.0, 3)
    seen = 0
    for _ in range(40):
        sampler.sweep()
        for c in state.slot_vert:
            status, plan = state.flip_plan(c)
            if plan is None:
                continue
            thick = sum(1 for t in plan[0] if is_thick(state.tile_i[t], state.tile_j[t]))
            short_inner = thick == 1 and state.index(c) in (2, 3)
            assert (status is FlipStatus.FORBIDDEN) == short_inner
            if short_inner:
                seen += 1
                before = state.face_set()
                assert state.flip(c) == (FlipStatus.FORBIDDEN, None) and state.face_set() == before
                assert state.index(plan[2]) in (0, 5)
    assert seen > 0 and sampler.counts["FORBIDDEN"] > 0
    assert checks.outside_four_levels(state) == 0


@pytest.mark.parametrize("beta", [0.0, 1.0, 3.0])
def test_running_energy_equals_recount_along_a_run(beta):
    state = make_approximant(3, 2)
    sampler = FourLevelSampler(state, beta, 11)
    for _ in range(4000):
        if sampler.pick() == "ACCEPTED":
            assert sampler.energy == total_energy(state)
    checks.full_check(state)
    assert sampler.energy % 2 == 0 and sampler.energy >= 2


def test_same_seed_same_run():
    a = FourLevelSampler(make_approximant(3, 2), 1.0, 5).run(50)
    b = FourLevelSampler(make_approximant(3, 2), 1.0, 5).run(50)
    assert a == b


def test_eleven_tile_cell_listed_and_sampled_exactly():
    start = make_approximant(1, 1)
    energies, _ = enumerate_group(start)
    levels = {}
    for e in energies.values():
        levels[e] = levels.get(e, 0) + 1
    assert levels == {2: 8, 4: 10, 6: 2}
    z = sum(g * math.exp(-e) for e, g in levels.items())
    exact = sum(g * e * math.exp(-e) for e, g in levels.items()) / z / 11
    sampler = FourLevelSampler(start, 1.0, 1)
    sampler.run(500)
    series = [e / 11 for e in sampler.run(2 ** 14)]
    mean, err, plateau, _ = blocking(series)
    assert plateau and abs(mean - exact) < 4 * err
    assert key_of(start) in energies


def test_blocking_on_independent_and_correlated_data():
    rng = random.Random(1)
    white = [rng.gauss(0, 1) for _ in range(2 ** 14)]
    _, err, plateau, _ = blocking(white)
    assert plateau and abs(err - 1 / math.sqrt(len(white))) < 0.15 / math.sqrt(len(white))
    x, ar = 0.0, []
    for _ in range(2 ** 16):          # AR(1) with rho = 0.9: error of the mean is sqrt(19) larger
        x = 0.9 * x + rng.gauss(0, 1)
        ar.append(x)
    sigma = math.sqrt(1 / (1 - 0.81))
    _, err, plateau, _ = blocking(ar)
    expected = sigma * math.sqrt(19 / len(ar))
    assert plateau and abs(err - expected) < 0.2 * expected
