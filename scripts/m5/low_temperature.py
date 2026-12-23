"""M5: the longest waves at low temperature, with the ideal cell's own power taken out.

Written AFTER the exit test of the scan was seen (11 December 2026), to understand its failed
line (slope of the width against ln N below Fig. 22 of Tang and Jaric from beta = 1.75 on).
It has no pass/fail line and changes no criterion.

The ideal tiling of a cell is not a flat surface: its perpendicular coordinate has a bounded
roughness (width about 0.83) and so a power at every wave vector. A measured power is this
static part plus the thermal part. Tang and Jaric take the static part out of the width
(p. 4541); here the same is done wave by wave:

    K_raw   = 2 A / (q^2 <P>)                  (as in the exit test)
    K_therm = 2 A / (q^2 (<P> - P_ideal))      (thermal part only)

and both are shown times exp(-2 beta), the scaling of Tang and Jaric's Fig. 22
(slope x exp(2 beta) = 1 / (2 pi K exp(-2 beta))).

  python scripts/m5/low_temperature.py        (needs the stored scan)
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts.m5.analysis import point  # noqa: E402
from scripts.m5.common import BASIC, N_MODES, ROOT, Log, start_state  # noqa: E402
from scripts.m5.production import chain_settings, load_times  # noqa: E402
from scripts.m5.targets import FIG22  # noqa: E402
from src.sampler.fast import FastSampler  # noqa: E402

CACHE = ROOT / "data" / "m5" / "exit_cache" / "scan_points.json"
BETAS = (0.0, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0)


def ideal_powers(tiles):
    s = FastSampler(start_state(tiles), 1.0)
    qs = [q for _, q in s.wavevectors(2)[:N_MODES]]
    return [float(p) for p in s.surface_powers(qs)], s.width()


def main():
    log = Log()
    log.say("M5: stiffness from the longest waves with the ideal cell's power taken out "
            "(analysis made after the exit test was seen; no criterion)")
    if CACHE.exists():
        scan = {(r["tiles"], r["beta"]): r for r in json.loads(CACHE.read_text())}
    else:
        times = load_times()
        scan = {(n, b): point([chain_settings(n, b, s, times) for s in range(8)])
                for n in BASIC for b in BETAS if (n, b) in times}
    ideal = {n: ideal_powers(n) for n in BASIC}
    log.say("\n  power of the ideal cell at its six longest waves (q^2 P / 2A = 1 / K of a static surface):")
    for n in BASIC:
        r = scan[(n, 0.0)]
        area = None
        row = []
        for k, m in enumerate(r["modes"]):
            area = 0.5 * m["K"] * m["q2"] * m["power"]["mean"]
            row.append(f"{ideal[n][0][k]:.3f}")
        log.say(f"    {n:5d} tiles: P_ideal = {' '.join(row)}; width {ideal[n][1]:.4f}; area {area:.1f}")
    for beta in BETAS:
        log.say(f"\n  beta {beta}: exp(-2 beta) x K, raw | thermal part only, three longest waves "
                f"and their mean; thermal mismatches N e - 2" +
                (f"; Fig. 22 gives 1/(2 pi x {FIG22[beta][0]:.3f}) = {1 / (2 * math.pi * FIG22[beta][0]):.3f}"
                 if beta in FIG22 else ""))
        for n in BASIC:
            if (n, beta) not in scan:
                continue
            r = scan[(n, beta)]
            raw, therm, share = [], [], []
            for k in range(3):
                m = r["modes"][k]
                p, pe = m["power"]["mean"], m["power"]["error"]
                area2 = m["K"] * m["q2"] * p                      # 2 A
                scale = math.exp(-2 * beta)
                raw.append(f"{m['K'] * scale:.3f}")
                excess = p - ideal[n][0][k]
                share.append(ideal[n][0][k] / p)
                therm.append((area2 / (m["q2"] * excess) * scale, area2 / (m["q2"] * excess) * scale * pe / excess)
                             if excess > 3 * pe else None)
            good = [t for t in therm if t]
            mean = (f"{sum(t[0] for t in good) / len(good):.3f}" if len(good) == 3 else "  -  ")
            log.say(f"    {n:5d} tiles: raw {' '.join(raw)} | thermal "
                    + " ".join(f"{t[0]:.3f}({t[1]:.3f})" if t else "   -   " for t in therm)
                    + f", mean {mean}; ideal share of the power {min(share):.0%} to {max(share):.0%}; "
                    f"N e - 2 = {n * r['e']['mean'] - 2:.1f}")
    log.say("\n  '-': the measured power is not above the ideal cell's by three standard errors.")
    log.save(ROOT / "docs" / "m5" / "logs" / "low_temperature.log")


if __name__ == "__main__":
    main()
