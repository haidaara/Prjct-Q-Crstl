"""M5 exit test. Protocol and criteria: docs/m5/exit-test.md, Sec. 2, and scripts/m5/targets.py,
both committed before the first production chain.

  python scripts/m5/exit_test.py            all parts (the chains must be in the store:
                                            scripts/m5/production.py times, scan, small)
  python scripts/m5/exit_test.py 1 2        only these parts

Parts: 1 the compiled sampler against exact tables; 2 the 76-tile cell move by move;
3 the 29-tile cell: exact energy, specific heat and entropy; 4 beta = 1 on eight cells
(Fig. 17); 5 energy, specific heat and entropy against temperature (Eqs. 6.11, 6.12, Fig. 19,
Eq. 6.14); 6 phason fluctuations (Table I, Fig. 22); 7 equilibrium: starts, plateaus, numbers
of independent readings.
Log: docs/m5/logs/exit_test.log; numbers: docs/m5/logs/exit_test.json.
"""
import json
import math
import sys
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts.m5 import targets as T  # noqa: E402
from scripts.m5.analysis import (cell_strain, combine, point, simpson, simpson_weights, stiffness_and_slope,  # noqa: E402
                                 wls)
from scripts.m5.common import BASIC, ROOT, Log, start_state  # noqa: E402
from scripts.m5.production import (SMALL_BETAS, SUPERCELLS, chain_settings, load_times,  # noqa: E402
                                   points, small_settings, CHAINS)
from src.energy.matching_rules import MatchingRuleEnergy  # noqa: E402
from src.lattice.checks import full_check  # noqa: E402
from src.lattice.shift import state_key  # noqa: E402
from src.sampler.errors import pooled_chi2  # noqa: E402
from src.sampler.exact import list_states  # noqa: E402
from src.sampler.fast import FastSampler  # noqa: E402

ENERGY = MatchingRuleEnergy.four_level()
CACHE = ROOT / "data" / "m5" / "exit_cache"
# slowest relaxation time of the exact table in sweeps (M4 exit test, part 4)
RELAXATION = {(11, 0.5): 2.18, (11, 1.0): 4.16, (11, 2.0): 27.64, (11, 3.0): 202.05,
              (29, 0.5): 2.78, (29, 1.0): 3.17, (29, 2.0): 17.37, (29, 3.0): 124.60}
RESULTS = {}


def cached(name, function, *args):
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / f"{name}.json"
    if path.exists():
        return json.loads(path.read_text())
    out = function(*args)
    path.write_text(json.dumps(out))
    return out


def z_text(values):
    return f"rms {math.sqrt(sum(v * v for v in values) / len(values)):.2f}, largest {max(abs(v) for v in values):.2f}"


# ------------------------------------------------------------------ part 1
def moves_job(args):
    tiles, lo, hi = args
    listing = list_states(start_state(tiles), ENERGY)
    bad = moves = 0
    for i in range(lo, min(hi, len(listing))):
        sampler = FastSampler(listing.state(i), 1.0)
        got = Counter()
        ok = sampler.energy == listing.energies[i]
        for slot in range(sampler.n):
            delta = sampler.flip_cost(slot)
            if isinstance(delta, str):
                continue
            snap = sampler.snapshot()
            sampler.flip(slot)
            target = listing.index.get(state_key(sampler.to_state()))
            ok = ok and target is not None and sampler.energy == listing.energies[target]
            got[(target, delta)] += 1
            sampler.restore(snap)
        moves += sum(got.values())
        bad += not (ok and got == Counter(listing.moves[i]))
    return bad, moves


def histogram_job(args):
    tiles, beta, seed, samples = args
    listing = list_states(start_state(tiles), ENERGY)
    every = max(1, math.ceil(5 * RELAXATION[(tiles, beta)]))
    sampler = FastSampler(start_state(tiles, turned=bool(seed % 2)), beta, seed=("m5-exit-1", tiles, beta, seed))
    sampler.run(20 * every)
    counts = [0] * len(listing)
    for _ in range(samples):
        sampler.run(every)
        counts[listing.index[state_key(sampler.to_state())]] += 1
    expected = [samples * p for p in listing.probabilities(beta)]
    chi2, dof, p = pooled_chi2(counts, expected)
    levels = Counter()
    for c, e in zip(counts, listing.energies):
        levels[e] += c
    return {"tiles": tiles, "beta": beta, "seed": seed, "samples": samples, "every": every,
            "chi2": chi2, "dof": dof, "p": p, "states_seen": sum(c > 0 for c in counts),
            "states": len(listing)}


