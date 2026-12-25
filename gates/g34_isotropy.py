"""G34. Symmetry and isotropy of the perpendicular-space fluctuations (gates/protocols/stage4.md)

(a) Exact symmetry. The periods u = (P,0,-P,-Q,Q), v = (0,P,Q,-Q,-P) go into each other under the
mirror that exchanges families 1 with 2 and 3 with 5 and keeps 4; energy and measures do not see it
(G16). Every quantity that is odd under it has mean zero at every size and temperature. (b) In the
infinite tiling the 2 x 2 matrix M = <h h^T> - <h><h>^T of the perpendicular coordinate is a multiple of
the unit matrix (five-fold rotation; Tang and Jaric Sec. II; Henley 1991, Sec. 6.3.1, Eq. 6.12,
and Sec. 5.2.3). On a periodic cell the strain of the cell breaks this, less and less as the cell
grows; the 1/N form of line B is this project's assumption.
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

Amendment (gates thread, 23 December 2026, 11:40 UTC, before the run; stage4.md): a pilot (eight chains of
10,000 readings) finds the time of the off-diagonal element itself; every chain covers 800 times of the
slower of it and M5's slowest (runner: 1,000, for the pilot's own error), else the line is UNJUDGED. A and the
intercept of B by Student's law (Welch). a(N) is the ratio of the ensemble means with the jackknife over
chains. The fit of B is a line of its own (p from resampled chains, chi-square p beside it); if it fails, the
intercept is UNJUDGED. C is a record of W2 and of W2 minus the width at zero temperature (M5's W0, the
average over the lowest tilings), five and three sizes. No 1 / N law is assumed from symmetry.
Start-up (gates thread, 23 December 2026, 13:03 UTC, before the run; rule U3 after G24c): at least 5 times of
the slowest coordinate are dropped. M5's rule drops 30 of its slowest times or more; where the pilot's time of the
off-diagonal element asks for more than that rule gives, the chains drop 5 times of it.

  python gates/g34_isotropy.py
"""
import math
from multiprocessing import Pool

from stage4_tools import (Sum, add_to_record, combine, fit_test, fit_text, m5_times, mean_of, rejected, run_jobs, start_state,
                          verdict, why_of)

import numpy as np

from common import P_LINE, Gate
from scripts.m5.addendum import small_w0
from scripts.m5.analysis import thermal_width, wls
from src.sampler import errors
from src.sampler.fast import FastSampler

CELLS, BETAS, CHAINS, MODES = (76, 199, 521, 1364, 3571), (1.0, 2.0), 16, 6
SWAP = (1, 0, 4, 3, 2)                       # the mirror, families counted from 0


def axes(columns):
    """Rows: unit vectors along and across the mirror line. Checks the mirror on the columns."""
    along = columns[3] / np.linalg.norm(columns[3])
    turn = np.array([along, [-along[1], along[0]]])
    seen = columns @ turn.T
    if abs(seen[list(SWAP)] - seen * [1, -1]).max() > 1e-9:
        raise AssertionError("The mirror does not carry the columns of the cell into each other.")
    return turn


def chain(tiles, beta, seed, samples, part="", drop=None):
    _, every, discard, hot = m5_times(tiles, beta)
    s = FastSampler(start_state(tiles), 0.0, seed=f"G34/{part}{tiles}/{beta}/{seed}")
    turn = axes(s._columns)
    if seed % 2:
        s.run(hot)
    s.set_beta(beta)
    s.run(drop or discard)
    qs = [q for _, q in s.wavevectors(2)[:MODES]]
    m, power = np.empty((samples, 3)), np.empty((samples, MODES))
    for k in range(samples):
        s.run(every)
        h = s.perp() @ turn.T
        h -= h.mean(axis=0)
        m[k] = (h[:, 0] ** 2).mean(), (h[:, 1] ** 2).mean(), (h[:, 0] * h[:, 1]).mean()
        power[k] = s.surface_powers(qs)
    s.verify()
    return {"M": m, "power": power, "q2": [float(q @ q) for q in qs], "area": s.area}


