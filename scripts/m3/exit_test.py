"""M3 exit test. Every line of the plan's exit test for M3, as a number and PASS or FAIL.

Run:  python scripts/m3/exit_test.py            (about 3 minutes)
      python scripts/m3/exit_test.py --listing  (only the full listing of the 29-tile cell, 9 minutes)
Log:  docs/m3/logs/exit_test.log (and exit_test_listing.log)
"""
import random
import sys
import time
from collections import Counter, deque
from math import exp, inf
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (DONE, PORE_FILE, ROOT, cut_round_pore, drawn_census, list_states,  # noqa: E402
                    load_reference, random_flips)
from src.energy.matching_rules import (MatchingRuleEnergy, OutsideModel, four_level_delta,  # noqa: E402
                                       open_edge_census, toggled_edges, worm_family)
from src.lattice import checks  # noqa: E402
from src.lattice.approximant import make_approximant  # noqa: E402
from src.measures import violations  # noqa: E402

FOUR = MatchingRuleEnergy.four_level()
ALL_CELLS = ((1, 1), (2, 1), (3, 2), (5, 3), (8, 5), (13, 8), (21, 13))
RESULTS = []


def line(text=""):
    print(text, flush=True)


def verdict(name, ok, detail=""):
    RESULTS.append((name, bool(ok)))
    line(f"  [{'PASS' if ok else 'FAIL'}] {name}{': ' + detail if detail else ''}")


# ------------------------------------------------------------------ 1 and 2: the perfect tiling
def perfect_tiling():
    line("1-2. Perfect tiling with a fixed outline (4,406 tiles, data/sample_example)")
    state = load_reference()
    census = FOUR.census(state)
    line(f"  counted: {census['convention']}; shared edges {census['shared_edges']}, open {census['open_edges']}")
    verdict("energy of the perfect tiling is 0 (lowest possible: the energy is a count)",
            FOUR.total(state) == 0 and census["counts"] == {"single": 0, "double": 0, "mixed": 0})
    costs = Counter()
    for vertex in state.slot_vert:
        cost = FOUR.flip_cost(state, vertex)
        if cost.status is DONE:
            costs[cost.delta] += 1
    verdict("every possible single flip raises the energy (all flips tried, pins off)",
            min(costs) > 0, f"{sum(costs.values())} flips, cost {dict(sorted(costs.items()))}")
    pinned = load_reference(pins=True)
    costs = Counter(FOUR.flip_cost(pinned, v).delta for v in pinned.slot_vert if pinned.can_flip(v) is DONE)
    verdict("the same with the pins of the stored file", min(costs) > 0,
            f"{sum(costs.values())} flips, cost {dict(sorted(costs.items()))}")
    line("  Not asked by the plan, counted here: states of energy 0 or 1 that can be reached from the")
    line("  perfect tiling without ever passing energy 2 (pins off).")
    for radius in (0.0, 8.0):
        state = load_reference()
        removed = cut_round_pore(state, radius) if radius else []
        found = low_states(state, 1, 4000)
        levels = Counter(v[0] for v in found.values())
        moved = sorted(v[1] for v in found.values() if v[0] == 0 and v[1])
        line(f"    pore of {len(removed)} tiles: {len(found)} states, by energy {dict(sorted(levels.items()))}; "
             f"other states of energy 0 differ from the perfect tiling by {moved} tiles")


