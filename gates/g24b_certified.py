"""G24b, follow-up (review R4 of the error tool): the word "certified", and the specific heat's own rule.

Protocol: gates/protocols/error-tool-revision.md, Sec. 12, point R4-3 (gates thread, 23 December 2026). The conditions
of G24b with the compiled sampler, with G24b's chains (same seeds, so the same groups; the store of G24b kept neither
`certified` nor the energy series, so the chains are run again), and the revised tool with changes E9 to E11.

Lines:
- R. The energy groups of G24b's store come back with the same value, error and flags.
- Z. On every group and quantity `certified` is true exactly if there are no flags; and a group of eight chains made
  short on purpose (29-tile cell, beta 2, 100 slow times each) has the flag "short" and is not certified.
- K. The certified groups alone, per condition, length and quantity: mean pull and the shares of intervals that hold the
  exact value. A pass line where 200 or more groups are certified, judged as line G of G24b: shares at 1 and 2 errors not
  below 0.683 and 0.954 (one-sided binomial, p > 0.001) and |mean pull| sqrt(groups) < 3.29; one repeat with fresh seeds
  and four times the groups at p > 0.01 and 2.58. Else a record.
- S and U of the specific heat, as in G24b, with the flags of `errors.combine_specific_heat`.

Choices of the runner, fixed before the run:
- 125 groups a condition can never reach the 200 of line K, so the conditions of 4,000 tau_E get 256 groups (the first
  125 are G24b's). Lines S and U use all groups of a condition.
- Beside the shares of line G stand, as a record, those of the interval of Sec. 12, max(t(7, q) x scatter error,
  z(q) x internal error) with q = 0.683 and 0.954.
- The chains are read by the loop in C of `chain_loop.py` (added 23 December 2026, 13:36 UTC, the run was 5% done): the same
  series as `stage3_chains.chain`, number for number, checked on every fixture before the run starts.
- A failed line S or U is repeated as in G24b: fresh seeds, four times the chains, p > 0.01.

  python gates/g24b_certified.py
"""
import json
import math
import os
import pickle
from multiprocessing import Pool

os.environ["OMP_NUM_THREADS"] = os.environ["OPENBLAS_NUM_THREADS"] = "1"      # one thread per worker

import numpy as np

import chain_loop as loop
import g24b_revised_error_tool as B
import stage3_chains as S
from common import P_LINE, P_REPEAT, RECORDS, ROOT, Gate
from src.sampler import errors

STORE = ROOT / "data" / "gates" / "g24b_certified"
FAST = [c for c in B.CONDITIONS if c[2] == "fast"]
LEAST = 200
KEEP = ("value", "error", "error_scatter", "error_internal", "dof", "flags", "certified")
QUANTITIES = ("energy", "flippable", "index", "c")


def group(job):
    """Eight chains of G24b: {quantity: {"chains": [(value, error, trusted, frozen)], "group": ...}}."""
    fixture, beta, times, tag, first = job
    path = STORE / ("_".join(str(v).replace("/", "-").replace("*", "") for v in job) + ".pkl")
    if path.exists():
        return job, pickle.loads(path.read_bytes())
    x, samples, discard, slow = B.settings(fixture, beta, "fast", times)
    series = [loop.chain(fixture, beta, f"{tag}/{fixture}/fast/{beta}/{times}/{k}", samples, 1, discard)
              for k in range(first, first + B.GROUP)]
    out = {}
    for q in ("energy", "flippable", "index"):
        c = errors.combine_series([list(s[q] / x["tiles"] if q == "energy" else s[q]) for s in series], slow_time=slow[q])
        out[q] = {"chains": [(r["mean"], r["error"], r["trusted"], r["frozen"]) for r in c["chains"]],
                  "group": {k: c[k] for k in KEEP}}
    c = errors.combine_specific_heat([list(s["energy"]) for s in series], beta, x["tiles"], slow_time=slow["c"])
    out["c"] = {"chains": [(v, e or 0.0, True, e is None) for v, e in c["chains"]], "group": {k: c[k] for k in KEEP}}
    STORE.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_bytes(pickle.dumps(out))
    temp.replace(path)
    return job, out


def groups_of(condition, scale):
    n = condition[3] // B.GROUP
    return scale * (256 if condition[4] == 4000 else n)


def collect(pool, conditions, tag, scale):
    """{(fixture, beta, "fast", times): [groups in the order of their seeds]}."""
    jobs = [(f, b, t, tag, k * B.GROUP) for f, b, _, r, t in conditions for k in range(groups_of((f, b, _, r, t), scale))]
    jobs.sort(key=lambda j: -B.settings(j[0], j[1], "fast", j[2])[1])
    got = {}
    for job, out in pool.imap_unordered(group, jobs, chunksize=1):
        got.setdefault((job[0], job[1], "fast", job[2]), {})[job[4]] = out
    return {key: [parts[k] for k in sorted(parts)] for key, parts in got.items()}


