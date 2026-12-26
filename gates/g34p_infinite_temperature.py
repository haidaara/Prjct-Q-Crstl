"""G34P. Elasticity at infinite temperature (gates/protocols/plan-gaps.md, 25 December 2026, 20:38 UTC)

At beta 0 on 521, 1,364 and 3,571 tiles, chains as G34 as amended (1,000 slow times of the quantity itself, else unjudged):
- A. The off-diagonal element of the mode tensor is zero and the two diagonal ones agree: z lines.
- B. The fit of the size law a(N) = a_inf + A / N holds, and a_inf = 0: two lines, as G34 B (there with five cells, here with the three of the text: one degree of freedom).
- C. The stiffness from the slope of the mode power against the stiffness from the growth of the width with ln N: agree, Welch, p > 0.001, with the usual repeat. No prediction.
- D (gates thread, 25 December 2026, 21:06 UTC, 06d4ce a948d4a, before the run). On each cell q^2 times the power of the six shortest waves is one constant: chi-square of the six values about their
  weighted mean, p > 0.001 by the resampled law of stage 4 (`fit_test`), three lines. The spread per cell is printed beside the line. Its prediction: holds on 3,571 tiles, unsure on 521. Class: S3 if
  a cell fails and the spread falls with the size, S1 for the stiffness from modes if it does not.

Choices of the runner (25 December 2026, before the run; the text leaves them open):
- "Mode tensor" has two readings and both are judged, so A has twelve lines, not six. (1) The literal one: the tensor of the modes themselves, T = the mean over the six shortest waves of
  q^2 Re[h_i(q) h_j(q)*] / (2 A), whose trace is 1 / K when the modes are elastic. (2) G34's: M = <h h^T> about the state's own mean, the sum over all modes, whose trace is W2. Axes as in G34 (along
  and across the mirror line, which the program checks on the columns); the six shortest waves are closed under the mirror (checked too: it exchanges two pairs and keeps two).
- B is made with M's a(N) = (M_11 - M_22) / (M_11 + M_22), jackknife over chains, as G34 B; the same ratio of T is printed beside it.
- C, "slope of the mode power": <|h(q)|^2> / (2 A) = (1 / K)(1 / q^2) + b over the six shortest waves, a straight line in 1 / q^2 per cell (b takes up the first correction of short waves);
  the slope is formed reading by reading with fixed weights, so that its error holds what the waves share; the three cells are joined by a fit to one constant. "Growth of the width": W2 = c + s ln N over
  the three cells, 1 / K = 2 pi s. Compared is 1 / K, in which both routes are linear. The two routes are read from different chains (16 each per cell), so that Welch's law, which asks for independent
  numbers, holds; M's lines A and B are made from the chains of the width, T's from those of the modes. If the three cells' slopes differ (chi-square, p <= 0.001) or W2 is not a straight line in
  ln N (same), C is UNJUDGED as in G34 B, not passed.
- Pilot: eight chains of 10,000 readings per cell find the integrated time of every quantity judged; the slowest of them and of M5's slowest is "the slow time": 1,000 of them per chain and at least 10,000
  readings; at least 5 of them, or M5's rule where it is longer, are dropped. A line is UNJUDGED where fewer than 12 of 16 chains are trusted. The repeat has new seeds and four times the chains.
- D's law draws the six waves apart; what the waves of one state share is printed (largest correlation of two powers over all readings). Spread: the rms deviation of the six values from their weighted
  mean, over the mean; and what is left of it when the mean squared error is taken off (0 if nothing).
- Beside, not judged: K of each of the six waves; W2.

  python gates/g34p_infinite_temperature.py [WORKERS]
"""
import math
import sys
from multiprocessing import Pool

from stage4_tools import Sum, add_to_record, combine, fit_test, fit_text, m5_times, mean_of, rejected, run_jobs, start_state, verdict, why_of

import numpy as np

from common import P_LINE, Gate
from g34_isotropy import SWAP, axes
from src.measures.fourier import _f0, _f1, surface_power
from src.sampler import errors
from src.sampler.fast import FastSampler

CELLS, CHAINS, MODES = (521, 1364, 3571), 16, 6
ROUTES = ("width", "modes")


def transform(arrays, q):
    """Both components of h~(q) of the interpolated surface; measures.fourier.surface_power is the sum of their squares."""
    r0, ei, ej, h0, gi, gj, area = arrays
    a, b = ei @ q, ej @ q
    w, f0a, f0b = area * np.exp(-1j * (r0 @ q)), _f0(a), _f0(b)
    return (w * f0a * f0b) @ h0 + (w * _f1(a) * f0b) @ gi + (w * f0a * _f1(b)) @ gj


