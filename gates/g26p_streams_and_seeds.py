"""G26P. The two streams of the compiled kernel, and every seed of the production scripts of M4 to M7 (gates/protocols/plan-gaps.md)

A. Seeds "G26P/A/0" to "G26P/A/19", 76 vertices (even, so the halves are equal), 1e7 numbers of each stream from the kernel's own ``qc_draw``; the streams
   are made from the seed as `FastSampler` makes them, and a run of 100 sweeps must leave the pick stream where 7,600 draws leave it. x = (pick + 1/2) / 76,
   y = acceptance number. Line per lag k = -2..2 (y drawn k places after x): r_k sqrt(N) summed over the seeds and divided by sqrt(20), two-sided normal p.
   The 2 x 2 x 2 table: attempts 2j and 2j + 1 (disjoint, so that the triples are independent), pick half now, pick half one later, acceptance half now;
   chi-square of all seeds together, 7 degrees of freedom. Beside them: the scatter over the seeds (sum of squares on 20), and the table of the pairs
   (2j + 1, 2j + 2). In the Metropolis kernel an acceptance number is drawn only for an uphill move, so in a run the lag between the streams grows without
   end; the lines read the streams number by number as the protocol says.
   Planted: the acceptance stream made with the seed text of the pick stream (lag 0) and the same one place on (lag 1); both must be refused.
   Added on 25 December, 18:37 UTC, after the first run, in which this planted line FAILED (z 1 and 1; it stays in the record as failed): the vertex is the remainder of a
   64-bit number by 76 and the acceptance number its upper 53 bits, so even one and the same number gives a vertex and an acceptance number without correlation. The lines
   per lag have no power against a shared stream. Two lines answer for it: (a) power against a fault they can see: in one attempt of a hundred the vertex is the upper part of
   the acceptance number itself (floor of 76 u), in place and one place on; (b) shared numbers are looked for directly: the acceptance numbers read from the accept stream and
   those read from the pick stream, 1e7 each, have no more values in common than chance gives (1e14 / 2^53 = 0.011 per seed); the pick stream moved by 1 or by 5,000,000 places
   is planted and must be found.
B. The list gates/records/G26P_seeds.txt: every run of scripts/m4 to scripts/m7, from the job lists and settings functions of the scripts themselves (M4's by
   putting a recorder in place of its ``run_jobs``), and compared with the stores that still exist: M5's 768 chains and M4's 117 stored jobs of the full
   exit test one to one, the stored dry runs of M6 and M7 against the dry lists. M6's and M7's stores of December are gone with their machines.
   A run is (script, sampler, system, temperature or schedule, start, lengths, seed); the same run read by two scripts is one run. What is hashed is
   repr(seed) + "/" + the name of the stream, so two runs share their streams when repr(seed) is the same; the list does not ask whether the
   generators differ (Python's in M4, xoshiro in the kernel), it only says so.
   For every pair of scripts that shares seeds the program says whether the numbers themselves are shared (same generator and the same way from seed to
   stream) and whether a number of a record combines the two runs as if they were independent (``PAIRS``, read by the runner in the records named there).
   Lines: (1) no seed twice inside one condition (runs that are averaged together), M5 included; (2) no seed in two runs of different conditions or
   milestones, M5's plain numbers excepted (G37 E); (3) every place in the scripts that makes a sampler or a random stream (found in their syntax trees) is
   covered by the list or named here with the reason why it makes no result; (4) the stores hold the runs of the list.

Run:  python gates/g26p_streams_and_seeds.py [WORKERS]
"""
import ast
import hashlib
import importlib.util
import json
import subprocess
import sys
from collections import Counter, defaultdict
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from scipy import stats

from common import P_LINE, RECORDS, ROOT, Gate
from scripts.m5.common import start_state
from src.sampler.fast import FastSampler, library, stream_seed

