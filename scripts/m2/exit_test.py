"""M2 exit test: the record behind docs/m2/exit-test.md.

Parts:
  1. the 4,406-tile reference tiling (fixed outline): every measure, the ring atlas, peaks
     against the window transform;
  2. the periodic cells in the state the generator gives (a lowest state): every measure;
  3. scrambled states: the reference with the four-level rule, the reference without it (the
     unrestricted control, where the index spreads), and a cell;
  4. every tiling of the 29-tile cell (listed up to a shift of the whole tiling): how the
     measures sort the 13,888 tilings by energy, and which lowest states are ideal cuts.

  5. the stored infinite-temperature runs (infinite_temperature_width.json and
     spectrum_methods_1364.json) against the published stiffness; nothing is run again.

Since 25 December 2026 every part ends with judged lines ([PASS] or [FAIL], with the value and its
limit) and the script returns 1 when a line fails. Until then it only printed numbers, and the
verdict of 10 December was read off by hand. The limits and where each comes from are in Section 7
of docs/m2/exit-test.md. The numbers printed before the lines are those of the first version.

Run: python scripts/m2/exit_test.py > docs/m2/logs/exit_test_judged.log
     (docs/m2/logs/exit_test.log is the first run and stays as it is)
     python scripts/m2/exit_test.py 1 3      only these parts
"""
import json
import random
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from src.lattice.approximant import make_approximant  # noqa: E402
from src.lattice.json_io import load_legacy  # noqa: E402
from src.lattice.state import FlipStatus, TilingState  # noqa: E402
from src.lattice.checks import VERTEX_TYPES  # noqa: E402
from src.measures import clusters, fourier, perp, stars, summary, violations  # noqa: E402

REFERENCE = ROOT / "data/sample_example/processed/penrose_tiling_energy_initialized.json"
TAU = (1 + 5 ** 0.5) / 2
RING_FREQUENCIES = dict(VERTEX_TYPES.values())        # de Bruijn's eight stars
CELLS = ((1, 1), (2, 1), (3, 2), (5, 3), (8, 5), (13, 8), (21, 13))


LOGS = ROOT / "docs/m2/logs"
LISTING = ROOT / "docs/model-choice/logs/small_cells.json"    # the pilot's own listing of the 29-tile cell
VERDICTS = []


def print_lines(lines):
    """Print judged lines (name, passed, value and limit) and keep them for the last count."""
    print()
    for name, passed, detail in lines:
        VERDICTS.append((name, bool(passed)))
        print(f"  [{'PASS' if passed else 'FAIL'}] {name} :: {detail}")


# ------------------------------------------------------------------ the judged lines
# Each function takes measured values and returns the lines. "Unit test" means the limit stood in
# tests/m2/test_measures.py before the first run of this script was committed (40c9e38 to d843c68).

