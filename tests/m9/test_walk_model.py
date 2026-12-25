"""The walk model of M9 against small cases that can be solved by hand or by a linear system."""
from collections import namedtuple

import numpy as np
import pytest

from scripts.m9 import walk_model as W
from src.sampler import fast

needs_compiler = pytest.mark.skipif(not fast.available(), reason="needs a C compiler")

Piece = namedtuple("Piece", "sides free entry exit")
LATE = 1e6


def end_of(piece, copies=20000):
    return W.walk(piece, [LATE], "test", copies=copies)[0]


def exact(m, sides, door):
    """(mean gone through doors, mean gone in pairs) at the end, from the linear equations of the jump chain."""
    start = (tuple(sides), tuple(door))
    index, moves, todo = {start: 0}, [], [start]
    while todo:
        s, d = todo.pop(0)
        out = []
        for i in range(m):
            if not s[i]:
                continue
            for j in (i - 1, i + 1):
                t, e, gain = list(s), list(d), (0, 0)
                if j < 0 or j >= m:
                    k = 0 if j < 0 else 1
                    if d[k] != s[i]:
                        continue
                    t[i], e[k], gain = 0, -d[k], (1, 0)
                elif not s[j]:
                    t[j], t[i] = s[i], 0
                elif s[j] != s[i]:
                    t[j] = t[i] = 0
                    gain = (0, 2)
                else:
                    continue
                new = (tuple(t), tuple(e))
                if new not in index:
                    index[new] = len(index)
                    todo.append(new)
                out.append((index[new], gain))
        moves.append(out)
    # states from which nothing more can be lost: no gain reachable
    n = len(moves)
    alive = np.array([any(sum(g) for _, g in o) for o in moves])
    for _ in range(n):
        alive |= np.array([any(alive[k] for k, _ in o) for o in moves])
    a, b = np.eye(n), np.zeros((n, 2))
    for i, o in enumerate(moves):
        if alive[i]:
            for k, g in o:
                a[i, k] -= 1 / len(o)
                b[i] += np.array(g) / len(o)
    return np.linalg.solve(a, b)[0]


@needs_compiler
@pytest.mark.parametrize("sides, free, entry, exit_", [
    ((0, 1, 0, 0), (True, False), 1, 0),               # a door that takes it
    ((0, 1, 0, 0), (True, False), -1, 0),              # a door that refuses it
    ((0, 1, 0, 0), (False, False), 1, 1),              # no door
    ((0, 1, 0, -1, 0), (False, False), 1, 1),          # a pair
    ((0, 1, 0, -1, 0), (True, False), 1, 0),           # a pair beside a door
    ((1, 0, -1, 0, 1, 0), (True, True), 1, 1),         # three walkers, two doors
    ((0, 1, 1, 0, -1), (False, True), 0, 1),
])
def test_what_leaves_and_how(sides, free, entry, exit_):
    piece = Piece(sides, free, entry, exit_)
    want = exact(len(sides), sides, W.door_signs(piece))
    got = end_of(piece)
    assert got == pytest.approx(want, abs=5 * 2 / 20000 ** 0.5)
    assert W.walk(piece, [LATE], "test", copies=5).sum() <= sum(map(abs, sides))


@needs_compiler
def test_clock():
    """One walker on one site beside its door leaves at rate 1; refused steps cost time only."""
    piece = Piece((1,), (True, False), 1, 0)
    times = np.array([0.5, 1.0, 2.0])
    got = W.walk(piece, times, "clock", copies=40000)[:, 0]
    assert got == pytest.approx(1 - np.exp(-times), abs=0.0125)


def test_signs_of_the_doors_agree_with_the_balance_law():
    """Letting out +1 lowers net by one, so 2 net + exit - entry can only stay if the sign turns that way."""
    for entry in (-1, 1):
        out = W.door_signs(Piece((), (True, False), entry, 0))[0]
        assert -2 * out + 0 - (-entry) == 0 - entry
    for exit_ in (-1, 1):
        out = W.door_signs(Piece((), (False, True), 0, exit_))[1]
        assert -2 * out + (-exit_) == exit_