def point(runs, name, slow, slow_off):
    """One cell at one beta; ``slow``, ``slow_off``: slowest time and that of the off-diagonal element, in readings."""
    off = mean_of([r["M"][:, 2] for r in runs], f"{name}: off-diagonal", max(slow, slow_off))
    w2 = mean_of([r["M"][:, 0] + r["M"][:, 1] for r in runs], f"{name}: W2", slow)
    along, across = (np.array([r["M"][:, i].mean() for r in runs]) for i in (0, 1))
    n = len(runs)
    share = float((along - across).sum() / (along + across).sum())
    left_out = (((along - across).sum() - (along - across)) / ((along + across).sum() - (along + across)))
    a = combine(n * share - (n - 1) * left_out, name=f"{name}: anisotropy", trusted=w2.trusted, flags=w2.flags)     # pseudo-values
    a = a._replace(value=share, values=[v + share - a.value for v in a.values])
    modes = []
    for k in range(MODES):
        p = mean_of([r["power"][:, k] for r in runs], f"{name}: power of wave {k + 1}", slow)
        q2 = float(runs[0]["q2"][k])
        big_k = 2 * float(runs[0]["area"]) / (q2 * p.value)
        modes.append([q2, big_k, big_k * p.error / p.value])
    return {"off": off, "a": a, "W2": w2, "modes": modes, "readings": len(runs[0]["M"])}


def why_off(r):
    return r["off"].why or ("" if r["off"].trusted >= 0.75 * r["off"].chains else "too few trusted chains")


def text_off(r):
    s = Sum([(1, r["off"])])
    return f"{r['off'].value:.6f} +- {r['off'].error:.6f}, {s}; {r['readings']} readings; W2 {r['W2'].value:.4f}"


def fit_a(rows, beta):
    return fit_test([[1, 1 / n] for n in CELLS], [rows[(n, beta)]["a"] for n in CELLS], f"G34 B {beta}")