def judge_perfect(r, shares, stars_found, peaks, profile, clusters_found, jacks, without_shifts):
    """Part 1: the perfect tiling with a fixed outline."""
    bad = [r["violations_single"], r["violations_double"], r["violations_mixed"], r["violations_undecorated_edges"]]
    area = 1 / (2 * (1 + TAU ** 2))                   # small and large window, as shares of all four
    ideal = {1: area, 2: 0.5 - area, 3: 0.5 - area, 4: area}
    worst_share = max(abs(shares[k] - ideal[k]) for k in ideal)
    outside = [r["window_outside_stored"], r["window_outside_mean"], r["window_outside_minimax"]]
    ring = max(abs(stars_found.get(name, 0.0) - f) for name, f in RING_FREQUENCIES.items())
    peak = max(abs(a - b) for a, b in peaks.values())
    return [
        ("1.1 no violation of any kind", not any(bad), f"single, double, mixed, undecorated {bad}, limit 0"),
        ("1.2 four index values, none outside 1 to 4", r["index_values"] == 4 and r["index_outside_1_4"] == 0,
         f"{r['index_values']} values, {r['index_outside_1_4']} vertices outside"),
        ("1.3 shares of the index values are the window areas", worst_share < 0.01,
         f"largest difference {worst_share:.4f}, limit 0.01"),
        ("1.4 zero strain, plane fit", r["strain_fit_norm"] < 1e-3, f"{r['strain_fit_norm']:.2e}, limit 1e-3"),
        ("1.5 zero strain, average over the tiles", r["strain_tiles_norm"] < 0.02,
         f"{r['strain_tiles_norm']:.4f}, limit 0.02"),
        ("1.6 width W2 is that of uniformly filled windows", abs(r["W2"] - perp.ideal_width()) < 0.01,
         f"{r['W2']:.4f} against {perp.ideal_width():.4f}, limit 0.01"),
        ("1.7 every vertex inside its window, for all three window positions",
         not any(outside) and r["window_excess"] < 0,
         f"outside (stored, mean, minimax) {outside}, limit 0; excess {r['window_excess']:.4f}, limit below 0"),
        ("1.8 control: without the grid shifts the window test finds vertices outside", without_shifts > 0,
         f"{without_shifts} vertices"),
        ("1.9 no foreign star, eight rings with their known frequencies",
         r["foreign_star_fraction"] == 0 and set(stars_found) == set(RING_FREQUENCIES) and ring < 0.01,
         f"{len(stars_found)} rings, largest difference in frequency {ring:.4f}, limit 0.01"),
        ("1.10 peak heights are those of the window transform", peak < 0.01,
         f"largest difference {peak:.4f}, limit 0.01"),
        ("1.11 the peak stands at its place, as wide as the patch allows",
         max(abs(x) for x in profile["max_offset"]) <= 0.0125 and 0.05 < profile["fwhm_x"] < 0.15
         and 0.05 < profile["fwhm_y"] < 0.15,
         f"offset {profile['max_offset']}, limit 0.0125; width {profile['fwhm_x']} by {profile['fwhm_y']}, limits 0.05 to 0.15"),
        ("1.12 C clusters: no more than J vertices", clusters_found["count"] <= jacks and 0.85 < clusters_found["ratio"] < 1,
         f"{clusters_found['count']} for {jacks} J vertices; ratio {clusters_found['ratio']:.4f}, limits 0.85 to 1"),
    ]


def judge_cells(cells, spread):
    """Part 2: the cells as generated, and 200 shift sets of the 76-tile cell."""
    peak = {n: max(abs(a - b) for a, b in c["peaks"]) for n, c in cells.items()}
    allowed = {n: 0.03 if n < 100 else 0.01 for n in cells}
    judged = [n for n in cells if n >= 76]            # the unit test covers 76 and 521 tiles
    return [
        ("2.1 two violations on every cell", all(c["violations"] == 2 for c in cells.values()),
         f"{[c['violations'] for c in cells.values()]} on {list(cells)} tiles, limit exactly 2"),
        ("2.2 every generated cell lies in its window",
         all(c["stored"] == 0 and c["minimax"] == 0 and c["excess"] < 0 for c in cells.values()),
         f"outside (stored, minimax) {[(c['stored'], c['minimax']) for c in cells.values()]}, limit 0; "
         f"largest excess {max(c['excess'] for c in cells.values()):.4f}, limit below 0"),
        ("2.3 peak heights of the cells of 76 tiles and more are those of the window transform",
         all(peak[n] < allowed[n] for n in judged),
         ", ".join(f"{n}: {peak[n]:.4f} (limit {allowed[n]})" for n in judged)),
        ("2.4 C clusters: ratio at most 1, none on 11 tiles",
         all(c["c_ratio"] <= 1 for c in cells.values()) and cells[11]["c_ratio"] == 0,
         f"largest {max(c['c_ratio'] for c in cells.values()):.4f}, on 11 tiles {cells[11]['c_ratio']}"),
        ("2.5 76 tiles, 200 shift sets: always two violations, always inside the window",
         set(spread["violations_single"]) == {2} and max(spread["window_outside_minimax"]) == 0
         and max(spread["window_excess"]) < 0,
         f"violations {sorted(set(spread['violations_single']))}; largest excess {max(spread['window_excess']):.4f}, limit below 0"),
    ]


