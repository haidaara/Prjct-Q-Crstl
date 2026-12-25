"""G24P. The error bar of the width W2 (gates/protocols/plan-gaps.md, 25 December 2026, 20:38 UTC)

The plan of 11 December asks the coverage of the error bars of energy, specific heat, width and the odd quantity; no gate had a line for the width, and the stiffness rests on it.
Here G24b's certified lines (gates/g24b_certified.py at 262de45, the rules of gates/g24b_revised_error_tool.py) for W2 on the conditions with an exact value: 29 tiles, beta 1, 2, 3.
- R. The chains are those of G24b (same seeds; the width is read beside the energy): the energy's row in gates/records/G24b_certified_table.json comes back, text for text.
- Z. `certified` is true exactly if there are no flags; eight chains of 100 slow times have the flag "short" and are not certified.
- K. The certified groups alone: shares at 1 and 2 errors not below 0.683 and 0.954 (one-sided binomial, p > 0.001) and |mean pull| sqrt(groups) < 3.29, where 200 or more groups are
  certified; else a record.
- S and U. All chains: |mean - exact| < 3.29 errors of the mean, the shares as in K, |mean pull| < 0.2; U: at most 10% of the groups with a flag other than "no plateau".
- A condition in which the tool trusts fewer than three in four chains is unjudged and counted.
A failed K, S or U is repeated once with fresh seeds and four times the chains at p > 0.01 and 2.58.

Choices of the runner before the run: the lengths of G24b, 4,000 and 16,000 tau_E (2,000 to 9,400 of the slowest even time; W2 does not change under the half turn, so the even time is its
slowest), 256 and 125 groups of 8 chains (2,048 and 1,000 chains, as in the certified part). Exact W2: the Boltzmann mean over the listing, the width of every state by the sampler's own
`width` and by `measures.perp.perp_width`, equal to 1e-12. The loop in C (gates/g24p_width.c) must give the energies of the old loop number for number and the sampler's `width` to 1e-12.
The first run stopped at that check (21:01 UTC, before any number was judged): in a long chain the coordinates of all vertices walk away together, and the loop took the square of their mean from
the mean square (1.6e-12 lost). The loop now counts from vertex 0 in whole numbers; the limit stays, and all chains are made from the start.

Run:  python gates/g24p_width.py [WORKERS]
"""
import ctypes
import json
import math
import os
import pickle
import subprocess
import sys
import tempfile
from multiprocessing import Pool
from pathlib import Path

os.environ["OMP_NUM_THREADS"] = os.environ["OPENBLAS_NUM_THREADS"] = "1"

import numpy as np

import chain_loop as loop
import g18_exact_counts as G
import g24b_certified as certified
import g24b_revised_error_tool as B
import stage3_chains as S
from common import P_LINE, P_REPEAT, RECORDS, ROOT, Gate
from src.measures.perp import perp_width
from src.sampler import errors
from src.sampler.fast import FastSampler

STORE, FIXTURE, BETAS, TIMES = ROOT / "data" / "gates" / "g24p", "cell29", (1.0, 2.0, 3.0), (4000, 16000)
_LOOP = None


def library():
    global _LOOP
    if _LOOP is None:
        out = Path(tempfile.gettempdir()) / f"g24p_width_{os.getpid()}.so"
        subprocess.run(["cc", "-O2", "-shared", "-fPIC", "-o", str(out), str(ROOT / "gates" / "g24p_width.c")], check=True)
        _LOOP = ctypes.CDLL(str(out)).loop_width
        _LOOP.restype = ctypes.c_longlong
        out.unlink()
    return _LOOP


def chain(beta, seed, samples, discard):
    """(energy, W2) after every sweep; the sampler of `stage3_chains.chain`."""
    s, at, long = FastSampler(S.start(FIXTURE), beta, seed=seed), loop._at, ctypes.c_longlong
    s.run(discard)
    e, w, columns = np.empty(samples), np.empty(samples), np.ascontiguousarray(s._columns, dtype=np.float64)
    s.energy = library()(ctypes.cast(s._lib.qc_run, ctypes.c_void_p), s.n, at(s.nb), at(s.idx), at(s.coord), at(s._pacc), at(s.pick), at(s.accept), at(s._counts), at(columns),
                         long(s.energy), long(1), long(samples), at(e), at(w))
    s.attempts += samples * s.n
    s.verify()
    if abs(s.width() - w[-1]) > 1e-12:
        raise AssertionError(f"width {s.width()} by the sampler, {w[-1]} by the loop")
    return e, w


def exact_width():
    """{beta: exact mean of W2}"""
    lst, widths = G.listing(FIXTURE), []
    for i in range(len(lst)):
        st = lst.state(i)
        a, b = FastSampler(st, 1.0, seed="g24p").width(), perp_width(st)["W2"]
        if abs(a - b) > 1e-12:
            raise AssertionError(f"state {i}: width {a} by the sampler, {b} by the measure")
        widths.append(b)
    return {b: float(lst.mean(widths, b)) for b in BETAS}