def certified_only(groups, truth, limit):
    """Line K for one quantity: (number certified, passed or None, text, numbers)."""
    use = [g["group"] for g in groups if g["group"]["certified"]]
    n = len(use)
    if not n:
        return 0, None, f"0 of {len(groups)} groups certified", {"certified": 0, "groups": len(groups)}
    ok, text = B.pooled([(g, truth) for g in use], limit)
    off = np.array([g["value"] - truth for g in use])
    shares = []
    for q, sigma in ((0.6827, 1), (0.9545, 2)):
        half = [max(errors.student_factor(g["dof"], q) * g["error_scatter"], sigma * g["error_internal"]) for g in use]
        shares.append(float((abs(off) < np.array(half)).mean()))
    pull = float((off / np.array([g["error"] for g in use])).mean())
    text = f"{n} of {len(groups)} groups certified; {text}; mean pull {pull:+.3f}; interval of Sec. 12: {shares[0]:.3f}, {shares[1]:.3f}"
    return n, (ok if n >= LEAST else None), text, {"certified": n, "groups": len(groups), "mean_pull": pull, "interval": shares, "detail": text}


def same_as_store(got):
    """Line R: (groups compared, groups that differ)."""
    seen = differ = 0
    for (f, b, _, t), groups in got.items():
        for k, g in enumerate(groups):
            path = B.STORE / f"{f}_{b}_fast_{str(t).replace('*', '')}_g24b_{k * B.GROUP}.pkl"
            if path.exists():
                old = pickle.loads(path.read_bytes())["energy"]["group"]
                seen += 1
                differ += any(old[x] != g["energy"]["group"][x] for x in ("value", "error", "flags"))
    return seen, differ


if __name__ == "__main__":
    gate = Gate("G24b_certified", "The certified groups, and the specific heat with its own rule")
    if not all(loop.same_as_python(f, 2.0) for f in S.FIXTURES):
        raise SystemExit("The loop in C does not give the series of the Python loop.")
    with Pool(4) as pool:
        first = collect(pool, FAST, "g24b", 1)
        truth = {(key, q): S.exact_values(*key[:2])[q] for key in first for q in QUANTITIES}
        heat = {key: B.judge([g["c"] for g in groups], truth[key, "c"], True, P_LINE) for key, groups in first.items()}
        kept = {(key, q): certified_only([g[q] for g in groups], truth[key, q], P_LINE) for key, groups in first.items() for q in QUANTITIES}
        redo = {key for key, r in heat.items() if not r["S"] or (B.in_use(*key, "c") and not r["U"])} | \
               {key for (key, _), r in kept.items() if r[1] is False}
        print(f"{len(redo)} conditions repeated with four times the chains: {sorted(redo, key=str)}", flush=True)
        second = collect(pool, [c for c in FAST if (c[0], c[1], c[2], c[4]) in redo], "g24b/repeat", 4) if redo else {}

    seen, differ = same_as_store(first)
    gate.line("R the energy groups of G24b come back the same", seen > 0 and differ == 0, f"{seen} groups compared, {differ} differ")
    every = [g[q]["group"] for groups in [*first.values(), *second.values()] for g in groups for q in QUANTITIES]
    wrong = sum(g["certified"] != (not g["flags"]) for g in every)
    gate.line("Z certified exactly if no flag", wrong == 0, f"{len(every)} groups, {sum(g['certified'] for g in every)} certified, {wrong} wrong")
    x, _, discard, slow = B.settings("cell29", 2.0, "fast", 4000)
    short = [list(S.chain("cell29", 2.0, f"g24b/short/{k}", math.ceil(100 * slow["energy"]), 1, discard, "fast")["energy"]) for k in range(B.GROUP)]
    for name, c in (("energy", errors.combine_series(short, slow["energy"])),
                    ("specific heat", errors.combine_specific_heat(short, 2.0, x["tiles"], slow["c"]))):
        gate.line(f"Z a short group, {name}", "short" in c["flags"] and not c["certified"], f"100 slow times: flags {c['flags']}, certified {c['certified']}")

    table = []
    for f, b, kind, _, t in FAST:
        key = (f, b, kind, t)
        name = f"{f} beta {b} {t}{'' if t == '2L*' else ' tau_E'}"
        for q in QUANTITIES:
            n, ok, text, numbers = kept[key, q]
            more = None
            if ok is None:
                print(f"  record K {name} {q}: {text}")
            else:
                if not ok:
                    _, ok, again, more = certified_only([g[q] for g in second[key]], truth[key, q], P_REPEAT)
                    text, ok = f"{text}; REPEAT {again}", bool(ok)
                gate.line(f"K {name} {q}", ok, text)
            table.append({"condition": key, "quantity": q, "first": numbers, "repeat": more})
        r = heat[key]
        a = B.judge([g["c"] for g in second[key]], truth[key, "c"], True, P_REPEAT) if key in second else None
        for line in ("S", "U") if B.in_use(*key, "c") else ("S",):
            gate.line(f"{line} {name} specific heat", r[line] or bool(a and a[line]),
                      B.describe(r) + (f"; REPEAT {B.describe(a)}" if a and not r[line] else ""))
        table.append({"condition": key, "quantity": "c, all groups", "first": r, "repeat": a})
    (RECORDS / "G24b_certified_table.json").write_text(json.dumps(table, indent=1))
    gate.close()
