"""M4: how long a run must be before the error tools give an error bar.

Series with a known correlation time (first-order autoregressive, tau_int = (1 + phi) / (2 (1 - phi)))
are fed to ``blocking`` and ``tau_int``. For every run length and correlation time: how often
blocking declares a plateau, how often the windowed sum reports its window, the reported error
over the true one, and how often the true mean lies within two reported errors.

Run:  python scripts/m4/plateau_calibration.py      (about 2 minutes)
Log:  docs/m4/logs/plateau_calibration.log
"""
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT  # noqa: E402
from src.sampler import errors  # noqa: E402

REPEATS = 200


def series(n, phi, seed):
    rng = random.Random(seed)
    x, out, scale = 0.0, [], math.sqrt(1 - phi * phi)
    for _ in range(n):
        x = phi * x + scale * rng.gauss(0, 1)
        out.append(x)
    return out


def main():
    lines = ["run length, correlation time, length/tau: plateau found | window found | error/true error "
             "(mean, smallest) | true mean within 2 errors"]
    for n in (1024, 4096, 16384):
        for tau in (0.5, 2.0, 8.0, 30.0, 200.0):
            phi = (2 * tau - 1) / (2 * tau + 1)
            plateau = window = cover = 0
            ratio = []
            for seed in range(REPEATS):
                data = series(n, phi, seed)
                b, t = errors.blocking(data), errors.tau_int(data)
                plateau += b["plateau"]
                window += t["ok"]
                error = max(b["error"], t["error"])
                ratio.append(error / math.sqrt(2 * tau / n))
                cover += abs(b["mean"]) < 2 * error
            lines.append(f"{n:6d} {tau:6.1f} {n / tau:8.0f}: {plateau / REPEATS:.2f} | {window / REPEATS:.2f} | "
                         f"{sum(ratio) / REPEATS:.2f}, {min(ratio):.2f} | {cover / REPEATS:.2f}")
            print(lines[-1], flush=True)
    (ROOT / "docs/m4/logs/plateau_calibration.log").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