def closed(waves, epar):
    """The mirror of the plane (it exchanges the edge directions as SWAP) takes the set of waves into itself, up to sign."""
    turn = np.linalg.lstsq(epar, epar[list(SWAP)], rcond=None)[0]
    if abs(epar @ turn - epar[list(SWAP)]).max() > 1e-9:
        raise AssertionError("The mirror of the plane is not found.")
    return all(min(min(abs(q @ turn - p).max(), abs(q @ turn + p).max()) for p in waves) < 1e-9 for q in waves)


def chain(tiles, seed, samples, part, drop=0):
    _, every, discard, hot = m5_times(tiles, 0.0)
    s = FastSampler(start_state(tiles), 0.0, seed=f"G34P/{part}/{tiles}/{seed}")
    turn = axes(s._columns)
    qs = [q for _, q in s.wavevectors(2)[:MODES]]
    if not closed(qs, s._epar):
        raise AssertionError("The shortest waves are not closed under the mirror.")
    s.run((hot if seed % 2 else 0) + max(drop, discard))
    m, t = np.empty((samples, 3)), np.empty((samples, MODES, 3))
    for k in range(samples):
        s.run(every)
        h = s.perp() @ turn.T
        h -= h.mean(axis=0)
        m[k] = (h[:, 0] ** 2).mean(), (h[:, 1] ** 2).mean(), (h[:, 0] * h[:, 1]).mean()
        arrays = s.surface_arrays()
        for i, q in enumerate(qs):
            x, y = turn @ transform(arrays, q)
            t[k, i] = abs(x) ** 2, abs(y) ** 2, (x * y.conjugate()).real
        if not k and any(abs(t[0, i, :2].sum() - surface_power(arrays, q)) > 1e-9 * t[0, i, :2].sum() for i, q in enumerate(qs)):
            raise AssertionError("The transform is not that of measures.fourier.")
    s.verify()
    return {"M": m, "T": t, "q2": np.array([float(q @ q) for q in qs]), "area": np.float64(s.area)}


def tensor(r):
    """Per reading: q^2 Re[h_i h_j*] / (2 A) of each wave (readings, waves, 3)."""
    return r["T"] * r["q2"][None, :, None] / (2 * r["area"])


def series(r, take=None):
    """The quantities judged, one value per reading."""
    m, t = r["M"], tensor(r).mean(axis=1)
    out = {"M off": m[:, 2], "M difference": m[:, 0] - m[:, 1], "W2": m[:, 0] + m[:, 1], "T off": t[:, 2], "T difference": t[:, 0] - t[:, 1], "1/K of T": t[:, 0] + t[:, 1]}
    power = r["T"][:, :, :2].sum(axis=2) / (2 * r["area"])
    if take is None:
        x = np.stack([1 / r["q2"], np.ones(MODES)], axis=1) * r["q2"][:, None]                       # pilot: weights as for equal relative errors
        take = np.linalg.pinv(x)[0] * r["q2"]
    return out | {"slope": power @ take}


def ratio(runs, name, slow, pair):
    """(<a> - <b>) / (<a> + <b>) with the jackknife over chains, as G34's a(N)."""
    a, b = (np.array([p[i] for p in pair]) for i in (0, 1))
    n, share = len(pair), float((a - b).sum() / (a + b).sum())
    out = ((a - b).sum() - (a - b)) / ((a + b).sum() - (a + b))
    ref = mean_of([r for r in runs], f"{name}: sum", slow)
    c = combine(n * share - (n - 1) * out, name=name, trusted=ref.trusted, flags=ref.flags)
    return c._replace(value=share, values=[v + share - c.value for v in c.values])


def point(width, modes, name, slow):
    """All numbers of one cell: M's from the chains ``width``, those of the waves from the chains ``modes``."""
    q2, area = modes[0]["q2"], float(modes[0]["area"])
    y = np.array([r["T"][:, :, :2].sum(axis=2).mean(axis=0) / (2 * area) for r in modes])                # chains x waves
    e = y.std(axis=0, ddof=1) / math.sqrt(len(y))
    x = np.stack([1 / q2, np.ones(MODES)], axis=1)
    take = np.linalg.solve((x.T / e ** 2) @ x, x.T / e ** 2)[0]
    a, b = [series(r) for r in width], [series(r, take) for r in modes]
    out = {k: mean_of([s[k] for s in a], f"{name}: {k}", slow) for k in ("M off", "M difference", "W2")}
    out |= {k: mean_of([s[k] for s in b], f"{name}: {k}", slow) for k in ("T off", "T difference", "1/K of T", "slope")}
    out["a"] = ratio([s["W2"] for s in a], f"{name}: a of M", slow, [r["M"][:, :2].mean(axis=0) for r in width])
    out["a of T"] = ratio([s["1/K of T"] for s in b], f"{name}: a of T", slow, [tensor(r).mean(axis=(0, 1))[:2] for r in modes])
    out |= {f"wave {i + 1}": mean_of([r["T"][:, i, :2].sum(axis=1) * q2[i] / (2 * area) for r in modes], f"{name}: wave {i + 1}", slow) for i in range(MODES)}
    line = np.linalg.solve((x.T / e ** 2) @ x, (x.T / e ** 2) @ y.mean(axis=0))
    out["straight"] = errors.chi2_probability(float((((y.mean(axis=0) - x @ line) / e) ** 2).sum()), MODES - 2)
    out["q2"], out["shared"] = [float(v) for v in q2], float(np.mean([abs(np.corrcoef(r["T"][:, :, :2].sum(axis=2).T) - np.eye(MODES)) for r in modes], axis=0).max())
    out["readings"] = len(width[0]["M"])
    return out