def judge_scrambled(number, name, ideal, hot, rule_on=True):
    """Part 3: a scrambled tiling is clearly worse than the ordered one, on every measure."""
    drop = {k: ideal[k] - hot[k] for k in ("peak_2_1_-1_-2_0", "peak_3_2_-2_-3_0")}
    lines = [
        (f"{number}a {name}: many more violations", hot["violations_single"] > 50 * max(ideal["violations_single"], 1),
         f"{hot['violations_single']} against {ideal['violations_single']}, limit 50 times (at least 50)"),
        (f"{number}b {name}: larger width W2", hot["W2"] > ideal["W2"] + 0.4,
         f"{hot['W2']:.4f} against {ideal['W2']:.4f}, limit +0.4"),
        (f"{number}c {name}: vertices leave the window",
         ideal["window_excess"] < 0 < hot["window_excess"] and hot["window_outside_mean"] > 0.2,
         f"excess {ideal['window_excess']:.4f} to {hot['window_excess']:.4f}, limit 0 between them; share outside "
         f"{hot['window_outside_mean']:.4f}, limit 0.2"),
        (f"{number}d {name}: foreign stars appear",
         ideal["foreign_star_fraction"] < 0.02 and hot["foreign_star_fraction"] > 0.3,
         f"{ideal['foreign_star_fraction']:.4f} (limit 0.02) to {hot['foreign_star_fraction']:.4f} (limit 0.3)"),
        (f"{number}e {name}: C clusters vanish", hot["c_cluster_ratio"] < 0.2 < 0.9 < ideal["c_cluster_ratio"],
         f"{ideal['c_cluster_ratio']:.4f} (limit 0.9) to {hot['c_cluster_ratio']:.4f} (limit 0.2)"),
        (f"{number}f {name}: both peaks fall", min(drop.values()) > 0.1,
         f"by {', '.join(f'{x:.4f}' for x in drop.values())}, limit 0.1"),
        (f"{number}g {name}: share of flippable places is that of the random tiling",
         abs(hot["flippable_fraction"] - 0.32) <= 0.03, f"{hot['flippable_fraction']:.4f}, Henley 0.32 +- 0.03"),
    ]
    if rule_on:
        lines.append((f"{number}h {name}: the four-level rule keeps four index values",
                      hot["index_values"] == 4 and hot["index_outside_1_4"] == 0,
                      f"{hot['index_values']} values, {hot['index_outside_1_4']} vertices outside"))
    else:
        lines.append((f"{number}h {name}: the index spreads", hot["index_values"] > 4 and hot["index_outside_1_4"] > 0,
                      f"{hot['index_values']} values, {hot['index_outside_1_4']} vertices outside, limits 4 and 0"))
    return lines


def judge_listing(counts, inside, means, expected):
    """Part 4: every tiling of the 29-tile cell."""
    levels = sorted(counts)

    def ordered(name, sign, strict=True):
        steps = [sign * (means[name][b] - means[name][a]) for a, b in zip(levels, levels[1:])]
        return all(x > 0 for x in steps) if strict else all(x >= 0 for x in steps)
    return [
        ("4.1 same number of tilings on each energy level as the pilot's listing", counts == expected,
         f"{sum(counts.values())} tilings on {len(counts)} levels, pilot {sum(expected.values())} on {len(expected)}"),
        ("4.2 only lowest states lie strictly inside a window, 24 of them", inside[levels[0]] == 24
         and not any(inside[e] for e in levels[1:]), f"{[inside[e] for e in levels]}, limit 24 and then 0"),
        ("4.3 on average every measure gets worse with the energy: W2, excess, foreign stars rise, the peak falls, "
         "C clusters do not rise",
         ordered("W2", 1) and ordered("excess", 1) and ordered("foreign", 1) and ordered("peak", -1)
         and ordered("c", -1, strict=False), "ten levels, each compared with the one below it"),
    ]


def judge_infinite_temperature(widths, spectrum):
    """Part 5: the stored infinite-temperature runs against Tang and Jaric, Table I: K = 0.740 +- 0.032."""
    low, high = 0.740 - 0.032, 0.740 + 0.032
    lines = [("5.1 K from the slope of W2 against ln N is inside the published error bar", low <= widths["K_from_slope"] <= high,
              f"{widths['K_from_slope']:.3f}, limits {low:.3f} to {high:.3f}")]
    for cell in widths["cells"]:
        two = sorted(cell["K_by_mode"].values(), key=lambda v: v["q2"])[:2]
        k = sum(v["K"] for v in two) / 2
        lines.append((f"5.2 {cell['N']} tiles: K from the two longest waves (vertex sum) is inside the published error bar",
                      low <= k <= high, f"{k:.3f}, limits {low:.3f} to {high:.3f}"))
    for cell in widths["cells"]:
        diff = [c["W2_second_half"] - c["W2_first_half"] for c in widths["chains"] if c["N"] == cell["N"]]
        mean = sum(diff) / len(diff)
        error = (sum((d - mean) ** 2 for d in diff) / (len(diff) - 1) / len(diff)) ** 0.5
        lines.append((f"5.3 {cell['N']} tiles: the two halves of the runs give the same W2", abs(mean) <= 3 * error,
                      f"second minus first {mean:+.4f}({error:.4f}) from {len(diff)} chains, limit three errors"))
    values = [row["K"]["surface_0.0"][0] for row in spectrum["rows"]]
    lines.append(("5.4 1,364 tiles: K from the interpolated surface is inside the published error bar at every wave vector up to 1.5",
                  all(low <= k <= high for k in values), f"{', '.join(f'{k:.3f}' for k in values)}, limits {low:.3f} to {high:.3f}"))
    return lines


