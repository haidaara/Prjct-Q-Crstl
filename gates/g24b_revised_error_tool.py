"""G24b. The revised error tool, judged on every chain.

Protocol: gates/protocols/error-tool-revision.md, Sec. 5 (gates thread, 22 December 2026).
Fixtures, samplers, betas and exact values as G24; R = 1,000 chains per condition (Python samplers
200), fresh text seeds "g24b/..."; lengths 4,000 and 16,000 tau_E (not fewer than 2,000 readings);
added, the 29-tile cell with pin and with pore at beta 2 with 2 L* slow times. On ALL chains:
- A2. |mean of the estimates - exact| < 3.29 scatter / sqrt(R).
- B2. The shares within 1 and 2 errors (widened by `student_factor` with 31 degrees for the jackknife
  tools) are not below 0.683 and 0.954, one-sided binomial at p > 0.001.
- C2. |mean pull| < 0.2, frozen chains left out and counted.
- Groups of 8 chains through `combine_series`: the flags, and the pull of the value with its error.
Pass lines:
- S per condition, length and quantity: A2, B2 and C2 pass, or at least 90% of the groups carry a flag.
- U on the fixed list: A2, B2, C2 pass and no more than 10% of the groups carry a flag other than
  "no plateau".
- G over all groups of the conditions of U pooled: shares within 1 and 2 errors as in B2 (Student with
  the group's dof where the scatter error is the larger one), and |mean pull| sqrt(groups) < 3.29.
- F. 200 chains of the 11-tile cell at beta 6, 2,000 readings: every constant chain is frozen and not
  trusted, every group has the flag "frozen".
- A3 (Sec. 8). Mean energy at beta 3, 16,000 chains on the 29-tile cell and 6,000 on the patch, seeds
  "final/...", length as G24's long one: |z| < 3.29 on each; a failure is repeated once with seeds
  "final2/..." and twice the chains at |z| < 2.58.
- C2 of the specific heat states the minimum length of rule U5.
A failed statistical line is repeated once with fresh seeds and four times the chains at p > 0.01.

Choices of the runner where the text leaves one open (22 December 2026, fixed before the run):
- L* came out as 800, so the two added obstacle conditions run 400 chains, not 1,000 (gates thread).
- `slow_time` (rule U3), one reading per sweep: on the clean cells the slowest even relaxation time for
  energy, flippable places and specific heat, from the exact transition matrix folded by the half turn
  (`slowest_even`), and the slowest time of all for the mean index; on the patch and with an obstacle the
  slowest time of all for every quantity.
- `combine_series` takes plain means of plain series, so it cannot take the specific heat. A group's
  specific heat is made by the same rules from the eight jackknife values: plain mean, the larger of the
  scatter error and sqrt(sum of squares)/8, Q about the plain mean. Its flags are those of the energy of
  the same chains, with "disagree" from its own Q.
- The rejection-free series has weights and no tool for groups: only A2, B2, C2 are formed, so line S can
  be passed there only by (i).
- "Below L* slow times" (line U) is judged with the `slow_time` of the quantity. Such rows are listed as
  "not in U" and S still judges them.
- The repeat covers every condition and length in which a line S or U fails, with all its quantities; line
  G is repeated on fresh groups of all conditions of U. In the repeat, 3.29 becomes 2.58. The limits 0.2,
  10% and 90% are no probabilities and stay.
- In the shares for G, the group's factor is `student_factor(dof, 0.6827)` and `(dof, 0.9545)` where the
  scatter error is the larger one and 1 and 2 otherwise.
- Shortest length for U5: the shortest at which B2 of the specific heat passes on every condition of U.

Both points where combine_series does not fit (specific heat, rejection-free) and the 400 chains are
confirmed by the gates thread, 22 December 2026, before the run.

  python gates/g24b_revised_error_tool.py bias     line A3 alone (gates/records/G24b_A3.json)
  python gates/g24b_revised_error_tool.py          all other lines, then the record with line A3
"""
import json
import math
import os
import pickle
import sys
from multiprocessing import Pool

os.environ["OMP_NUM_THREADS"] = os.environ["OPENBLAS_NUM_THREADS"] = "1"      # one thread per worker

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spl
from scipy.stats import binom

