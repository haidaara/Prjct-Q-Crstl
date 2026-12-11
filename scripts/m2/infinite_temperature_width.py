"""Check of the M2 width and spectrum against the literature at infinite temperature.

Four-level model, every allowed flip accepted (uniform pick over the vertices, Tang and Jaric
Sec. VI A): this samples all four-level tilings of a cell with equal weight. Published for this
ensemble: K = 0.740 +/- 0.032 (Tang and Jaric Table I), so by their Eq. 2.30 the width
W2 = (1/N) sum |h~ - mean|^2 should grow as ln N / (2 pi K) = 0.2151 ln N (0.206 to 0.225).

For each cell: several independent chains from the generated cell, first fifth discarded,
W2 and the power of the four longest phason modes sampled at regular intervals. Errors: spread
of the chain means. Output: docs/m2/logs/infinite_temperature_width.json and a table on stdout.

Run: python scripts/m2/infinite_temperature_width.py [--quick | --large]   (--large adds the 3,571-tile cell)
"""
import json
import random
import sys
import time
from math import log, pi
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from src.lattice.approximant import make_approximant  # noqa: E402
from src.lattice.checks import hexagon_census  # noqa: E402
from src.measures.fourier import cell_area, phason_spectrum, stiffness_from_power  # noqa: E402
from src.measures.perp import perp_width  # noqa: E402
from src.measures.violations import violation_counts  # noqa: E402

CELLS = ((3, 2), (5, 3), (8, 5), (13, 8), (21, 13))
SEEDS = (11, 12, 13, 14)


