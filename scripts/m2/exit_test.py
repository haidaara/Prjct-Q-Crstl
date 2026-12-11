"""M2 exit test: the record behind docs/m2/exit-test.md.

Parts:
  1. the 4,406-tile reference tiling (fixed outline): every measure, the ring atlas, peaks
     against the window transform;
  2. the periodic cells in the state the generator gives (a lowest state): every measure;
  3. scrambled states: the reference with the four-level rule, the reference without it (the
     unrestricted control, where the index spreads), and a cell;
  4. every tiling of the 29-tile cell (listed up to a shift of the whole tiling): how the
     measures sort the 13,888 tilings by energy, and which lowest states are ideal cuts.

Run: python scripts/m2/exit_test.py > docs/m2/logs/exit_test.log
"""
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
from src.measures import clusters, fourier, perp, stars, summary, violations  # noqa: E402

REFERENCE = ROOT / "data/sample_example/processed/penrose_tiling_energy_initialized.json"
CELLS = ((1, 1), (2, 1), (3, 2), (5, 3), (8, 5), (13, 8), (21, 13))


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
    show("All measures", summary.measure_all(state))
    print(f"\n    ideal W2 (uniformly filled windows, zero strain)  {perp.ideal_width():.6f}")
    fit, _ = perp.fitted_strain(state)
    print("    fitted strain (plane fit, Tang-Jaric Eq. 2.11):", [[round(x, 6) for x in row] for row in fit])
    print("    window, no grid shifts used: outside =", perp.window_report(state, (0.0, 0.0))["outside"])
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
    for m in summary.DEFAULT_PEAKS:
        q = fourier.peak_vector(state, m)
        print(f"    {m}  |Q| = {(q @ q) ** 0.5:7.4f}  {fourier.peak_height(state, m):.4f}  "
              f"{fourier.ideal_peak_height(state, m):.4f}")
    profile = fourier.peak_profile(state, (2, 1, -1, -2, 0), 0.2, 16)
    print("    profile of (2,1,-1,-2,0):", {k: (round(v, 4) if isinstance(v, float) else v) for k, v in profile.items()})
    print("\nC clusters:", clusters.c_cluster_density(state), "| J vertices:", census["names"]["J"])
    field = [s for _, s, _ in perp.strain_field(state, radius=8.0) if s is not None]
    print(f"\nLocal strain, discs of radius 8: {len(field)} discs, largest norm "
          f"{max(perp.strain_norm(s) for s in field):.4f}")


def part_2():
    print("\n" + "=" * 78 + "\nPART 2. Periodic cells as generated (lowest states)\n" + "=" * 78)
    print(f"{'N':>5} {'viol':>4} {'W2':>7} {'ideal':>7} {'|E|':>8} {'out_st':>6} {'out_mm':>6} {'excess':>8} "
          f"{'out_mean':>8} {'foreign':>7} {'hex':>5} {'C ratio':>7}  peaks (measured/window)")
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


if __name__ == "__main__":
    parts = sys.argv[1:] or ["1", "2", "3", "4"]
    for name in parts:
        {"1": part_1, "2": part_2, "3": part_3, "4": part_4}[name]()
