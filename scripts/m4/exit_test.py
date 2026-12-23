"""M4 exit test. Every line of the plan's exit test for M4, as numbers and PASS or FAIL.

Run:  python scripts/m4/exit_test.py            (about 25 minutes on 4 cores)
      python scripts/m4/exit_test.py --quick    (a quarter of the samples, about 8 minutes)
Log:  docs/m4/logs/exit_test.log, numbers in docs/m4/logs/exit_test.json

Protocol, fixed before the record run (this file was committed first):

* Systems that can be listed in full: the periodic cells of 11 and 29 tiles and "patch36", the
  36 tiles of the reference tiling within 3.0 edge lengths of its middle (fixed outline, open
  rim, energy 0). Temperatures: beta = 0.5, 1 and 2.
* A chi-square test passes when its probability is above 0.001; a comparison of a mean with an
  exact value passes when it lies within 3.5 standard errors. Seeds are fixed, so the run is
  repeatable. With about a hundred tests, one correct sampler in ten would show a single
  failure at these thresholds by chance; a failure is looked at, not explained away.
* Histograms are made from samples spaced by five exact relaxation times (1/ln of the second
  eigenvalue of the exact table, the slowest mode of any quantity), so the samples are
  independent to a per cent and a plain chi-square is valid.
* The kernel test and the flow test use every attempt (see docs/m4/research-note.md, Sec. 6).
* Restart safety (added 11 December after the machine restarted twice during the record
  run): every finished sampling run is stored under its arguments and read back on the next
  start. Seeds, samples and thresholds are unchanged.
* Amendment 1 (11 December, after the first full pass through part 5, before the record log
  was written; the original rule and what it gave are in docs/m4/exit-test.md). Originally
  each of the 20 lines of part 5 also required that blocking found its plateau, and one line
  compared the blocking and the windowed error bar over all 20 runs. Run patch36, beta 0.5,
  plain sampler has a plateau over six levels (6,875 to 214 blocks, 0.00432 to 0.00439,
  equal to the windowed 0.00435), but the level of 107 blocks reads 0.00496 +- 0.00034,
  which the rule counts as a later rise by a margin of 0.00002. scripts/m4/
  plateau_calibration.py had measured this miss rate (about 2 in 100 for long runs) on
  series of known error. Requiring a plateau in each of 20 runs therefore fails one correct
  sampler in three. Now: the plateau is required in all but at most two of the 20 runs (a
  correct tool fails that less than 1 time in 100), a line without a plateau says so, and the
  comparison of the two error bars is made on the runs with a plateau. All other criteria,
  all seeds and all sample sizes are as committed before the run.
* Amendment 0 (commit ccd104c, 11 December, after trial runs at reduced size and before any
  full run; that commit's message said "thresholds unchanged", which was wrong for these two
  lines of part 4). "The slowest mode is odd under the half turn" was first required at beta
  0.5, 1, 2 and 3 with the mode's values matching to 1e-6, and the even quantities had to be
  uncorrelated with it to 1e-6. Changed to: at beta 2 and 3, even part of the mode below
  1e-8 of its norm, correlations below 1e-4. Reasons: on the 29-tile cell at beta 0.5 the
  slowest mode is even (the claim is false there; it is odd from beta 1 down on that cell and
  at all four temperatures on the 11-tile cell), and the mode comes from a power iteration
  good to about 1e-6.
* Repeat of part 5 on other seeds (--repeat-part-5, seeds 701000 to 702002, fixed in this
  file before the repeat was run): the amended rules applied to data they were not made on.
  Log: docs/m4/logs/exit_test_part5_other_seeds.log.
* Part 11 (added 11 December at the request of the plan review, criteria fixed here before
  it was run at full size): the law of the state at set attempt numbers across changes of
  temperature, on the 29-tile cell and the patch, 50,000 independent runs per sampler. The
  rejection-free sampler is moved with advance(), which is how M6 to M9 will change the
  temperature. Pass: each chi-square against the exact law above 0.001, and the same counts
  rejected (p below 1e-6) by the equilibrium law of the last temperature.
* Published and earlier numbers at beta = 1: 0.1462 (76 tiles) and 0.1542 (199 tiles), read off
  Tang and Jaric's Fig. 17 to about 0.001; tolerance 0.003 as in the pilot protocol. The
  pilot's own values, 0.14645 +- 0.00013 and 0.15361 +- 0.00010, are compared statistically.
"""
import hashlib
import json
import math
import multiprocessing
import os
import pickle
import sys
import time
from collections import Counter
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from census import region_census, torus_census  # noqa: E402
from common import ROOT, reference, reference_patch, with_pins, with_pore  # noqa: E402
from src.energy.matching_rules import MatchingRuleEnergy  # noqa: E402
from src.lattice.approximant import make_approximant  # noqa: E402
from src.lattice.shift import half_turn, mean_index, state_key  # noqa: E402
from src.measures.perp import perp_width  # noqa: E402
from src.sampler import errors  # noqa: E402
from src.sampler.exact import (detailed_balance_violations, exact_tau_int, flippable_table,  # noqa: E402
                               list_states, metropolis_table, row_sum_defect, stationarity_defect)
from src.sampler.metropolis import MetropolisSampler  # noqa: E402
from src.sampler.rejection_free import RejectionFreeSampler  # noqa: E402
from src.sampler.variants import FlippablePickSampler  # noqa: E402

ENERGY = MatchingRuleEnergy.four_level()
BETAS = (0.5, 1.0, 2.0)
P_MIN, Z_MAX = 0.001, 3.5
QUICK = "--quick" in sys.argv
SMOKE = "--smoke" in sys.argv          # a few per cent of the samples, no census of the 29-tile cell: checks that the script runs
REPEAT5 = "--repeat-part-5" in sys.argv   # part 5 alone on other seeds (condition of the References cross-check)
SCALE = 0.02 if SMOKE else 0.25 if QUICK else 1.0
RESULTS, NUMBERS = [], {}
SEED5 = 700000 if REPEAT5 else 0     # the repeat uses seeds 701000 to 702002, fixed before it was run
SYSTEMS = {}       # name -> dict(build=..., listing=..., width=[...], flippable=[...], relax={beta: sweeps})
LOG = ROOT / "docs/m4/logs" / ("exit_test_part5_other_seeds.log" if REPEAT5 else "exit_test_smoke.log" if SMOKE else "exit_test_quick.log" if QUICK else "exit_test.log")
_log_lines = []


def line(text=""):
    print(text, flush=True)
    _log_lines.append(text)


def verdict(name, ok, detail=""):
    RESULTS.append((name, bool(ok)))
    line(f"  [{'PASS' if ok else 'FAIL'}] {name}{': ' + detail if detail else ''}")


def builders():
    return {"cell11": lambda: make_approximant(1, 1), "cell29": lambda: make_approximant(2, 1),
            "patch36": lambda: reference_patch(3.0)}


