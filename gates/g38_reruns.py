"""G38. A random 5% of the run conditions of the M4, M5 and M6 exit tests, rerun from their seeds
at the head of the gates branch, must give the committed numbers digit for digit.

The draw (random.Random("G38"), fixed before the run):
  M4 part 9 "big": 3 of its 48 runs (task_big, Python samplers on 76/199 tiles and the patch);
     compared: mean, error, tau_int, c, c_error, attempts, moves, half means
     (docs/m4/logs/exit_test.json, NUMBERS["big"], matched by seed).
  M4 part 7 "kernel": 1 of its 18 jobs (task_kernel); compared: chi2, dof, prob, states visited,
     impossible steps, flow statistics.
  M5 part 1 histograms: 1 of 16 (histogram_job); compared: chi2, dof, p, states seen
     (docs/m5/logs/exit_test.json part1).
  M5 part 3: 1 of the 16 temperatures of the 29-tile cell (its 8 chains, production.small_settings,
     analysis.point); compared: e, e error, c, c error (part3 rows).
  M6 part 3: 2 of its 35 holding conditions (runs from their production seeds into a fresh
     store); compared: the line of docs/m6/logs/exit_test.log for that cell and beta, text equal
     ("reached energy 2 in k/n = ... ; median ... sweeps; nine runs in ten by ...").
  (Only conditions whose committed numbers are stored per condition can be compared digit for
  digit; per-run stores of M5-M7 are not in git. M6 parts with whole-part statistics are
  covered by G39's dry rerun.)
Pass line: every compared number equal (floats bit for bit as stored in JSON; text equal).

Amendment 2 (gates thread, 22 December 2026, after the run on the fixed code, which is kept in
gates/records/first-runs/): floating-point results are equal within 1e-12 of themselves; integers,
counts, energies, states and texts exactly. Why: the error of e of M5 part 3 came out as
1.6622776631469124e-05 against the recorded 1.6622776631468806e-05 (2 parts in 10^14). The code before
the door fixes gives the same new digits on this machine, so it is the machine's arithmetic in the
error sums and not the fixes. For the thesis (class S3): states and counts reproduce bit for bit
across machines, error bars to 1e-12. The three M4 lines belong to finding 3 (old error tool) and
stay failed until M4 is requoted.
"""
import json
import random
import sys
import tempfile
from pathlib import Path

from common import Gate, ROOT

sys.argv = [sys.argv[0]]          # the M4 exit test reads its flags from argv at import
rng = random.Random("G38")


def same(a, b):
    if isinstance(a, float) or isinstance(b, float):
        return a == b or (a != a and b != b) or abs(a - b) <= 1e-12 * max(abs(a), abs(b))
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return a == b


def m4(gate):
    # Amendment 1 (the first run crashed here before any rerun): the M4 exit test imports its own
    # "common" module by bare name, which this gate's common module shadowed.
    mine = sys.modules.pop("common")
    try:
        import scripts.m4.exit_test as X
    finally:
        sys.modules["m4_common"] = sys.modules.get("common")
        sys.modules["common"] = mine
    log = json.loads((ROOT / "docs/m4/logs/exit_test.json").read_text())
    # the job lists of parts 9 and 7, as built there with SCALE = 1
    jobs = []
    for system in ((3, 2), (5, 3)):
        for kind in ("metropolis", "rejection_free"):
            for k in range(8):
                jobs.append((kind, system, 1.0, 6000 + len(jobs), 2000, 16384))
    for kind in ("metropolis", "rejection_free"):
        for k in range(4):
            jobs.append((kind, (5, 3), 3.0, 6000 + len(jobs), 2000, 16384))
    for kind in ("metropolis", "rejection_free"):
        for k in range(4):
            jobs.append((kind, "reference", 1.0, 6000 + len(jobs), 300, 1200))
    big = {r["seed"]: r for r in log["big"]}
    chosen = rng.sample(jobs, 3)
    kjobs = []
    for name, attempts, moves in (("cell11", 400000, 150000), ("cell29", 2000000, 400000), ("patch36", 2000000, 400000)):
        for beta in X.BETAS:
            kjobs.append(("metropolis", name, beta, 4000 + len(kjobs), attempts))
            kjobs.append(("rejection_free", name, beta, 4000 + len(kjobs), moves))
    kchosen = rng.choice(kjobs)
    X.part_listing()                 # fills X.SYSTEMS (listings of the fixtures), as main() does first
    import multiprocessing
    with multiprocessing.get_context("fork").Pool(4) as pool:
        out = pool.map(X.task_big, chosen) + [pool.apply(X.task_kernel, (kchosen,))]
    keys = ["mean", "error", "tau_int", "c", "c_error", "attempts", "moves", "half_means"]
    for args, r in zip(chosen, out[:3]):
        ref = big[args[3]]
        diff = [k for k in keys if not same(ref[k], list(r[k]) if isinstance(r[k], tuple) else r[k])]
        gate.line(f"M4 big run seed {args[3]} ({args[0]}, {args[1]}, beta {args[2]})", not diff,
                  f"differ: {[(k, ref[k], r[k]) for k in diff][:3]}; mean {r['mean']!r}")
    r = out[3]
    ref = next(x for x in log["kernel"] if x["kind"] == kchosen[0] and x["name"] == kchosen[1] and x["beta"] == kchosen[2])
    keys = ["chi2", "dof", "prob", "states_visited", "impossible"] + (["flow_rms", "flow_max"] if kchosen[0] == "metropolis" else ["wait_z", "first_attempt_z"])
    diff = [k for k in keys if not same(ref.get(k), r.get(k))]
    gate.line(f"M4 kernel job {kchosen[:4]}", not diff, f"differ: {[(k, ref.get(k), r.get(k)) for k in diff][:3]}; chi2 {r['chi2']!r}")


