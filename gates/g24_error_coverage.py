"""G24. Do the error bars cover the truth as often as they say?

Sources: Wolff 2004 Secs. 3 and 4; Flyvbjerg and Petersen 1989 Sec. IV; Newman and Barkema
Sec. 3.4. The test itself is the standard pull test: with the exact answer known,
pull = (estimate - exact) / error.

Chains: compiled sampler (plain attempts) on every fixture at beta 1, 2, 3 (29-tile cell also
beta 4); Python Metropolis and Python rejection-free on the 11- and 29-tile cells at beta 2.
Two lengths per condition: the series holds 400 tau_E and 4,000 tau_E (not fewer than 2,000
recorded values), recorded with the spacing rule of `scripts/m5/common.run_chain`, after a
burn-in of 20 tau_slow. R = 400 chains per condition and length (Python: 100), text seeds.

Quantities, each with the production tool and its default arguments: energy per tile and the
number of flippable vertices (`errors.mean_with_error`), one odd quantity (the mean index, as in
M4's exit test), the specific heat (`errors.specific_heat`), and for the rejection-free sampler
the energy by `errors.weighted_mean`.

Lines, one per condition, length and quantity:
- A (mean pull). |mean of the pulls| x sqrt(R) < 3.29. This sees a bias of the estimate itself.
- B (width of the pulls, one-sided). The sum of pull^2 over the R chains, as a chi-square with R
  degrees of freedom, has upper-tail probability > 0.001. Too small error bars fail; cautious
  ones do not.
- C (coverage, one-sided). The share of chains with |pull| < 1 is not below 0.683, and the share
  with |pull| < 2 not below 0.954, by more than a binomial test at p > 0.001 allows.
- D (not too cautious). Median error / (scatter of the R estimates) is below 1.35.
  Record only if it fails (S3).
- Lines A to C are judged on the chains the tool calls trusted (`trusted` is True; all chains
  for the jackknife tools). With fewer than 50 trusted chains the line is "not judged" and the
  share of trusted chains is recorded. The dangerous case is "trusted and wrong".
- E (runs against each other). Chains in groups of 8 through `errors.combine_runs` with their own
  errors: the share of groups with Q < 0.1 is not above 0.1 by more than a binomial test at
  p > 0.001 allows.
- F (finding 3 of the Opus run, record only). The same chains through M4's version of the tool
  (`git show 71d9a5f:src/sampler/errors.py`, loaded as a separate module): lines B and C are
  computed and reported, with the ratio of the two tools' errors per quantity. No pass line;
  the gates thread uses the table to say which M4 numbers must be requoted.

Choices of the runner where the text leaves one open (22 December 2026, fixed before the run):
- Spacing: production reads every max(1, ceil(slow / 4)) sweeps, slow = the longest correlation
  time among the even quantities. On these fixtures that is every sweep. A reading is taken every
  sweep, so the 2,000-value floor sets the short length: 2,000 values hold 400 tau_E or more.
- The mean index is not odd on patch36, pore29 and pin29 (no half turn there); its exact mean
  comes from the table all the same.
- Rejection-free: mean clock, one value per move; the number of moves is what the length holds
  on average (length in attempts x exact move probability), not fewer than 2,000. Energy only.
- An error of zero with a wrong mean is an infinite pull (fails A and B, counts as not covered).
- E uses the judged (trusted) chains in seed order; an error of zero counts as a group with Q = 0.
- A line that fails is repeated on four times the chains (seeds "repeat/..."), p > 0.01.
- D is not a pass line: if it fails it is recorded as an S3 finding.

Decision of the gates thread (22 December 2026, after the first round and before the repeats ended):
the repeats are waived and the first round is the verdict. The failures are systematic, not chance
(13 of 18 conditions for the specific heat), and for c the repeat's limit on the pull width (1.040
at 1,600 chains) lies at the width a perfect 32-block jackknife gives (t law, 1.034) plus the skew
of a variance estimate, so the repeat could not pass. `close` writes the record from the stored
first round alone. The error tool is revised separately, with a new gate G24b. Extra tables from
the same chains: `gates/g24_diagnostics.py`.

  python gates/g24_error_coverage.py [close]
"""
import json
import math
import os
import pickle
import subprocess
import sys
import types
from multiprocessing import Pool

os.environ["OMP_NUM_THREADS"] = os.environ["OPENBLAS_NUM_THREADS"] = "1"      # one thread per worker

import numpy as np
from scipy.stats import binom, chi2

import stage3_chains as S
from common import P_LINE, P_REPEAT, RECORDS, ROOT, Gate
from src.sampler import errors

M4_COMMIT = "71d9a5f"
CONDITIONS = [(f, b, "fast", 400) for f in S.FIXTURES for b in (1.0, 2.0, 3.0)] + [("cell29", 4.0, "fast", 400)] + \
             [(f, 2.0, k, 100) for f in ("cell11", "cell29") for k in ("py_metropolis", "py_rf")]