NUMBERS, SEEDS, N, LAGS = 10_000_000, 20, 76, (-2, -1, 0, 1, 2)
M4_STORE, OLD = Path("/tmp/w/m4cache/full"), Path("/tmp/w/t/data")


# ---------------------------------------------------------------------------- A. the two streams
def streams(seed, other=None):
    lib, out = library(), []
    for name in ("pick", other or "accept"):
        s = np.zeros(4, dtype=np.uint64)
        lib.qc_seed(stream_seed(seed, name), s)
        out.append(s)
    return lib, *out


def draw(seed, other=None, count=NUMBERS, skip=0):
    lib, pick, accept = streams(seed, other)
    p, a = np.empty(count, dtype=np.int32), np.empty(count + skip)
    lib.qc_draw(N, pick, accept, count, p, count + skip, a)
    return p, a[skip:], pick


def tables(p, a, first):
    now, later, low = p[first::2] < N // 2, p[first + 1::2] < N // 2, a[first::2] < 0.5
    m = min(len(now), len(later))
    return np.bincount(4 * now[:m] + 2 * later[:m] + low[:m], minlength=8)


def measure(p, a):
    x, y = (p + 0.5) / N, a
    z = []
    for k in LAGS:
        u, v = (x[:len(x) - k], y[k:]) if k >= 0 else (x[-k:], y[:len(y) + k])
        z.append(float(np.corrcoef(u, v)[0, 1] * len(u) ** 0.5))
    return z, tables(p, a, 0), tables(p, a, 1)


def shared(k, moved=None):
    """Values that occur among the first 1e7 acceptance numbers of the accept stream and of the pick stream (or, planted, of the pick stream moved on)."""
    ours = draw(f"G26P/A/{k}", other="pick")[1]
    theirs = draw(f"G26P/A/{k}")[1] if moved is None else draw(f"G26P/A/{k}", other="pick", skip=moved)[1]
    return int(len(np.intersect1d(ours, theirs)))


def one(k):
    return measure(*draw(f"G26P/A/{k}")[:2])


def part_a(gate, workers):
    s = FastSampler(start_state(N), 1.0, seed="G26P/A/0")
    s.run(100)
    if not np.array_equal(s.pick, draw("G26P/A/0", count=100 * s.n)[2]) or s.n != N:
        raise AssertionError("The numbers read here are not the ones a run uses.")
    with Pool(workers) as pool:
        got = pool.map(one, range(SEEDS))
    z = np.array([g[0] for g in got])
    for j, k in enumerate(LAGS):
        total = z[:, j].sum() / SEEDS ** 0.5
        p, scatter = 2 * stats.norm.sf(abs(total)), float((z[:, j] ** 2).sum())
        gate.line(f"A pick and acceptance number at lag {k:+d}", p > P_LINE,
                  f"correlation {total / (SEEDS * NUMBERS) ** 0.5:.2e} on {SEEDS} x {NUMBERS:,} pairs, z {total:.2f}, p {p:.3g}; over the seeds sum of squares "
                  f"{scatter:.1f} on {SEEDS}, p {stats.chi2.sf(scatter, SEEDS):.3g}")
    for name, w in (("even", 1), ("odd", 2)):
        t = sum(g[w] for g in got)
        chi = float(((t - t.mean()) ** 2 / t.mean()).sum())
        text = f"counts {t.tolist()}, chi-square {chi:.2f} on 7, p {stats.chi2.sf(chi, 7):.3g}"
        if w == 1:
            gate.line("A table of eight (pick half now, pick half one later, acceptance half)", stats.chi2.sf(chi, 7) > P_LINE, text)
        else:
            print(f"  beside: the same table from the {name} attempts: {text}")
    planted = [measure(*draw("G26P/A/0", other="pick", skip=k)[:2])[0] for k in (0, 1)]
    seen = [abs(planted[0][2]) > 10, abs(planted[1][1]) > 10]
    gate.line("A planted: one stream used for both jobs, and the same one place on", all(seen), f"z at the lag where it sits: {planted[0][2]:.0f}, {planted[1][1]:.0f}")
    picks, numbers, _ = draw("G26P/A/0")
    visible = []
    for k in (0, 1):
        mixed, at = picks.copy(), np.arange(0, NUMBERS - 1, 100)
        mixed[at] = (numbers[at + k] * N).astype(np.int32)
        visible.append(measure(mixed, numbers)[0][2 + k])
    gate.line("A planted, a fault that the lags can see: one vertex in a hundred made of the acceptance number, in place and one place on", min(map(abs, visible)) > 10,
              f"z at the lag where it sits: {visible[0]:.1f}, {visible[1]:.1f}")
    with Pool(workers) as pool:
        common = pool.map(shared, range(SEEDS))
    found = [shared(0, moved) for moved in (1, 5_000_000)]
    p = float(stats.poisson.sf(sum(common) - 1, SEEDS * NUMBERS ** 2 / 2 ** 53))
    gate.line("A no stretch of numbers shared by the two streams", p > P_LINE, f"{SEEDS} seeds, {NUMBERS:,} numbers of each stream: {sum(common)} equal values, chance gives "
              f"{SEEDS * NUMBERS ** 2 / 2 ** 53:.2f}, p {p:.3g}")
    gate.line("A planted: the pick stream itself, moved by 1 and by 5,000,000 places", found[0] >= NUMBERS - 1 and found[1] >= NUMBERS - 5_000_000, f"equal values found: {found[0]:,}, {found[1]:,}")
    return {"z": z.tolist(), "lags": LAGS, "tables": [g[1].tolist() for g in got], "shared values": common}