def part1(log, pool):
    log.say("\nPart 1. The compiled sampler against the exact tables of the 11- and 29-tile cells")

    def all_moves():
        jobs = [(11, 0, 20)] + [(29, lo, lo + 434) for lo in range(0, 13888, 434)]
        rows = pool.map(moves_job, jobs)
        return {"bad11": rows[0][0], "moves11": rows[0][1], "bad29": sum(r[0] for r in rows[1:]),
                "moves29": sum(r[1] for r in rows[1:])}

    m = cached("part1_moves", all_moves)
    log.line("11-tile cell: from each of the 20 states the compiled code makes the same moves, to the same "
             "states at the same energy change, as the M1 core with the M3 energy", m["bad11"] == 0,
             f"{m['moves11']} moves")
    log.line("29-tile cell: the same for all 13,888 states", m["bad29"] == 0, f"{m['moves29']} moves")

    def histograms():
        jobs = [(tiles, beta, seed, 200_000 if tiles == 29 else 100_000)
                for tiles in (11, 29) for beta in (0.5, 1.0, 2.0, 3.0) for seed in (0, 1)]
        return pool.map(histogram_job, jobs, chunksize=1)

    rows = cached("part1_histograms", histograms)
    for r in rows:
        log.say(f"    {r['tiles']} tiles, beta {r['beta']}, start {'turned' if r['seed'] % 2 else 'ideal'}: "
                f"{r['samples']} states read {r['every']} sweeps apart, {r['states_seen']} of {r['states']} "
                f"seen; chi2 {r['chi2']:.1f} on {r['dof']} degrees of freedom, p = {r['p']:.3f}")
    ps = [r["p"] for r in rows]
    log.line("histogram of visited states against the exact Boltzmann weights: every p above 0.001 and at most "
             "three of sixteen below 0.05", min(ps) > 0.001 and sum(p < 0.05 for p in ps) <= 3,
             f"smallest p {min(ps):.4f}, {sum(p < 0.05 for p in ps)} below 0.05")
    RESULTS["part1"] = {"moves": m, "histograms": rows}


# ------------------------------------------------------------------ part 2
def part2(log, pool):
    log.say("\nPart 2. The 76-tile cell followed move by move")

    def follow():
        out = {}
        for beta in (1.0, 0.0, 3.0):
            mirror = start_state(76).copy()
            sampler = FastSampler(mirror, beta, seed=("m5-exit-2", beta))
            energy = ENERGY.total(mirror)
            accepted = seam = bad = 0
            deltas = Counter()
            for _ in range(20_000):
                before, e0, done = sampler.coord.copy(), sampler.energy, sampler.counts["ACCEPTED"]
                sampler.run_attempts(1)
                if sampler.counts["ACCEPTED"] == done:
                    bad += not (sampler.coord == before).all() or sampler.energy != e0
                    continue
                changed = np.nonzero((sampler.coord != before).any(axis=1))[0]
                if len(changed) != 1:
                    bad += 1
                    continue
                old = tuple(int(v) for v in before[changed[0]])
                cost = ENERGY.flip_delta(mirror, old)
                status, new = mirror.flip(old)
                raw = tuple(int(v) for v in sampler.coord[changed[0]])
                seam += mirror.canonical(raw) != raw
                energy += cost
                accepted += 1
                deltas[int(cost)] += 1
                bad += not (status.name == "DONE" and mirror.canonical(raw) == new
                            and sampler.energy == energy == e0 + cost)
                if accepted % 500 == 0:
                    full_check(mirror)
                    bad += ENERGY.total(mirror) != energy or state_key(mirror) != state_key(sampler.to_state())
            full_check(mirror)
            bad += ENERGY.total(mirror) != sampler.energy or state_key(mirror) != state_key(sampler.to_state())
            out[str(beta)] = {"accepted": accepted, "seam": seam, "bad": bad,
                              "deltas": {str(k): v for k, v in sorted(deltas.items())}}
        cold = []
        for seed in range(20):
            s = FastSampler(start_state(76), 0.0, seed=("m5-exit-2-quench", seed))
            s.run(200)
            hot = s.energy
            s.set_beta(math.inf)
            s.run(5000)
            cold.append((hot, s.energy))
        out["quench"] = cold
        return out

    r = cached("part2_follow", follow)
    for beta in ("1.0", "0.0", "3.0"):
        row = r[beta]
        log.line(f"beta {beta}: every one of 20,000 attempts leaves the compiled state and a copy moved by the "
                 f"M1 core in the same state with the same energy; refused attempts change nothing",
                 row["bad"] == 0 and row["seam"] > 0,
                 f"{row['accepted']} accepted moves, {row['seam']} with a centre that crosses the seam of the "
                 f"cell, energy changes {row['deltas']}")
    ideal = ENERGY.total(start_state(76))
    finals = [c[1] for c in r["quench"]]
    log.line("the lowest state has energy 2: the ideal cell has 2, and 20 quenches from random tilings "
             "(5,000 sweeps at zero temperature) never go below 2", ideal == 2 and min(finals) >= 2,
             f"ideal {ideal}; random tilings had {min(c[0] for c in r['quench'])} to "
             f"{max(c[0] for c in r['quench'])}; after the quench {dict(sorted(Counter(finals).items()))}")
    RESULTS["part2"] = r