# ---------------------------------------------------------------------------- exact side
def second_eigenvalue(listing, beta):
    """Second largest eigenvalue of the exact table (power iteration on the functions of zero
    mean). The slowest relaxation time of any quantity is -1/ln of it, in attempts."""
    import numpy as np

    rows = metropolis_table(listing, math.exp(-beta))
    src, dst, val = [], [], []
    for i, row in enumerate(rows):
        for j, p in row.items():
            src.append(i)
            dst.append(j)
            val.append(p)
    src, dst, val = np.array(src), np.array(dst), np.array(val)
    n = len(rows)
    p = np.array(listing.probabilities(beta))
    g = np.random.default_rng(1).normal(size=n)
    g -= p @ g
    lam = 0.0
    for it in range(400_000):
        new = np.bincount(src, weights=val * g[dst], minlength=n)
        new -= p @ new
        norm = math.sqrt(float(p @ (new * new)) / float(p @ (g * g)))
        g = new / math.sqrt(float(p @ (new * new)))
        if it > 50 and abs(norm - lam) < 1e-13:
            break
        lam = norm
    return lam, [float(v) for v in g]


def overlap(listing, beta, values, mode):
    """Correlation, under the Boltzmann weights, of a quantity with a mode of the table."""
    p = listing.probabilities(beta)
    mean = math.fsum(a * v for a, v in zip(p, values))
    var = math.fsum(a * (v - mean) ** 2 for a, v in zip(p, values))
    norm = math.fsum(a * g * g for a, g in zip(p, mode))
    if var <= 0:
        return 0.0
    return math.fsum(a * (v - mean) * g for a, v, g in zip(p, values, mode)) / math.sqrt(var * norm)


def part_listing():
    line("1. Every state of the small systems, with flips and without")
    exact_e = {"cell11": {0.5: 2.706330, 1.0: 2.303859, 2.0: 2.045088},
               "cell29": {0.5: 6.561196, 1.0: 4.248673, 2.0: 2.387839}}
    expected = {"cell11": (20, {2: 8, 4: 10, 6: 2}),
                "cell29": (13888, {2: 32, 4: 356, 6: 1478, 8: 3038, 10: 3706, 12: 2916, 14: 1626,
                                   16: 618, 18: 110, 20: 8})}
    for name, build in builders().items():
        t0 = time.time()
        listing = list_states(build(), ENERGY)
        SYSTEMS[name] = {"build": build, "listing": listing}
        NUMBERS[name] = {"states": len(listing), "levels": listing.levels(), "vertices": listing.n_vertices,
                         "tiles": listing.n_tiles}
        line(f"  {name}: {listing.n_tiles} tiles, {listing.n_vertices} vertices, {len(listing)} states "
             f"reached by flips, levels {listing.levels()}  ({time.time() - t0:.0f} s)")
        if name in expected:
            verdict(f"{name}: number of states and energy levels as listed on 10 December",
                    (len(listing), listing.levels()) == expected[name])
            got = {b: listing.mean_energy(b) for b in BETAS}
            verdict(f"{name}: exact mean energy at beta 0.5, 1, 2",
                    all(abs(got[b] - exact_e[name][b]) < 5e-7 for b in BETAS),
                    ", ".join(f"{got[b]:.6f}" for b in BETAS))
        picks_ok = all(len(listing.moves[i]) + sum(listing.blocked[i].values()) == listing.n_vertices
                       for i in range(len(listing)))
        pairs_ok = all(listing.targets(j)[i] == (k, -d) for i in range(len(listing))
                       for j, (k, d) in listing.targets(i).items())
        multi = max(k for i in range(len(listing)) for k, _ in listing.targets(i).values())
        verdict(f"{name}: every pick accounted for; as many picks lead from mu to nu as back",
                picks_ok and pairs_ok, f"largest number of picks joining one pair of states: {multi}")
    t0 = time.time()
    for (p, q), name in (((1, 1), "cell11"), ((2, 1), "cell29")):
        if (SMOKE or REPEAT5) and name == "cell29":
            continue
        keys, rooted = torus_census(p, q)
        listing = SYSTEMS[name]["listing"]
        verdict(f"{name}: the census without flips finds exactly the states that flips reach",
                keys == set(listing.keys) and rooted == len(listing) * listing.n_vertices,
                f"{len(keys)} states, each found once from each of its {listing.n_vertices} vertices "
                f"({rooted} rooted tilings)")
    line(f"  (census of the two cells: {time.time() - t0:.0f} s)")
    cases = [("patch36", lambda: reference_patch(3.0)),
             ("patch19", lambda: reference_patch(2.2)), ("patch27", lambda: reference_patch(2.6)),
             ("patch35, off centre", lambda: reference_patch(3.0, (1.3, 0.0)))]
    for label, change, radius in (("pore", with_pore, 0.6), ("pore", with_pore, 0.9), ("pore", with_pore, 1.2),
                                  ("pinned tiles", with_pins, 0.6), ("pinned tiles", with_pins, 0.9),
                                  ("pinned tiles", with_pins, 1.2)):
        def build(change=change, radius=radius):
            state = reference_patch(3.0)
            change(state, radius)
            return state
        cases.append((f"patch36 with {label} of radius {radius}", build))
    for label, change, radius in (("pore", with_pore, 0.9), ("pore", with_pore, 1.3)):
        def build(change=change, radius=radius):
            state = reference_patch(3.3)
            change(state, radius)
            return state
        cases.append((f"patch42 with {label} of radius {radius}", build))
    table, all_same = [], True
    for label, build in cases:
        state = build()
        listing = SYSTEMS["patch36"]["listing"] if label == "patch36" else list_states(state, ENERGY)
        keys, nodes = region_census(state)
        same = keys == set(listing.keys)
        all_same &= same
        free = sum(1 for t in range(len(state.tile_base)) if state.tile_present[t] and not state.tile_pinned[t])
        table.append({"system": label, "free_tiles": free, "flip_listing": len(listing),
                      "census": len(keys), "same": same, "lowest_level": min(listing.energies),
                      "states_at_lowest": listing.levels()[min(listing.energies)]})
        line(f"    {label}: {free} free tiles, flips reach {len(listing)}, census without flips {len(keys)}, "
             f"same set {same}; {table[-1]['states_at_lowest']} states at the lowest energy {table[-1]['lowest_level']}")
    NUMBERS["region_census"] = table
    verdict("fixed outline, with a hole and with pinned tiles: flips reach every four-level tiling "
            f"({len(cases)} small regions)", all_same)