TIMES = (400, 4000)
CHUNK = 20
STORE = ROOT / "data" / "gates" / "g24"          # finished blocks of chains, so a cut run goes on
_M4 = None


def m4_tool():
    """errors.py as it stood at M4's head, as a separate module."""
    global _M4
    if _M4 is None:
        code = subprocess.run(["git", "show", f"{M4_COMMIT}:src/sampler/errors.py"], cwd=ROOT, check=True,
                              capture_output=True, text=True).stdout
        _M4 = types.ModuleType("errors_m4")
        exec(compile(code, "errors_m4.py", "exec"), _M4.__dict__)
    return _M4


def quantities(kind):
    return ("energy",) if kind == "py_rf" else ("energy", "flippable", "index", "c")


def settings(fixture, beta, kind, times):
    x = S.exact_values(fixture, beta)
    samples = S.sweeps_of(x["tau"]["energy"], times)
    discard = S.sweeps_of(x["tau_slow"], 20)
    if kind == "py_rf":
        per_sweep = x["n"] * x["move_rate"]
        samples, discard = math.ceil(samples * per_sweep), math.ceil(discard * per_sweep)
    return x, max(2000, samples), discard


def readings(tool, series, x, beta):
    """{quantity: (estimate, error, trusted)} with one version of the error tool."""
    tiles = x["tiles"]
    if "weights" in series:
        value, error = tool.weighted_mean(series["energy"] / tiles, series["weights"])
        return {"energy": (value, error, True)}
    out = {}
    for name in ("energy", "flippable", "index"):
        data = series[name] / tiles if name == "energy" else series[name]
        r = tool.mean_with_error(list(data))
        out[name] = (r["mean"], r["error"], bool(r["trusted"]))
    value, error = tool.specific_heat(list(series["energy"]), beta, tiles)
    out["c"] = (value, error or 0.0, True)
    return out


def task(job):
    fixture, beta, kind, times, tag, first, count = job
    path = STORE / ("_".join(str(v).replace("/", "-") for v in job) + ".pkl")
    if path.exists():
        return job, pickle.loads(path.read_bytes())
    x, samples, discard = settings(fixture, beta, kind, times)
    rows = []
    for k in range(first, first + count):
        series = S.chain(fixture, beta, f"{tag}/{fixture}/{kind}/{beta}/{times}/{k}", samples, 1, discard, kind)
        rows.append([readings(tool, series, x, beta) for tool in (errors, m4_tool())])
    STORE.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_bytes(pickle.dumps(rows))
    temp.replace(path)
    return job, rows


def lines(rows, x, name, tool, limit):
    """Lines A, B, C and E, and the numbers of D, for one quantity of one condition."""
    data = [r[tool][name] for r in rows]
    judged = [(v, e) for v, e, ok in data if ok]
    n, truth = len(judged), x[name]
    out = {"chains": len(data), "trusted": n}
    if n < 50:
        return out
    v, e = np.array(judged, float).T
    with np.errstate(divide="ignore", invalid="ignore"):
        pull = np.where(v == truth, 0.0, (v - truth) / e)
    z = float(pull.mean() * math.sqrt(n)) if np.isfinite(pull).all() else math.inf
    ssq = float((pull ** 2).sum())
    in1, in2 = int((abs(pull) < 1).sum()), int((abs(pull) < 2).sum())
    low = []
    for k in range(0, n - 7, 8):
        ok = (e[k:k + 8] > 0).all()
        low.append(not ok or tool_module(tool).combine_runs(list(v[k:k + 8]), list(e[k:k + 8]))["Q"] < 0.1)
    p = {"A": math.erfc(abs(z) / math.sqrt(2)), "B": float(chi2.sf(ssq, n)),
         "C": min(float(binom.cdf(in1, n, 0.683)), float(binom.cdf(in2, n, 0.954))),
         "E": float(binom.sf(sum(low) - 1, len(low), 0.1))}
    scatter = float(v.std(ddof=1))
    out.update(p=p, ok={k: q > limit for k, q in p.items()}, mean_pull=float(pull.mean()), z=z,
               pull_width=math.sqrt(ssq / n), share1=in1 / n, share2=in2 / n, low_Q=sum(low), groups=len(low),
               error_over_scatter=float(np.median(e)) / scatter if scatter else math.inf, median_error=float(np.median(e)))
    return out


def tool_module(tool):
    return errors if tool == 0 else m4_tool()


def collect(pool, conditions, tag, scale):
    jobs = [(f, b, kind, t, tag, k, CHUNK) for f, b, kind, r, t in conditions for k in range(0, r * scale, CHUNK)]
    order = sorted(jobs, key=lambda j: -settings(*j[:4])[1] * (20 if j[2] != "fast" else 1))
    got = {}
    for job, rows in pool.imap_unordered(task, order, chunksize=1):
        got.setdefault(job[:4], {})[job[5]] = rows
    return {key: [row for k in sorted(parts) for row in parts[k]] for key, parts in got.items()}