# ------------------------------------------------------------------ part 3
def small_points():
    out = {}
    settings = small_settings()
    for beta in SMALL_BETAS:
        out[beta] = point([s for s in settings if s["beta"] == beta])
    return out


def part3(log, pool):
    log.say("\nPart 3. The 29-tile cell at full precision: energy, specific heat, entropy")
    listing = list_states(start_state(29), ENERGY)
    pts = small_points()
    ze, zc, rows = [], [], []
    for beta in SMALL_BETAS:
        p = pts[beta]
        e_exact = listing.mean_energy(beta) / 29
        c_exact = beta * beta * listing.energy_variance(beta) / 29
        z1 = (p["e"]["mean"] - e_exact) / p["e"]["error"]
        z2 = (p["c"]["mean"] - c_exact) / p["c"]["error"] if p["c"]["error"] > 0 else 0.0
        if beta > 0:
            zc.append(z2)
        ze.append(z1)
        rows.append({"beta": beta, "e": p["e"]["mean"], "e_error": p["e"]["error"], "e_exact": e_exact,
                     "c": p["c"]["mean"], "c_error": p["c"]["error"], "c_exact": c_exact,
                     "trusted": p["e"]["trusted"], "Q": p["e"]["Q"]})
        log.say(f"    beta {beta:<4}: e = {p['e']['mean']:.6f}({p['e']['error']:.6f}) exact {e_exact:.6f} "
                f"z {z1:+.2f}; c = {p['c']['mean']:.5f}({p['c']['error']:.5f}) exact {c_exact:.5f} z {z2:+.2f}; "
                f"plateau in {p['e']['n_trusted']} of 8 chains, Q = {p['e']['Q']:.2f}")
    log.line("energy per tile agrees with the exact one at all sixteen temperatures: rms z below 1.5, "
             "largest below 3.5", math.sqrt(sum(z * z for z in ze) / len(ze)) < 1.5 and max(map(abs, ze)) < 3.5,
             z_text(ze))
    log.line("specific heat agrees with the exact one: rms z below 1.5, largest below 3.5",
             math.sqrt(sum(z * z for z in zc) / len(zc)) < 1.5 and max(map(abs, zc)) < 3.5, z_text(zc))
    one = next(r for r in rows if r["beta"] == 1.0)
    log.line("the two exact targets of the plan at beta = 1: 0.146506 and 0.11989, each within 3 standard errors",
             abs(one["e"] - T.CELL29_ENERGY_BETA1) < 3 * one["e_error"] + 5e-7
             and abs(one["c"] - T.CELL29_SPECIFIC_HEAT_BETA1) < 3 * one["c_error"] + 5e-6,
             f"e = {one['e']:.6f}({one['e_error']:.6f}), c = {one['c']:.5f}({one['c_error']:.5f})")
    log.line("every energy of this part comes from chains with a plateau (at least six of eight)",
             all(r["trusted"] for r in rows), f"{sum(r['trusted'] for r in rows)} of {len(rows)} points")
    # entropy difference by integrating the energy above the lowest level
    e0 = 2 / 29
    measured, sigma, exact_curve = entropy_integral({r["beta"]: (r["e"] - e0, r["e_error"]) for r in rows},
                                                    tail="gap")
    quad_exact, _, _ = entropy_integral({b: (listing.mean_energy(b) / 29 - e0, 0.0) for b in SMALL_BETAS}, tail="gap")
    target = T.CELL29_ENTROPY_DIFFERENCE
    log.line("entropy difference between infinite and zero temperature from the integral of the measured energy "
             "above the lowest level: within 3 standard errors of the same sum over the exact energies",
             abs(measured - quad_exact) < 3 * sigma, f"{measured:.5f}({sigma:.5f}) against {quad_exact:.5f}")
    log.line("the sum itself (Simpson's rule on the grid of Tang and Jaric, tail from the gap of 2) gives "
             "ln(13888/32)/29 = 0.2094 to 0.001", abs(quad_exact - target) < 0.001,
             f"{quad_exact:.5f} against {target:.5f}")
    RESULTS["part3"] = {"rows": rows, "entropy": [measured, sigma, quad_exact, target]}


