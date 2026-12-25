"""M8: how fast long phason waves relax in equilibrium, D(beta), and the stiffness K(beta) on the
long cell. Input of the linear wave theory (wave_theory.py); no criterion uses it.

For every temperature: independent chains on the 9,349-tile cell without a strip. After a burn-in the
amplitude of the four longest waves is recorded every few sweeps. K from the mean power,
2 A / (q^2 <power>) with the surface estimator of M2. The relaxation time of a wave is the integral of
its autocorrelation (window of six times the estimate), D = 1 / (tau q^2).

``python scripts/m8/wave_rates.py`` writes docs/m8/logs/wave_rates.json and .log.
"""
import json
import math
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts.m8 import common as C  # noqa: E402

BETAS = (0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0)
CHAINS = 8
EVERY, READINGS, BURN = 10, 5000, 8000       # sweeps; burn-in from the ideal tiling
MODES = ((0, 1), (0, 2), (1, 0), (1, -1), (1, 1))


def chain(job):
    beta, k = job
    f = C.FrontSampler(C.cell("w55").state, beta, seed=f"m8/rates/w55/b{beta:g}/{k}")
    qs = np.array([a * f._recip[0] + b * f._recip[1] for a, b in MODES])
    f.run(BURN)
    amp = np.zeros((READINGS, len(MODES), 2), dtype=complex)
    power = np.zeros(len(MODES))
    for r in range(READINGS):
        f.run(EVERY)
        h = f.perp()
        amp[r] = np.exp(-1j * (f.coord @ f._epar @ qs.T)).T @ (h - h.mean(axis=0)) / f.n
        if r % 50 == 49:
            power += np.array(f.surface_powers(list(qs)))
    return beta, amp, power / (READINGS // 50), [float(q @ q) for q in qs], f.area


def integrated_time(amps):
    """Integral of the autocorrelation in units of readings, from several chains of one mode
    (complex, two components), mean known to be zero."""
    n = len(amps[0])
    c = 0
    for x in amps:
        ft = np.fft.fft(x, 2 * n, axis=0)
        c = c + np.fft.ifft(np.abs(ft) ** 2, axis=0)[:n].real.sum(axis=1) / np.arange(n, 0, -1)
    c = c / c[0]
    tau = 1.0
    for w in range(1, n):
        tau += c[w]
        if w >= 6 * tau:
            break
    return tau - 0.5


def main():
    with Pool(4) as pool:
        done = pool.map(chain, [(b, k) for b in BETAS for k in range(CHAINS)], chunksize=1)
    out, lines = {}, ["K and D of the long waves, 9,349 tiles, waves " + " ".join(str(m) for m in MODES)]
    for b in BETAS:
        mine = [d for d in done if d[0] == b]
        q2, area = mine[0][3], mine[0][4]
        k_all = np.array([[2 * area / (q * p) for q, p in zip(q2, d[2])] for d in mine])
        inv = np.array([[q * p / (2 * area) for q, p in zip(q2, d[2])] for d in mine]).mean(axis=1)
        k_mean = 1 / inv.mean()
        k_err = inv.std(ddof=1) / math.sqrt(len(inv)) * k_mean ** 2
        groups = [mine[i::4] for i in range(4)]
        ds = np.array([[1 / (integrated_time([d[1][:, m] for d in g]) * EVERY * q2[m]) for m in range(len(MODES))] for g in groups])
        d_mean, d_err = ds.mean(), ds.mean(axis=1).std(ddof=1) / 2
        out[f"{b:g}"] = {"K": [float(k_mean), float(k_err)], "D": [float(d_mean), float(d_err)],
                         "K_by_wave": k_all.mean(axis=0).tolist(), "D_by_wave": ds.mean(axis=0).tolist()}
        lines.append(f"  beta {b:<4g} K {k_mean:8.3f}({k_err:.3f})   D {d_mean:.3f}({d_err:.3f}) edge^2 per sweep; D by wave "
                     + " ".join(f"{x:.3f}" for x in ds.mean(axis=0)))
        print(lines[-1], flush=True)
    C.LOGS.mkdir(parents=True, exist_ok=True)
    (C.LOGS / "wave_rates.json").write_text(json.dumps(out, indent=0))
    (C.LOGS / "wave_rates.log").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
