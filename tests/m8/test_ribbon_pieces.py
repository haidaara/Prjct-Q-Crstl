"""The exact statement of the M8 research note, Section 6: the net side of the mismatches on any
piece of a ribbon is fixed by its two ends, and equals its drift along the ribbon's own edge
direction, times -2 / sqrt 5, within 1."""
import math
import random
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from src.lattice.approximant import make_approximant  # noqa: E402
from src.lattice.state import E_PAR, E_PERP  # noqa: E402
from src.measures import ribbons as R  # noqa: E402
from src.sampler import fast  # noqa: E402

pytestmark = pytest.mark.skipif(not fast.available(), reason="no C compiler")
STAR, CONJUGATE = np.array(E_PAR), np.array(E_PERP)          # the two planes of the lift


def steps_of(ribbon, faces):
    """The walk across the tiles of a ribbon: +e_b or -e_b per tile, as 5-vectors."""
    out = []
    for t in ribbon.tiles:
        _, i, j = faces[t]
        b = j if i == ribbon.family else i
        ea, eb = STAR[ribbon.family], STAR[b]
        ahead = ea[0] * eb[1] - ea[1] * eb[0] > 0               # +e_b leads off e_a in the walking direction
        out.append(np.eye(5, dtype=int)[b] * (1 if ahead else -1))
    return np.array(out)


@pytest.mark.parametrize("beta", [0.0, 1.5, 6.0])
def test_net_side_of_every_piece_follows_from_its_ends(beta):
    f = fast.FastSampler(make_approximant(8, 5), 0.0, seed=f"pieces/{beta}")
    f.run(200)
    f.set_beta(beta)
    f.run(300)
    faces = f.faces()
    rng = random.Random(1)
    checked = nonzero = 0
    for r in R.ribbons(faces, f.periods, 0):
        a, count = r.family, len(r.tiles)
        walk = np.concatenate([np.zeros((1, 5), int), np.cumsum(steps_of(r, faces), axis=0)])
        side = dict(r.mismatches)
        for _ in range(60):
            p, q = sorted(rng.sample(range(count), 2))              # piece from rung p to rung q
            net = sum(s for k, s in side.items() if p < k < q)
            ends = []
            for tile, rung in ((p + 1, r.rungs[p]), (q, r.rungs[q])):   # the first and the last tile of the piece
                base, i, j = faces[r.tiles[tile]]
                b = j if i == a else i
                single = sum(rung[0]) == 2
                ends.append(R.sigma(a, b, rung_at_base=sum(base) == 2) if single else 0)
            entry, exit_ = ends
            d = walk[q + 1] - walk[p + 1]
            bend = (d @ STAR) @ STAR[a] - (d @ CONJUGATE) @ CONJUGATE[a]
            assert 2 * net + exit_ - entry == pytest.approx(-2 / math.sqrt(5) * bend, abs=1e-9)
            assert abs(net + 2 / math.sqrt(5) * (d @ STAR) @ STAR[a]) <= 1 + 1e-9
            assert abs(net - 2 / math.sqrt(5) * (d @ CONJUGATE) @ CONJUGATE[a]) <= 1 + 1e-9
            checked += 1
            nonzero += net != 0
    assert checked > 1000 and (nonzero > 50 or beta == 6.0)
