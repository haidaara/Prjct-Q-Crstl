"""G32P, reported and not a line: 521 tiles sampled at low temperature against the count up to E0 + 2 (gates/protocols/plan-gaps.md, 15:28 UTC, 25 December 2026).

The first two levels of 521 tiles are counted by flips only up to energy 4 (g32p_larger_counts.py). Such a count misses the states of the first level that
are reached only through energy 6: 16 of 5,754 on 76 tiles and 224 of 69,812 on 199 (0.28% and 0.32%; none on 29). So the law made from it is expected to lie
low by about 0.3% here too, and nothing is passed or failed.

Sampling as in G32 (g32_low_temperature.py, the same function): rejection-free sampler, beta = 5, 5.5 and 6, 32 chains, half of them from the half-turned
tiling, 100,000 sweeps dropped, 2^20 readings 4 sweeps apart, seeds "G32P-sample/521/<beta>/<k>"; error from the scatter of the 32 chain means, and the count of trusted chains.
Law: (<E> - E0) / x = 2 r1 + (4 r2 - 2 r1^2) x, x = exp(-2 beta), r1 = Omega_1 / Omega_0 from the count; r2 = Omega_2 / Omega_0 is not counted: r2 = s r1^2 / 2 with the
share s of 199 tiles, and beside it with s = 1 (independent excitations), so that its weight can be seen. Beside 521 tiles, the same quotient measured / law for 76
and 199 tiles from G32's stored means, with r1 counted up to energy 4 and up to energy 6.

Run:  python gates/g32p_sample.py [WORKERS]          (after g32p_larger_counts.py; adds "sample, reported" to gates/records/G32P.json)
"""
import json
import math
import sys
from multiprocessing import Pool

import g32_low_temperature as G
from common import RECORDS
from stage4_tools import add_to_record

BETAS = (5.0, 5.5, 6.0)


def law(r1, share, beta):
    x = math.exp(-2 * beta)
    return 2 * r1 + (2 * share - 2) * r1 * r1 * x


if __name__ == "__main__":
    old, new = (json.loads((RECORDS / f"{name}.json").read_text()) for name in ("G32", "G32P"))
    levels = {n: {top: old["counts"][f"{n} up to {top}"]["levels"] for top in (4, 6)} for n in (76, 199)}
    share = {n: v[6]["6"] / v[6]["2"] / (0.5 * (v[6]["4"] / v[6]["2"]) ** 2) for n, v in levels.items()}
    count = new["counts"]["521 up to 4"]
    if not count["complete"]:
        raise SystemExit("521 tiles: the count up to energy 4 is not complete, there is no law to compare with")
    r1 = count["levels"]["4"] / count["levels"]["2"]
    with Pool(int(sys.argv[1]) if len(sys.argv) > 1 else 2) as pool:
        got = G.measure(pool, [(521, b) for b in BETAS], G.READINGS, "G32P-sample")
    rows = []
    for n in (76, 199):
        for b in BETAS:
            e, de, trusted = old["table"][f"{n} {b}"]["first"]["E"]
            x = math.exp(-2 * b)
            laws = {f"count up to {top}": law(v["4"] / v["2"], share[n], b) for top, v in levels[n].items()}
            rows.append({"tiles": n, "beta": b, "measured": e / x, "error": de / x, "trusted": trusted, "law": laws})
    for b in BETAS:
        (e, de, trusted), x = got[(521, b)]["E"], math.exp(-2 * b)
        laws = {"count up to 4": law(r1, share[199], b), "count up to 4, independent excitations": law(r1, 1.0, b)}
        rows.append({"tiles": 521, "beta": b, "measured": e / x, "error": de / x, "trusted": trusted, "law": laws})
    print(f"521 tiles: Omega_0 {count['levels']['2']}, Omega_1 at least {count['levels']['4']}, r1 {r1:.3f}; share of r1^2 / 2 of the second level: "
          + ", ".join(f"{n}: {s:.3f}" for n, s in share.items()))
    for r in rows:
        print(f"  {r['tiles']} tiles, beta {r['beta']}: (<E> - E0) / x = {r['measured']:.3f} +- {r['error']:.3f}, {r['trusted']}/{G.CHAINS} chains trusted; "
              + "; ".join(f"law, {k}: {v:.3f}, measured / law {r['measured'] / v:.4f} +- {r['error'] / v:.4f}" for k, v in r["law"].items()))
    missing = {str(n): 1 - v[4]["4"] / v[6]["4"] for n, v in levels.items()}
    print("  share of the first level that a count up to energy 4 misses:", ", ".join(f"{n} tiles {m:.2%}" for n, m in missing.items()))
    add_to_record("G32P", **{"sample, reported": {"rows": rows, "share of r1^2 / 2": {str(n): s for n, s in share.items()}, "missed by a count up to energy 4": missing}})
