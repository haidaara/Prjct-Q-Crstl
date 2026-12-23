"""M5: the zero-temperature width as an average over all lowest states, and the fits redone
with it.

Written AFTER the exit test and after the Independent review of M5 (11 December 2026), which
found the point and made the first measurement (/mnt/project-files/independent-review/m5/,
zero_temperature_width.py and slope_refit.py). This is our own run of the same idea. It
changes no line of the exit test: the line on Fig. 22 stays failed as committed.
The pass line on Fig. 22 with the average was added on 23 December 2026 by the acceptance
gates (G23, copy B34): the statement stood in the log since 11 December, but no line judged it.

Tang and Jaric subtract "the corresponding zero-temperature value" of the width (p. 4541).
The exit test subtracted the width of ONE ideal tiling. But the lowest level of a periodic
cell is a set of states joined by flips of cost 0 (the two forced mismatches move freely),
and the zero-temperature limit of the equilibrium width is the average over that set. Here
that average W0(N), and the same for the power of the six longest waves, is measured with
the compiled sampler at beta = 60 (a move of cost 2 has probability exp(-120)): four chains
per cell, two from the ideal cell and two from its half-turn image.

Then (1) the slope of W2 - W0 against ln N, times exp(2 beta), with the criterion of the
exit test (part 6), from the same scan; (2) K exp(-2 beta) of the three longest waves with
the zero-temperature power taken out (low_temperature.py took out one ideal tiling's).

  python scripts/m5/zero_temperature.py        (needs the stored scan)
"""
import json
import math
import sys
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts.m5 import targets as T  # noqa: E402
from scripts.m5.analysis import point, stiffness_and_slope, thermal_width, wls, zero_width  # noqa: E402
from scripts.m5.common import BASIC, ROOT, Log, run_chain_job, start_state  # noqa: E402
from scripts.m5.production import chain_settings, load_times, points  # noqa: E402
from src.sampler.fast import FastSampler  # noqa: E402

CACHE = ROOT / "data" / "m5" / "exit_cache" / "scan_points.json"
COLD = 60.0
READINGS = {76: (40000, 10), 199: (40000, 10), 521: (30000, 10), 1364: (12000, 20), 3571: (6000, 30)}


def cold_settings(tiles, seed):
    samples, every = READINGS[tiles]
    return dict(tiles=tiles, beta=COLD, seed=seed, samples=samples, every=every, discard=20000,
                turned=seed in (2, 3), hot_start=0)


