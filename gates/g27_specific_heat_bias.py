"""G27. Bias of the specific heat on short runs

Source: Newman and Barkema Sec. 3.4.1 and Wolff 2004 Sec. 2 (a variance taken about the sample
mean is low by 2 tau_int / n of itself).

29-tile cell and 36-tile patch, beta 1, 2, 3, compiled sampler. Lengths holding 40, 100, 400 and
4,000 tau_E. Chains: 8,000, 4,000, 2,000, 500.
- A. Jackknife value of `errors.specific_heat` (32 blocks): |mean - exact| below 3.29 standard
  errors of the mean at the lengths 400 and 4,000 tau_E.
- B. The plain value (third return of `errors.jackknife`): its measured bias at 40 and 100 tau_E
  divided by the predicted -c x 2 tau_E / n lies in 0.7 to 1.3.
- C. Report the shortest series, in units of tau_E, behind any specific heat in the M5 record
  (from the stored chains or their logs). Line A must have been judged at a length not above it;
  if not, add that length.
- D (record only). The pilot's formula (`scripts/model_choice/run_pilot.py`, variance per run,
  no correction): size of its bias at the pilot's run length.

Choices of the runner where the text leaves one open (22 December 2026, fixed before the run):
- One energy per sweep. The jackknife cuts a series into 32 equal blocks and drops the rest, so
  every length is rounded up to a multiple of 32 sweeps (40 tau_E of the 29-tile cell at beta 1:
  51 sweeps become 64). Line B's prediction uses the number of values really read.
- Every chain starts from the fixture's start state and is burnt in for 20 tau_slow.
- Line B is a range and not a probability. At 100 tau_E the expected statistical error of the
  ratio is near 0.15, so 0.7 to 1.3 is about two errors wide. Its error is printed; a ratio
  outside the range gets the one repeat with four times the chains, as a statistical line does.
- Line C uses the energy's correlation time in docs/m5/logs/times.json (measured by the pilot
  chains) for the scan, and the exact one for the 29-tile cell.

Amendment 1 (gates thread, 22 December 2026, after the first run, kept as
gates/records/first-runs/G27-run1.json): the window 0.7 to 1.3 ignored the statistical error of the
ratio, which is large where c is carried by rare states. Line B is now the z of the ratio against 1,
|z| < 3.29 (repeat |z| < 2.58), judged only where the error of the ratio is below 0.3; elsewhere the
numbers are printed as "not judged". `amend` rebuilds the record from the values of the first run;
nothing is run again. Rule of thumb kept from the record: at 40 tau_E even the jackknife value of c is
still low by 1 to 2.8% of itself; at 400 tau_E and more no bias is seen.

  python gates/g27_specific_heat_bias.py [amend]
"""
import json
import math
import os
import sys
from multiprocessing import Pool

os.environ["OMP_NUM_THREADS"] = os.environ["OPENBLAS_NUM_THREADS"] = "1"      # one thread per worker

import numpy as np

import stage3_chains as S
from common import P_LINE, P_REPEAT, RECORDS, ROOT, Gate
from scripts.m5.production import chain_settings, load_times, small_settings
from src.sampler import errors

PLAN = ((40, 8000), (100, 4000), (400, 2000), (4000, 500))
BLOCKS = 32


def length(x, times):
    return BLOCKS * math.ceil(times * x["tau"]["energy"] / BLOCKS)


def task(job):
    """(jackknife value, plain value) of the specific heat for ``count`` chains."""
    fixture, beta, times, tag, first, count = job
    x = S.exact_values(fixture, beta)
    n, tiles, discard = length(x, times), x["tiles"], S.sweeps_of(x["tau_slow"], 20)

    def estimator(t):                       # the one inside errors.specific_heat
        return beta * beta * (t[2] / t[0] - (t[1] / t[0]) ** 2) / tiles
    out = []
    for k in range(first, first + count):
        e = list(S.chain(fixture, beta, f"{tag}/{fixture}/{beta}/{times}/{k}", n, 1, discard, energy_only=True)["energy"])
        value, _ = errors.specific_heat(e, beta, tiles)
        again, _, plain = errors.jackknife(errors.block_sums([[1.0] * n, e, [v * v for v in e]], BLOCKS), estimator)
        assert abs(value - again) < 1e-12
        out.append((value, plain))
    return job, out


def measure(pool, wanted, tag, scale):
    jobs = [(f, b, t, tag, k, 100) for f, b, t in wanted for k in range(0, dict(PLAN)[t] * scale, 100)]
    got = {}
    for job, out in pool.imap_unordered(task, sorted(jobs, key=lambda j: -j[2]), chunksize=1):
        got.setdefault(job[:3], []).extend(out)
    result = {}
    for key, rows in got.items():
        x = S.exact_values(*key[:2])
        v = np.array(rows)
        err = v.std(axis=0, ddof=1) / math.sqrt(len(v))
        n = length(x, key[2])
        predicted = -x["c"] * 2 * x["tau"]["energy"] / n
        bias = v.mean(axis=0) - x["c"]
        z = float(bias[0] / err[0])
        result[key] = {"values": n, "tau_E": n / x["tau"]["energy"], "chains": len(v), "exact": x["c"],
                       "jackknife_bias": float(bias[0]), "jackknife_error": float(err[0]), "z": z,
                       "p": math.erfc(abs(z) / math.sqrt(2)), "plain_bias": float(bias[1]), "plain_error": float(err[1]),
                       "predicted": predicted, "ratio": float(bias[1] / predicted), "ratio_error": float(abs(err[1] / predicted))}
    return result