import g18_exact_counts as G
import g24_error_coverage as g24
import stage3_chains as S
from common import P_LINE, P_REPEAT, RECORDS, ROOT, Gate
from src.lattice.shift import half_turn, state_key
from src.sampler import errors

sys.path.insert(0, str(ROOT / "gates" / "diagnostics"))
import g24_bias_check as bias_check  # noqa: E402

CLEAN = ("cell11", "cell29")
BETAS = [(f, b) for f in S.FIXTURES for b in (1.0, 2.0, 3.0)] + [("cell29", 4.0)]
CONDITIONS = [(f, b, "fast", 1000, t) for f, b in BETAS for t in (4000, 16000)] + \
             [(f, 2.0, kind, 200, t) for f in CLEAN for kind in ("py_metropolis", "py_rf") for t in (4000, 16000)] + \
             [(f, 2.0, "fast", 400, "2L*") for f in ("pin29", "pore29")]
USABLE = {(f, b) for f, betas in (("cell11", (1.0, 2.0)), ("cell29", (1.0, 2.0, 3.0)), ("patch36", (1.0, 2.0, 3.0))) for b in betas}
GROUP = 8
A3 = RECORDS / "G24b_A3.json"
STORE = ROOT / "data" / "gates" / "g24b"            # finished groups, so a cut run goes on
Z = {P_LINE: 3.29, P_REPEAT: 2.58}


def mean_energy(pool, fixture, chains, tag):
    """Line A3: z of the mean energy at beta 3 over many chains, as gates/diagnostics/g24_bias_check.py."""
    x, samples, discard = g24.settings(fixture, 3.0, "fast", 4000)
    m = np.array(pool.map(bias_check.one, [(fixture, 3.0, k, samples, discard, tag) for k in range(chains)], chunksize=10))[:, 0] / x["tiles"]
    z = float((m.mean() - x["energy"]) / (m.std(ddof=1) / math.sqrt(chains)))
    return z, f"{chains} chains of {samples}, seeds {tag}: mean {m.mean():.7f}, exact {x['energy']:.7f}, z {z:+.2f}"


def bias():
    out = []
    with Pool(4) as pool:
        for fixture, chains in (("cell29", 16000), ("patch36", 6000)):
            z, text = mean_energy(pool, fixture, chains, "final")
            ok = abs(z) < 3.29
            if not ok:
                z, more = mean_energy(pool, fixture, 2 * chains, "final2")
                ok, text = abs(z) < 2.58, f"{text}; REPEAT {more}"
            out.append({"fixture": fixture, "passed": ok, "detail": text})
            print(out[-1], flush=True)
    A3.write_text(json.dumps(out, indent=1))


def slowest_even(fixture, beta):
    """Slowest relaxation time in sweeps among the modes that the half turn leaves unchanged."""
    path = G.CACHE / f"even_{fixture}_{beta}.json"
    if path.exists():
        return json.loads(path.read_text())
    lst = G.listing(fixture)
    turned = [lst.index[state_key(half_turn(lst.state(i)))] for i in range(len(lst))]
    if any(turned[j] != i for i, j in enumerate(turned)):
        raise AssertionError("The half turn is not its own inverse on the listing.")
    name = {i: k for k, i in enumerate(i for i, j in enumerate(turned) if i <= j)}
    orbit = [name[min(i, j)] for i, j in enumerate(turned)]
    size = np.bincount(orbit)
    root = np.sqrt(np.array(lst.probabilities(beta)))
    i_, j_, v_ = [], [], []
    for i, row in enumerate(G.rows(lst, beta, "metropolis")):
        for j, q in row.items():
            i_.append(orbit[i])
            j_.append(orbit[j])
            v_.append(root[i] * q / root[j] / math.sqrt(size[orbit[i]] * size[orbit[j]]))
    m = sp.csr_matrix((v_, (i_, j_)), shape=(len(size), len(size)))
    m = (m + m.T) / 2
    w = np.linalg.eigvalsh(m.toarray()) if len(size) < 400 else np.sort(spl.eigsh(m, k=4, which="LA", return_eigenvectors=False, tol=1e-12))
    if abs(w[-1] - 1) > 1e-9:
        raise AssertionError(f"The largest eigenvalue is {w[-1]}, not 1.")
    out = -1 / math.log(w[-2]) / lst.n_vertices
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(out))
    temp.replace(path)
    return out