def why(m):
    return m.why or ("" if m.trusted >= 0.75 * m.chains else "too few trusted chains")


def flat(r, name):
    """Line D of one cell: (fit of one constant to q^2 power / 2A of the waves, text, reason not to judge)."""
    waves = [r[f"wave {i + 1}"] for i in range(MODES)]
    f = fit_test([[1]] * MODES, waves, f"G34P D {name}")
    one, v = f["parameters"][0].value, np.array([w.value for w in waves])
    spread, noise = float(((v - one) ** 2).mean()), float(np.mean([w.error ** 2 for w in waves]))
    text = (f"{fit_text(f)}; one constant {one:.5f}, K {1 / one:.4f}; spread {math.sqrt(spread) / one:.2%}, of the errors {math.sqrt(noise) / one:.2%}, left {math.sqrt(max(0.0, spread - noise)) / one:.2%}; "
            f"largest correlation of two waves {r['shared']:.3f}; K of each (q^2: K) " + ", ".join(f"{q:.4f}: {1 / w.value:.4f}({w.error / w.value ** 2:.4f})" for q, w in zip(r["q2"], waves)))
    return f["p"], text, ", ".join(sorted({why(w) for w in waves} - {""}))


def routes(rows):
    """1 / K by both routes, their fits, and the difference as one `Sum`."""
    modes, width = fit_test([[1]] * 3, [rows[n]["slope"] for n in CELLS], "G34P C modes"), fit_test([[1, math.log(n)] for n in CELLS], [rows[n]["W2"] for n in CELLS], "G34P C width")
    a, b = modes["parameters"][0], width["parameters"][1]
    diff = Sum(a.terms + [(-2 * math.pi * w, m) for w, m in b.terms])
    reasons = [r for r in (*(why(rows[n][k]) for n in CELLS for k in ("slope", "W2")), "the slopes of the three cells differ" if modes["p"] <= P_LINE else "",
                           "the width is no straight line in ln N" if width["p"] <= P_LINE else "") if r]
    text = (f"1/K from the modes {a.value:.5f}({a.error:.5f}), K {1 / a.value:.4f}({a.error / a.value ** 2:.4f}), three cells {fit_text(modes)}; from the width {2 * math.pi * b.value:.5f}({2 * math.pi * b.error:.5f}), "
            f"K {1 / (2 * math.pi * b.value):.4f}({b.error / (2 * math.pi * b.value ** 2):.4f}), straight line {fit_text(width)}; difference {diff.value:+.5f} +- {diff.error:.5f}, {diff}")
    return diff, text, ", ".join(sorted(set(reasons)))


