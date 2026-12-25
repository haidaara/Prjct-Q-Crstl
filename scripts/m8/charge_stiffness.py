"""Side check that FAILED as a way to measure the stiffness (research note, Section 6).

The net side of a piece of a ribbon is 2 / sqrt 5 times the difference of the perpendicular-space
height of its two ends along the ribbon's own direction, within 1. With the elastic free energy
(K / 2) [(grad h_1)^2 + (grad h_2)^2] that difference has the mean square

    (1 / K) (2 / A) sum over q of (1 - cos q.r) / q^2     (one component, cell of area A),

so <net^2> of long pieces should have the slope 4 / (5 K) against that sum. On cells of 3,571 to 24,476
tiles it does not: the bounded end term is not small beside a logarithm (gate G54 C: 10 to 12% off
at beta 0; here half the known K at beta 2). Kept as the evidence for that sentence. Known K from the
waves and the width (M2, M5): 0.766(8) at beta 0, 2.54 to 2.60 at beta 1, 10.4 to 11.3 at beta 2.

Equilibrium runs, eight chains, seeds "m8/side/charge/...". Not part of the exit test.

  python scripts/m8/charge_stiffness.py BETA P Q [SAMPLES SPACING BURN]     (default cell 21 13)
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

CELL = (21, 13)
STEPS = (2, 3, 5, 8, 12, 18, 26, 36, 48, 60, 80, 100)       # length of a piece in rungs
FROM = (8, 12, 20, 30)                              # shortest pieces used in the fits, edge lengths
SAMPLES, SPACING, BURN = 150, 200, 4000            # per chain, in sweeps
KNOWN = {0.0: "0.766(8)", 1.0: "2.54 to 2.60", 2.0: "10.4 to 11.3"}


def ahead(ea, eb):
    """+1 if a step +e_b leads off e_a in the walking direction of a ribbon, else -1."""
    return 1.0 if ea[0] * eb[1] - ea[1] * eb[0] > 0 else -1.0


def chain(job):
    """Mean net^2 and mean end-to-end vector of pieces, per family and length."""
    beta, k, cell, steps, samples, spacing, burn = job
    f = fast.FastSampler(make_approximant(*cell), 0.0, seed=f"m8/side/charge/{cell[0]}/{beta:g}/{k}")
    f.run(1000)
    f.set_beta(beta)
    f.run(burn)
    e = np.array(E_PAR)
    net2, number = np.zeros((5, len(steps))), np.zeros((5, len(steps)))
    vector = np.zeros((5, len(steps), 2))
    for _ in range(samples):
        f.run(spacing)
        faces = f.faces()
        for r in R.ribbons(faces, f.periods, f.index_offset):
            a, m = r.family, len(r.tiles)
            side = np.zeros(m)
            for p, q in r.mismatches:
                side[p] = q
            walk = np.array([e[b] * ahead(e[a], e[b])
                             for b in (faces[t][2] if faces[t][1] == a else faces[t][1] for t in r.tiles)])
            total = np.concatenate([[0], np.cumsum(side)])
            place = np.concatenate([np.zeros((1, 2)), np.cumsum(walk, axis=0)])
            for n, s in enumerate(steps):
                if 2 * s > m:
                    continue
                i = np.arange(m)
                j, lap = (i + s) % m, (i + s) // m
                d = total[j] - total[i] + lap * total[m] - s * total[m] / m
                net2[a, n] += (d ** 2).sum()
                vector[a, n] += (place[j] - place[i] + lap[:, None] * place[m]).sum(axis=0)
                number[a, n] += m
    with np.errstate(invalid="ignore", divide="ignore"):
        return net2 / number, vector / number[..., None]


def wave_sums(vectors, periods_xy):
    """(2 / A) sum over q of (1 - cos q.r) / q^2 for each vector r; soft cutoff at q = 2."""
    u, v = periods_xy
    area = abs(u[0] * v[1] - u[1] * v[0])
    recip = 2 * math.pi * np.linalg.inv(np.array([u, v])).T
    top = int(6 / np.hypot(*recip.T).min()) + 1
    m = np.arange(-top, top + 1)
    q = (m[:, None, None] * recip[0] + m[None, :, None] * recip[1]).reshape(-1, 2)
    q2 = (q ** 2).sum(axis=1)
    keep = (q2 > 0) & (q2 < 36)
    q, q2 = q[keep], q2[keep]
    weight = np.exp(-q2 / 4.0) / q2
    return np.array([2 / area * (weight * (1 - np.cos(q @ r))).sum() for r in vectors])


def main(argv):
    beta, cell = float(argv[0]), tuple(int(x) for x in argv[1:3]) or CELL
    samples, spacing, burn = (int(x) for x in argv[3:6]) if len(argv) > 3 else (SAMPLES, SPACING, BURN)
    state = make_approximant(*cell)
    periods = [np.array(p, dtype=float) @ np.array(E_PAR) for p in state.periods]
    steps = [s for s in STEPS if s < 0.75 * len(state.slot_vert) ** 0.5]
    with Pool(4) as pool:
        rows = pool.map(chain, [(beta, k, cell, steps, samples, spacing, burn) for k in range(8)], chunksize=1)
    net2, vector = np.array([r[0] for r in rows]), np.mean([r[1] for r in rows], axis=0)
    g = np.full((5, len(steps)), np.nan)
    known = ~np.isnan(vector[..., 0])
    g[known] = wave_sums(vector[known], periods)
    reach = np.hypot(vector[..., 0], vector[..., 1])
    lines = [f"beta {beta:g}, cell {cell}, {len(state.slot_vert)} tiles, 8 chains of {samples} samples {spacing} sweeps apart"]
    for n, s in enumerate(steps):
        w = known[:, n]
        m = net2[:, w, n].mean(axis=1)
        lines.append(f"  {s:3d} rungs, {reach[w, n].mean():6.2f} edge lengths, {w.sum()} families: <net^2> = {m.mean():.4f}({m.std(ddof=1) / math.sqrt(8):.4f}), wave sum {g[w, n].mean():.4f}")
    for shortest in FROM:
        use = known & (reach >= shortest)
        if use.sum() < 6:
            continue
        slope = lambda y: np.polyfit(g[use], y[use], 1)[0]          # noqa: E731
        whole = slope(net2.mean(axis=0))
        left = [slope(np.delete(net2, k, axis=0).mean(axis=0)) for k in range(8)]
        err = math.sqrt(7 / 8 * sum((x - np.mean(left)) ** 2 for x in left))
        lines.append(f"  pieces of {shortest} edge lengths and more: slope {whole:.4f}({err:.4f}), K = 4 / (5 slope) = {0.8 / whole:.3f}({0.8 * err / whole ** 2:.3f}); from waves and width {KNOWN.get(beta, 'not given')}")
    print("\n".join(lines), flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
