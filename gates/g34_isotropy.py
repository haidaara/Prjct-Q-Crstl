"""G34. Symmetry and isotropy of the perpendicular-space fluctuations (gates/protocols/stage4.md)

(a) Exact symmetry. The periods u = (P,0,-P,-Q,Q), v = (0,P,Q,-Q,-P) go into each other under the
mirror that exchanges families 1 with 2 and 3 with 5 and keeps 4; energy and measures do not see it
(G16). Every quantity that is odd under it has mean zero at every size and temperature. (b) In the
infinite tiling the 2 x 2 matrix M = <h h^T> - <h><h>^T of the perpendicular coordinate is a multiple of
the unit matrix (five-fold rotation; Tang and Jaric Sec. II; Henley 1991). On a periodic cell the
strain of the cell breaks this, less and less as the cell grows.
Cells 76, 199, 521, 1,364, 3,571; beta 1 and 2; 16 chains each of the M5 length. Axes: along and across
the mirror line in perpendicular space.
- A. The off-diagonal element of M in these axes is zero: z line per cell and beta (ten lines).
- B. a(N) = (M_11 - M_22) / (M_11 + M_22): fitted as a_inf + A / N per beta; a_inf = 0, z line; fit
  chi-square at p > 0.001. If the fit fails, report a(N) and stop: a question for the gates thread.
- C. Stiffness by two routes on the same chains: K from the slope of W2 against ln N, and K from the
  smallest wave vectors of the height field: report both with errors; no pass line.

Choices of the runner (22 December 2026, fixed before the run): compiled plain sampler, half of the
chains from the ideal tiling, half from a random one. M is taken per state about its own mean (its
trace is W2) and averaged. h is the coordinate with the strain of the cell taken out (M5's h~). Axis 1
is the direction of the column of family 4, which lies on the mirror line (the script checks that the
mirror carries the columns into each other). C: the slope both of W2 and of W2 minus the width of the
ideal cell (M5's form), all five cells and the largest three; K = 1 / (2 pi slope); K from modes =
2 A / (q^2 <power>) at the six shortest wave vectors. A line with fewer than 12 of 16 trusted chains is
not judged. The repeat of B uses four times the chains on all five cells of that beta.

  python gates/g34_isotropy.py
"""
import math
from multiprocessing import Pool

from stage4_tools import Z_LINE, Z_REPEAT, add_to_record, combine, m5_times, mean_of, run_jobs, start_state

import numpy as np

from common import P_LINE, P_REPEAT, Gate
from scripts.m5.analysis import wls
from src.sampler.fast import FastSampler

CELLS, BETAS, CHAINS, SAMPLES, MODES = (76, 199, 521, 1364, 3571), (1.0, 2.0), 16, 10_000, 6
SWAP = (1, 0, 4, 3, 2)                       # the mirror, families counted from 0


def axes(columns):
    """Rows: unit vectors along and across the mirror line. Checks the mirror on the columns."""
    along = columns[3] / np.linalg.norm(columns[3])
    turn = np.array([along, [-along[1], along[0]]])
    seen = columns @ turn.T
    if abs(seen[list(SWAP)] - seen * [1, -1]).max() > 1e-9:
        raise AssertionError("The mirror does not carry the columns of the cell into each other.")
    return turn


def chain(tiles, beta, seed):
    _, every, discard, hot = m5_times(tiles, beta)
    s = FastSampler(start_state(tiles), 0.0, seed=f"G34/{tiles}/{beta}/{seed}")
    turn = axes(s._columns)
    if seed % 2:
        s.run(hot)
    s.set_beta(beta)
    s.run(discard)
    qs = [q for _, q in s.wavevectors(2)[:MODES]]
    m, power = np.empty((SAMPLES, 3)), np.empty((SAMPLES, MODES))
    for k in range(SAMPLES):
        s.run(every)
        h = s.perp() @ turn.T
        h -= h.mean(axis=0)
        m[k] = (h[:, 0] ** 2).mean(), (h[:, 1] ** 2).mean(), (h[:, 0] * h[:, 1]).mean()
        power[k] = s.surface_powers(qs)
    s.verify()
    return {"M": m, "power": power, "q2": [float(q @ q) for q in qs], "area": s.area}


def point(runs, name):
    off, off_e, trusted = mean_of([r["M"][:, 2] for r in runs], f"{name}: off-diagonal")
    w2, w2_e, trusted_w = mean_of([r["M"][:, 0] + r["M"][:, 1] for r in runs], f"{name}: W2")
    share = [(r["M"][:, 0].mean() - r["M"][:, 1].mean()) / (r["M"][:, 0].mean() + r["M"][:, 1].mean()) for r in runs]
    a, a_e = combine(share)
    modes = []
    for k in range(MODES):
        p, e, _ = mean_of([r["power"][:, k] for r in runs], f"{name}: power of wave {k + 1}")
        q2 = float(runs[0]["q2"][k])
        big_k = 2 * float(runs[0]["area"]) / (q2 * p)
        modes.append([q2, big_k, big_k * e / p])
    return {"off": [off, off_e], "z_off": off / off_e, "a": [a, a_e], "W2": [w2, w2_e], "modes": modes,
            "trusted": min(trusted, trusted_w), "chains": len(runs)}


