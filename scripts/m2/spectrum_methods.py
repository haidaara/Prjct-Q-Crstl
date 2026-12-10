"""Stiffness against wave vector at infinite temperature, by three estimators.

Jeong and Steinhardt (PRB 48, 9394 (1993), Sec. IV A) report that a plain sum over the
vertices gives the known 2D constants only for |p| < 0.5, and the interpolated surface
smeared with their kernel (Eq. 15) up to |p| of about 1.5. This script measures K(q) on one
cell with (a) the plain vertex sum, (b) the interpolated surface without smoothing, (c) the
interpolated surface with their kernel of radius 2. Published value for this ensemble
(four-level model, every allowed flip accepted): K = 0.740 +/- 0.032 (Tang and Jaric, Table I).

Run: python scripts/m2/spectrum_methods.py [P Q]      (default 13 8, the 1,364-tile cell)
"""
import json
import random
import sys
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from src.lattice.approximant import make_approximant  # noqa: E402
from src.measures.fourier import (cell_area, phason_spectrum, stiffness_from_power,  # noqa: E402
                                  stiffness_from_surface_power)

METHODS = (("vertices", None), ("surface", 0.0), ("surface", 2.0))
MAX_INDEX = 6


def chain(args):
    p, q, seed, sweeps = args
    state = make_approximant(p, q)
    n = state.n_vertices
    rng = random.Random(seed)
    interval = max(1, n // 50)
    samples = sweeps // interval
    burn = samples // 5
    totals = None
    count = 0
    for k in range(samples):
        for _ in range(interval * n):
            state.flip(state.slot_vert[rng.randrange(n)])
        if k < burn:
            continue
        spectra = [phason_spectrum(state, MAX_INDEX, method, radius if radius is not None else 2.0)
                   for method, radius in METHODS]
        if totals is None:
            totals = [[0.0] * len(spectra[0]) for _ in METHODS]
            q2 = [e["q2"] for e in spectra[0]]
        for a, spectrum in enumerate(spectra):
            for b, e in enumerate(spectrum):
                totals[a][b] += e["power"]
        count += 1
    return {"seed": seed, "N": n, "area": cell_area(state), "q2": q2,
            "power": [[x / count for x in row] for row in totals], "samples": count}


def main():
    p, q = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (13, 8)
    n = make_approximant(p, q).n_vertices
    sweeps = max(20000, 40 * n)
    with Pool(4) as pool:
        chains = pool.map(chain, [(p, q, seed, sweeps) for seed in (31, 32, 33, 34)])
    area, q2 = chains[0]["area"], chains[0]["q2"]
    edges = (0.0, 0.2, 0.35, 0.5, 0.75, 1.0, 1.5)
    print(f"cell of {n} tiles, {sweeps} sweeps x 4 chains, {chains[0]['samples']} samples each")
    print(f"{'|q| from':>8} {'to':>5} {'modes':>5} " + " ".join(f"{name:>22}" for name in
          ("K vertex sum", "K surface, no smoothing", "K surface, kernel r=2")))
    rows = []
    for low, high in zip(edges, edges[1:]):
        members = [k for k, value in enumerate(q2) if low <= value ** 0.5 < high]
        if not members:
            continue
        cells = []
        for a, (method, radius) in enumerate(METHODS):
            per_chain = []
            for c in chains:
                ks = [stiffness_from_power(q2[k], c["power"][a][k], n, area) if method == "vertices"
                      else stiffness_from_surface_power(q2[k], c["power"][a][k], area) for k in members]
                per_chain.append(sum(ks) / len(ks))
            mean = sum(per_chain) / len(per_chain)
            err = (sum((x - mean) ** 2 for x in per_chain) / (len(per_chain) - 1) / len(per_chain)) ** 0.5
            cells.append((mean, err))
        rows.append({"q_low": low, "q_high": high, "modes": len(members),
                     "K": {f"{m}_{r}": c for (m, r), c in zip(METHODS, cells)}})
        print(f"{low:>8.2f} {high:>5.2f} {len(members):>5} " + " ".join(f"{m:>14.3f} +- {e:<5.3f}" for m, e in cells))
    (ROOT / "docs/m2/logs" / f"spectrum_methods_{n}.json").write_text(json.dumps({"rows": rows, "chains": chains}, indent=1))


if __name__ == "__main__":
    main()