def main():
    log = Log()
    log.say("M5: zero-temperature width and wave power as averages over all lowest states; fits redone "
            "(after the exit test and the Independent review; no line of the exit test is changed)")
    jobs = {n: [cold_settings(n, seed) for seed in range(4)] for n in BASIC}
    with Pool(4) as pool:
        pool.map(run_chain_job, [s for n in BASIC for s in jobs[n]], chunksize=1)
    cold = {n: point(jobs[n]) for n in BASIC}
    log.say("\n  zero-temperature averages (beta = 60, four chains, only moves of cost 0 happen):")
    w0, ideal = {}, {}
    for n in BASIC:
        c = cold[n]
        ideal[n] = FastSampler(start_state(n), 1.0).width()
        w0[n] = zero_width(c)
        log.say(f"    {n:5d} tiles: energy {c['e']['mean'] * n:.3f} (lowest level 2, highest seen "
                f"{max(c['e']['chain_means']) * n:.3f}); width of the ideal tiling {ideal[n]:.5f}; "
                f"W0 = {w0[n][0]:.5f}({w0[n][1]:.5f}), chains "
                f"{', '.join(f'{m:.5f}' for m in c['W2']['chain_means'])}; W0 - ideal {w0[n][0] - ideal[n]:+.5f}")
    log.line("every cold chain stayed in the lowest level", all(abs(cold[n]["e"]["mean"] * n - 2) < 1e-9 for n in BASIC))

    if CACHE.exists():
        scan = {(r["tiles"], r["beta"]): r for r in json.loads(CACHE.read_text())}
    else:
        times = load_times()
        scan = {(n, b): point([chain_settings(n, b, s, times) for s in range(8)]) for n, b in points()}

    log.say("\n  (1) slope of W2 - (zero-temperature width) against ln N, times exp(2 beta); criterion of part 6: "
            "within two combined errors of Fig. 22 (their bar, reading 0.01, ours)")
    inside = {"ideal": 0, "W0": 0}
    count = 0
    for beta in T.BETAS:
        cells = [n for n in BASIC if (n, beta) in scan]
        x = [math.log(n) for n in cells]
        out = {}
        for name in ("ideal", "W0"):
            y = [thermal_width((w["mean"], w["error"]), (ideal[n], 0.0) if name == "ideal" else w0[n])
                 for n, w in ((n, scan[(n, beta)]["W2"]) for n in cells)]
            par, err, chi2, dof, _ = wls(x, [v for v, _ in y], [e for _, e in y])
            out[name] = (par[1] * math.exp(2 * beta), err[1] * math.exp(2 * beta), chi2, dof)
        text = (f"    beta {beta:<4}: ideal tiling subtracted (exit test) {out['ideal'][0]:7.3f}({out['ideal'][1]:.3f}), "
                f"chi2 {out['ideal'][2]:.0f} on {out['ideal'][3]}; W0 subtracted {out['W0'][0]:6.3f}({out['W0'][1]:.3f}), "
                f"chi2 {out['W0'][2]:.0f} on {out['W0'][3]}")
        if beta in T.FIG22:
            value, bar = T.FIG22[beta]
            count += 1
            marks = []
            for name in ("ideal", "W0"):
                tol = 2 * math.sqrt(bar ** 2 + T.FIG22_READING ** 2 + out[name][1] ** 2)
                ok = abs(out[name][0] - value) <= tol
                inside[name] += ok
                marks.append(f"{out[name][0] - value:+.3f} of {tol:.3f} {'in' if ok else 'OUT'}")
            text += f"; Fig. 22: {value:.3f}({bar:.3f}); differences {marks[0]} | {marks[1]}"
        log.say(text)
    log.say(f"    within two combined errors: {inside['ideal']} of {count} with the ideal tiling's width (the "
            f"committed estimator, line failed), {inside['W0']} of {count} with the zero-temperature average")
    log.line("added 23 December 2026 by the acceptance gates: with the zero-temperature average subtracted, every "
             "point of Fig. 22 agrees within two combined errors", inside["W0"] == count, f"{inside['W0']} of {count}")
    y = [thermal_width((w["mean"], w["error"]), w0[n]) for n, w in ((n, scan[(n, 0.0)]["W2"]) for n in BASIC)]
    par, err, chi2, dof, _ = wls([math.log(n) for n in BASIC], [v for v, _ in y], [e for _, e in y])
    log.say(f"    beta 0: slope {par[1]:.4f}({err[1]:.4f}), K = 1/(2 pi slope) = {stiffness_and_slope(par[1]):.3f}; "
            f"published 0.740(32)")

    log.say("\n  (2) exp(-2 beta) x K of the three longest waves, thermal part only (zero-temperature power "
            "taken out), and N e - 2")
    for beta in (0.0, 1.0, 2.0, 2.5, 3.0, 3.5, 4.0):
        fig = f"; Fig. 22 gives {stiffness_and_slope(T.FIG22[beta][0]):.3f}" if beta in T.FIG22 else ""
        log.say(f"    beta {beta}{fig}")
        for n in BASIC:
            if (n, beta) not in scan:
                continue
            r = scan[(n, beta)]
            vals, share = [], []
            for k in range(3):
                m, z = r["modes"][k], cold[n]["modes"][k]["power"]
                p, pe = m["power"]["mean"], math.hypot(m["power"]["error"], z["error"])
                excess = p - z["mean"]
                share.append(z["mean"] / p)
                k_th = m["K"] * p / excess * math.exp(-2 * beta) if excess > 3 * pe else None
                vals.append((k_th, k_th * pe / excess) if k_th else None)
            good = [v for v in vals if v]
            mean = f"{sum(v[0] for v in good) / 3:.3f}" if len(good) == 3 else "  -  "
            log.say(f"      {n:5d} tiles: " + " ".join(f"{v[0]:.3f}({v[1]:.3f})" if v else "   -   " for v in vals)
                    + f", mean {mean}; zero-temperature share of the power {min(share):.0%} to {max(share):.0%}; "
                    f"N e - 2 = {n * r['e']['mean'] - 2:.1f}")
    log.say("\n  '-': the measured power is not above the zero-temperature one by three standard errors.")
    log.say(f"\n{log.passed} of {log.passed + log.failed} lines pass.")
    log.save(ROOT / "docs" / "m5" / "logs" / "zero_temperature.log")


if __name__ == "__main__":
    main()