def entropy_integral(values, tail):
    """Integral over beta from 0 to infinity of the energy per tile (above its lowest level).

    ``values``: {beta: (energy, error)} on the grid 0 (0.25) 2.5 (0.5) 4 and, if present,
    4 (1) 6. Simpson's rule on each stretch. Tail beyond the last point B: "gap": e(B) / 2
    (one level at a gap of 2 above the lowest); "fit": e(B) (B + 1/2 - a/2) / (2 B - a) with
    a = 1.3838, the form of Tang and Jaric's Eq. 6.11. Returns (integral, error, last beta).
    """
    total, var = 0.0, 0.0
    stretches = [([0.25 * k for k in range(11)], 0.25), ([2.5, 3.0, 3.5, 4.0], 0.5)]
    if 6.0 in values:
        stretches.append(([4.0, 5.0, 6.0], 1.0))
    weights = Counter()
    for grid, h in stretches:
        for b, w in zip(grid, simpson_weights(len(grid) - 1, h)):
            weights[b] += w
    last = stretches[-1][0][-1]
    weights[last] += 0.5 if tail == "gap" else (last + 0.5 - 1.3838 / 2) / (2 * last - 1.3838)
    for b, w in weights.items():
        total += w * values[b][0]
        var += (w * values[b][1]) ** 2
    return total, math.sqrt(var), last


# ------------------------------------------------------------------ parts 4 to 7: the scan
_SCAN = None


def scan_points(pool):
    """{(tiles, beta): point} for the whole scan, analysed in parallel and cached."""
    global _SCAN
    if _SCAN is None:
        times = load_times()
        jobs = [[chain_settings(n, b, seed, times) for seed in range(CHAINS)] for n, b in points()]
        CACHE.mkdir(parents=True, exist_ok=True)
        path = CACHE / "scan_points.json"
        if path.exists():
            rows = json.loads(path.read_text())
        else:
            rows = pool.map(point, jobs, chunksize=1)
            path.write_text(json.dumps(rows))
        _SCAN = {(r["tiles"], r["beta"]): r for r in rows}
    return _SCAN


def ideal_width(tiles):
    return FastSampler(start_state(tiles), 1.0).width()


