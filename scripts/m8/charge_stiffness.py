"""Side check of the exact statement (research note, Section 6): mismatches on a ribbon measure the
stiffness of the tiling.

The net side of a piece of a ribbon is 2 / sqrt 5 times the difference of the perpendicular-space
height of its two ends along the ribbon's own direction, within 1. In a tiling with elastic
free energy (K / 2) [(grad h_1)^2 + (grad h_2)^2] that difference has the mean square

    (1 / K) (2 / A) sum over q of (1 - cos q.r) / q^2     (one component, cell of area A),

which grows as ln(r) / (pi K). So <net^2> of pieces of length r must grow with slope 4 / (5 K)
against that sum. No other number enters. K counted in this way is compared with K from the waves
and the width (M2, M5): 0.766(8) at beta 0, 2.54 to 2.60 at beta 1.

Equilibrium runs on 3,571 tiles, eight chains, seeds "m8/side/charge/...". About a minute per
temperature on four free cores. Not part of the exit test. Log: docs/m8/logs/charge_stiffness.log
"""
import math
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from src.lattice.approximant import make_approximant  # noqa: E402
from src.lattice.state import E_PAR  # noqa: E402
from src.measures import ribbons as R  # noqa: E402
from src.sampler import fast  # noqa: E402

LOG = Path(__file__).resolve().parents[2] / "docs" / "m8" / "logs" / "charge_stiffness.log"
CELL = (21, 13)
STEPS = (2, 3, 5, 8, 12, 18, 26, 36, 48, 60)       # length of a piece in rungs
FIT = 4                                            # the fit uses STEPS[FIT:], 12 rungs and more
SAMPLES, SPACING, BURN = 150, 200, 4000            # per chain, in sweeps
KNOWN = {0.0: "0.766(8)", 1.0: "2.54 to 2.60"}


def ahead(ea, eb):
    """+1 if a step +e_b leads off e_a in the walking direction of a ribbon, else -1."""
    return 1.0 if ea[0] * eb[1] - ea[1] * eb[0] > 0 else -1.0


def chain(job):
    beta, k = job
    f = fast.FastSampler(make_approximant(*CELL), 0.0, seed=f"m8/side/charge/{beta:g}/{k}")
    f.run(1000)
    f.set_beta(beta)
    f.run(BURN)
    e = np.array(E_PAR)
    net2, length, number = np.zeros(len(STEPS)), np.zeros(len(STEPS)), np.zeros(len(STEPS))
    for _ in range(SAMPLES):
        f.run(SPACING)
        faces = f.faces()
        for r in R.ribbons(faces, f.periods, f.index_offset):
            side = np.zeros(len(r.tiles))
            for p, q in r.mismatches:
                side[p] = q
            steps = np.array([e[b] * ahead(e[r.family], e[b])
                              for b in (faces[t][2] if faces[t][1] == r.family else faces[t][1] for t in r.tiles)])
            total, m = np.concatenate([[0], np.cumsum(side)]), len(side)
            place = np.concatenate([np.zeros((1, 2)), np.cumsum(steps, axis=0)])
            for n, s in enumerate(STEPS):
                if 2 * s > m:
                    continue
                a = np.arange(m)
                b, lap = (a + s) % m, (a + s) // m
                d = total[b] - total[a] + lap * total[m] - s * total[m] / m
                move = place[b] - place[a] + lap[:, None] * place[m]
                net2[n] += (d ** 2).sum()
                length[n] += np.hypot(*move.T).sum()
                number[n] += m
    return net2 / number, length / number


def wave_sum(r, periods_xy):
    """(2 / A) sum over q of (1 - cos q.r) / q^2 with a soft cutoff, mean over ten directions."""
    u, v = periods_xy
    area = abs(u[0] * v[1] - u[1] * v[0])
    recip = 2 * math.pi * np.linalg.inv(np.array([u, v])).T
    m = np.arange(-60, 61)
    q = (m[:, None, None] * recip[0] + m[None, :, None] * recip[1]).reshape(-1, 2)
    q = q[np.any(q != 0, axis=1)]
    q2 = (q ** 2).sum(axis=1)
    weight = np.exp(-q2 / 4.0) / q2
    out = 0.0
    for k in range(10):
        t = math.pi * (k + 0.5) / 5
        out += (weight * (1 - np.cos(q @ (r * np.array([math.cos(t), math.sin(t)]))))).sum()
    return 2 / area * out / 10


def main():
    betas = [float(x) for x in sys.argv[1:]] or [0.0, 1.0]
    lines = [__doc__.split("\n\n")[0], f"cell {CELL}, {len(STEPS)} lengths, 8 chains of {SAMPLES} samples"]
    state = make_approximant(*CELL)
    periods = [np.array(p, dtype=float) @ np.array(E_PAR) for p in state.periods]
    with Pool(4) as pool:
        for beta in betas:
            rows = pool.map(chain, [(beta, k) for k in range(8)])
            net2, length = np.array([r[0] for r in rows]), np.mean([r[1] for r in rows], axis=0)
            g = np.array([wave_sum(r, periods) for r in length])
            use = slice(FIT, None)
            slope = lambda y: np.polyfit(g[use], y[use], 1)[0]          # noqa: E731
            whole = slope(net2.mean(axis=0))
            left = [slope(np.delete(net2, k, axis=0).mean(axis=0)) for k in range(8)]
            err = math.sqrt(7 / 8 * sum((x - np.mean(left)) ** 2 for x in left))
            lines.append(f"beta {beta:g}")
            for n, s in enumerate(STEPS):
                m, e = net2[:, n].mean(), net2[:, n].std(ddof=1) / math.sqrt(8)
                lines.append(f"  {s:3d} rungs, {length[n]:6.2f} edge lengths: <net^2> = {m:.4f}({e:.4f}), wave sum {g[n]:.4f}")
            lines.append(f"  slope {whole:.4f}({err:.4f}) from {STEPS[FIT]} rungs on: K = 4 / (5 slope) = {0.8 / whole:.3f}({0.8 * err / whole ** 2:.3f}); "
                         f"from waves and width {KNOWN.get(beta, 'not given')}")
            print("\n".join(lines[-len(STEPS) - 2:]), flush=True)
    LOG.write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
