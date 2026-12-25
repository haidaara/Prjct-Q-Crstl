# M3 design: the energy interface (10 December 2026)

Code: `src/energy/matching_rules.py` (new), `src/energy/legacy_adapter.py` (new, thin; removed on 25 December 2026 with the old energy). Nothing in `src/lattice`
or `src/measures` was changed. Reasons and sources: `research-note.md`.

## What an energy is, for the rest of the project

Any object with
- `total(state)`: the energy by a full recount (raises `OutsideModel` when the state is not a state of the model);
- `flip_delta(state, c)`: the change the flip at vertex c would make, without changing the state
  (`None` if there is no hexagon at c, `+inf` if the move would leave the model);
- `name` and `convention`: two sentences that go into every log.

`MatchingRuleEnergy` has these (until 25 December 2026 `LegacyEnergy` too). M4's sampler needs nothing else.

## MatchingRuleEnergy

```
MatchingRuleEnergy(e_single=1, e_double=inf, e_mixed=inf, source="index")
MatchingRuleEnergy.four_level()       the benchmark (Tang and Jaric, four-vertex model)
MatchingRuleEnergy.transported(...)   arrows stored with the tiles, unit weights by default
```

| call | gives |
|---|---|
| `check_state(state)` | raises `OutsideModel` unless every tile has a decoration |
| `census(state)` | bad shared edges by kind, counts, single count per edge family, numbers of shared and open edges, the convention sentence |
| `total(state)` | weighted count (Eq. 2.2) |
| `flip_cost(state, c)` | `FlipCost(status, delta, counts, created, healed, changed, new_centre)`: for the lab's decision panel, also for pinned and forbidden flips |
| `flip_delta(state, c)` | `flip_cost(...).delta` |
| `turn_delta(state, serial)` | change when one tile's arrows are turned (stored arrows only) |

Free functions for the four-level model: `worm_family(state, plan)`, `toggled_edges(state, plan)` (the two edges
of the two-edge rule), `four_level_delta(energy, state, plan)` (the fast change, 7 microseconds against 61),
`open_edge_census(state)`.

## Choices

1. **No state is changed.** `flip_cost` builds the three tiles after the flip on paper (new lowest corner, new
   corners, new bit) and compares pairs on the twelve edges. The pilot applied the flip and undid it, which
   needed a private call of the core.
2. **A tile is a small tuple** `Tile(corners, i, j, bit)`, so that tiles that do not exist yet are handled by
   the same arrow code as real ones.
3. **Weights may be infinite.** A count with infinite weight that is zero contributes nothing; one that is
   positive makes the energy infinite. A flip that creates such a pair has `delta = +inf`.
4. **`flip_cost` does not re-check the whole state** (that would cost a full pass per move). The caller checks
   once with `check_state` or `total`; from then on allowed flips keep the state inside the model.
5. **Open edges** are skipped in every count. `census` reports how many there are.
6. **Energies are integers** in the benchmark (weight 1 is the integer 1), so tests compare with `==`.

## For the lab (L3) and for M4

- Lab: `flip_cost` returns the edges that would turn bad (`created`) and the ones that would heal (`healed`),
  each as (low endpoint, family), the key of `state.edge_tiles`. Draw single arrows to the obtuse end.
- M4: on periodic cells the three classes of a rejection-free sampler are the values of `four_level_delta`
  (-2, 0, +2); the class of a hexagon can change only when one of its two worm edges or its own tiles change.
  The states with open edges add the values -1 and +1.
- M6/M7: "healed" means energy 0, not equality with the reference (research note, Section 5).