def part4(log, pool):
    log.say("\nPart 4. Energy per tile at beta = 1 on eight cells against Fig. 17 of Tang and Jaric")
    scan = scan_points(pool)
    cells = list(BASIC) + list(SUPERCELLS)
    e = {n: scan[(n, 1.0)]["e"] for n in cells}
    worst = 0.0
    for n in sorted(cells):
        tol = 2 * math.sqrt(T.FIG17_ERROR ** 2 + T.FIG17_READING ** 2 + e[n]["error"] ** 2)
        diff = e[n]["mean"] - T.FIG17[n]
        worst = max(worst, abs(diff) / tol)
        log.line(f"{n} tiles: within two combined errors of the figure (their bar 0.001, reading 0.0005, ours)",
                 abs(diff) <= tol and e[n]["trusted"],
                 f"{e[n]['mean']:.5f}({e[n]['error']:.5f}) against {T.FIG17[n]:.4f}: {diff:+.5f}, allowed {tol:.5f}; "
                 f"plateau in {e[n]['n_trusted']} of 8 chains, Q = {e[n]['Q']:.2f}, lowest energy seen "
                 f"{scan[(n, 1.0)]['min_energy']:.0f}")
    # common slope along the two lines of equal strain
    fam = [(76, 0), (304, 0), (684, 0), (199, 1), (796, 1)]
    a = np.array([[1.0 if f == 0 else 0.0, 1.0 if f == 1 else 0.0, 1.0 / n] for n, f in fam])
    y = np.array([e[n]["mean"] for n, _ in fam])
    s = np.array([e[n]["error"] for n, _ in fam])
    cov = np.linalg.inv((a / s[:, None]).T @ (a / s[:, None]))
    par = cov @ (a / s[:, None]).T @ (y / s)
    chi2 = float((((a @ par) - y) ** 2 / s ** 2).sum())
    err = np.sqrt(np.diag(cov))
    slope76 = wls([1 / 76, 1 / 304, 1 / 684], [e[n]["mean"] for n in (76, 304, 684)],
                  [e[n]["error"] for n in (76, 304, 684)])
    slope199 = (e[199]["mean"] - e[796]["mean"]) / (1 / 199 - 1 / 796)
    slope199_err = math.hypot(e[199]["error"], e[796]["error"]) / (1 / 199 - 1 / 796)
    log.say(f"    lines of equal strain: 76 family intercept {slope76[0][0]:.5f}({slope76[1][0]:.5f}), slope "
            f"{slope76[0][1]:.3f}({slope76[1][1]:.3f}), chi2 {slope76[2]:.1f} on 1; 199 family slope "
            f"{slope199:.3f}({slope199_err:.3f}); figure: about {T.FIG17_SLOPE} for both")
    log.say(f"    common slope {par[2]:.3f}({err[2]:.3f}); intercepts {par[0]:.5f}({err[0]:.5f}) and "
            f"{par[1]:.5f}({err[1]:.5f}); chi2 {chi2:.1f} on 2 degrees of freedom")
    log.line("the two lines of equal strain are parallel within 3 standard errors (their p. 4540)",
             abs(slope76[0][1] - slope199) < 3 * math.hypot(slope76[1][1], slope199_err),
             f"difference {slope76[0][1] - slope199:+.3f}({math.hypot(slope76[1][1], slope199_err):.3f})")
    log.line("the intercept is larger at larger strain (76 family above 199 family)", par[0] > par[1],
             f"{par[0] - par[1]:+.5f}")
    # to zero strain: value at infinite size for the strain of each basic cell, then against strain
    strain = {n: cell_strain(n) for n in BASIC}
    inf = {n: e[n]["mean"] - par[2] / n for n in BASIC}
    inf_err = {n: math.hypot(e[n]["error"], err[2] / n) for n in BASIC}
    fits = {}
    for name, power in (("quadratic", 2), ("linear", 1)):
        f = wls([strain[n] for n in BASIC], [inf[n] for n in BASIC], [inf_err[n] for n in BASIC], powers=(0, power))
        fits[name] = f
        log.say(f"    to zero strain, {name} in the strain: e = {f[0][0]:.5f}({f[1][0]:.5f}), chi2 {f[2]:.1f} "
                f"on {f[3]} degrees of freedom (p = {f[4]:.3f})")
    direct = wls([1 / n for n in (521, 1364, 3571)], [e[n]["mean"] for n in (521, 1364, 3571)],
                 [e[n]["error"] for n in (521, 1364, 3571)])
    log.say(f"    straight line in 1/N through the three largest basic cells: {direct[0][0]:.5f}({direct[1][0]:.5f}), "
            f"slope {direct[0][1]:.3f}({direct[1][1]:.3f})")
    best = fits["quadratic"]
    log.line("infinite size and zero strain (quadratic form, fixed beforehand): within 0.001 plus two of our "
             "standard errors of 0.1600 (Eqs. 6.11 and 6.12)",
             abs(best[0][0] - 0.1600) <= 0.001 + 2 * best[1][0],
             f"{best[0][0]:.5f}({best[1][0]:.5f}); spread between the three estimates "
             f"{max(best[0][0], fits['linear'][0][0], direct[0][0]) - min(best[0][0], fits['linear'][0][0], direct[0][0]):.5f}")
    RESULTS["part4"] = {"e": {n: [e[n]["mean"], e[n]["error"]] for n in cells}, "common": [list(par), list(err), chi2],
                        "strain": strain, "zero_strain": {k: [float(v[0][0]), float(v[1][0]), v[2]] for k, v in fits.items()},
                        "direct": [float(direct[0][0]), float(direct[1][0])]}


