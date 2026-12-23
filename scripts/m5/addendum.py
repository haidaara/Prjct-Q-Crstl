"""M5 addendum: the 9,349-tile cell at beta = 2.5, 3, 3.5. Protocol: docs/m5/addendum-9349.md
(committed before the runs).

  python scripts/m5/addendum.py pilot      one chain per temperature -> times_9349.json
  python scripts/m5/addendum.py run        24 production chains and 4 cold chains
  python scripts/m5/addendum.py analyse    the lines of the protocol -> addendum_9349.log

Every stage skips chains that are already stored.
"""
import json
import math
import re
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts.m5 import targets as T  # noqa: E402
from scripts.m5.analysis import point, wls  # noqa: E402
from scripts.m5.common import BASIC, ROOT, Log, run_chain, run_chain_job  # noqa: E402
from src.sampler.errors import mean_with_error, tau_int  # noqa: E402

N = 9349
BETAS = (2.5, 3.0, 3.5)
LOGS = ROOT / "docs" / "m5" / "logs"
TIMES = LOGS / "times_9349.json"
CACHE = ROOT / "data" / "m5" / "exit_cache" / "scan_points.json"
SAMPLES, PILOT_SAMPLES, HOT = 8000, 3000, 7480
SYSTEMATIC = 0.03


def pilot_job(beta):
    every, rounds = 93, []
    while True:
        data = run_chain(N, beta, seed=100, samples=PILOT_SAMPLES, every=every, discard=2000)
        series = {"E": data["E"], "W2": data["W2"]}
        series.update({f"P{k}": data["power"][:, k] for k in range(data["power"].shape[1])})
        taus = {k: tau_int(x)["tau_int"] * every for k, x in series.items()}
        slow = max(taus.values())
        rounds.append([every, slow])
        if every == 1 or slow >= 2 * every or len(rounds) == 4:
            break
        every = max(1, round(slow / 4))
    return {"tiles": N, "beta": beta, "every": every, "taus": taus, "slowest": slow,
            "which": max(taus, key=taus.get), "rounds": rounds,
            "length_in_slowest": PILOT_SAMPLES * every / slow}


def settings(beta, seed, times):
    slow = times[beta]["slowest"]
    return dict(tiles=N, beta=beta, seed=seed, samples=SAMPLES, every=max(1, math.ceil(slow / 4)),
                discard=max(2000, int(30 * slow)), turned=seed in (2, 3), hot_start=HOT if seed >= 4 else 0)


def cold_settings(seed):
    return dict(tiles=N, beta=40.0, seed=seed, samples=3000, every=40, discard=20000,
                turned=seed in (2, 3), hot_start=0)


def load_times():
    return {r["beta"]: r for r in json.loads(TIMES.read_text())}


def small_w0():
    out = {}
    for line in (LOGS / "zero_temperature.log").read_text().splitlines():
        m = re.match(r"\s+(\d+) tiles: energy.*W0 = ([\d.]+)\(([\d.]+)\)", line)
        if m:
            out[int(m[1])] = (float(m[2]), max(float(m[3]), 5e-6))
    return out


def slope(cells, w, w0, beta):
    x = [math.log(n) for n in cells]
    y = [w[n][0] - w0[n][0] for n in cells]
    e = [math.hypot(w[n][1], w0[n][1]) for n in cells]
    f = math.exp(2 * beta)
    if len(cells) == 2:
        return (y[1] - y[0]) / (x[1] - x[0]) * f, math.hypot(*e) / (x[1] - x[0]) * f, 0.0, 0
    par, err, chi2, dof, _ = wls(x, y, e)
    return par[1] * f, err[1] * f, chi2, dof