def settings(fixture, beta, kind, times):
    """(exact values, readings, burn-in, {quantity: slow time in readings})."""
    x = S.exact_values(fixture, beta)
    length = 2 * errors.L_STAR * x["tau_slow"] if times == "2L*" else times * x["tau"]["energy"]
    samples, discard = max(2000, math.ceil(length)), S.sweeps_of(x["tau_slow"], 20)
    if kind == "py_rf":
        per_sweep = x["n"] * x["move_rate"]
        return x, max(2000, math.ceil(length * per_sweep)), math.ceil(discard * per_sweep), {}
    even = slowest_even(fixture, beta) if fixture in CLEAN else x["tau_slow"]
    return x, samples, discard, {"energy": even, "flippable": even, "c": even, "index": x["tau_slow"]}


def group_of_c(pairs, energy):
    """The rules of `combine_series` for eight specific heats (see the choices above)."""
    v, e = [p[0] for p in pairs], [p[1] for p in pairs]
    runs = errors.combine_runs(v)
    internal = math.sqrt(math.fsum(a * a for a in e)) / len(e)
    q = errors.chi2_probability(math.fsum(((a - runs["mean"]) / b) ** 2 for a, b in zip(v, e)), len(v) - 1) if min(e) > 0 else None
    flags = [f for f in energy["flags"] if f != "disagree"] + (["disagree"] if q is not None and q < 0.001 else [])
    return {"value": runs["mean"], "error": max(runs["error"], internal), "error_scatter": runs["error"], "dof": runs["dof"], "flags": flags}


def group(job):
    """Eight chains: {quantity: {"chains": [(value, error, trusted, frozen)], "group": ... or None}}."""
    fixture, beta, kind, times, tag, first = job
    path = STORE / ("_".join(str(v).replace("/", "-").replace("*", "") for v in job) + ".pkl")
    if path.exists():
        return job, pickle.loads(path.read_bytes())
    x, samples, discard, slow = settings(fixture, beta, kind, times)
    series = [S.chain(fixture, beta, f"{tag}/{fixture}/{kind}/{beta}/{times}/{k}", samples, 1, discard, kind)
              for k in range(first, first + GROUP)]
    out, keep = {}, ("value", "error", "error_scatter", "dof", "flags")
    if kind == "py_rf":
        pairs = [errors.weighted_mean(s["energy"] / x["tiles"], s["weights"]) for s in series]
        out["energy"] = {"chains": [(v, e, True, e == 0.0) for v, e in pairs], "group": None}
    else:
        for q in ("energy", "flippable", "index"):
            c = errors.combine_series([list(s[q] / x["tiles"] if q == "energy" else s[q]) for s in series], slow_time=slow[q])
            out[q] = {"chains": [(r["mean"], r["error"], r["trusted"], r["frozen"]) for r in c["chains"]], "group": {k: c[k] for k in keep}}
        pairs = [(v, e or 0.0) for v, e in (errors.specific_heat(list(s["energy"]), beta, x["tiles"]) for s in series)]
        out["c"] = {"chains": [(v, e, True, e == 0.0) for v, e in pairs], "group": group_of_c(pairs, out["energy"]["group"])}
    STORE.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_bytes(pickle.dumps(out))
    temp.replace(path)
    return job, out


def shares(pull, one, two, limit):
    n = len(pull)
    in1, in2 = int((abs(pull) < one).sum()), int((abs(pull) < two).sum())
    p = min(float(binom.cdf(in1, n, 0.683)), float(binom.cdf(in2, n, 0.954)))
    return in1 / n, in2 / n, p, p > limit