def show_a(r):
    return f"bias {r['jackknife_bias'] / r['exact']:+.3%} of c, z {r['z']:+.2f}, p {r['p']:.3g} ({r['chains']} chains of {r['values']} sweeps = {r['tau_E']:.0f} tau_E)"


def show_b(r):
    return f"plain bias {r['plain_bias'] / r['exact']:+.2%} of c, predicted {r['predicted'] / r['exact']:+.2%}, ratio {r['ratio']:.3f}({r['ratio_error']:.3f}) ({r['chains']} chains of {r['tau_E']:.0f} tau_E)"


def good(key, r, limit):
    if key[2] >= 400:
        return r["p"] > limit
    return abs(r["ratio"] - 1) / r["ratio_error"] < (3.29 if limit == P_LINE else 2.58)


def judged(key, r):
    return key[2] >= 400 or r["ratio_error"] < 0.3


def close(first, second, wanted, pilot):
    gate, not_judged = Gate("G27", "Bias of the specific heat on short runs"), []
    for key in wanted:
        f, b, t = key
        show, line = (show_a, "A") if t >= 400 else (show_b, "B")
        text = show(first[key]) + (f"; REPEAT {show(second[key])}" if key in second else "")
        name = f"{line} {f} beta {b} at {t} tau_E"
        if not any(judged(key, r[key]) for r in (first, second) if key in r):
            not_judged.append(f"{name}: {text}")
            print(f"[not judged] {name}: {text}", flush=True)
        else:
            ok = judged(key, first[key]) and good(key, first[key], P_LINE) or key in second and judged(key, second[key]) and good(key, second[key], P_REPEAT)
            gate.line(name, ok, text + (f"; z against 1 {(first[key]['ratio'] - 1) / first[key]['ratio_error']:+.2f}" if t < 400 else ""))
            if not ok:
                gate.finding("S1", f"G27 {name}: {text} (for the gates thread to weigh)")
        if t < 400:
            print(f"        (record) jackknife value there: {show_a(first[key])}")

    times = load_times()
    lengths = []
    for (tiles, beta), row in times.items():
        s = chain_settings(tiles, beta, 0, times)
        lengths.append((s["samples"] * s["every"] / row["taus"]["E"]["tau"], f"{tiles} tiles, beta {beta}"))
    tau29 = max(S.exact_values("cell29", b)["tau"]["energy"] for b in (1.0, 2.0, 3.0))
    lengths += [(s["samples"] * s["every"] / tau29, f"29 tiles, beta {s['beta']}") for s in small_settings()]
    shortest = min(lengths)
    gate.line("C the shortest series behind an M5 specific heat is not below a length judged in A", shortest[0] >= 400,
              f"shortest: {shortest[0]:.0f} tau_E ({shortest[1]}); next: {[(round(a), b) for a, b in sorted(set(lengths))[1:4]]}; A judged at 400 tau_E")

    print("D (record only), pilot at beta 1: variance per run, no correction")
    for name, r in pilot.items():
        print(f"  {name}: {r['runs']} runs of {r['sweeps']} sweeps, tau_E {r['tau_E']:.2f} sweeps: specific heat low by "
              f"2 tau_E / n = {2 * r['tau_E'] / r['sweeps']:.3%} of itself")
    gate.close()
    rec = json.loads((RECORDS / "G27.json").read_text())
    rec["table"] = [{"fixture": k[0], "beta": k[1], "tau_E_asked": k[2], "first": first[k], "repeat": second.get(k)} for k in wanted]
    rec["pilot"], rec["not_judged"] = pilot, not_judged
    (RECORDS / "G27.json").write_text(json.dumps(rec, indent=1))


if __name__ == "__main__":
    if sys.argv[1:] == ["amend"]:
        old = json.loads((RECORDS / "first-runs" / "G27-run1.json").read_text())
        keys = {(r["fixture"], r["beta"], r["tau_E_asked"]): r for r in old["table"]}
        close({k: r["first"] for k, r in keys.items()}, {k: r["repeat"] for k, r in keys.items() if r["repeat"]}, list(keys), old["pilot"])
        sys.exit()
    wanted = [(f, b, t) for f in ("cell29", "patch36") for b in (1.0, 2.0, 3.0) for t, _ in PLAN]
    with Pool(4) as pool:
        first = measure(pool, wanted, "G27", 1)
        redo = [key for key in wanted if judged(key, first[key]) and not good(key, first[key], P_LINE)]
        second = measure(pool, redo, "G27/repeat", 4) if redo else {}

    pilot = {}
    for which in ("cells", "patch"):
        data = np.load(ROOT / f"docs/model-choice/logs/pilot_{which}_series.npz")
        for name in data.files:
            e = data[name].astype(float)
            pilot.setdefault(name.rsplit("_seed", 1)[0], []).append((len(e), errors.tau_int(list(e))["tau_int"]))
    close(first, second, wanted, {name: {"runs": len(r), "sweeps": r[0][0], "tau_E": sum(t for _, t in r) / len(r)} for name, r in pilot.items()})