def extrapolate(scan, beta, key="e", cells=(199, 521, 1364, 3571)):
    cells = [n for n in cells if (n, beta) in scan]
    return wls([1 / n for n in cells], [scan[(n, beta)][key]["mean"] for n in cells],
               [scan[(n, beta)][key]["error"] for n in cells]), cells


def part5(log, pool):
    log.say("\nPart 5. Energy, specific heat and entropy against temperature")
    scan = scan_points(pool)
    curve, rows = {}, []
    for beta in T.BETAS:
        fit, cells = extrapolate(scan, beta)
        with76, _ = extrapolate(scan, beta, cells=BASIC)
        e_inf, e_err = float(fit[0][0]), float(fit[1][0])
        curve[beta] = (e_inf, e_err)
        published = T.published_energy(beta)
        big = max(n for n in BASIC if (n, beta) in scan)
        c = scan[(big, beta)]["c"]
        rows.append({"beta": beta, "e_inf": e_inf, "e_err": e_err, "published": published, "chi2": fit[2],
                     "dof": fit[3], "slope": float(fit[0][1]), "with76": float(with76[0][0]), "c": c["mean"],
                     "c_err": c["error"], "c_cell": big, "cells": cells,
                     "e_cells": {n: [scan[(n, beta)]["e"]["mean"], scan[(n, beta)]["e"]["error"]]
                                 for n in BASIC if (n, beta) in scan}})
        log.say(f"    beta {beta:<4}: e(infinite) = {e_inf:.5f}({e_err:.5f}) [line in 1/N through {cells}, chi2 "
                f"{fit[2]:.1f} on {fit[3]}; with 76: {with76[0][0]:.5f}], published fit {published:.5f}, "
                f"difference {e_inf - published:+.5f}; c({big}) = {c['mean']:.4f}({c['error']:.4f})")
    upto3 = [r for r in rows if r["beta"] <= 3.0]
    worst = max(upto3, key=lambda r: abs(r["e_inf"] - r["published"]))
    log.line("energy per tile at infinite size agrees with Eq. 6.12 (beta < 1) and Eq. 6.11 (beta >= 1) to "
             "0.0015 at each of the twelve temperatures from beta = 0 to 3",
             all(abs(r["e_inf"] - r["published"]) <= 0.0015 for r in upto3),
             f"largest difference {worst['e_inf'] - worst['published']:+.5f} at beta {worst['beta']}")
    zs = []
    for r in rows:
        if r["beta"] in T.FIG19:
            value, bar = T.FIG19[r["beta"]]
            tol = 2 * math.sqrt(bar ** 2 + T.FIG19_READING ** 2 + r["c_err"] ** 2)
            r["c_fig"], r["c_ok"] = value, abs(r["c"] - value) <= tol
            zs.append((r["beta"], r["c"] - value, tol))
    log.line("specific heat of the largest cell agrees with every point of Fig. 19 within two combined errors "
             "(their bar, reading 0.003, ours)", all(abs(d) <= tol for _, d, tol in zs),
             "; ".join(f"{b}: {d:+.4f} of {tol:.4f}" for b, d, tol in zs))
    peak = max(rows, key=lambda r: r["c"])
    log.say(f"    largest specific heat on the grid: {peak['c']:.4f}({peak['c_err']:.4f}) at beta {peak['beta']} "
            f"(their fit: 0.268 at 1.91)")
    s, s_err, _ = entropy_integral(curve, tail="fit")
    log.line("entropy per tile at infinite temperature, the integral of the energy at infinite size: within "
             "two combined errors of 0.393(2) (Eq. 6.14)",
             abs(s - T.ENTROPY) <= 2 * math.hypot(T.ENTROPY_ERROR, s_err), f"{s:.4f}({s_err:.4f})")
    log.line("every energy used here comes from chains with a plateau",
             all(scan[(n, b)]["e"]["trusted"] for (n, b) in scan),
             f"{sum(scan[k]['e']['trusted'] for k in scan)} of {len(scan)} points")
    RESULTS["part5"] = {"rows": rows, "entropy": [s, s_err]}