def chain(args):
    p, q, seed, sweeps = args
    state = make_approximant(p, q)
    n = state.n_vertices
    rng = random.Random(seed)
    interval = max(1, n // 50)
    samples = sweeps // interval
    burn = samples // 5
    slots, flip, pick = state.slot_vert, state.flip, rng.randrange
    w2, energy, flippable, power = [], [], [], None
    start = time.time()
    for k in range(samples):
        for _ in range(interval * n):
            flip(slots[pick(n)])
        if k < burn:
            continue
        w2.append(perp_width(state)["W2"])
        energy.append(violation_counts(state)["single"] / n)
        flippable.append(hexagon_census(state)["hexagons"] / n)
        spectrum = phason_spectrum(state, 1)        # vertex sum: reads low above |q| = 0.5
        if power is None:
            power = {str(e["m"]): [e["q2"], 0.0] for e in spectrum}
        for e in spectrum:
            power[str(e["m"])][1] += e["power"]
    count = len(w2)
    half = count // 2
    return {"P": p, "Q": q, "N": n, "seed": seed, "sweeps": sweeps, "interval": interval,
            "samples": count, "W2": sum(w2) / count,
            "W2_first_half": sum(w2[:half]) / half, "W2_second_half": sum(w2[half:]) / (count - half),
            "energy_per_tile": sum(energy) / count, "flippable_fraction": sum(flippable) / count,
            "area": cell_area(state),
            "modes": {m: [q2, total / count] for m, (q2, total) in power.items()},
            "seconds": round(time.time() - start, 1)}


def mean_and_error(values):
    m = sum(values) / len(values)
    if len(values) < 2:
        return m, float("nan")
    var = sum((v - m) ** 2 for v in values) / (len(values) - 1)
    return m, (var / len(values)) ** 0.5


def main():
    quick = "--quick" in sys.argv
    tasks = []
    cells = CELLS[:3] if quick else CELLS if "--large" in sys.argv else CELLS[:4]
    for p, q in cells:
        n = make_approximant(p, q).n_vertices
        sweeps = max(2000, 3 * n) if quick else max(20000, (30 if n > 2000 else 60) * n)
        tasks += [(p, q, seed, sweeps) for seed in (SEEDS[:2] if quick else SEEDS)]
    tasks.sort(key=lambda t: -t[0])          # longest chains first
    cache = ROOT / "docs/m2/logs/chains"       # one file per finished chain: a stopped run resumes
    cache.mkdir(parents=True, exist_ok=True)
    name_of = lambda t: cache / f"P{t[0]}_Q{t[1]}_seed{t[2]}_sweeps{t[3]}.json"      # noqa: E731
    results = [json.loads(name_of(t).read_text()) for t in tasks if name_of(t).exists()]
    todo = [t for t in tasks if not name_of(t).exists()]
    with Pool(4) as pool:
        for result in pool.imap_unordered(chain, todo, chunksize=1):
            name_of((result["P"], result["Q"], result["seed"], result["sweeps"])).write_text(json.dumps(result))
            results.append(result)
    rows = []
    print(f"{'N':>5} {'chains':>6} {'sweeps':>7} {'W2':>8} {'+-':>7} {'halves':>15} {'e/tile':>7} "
          f"{'flippable':>9} {'K (vertex sum)':>18}")
    for p, q in sorted({(r["P"], r["Q"]) for r in results}, key=lambda c: c[0]):
        chains = [r for r in results if (r["P"], r["Q"]) == (p, q)]
        n = chains[0]["N"]
        w2, err = mean_and_error([c["W2"] for c in chains])
        first = sum(c["W2_first_half"] for c in chains) / len(chains)
        second = sum(c["W2_second_half"] for c in chains) / len(chains)
        ks = {}
        for m in chains[0]["modes"]:
            q2 = chains[0]["modes"][m][0]
            per_chain = [stiffness_from_power(q2, c["modes"][m][1], n, c["area"]) for c in chains]
            ks[m] = (q2,) + mean_and_error(per_chain)
        k_low = sorted(ks.values())[:2]
        k_mean = sum(k[1] for k in k_low) / len(k_low)
        energy = sum(c["energy_per_tile"] for c in chains) / len(chains)
        flippable = sum(c["flippable_fraction"] for c in chains) / len(chains)
        rows.append({"N": n, "chains": len(chains), "sweeps": chains[0]["sweeps"], "W2": w2, "W2_error": err,
                     "W2_first_half": first, "W2_second_half": second, "energy_per_tile": energy,
                     "flippable_fraction": flippable,
                     "K_by_mode": {m: {"q2": v[0], "K": v[1], "error": v[2]} for m, v in ks.items()}})
        print(f"{n:>5} {len(chains):>6} {chains[0]['sweeps']:>7} {w2:>8.4f} {err:>7.4f} "
              f"{first:>7.4f}/{second:<7.4f} {energy:>7.4f} {flippable:>9.4f} {k_mean:>18.3f}")
    # weighted straight line W2 = a + b ln N
    xs = [log(r["N"]) for r in rows]
    ys = [r["W2"] for r in rows]
    ws = [1 / max(r["W2_error"], 1e-4) ** 2 for r in rows]
    sw = sum(ws)
    xm = sum(w * x for w, x in zip(ws, xs)) / sw
    ym = sum(w * y for w, y in zip(ws, ys)) / sw
    sxx = sum(w * (x - xm) ** 2 for w, x in zip(ws, xs))
    slope = sum(w * (x - xm) * (y - ym) for w, x, y in zip(ws, xs, ys)) / sxx
    slope_error = (1 / sxx) ** 0.5
    k_fit = 1 / (2 * pi * slope)
    print(f"slope of W2 against ln N: {slope:.4f} +- {slope_error:.4f}   (published K = 0.740 +- 0.032 "
          f"gives 0.2151, range 0.206 to 0.225)")
    print(f"K from the slope: {k_fit:.3f} +- {k_fit * slope_error / slope:.3f}")
    out = {"cells": rows, "slope": slope, "slope_error": slope_error, "K_from_slope": k_fit,
           "chains": results, "quick": quick}
    name = "infinite_temperature_width_quick.json" if quick else "infinite_temperature_width.json"
    (ROOT / "docs/m2/logs" / name).write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