if __name__ == "__main__":
    gate = Gate("G34P", "Elasticity at infinite temperature")
    with Pool(int(sys.argv[1]) if len(sys.argv) > 1 else 4) as pool:
        def cost(j):
            return j["tiles"] * (m5_times(j["tiles"], 0.0)[1] + 100) * j["samples"]

        pilots = run_jobs(pool, "g34p_pilot", chain, [dict(tiles=n, seed=s, samples=10_000, part="pilot") for n in CELLS for s in range(8)], cost=cost)
        slow, readings, drop = {}, {}, {}
        for i, n in enumerate(CELLS):
            m5, every, discard, _ = m5_times(n, 0.0)
            taus = {k: [errors.tau_int(series(r)[k].tolist()) for r in pilots[8 * i:8 * i + 8]] for k in series(pilots[0])}
            mean = {k: float(np.mean([t["tau_int"] for t in v])) for k, v in taus.items()}
            slow[n] = max(m5 / every, *mean.values())
            readings[n], drop[n] = max(10_000, math.ceil(1000 * slow[n])), math.ceil(5 * slow[n] * every)
            print(f"  pilot {n} tiles, one reading each {every} sweeps: M5's slowest {m5 / every:.2f} readings; " + ", ".join(f"{k} {v:.2f} ({sum(bool(t['ok']) for t in taus[k])} of 8)" for k, v in mean.items())
                  + f"; readings {readings[n]}, start-up {max(discard, drop[n])} sweeps", flush=True)

        def measure(cells, first, chains):
            jobs = [dict(tiles=n, seed=s, samples=readings[n], part=r, drop=drop[n]) for n in cells for r in ROUTES for s in range(first, first + chains)]
            got = run_jobs(pool, "g34p", chain, jobs, cost=cost)
            return {n: point(got[2 * i * chains:(2 * i + 1) * chains], got[(2 * i + 1) * chains:2 * (i + 1) * chains], str(n), slow[n]) for i, n in enumerate(cells)}

        rows = measure(CELLS, 0, CHAINS)
        lines = [(n, k) for n in CELLS for k in ("T off", "T difference", "M off", "M difference")]
        size, c = fit_test([[1, 1 / n] for n in CELLS], [rows[n]["a"] for n in CELLS], "G34P B"), routes(rows)
        again = [(n, k) for n, k in lines if rejected(Sum([(1, rows[n][k])]).p, why(rows[n][k]))]
        constant = {n: flat(rows[n], str(n)) for n in CELLS}
        again += [(n, "waves") for n in CELLS if rejected(constant[n][0], constant[n][2])]
        all_cells = size["p"] <= P_LINE or size["parameters"][0].p <= P_LINE or rejected(c[0].p, c[2])
        more = measure(CELLS if all_cells else sorted({n for n, _ in again}), 1000, 4 * CHAINS) if again or all_cells else {}

    def text(m):
        return f"{m.value:+.6f} +- {m.error:.6f}, {Sum([(1, m)])}"

    names = {"T off": "T_12 of the six shortest waves is zero", "T difference": "T_11 = T_22 of the six shortest waves", "M off": "M_12 of the whole width is zero", "M difference": "M_11 = M_22 of the whole width"}
    for n, k in lines:
        r, x = rows[n], more[n][k] if (n, k) in again else None
        whole = r["1/K of T" if k[0] == "T" else "W2"].value
        verdict(gate, f"A {n} tiles: {names[k]}", Sum([(1, r[k])]).p, f"{text(r[k])}; {r['readings']} readings; the trace is {whole:.4f}", why(r[k]), x and (Sum([(1, x)]).p, text(x), why(x)))
    redo = fit_test([[1, 1 / n] for n in CELLS], [more[n]["a"] for n in CELLS], "G34P B") if size["p"] <= P_LINE or size["parameters"][0].p <= P_LINE else None
    trust = why_of([rows[n]["a"] for n in CELLS]) or ", ".join({why(rows[n]["a"]) for n in CELLS} - {""})
    values = "; a(N): " + ", ".join(f"{n}: {rows[n]['a'].value:+.5f}({rows[n]['a'].error:.5f})" for n in CELLS) + "; of T: " + ", ".join(f"{n}: {rows[n]['a of T'].value:+.5f}({rows[n]['a of T'].error:.5f})" for n in CELLS)
    fits = verdict(gate, "B a(N) = a_inf + A / N describes the cells", size["p"], fit_text(size) + values, trust, redo and (redo["p"], fit_text(redo), why_of([more[n]["a"] for n in CELLS])))

    def limit(f):
        return f"a_inf = {f['parameters'][0].value:+.5f} +- {f['parameters'][0].error:.5f}, {f['parameters'][0]}"

    verdict(gate, "B isotropic in the limit of large cells", size["parameters"][0].p, limit(size), trust if fits else "the size fit does not hold",
            redo and (redo["parameters"][0].p, limit(redo), why_of([more[n]["a"] for n in CELLS])))
    x = routes(more) if rejected(c[0].p, c[2]) else None
    verdict(gate, "C the stiffness from the slope of the mode power equals that from the growth of the width", c[0].p, c[1], c[2], x and (x[0].p, x[1], x[2]))
    for n in CELLS:
        verdict(gate, f"D {n} tiles: q^2 times the power of the six shortest waves is one constant", *constant[n], flat(more[n], f"{n} again") if (n, "waves") in again else None)
    for n in CELLS:
        r = rows[n]
        print(f"  beside: {n} tiles, W2 {r['W2'].value:.5f}({r['W2'].error:.5f}), slope of the power 1/K {r['slope'].value:.5f}({r['slope'].error:.5f}), straight line in 1/q^2 p {r['straight']:.3g}", flush=True)
    gate.close()

    def plain(rows):
        return {str(n): {k: v if k in ("q2", "straight", "shared", "readings") else v[:5] for k, v in r.items()} for n, r in rows.items()}

    add_to_record("G34P", rows=plain(rows), repeats=plain(more), slow_times_in_readings=slow, readings=readings, stiffness=[float(c[0].value), float(c[0].error), c[1]])