def group(job):
    """Eight chains of G24b, as g24b_certified.group: energy and width."""
    beta, times, tag, first = job
    path = STORE / f"{beta}_{times}_{tag.replace('/', '-')}_{first}.pkl"
    if path.exists():
        return job, pickle.loads(path.read_bytes())
    x, samples, discard, slow = B.settings(FIXTURE, beta, "fast", times)
    series, out = [chain(beta, f"{tag}/{FIXTURE}/fast/{beta}/{times}/{k}", samples, discard) for k in range(first, first + B.GROUP)], {}
    for q, rows in (("energy", [list(e / x["tiles"]) for e, _ in series]), ("W2", [list(w) for _, w in series])):
        c = errors.combine_series(rows, slow_time=slow["energy"])
        out[q] = {"chains": [(r["mean"], r["error"], r["trusted"], r["frozen"]) for r in c["chains"]], "group": {k: c[k] for k in certified.KEEP}}
    STORE.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_bytes(pickle.dumps(out))
    temp.replace(path)
    return job, out


def collect(pool, points, tag, scale):
    jobs = [(b, t, tag, k * B.GROUP) for b, t in points for k in range(scale * (256 if t == 4000 else 125))]
    got = {}
    for job, out in pool.imap_unordered(group, sorted(jobs, key=lambda j: -j[1]), chunksize=1):
        got.setdefault(job[:2], {})[job[3]] = out
    return {key: [parts[k] for k in sorted(parts)] for key, parts in got.items()}


def judged(groups, truth, limit):
    """(row of lines S and U, certified_only of line K)"""
    rows = [g["W2"] for g in groups]
    return B.judge(rows, truth, False, limit), certified.certified_only(rows, truth, limit)


if __name__ == "__main__":
    gate = Gate("G24P", "The error bar of the width, 29 tiles")
    truth = exact_width()
    for b in BETAS:
        if not np.array_equal(chain(b, "g24p/check", 3000, 50)[0], loop.chain(FIXTURE, b, "g24p/check", 3000, 1, 50)["energy"]):
            raise SystemExit("The new loop does not give the energies of the old one.")
    print("  exact W2:", {b: round(v, 8) for b, v in truth.items()}, flush=True)
    points = [(b, t) for b in BETAS for t in TIMES]
    with Pool(int(sys.argv[1]) if len(sys.argv) > 1 else 2) as pool:
        first = collect(pool, points, "g24b", 1)
        rows = {p: judged(first[p], truth[p[0]], P_LINE) for p in points}
        redo = [p for p in points if rows[p][0]["trusted_share"] >= 0.75 and (not rows[p][0]["S"] or not rows[p][0]["U"] or rows[p][1][1] is False)]
        second = collect(pool, redo, "g24p/repeat", 4) if redo else {}
    again = {p: judged(second[p], truth[p[0]], P_REPEAT) for p in redo}

    old = {(r["condition"][1], r["condition"][3]): r["first"]["detail"] for r in json.loads((RECORDS / "G24b_certified_table.json").read_text())
           if r["condition"][0] == FIXTURE and r["condition"][1] in BETAS and r["quantity"] == "energy"}
    new = {(b, t): certified.certified_only([g["energy"] for g in first[b, t]], S.exact_values(FIXTURE, b)["energy"], P_LINE)[2] for b, t in points}
    gate.line("R the energy's rows of G24b come back", all(old[p] == new[p] for p in points), f"{sum(old[p] == new[p] for p in points)} of {len(points)} texts equal; e.g. {new[points[0]]}")
    every = [g["W2"]["group"] for groups in [*first.values(), *second.values()] for g in groups]
    wrong = sum(g["certified"] != (not g["flags"]) for g in every)
    gate.line("Z certified exactly if no flag", wrong == 0, f"{len(every)} groups, {sum(g['certified'] for g in every)} certified, {wrong} wrong")
    _, _, discard, slow = B.settings(FIXTURE, 2.0, "fast", 4000)
    c = errors.combine_series([list(chain(2.0, f"g24p/short/{k}", math.ceil(100 * slow["energy"]), discard)[1]) for k in range(B.GROUP)], slow["energy"])
    gate.line("Z a short group", "short" in c["flags"] and not c["certified"], f"100 slow times: flags {c['flags']}, certified {c['certified']}")
    for b, t in points:
        name, (r, kept), more = f"beta {b}, {t} tau_E, W2", rows[b, t], again.get((b, t))
        if r["trusted_share"] < 0.75:
            for line in "KSU":
                gate.unjudged(f"{line} {name}", f"the tool trusts {r['trusted_share']:.0%} of the chains", B.describe(r))
            continue
        if kept[1] is None:
            print(f"  record K {name}: {kept[2]}")
        else:
            gate.line(f"K {name}", kept[1] or bool(more and more[1][1]), kept[2] + (f"; REPEAT {more[1][2]}" if more and not kept[1] else ""))
        for line in "SU":
            gate.line(f"{line} {name}", r[line] or bool(more and more[0][line]), B.describe(r) + (f"; REPEAT {B.describe(more[0])}" if more and not r[line] else ""))
    (RECORDS / "G24P_table.json").write_text(json.dumps([{"condition": p, "exact": truth[p[0]], "first": rows[p][0], "certified": rows[p][1][3], "repeat": again[p][0] if p in again else None}
                                                         for p in points], indent=1))
    gate.close()