def part6(log, pool):
    log.say("\nPart 6. Phason fluctuations: width against size, stiffness")
    scan = scan_points(pool)
    w0 = {n: ideal_width(n) for n in BASIC}
    log.say("    width of the ideal cell (the zero-temperature value that Tang and Jaric subtract, p. 4541): "
            + ", ".join(f"{n}: {w0[n]:.4f}" for n in BASIC))
    rows = []
    for beta in T.BETAS:
        cells = [n for n in BASIC if (n, beta) in scan]
        x = [math.log(n) for n in cells]
        w = [scan[(n, beta)]["W2"] for n in cells]
        fit = wls(x, [v["mean"] - w0[n] for v, n in zip(w, cells)], [v["error"] for v in w])
        raw = wls(x, [v["mean"] for v in w], [v["error"] for v in w])
        big3 = wls(x[-3:], [v["mean"] - w0[n] for v, n in zip(w[-3:], cells[-3:])], [v["error"] for v in w[-3:]])
        slope, err = float(fit[0][1]), float(fit[1][1])
        ks = {}
        for n in cells:
            modes = scan[(n, beta)]["modes"]
            ks[n] = [(m["q2"], m["K"], m["K_error"]) for m in modes]
        longest = scan[(cells[-1], beta)]["modes"][0]
        row = {"beta": beta, "slope": slope, "slope_err": err, "chi2": fit[2], "dof": fit[3],
               "raw_slope": float(raw[0][1]), "raw_err": float(raw[1][1]), "big3": float(big3[0][1]),
               "big3_err": float(big3[1][1]), "scaled": slope * math.exp(2 * beta),
               "scaled_err": err * math.exp(2 * beta), "W2": {n: [v["mean"], v["error"]] for n, v in zip(cells, w)},
               "trusted": all(v["trusted"] for v in w), "K_modes": ks,
               "K_longest": [cells[-1], longest["K"], longest["K_error"]]}
        rows.append(row)
        log.say(f"    beta {beta:<4}: slope of W2 - W2(ideal) against ln N = {slope:.4f}({err:.4f}) [chi2 {fit[2]:.1f} "
                f"on {fit[3]}; without the subtraction {raw[0][1]:.4f}; three largest cells {big3[0][1]:.4f}"
                f"({big3[1][1]:.4f})]; times exp(2 beta): {row['scaled']:.3f}({row['scaled_err']:.3f}); K of the "
                f"longest wave on {cells[-1]} tiles: {longest['K']:.3f}({longest['K_error']:.3f})")
    zero = rows[0]
    published_slope = stiffness_and_slope(T.K_INFINITE)
    published_err = published_slope * T.K_INFINITE_ERROR / T.K_INFINITE
    log.line("infinite temperature: slope within two combined errors of 1/(2 pi K), K = 0.740(32) (Table I)",
             abs(zero["slope"] - published_slope) <= 2 * math.hypot(published_err, zero["slope_err"]),
             f"{zero['slope']:.4f}({zero['slope_err']:.4f}) against {published_slope:.4f}({published_err:.4f}); "
             f"K = {stiffness_and_slope(zero['slope']):.3f}")
    checks = []
    for r in rows:
        if r["beta"] in T.FIG22:
            value, bar = T.FIG22[r["beta"]]
            tol = 2 * math.sqrt(bar ** 2 + T.FIG22_READING ** 2 + r["scaled_err"] ** 2)
            checks.append((r["beta"], r["scaled"] - value, tol))
    log.line("slope times exp(2 beta) agrees with every point of Fig. 22 within two combined errors (their "
             "bar, reading 0.01, ours)", all(abs(d) <= tol for _, d, tol in checks),
             "; ".join(f"{b}: {d:+.3f} of {tol:.3f}" for b, d, tol in checks))
    log.line("every width used here comes from chains with a plateau", all(r["trusted"] for r in rows),
             f"{sum(r['trusted'] for r in rows)} of {len(rows)} temperatures")
    cold = [r for r in rows if r["beta"] >= 2.5]
    log.say("    the question between Tang and Jaric (no ordered phase above zero temperature) and Strandburg "
            "and Dressel (ordered below T = 0.5, beta = 2): does the width still grow with the size there?")
    for r in cold:
        log.say(f"      beta {r['beta']}: slope {r['slope']:.5f}({r['slope_err']:.5f}), "
                f"{r['slope'] / r['slope_err']:.1f} standard errors above zero; W2: "
                + ", ".join(f"{n}: {v[0]:.4f}({v[1]:.4f})" for n, v in r["W2"].items()))
    RESULTS["part6"] = {"rows": rows, "ideal_width": w0}