def low_states(state, e_max, cap):
    """{set of changed faces: (energy, tiles moved, flips from the start)} reachable with energy
    <= e_max throughout."""
    start = frozenset(state.faces)
    found = {frozenset(): (0, 0, ())}
    queue = deque([()])
    while queue and len(found) < cap:
        path = queue.popleft()
        back = [state.flip(v)[1] for v in path]
        here = found[frozenset(set(state.faces) ^ start)][0]
        moves = []
        for vertex in list(state.slot_vert):
            status, plan = state.flip_plan(vertex)
            if status is DONE:
                delta = four_level_delta(FOUR, state, plan)
                if here + delta <= e_max:
                    moves.append((vertex, delta))
        for vertex, delta in moves:
            _, new_centre = state.flip(vertex)
            key = frozenset(set(state.faces) ^ start)
            if key not in found:
                found[key] = (here + delta, len(key) // 2, path + (vertex,))
                queue.append(path + (vertex,))
            state.flip(new_centre)
        for vertex in reversed(back):
            state.flip(vertex)
    return found


# ------------------------------------------------------------------ 3 and 4: counts by four routes
def four_routes():
    line()
    line("3-4. Energy against the M2 weighted count, the arrow-free count (M1) and arrows drawn on")
    line("     every tile (scripts/m3/common.py), edge by edge")
    states = edge_checks = 0
    bad = 0
    rng = random.Random(2026)
    plan = (((1, 1), 1500, 5), ((2, 1), 2500, 10), ((3, 2), 3000, 20), ((5, 3), 2000, 40), ((8, 5), 700, 100))
    for (p, q), n_states, gap in plan:
        state = make_approximant(p, q)
        seen = Counter()
        for _ in range(n_states):
            random_flips(state, gap, rng)
            mine = FOUR.census(state)
            ok = (sorted(mine["single"]) == sorted(checks.single_arrow_violations(state))
                  == sorted(violations.violation_census(state, "index")["single"])
                  == sorted(drawn_census(state)["single"]))
            ok = ok and FOUR.total(state) == violations.weighted_violations(state, 1, 5, 7)
            ok = ok and not mine["double"] and not mine["mixed"]
            bad += not ok
            states += 1
            edge_checks += mine["shared_edges"]
            seen[FOUR.total(state)] += 1
        line(f"  periodic cell of {state.n_tiles} tiles: {n_states} states, energies {min(seen)} to {max(seen)}")
    periodic_states = states
    verdict("index arrows on periodic cells, across the seam", bad == 0,
            f"{states} disordered states, {edge_checks} shared edges compared, {bad} disagreements")

    bad_open = n_open = 0
    for radius, label in ((0.0, "fixed outline"), (6.0, "outline and a round pore"), (None, "stored pore file")):
        state = load_reference(path=PORE_FILE) if radius is None else load_reference()
        if radius:
            cut_round_pore(state, radius)
        for _ in range(60):
            random_flips(state, state.n_vertices // 2, rng)
            mine = FOUR.census(state)
            ok = (sorted(mine["single"]) == sorted(checks.single_arrow_violations(state))
                  == sorted(violations.violation_census(state, "index")["single"])
                  == sorted(drawn_census(state)["single"]))
            ok = ok and mine["open_edges"] == sum(open_edge_census(state).values())
            bad_open += not ok
            n_open += 1
        line(f"  {label}: 60 states, last energy {FOUR.total(state)}, open edges {mine['open_edges']}")
    verdict("index arrows at open edges (rim and pore)", bad_open == 0, f"{n_open} states, {bad_open} disagreements")

    bad_stored = n_stored = 0
    weights = (1.0, 2.5, 0.75)
    energy = MatchingRuleEnergy(*weights, source="stored")
    for (p, q) in ((2, 1), (3, 2), (5, 3)):
        state = make_approximant(p, q)
        for k in range(600):
            if k % 3 == 0:
                state.tile_arrow = [rng.randrange(2) for _ in state.tile_arrow]
            random_flips(state, 20, rng)
            mine, other = energy.census(state), violations.violation_census(state, "stored")
            ok = all(sorted(mine[kind]) == sorted(other[kind]) for kind in ("single", "double", "mixed"))
            ok = ok and abs(energy.total(state) - violations.weighted_violations(state, *weights, source="stored")) < 1e-9
            bad_stored += not ok
            n_stored += 1
    verdict("stored arrows with three weights (1, 2.5, 0.75) against the M2 count", bad_stored == 0,
            f"{n_stored} states with random arrow bits, {bad_stored} disagreements")
    total = periodic_states + n_open + n_stored
    verdict("at least 10,000 random states compared in all", total >= 10000, f"{total}")


# ------------------------------------------------------------------ 5: local change = recount
def local_change():
    line()
    line("5. Local energy change of a flip against the difference of two full recounts")
    rng = random.Random(55)

    def walk(state, energy, attempts):
        total = energy.total(state)
        steps, wrong = Counter(), 0
        for _ in range(attempts):
            vertex = state.slot_vert[rng.randrange(len(state.slot_vert))]
            cost = energy.flip_cost(state, vertex)
            if state.flip(vertex)[0] is not DONE:
                continue
            new_total = energy.total(state)
            wrong += abs((new_total - total) - cost.delta) > 1e-9
            steps[round(cost.delta, 6)] += 1
            total = new_total
        return steps, wrong

    all_wrong = flips = 0
    for (p, q), attempts in (((1, 1), 20000), ((2, 1), 20000), ((3, 2), 20000), ((5, 3), 8000), ((8, 5), 3000)):
        state = make_approximant(p, q)
        steps, wrong = walk(state, FOUR, attempts)
        flips += sum(steps.values())
        all_wrong += wrong
        line(f"  four-level, {state.n_tiles} tiles: {sum(steps.values())} flips, steps {dict(sorted(steps.items()))}, {wrong} wrong")
    verdict("four-level model on periodic cells", all_wrong == 0, f"{flips} flips")
    state = load_reference()
    cut_round_pore(state, 6.0)
    steps, wrong = walk(state, FOUR, 1500)
    verdict("four-level model, fixed outline with a pore", wrong == 0,
            f"{sum(steps.values())} flips, steps {dict(sorted(steps.items()))}")
    state = make_approximant(3, 2)
    violations.decorate_from_index(state)
    steps, wrong = walk(state, MatchingRuleEnergy(1.0, 2.5, 0.75, source="stored"), 20000)
    verdict("transported arrows with three weights, 76 tiles", wrong == 0,
            f"{sum(steps.values())} flips, {len(steps)} different step values")
    state = make_approximant(3, 2)
    violations.decorate_from_index(state)
    energy = MatchingRuleEnergy(1.0, 2.5, 0.75, source="stored")
    total, wrong = energy.total(state), 0
    for _ in range(5000):
        serial = rng.randrange(len(state.tile_base))
        delta = energy.turn_delta(state, serial)
        state.tile_arrow[serial] = 1 - state.tile_arrow[serial]
        new_total = energy.total(state)
        wrong += abs((new_total - total) - delta) > 1e-9
        total = new_total
    verdict("turning the arrows of one tile (move of the full model)", wrong == 0, "5000 turns")


# ------------------------------------------------------------------ 7 and 8: periodic cells
def periodic_cells():
    line()
    line("7-8. Periodic cells of Tang and Jaric: start at 2, even, never below 2, steps -2/0/+2 on")
    line("     the two predicted edges of one family")
    rng = random.Random(8)
    ok_start = ok_walk = True
    for p, q in ALL_CELLS:
        t0 = time.time()
        state = make_approximant(p, q)
        census = FOUR.census(state)
        start = FOUR.total(state)
        parity = tuple(n % 2 for n in census["single_by_family"])
        ok_start = ok_start and start == 2 and parity == (0, 0, 1, 0, 1)
        attempts = 60000 if state.n_tiles < 600 else 40000
        total, steps, wrong, low, high = start, Counter(), 0, start, start
        long_short = Counter()
        for n in range(attempts):
            vertex = state.slot_vert[rng.randrange(state.n_vertices)]
            status, plan = state.flip_plan(vertex)
            if status is not DONE:
                continue
            fast = four_level_delta(FOUR, state, plan)
            if n % 7 == 0 or state.n_tiles < 100:
                cost = FOUR.flip_cost(state, vertex)
                pair = set(toggled_edges(state, plan))
                family = worm_family(state, plan)
                wrong += cost.delta != fast or {e for e, _ in cost.created + cost.healed} != pair
                wrong += bool(cost.changed) or any(e[1] != family for e in pair) or len(pair) != 2
            state.flip(vertex)
            total += fast
            steps[fast] += 1
            long_short[state.index(plan[3]) in (2, 3), fast] += 1
            low, high = min(low, total), max(high, total)
            wrong += total % 2 or total < 2
        census = FOUR.census(state)
        wrong += FOUR.energy_of_counts(census["counts"]) != total
        wrong += tuple(n % 2 for n in census["single_by_family"]) != (0, 0, 1, 0, 1)
        ok_walk = ok_walk and wrong == 0 and set(steps) <= {-2, 0, 2}
        line(f"  ({p},{q}) {state.n_tiles} tiles: start {start}, parity by family {parity}; {sum(steps.values())} flips, "
             f"steps {dict(sorted(steps.items()))}, energy {low} to {high}, wrong {wrong} ({time.time() - t0:.0f} s)")
    verdict("each generated cell starts at energy 2 with parities (0,0,1,0,1)", ok_start)
    verdict("energy even and at least 2; every step -2, 0 or +2 on the two predicted edges; "
            "running total equals a recount at the end", ok_walk)
    shifts_ok = True
    for trial in range(30):
        from fractions import Fraction
        shifts = [Fraction(rng.randrange(-400, 400), 997) for _ in range(4)]
        try:
            state = make_approximant(3, 2, shifts=shifts)
        except ValueError:
            continue
        shifts_ok = shifts_ok and FOUR.total(state) == 2
    verdict("76-tile cell with 30 random grid shifts starts at 2", shifts_ok)
    stats = {}
    found = list_states(make_approximant(1, 1), FOUR, stats)
    levels = dict(sorted(Counter(found.values()).items()))
    verdict("11-tile cell, all states: lowest energy 2", levels == {2: 8, 4: 10, 6: 2} and stats["clashes"] == 0,
            f"{len(found)} states {levels}; {stats['flips']} flips followed, steps {stats['steps']}")


def listing_29():
    line("7 (long). Full listing of the 29-tile cell by flips, energies carried by the local change")
    t0 = time.time()
    stats = {}
    found = list_states(make_approximant(2, 1), FOUR, stats)
    levels = dict(sorted(Counter(found.values()).items()))
    expected = {2: 32, 4: 356, 6: 1478, 8: 3038, 10: 3706, 12: 2916, 14: 1626, 16: 618, 18: 110, 20: 8}
    verdict("29-tile cell: 13,888 states, lowest energy 2, levels as listed by three other threads",
            levels == expected, f"{len(found)} states {levels}")
    verdict("every flip between listed states steps by -2, 0 or +2 and the carried energy never "
            "disagrees with the listed one", stats["clashes"] == 0 and set(stats["steps"]) <= {-2, 0, 2},
            f"{stats['flips']} flips, steps {stats['steps']}")
    for beta, target in ((0.5, 6.561196), (1.0, 4.248673), (2.0, 2.387839)):
        z = sum(exp(-beta * e) for e in found.values())
        mean = sum(e * exp(-beta * e) for e in found.values()) / z
        verdict(f"exact mean energy at beta = {beta}", abs(mean - target) < 5e-7, f"{mean:.6f} (fixture {target})")
    line(f"  ({time.time() - t0:.0f} s)")


# ------------------------------------------------------------------ refusals, weights, legacy, pores
def refusals():
    line()
    line("9. Refusals: the counter gives no number outside the model, a forbidden move is not repaired")
    state = make_approximant(3, 2, four_level=False)
    rng = random.Random(1)
    while not checks.outside_four_levels(state):
        random_flips(state, 50, rng)
    try:
        FOUR.total(state)
        refused = False
    except OutsideModel as error:
        refused = True
        line(f"  message: {error}")
    verdict("a state with an index outside 1..4 gets no energy", refused)
    state = make_approximant(3, 2)
    loose = make_approximant(3, 2, four_level=False)
    seen = wrong = 0
    for _ in range(60):
        for vertex in state.slot_vert:
            if state.can_flip(vertex).name == "FORBIDDEN":
                seen += 1
                wrong += FOUR.flip_cost(state, vertex).delta != inf or FOUR.flip_delta(loose, vertex) != inf
        for _ in range(60):
            vertex = state.slot_vert[rng.randrange(state.n_vertices)]
            if state.flip(vertex)[0] is DONE:
                loose.flip(vertex)
    verdict("a flip that would leave the four levels costs infinity (with the core's rule on or off)",
            seen > 0 and wrong == 0, f"{seen} forbidden flips met")
    state = load_reference()
    violations.decorate_from_index(state)
    unit, hard = MatchingRuleEnergy.transported(), MatchingRuleEnergy(1, inf, inf, source="stored")
    table = Counter()
    wrong = 0
    for vertex in state.slot_vert:
        status, plan = state.flip_plan(vertex)
        if status is not DONE:
            continue
        cost = unit.flip_cost(state, vertex)
        shape = "long" if state.index(vertex) in (2, 3) else "short"
        table[shape, cost.delta, cost.counts["single"], cost.counts["double"], cost.counts["mixed"]] += 1
        wrong += hard.flip_delta(state, vertex) != inf
    line("  transported arrows, first flip from the perfect tiling (hexagon, cost, single, double, mixed): number")
    for key, n in sorted(table.items()):
        line(f"    {key}: {n}")
    by_cost = Counter()
    for key, n in table.items():
        by_cost[key[1]] += n
    verdict("transported arrows: first flip costs 5 to 8 (9 December counts), and with infinite "
            "double and mixed weights every such flip is refused", wrong == 0
            and by_cost == {8: 2142, 7: 51, 6: 43, 5: 22}, f"{dict(sorted(by_cost.items()))}")


def legacy():
    line()
    line("10. The retired energy through the same interface")
    from src.energy.legacy_adapter import LegacyEnergy
    state = load_reference(pins=True)
    old = LegacyEnergy()
    value = old.total(state)
    verdict("legacy energy of the reference reproduces the M0 record 705.18727857", abs(value - 705.18727857) < 1e-6,
            f"{value:.9f}; new energy of the same state: {FOUR.total(state)}")
    costs = Counter()
    rng = random.Random(3)
    flippable = [v for v in state.slot_vert if state.can_flip(v) is DONE]
    lowered = 0
    for vertex in rng.sample(flippable, 12):
        delta = old.flip_delta(state, vertex)
        lowered += delta < 0
        costs[FOUR.flip_delta(state, vertex)] += 1
    line(f"  12 random single flips from the perfect tiling: the legacy energy falls in {lowered}, "
         f"the new energy rises in all ({dict(costs)})")


def pores():
    line()
    line("11. Pores: open edges cost nothing (convention stated with every count)")
    rows = []
    for radius in (2.0, 4.0, 8.0, 12.0, None):
        state = load_reference(path=PORE_FILE) if radius is None else load_reference()
        removed = cut_round_pore(state, radius) if radius else [t for t, p in enumerate(state.tile_present) if not p]
        kinds = checks.edge_kinds(state)
        walls = open_edge_census(state)
        costs = Counter()
        wrong = 0
        for vertex in state.slot_vert:
            status, plan = state.flip_plan(vertex)
            if status is not DONE:
                continue
            where = tuple(sorted(kinds[edge] for edge in toggled_edges(state, plan)))
            delta = FOUR.flip_delta(state, vertex)
            wrong += delta != where.count("shared")
            if "pore" in where:
                costs[delta] += 1
        label = "stored pore file" if radius is None else f"round pore, radius {radius}"
        line(f"  {label}: {len(removed)} tiles removed, energy {FOUR.total(state)}, pore edges single/double "
             f"{walls['pore', 'S']}/{walls['pore', 'D']}; flips with an edge on the pore wall, by cost: {dict(sorted(costs.items()))}")
        rows.append(FOUR.total(state) == 0 and wrong == 0)
    verdict("a pore cut from the perfect tiling leaves energy 0, and a flip costs the number of its "
            "two edges that are shared", all(rows))


def speed():
    line()
    line("Speed (pure Python, one core)")
    state = make_approximant(8, 5)
    rng = random.Random(1)
    random_flips(state, 5000, rng)
    vertices = [v for v in state.slot_vert if state.can_flip(v) is DONE]
    t0 = time.perf_counter()
    for _ in range(20):
        for v in vertices:
            FOUR.flip_cost(state, v)
    t1 = time.perf_counter()
    for _ in range(20):
        for v in vertices:
            four_level_delta(FOUR, state, state.flip_plan(v)[1])
    t2 = time.perf_counter()
    n = 20 * len(vertices)
    line(f"  twelve-edge change: {1e6 * (t1 - t0) / n:.0f} microseconds; two-edge rule (with its flip plan): "
         f"{1e6 * (t2 - t1) / n:.0f} microseconds; full recount of 521 tiles: "
         f"{1e3 * min(_timed(FOUR.total, state) for _ in range(5)):.1f} ms")


def _timed(function, *args):
    t0 = time.perf_counter()
    function(*args)
    return time.perf_counter() - t0


def main():
    t0 = time.time()
    line("M3 exit test: matching-rule energy (src/energy/matching_rules.py)")
    line(f"model: {FOUR.name}; weights {FOUR.weights}; counted: {FOUR.convention}")
    line()
    if "--listing" in sys.argv:
        listing_29()
    else:
        perfect_tiling()
        four_routes()
        local_change()
        periodic_cells()
        refusals()
        legacy()
        pores()
        speed()
    line()
    failed = [name for name, ok in RESULTS if not ok]
    line(f"{len(RESULTS) - len(failed)} of {len(RESULTS)} lines pass" + (f"; FAILED: {failed}" if failed else "")
         + f" ({time.time() - t0:.0f} s)")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