def show(title, record):
    print(f"\n{title}")
    for key, value in record.items():
        print(f"    {key:32s} {value:.6g}" if isinstance(value, float) else f"    {key:32s} {value}")


def scramble(state, sweeps, seed):
    rng = random.Random(seed)
    n = state.n_vertices
    outcome = Counter()
    for _ in range(sweeps * n):
        outcome[state.flip(state.slot_vert[rng.randrange(n)])[0].name] += 1
    return dict(outcome)


def part_1():
    print("=" * 78 + "\nPART 1. Reference tiling, fixed outline (4,406 tiles)\n" + "=" * 78)
    state = load_legacy(REFERENCE)
    measured = summary.measure_all(state)
    show("All measures", measured)
    print(f"\n    ideal W2 (uniformly filled windows, zero strain)  {perp.ideal_width():.6f}")
    fit, _ = perp.fitted_strain(state)
    print("    fitted strain (plane fit, Tang-Jaric Eq. 2.11):", [[round(x, 6) for x in row] for row in fit])
    without_shifts = perp.window_report(state, (0.0, 0.0))["outside"]
    print("    window, no grid shifts used: outside =", without_shifts)
    census = stars.ring_census(state)
    print("\nRings found (closed vertices: %d, open: %d):" % (census["closed"], census["open"]))
    rings = Counter()
    for v in state.slot_vert:
        r = stars.ring(state, v)
        if r is not None:
            rings[r] += 1
    for r, count in rings.most_common():
        print(f"    {stars.PENROSE_RINGS.get(r, 'foreign'):3s} {count:5d}  {count / census['closed']:.4f}  {r}")
    print("\nPeaks: indices m, |Q|, measured I/N, window transform")
    peaks = {}
    for m in summary.DEFAULT_PEAKS:
        q = fourier.peak_vector(state, m)
        peaks[m] = fourier.peak_height(state, m), fourier.ideal_peak_height(state, m)
        print(f"    {m}  |Q| = {(q @ q) ** 0.5:7.4f}  {peaks[m][0]:.4f}  {peaks[m][1]:.4f}")
    profile = fourier.peak_profile(state, (2, 1, -1, -2, 0), 0.2, 16)
    print("    profile of (2,1,-1,-2,0):", {k: (round(v, 4) if isinstance(v, float) else v) for k, v in profile.items()})
    found = clusters.c_cluster_density(state)
    print("\nC clusters:", found, "| J vertices:", census["names"]["J"])
    field = [s for _, s, _ in perp.strain_field(state, radius=8.0) if s is not None]
    print(f"\nLocal strain, discs of radius 8: {len(field)} discs, largest norm "
          f"{max(perp.strain_norm(s) for s in field):.4f}")
    names = Counter()
    for r, count in rings.items():
        names[stars.PENROSE_RINGS.get(r, "foreign")] += count / census["closed"]
    shares = {k: measured[f"index_share_{k}"] for k in (1, 2, 3, 4)}
    print_lines(judge_perfect(measured, shares, names, peaks, profile, found, census["names"]["J"], without_shifts))


