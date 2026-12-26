"""Milestone 5's energies and specific heats beside those of the gates' own chains (reported, not a line).

Why: G35P gives 0.15908(2) for the energy per tile of 1,364 tiles at beta 1 and M5's record 0.15925(5), 3.3 of their errors apart, and the width differs in the
same direction. That was seen before this script was written. The question is whether it is chance or whether M5's scan lies high.

M5: value, error and degrees of freedom of the scan from gates/records/requote/m5.json (8 chains per point).
Gates: chains with other seeds and the same program ("plain", M5's reading interval, sweeps to drop and starts), at M5's own temperatures:
  G29 and G29P: 16 chains at each of 12 temperatures on 76, 199 and 521 tiles and at 5 temperatures on 1,364 tiles (step 0 of each group of five);
  G35P: 1,364 tiles at beta 1 and 3, the mean of the three compiled samplers (weights from their errors).
Every point gives z = (M5 - gate) / combined error with Student's law by Welch. If M5's scan is right the p values are spread evenly, about 1 in 100 lies below
0.01, and the mean of z is zero within 1 / sqrt(points). M5's chains of one number share their random numbers across points (G37 E), so its points are not wholly
independent and the law of the sum is only a guide.

Run:  python gates/diagnostics/m5_beside_gates.py        (reads stored chains only: data/gates/g29, g35p)
"""
import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "gates"), str(ROOT)]
import g29_fluctuation_response as G29  # noqa: E402
import g29p_thirteen_temperatures as G29P  # noqa: E402
from scipy.stats import chi2, t  # noqa: E402
from stage4_tools import heat_of, m5_times, mean_of, readings, run_jobs  # noqa: E402

RECORDS = ROOT / "gates" / "records"


def compare(a, da, na, b, db, nb):
    z, dof = (a - b) / np.hypot(da, db), (da**2 + db**2) ** 2 / (da**4 / na + db**4 / nb)
    return z, 2 * t.sf(abs(z), dof), dof


if __name__ == "__main__":
    m5 = {r["name"]: r for r in json.loads((RECORDS / "requote" / "m5.json").read_text())["rows"]}
    points = [(n, b) for n in G29P.CELLS for b in G29P.INNER] + [(1364, b) for b in G29.BETAS]
    jobs = [dict(tiles=n, centre=b, step=0, seed=s, samples=readings(n, b)) for n, b in points for s in range(16)]
    with Pool(2) as pool:
        got = run_jobs(pool, "g29", G29.chain, jobs)
    rows = []
    for n, b in points:
        xs, (slow, every, _, _) = [r["E"] for j, r in zip(jobs, got) if (j["tiles"], j["centre"]) == (n, b)], m5_times(n, b)
        e, c = mean_of(xs, f"{n} {b} E", slow / every).times(1 / n), heat_of(xs, b, n, f"{n} {b} c", slow / every)
        rows += [("G29", n, b, q, m5[f"M5 scan, {n} tiles, beta {b}: {name}"], m.value, m.error, 15) for q, name, m in (("E/N", "energy per tile", e), ("c", "specific heat", c))]
    for b, table in json.loads((RECORDS / "G35P.json").read_text())["tables"].items():
        for q, name in (("E/N", "energy per tile"), ("c", "specific heat"), ("W2", "width W2")):
            v, d = np.array([table[k][q][:2] for k in ("plain", "heat bath", "open rejection-free")]).T
            rows.append(("G35P", 1364, float(b), q, m5[f"M5 scan, 1364 tiles, beta {b}: {name}"], (v / d**2).sum() / (1 / d**2).sum(), (1 / d**2).sum() ** -0.5, 45))
    out = {}
    for source, n, b, q, r, v, d, dof in rows:
        z, p, nu = compare(r["new"], r["new_error"], r["dof"], v, d, dof)
        out.setdefault((source, q), []).append((z, p, n, b))
        print(f"{source:4s} {n:5d} tiles, beta {b:4.2f}, {q:3s}: M5 {r['new']:.6f}({r['new_error']:.6f}), gate {v:.6f}({d:.6f}), z {z:+.2f}, p {p:.3g} on {nu:.0f}" + (", M5 flagged: " + ", ".join(r["flags"]) if r["flags"] else ""))
    for (source, q), v in out.items():
        z, p = np.array([x[0] for x in v]), np.array([x[1] for x in v])
        print(f"{source}, {q}: {len(v)} points, mean z {z.mean():+.2f} (chance {len(v)**-0.5:.2f}), sum of z^2 {(z * z).sum():.1f} (normal law p {chi2.sf((z * z).sum(), len(v)):.3g}), "
              f"smallest p {p.min():.3g} (chance of one so small among {len(v)}: {1 - (1 - p.min()) ** len(v):.2g}), below 0.05: {(p < 0.05).sum()}")

    # what the value of 1,364 tiles at beta 1 does to M5's Section 3.2 (scripts/m5/exit_test.py, part4: the same formulas)
    from scripts.m5.analysis import cell_strain, wls

    def both(*vs):
        v, d = np.array(vs).T
        return (v / d**2).sum() / (1 / d**2).sum(), (1 / d**2).sum() ** -0.5
    own = {n: both(*[(v, d) for _, m, b, q, _, v, d, _ in rows if (m, b, q) == (n, 1.0, "E/N")]) for n in (76, 199, 521, 1364)}
    scan = {n: (r["new"], r["new_error"]) for n in (76, 199, 304, 521, 684, 796, 1364, 3571) for r in [m5[f"M5 scan, {n} tiles, beta 1.0: energy per tile"]]}
    cases = {"M5's values": scan, "1,364 tiles from the gates": {**scan, 1364: own[1364]},
             "M5 and the gates together": {**scan, **{n: both(scan[n], own[n]) for n in own}}}
    print(f"1,364 tiles, beta 1: gates together {own[1364][0]:.6f}({own[1364][1]:.6f})")
    for case, e in cases.items():
        fam = [(76, 0), (304, 0), (684, 0), (199, 1), (796, 1)]
        y, s = np.array([e[n] for n, _ in fam]).T
        a = np.array([[f == 0, f == 1, 1 / n] for n, f in fam], float) / s[:, None]
        cov = np.linalg.inv(a.T @ a)
        slope, slope_error = (cov @ a.T @ (y / s))[2], cov[2, 2] ** 0.5
        basic = (76, 199, 521, 1364, 3571)
        inf, err = [e[n][0] - slope / n for n in basic], [np.hypot(e[n][1], slope_error / n) for n in basic]
        fits = {k: wls([cell_strain(n) for n in basic], inf, err, powers=(0, p)) for k, p in (("quadratic", 2), ("linear", 1))}
        fits["1/N, three cells"] = wls([1 / n for n in basic[2:]], [e[n][0] for n in basic[2:]], [e[n][1] for n in basic[2:]])
        print(f"{case}: infinite size, zero strain: " + "; ".join(f"{k} {f[0][0]:.5f}({f[1][0]:.5f}), chi2 {f[2]:.1f} on {f[3]}, p {f[4]:.2g}" for k, f in fits.items()))