def analyse():
    log = Log()
    log.say("M5 addendum: the 9,349-tile cell at beta = 2.5, 3, 3.5 (protocol docs/m5/addendum-9349.md)")
    times = load_times()
    scan = {(r["tiles"], r["beta"]): r for r in json.loads(CACHE.read_text())}
    w0 = small_w0()
    cold = point([cold_settings(s) for s in range(4)])
    w0[N] = (cold["W2"]["mean"], cold["W2"]["error"])
    log.say(f"  zero-temperature width of 9,349 tiles (beta = 40, four chains): {w0[N][0]:.5f}({w0[N][1]:.5f}), chains "
            + ", ".join(f"{m:.5f}" for m in cold["W2"]["chain_means"]))
    log.line("the cold chains stay at energy 2", abs(cold["e"]["mean"] * N - 2) < 1e-9
             and abs(max(cold["e"]["chain_means"]) * N - 2) < 1e-9)
    results = {}
    for beta in BETAS:
        jobs = [settings(beta, s, times) for s in range(8)]
        p = point(jobs)
        chains = [run_chain(**s) for s in jobs]
        wave = p["modes"][0]["power"]
        own = [tau_int(c["power"][:, 0])["tau_int"] * p["every"] for c in chains]
        length = min(p["samples"] * p["every"] / t for t in own)
        g_e, g_w = p["e"]["groups"], p["W2"]["groups"]
        z_e = (g_e["cold"][0] - g_e["random"][0]) / math.hypot(g_e["cold"][1], g_e["random"][1])
        z_w = (g_w["cold"][0] - g_w["random"][0]) / math.hypot(g_w["cold"][1], g_w["random"][1])
        log.say(f"\n  beta {beta}: readings {p['every']} sweeps apart (pilot's slowest time {times[beta]['slowest']:.0f} "
                f"sweeps, {times[beta]['which']}); e = {p['e']['mean']:.6f}({p['e']['error']:.6f}); W2 = "
                f"{p['W2']['mean']:.5f}({p['W2']['error']:.5f}); thermal mismatches N e - 2 = {N * p['e']['mean'] - 2:.0f}; "
                f"lowest energy seen {p['min_energy']:.0f}")
        log.line(f"beta {beta}: plateau and closed window in at least six of eight chains (energy, width, longest wave)",
                 p["e"]["trusted"] and p["W2"]["trusted"] and wave["trusted"],
                 f"{p['e']['n_trusted']}, {p['W2']['n_trusted']}, {wave['n_trusted']} of 8")
        log.line(f"beta {beta}: chains from the lowest energy and from a random tiling agree (z below 4)",
                 max(abs(z_e), abs(z_w)) < 4, f"energy {z_e:+.2f}, width {z_w:+.2f}")
        log.line(f"beta {beta}: every chain is at least 2,000 integrated times of its own longest wave",
                 length >= 2000, f"shortest {length:.0f}; integrated times {min(own):.0f} to {max(own):.0f} sweeps")
        w = {n: (scan[(n, beta)]["W2"]["mean"], scan[(n, beta)]["W2"]["error"]) for n in BASIC}
        w[N] = (p["W2"]["mean"], p["W2"]["error"])
        five = slope(BASIC, w, w0, beta)
        six = slope(BASIC + (N,), w, w0, beta)
        big3 = slope((1364, 3571, N), w, w0, beta)
        local = slope((3571, N), w, w0, beta)
        old = slope((1364, 3571), w, w0, beta)
        results[beta] = dict(five=five, six=six, big3=big3, local=local)
        log.say("    W2 - W0: " + ", ".join(f"{n}: {w[n][0] - w0[n][0]:.5f}" for n in BASIC + (N,)))
        log.say(f"    slope x exp(2 beta): five cells {five[0]:.3f}({five[1]:.3f}) [chi2 {five[2]:.0f} on {five[3]}]; "
                f"six cells {six[0]:.3f}({six[1]:.3f}) [chi2 {six[2]:.0f} on {six[3]}]; 1,364 to 9,349 "
                f"{big3[0]:.3f}({big3[1]:.3f}) [chi2 {big3[2]:.1f} on {big3[3]}]; local 1,364-3,571 "
                f"{old[0]:.3f}({old[1]:.3f}); local 3,571-9,349 {local[0]:.3f}({local[1]:.3f}); Fig. 22 "
                f"{T.FIG22[beta][0]:.3f}({T.FIG22[beta][1]:.3f})")
        log.line(f"beta {beta}: six-cell slope within 0.03 plus two combined errors of the five-cell one",
                 abs(six[0] - five[0]) <= SYSTEMATIC + 2 * math.hypot(six[1], five[1]), f"{six[0] - five[0]:+.3f}")
        value, bar = T.FIG22[beta]
        tol = 2 * math.sqrt(bar ** 2 + T.FIG22_READING ** 2 + local[1] ** 2)
        log.line(f"beta {beta}: local slope 3,571 to 9,349 within two combined errors of Fig. 22",
                 abs(local[0] - value) <= tol, f"{local[0] - value:+.3f} of {tol:.3f}")
        vals = []
        for k in range(3):
            m, z = p["modes"][k], cold["modes"][k]["power"]
            excess = m["power"]["mean"] - z["mean"]
            pe = math.hypot(m["power"]["error"], z["error"])
            kt = m["K"] * m["power"]["mean"] / excess * math.exp(-2 * beta)
            vals.append(f"{kt:.3f}({kt * pe / excess:.3f})")
        log.say(f"    K exp(-2 beta), thermal part, three longest waves: {' '.join(vals)}; zero-temperature share "
                f"of the power {cold['modes'][0]['power']['mean'] / p['modes'][0]['power']['mean']:.0%}")
        line = wls([1 / n for n in (199, 521, 1364, 3571)], [scan[(n, beta)]["e"]["mean"] for n in (199, 521, 1364, 3571)],
                   [scan[(n, beta)]["e"]["error"] for n in (199, 521, 1364, 3571)])
        log.say(f"    energy: the scan's line in 1/N predicts {line[0][0] + line[0][1] / N:.6f} for this cell, "
                f"infinite size {line[0][0]:.6f}")
    ref = results[2.5]["big3"]
    verdicts = []
    for beta in (3.0, 3.5):
        b = results[beta]["big3"]
        d, tol = b[0] - ref[0], 0.06 + 2 * math.hypot(b[1], ref[1])
        verdicts.append("level" if abs(d) <= tol else ("higher" if d > 0 else "lower"))
        log.say(f"\n  decision rule, three largest cells: beta {beta} minus beta 2.5 = {d:+.3f}, band {tol:.3f}: {verdicts[-1]}")
    answer = ("levels off from 2.5" if verdicts == ["level", "level"] else
              "still rising, as in Fig. 22" if "higher" in verdicts and "lower" not in verdicts else "not decided")
    log.say(f"  answer by the rule of the protocol: {answer}")
    log.say(f"\n{log.passed} of {log.passed + log.failed} lines pass.")
    log.save(LOGS / "addendum_9349.log")


def main():
    stage = sys.argv[1]
    if stage == "pilot":
        with Pool(3) as pool:
            rows = pool.map(pilot_job, BETAS, chunksize=1)
        TIMES.write_text(json.dumps(rows, indent=1))
        for r in rows:
            print(r["beta"], round(r["slowest"]), r["which"], r["rounds"], round(r["length_in_slowest"]))
    elif stage == "run":
        times = load_times()
        jobs = [cold_settings(s) for s in range(4)] + [settings(b, s, times) for b in BETAS for s in range(8)]
        with Pool(4) as pool:
            for k, _ in enumerate(pool.imap_unordered(run_chain_job, jobs, chunksize=1), 1):
                print(f"  {k} of {len(jobs)} chains", flush=True)
    elif stage == "analyse":
        analyse()


if __name__ == "__main__":
    main()
