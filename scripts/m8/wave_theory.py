"""M8: what a linear theory of phason waves says about the drift behind a front. No fitted number.

The displacement h of the tiling in perpendicular space relaxes as

    dh/dt = Gamma(y,t) [ d/dy K(y,t) dh/dy ] + sqrt(2 Gamma) noise,      Gamma = D / K,

with K and D of the local inverse temperature (wave_rates.py). This is the relaxation of Henley (1991,
Sec. 6.5) with a temperature that depends on place. Only the average over a row (no
variation along the front line) is followed: it is the drift from the seed. h = 0 at the strip.
The covariance of h between rows is carried forward exactly in time steps in which the profile is
held fixed. Beyond the last measured temperature K grows as exp(2 beta) and D stays.

The theory assumes that the cold tiling flows as in equilibrium. Where runs show more drift than this,
the drift is held by something else.

``python scripts/m8/wave_theory.py`` writes docs/m8/logs/wave_theory.json and .log.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts.m8 import common as C  # noqa: E402
from scripts.m8 import parts as P  # noqa: E402
from scripts.m8.exit_test import mean_err  # noqa: E402

ROWS = (6, 7, 8)          # 34 to 49 edge lengths from the seed line, as in part 4 of the exit test


class Waves:
    def __init__(self, rates, height, breadth, strip, step=1.0):
        self.b = np.array(sorted(float(x) for x in rates))
        self.lk = np.log([rates[f"{x:g}"]["K"][0] for x in self.b])
        self.ld = np.log([rates[f"{x:g}"]["D"][0] for x in self.b])
        n = int(round(height / step))
        self.dy = height / n
        y = np.arange(n) * self.dy
        self.dist = np.minimum(y, height - y)
        mid = y + self.dy / 2
        self.mid = np.minimum(mid, height - mid)
        self.free = np.nonzero(self.dist > strip)[0]
        self.weight = 1.0 / (breadth * self.dy)

    def stiffness(self, beta):
        last = self.b[-1]
        return np.exp(np.interp(beta, self.b, self.lk) + 2 * np.maximum(0.0, beta - last))

    def rate(self, beta):
        return np.exp(np.interp(beta, self.b, self.ld))

    def operator(self, beta):
        n = len(self.dist)
        k_bond = self.stiffness(beta(self.mid)) / self.dy ** 2
        here = beta(self.dist)
        gamma = self.rate(here) / self.stiffness(here)
        a = np.zeros((n, n))
        i = np.arange(n)
        j = (i + 1) % n
        a[i, i] -= k_bond
        a[j, j] -= k_bond
        a[i, j] += k_bond
        a[j, i] += k_bond
        f = self.free
        return gamma[f], a[np.ix_(f, f)]

    def equilibrium(self, beta):
        _, a = self.operator(beta)
        return -np.linalg.inv(a) * self.weight

    def carry(self, cov, beta_at, times):
        for t0, t1 in zip(times[:-1], times[1:]):
            gamma, a = self.operator(beta_at(0.5 * (t0 + t1)))
            r = np.sqrt(gamma)
            w, u = np.linalg.eigh(r[:, None] * a * r[None, :])
            e = np.exp(w * (t1 - t0))
            x = u.T @ (cov / r[:, None] / r[None, :]) @ u
            x = x * np.outer(e, e) + np.diag((1 - e ** 2) / -w) * self.weight
            cov = (u @ x @ u.T) * r[:, None] * r[None, :]
        return cov

    def drift2(self, cov, low, high):
        """Mean square of the drift averaged over the row low < y - strip <= high, two components."""
        d = self.dist[self.free]
        half = self.free < len(self.dist) / 2
        pick = np.nonzero(half & (d > C.STRIP + low) & (d <= C.STRIP + high))[0]
        return 2 * float(cov[np.ix_(pick, pick)].mean())


def final_drift(waves, height, v, w, cold, rows):
    beta_at = lambda t: (lambda d: cold * np.clip((C.STRIP - w + v * t + w - d) / w, 0.0, 1.0))  # noqa: E731
    cov = waves.equilibrium(lambda d: 0.0 * d)
    end = (height / 2 - (C.STRIP - w)) / v
    cov = waves.carry(cov, beta_at, np.linspace(0.0, end, 240))
    return [waves.drift2(cov, k * C.ROW, (k + 1) * C.ROW) for k in range(rows)]


def main():
    rates = json.loads((C.LOGS / "wave_rates.json").read_text())
    c = C.cell("w55")
    waves = Waves(rates, c.height, c.breadth, C.STRIP)
    out, lines = {}, ["Mean square drift of rows of width 5 from the seed, linear wave theory, front of ramp 10"]
    for cold in P.COLD:
        for v in (P.SLOWEST,) + P.SPEEDS:
            out[f"{cold:g}/{v:g}"] = d = final_drift(waves, c.height, v, P.RAMP, cold, c.rows)
            lines.append(f"  cold {cold:g} v {v:<6g} " + " ".join(f"{x:.4f}" for x in d))
            print(lines[-1], flush=True)
    if (C.LOGS / "results.json").exists():
        runs = json.loads((C.LOGS / "results.json").read_text())["order"]
        lines.append("rows 34 to 49 edge lengths from the seed line: production runs (mean, one standard error) against the theory")
        for cold in P.COLD:
            for v in P.SPEEDS:
                m, e = mean_err(runs[f"{cold:g}/{v:g}/front"]["drift"])
                t = float(np.mean([out[f"{cold:g}/{v:g}"][k] for k in ROWS]))
                lines.append(f"  cold {cold:g} v {v:<6g} runs {m:.3f}({e:.3f})  theory {t:.4f}  z {(m - t) / e:+.1f}")
                print(lines[-1], flush=True)
    hot = waves.equilibrium(lambda d: 0.0 * d)
    out["hot"] = [waves.drift2(hot, k * C.ROW, (k + 1) * C.ROW) for k in range(c.rows)]
    lines.append("  hot tiling, no front " + " ".join(f"{x:.4f}" for x in out["hot"]))
    if not math.isfinite(sum(sum(x) for x in out.values())):
        raise RuntimeError("The theory gave a number that is not finite.")
    (C.LOGS / "wave_theory.json").write_text(json.dumps(out, indent=0))
    (C.LOGS / "wave_theory.log").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