if __name__ == "__main__":
    gate = Gate("G34", "Symmetry and isotropy of the perpendicular-space fluctuations")
    keys = [(n, b) for b in BETAS for n in CELLS]
    with Pool(4) as pool:
        jobs = [dict(tiles=n, beta=b, seed=s, samples=10_000, part="pilot/") for n, b in keys for s in range(8)]
        got = run_jobs(pool, "g34_pilot", chain, jobs, cost=lambda j: j["tiles"] * m5_times(j["tiles"], j["beta"])[1])
        times = {}
        for i, (n, b) in enumerate(keys):
            slow, every, _, _ = m5_times(n, b)
            taus = [errors.tau_int(r["M"][:, 2].tolist()) for r in got[8 * i:8 * i + 8]]
            off = float(np.mean([t["tau_int"] for t in taus]))
            times[(n, b)] = slow / every, off, max(10_000, math.ceil(1000 * max(off, slow / every)))
            print(f"  pilot {n} tiles, beta {b}: time of the off-diagonal element {off * every:.1f} sweeps (window found in "
                  f"{sum(bool(t['ok']) for t in taus)} of 8), M5's slowest {slow:.1f}; readings {times[(n, b)][2]}", flush=True)

        def more_drop(n, b):
            _, every, discard, _ = m5_times(n, b)
            asked = math.ceil(5 * times[(n, b)][1] * every)
            return {"drop": asked} if asked > discard else {}

        print("  longer start-up than M5's rule:", {k: more_drop(*k) for k in keys if more_drop(*k)}, flush=True)

        def measure(wanted, first, chains):
            jobs = [dict(tiles=n, beta=b, seed=s, samples=times[(n, b)][2], **more_drop(n, b)) for n, b in wanted for s in range(first, first + chains)]
            got = run_jobs(pool, "g34", chain, jobs, cost=lambda j: j["tiles"] * m5_times(j["tiles"], j["beta"])[1] * j["samples"])
            return {w: point(got[i * chains:(i + 1) * chains], str(w), *times[w][:2]) for i, w in enumerate(wanted)}

        rows = measure(keys, 0, CHAINS)
        fits = {b: fit_a(rows, b) for b in BETAS}
        again = [k for k in keys if rejected(Sum([(1, rows[k]["off"])]).p, why_off(rows[k]))]
        redo = [b for b in BETAS if fits[b]["p"] <= P_LINE or fits[b]["parameters"][0].p <= P_LINE]
        wanted = sorted(set(again) | {(n, b) for b in redo for n in CELLS})
        more = measure(wanted, 1000, 4 * CHAINS) if wanted else {}
    for k in keys:
        r, a = rows[k], more[k] if k in again else None
        verdict(gate, f"A {k[0]} tiles, beta {k[1]}: off-diagonal element", Sum([(1, r["off"])]).p, text_off(r), why_off(r),
                a and (Sum([(1, a["off"])]).p, text_off(a), why_off(a)))
    for b in BETAS:
        f, g = fits[b], fit_a(more, b) if b in redo else None
        why, why2 = why_of([rows[(n, b)]["a"] for n in CELLS]), why_of([more[(n, b)]["a"] for n in CELLS]) if g else ""
        values = "; a(N): " + ", ".join(f"{n}: {rows[(n, b)]['a'].value:.4f}({rows[(n, b)]['a'].error:.4f})" for n in CELLS)
        fits_well = verdict(gate, f"B beta {b}: a(N) = a_inf + A / N describes the cells", f["p"], fit_text(f) + values, why, g and (g["p"], fit_text(g), why2))

        def limit(x):
            return f"a_inf = {x['parameters'][0].value:.5f} +- {x['parameters'][0].error:.5f}, {x['parameters'][0]}"

        verdict(gate, f"B beta {b}: isotropic in the limit of large cells", f["parameters"][0].p, limit(f),
                why if fits_well else "the size fit does not hold", g and (g["parameters"][0].p, limit(g), why2))
    stiffness, zero = {}, small_w0()
    print("  W0 of M5:", {n: zero.get(n) for n in CELLS}, flush=True)
    for b in BETAS:
        out, width = {}, {n: rows[(n, b)]["W2"][:2] for n in CELLS}
        for name, cells, base in (("W2, five sizes", CELLS, 0), ("W2, three sizes", CELLS[2:], 0),
                                  ("W2 - W0, five sizes", CELLS, 1), ("W2 - W0, three sizes", CELLS[2:], 1)):
            if base and any(n not in zero for n in cells):
                continue
            y = [thermal_width(width[n], zero[n]) if base else width[n] for n in cells]
            par, err, chi2, dof, p = wls([math.log(n) for n in cells], [v for v, _ in y], [e for _, e in y])
            k = 1 / (2 * math.pi * par[1])
            out[name] = [float(k), float(k * err[1] / par[1]), chi2, dof, p]
        out["modes"] = {n: rows[(n, b)]["modes"] for n in CELLS}
        stiffness[b] = out
        print(f"C beta {b} (record): K from the slope of " + "; ".join(f"{m}: {v[0]:.4f} +- {v[1]:.4f} (chi2 {v[2]:.1f} on {v[3]}, p {v[4]:.2g})"
              for m, v in out.items() if m != "modes"), flush=True)
        for n in CELLS:
            print(f"    {n} tiles, W2 {width[n][0]:.5f}({width[n][1]:.5f}), K from modes (q^2: K): "
                  + ", ".join(f"{q:.4f}: {k:.4f}({e:.4f})" for q, k, e in rows[(n, b)]["modes"]), flush=True)
    gate.close()

    def plain(rows):
        return {f"{n}/{b}": {"off": r["off"][:5], "a": r["a"][:5], "W2": r["W2"][:5], "modes": r["modes"], "readings": r["readings"]} for (n, b), r in rows.items()}

    add_to_record("G34", rows=plain(rows), repeats=plain(more), stiffness=stiffness, times={f"{n}/{b}": t for (n, b), t in times.items()},
                  fits={b: {"a_inf": [f["parameters"][0].value, f["parameters"][0].error], "slope": [f["parameters"][1].value, f["parameters"][1].error],
                            "chi2": f["chi2"], "p": f["p"]} for b, f in fits.items()})
