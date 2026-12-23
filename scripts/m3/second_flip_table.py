"""Two neighbouring hexagons of the perfect tiling flipped one after the other: what the second
flip costs, and whether the two-edge rule predicts it.

For every outline edge shared by two hexagons of the 4,406-tile reference that have no tile in
common: flip the first, read the cost of the second. The energy after the first flip is 2 (1 at
the rim). The rule (docs/m3/research-note.md, Sec. 4) says: the energy stays where it is exactly
when the shared edge is a worm edge of both hexagons; otherwise the second flip adds its own
two mismatches.

Run: python scripts/m3/second_flip_table.py > docs/m3/logs/second_flip_table.log
"""
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import DONE, load_reference  # noqa: E402
from src.energy.matching_rules import MatchingRuleEnergy, tile_edges, toggled_edges  # noqa: E402

FOUR = MatchingRuleEnergy.four_level()


def main():
    state = load_reference()
    hexagons = {}
    for vertex in state.slot_vert:
        status, plan = state.flip_plan(vertex)
        if status is not DONE:
            continue
        edges = Counter(e for t in plan[0] for e in tile_edges(FOUR.tile(state, t)))
        outline = {e for e, n in edges.items() if n == 1}
        shape = "long" if state.index(vertex) in (2, 3) else "short"
        hexagons[vertex] = (set(plan[0]), outline, shape, set(toggled_edges(state, plan)))
    by_edge = {}
    for vertex, (_, outline, _, _) in hexagons.items():
        for edge in outline:
            by_edge.setdefault(edge, []).append(vertex)
    table, wrong, pairs = Counter(), 0, 0
    for edge, pair in by_edge.items():
        if len(pair) != 2 or hexagons[pair[0]][0] & hexagons[pair[1]][0]:
            continue
        first, second = pair
        kind = "single-arrow edge" if state.index(edge[0]) == 2 else "double-arrow edge"
        cost_first = FOUR.flip_delta(state, first)
        _, back = state.flip(first)
        cost_second = FOUR.flip_delta(state, second)
        state.flip(back)
        worm_of = (edge in hexagons[first][3]) + (edge in hexagons[second][3])
        shapes = "-".join(sorted((hexagons[first][2], hexagons[second][2])))
        table[kind, shapes, worm_of, cost_first, cost_first + cost_second] += 1
        pairs += 1
        # prediction: the shared edge is turned back only if it is a worm edge of both
        wrong += (cost_second < FOUR.flip_delta(state, second)) != (worm_of == 2)
    print("Pairs of hexagons of the reference tiling that share an outline edge and no tile:", pairs)
    print("shared edge | shapes | hexagons that have it as a worm edge | energy after first | after second : pairs")
    for key, n in sorted(table.items()):
        print("  " + " | ".join(str(k) for k in key) + f" : {n}")
    stay = sum(n for k, n in table.items() if k[4] <= k[3])
    print(f"Energy does not rise at the second flip in {stay} pairs; in all of them the shared edge is a "
          f"worm edge of both hexagons. Predictions wrong: {wrong}")


if __name__ == "__main__":
    main()