# ---------------------------------------------------------------------------- B. the seeds
CHILD = """
import json, sys
sys.argv = ["exit_test.py"] + {argv!r}
sys.path[:0] = [{m4!r}, {root!r}]
import exit_test as E
class Done(Exception): pass
got = []
def record(pool, task, jobs):
    got.append([task.__name__, [repr(j) for j in jobs]])
    raise Done
E.run_jobs = record
E.SYSTEMS.update((name, dict()) for name in E.builders())
for part in {parts!r}:
    try: getattr(E, part)(None)
    except Done: pass
print("@@" + json.dumps(got))
"""
M4_PARTS = ("part_histograms", "part_mean_clock", "part_kernel", "part_old_rule", "part_big", "part_law")


def m4_jobs(argv, parts):
    code = CHILD.format(argv=argv, m4=str(ROOT / "scripts/m4"), root=str(ROOT), parts=parts)
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=ROOT, check=True).stdout
    return json.loads([x for x in out.splitlines() if x.startswith("@@")][0][2:])


def runs_m4():
    """(milestone, script, condition, generator, repr(seed), run) of every run of M4, and the store names of the full exit test."""
    rows, names = [], set()
    place = {"task_histogram": 3, "task_mean_clock": 2, "task_kernel": 3, "task_old_rule": 3, "task_big": 3, "task_law": 2}
    for label, argv, parts in (("exit test", [], M4_PARTS), ("exit test, part 5 again", ["--repeat-part-5"], M4_PARTS[:1])):
        for task, jobs in m4_jobs(argv, parts):
            for text in jobs:
                job = ast.literal_eval(text)
                seed = job[place[task]]
                condition = f"{label}, {task} {job[:place[task]]}"
                generator = "Python " + (job[5] if task == "task_histogram" else "mt19937")
                if task == "task_law":            # one job makes many short runs, seed * 1,000,000 + r
                    rows += [("M4", "exit_test.py", condition, generator, repr(seed * 1_000_000 + r), text + f" run {r}") for r in range(job[3])]
                else:
                    rows.append(("M4", "exit_test.py", condition, generator, repr(seed), text))
                if not argv:
                    names.add(hashlib.sha1(repr((task, job)).encode()).hexdigest() + ".pkl")
    for system, betas in (("make_approximant(5, 3)", (1.0, 2.0, 3.0, 4.0)), ("reference()", (2.0, 3.0, 4.0, 6.0))):
        for b in betas:
            for kind in ("MetropolisSampler", "RejectionFreeSampler"):
                rows.append(("M4", "exit_test.py, part_speed", f"{kind} {system} beta {b} (time of a sweep)", "Python mt19937", "1", f"{kind} {system} {b}"))
    m = loaded("m4_plateau", "scripts/m4/plateau_calibration.py")
    for n in (1024, 4096, 16384):
        for tau in (0.5, 2.0, 8.0, 30.0, 200.0):
            rows += [("M4", "plateau_calibration.py", f"series of {n}, time {tau}", "random.Random(seed), not hashed", repr(s), f"{n} {tau} {s}") for s in range(m.REPEATS)]
    return rows, names