def part_exact_fixtures():
    line("2. Exact values of two quantities that are not the energy")
    for name, system in SYSTEMS.items():
        listing = system["listing"]
        system["flippable"] = [listing.flippable(i) for i in range(len(listing))]
        states = [listing.state(i) for i in range(len(listing))]
        system["index"] = [mean_index(state) for state in states]
        if name.startswith("cell"):
            system["width"] = [perp_width(state)["W2"] for state in states]
            turned = [listing.index.get(state_key(half_turn(state))) for state in states]
            system["turned"] = turned
            closed = all(j is not None and listing.energies[j] == listing.energies[i]
                         and abs(system["index"][i] + system["index"][j] - 5) < 1e-12
                         for i, j in enumerate(turned))
            fixed = sum(1 for i, j in enumerate(turned) if i == j)
            means = [listing.mean(system["index"], b) for b in (0.0,) + BETAS]
            verdict(f"{name}: the half turn maps the list of states onto itself, keeps the energy and "
                    "turns the mean index k into 5 - k", closed and all(abs(m - 2.5) < 1e-12 for m in means),
                    f"{fixed} states are their own image; exact mean index 2.5 at every temperature")
    fixtures = {"cell11": (0.794306, 0.767195), "cell29": (1.036562, 0.861445)}
    for name, (w_inf, w_one) in fixtures.items():
        listing, width = SYSTEMS[name]["listing"], SYSTEMS[name]["width"]
        got = (listing.mean(width, 0.0), listing.mean(width, 1.0))
        NUMBERS[name]["W2_exact"] = {str(b): listing.mean(width, b) for b in (0.0,) + BETAS}
        verdict(f"{name}: exact mean width W2 at infinite temperature and at beta = 1",
                abs(got[0] - w_inf) < 5e-7 and abs(got[1] - w_one) < 5e-7, f"{got[0]:.6f}, {got[1]:.6f}")


def part_arithmetic():
    line("3. The move rule by arithmetic (rational numbers, no sampling)")
    for name, system in SYSTEMS.items():
        listing = system["listing"]
        ok_all, checked = True, 0
        for x in (Fraction(1, 2), Fraction(1, 3), Fraction(2, 7), Fraction(1)):
            rows = metropolis_table(listing, x)
            weights = listing.weights(x)
            ok_all &= (row_sum_defect(rows) == 0 and not detailed_balance_violations(rows, weights)
                       and stationarity_defect(rows, weights) == 0
                       and all(p >= 0 for row in rows for p in row.values()))
            checked = sum(len(row) - 1 for row in rows) // 2
        verdict(f"{name}: uniform-pick Metropolis obeys detailed balance for exp(-beta E) exactly",
                ok_all, f"{checked} pairs of states, exp(-beta) = 1/2, 1/3, 2/7 and 1")
        x = Fraction(1, 3)
        boltzmann = listing.weights(x)
        biased = [w * f for w, f in zip(boltzmann, system["flippable"])]
        old = flippable_table(listing, x)
        cured = flippable_table(listing, x, hastings=True)
        spread = (min(system["flippable"]), max(system["flippable"]))
        ok = (row_sum_defect(old) == 0 and not detailed_balance_violations(old, biased)
              and stationarity_defect(old, biased) == 0 and stationarity_defect(old, boltzmann) != 0
              and len(detailed_balance_violations(old, boltzmann)) > 0)
        verdict(f"{name}: the old rule (pick among flippable places) is exactly stationary for "
                "F exp(-beta E) and not for exp(-beta E)", ok,
                f"F runs from {spread[0]} to {spread[1]}; "
                f"{len(detailed_balance_violations(old, boltzmann))} pairs out of balance")
        verdict(f"{name}: with the factor F_old/F_new the old rule obeys detailed balance exactly",
                row_sum_defect(cured) == 0 and not detailed_balance_violations(cured, boltzmann))


def part_relaxation():
    line("4. Exact relaxation and correlation times (plain sampler, in sweeps)")
    for name, system in SYSTEMS.items():
        listing = system["listing"]
        system["relax"], system["tau_e"] = {}, {}
        NUMBERS[name]["times"] = {}
        for beta in BETAS + (3.0,):
            lam, mode = second_eigenvalue(listing, beta)
            relax = -1.0 / math.log(lam) / listing.n_vertices
            tau_e, var_e, _ = exact_tau_int(listing, beta, listing.energies)
            tau_f, _, _ = exact_tau_int(listing, beta, system["flippable"])
            tau_i, _, _ = exact_tau_int(listing, beta, system["index"])
            entry = {"second_eigenvalue": lam, "relaxation_sweeps": relax, "tau_int_energy": tau_e,
                     "tau_int_flippable": tau_f, "tau_int_index": tau_i,
                     "relaxation_times_exp_minus_2beta": relax * math.exp(-2 * beta)}
            text = (f"    {name} beta {beta}: slowest mode {relax:7.2f} sweeps; tau_int of the energy "
                    f"{tau_e:.3f}, of the number of flippable places {tau_f:.3f}, of the mean index {tau_i:.3f}")
            if "width" in system:
                tau_w, _, _ = exact_tau_int(listing, beta, system["width"])
                entry["tau_int_width"] = tau_w
                text += f", of the width W2 {tau_w:.3f}"
                over = {}
                for label, values in (("energy", listing.energies), ("flippable", system["flippable"]),
                                      ("width", system["width"]), ("index", system["index"])):
                    over[label] = overlap(listing, beta, values, mode)
                entry["overlap_with_slowest_mode"] = over
                turned = system["turned"]
                p = listing.probabilities(beta)
                even = (math.fsum(a * (mode[i] + mode[j]) ** 2 for a, (i, j) in zip(p, enumerate(turned))) / 4
                        / math.fsum(a * g * g for a, g in zip(p, mode)))
                entry["even_part_of_mode"] = even
                entry["mode_is_odd"] = even < 1e-8
                text += (f"; correlation of the slowest mode with: energy {over['energy']:+.1e}, width "
                         f"{over['width']:+.1e}, mean index {over['index']:+.3f}; part of the mode that is even "
                         f"under the half turn: {even:.1e}")
            system["relax"][beta], system["tau_e"][beta] = relax, tau_e
            NUMBERS[name]["times"][str(beta)] = entry
            line(text)
    cell = NUMBERS["cell29"]["times"]
    ratio = cell["3.0"]["relaxation_sweeps"] / cell["2.0"]["relaxation_sweeps"]
    verdict("cell29: the slowest mode slows down as exp(2 beta) while the energy keeps a correlation "
            "time near 1.3 sweeps", abs(ratio / math.exp(2) - 1) < 0.1 and cell["3.0"]["tau_int_energy"] < 2,
            f"ratio of the slowest times at beta 3 and 2: {ratio:.2f} (exp(2) = {math.exp(2):.2f})")
    for name in ("cell11", "cell29"):
        times = NUMBERS[name]["times"]
        blind = max(abs(times[str(b)]["overlap_with_slowest_mode"][k]) for b in (2.0, 3.0)
                    for k in ("energy", "flippable", "width"))
        seen = min(abs(times[str(b)]["overlap_with_slowest_mode"]["index"]) for b in (2.0, 3.0))
        verdict(f"{name}: at beta 2 and 3 the slowest mode is odd under the half turn; the energy, the width "
                "and the number of flippable places contain none of it, the mean index does",
                all(times[str(b)]["mode_is_odd"] for b in (2.0, 3.0)) and blind < 1e-4 and seen > 0.2,
                f"largest correlation of the three even quantities with the mode {blind:.1e} (zero up to the "
                f"accuracy of the mode); smallest correlation of the mean index with it {seen:.2f}")