def part_2():
    print("\n" + "=" * 78 + "\nPART 2. Periodic cells as generated (lowest states)\n" + "=" * 78)
    print(f"{'N':>5} {'viol':>4} {'W2':>7} {'ideal':>7} {'|E|':>8} {'out_st':>6} {'out_mm':>6} {'excess':>8} "
          f"{'out_mean':>8} {'foreign':>7} {'hex':>5} {'C ratio':>7}  peaks (measured/window)")
    cells = {}
    for p, q in CELLS:
        state = make_approximant(p, q)
        strain = perp.strain_from_periods(state.periods)
        record = summary.measure_all(state)
        stored = perp.window_report(state, "stored")["outside"]
        mean = perp.window_report(state, "mean")["outside"]
        peaks = " ".join(f"{fourier.peak_height(state, m):.3f}/{fourier.ideal_peak_height(state, m):.3f}"
                         for m in summary.DEFAULT_PEAKS[2:])
        print(f"{state.n_tiles:>5} {record['violations_single']:>4} {record['W2']:>7.4f} "
              f"{perp.ideal_width(strain):>7.4f} {record['strain_norm']:>8.5f} {stored:>6} "
              f"{round(record['window_outside_minimax'] * state.n_vertices):>6} {record['window_excess']:>8.4f} "
              f"{mean:>8} {round(record['foreign_star_fraction'] * state.n_vertices):>7} {record['hexagons']:>5} "
              f"{record['c_cluster_ratio']:>7.4f}  {peaks}")
        cells[state.n_tiles] = {
            "violations": record["violations_single"], "stored": stored, "excess": record["window_excess"],
            "minimax": round(record["window_outside_minimax"] * state.n_vertices), "c_ratio": record["c_cluster_ratio"],
            "peaks": [(fourier.peak_height(state, m), fourier.ideal_peak_height(state, m)) for m in summary.DEFAULT_PEAKS]}
    print("\n76-tile cell, 200 random shift sets: range of each measure over the lowest states")
    from fractions import Fraction
    rng = random.Random(7)
    spread = defaultdict(list)
    for _ in range(200):
        shifts = [Fraction(rng.randrange(1, d), d) for d in (1009, 1013, 1019, 1021)]
        record = summary.measure_all(make_approximant(3, 2, shifts))
        for key in ("violations_single", "W2", "window_excess", "window_outside_minimax", "window_outside_mean",
                    "foreign_star_fraction", "hexagons", "c_cluster_ratio", "peak_2_1_-1_-2_0"):
            spread[key].append(record[key])
    for key, values in spread.items():
        print(f"    {key:28s} {min(values):.4f} .. {max(values):.4f}")
    print_lines(judge_cells(cells, spread))


def part_3():
    print("\n" + "=" * 78 + "\nPART 3. Scrambled states (every allowed flip accepted)\n" + "=" * 78)
    keys = ("violations_single", "violations_undecorated_edges", "index_values", "index_outside_1_4", "W2",
            "window_outside_mean", "window_excess", "foreign_star_fraction", "flippable_fraction",
            "peak_2_1_-1_-2_0", "peak_3_2_-2_-3_0", "c_cluster_ratio")
    rows = []
    state = load_legacy(REFERENCE)
    rows.append(("reference, perfect", summary.measure_all(state)))
    print("reference, four-level rule on, 100 sweeps:", scramble(state, 100, 21))
    rows.append(("reference, four-level, hot", summary.measure_all(state)))
    state = load_legacy(REFERENCE, four_level=False)
    print("reference, rule off (control), 100 sweeps:", scramble(state, 100, 21))
    rows.append(("reference, rule off, hot", summary.measure_all(state)))
    for p, q in ((8, 5), (13, 8)):
        state = make_approximant(p, q)
        rows.append((f"{state.n_tiles} cell, lowest", summary.measure_all(state)))
        scramble(state, 300, 22)
        rows.append((f"{state.n_tiles} cell, hot", summary.measure_all(state)))
    print(f"\n{'':30s}" + "".join(f"{name[:26]:>28s}" for name, _ in rows))
    for key in keys:
        print(f"{key:30s}" + "".join(f"{record[key]:>28.4f}" for _, record in rows))
    r = dict(rows)
    perfect = r["reference, perfect"]
    print_lines(judge_scrambled("3.1", "reference, rule on", perfect, r["reference, four-level, hot"])
           + judge_scrambled("3.2", "reference, rule off", perfect, r["reference, rule off, hot"], rule_on=False)
           + judge_scrambled("3.3", "521 tiles", r["521 cell, lowest"], r["521 cell, hot"])
           + judge_scrambled("3.4", "1,364 tiles", r["1364 cell, lowest"], r["1364 cell, hot"]))