def m5(gate):
    import scripts.m5.common as C
    store = Path(tempfile.mkdtemp(prefix="g38_m5_"))
    C.STORE = store
    import scripts.m5.exit_test as X
    from scripts.m5.analysis import point
    from scripts.m5.production import small_settings
    log = json.loads((ROOT / "docs/m5/logs/exit_test.json").read_text())
    jobs = [(tiles, beta, seed, 200_000 if tiles == 29 else 100_000)
            for tiles in (11, 29) for beta in (0.5, 1.0, 2.0, 3.0) for seed in (0, 1)]
    job = rng.choice(jobs)
    r = X.histogram_job(job)
    ref = next(x for x in log["part1"]["histograms"] if (x["tiles"], x["beta"], x["seed"]) == job[:3])
    diff = [k for k in ("chi2", "dof", "p", "states_seen", "every") if not same(ref[k], r[k])]
    gate.line(f"M5 part 1 histogram {job}", not diff, f"differ: {[(k, ref[k], r[k]) for k in diff]}; chi2 {r['chi2']!r}")
    settings = small_settings()
    betas = sorted({s["beta"] for s in settings})
    beta = rng.choice(betas)
    p = point([s for s in settings if s["beta"] == beta])
    ref = next(x for x in log["part3"]["rows"] if x["beta"] == beta)
    got = {"e": p["e"]["mean"], "e_error": p["e"]["error"], "c": p["c"]["mean"], "c_error": p["c"]["error"]}
    diff = [k for k in got if not same(ref[k], got[k])]
    gate.line(f"M5 part 3, 29 tiles, beta {beta}: 8 chains", not diff, f"differ: {[(k, ref[k], got[k]) for k in diff]}; e {got['e']!r}")


def m6(gate):
    import scripts.m6.common as C
    C.RUNS = Path(tempfile.mkdtemp(prefix="g38_m6_"))
    import scripts.m6.exit_test as X
    from scripts.m6 import parts as P
    names = sorted(P.conditions("p3"))
    text = (ROOT / "docs/m6/logs/exit_test.log").read_text().splitlines()
    for name in rng.sample(names, 2):
        _, _, tiles, beta = name.split("_")
        specs = P.conditions("p3")[name]
        res = C.run_condition(name, specs)
        done = sum(r["first_passage"] is not None for r in res)
        line = (f"    beta {float(beta)}: reached energy 2 in {X.rate(done, len(res))}; median {X.fmt_time(X.median_ci(res))} sweeps; "
                f"nine runs in ten by {X.fmt_time(X.median_ci(res, q=0.9))}")
        # the log lists the betas under a header line naming the cell
        start = next(i for i, l in enumerate(text) if l.startswith(f"  {tiles} tiles (holding temperature"))
        block = text[start + 1:start + 1 + len(P.HOLD_BETAS)]
        found = line in block
        gate.line(f"M6 part 3 condition {name} ({len(res)} runs)", found,
                  f"new: {line.strip()} | committed: {next((b.strip() for b in block if b.startswith(f'    beta {float(beta)}:')), 'none')}")


if __name__ == "__main__":
    gate = Gate("G38", "A random 5% of M4-M6 exit-test conditions rerun from their seeds")
    m4(gate)
    m5(gate)
    m6(gate)
    for l in gate.lines:
        if not l["passed"]:
            gate.finding("S1", f"{l['name']}: {l['detail'][:200]} (for the Fable thread to weigh)")
    gate.close()