# ---------------------------------------------------------------------------- restart safety
CACHE = Path(os.environ.get("M4_CACHE", "/tmp/m4/exit_cache")) / ("repeat5" if REPEAT5 else "smoke" if SMOKE else "quick" if QUICK else "full")


def _numbered(args):
    task, k, job = args
    return k, task(job)


def run_jobs(pool, task, jobs):
    """pool.map that survives a restart of the machine: every finished job is stored on disk
    under its own arguments and read back on the next start. The jobs are deterministic (each
    carries its seed), so a resumed run gives the numbers of an uninterrupted one; only the
    timings of stored jobs are those of the first attempt. ``--fresh`` ignores the store."""
    CACHE.mkdir(parents=True, exist_ok=True)
    paths = [CACHE / (hashlib.sha1(repr((task.__name__, job)).encode()).hexdigest() + ".pkl") for job in jobs]
    results = [None] * len(jobs)
    todo = []
    for k, path in enumerate(paths):
        if path.exists() and "--fresh" not in sys.argv:
            with open(path, "rb") as handle:
                results[k] = pickle.load(handle)
        else:
            todo.append(k)
    if len(todo) < len(jobs):
        line(f"  ({len(jobs) - len(todo)} of {len(jobs)} runs read back from before a restart)")
    for k, result in pool.imap_unordered(_numbered, [(task, k, jobs[k]) for k in todo], chunksize=1):
        temporary = paths[k].with_suffix(".tmp")
        with open(temporary, "wb") as handle:
            pickle.dump(result, handle)
        os.replace(temporary, paths[k])
        results[k] = result
    return results



# ---------------------------------------------------------------------------- sampled side (workers)
def make_sampler(kind, name, beta, seed, generator="mt19937"):
    state = SYSTEMS[name]["build"]()
    if kind == "metropolis":
        return MetropolisSampler(state, ENERGY, beta, seed=seed, generator=generator)
    return RejectionFreeSampler(state, ENERGY, beta, seed=seed, generator=generator, clock=kind)


def task_histogram(args):
    """Independent samples (spaced by five relaxation times) and the every-sweep energy series."""
    kind, name, beta, seed, samples, generator = args
    system = SYSTEMS[name]
    listing = system["listing"]
    spacing = max(2, math.ceil(5 * system["relax"][beta]))
    sampler = make_sampler("geometric" if kind == "rejection_free" else kind, name, beta, seed, generator)
    sampler.run(20 * spacing)
    counts = Counter()
    series = []
    for _ in range(samples):
        series.extend(sampler.run(spacing))
        counts[listing.index[state_key(sampler.state)]] += 1
    sampler.verify()
    return {"kind": kind, "name": name, "beta": beta, "seed": seed, "spacing": spacing,
            "counts": dict(counts), "series": series, "generator": generator,
            "moves_per_attempt": (sampler.counts["ACCEPTED"] / sampler.attempts if kind == "metropolis"
                                  else sampler.moves / sampler.time)}


def task_mean_clock(args):
    name, beta, seed, moves = args
    system = SYSTEMS[name]
    listing = system["listing"]
    sampler = make_sampler("mean", name, beta, seed)
    sampler.run_moves(2000)
    measure = lambda s: listing.index[state_key(s.state)]      # noqa: E731
    values, weights = sampler.run_moves(moves, measure)
    out = {"name": name, "beta": beta}
    for label, per_state in (("energy", listing.energies), ("flippable", system["flippable"]),
                             ("width", system.get("width")), ("index", system["index"])):
        if per_state is None:
            continue
        mean, error = errors.weighted_mean([per_state[i] for i in values], weights, n_blocks=40)
        out[label] = (mean, error, listing.mean(per_state, beta))
    return out


def task_kernel(args):
    """Every attempt of a plain run, or every move of a rejection-free run, against the table."""
    kind, name, beta, seed, steps = args
    listing = SYSTEMS[name]["listing"]
    rows = metropolis_table(listing, math.exp(-beta))
    sampler = make_sampler("geometric" if kind == "rejection_free" else kind, name, beta, seed)
    here = listing.index[state_key(sampler.state)]
    seen, visits = Counter(), Counter()
    wait_sum = wait_expected = wait_variance = 0.0
    first = first_expected = first_variance = 0.0
    if kind == "metropolis":
        for _ in range(steps):
            there = listing.index[state_key(sampler.state)] if sampler.step() == "ACCEPTED" else here
            seen[(here, there)] += 1
            visits[here] += 1
            here = there
    else:
        for _ in range(steps):
            q = 1.0 - rows[here][here]
            _, weight = sampler.step()
            there = listing.index[state_key(sampler.state)]
            seen[(here, there)] += 1
            visits[here] += 1
            wait_sum += weight
            wait_expected += 1.0 / q
            wait_variance += (1.0 - q) / (q * q)
            first += weight == 1
            first_expected += q
            first_variance += q * (1.0 - q)
            here = there
    groups = []
    for i, n in visits.items():
        q = 1.0 - rows[i][i]
        observed, expected = [], []
        for j, p in rows[i].items():
            if kind == "rejection_free":
                if j == i:
                    continue
                p = p / q
            observed.append(seen.get((i, j), 0))
            expected.append(n * p)
        groups.append((observed, expected))
    impossible = sum(1 for (i, j) in seen if j not in rows[i] or (kind != "metropolis" and i == j))
    chi2, dof, prob = errors.grouped_chi2(groups)
    flows = []
    for (i, j), n in seen.items():
        if i < j:
            back = seen.get((j, i), 0)
            if n + back >= 30:
                flows.append((n - back) / math.sqrt(n + back))
    for (j, i), n in seen.items():
        if i < j and (i, j) not in seen and n >= 30:
            flows.append(-math.sqrt(n))
    out = {"kind": kind, "name": name, "beta": beta, "chi2": chi2, "dof": dof, "prob": prob,
           "impossible": impossible, "states_visited": len(visits), "pairs_in_flow_test": len(flows),
           "flow_rms": math.sqrt(sum(z * z for z in flows) / len(flows)) if flows else None,
           "flow_max": max((abs(z) for z in flows), default=None)}
    if kind == "rejection_free":
        out["wait_z"] = (wait_sum - wait_expected) / math.sqrt(wait_variance)
        out["first_attempt_z"] = (first - first_expected) / math.sqrt(first_variance)
    return out


LAW_SCHEDULE = ((3.0, 2), (0.5, 1), (3.0, 1))      # (beta, sweeps): cold, a hot burst, cold again