def fit_a(points):
    par, err, chi2, dof, p = wls([1 / n for n in points], [r["a"][0] for r in points.values()],
                                 [r["a"][1] for r in points.values()])
    return {"a_inf": float(par[0]), "error": float(err[0]), "slope": float(par[1]), "z": float(par[0] / err[0]),
            "chi2": chi2, "dof": dof, "p": p}


def text(f):
    return f"a_inf = {f['a_inf']:.5f} +- {f['error']:.5f}, z {f['z']:.2f}; fit chi2 {f['chi2']:.1f} on {f['dof']}, p {f['p']:.3g}"


if __name__ == "__main__":
    gate = Gate("G34", "Symmetry and isotropy of the perpendicular-space fluctuations")

    def measure(pool, wanted, first, chains):
        jobs = [dict(tiles=n, beta=b, seed=s) for n, b in wanted for s in range(first, first + chains)]
        got = run_jobs(pool, "g34", chain, jobs, cost=lambda j: j["tiles"] * m5_times(j["tiles"], j["beta"])[1])
        return {w: point(got[i * chains:(i + 1) * chains], str(w)) for i, w in enumerate(wanted)}

    keys = [(n, b) for b in BETAS for n in CELLS]
    with Pool(4) as pool:
        rows = measure(pool, keys, 0, CHAINS)
        fits = {b: fit_a({n: rows[(n, b)] for n in CELLS}) for b in BETAS}
        again = [k for k in keys if abs(rows[k]["z_off"]) >= Z_LINE]
        redo = [b for b in BETAS if abs(fits[b]["z"]) >= Z_LINE or fits[b]["p"] <= P_LINE]
        wanted = sorted(set(again) | {(n, b) for b in redo for n in CELLS})
        more = measure(pool, wanted, 1000, 4 * CHAINS) if wanted else {}
    for k in keys:
        r = more[k] if k in again else rows[k]
        limit = Z_REPEAT if k in again else Z_LINE
        ok = r["trusted"] >= 0.75 * r["chains"]
        gate.line(f"A {k[0]} tiles, beta {k[1]}: off-diagonal element", ok and abs(r["z_off"]) < limit,
                  (f"first run z {rows[k]['z_off']:.2f}; repeat: " if k in again else "")
                  + f"{r['off'][0]:.6f} +- {r['off'][1]:.6f}, z {r['z_off']:.2f}, W2 {r['W2'][0]:.4f}"
                  + ("" if ok else f"; NOT JUDGED, {r['trusted']} of {r['chains']} chains trusted"))
    for b in BETAS:
        f, limit, p_limit, head = fits[b], Z_LINE, P_LINE, ""
        if b in redo:
            head, f, limit, p_limit = text(f) + "; repeat: ", fit_a({n: more[(n, b)] for n in CELLS}), Z_REPEAT, P_REPEAT
        gate.line(f"B beta {b}: isotropic in the limit of large cells", abs(f["z"]) < limit and f["p"] > p_limit,
                  head + text(f) + "; a(N): " + ", ".join(f"{n}: {rows[(n, b)]['a'][0]:.4f}({rows[(n, b)]['a'][1]:.4f})" for n in CELLS))
    stiffness = {}
    ideal = {n: FastSampler(start_state(n), 1.0).width() for n in CELLS}
    for b in BETAS:
        out = {}
        for name, cells, base in (("W2", CELLS, 0), ("W2 - ideal", CELLS, 1), ("W2 - ideal, largest three", CELLS[2:], 1)):
            par, err, chi2, dof, p = wls([math.log(n) for n in cells], [rows[(n, b)]["W2"][0] - base * ideal[n] for n in cells],
                                         [rows[(n, b)]["W2"][1] for n in cells])
            k = 1 / (2 * math.pi * par[1])
            out[name] = [float(k), float(k * err[1] / par[1]), p]
        out["modes"] = {n: rows[(n, b)]["modes"] for n in CELLS}
        stiffness[b] = out
        print(f"C beta {b}: K from the slope of " + "; ".join(f"{m}: {v[0]:.4f} +- {v[1]:.4f} (fit p {v[2]:.2g})"
              for m, v in out.items() if m != "modes"), flush=True)
        for n in CELLS:
            print(f"    {n} tiles, K from modes (q^2: K): " + ", ".join(f"{q:.4f}: {k:.4f}({e:.4f})" for q, k, e in rows[(n, b)]["modes"]), flush=True)
    gate.close()
    add_to_record("G34", rows={f"{n}/{b}": r for (n, b), r in rows.items()}, fits=fits, stiffness=stiffness,
                  repeats={f"{n}/{b}": r for (n, b), r in more.items()})