def judge(groups, truth, jackknife, limit):
    """Lines A2, B2, C2 and the flags for one quantity of one condition."""
    rows = [c for g in groups for c in g["chains"]]
    v, e = np.array([r[:2] for r in rows], float).T
    trusted, frozen = np.array([r[2] for r in rows], bool), np.array([r[3] for r in rows], bool)
    one, two = (errors.student_factor(31, 0.6827), errors.student_factor(31, 0.9545)) if jackknife else (1.0, 2.0)

    def lines(use):
        a, b, n = v[use], e[use], int(use.sum())
        if n < 50:
            return {"chains": n}
        scatter = float(a.std(ddof=1))
        with np.errstate(divide="ignore", invalid="ignore"):
            pull = np.where(a == truth, 0.0, (a - truth) / b)
        z = float((a.mean() - truth) / scatter * math.sqrt(n)) if scatter else (0.0 if a[0] == truth else math.inf)
        s1, s2, p, ok = shares(pull, one, two, limit)
        moved = pull[~frozen[use]]
        lean = float(moved.mean()) if len(moved) else math.nan
        return {"chains": n, "z": z, "share1": s1, "share2": s2, "p": p, "mean_pull": lean,
                "ok": {"A2": abs(z) < Z[limit], "B2": ok, "C2": abs(lean) < 0.2},
                "pull_width": float(np.sqrt((moved ** 2).mean())) if len(moved) else math.nan,
                "rms_error_over_scatter": math.sqrt(float((b ** 2).mean())) / scatter if scatter else math.nan}

    out = lines(np.ones(len(v), bool))
    out.update(frozen=int(frozen.sum()), trusted_share=float(trusted.mean()), trusted_only=lines(trusted & ~frozen))
    flags = [g["group"]["flags"] for g in groups if g["group"]]
    out["groups"] = len(flags)
    out["flags"] = {f: sum(f in x for x in flags) for f in sorted({f for x in flags for f in x})}
    out["flagged"] = sum(bool(x) for x in flags) / len(flags) if flags else 0.0
    out["flagged_beside_plateau"] = sum(any(f != "no plateau" for f in x) for x in flags) / len(flags) if flags else 0.0
    out["S"] = all(out["ok"].values()) or out["flagged"] >= 0.9
    out["U"] = all(out["ok"].values()) and out["flagged_beside_plateau"] <= 0.1
    return out


def in_use(fixture, beta, kind, times, quantity):
    """Is the row on the list of line U? Python samplers and the mean index are not."""
    if kind != "fast" or quantity == "index":
        return False
    if times == "2L*":
        return True
    _, samples, _, slow = settings(fixture, beta, kind, times)
    return (fixture, beta) in USABLE and samples >= errors.L_STAR * slow[quantity]


def collect(pool, conditions, tag, scale):
    jobs = [(f, b, kind, t, tag, k) for f, b, kind, r, t in conditions for k in range(0, r * scale, GROUP)]
    jobs.sort(key=lambda j: -settings(*j[:4])[1] * (20 if j[2] != "fast" else 1))
    got = {}
    for job, out in pool.imap_unordered(group, jobs, chunksize=1):
        got.setdefault(job[:4], {})[job[5]] = out
    return {key: [parts[k] for k in sorted(parts)] for key, parts in got.items()}


def pooled(groups, limit):
    """Line G on [(group, exact value)]."""
    pull = np.array([(g["value"] - truth) / g["error"] for g, truth in groups])
    student = np.array([g["error_scatter"] >= g["error"] for g, _ in groups])
    dof = groups[0][0]["dof"]
    one = np.where(student, errors.student_factor(dof, 0.6827), 1.0)
    two = np.where(student, errors.student_factor(dof, 0.9545), 2.0)
    s1, s2, p, ok = shares(pull, one, two, limit)
    z = float(pull.mean() * math.sqrt(len(pull)))
    return ok and abs(z) < Z[limit], f"{len(pull)} groups: within 1 error {s1:.3f}, 2 errors {s2:.3f} (p {p:.3g}); mean pull x sqrt(n) {z:+.2f}"


def describe(r):
    return (f"A2 z {r['z']:+.2f}; B2 {r['share1']:.3f}/{r['share2']:.3f} (p {r['p']:.3g}); C2 mean pull {r['mean_pull']:+.3f}; "
            f"frozen {r['frozen']}/{r['chains']}; flagged groups {r['flagged']:.0%} {r['flags']}; width {r['pull_width']:.3f}, "
            f"rms error/scatter {r['rms_error_over_scatter']:.3f}, trusted {r['trusted_share']:.0%}")


def table_of(data, limit):
    return {(*key, q): judge([g[q] for g in groups], S.exact_values(*key[:2])[q], q == "c" or key[2] == "py_rf", limit)
            for key, groups in data.items() for q in groups[0]}


def failing(rows):
    return {key for key, r in rows.items() if not r["S"] or (in_use(*key) and not r["U"])}