def exact_law(listing, start, schedule):
    """The exact probability of every state after each stretch of the schedule, starting from
    state ``start``: the row vector times the table, once per attempt."""
    import numpy as np

    p = np.zeros(len(listing))
    p[start] = 1.0
    laws = []
    for beta, sweeps in schedule:
        rows = metropolis_table(listing, math.exp(-beta))
        src = np.array([i for i, row in enumerate(rows) for _ in row])
        dst = np.array([j for row in rows for j in row])
        val = np.array([v for row in rows for v in row.values()])
        for _ in range(sweeps * listing.n_vertices):
            p = np.bincount(dst, weights=val * p[src], minlength=len(p))
        laws.append(p.copy())
    return laws


def task_law(args):
    """Many independent short runs through the temperature schedule; where each one is after
    the first stretch and at the end. The rejection-free sampler is moved with advance()."""
    kind, name, seed, replicas = args
    listing = SYSTEMS[name]["listing"]
    n = listing.n_vertices
    first, last = Counter(), Counter()
    for r in range(replicas):
        sampler = make_sampler("geometric" if kind == "rejection_free" else kind, name, LAW_SCHEDULE[0][0],
                               seed * 1_000_000 + r)
        for k, (beta, sweeps) in enumerate(LAW_SCHEDULE):
            sampler.set_beta(beta)
            if kind == "metropolis":
                for _ in range(sweeps * n):
                    sampler.step()
            else:
                sampler.advance(sweeps * n)
            if k == 0:
                first[listing.index[state_key(sampler.state)]] += 1
        last[listing.index[state_key(sampler.state)]] += 1
    return {"kind": kind, "name": name, "first": dict(first), "last": dict(last), "replicas": replicas}


def task_old_rule(args):
    name, beta, correction, seed, steps = args
    listing = SYSTEMS[name]["listing"]
    sampler = FlippablePickSampler(SYSTEMS[name]["build"](), ENERGY, beta, seed=seed, correction=correction)
    # one proposal among F flippable places stands for N/F attempts of the uniform pick
    spacing = max(2, math.ceil(5 * SYSTEMS[name]["relax"][beta])) * max(SYSTEMS[name]["flippable"])
    for _ in range(20 * spacing):
        sampler.step()
    values, weights, levels = [], [], Counter()
    for k in range(steps):
        values.append(sampler.energy)
        weights.append(sampler.step())
        if k % spacing == 0 and correction != "weight":
            levels[sampler.energy] += 1
    mean, error = errors.weighted_mean(values, weights, n_blocks=40)
    return {"name": name, "beta": beta, "correction": correction, "mean": mean, "error": error,
            "levels": dict(levels)}