def describe(r):
    if "p" not in r:
        return f"not judged: {r['trusted']} of {r['chains']} chains trusted"
    return (f"trusted {r['trusted']}/{r['chains']}; mean pull {r['mean_pull']:+.3f} (z {r['z']:+.2f}); pull width "
            f"{r['pull_width']:.3f} (p {r['p']['B']:.3g}); |pull|<1 {r['share1']:.3f}, <2 {r['share2']:.3f} (p {r['p']['C']:.3g}); "
            f"Q<0.1 in {r['low_Q']}/{r['groups']} groups (p {r['p']['E']:.3g}); error/scatter {r['error_over_scatter']:.3f}")


if __name__ == "__main__":
    gate = Gate("G24", "Do the error bars cover the truth as often as they say?")
    waived = sys.argv[1:] == ["close"]                    # the first round is the verdict (see the docstring)
    todo = [(f, b, kind, r, t) for f, b, kind, r in CONDITIONS for t in TIMES]
    table, not_judged = [], []
    with Pool(4) as pool:
        first = collect(pool, todo, "G24", 1)
        judged = {(key, q): lines(rows, S.exact_values(*key[:2]), q, 0, P_LINE)
                  for key, rows in first.items() for q in quantities(key[2])}
        redo = {key for (key, _), r in judged.items() if "ok" in r and not all(r["ok"].values())}
        print(f"{len(redo)} conditions miss a line; " + ("repeats waived by the gates thread" if waived else
              "repeated with four times the chains"), flush=True)
        second = collect(pool, [c for c in todo if (c[0], c[1], c[2], c[4]) in redo], "G24/repeat", 4) if redo and not waived else {}
    for f, b, kind, _, t in todo:
        key = (f, b, kind, t)
        x, samples, discard = settings(*key)
        for q in quantities(kind):
            r = judged[(key, q)]
            name = f"{f} {kind} beta {b} {t} tau_E {q}"
            again = None
            if "ok" in r and not all(r["ok"].values()) and not waived:
                again = lines(second[key], x, q, 0, P_REPEAT)
            if "p" not in r:
                not_judged.append(f"{name}: {r['trusted']}/{r['chains']} trusted")
                print(f"[ -- ] {name}: {describe(r)}", flush=True)
            else:
                for line in "ABCE":
                    ok = r["ok"][line] or bool(again and "ok" in again and again["ok"][line])
                    detail = f"p {r['p'][line]:.3g}" + (f"; REPEAT p {again['p'][line]:.3g}" if not r["ok"][line] and again and "p" in again else "")
                    gate.lines.append({"name": f"{line} {name}", "passed": ok, "detail": detail})
                    if not ok:
                        gate.finding("S1", f"G24 {line} {name}: {describe(r)}; {'repeat waived' if waived else 'REPEAT ' + describe(again)} (for the gates thread to weigh)")
                print(f"[{'pass' if all(r['ok'].values()) else 'redo'}] {name} ({samples} values): {describe(r)}", flush=True)
                if r["error_over_scatter"] >= 1.35:
                    gate.finding("S3", f"G24 D {name}: median error / scatter = {r['error_over_scatter']:.2f}")
            old = lines(first[key], x, q, 1, P_LINE)
            table.append({"condition": name, "values": samples, "discard_sweeps_or_moves": discard, "exact": x[q],
                          "now": r, "repeat": again, "m4_tool": old,
                          "median_error_ratio_now_over_m4": float(np.median([a[q][1] / m[q][1] for a, m in first[key] if m[q][1] > 0] or [math.nan]))})
    print("\nF (record only): the same chains through M4's errors.py, lines B and C")
    for row in table:
        o = row["m4_tool"]
        if "p" in o:
            print(f"  {row['condition']}: trusted {o['trusted']}/{o['chains']}, pull width {o['pull_width']:.3f} (p {o['p']['B']:.3g}), "
                  f"<1 {o['share1']:.3f}, <2 {o['share2']:.3f} (p {o['p']['C']:.3g}); error now / M4 {row['median_error_ratio_now_over_m4']:.3f}")
        else:
            print(f"  {row['condition']}: {describe(o)}; error now / M4 {row['median_error_ratio_now_over_m4']:.3f}")
    (RECORDS / "G24_table.json").write_text(json.dumps(table, indent=1))
    gate.not_judged = not_judged
    print(f"\nnot judged: {len(not_judged)}")
    ok = gate.close()
    rec = json.loads((RECORDS / "G24.json").read_text())
    rec["not_judged"] = not_judged
    (RECORDS / "G24.json").write_text(json.dumps(rec, indent=1))