if __name__ == "__main__":
    if sys.argv[1:] == ["bias"]:
        bias()
        raise SystemExit
    mean_lines = json.loads(A3.read_text())             # line A3 runs first
    gate = Gate("G24b", "The revised error tool: right or flagged, on every chain")
    with Pool(4) as pool:
        first = collect(pool, CONDITIONS, "g24b", 1)
        rows = table_of(first, P_LINE)
        redo = {key[:4] for key in failing(rows)}
        print(f"{len(redo)} conditions repeated with four times the chains", flush=True)
        second = collect(pool, [c for c in CONDITIONS if (c[0], c[1], c[2], c[4]) in redo], "g24b/repeat", 4) if redo else {}
        again = table_of(second, P_REPEAT)

        used = [key for key in rows if in_use(*key)]
        groups = [(g[key[4]]["group"], S.exact_values(*key[:2])[key[4]]) for key in used for g in first[key[:4]]]
        g_ok, g_text = pooled(groups, P_LINE)
        if not g_ok:
            fresh = collect(pool, [c for c in CONDITIONS if (c[0], c[1], c[2], c[4]) in {k[:4] for k in used}], "g24b/repeat", 4)
            g_ok, more = pooled([(g[key[4]]["group"], S.exact_values(*key[:2])[key[4]]) for key in used for g in fresh[key[:4]]], P_REPEAT)
            g_text += "; REPEAT " + more

        cold = [S.chain("cell11", 6.0, f"g24b/frozen/{k}", 2000, 1, S.sweeps_of(S.exact_values("cell11", 6.0)["tau_slow"], 20),
                        energy_only=True)["energy"] for k in range(200)]

    for f, b, kind, _, t in CONDITIONS:
        for q in first[(f, b, kind, t)][0]:
            key = (f, b, kind, t, q)
            r, a = rows[key], again.get(key)
            name = f"{f} {kind} beta {b} {t}{'' if t == '2L*' else ' tau_E'} {q}"
            for line in ("S", "U") if in_use(*key) else ("S",):
                passed = r[line] or bool(a and a[line])
                gate.line(f"{line} {name}", passed, describe(r) + (f"; REPEAT {describe(a)}" if a and not r[line] else ""))
            if r["rms_error_over_scatter"] > 1.25:
                gate.finding("S3", f"cautious: {name}: rms error / scatter {r['rms_error_over_scatter']:.2f}")
    gate.line("G groups of eight, all conditions of U pooled", g_ok, g_text)

    parts = [errors.mean_with_error(list(e / 11)) for e in cold]
    constant = [e.max() == e.min() for e in cold]
    right = all((r["frozen"], r["trusted"]) == (True, False) if c else not r["frozen"] for r, c in zip(parts, constant))
    flags = [errors.combine_series([list(e) for e in cold[k:k + GROUP]], slow_time=1.0)["flags"] for k in range(0, 200, GROUP)]
    gate.line("F frozen chains", right and all("frozen" in x for x in flags),
              f"{sum(constant)} of 200 chains constant, {sum(r['frozen'] for r in parts)} frozen; {sum('frozen' in x for x in flags)} of 25 groups flagged")

    for r in mean_lines:
        gate.line(f"A3 mean energy, {r['fixture']} beta 3", r["passed"], r["detail"])
        if not r["passed"]:
            gate.finding("S1", f"mean energy of the compiled sampler on {r['fixture']} at beta 3: {r['detail']}")

    c_rows = {t: [key for key in used if key[3] == t and key[4] == "c"] for t in (4000, 16000)}
    fits = [t for t in (4000, 16000) if all(rows[k]["ok"]["B2"] or (k in again and again[k]["ok"]["B2"]) for k in c_rows[t])]
    print(f"rule U5: shortest length for the specific heat: {fits[0] if fits else 'none of the two'} tau_E")
    outside = [k for k in rows if k[2] == "fast" and k[3] != "2L*" and k[:2] in USABLE and k[4] != "index" and not in_use(*k)]
    print(f"on the list of U but shorter than L* slow times: {outside}")
    out = [{"condition": k[:4], "quantity": k[4], "readings": settings(*k[:4])[1], "slow_time": settings(*k[:4])[3].get(k[4]),
            "in_U": in_use(*k), "first": r, "repeat": again.get(k)} for k, r in rows.items()]
    (RECORDS / "G24b_table.json").write_text(json.dumps({"L_star": errors.L_STAR, "U5_tau_E": fits[0] if fits else None, "rows": out}, indent=1))
    gate.close()