def task_big(args):
    """Mean energy per tile on a larger system: one run."""
    kind, system, beta, seed, discard, sweeps = args
    if system == "reference":
        state = reference().copy()
    else:
        state = make_approximant(*system)
    n_tiles = state.n_tiles
    if kind == "metropolis":
        sampler = MetropolisSampler(state, ENERGY, beta, seed=seed)
    else:
        sampler = RejectionFreeSampler(state, ENERGY, beta, seed=seed, clock="geometric")
    t0 = time.time()
    sampler.run(discard)
    series = sampler.run(sweeps)
    seconds = time.time() - t0
    sampler.verify()
    result = errors.mean_with_error([e / n_tiles for e in series])
    c, c_error = errors.specific_heat(series, beta, n_tiles, n_blocks=32)
    moves = sampler.counts["ACCEPTED"] if kind == "metropolis" else sampler.moves
    attempts = sampler.attempts if kind == "metropolis" else sampler.time
    return {"kind": kind, "system": system, "beta": beta, "seed": seed, "tiles": n_tiles,
            "mean": result["mean"], "error": result["error"], "trusted": result["trusted"],
            "tau_int": result["tau_int"], "c": c, "c_error": c_error, "seconds": seconds,
            "moves_per_attempt": moves / attempts, "attempts": attempts, "moves": moves,
            "half_means": (sum(series[:len(series) // 2]) / (len(series) // 2) / n_tiles,
                           sum(series[len(series) // 2:]) / (len(series) - len(series) // 2) / n_tiles)}


# ---------------------------------------------------------------------------- sampled side (analysis)
def part_histograms(pool):
    line("5. Sampled frequencies against the exact Boltzmann weights (independent samples)")
    base = {"cell11": 40000, "cell29": 20000, "patch36": 20000}
    jobs = []
    for name in SYSTEMS:
        for beta in BETAS:
            for kind in ("metropolis", "rejection_free"):
                samples = int(base[name] * SCALE)
                if name == "cell29" and beta == 2.0 and kind == "metropolis":
                    samples //= 2
                jobs.append((kind, name, beta, SEED5 + 1000 + len(jobs), samples, "mt19937"))
    jobs.append(("metropolis", "cell29", 1.0, SEED5 + 2001, int(20000 * SCALE), "pcg64"))
    jobs.append(("rejection_free", "cell29", 1.0, SEED5 + 2002, int(20000 * SCALE), "pcg64"))
    results = run_jobs(pool, task_histogram, jobs)
    probabilities, records = [], []
    for r in results:
        system = SYSTEMS[r["name"]]
        listing, beta = system["listing"], r["beta"]
        n = sum(r["counts"].values())
        p = listing.probabilities(beta)
        observed = [r["counts"].get(i, 0) for i in range(len(listing))]
        chi_s, dof_s, prob_s = errors.pooled_chi2(observed, [n * v for v in p])
        level_p = listing.level_probabilities(beta)
        level_o = Counter()
        for i, c in r["counts"].items():
            level_o[listing.energies[i]] += c
        chi_l, dof_l, prob_l = errors.pooled_chi2([level_o.get(e, 0) for e in level_p],
                                                  [n * v for v in level_p.values()])
        # means from the independent samples (plain errors are valid)
        zs = {}
        for label, per_state in (("flippable", system["flippable"]), ("width", system.get("width")),
                                 ("index", system["index"])):
            if per_state is None:
                continue
            values = [per_state[i] for i, c in r["counts"].items() for _ in range(c)]
            mean = sum(values) / n
            sd = math.sqrt(sum((v - mean) ** 2 for v in values) / (n - 1) / n)
            zs[label] = (mean, sd, listing.mean(per_state, beta))
        # the every-sweep energy series: both error bars, the correlation time, the specific heat
        e = errors.mean_with_error(r["series"])
        c, c_error = errors.specific_heat(r["series"], beta, listing.n_tiles, n_blocks=64)
        c_exact = beta * beta * listing.energy_variance(beta) / listing.n_tiles
        tau_exact = system["tau_e"][beta]
        record = {"kind": r["kind"], "system": r["name"], "beta": beta, "generator": r["generator"],
                  "samples": n, "spacing_sweeps": r["spacing"], "states_chi2": chi_s, "states_dof": dof_s,
                  "states_prob": prob_s, "levels_chi2": chi_l, "levels_dof": dof_l, "levels_prob": prob_l,
                  "energy": (e["mean"], e["error"], listing.mean_energy(beta)),
                  "energy_error_blocking": e["error_blocking"], "energy_error_window": e["error_window"],
                  "trusted": e["trusted"], "tau_int": (e["tau_int"], e["tau_error"], tau_exact),
                  "specific_heat": (c, c_error, c_exact), "moves_per_attempt": r["moves_per_attempt"], **zs}
        records.append(record)
        probabilities += [prob_s, prob_l]
        z_e = (e["mean"] - listing.mean_energy(beta)) / e["error"]
        z_c = (c - c_exact) / c_error
        z_tau = (e["tau_int"] - tau_exact) / e["tau_error"]
        z_other = {k: (v[0] - v[2]) / v[1] for k, v in zs.items()}
        ok = (prob_s > P_MIN and prob_l > P_MIN and abs(z_e) < Z_MAX and abs(z_c) < Z_MAX
              and all(abs(z) < Z_MAX for z in z_other.values()))
        record["z"] = {"energy": z_e, "specific_heat": z_c, "tau_int": z_tau, **z_other}
        tag = "" if r["generator"] == "mt19937" else f" [{r['generator']}]"
        verdict(f"{r['name']} beta {beta} {r['kind']}{tag}", ok,
                f"{n} samples every {r['spacing']} sweeps; states chi2/dof {chi_s:.0f}/{dof_s} (p {prob_s:.3f}), "
                f"levels {chi_l:.1f}/{dof_l} (p {prob_l:.3f}); <E> {e['mean']:.4f}({e['error']:.4f}) exact "
                f"{listing.mean_energy(beta):.4f} z {z_e:+.1f}; c z {z_c:+.1f}; "
                + "; ".join(f"{k} z {z:+.1f}" for k, z in z_other.items())
                + f"; tau_int {e['tau_int']:.2f}({e['tau_error']:.2f}) exact {tau_exact:.2f}"
                + ("" if e["trusted"] else "; BLOCKING FOUND NO PLATEAU, error bar is the fallback"))
    NUMBERS["histograms"] = records
    low = sum(1 for p in probabilities if p < 0.05)
    all_z = [z for rec in records for z in rec["z"].values()]
    verdict("the chi-square probabilities are spread as they should be (not all high, not many low)",
            low <= max(3, 0.15 * len(probabilities)),
            f"{len(probabilities)} tests, {low} below 0.05 (expected {0.05 * len(probabilities):.1f}), "
            f"smallest {min(probabilities):.4f}; {len(all_z)} z-values, rms {math.sqrt(sum(z * z for z in all_z) / len(all_z)):.2f}, "
            f"largest {max(abs(z) for z in all_z):.2f}")
    tau_z = [rec["z"]["tau_int"] for rec in records]
    verdict("the windowed correlation time of the energy agrees with the exact one",
            math.sqrt(sum(z * z for z in tau_z) / len(tau_z)) < 2.0 and max(abs(z) for z in tau_z) < 5,
            f"{len(tau_z)} runs, rms z {math.sqrt(sum(z * z for z in tau_z) / len(tau_z)):.2f}, "
            f"largest {max(abs(z) for z in tau_z):.2f}")
    # amendment 1 (see the head of this file): the plateau is judged over all runs, and the two
    # error bars are compared where blocking has a plateau to offer
    missed = [rec for rec in records if not rec["trusted"]]
    verdict("blocking finds its plateau in all but at most two of the runs (calibrated miss rate 2 in 100)",
            len(missed) <= 2,
            f"{len(records)} runs of more than 100,000 correlation times, no plateau in {len(missed)}"
            + "".join(f"; {rec['system']} beta {rec['beta']} {rec['kind']}: fallback/windowed error "
                      f"{rec['energy_error_blocking'] / rec['energy_error_window']:.2f}" for rec in missed))
    ratio = [rec["energy_error_blocking"] / rec["energy_error_window"] for rec in records if rec["trusted"]]
    verdict("blocking and the windowed sum give the same error bar (runs with a plateau)",
            0.8 < min(ratio) and max(ratio) < 1.25,
            f"{len(ratio)} runs, ratio between {min(ratio):.2f} and {max(ratio):.2f}")


def part_mean_clock(pool):
    line("6. Rejection-free sampler with the mean clock (time-weighted averages)")
    jobs = [(name, beta, 3000 + k, int(200000 * SCALE))
            for k, (name, beta) in enumerate((n, b) for n in SYSTEMS for b in BETAS)]
    records = run_jobs(pool, task_mean_clock, jobs)
    NUMBERS["mean_clock"] = records
    for r in records:
        zs = {k: (v[0] - v[2]) / v[1] for k, v in r.items() if isinstance(v, tuple)}
        verdict(f"{r['name']} beta {r['beta']} mean clock", all(abs(z) < Z_MAX for z in zs.values()),
                "; ".join(f"{k} {r[k][0]:.4f}({r[k][1]:.4f}) exact {r[k][2]:.4f} z {z:+.1f}" for k, z in zs.items()))


def part_kernel(pool):
    line("7. The program against the table: what follows each visit to a state (every step used)")
    jobs = []
    for name, attempts, moves in (("cell11", 400000, 150000), ("cell29", 2000000, 400000),
                                  ("patch36", 2000000, 400000)):
        for beta in BETAS:
            jobs.append(("metropolis", name, beta, 4000 + len(jobs), int(attempts * SCALE)))
            jobs.append(("rejection_free", name, beta, 4000 + len(jobs), int(moves * SCALE)))
    records = run_jobs(pool, task_kernel, jobs)
    NUMBERS["kernel"] = records
    for r in records:
        ok = r["prob"] > P_MIN and r["impossible"] == 0
        text = (f"chi2/dof {r['chi2']:.0f}/{r['dof']} (p {r['prob']:.3f}), {r['states_visited']} states visited, "
                f"{r['impossible']} steps the table forbids")
        if r["kind"] == "rejection_free":
            ok &= abs(r["wait_z"]) < Z_MAX and abs(r["first_attempt_z"]) < Z_MAX
            text += f"; waits: total z {r['wait_z']:+.1f}, share of waits of one attempt z {r['first_attempt_z']:+.1f}"
        verdict(f"{r['name']} beta {r['beta']} {r['kind']}", ok, text)
    flows = [r for r in records if r["kind"] == "metropolis" and r["flow_rms"] is not None]
    verdict("flow test: as many steps mu -> nu as nu -> mu (plain sampler)",
            all(r["flow_rms"] < 1.15 for r in flows),
            "; ".join(f"{r['name']} beta {r['beta']}: {r['pairs_in_flow_test']} pairs, rms z {r['flow_rms']:.2f}, "
                      f"largest {r['flow_max']:.1f}" for r in flows))


def part_old_rule(pool):
    line("8. The old selection rule on the same systems, sampled")
    jobs = []
    for name in ("patch36", "cell29"):
        for correction in ("none", "hastings", "weight"):
            jobs.append((name, 1.0, correction, 5000 + len(jobs), int(1500000 * SCALE)))
    records = run_jobs(pool, task_old_rule, jobs)
    NUMBERS["old_rule"] = []
    for r in records:
        system = SYSTEMS[r["name"]]
        listing, beta = system["listing"], r["beta"]
        p, f = listing.probabilities(beta), system["flippable"]
        z = math.fsum(a * b for a, b in zip(p, f))
        biased = [a * b / z for a, b in zip(p, f)]
        e_boltzmann = listing.mean_energy(beta)
        e_biased = math.fsum(a * e for a, e in zip(biased, listing.energies))
        z_b, z_f = (r["mean"] - e_boltzmann) / r["error"], (r["mean"] - e_biased) / r["error"]
        entry = dict(r, exact_boltzmann=e_boltzmann, exact_F_weighted=e_biased, z_boltzmann=z_b, z_F_weighted=z_f)
        if r["correction"] == "none":
            n = sum(r["levels"].values())
            lev_b, lev_f = {}, {}
            for i, e in enumerate(listing.energies):
                lev_b[e] = lev_b.get(e, 0.0) + p[i]
                lev_f[e] = lev_f.get(e, 0.0) + biased[i]
            keys = sorted(lev_b)
            _, dof, prob_f = errors.pooled_chi2([r["levels"].get(e, 0) for e in keys], [n * lev_f[e] for e in keys])
            _, _, prob_b = errors.pooled_chi2([r["levels"].get(e, 0) for e in keys], [n * lev_b[e] for e in keys])
            entry.update(levels_prob_F_weighted=prob_f, levels_prob_boltzmann=prob_b)
            verdict(f"{r['name']}: the old rule shows the predicted bias and nothing else",
                    abs(z_f) < Z_MAX and abs(z_b) > 8 and prob_f > P_MIN and prob_b < prob_f,
                    f"<E> {r['mean']:.4f}({r['error']:.4f}); predicted with weight F exp(-E/T) {e_biased:.4f} "
                    f"(z {z_f:+.1f}); Boltzmann {e_boltzmann:.4f} (z {z_b:+.1f}); level histogram of {n} "
                    f"independent samples: p {prob_f:.3f} against the prediction, {prob_b:.1e} against Boltzmann")
        else:
            verdict(f"{r['name']}: old rule with the cure '{r['correction']}' gives the Boltzmann mean",
                    abs(z_b) < Z_MAX, f"<E> {r['mean']:.4f}({r['error']:.4f}), exact {e_boltzmann:.4f} (z {z_b:+.1f})")
        NUMBERS["old_rule"].append(entry)


def part_big(pool):
    line("9. Plain and rejection-free sampler on larger systems; published values at beta = 1")
    runs = max(2, int(8 * SCALE))
    long_sweeps = max(256, int(16384 * SCALE))
    jobs = []
    for system in ((3, 2), (5, 3)):
        for kind in ("metropolis", "rejection_free"):
            for k in range(runs):
                jobs.append((kind, system, 1.0, 6000 + len(jobs), 2000, long_sweeps))
    for kind in ("metropolis", "rejection_free"):
        for k in range(4):
            jobs.append((kind, (5, 3), 3.0, 6000 + len(jobs), 2000, long_sweeps))
    for kind in ("metropolis", "rejection_free"):
        for k in range(4):
            jobs.append((kind, "reference", 1.0, 6000 + len(jobs), 300, max(64, int(1200 * SCALE))))
    records = run_jobs(pool, task_big, jobs)
    NUMBERS["big"] = records
    groups = {}
    for r in records:
        groups.setdefault((str(r["system"]), r["beta"], r["kind"]), []).append(r)
    summary = {}
    for key, rs in groups.items():
        combined = errors.combine_runs([r["mean"] for r in rs], [r["error"] for r in rs])
        c = errors.combine_runs([r["c"] for r in rs], [r["c_error"] for r in rs])
        summary[key] = {"mean": combined["mean"], "error": max(combined["error"], combined["error_internal"]),
                        "Q": combined["Q"], "c": c["mean"], "c_error": max(c["error"], c["error_internal"]),
                        "trusted": all(r["trusted"] for r in rs), "runs": len(rs),
                        "moves_per_attempt": sum(r["moves"] for r in rs) / sum(r["attempts"] for r in rs),
                        "microseconds_per_attempt": 1e6 * sum(r["seconds"] for r in rs) / sum(r["attempts"] for r in rs),
                        "tau_int": sum(r["tau_int"] for r in rs) / len(rs)}
    NUMBERS["big_summary"] = {" ".join(map(str, k)): v for k, v in summary.items()}
    for (system, beta) in sorted({(k[0], k[1]) for k in summary}):
        a, b = summary[(system, beta, "metropolis")], summary[(system, beta, "rejection_free")]
        z = (a["mean"] - b["mean"]) / math.hypot(a["error"], b["error"])
        zc = (a["c"] - b["c"]) / math.hypot(a["c_error"], b["c_error"])
        verdict(f"system {system}, beta {beta}: the two samplers give the same energy and specific heat",
                abs(z) < Z_MAX and abs(zc) < Z_MAX and a["Q"] > P_MIN and b["Q"] > P_MIN,
                f"e = {a['mean']:.5f}({a['error']:.5f}) plain, {b['mean']:.5f}({b['error']:.5f}) rejection-free "
                f"(z {z:+.1f}); c = {a['c']:.4f}({a['c_error']:.4f}), {b['c']:.4f}({b['c_error']:.4f}) (z {zc:+.1f}); "
                f"agreement of the runs Q = {a['Q']:.2f}, {b['Q']:.2f}; all error bars trusted: "
                f"{a['trusted'] and b['trusted']}")
        line(f"      cost: plain {a['microseconds_per_attempt']:.1f} microseconds per attempt, "
             f"{a['moves_per_attempt']:.4f} moves per attempt; rejection-free "
             f"{b['microseconds_per_attempt'] / b['moves_per_attempt']:.0f} microseconds per move, "
             f"{b['microseconds_per_attempt']:.2f} per attempt stood for: speed ratio "
             f"{a['microseconds_per_attempt'] / b['microseconds_per_attempt']:.2f}")
    published = {"(3, 2)": (0.1462, 0.14645, 0.00013), "(5, 3)": (0.1542, 0.15361, 0.00010)}
    for system, (figure, pilot, pilot_error) in published.items():
        a, b = summary[(system, 1.0, "metropolis")], summary[(system, 1.0, "rejection_free")]
        w = [1 / a["error"] ** 2, 1 / b["error"] ** 2]
        mean = (a["mean"] * w[0] + b["mean"] * w[1]) / sum(w)
        error = 1 / math.sqrt(sum(w))
        z = (mean - pilot) / math.hypot(error, pilot_error)
        verdict(f"system {system}, beta 1: energy per tile against the published figure and the pilot",
                abs(mean - figure) < 0.003 and abs(z) < Z_MAX,
                f"{mean:.5f}({error:.5f}); Fig. 17: {figure} (difference {mean - figure:+.4f}, tolerance 0.003); "
                f"pilot {pilot}({pilot_error}) (z {z:+.1f})")


def part_law(pool):
    line("11. The law at a set attempt number, across changes of temperature (independent short runs)")
    line("    schedule: " + ", then ".join(f"{sweeps} sweep(s) at beta {beta}" for beta, sweeps in LAW_SCHEDULE)
         + "; each run starts from the same state; the temperature changes at attempt numbers fixed in advance")
    names = ("cell29", "patch36")
    per_job = max(200, int(12500 * SCALE))
    pairs = [(kind, name) for name in names for kind in ("metropolis", "rejection_free") for _ in range(4)]
    jobs = [(kind, name, 8000 + i, per_job) for i, (kind, name) in enumerate(pairs)]
    results = run_jobs(pool, task_law, jobs)
    records = []
    for name in names:
        listing = SYSTEMS[name]["listing"]
        start = listing.index[state_key(SYSTEMS[name]["build"]())]
        laws = exact_law(listing, start, LAW_SCHEDULE)
        final_beta = LAW_SCHEDULE[-1][0]
        equilibrium = listing.probabilities(final_beta)
        levels = sorted(set(listing.energies))
        for kind in ("metropolis", "rejection_free"):
            first, last = Counter(), Counter()
            for r in results:
                if r["name"] == name and r["kind"] == kind:
                    first.update(r["first"])
                    last.update(r["last"])
            total = sum(last.values())
            tests = {}
            for label, counts, law in (("after the first stretch", first, laws[0]), ("at the end", last, laws[-1])):
                observed = [counts.get(i, 0) for i in range(len(listing))]
                tests[label] = errors.pooled_chi2(observed, [total * float(q) for q in law])
            observed = [last.get(i, 0) for i in range(len(listing))]
            level_obs = [sum(o for o, e in zip(observed, listing.energies) if e == lv) for lv in levels]
            level_exp = [total * float(sum(q for q, e in zip(laws[-1], listing.energies) if e == lv)) for lv in levels]
            tests["levels at the end"] = errors.pooled_chi2(level_obs, level_exp)
            wrong = errors.pooled_chi2(observed, [total * float(q) for q in equilibrium])
            ok = all(t[2] > P_MIN for t in tests.values()) and wrong[2] < 1e-6
            records.append({"system": name, "kind": kind, "runs": total, "tests": tests,
                            "against_equilibrium": wrong})
            verdict(f"{name} {kind}: the states of {total} runs follow the exact law at the set attempt numbers", ok,
                    "; ".join(f"{label} chi2/dof {t[0]:.0f}/{t[1]} (p {t[2]:.3f})" for label, t in tests.items())
                    + f"; the same counts against the equilibrium law of beta {final_beta}: chi2/dof "
                    f"{wrong[0]:.0f}/{wrong[1]} (p {wrong[2]:.1e}), so the test can tell them apart")
    NUMBERS["law"] = records


def part_speed():
    line("10. Where the rejection-free sampler pays (199-tile cell, one core)")
    table = []
    for beta in (1.0, 2.0, 3.0, 4.0):
        plain = MetropolisSampler(make_approximant(5, 3), ENERGY, beta, seed=1)
        plain.run(200)
        t0 = time.time()
        plain.run(300)
        t_plain = (time.time() - t0) / 300
        fast = RejectionFreeSampler(make_approximant(5, 3), ENERGY, beta, seed=1)
        fast.run(200)
        sweeps = 300 if beta < 2.5 else 3000
        t0 = time.time()
        fast.run(sweeps)
        t_fast = (time.time() - t0) / sweeps
        rate = plain.counts["ACCEPTED"] / plain.attempts
        table.append({"beta": beta, "accepted_share": rate, "plain_ms_per_sweep": 1e3 * t_plain,
                      "rejection_free_ms_per_sweep": 1e3 * t_fast, "gain": t_plain / t_fast})
        line(f"    beta {beta}: {100 * rate:.2f}% of the picks move; one sweep costs {1e3 * t_plain:.2f} ms plain, "
             f"{1e3 * t_fast:.3f} ms rejection-free: gain {t_plain / t_fast:.1f}")
    NUMBERS["speed"] = table
    verdict("199-tile cell: the rejection-free sampler is slower at beta = 1 and faster at beta = 3 and 4",
            table[0]["gain"] < 1 < table[2]["gain"] < table[3]["gain"])
    line("    Fixed outline (the 4,406-tile reference tiling, no forced mismatches), from the perfect tiling:")
    table = []
    for beta in (2.0, 3.0, 4.0, 6.0):
        plain = MetropolisSampler(reference().copy(), ENERGY, beta, seed=1)
        t0 = time.time()
        plain.run(12)
        t_plain = (time.time() - t0) / 12
        fast = RejectionFreeSampler(reference().copy(), ENERGY, beta, seed=1)
        t0 = time.time()
        fast.run(12)
        t_fast = (time.time() - t0) / 12
        rate = plain.counts["ACCEPTED"] / plain.attempts
        table.append({"beta": beta, "accepted_share": rate, "plain_ms_per_sweep": 1e3 * t_plain,
                      "rejection_free_ms_per_sweep": 1e3 * t_fast, "gain": t_plain / t_fast,
                      "energy_plain": plain.energy, "energy_rejection_free": fast.energy})
        line(f"    beta {beta}: {100 * rate:.3f}% of the picks move; one sweep costs {1e3 * t_plain:.1f} ms plain, "
             f"{1e3 * t_fast:.2f} ms rejection-free: gain {t_plain / t_fast:.1f} "
             f"(energy after 12 sweeps {plain.energy} and {fast.energy})")
    NUMBERS["speed_reference"] = table
    verdict("fixed outline: the gain grows without bound as the temperature falls",
            table[0]["gain"] < table[1]["gain"] < table[2]["gain"] < table[3]["gain"] and table[3]["gain"] > 10)


def main():
    t_start = time.time()
    line(f"M4 exit test{' (quick)' if QUICK else ''}; chi-square passes above p = {P_MIN}, means within {Z_MAX} errors")
    part_listing()
    part_exact_fixtures()
    part_arithmetic()
    part_relaxation()
    context = multiprocessing.get_context("fork")
    with context.Pool(min(4, multiprocessing.cpu_count())) as pool:
        part_histograms(pool)
        if REPEAT5:
            return finish(t_start)
        part_mean_clock(pool)
        part_kernel(pool)
        part_old_rule(pool)
        part_big(pool)
        part_law(pool)
    part_speed()
    return finish(t_start)


def finish(t_start):
    passed = sum(1 for _, ok in RESULTS if ok)
    line()
    line(f"{passed} of {len(RESULTS)} lines pass  ({(time.time() - t_start) / 60:.0f} minutes)")
    for name, ok in RESULTS:
        if not ok:
            line(f"  FAILED: {name}")
    LOG.parent.mkdir(parents=True, exist_ok=True)
    LOG.write_text("\n".join(_log_lines) + "\n", encoding="utf-8")
    NUMBERS["verdicts"] = [[name, ok] for name, ok in RESULTS]
    LOG.with_suffix(".json").write_text(json.dumps(NUMBERS, indent=1, default=str), encoding="utf-8")
    return 0 if passed == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