def part7(log, pool):
    log.say("\nPart 7. Equilibrium: independent starts, plateaus, numbers of independent readings")
    scan = scan_points(pool)
    z = {"e": [], "W2": []}
    for key, p in scan.items():
        for q in z:
            g = p[q]["groups"]
            if "cold" in g and "random" in g:
                z[q].append(((g["cold"][0] - g["random"][0]) / math.hypot(g["cold"][1], g["random"][1]), key))
    for q, name in (("e", "energy"), ("W2", "width")):
        values = [v for v, _ in z[q]]
        worst = max(z[q], key=lambda t: abs(t[0]))
        log.line(f"{name}: chains started from the lowest energy (heating) and from a random tiling (cooling) "
                 f"agree at every point: rms z below 1.3, largest below 4",
                 math.sqrt(sum(v * v for v in values) / len(values)) < 1.3 and max(map(abs, values)) < 4,
                 f"{len(values)} points, {z_text(values)} (at {worst[1]})")
    quantities = [("e", lambda p: p["e"]), ("W2", lambda p: p["W2"]),
                  ("longest wave", lambda p: p["modes"][0]["power"])]
    for name, get in quantities:
        rows = [get(p) for p in scan.values()]
        low_q = sum(r["Q"] < 0.01 for r in rows)
        untrusted = [k for k, p in scan.items() if not get(p)["trusted"]]
        log.line(f"{name}: plateau and closed window in at least six of the eight chains at every point",
                 not untrusted, f"{len(rows) - len(untrusted)} of {len(rows)} points"
                 + (f"; not trusted: {untrusted}" if untrusted else ""))
        log.line(f"{name}: the eight chains agree within their own errors (Q below 0.01 at no more than 3 points "
                 f"of {len(rows)})", low_q <= 3, f"{low_q} points; smallest Q {min(r['Q'] for r in rows):.4f}")
    from scripts.m5.production import reduced
    floor_ok, lowest = True, None
    for key, p in scan.items():
        n_eff = p["modes"][0]["power"]["n_eff"]
        need = 2000 if reduced(*key) else 5000
        floor_ok = floor_ok and n_eff >= need and p["e"]["n_eff"] >= need
        if lowest is None or n_eff / need < lowest[0]:
            lowest = (n_eff / need, key, n_eff)
    log.line("independent readings (n / 2 tau_int, summed over the chains) of the energy and of the longest "
             "wave: at least 5,000 at every point (2,000 where the run is the reduced one)", floor_ok,
             f"smallest relative to the floor: {lowest[2]:.0f} at {lowest[1]}")
    # the odd quantity: a diagnostic, not a condition
    log.say("    diagnostic (no criterion): mean vertex index minus 2.5, chains from the ideal cell against "
            "chains from its half-turn image")
    for key in sorted(scan):
        if key[0] in (76, 199) and key[1] >= 2.0:
            g = scan[key]["index"]["groups"]
            p = scan[key]["index"]
            log.say(f"      {key[0]} tiles, beta {key[1]}: ideal {g['ideal'][0] - 2.5:+.5f}({g['ideal'][1]:.5f}), "
                    f"turned {g['turned'][0] - 2.5:+.5f}({g['turned'][1]:.5f}), random "
                    f"{g['random'][0] - 2.5:+.5f}({g['random'][1]:.5f}); all: {p['mean'] - 2.5:+.5f}({p['error']:.5f}), "
                    f"tau_int {p['tau'] * scan[key]['every']:.0f} sweeps, plateau in {p['n_trusted']} of 8")
    RESULTS["part7"] = {"z": {q: [[v, list(k)] for v, k in z[q]] for q in z}}


PARTS = {1: part1, 2: part2, 3: part3, 4: part4, 5: part5, 6: part6, 7: part7}


def main():
    chosen = [int(a) for a in sys.argv[1:]] or sorted(PARTS)
    log = Log()
    log.say("M5 exit test" + ("" if len(chosen) == len(PARTS) else f", parts {chosen}"))
    with Pool(4) as pool:
        for k in chosen:
            PARTS[k](log, pool)
    log.say(f"\n{log.passed} of {log.passed + log.failed} lines pass.")
    if len(chosen) == len(PARTS):
        log.save(ROOT / "docs" / "m5" / "logs" / "exit_test.log")
        (ROOT / "docs" / "m5" / "logs" / "exit_test.json").write_text(json.dumps(RESULTS, indent=1, default=float))
    return 0 if not log.failed else 1


if __name__ == "__main__":
    sys.exit(main())
