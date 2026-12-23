"""Door fix 11: the counts of the minimax window are functions of the state."""

import random

from src.lattice.approximant import make_approximant
from src.lattice.state import TilingState
from src.measures.perp import window_report


def _turned(face):
    """The face after a turn of the picture by 72 degrees: family a becomes a + 1."""
    base, i, j = face
    base = base[-1:] + base[:-1]
    i, j = (i + 1) % 5, (j + 1) % 5
    return base, min(i, j), max(i, j)


def test_order_shift_and_turn_do_not_change_the_count():
    rng = random.Random(5)
    for trial in range(60):
        state = make_approximant(3, 2)
        for _ in range(400):
            state.flip(rng.choice(state.slot_vert))
        faces = [state.face(t) for t in range(len(state.tile_base))]
        report = window_report(state)
        rng.shuffle(faces)
        w = (1, 0, -2, 1, 0)
        others = {"order": TilingState(faces, periods=state.periods, four_level=True),
                  "shift": TilingState([(tuple(a + b for a, b in zip(base, w)), i, j) for base, i, j in faces],
                                       periods=state.periods, four_level=True),
                  "turn": TilingState([_turned(f) for f in faces],
                                      periods=tuple(p[-1:] + p[:-1] for p in state.periods), four_level=True)}
        for name, other in others.items():
            r = window_report(other)
            assert abs(r["excess"] - report["excess"]) < 1e-9
            assert (r["outside"], r["on_edge"]) == (report["outside"], report["on_edge"]), (trial, name)