def loaded(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def runs_m5():
    """(rows, store names of the chains, notes). A pilot's reading interval depends on what it found, so its rounds are taken from the committed times."""
    from scripts.m5 import addendum, error_tools, rerun_untrusted, zero_temperature
    from scripts.m5.common import BASIC, chain_name
    from scripts.m5.production import CHAINS, all_chain_settings, load_times, small_settings
    times, late, rows, names = load_times(), addendum.load_times(), [], set()
    lists = {"production.py": all_chain_settings() + small_settings(),
             "rerun_untrusted.py": [rerun_untrusted.settings(*pt, s, times) for pt in rerun_untrusted.POINTS for s in range(8, 16)],
             "zero_temperature.py": [zero_temperature.cold_settings(n, s) for n in BASIC for s in range(4)],
             "addendum.py": [addendum.settings(b, s, late) for b in late for s in range(CHAINS)] + [addendum.cold_settings(s) for s in range(4)]}
    for script, settings in lists.items():
        for s in settings:
            names.add(chain_name({"turned": False, "hot_start": 0, "phason": True, "schedule": None, "version": 1} | s))
            rows.append(("M5", script, f"{s['tiles']} tiles, beta {s['beta']}", "xoshiro", repr(s["seed"]), json.dumps(s, sort_keys=True)))

    def add(script, condition, generator, seed, run):
        rows.append(("M5", script, condition, generator, repr(seed), f"{condition}: {run}"))

    for script, r in [("production.py, pilot", r) for r in times.values()] + [("addendum.py, pilot", r) for r in late.values()]:
        for j, (every, _) in enumerate(r["rounds"]):
            add(script, f"{r['tiles']} tiles, beta {r['beta']}, round {j}", "xoshiro", 100, f"every {every}")
    for tiles in (11, 29):
        for b in (0.5, 1.0, 2.0, 3.0):
            for k in (0, 1):
                add("exit_test.py, part 1", f"{tiles} tiles, beta {b}", "xoshiro", ("m5-exit-1", tiles, b, k), k)
    for b in (1.0, 0.0, 3.0):
        add("exit_test.py, part 2", f"moves followed at beta {b}", "xoshiro", ("m5-exit-2", b), 0)
    for k in range(20):
        add("exit_test.py, part 2", "quenches of 76 tiles", "xoshiro", ("m5-exit-2-quench", k), k)
    for k in range(8):
        add("ring_profile.py", "rings, 4,406 tiles", "Python mt19937", ("m5-rings", k), k)
    store = ROOT / "data/gates/g26p/exact.json"
    if not store.exists():
        exact = error_tools.exact_values(error_tools.FIXTURES)
        store.parent.mkdir(parents=True, exist_ok=True)
        store.write_text(json.dumps([float(exact[f][2]) for f in error_tools.FIXTURES]))
    for (name, b, q), tau in zip(error_tools.FIXTURES, json.loads(store.read_text())):
        lengths = [("A", 100_000, range(24))]
        if (name, b) != ("patch36", 0.5):
            lengths += [("B", int(x * tau), range(1000, 1000 + (200 if name != "patch36" else 40))) for x in error_tools.LENGTHS if name != "patch36" or x <= 3000]
        for part, n, seeds in lengths:
            for k in seeds:
                python = name == "patch36"
                add("error_tools.py", f"part {part}, {name}, beta {b}, {q}, {n} sweeps", "Python mt19937" if python else "xoshiro",
                    ("m5-error-tools", k) if python else ("m5-error-tools", name, b, q, n, k), k)
    return rows, names


CALIBRATION, SPEED, TOOLS = "M4 plateau_calibration.py", "M4 exit_test.py, part_speed", "M5 error_tools.py"
OTHER_NUMBERS = "no number is shared: the seeds reach the generators in different ways"
PAIRS = {            # (severity or "", does a number of a record combine the two runs as if they were independent?)
    (CALIBRATION, CALIBRATION): ("S3", "the 15 kinds of series are made from the same 200 sets of Gaussian numbers. Every row of docs/m4/logs/plateau_calibration.log is an "
                                       "average over the 200 seeds of one kind; no number of the record combines two rows. The rows are not independent of each other."),
    (SPEED, SPEED): ("S3", "16 timing runs with seed 1, half Metropolis and half rejection-free, four temperatures on two systems; each gives its own time of a sweep "
                           "and share of moves; no number combines two of them as independent."),
    (TOOLS, TOOLS): ("S3", "the 36-tile patch at beta 1 and at beta 0.5 (part A) uses seeds 0 to 23 for both, and at beta 1 (part B) seeds 1000 to 1039 for three lengths, so the "
                           "shorter runs are the beginnings of the longer ones. One pass line of part A pools all fixtures: rms z 1.17 over 192 runs, limit 2. Without the "
                           "patch at beta 0.5 (rms z 1.54, 24 runs) the numbers of docs/m5/logs/error_tools.log give 1.11 over 168. A mean square stays right when "
                           "runs are correlated, only its scatter grows; the line holds either way. Part B judges each length alone."),
    (CALIBRATION, SPEED): ("", OTHER_NUMBERS), (CALIBRATION, "M5 chains"): ("", OTHER_NUMBERS), (SPEED, "M5 chains"): ("", OTHER_NUMBERS),
}
PAIRS = {tuple(sorted(k)): v for k, v in PAIRS.items()}
CHAINS_OF_M5 = ("production.py", "production.py, pilot", "addendum.py", "addendum.py, pilot", "rerun_untrusted.py", "zero_temperature.py")


def family(row):
    return "M5 chains" if row[0] == "M5" and row[1] in CHAINS_OF_M5 else f"{row[0]} {row[1]}"


def spec_rows(milestone, script, condition, specs):
    return [(milestone, script, condition, "xoshiro", repr(s["seed"]), json.dumps(s, sort_keys=True, default=str)) for s in specs]


def runs_m6():
    from scripts.m6 import parts
    from scripts.m6.common import seeds
    rows = [r for part in parts.PARTS for name, specs in parts.conditions(part).items() for r in spec_rows("M6", "parts.py", name, specs)]
    for name, count in (("after_endset_521_ideal", 1200), ("after_endset_521_turned", 1200), ("after_hotmemory_521", 4000)):
        rows += spec_rows("M6", "after_the_fact.py", name, [{"seed": s} for s in seeds("after", name, count)])
    rows += spec_rows("M6", "trap_anatomy.py", "one hot state, for scale", [{"seed": "m6/pilot/anatomy"}])
    parts.DRY = True
    dry = {name: {s["seed"] for s in specs} for part in parts.PARTS for name, specs in parts.conditions(part).items()}
    parts.DRY = False
    return rows, dry


def runs_m7():
    """Part 1 also reads five conditions of M6 again: the same specification, so the same runs."""
    from scripts.m7 import parts
    after, rows = loaded("m7_after", "scripts/m7/after_the_fact.py"), []
    rows = [r for part in parts.PARTS for name, (_, specs) in parts.conditions(part).items() for r in spec_rows("M7", "parts.py", name, specs)]
    for tiles, lay in ((521, "clean_521"), (1364, "clean")):
        for name in (f"m6_hold_{tiles}", f"c_hold_{lay}"):
            rows += spec_rows("M7", "after_the_fact.py", f"after_{name}", [{"seed": f"m7/after/{name}/{k}"} for k in range(after.RUNS)])
    for name in ("patch_pore", "patch_pin"):
        rows += spec_rows("M7", "figures.py", f"picture of {name}", [{"seed": f"m7/picture/{name}/0"}])
    parts.DRY = True
    dry = {name: {s["seed"] for s in specs} for part in parts.PARTS for name, (_, specs) in parts.conditions(part).items()}
    parts.DRY = False
    return rows, dry


MAKERS = {"FastSampler", "OpenSampler", "MetropolisSampler", "RejectionFreeSampler", "FlippablePickSampler", "make_sampler", "Random", "default_rng", "run_chain"}
LISTED = "in the list"
GEOMETRY = "geometry or energy of a given tiling; the sampler makes no attempt and draws no number"
RESAMPLE = "resampling of finished runs for an error bar, not a run"
COVERED = {
    ("m4/exit_test.py", "second_eigenvalue", "default_rng"): "start vector of an eigenvalue iteration, not a run",
    ("m4/exit_test.py", "second_eigenvalue", "normal"): "the same start vector",
    ("m5/exit_test.py", "moves_job", "FastSampler"): "single flips tried one by one from listed states; no attempt, no number drawn",
    ("m5/exit_test.py", "ideal_width", "FastSampler"): GEOMETRY, ("m5/low_temperature.py", "ideal_powers", "FastSampler"): GEOMETRY,
    ("m5/zero_temperature.py", "main", "FastSampler"): GEOMETRY,
    ("m6/common.py", "lowest_sets", "FastSampler"): "breadth-first list of a plateau; no number drawn",
    ("m6/exit_test.py", "median_ci", "quantile_time"): RESAMPLE, ("m6/exit_test.py", "part7", "default_rng"): RESAMPLE,
    ("m7/exit_test.py", "median_text", "quantile_time"): RESAMPLE,
    ("m7/common.py", "Layout", "OpenSampler"): "seed 'probe': energy and ribbons of the layout; no number drawn",
} | {key: LISTED for key in [("m4/exit_test.py", w, "make_sampler") for w in ("task_histogram", "task_mean_clock", "task_kernel", "task_law")]
     + [("m4/exit_test.py", w, k) for w in ("make_sampler", "task_big", "part_speed") for k in ("MetropolisSampler", "RejectionFreeSampler")]
     + [("m4/exit_test.py", "task_old_rule", "FlippablePickSampler"), ("m4/plateau_calibration.py", "series", "Random")]
     + [("m5/addendum.py", w, k) for w, k in (("pilot_job", "run_chain"), ("settings", "dict"), ("cold_settings", "dict"), ("analyse", "run_chain"))]
     + [("m5/analysis.py", "point", "run_chain"), ("m5/common.py", "run_chain", "FastSampler"), ("m5/common.py", "run_chain_job", "run_chain")]
     + [("m5/error_tools.py", "series", k) for k in ("MetropolisSampler", "FastSampler")] + [("m5/exit_test.py", w, "FastSampler") for w in ("histogram_job", "part2")]
     + [("m5/production.py", w, k) for w, k in (("pilot_job", "run_chain"), ("chain_settings", "dict"), ("small_settings", "dict"))]
     + [("m5/rerun_untrusted.py", "settings", "update"), ("m5/ring_profile.py", "chain", "MetropolisSampler"), ("m5/zero_temperature.py", "cold_settings", "dict")]
     + [("m6/after_the_fact.py", w, "dict") for w in ("end_sets", "hot_memory")] + [("m6/common.py", w, "make_sampler") for w in ("one_run", "rebuild")]
     + [("m6/parts.py", "conditions", "dict"), ("m6/trap_anatomy.py", "main", "FastSampler"), ("m7/after_the_fact.py", "main", "dict")]
     + [("m7/common.py", w, "OpenSampler") for w in ("one_run", "rebuild")]}


def places():
    """{(file, outermost function or class, callee): lines} of every call in the scripts that makes a sampler or a random stream or is handed a seed."""
    out = defaultdict(list)

    def walk(node, name, where):
        for c in ast.iter_child_nodes(node):
            inside = where or (c.name if isinstance(c, (ast.FunctionDef, ast.ClassDef)) else "")
            if isinstance(c, ast.Call):
                path = ast.unparse(c.func).split(".")
                if path[-1] in MAKERS or "random" in path[:-1] or any(k.arg == "seed" for k in c.keywords):
                    out[(name, inside or "module", path[-1])].append(c.lineno)
            walk(c, name, inside)

    for m in ("m4", "m5", "m6", "m7"):
        for f in sorted((ROOT / "scripts" / m).glob("*.py")):
            walk(ast.parse(f.read_text()), f"{m}/{f.name}", "")
    return out


def compress(seeds):
    """The seeds with their last whole number written as ranges: 'text/0..399', ('text', 0..63), 0..15, 100."""
    groups = defaultdict(set)
    for s in seeds:
        value = ast.literal_eval(s)
        if isinstance(value, int):
            groups["@"].add(value)
        elif isinstance(value, tuple) and isinstance(value[-1], int):
            groups[repr((*value[:-1], "@")).replace("'@'", "@")].add(value[-1])
        elif isinstance(value, str) and "/" in value and value.rpartition("/")[2].isdigit():
            groups[repr(value.rpartition("/")[0] + "/@")].add(int(value.rpartition("/")[2]))
        else:
            groups[s].add(None)
    out = []
    for text, numbers in groups.items():
        ranges = []
        for x in sorted(numbers - {None}):
            if ranges and x == ranges[-1][1] + 1:
                ranges[-1][1] = x
            else:
                ranges.append([x, x])
        out.append(text.replace("@", ", ".join(str(x) if x == y else f"{x}..{y}" for x, y in ranges)))
    return "; ".join(out)


def stores(names4, names5, dry6, dry7):
    """[(store, holds what the list says, text)]"""
    out = []
    for label, folder, want, strip in (("M4, jobs of the full exit test", M4_STORE, names4, ""), ("M5, chains", OLD / "m5/chains", names5, ".npz")):
        have = {p.name.removesuffix(strip) for p in folder.iterdir()}
        out.append((label, have == want, f"{len(have)} files, {len(want)} in the list, {len(have & want)} the same names; only stored {sorted(have - want)[:3]}, only listed {sorted(want - have)[:3]}"))
    for label, folder, dry in (("M6, dry runs", OLD / "m6/runs", dry6), ("M7, dry runs", OLD / "m7/runs", dry7)):
        have = {p.stem.removeprefix("dry_"): {json.loads(x)["seed"] for x in p.read_text().splitlines()} for p in folder.glob("dry_*.jsonl")}
        wrong = [c for c in have if have[c] != dry.get(c)]
        out.append((label, bool(have) and not wrong and set(have) == set(dry), f"{sum(map(len, have.values())):,} runs in {len(have)} conditions, {len(dry)} conditions in the list; differ: {wrong[:3]}"))
    return out


def part_b(gate):
    (rows4, names4), (rows5, names5), (rows6, dry6), (rows7, dry7) = runs_m4(), runs_m5(), runs_m6(), runs_m7()
    rows = rows4 + rows5 + rows6 + rows7
    inside, across = Counter(), defaultdict(dict)
    for milestone, script, condition, generator, seed, run in rows:
        inside[(milestone, script, condition, seed)] += 1
        across[seed].setdefault(run, (milestone, script, condition, generator))
    twice = [k for k, c in inside.items() if c > 1]
    gate.line("B no seed twice inside one condition", not twice, f"{len(rows):,} runs in {len({r[:3] for r in rows}):,} conditions; twice: {len(twice)} {twice[:3]}")
    shared = {s: list(runs.values()) for s, runs in across.items() if len(runs) > 1}
    pairs = defaultdict(set)
    for s, w in shared.items():
        for i, x in enumerate(w):
            for y in w[i + 1:]:
                pairs[tuple(sorted((family(x), family(y))))].add(s)
    known = pairs.pop(("M5 chains", "M5 chains"), set())
    gate.line("B no seed in two runs, M5's plain numbers excepted", not pairs,
              f"{len(across):,} seeds; M5's chains among themselves (G37 E): {compress(known)}; other pairs that share seeds {len(pairs)}: "
              + "; ".join(f"{' with '.join(k)}: {compress(v)}" for k, v in pairs.items()))
    if set(pairs) != set(PAIRS):
        raise AssertionError(f"Pairs without a reading of the records: {set(pairs) ^ set(PAIRS)}")
    for k, v in pairs.items():
        severity, text = PAIRS[k]
        print(f"  {' with '.join(k)} ({len(v)} seeds): {text}", flush=True)
        if severity:
            gate.finding(severity, f"{' with '.join(k)}, seeds {compress(v)}: {text}")
    found = places()
    gate.line("B every place that makes a sampler or a random stream is accounted for", set(found) == set(COVERED),
              f"{len(found)} places, {sum(map(len, found.values()))} calls; not accounted for {sorted(set(found) - set(COVERED))}; named but gone {sorted(set(COVERED) - set(found))}")
    for label, ok, text in stores(names4, names5, dry6, dry7):
        gate.line(f"B store against list: {label}", ok, text)

    grouped = defaultdict(list)
    for milestone, script, condition, generator, seed, _ in rows:
        grouped[(milestone, script, condition, generator)].append(seed)
    out = ["Every seed of the production scripts of M4 to M7, written by gates/g26p_streams_and_seeds.py. One line per condition: milestone | script | condition |",
           "generator | number of runs | seeds as Python writes them; a..b stands for every whole number from a to b in the place of the last one. The pilots of",
           "M6 and M7 (m6/pilot/..., m7/pilot/...) make no result; their dry runs have the names pilot/dry/<condition>/<number>.", ""]
    out += [" | ".join((*k, str(len(v)), compress(v))) for k, v in grouped.items()]
    out += ["", "Places in the scripts that make a sampler or a random stream and are not runs of the list:"]
    out += [f"scripts/{f}, {w}, {c}, line {', '.join(map(str, found[(f, w, c)]))}: {COVERED[(f, w, c)]}" for f, w, c in sorted(found) if COVERED.get((f, w, c), LISTED) != LISTED]
    out += ["", f"Seeds that stand in more than one run: {len(shared)}"]
    out += [f"{s}: {len(w)} runs: " + "; ".join(f"{k} x {n}" for k, n in Counter(f"{m} {script} ({g})" for m, script, _, g in w).items()) for s, w in shared.items()]
    out += ["", "What the pairs mean for the records:"] + [f"{' with '.join(k)}, seeds {compress(v)}: {PAIRS[k][1]}" for k, v in pairs.items()]
    (RECORDS / "G26P_seeds.txt").write_text("\n".join(out) + "\n")


if __name__ == "__main__":
    from stage4_tools import add_to_record
    gate = Gate("G26P", "The two streams of the kernel, and every seed of M4 to M7")
    values = part_a(gate, int(sys.argv[1]) if len(sys.argv) > 1 else 2)
    part_b(gate)
    gate.close()
    add_to_record("G26P", streams=values)