def translation_key(state):
    """The tiling up to a shift of the whole: anchor on each vertex of the rarest index value."""
    counts = Counter(state.index(v) for v in state.slot_vert)
    k = min(counts, key=lambda value: (counts[value], value))
    faces = [state.face(t) for t in range(len(state.tile_base))]
    reduce = state._reduce
    best = None
    for v in state.slot_vert:
        if state.index(v) != k:
            continue
        d = [-x for x in v]
        d[0] += k - state.index_offset
        key = tuple(sorted((reduce(tuple(a + b for a, b in zip(base, d))), i, j) for base, i, j in faces))
        if best is None or key < best:
            best = key
    return best


def part_4():
    print("\n" + "=" * 78 + "\nPART 4. All tilings of the 29-tile cell, up to a shift\n" + "=" * 78)
    start = make_approximant(2, 1)
    periods = start.periods
    first = translation_key(start)
    seen = {first}
    queue = [first]
    levels = defaultdict(lambda: defaultdict(list))
    started = time.time()
    while queue:
        key = queue.pop()
        state = TilingState(list(key), periods=periods, index_offset=0, four_level=True)
        energy = violations.violation_counts(state)["single"]
        report = perp.window_report(state, "minimax")
        level = levels[energy]
        level["W2"].append(perp.perp_width(state)["W2"])
        level["excess"].append(report["excess"])
        level["ideal"].append(report["excess"] < -1e-9)
        level["edge"].append(abs(report["excess"]) <= 1e-9)
        level["foreign"].append(stars.ring_census(state)["foreign_fraction"])
        level["c"].append(len(clusters.c_cluster_centres(state)))
        level["peak"].append(fourier.peak_height(state, (2, 1, -1, -2, 0)))
        for vertex in list(state.slot_vert):
            status, centre = state.flip(vertex)
            if status is not FlipStatus.DONE:
                continue
            new = translation_key(state)
            if new not in seen:
                seen.add(new)
                queue.append(new)
            state.flip(centre)
    print(f"tilings: {len(seen)}  ({time.time() - started:.0f} s)")
    print(f"{'energy':>6} {'tilings':>8} {'inside':>7} {'on edge':>7} {'mean W2':>8} {'min W2':>7} {'max W2':>7} "
          f"{'mean excess':>11} {'foreign':>8} {'C clusters':>10} {'peak':>7}")
    for energy in sorted(levels):
        level = levels[energy]
        n = len(level["W2"])
        mean = lambda name: sum(level[name]) / n          # noqa: E731
        print(f"{energy:>6} {n:>8} {sum(level['ideal']):>7} {sum(level['edge']):>7} {mean('W2'):>8.4f} {min(level['W2']):>7.4f} "
              f"{max(level['W2']):>7.4f} {mean('excess'):>11.4f} {mean('foreign'):>8.4f} {mean('c'):>10.3f} "
              f"{mean('peak'):>7.4f}")
    total = sum(len(level["W2"]) for level in levels.values())
    w2 = sum(sum(level["W2"]) for level in levels.values()) / total
    print(f"mean W2 over all tilings with equal weight (infinite temperature, exact): {w2:.6f}")
    means = {name: {e: sum(level[name]) / len(level[name]) for e, level in levels.items()}
             for name in ("W2", "excess", "foreign", "c", "peak")}
    pilot = json.loads(LISTING.read_text())["2,1"]["levels"]
    print_lines(judge_listing({e: len(level["W2"]) for e, level in levels.items()},
                         {e: sum(level["ideal"]) for e, level in levels.items()}, means,
                         {int(e): n for e, n in pilot.items()}))


def part_5():
    print("\n" + "=" * 78 + "\nPART 5. Stored runs at infinite temperature (Section 4 of the record)\n" + "=" * 78)
    print_lines(judge_infinite_temperature(json.loads((LOGS / "infinite_temperature_width.json").read_text()),
                                      json.loads((LOGS / "spectrum_methods_1364.json").read_text())))


def main(names):
    for name in names or ["1", "2", "3", "4", "5"]:
        {"1": part_1, "2": part_2, "3": part_3, "4": part_4, "5": part_5}[name]()
    failed = [name for name, passed in VERDICTS if not passed]
    print(f"\n{len(VERDICTS) - len(failed)} of {len(VERDICTS)} lines pass.")
    for name in failed:
        print(f"  failed: {name}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
