# M1 design: geometry core (one page)

Package `src/lattice/`, pure Python, no dependency beyond the standard library (tests use numpy).
The old engines were the referee of M1. They were removed from `main` on 25 December 2026 (tag `m0-december-baseline`).

## Data

| Item | Stored as |
| --- | --- |
| Tile | serial number (permanent) -> `tile_base[s]` (five integers, lowest corner), `tile_i[s] < tile_j[s]` (edge families). The triple is the face key. |
| Per tile, by serial | `tile_present` (False = pore), `tile_pinned` (frozen), `tile_arrow` (free slot for models that need one) |
| Vertex | the five integers themselves. `slot_vert` is the list a sampler picks from; a flipped centre keeps its slot. |
| Tables, updated locally | `faces`: face key -> serial. `vert_tiles`: vertex -> serials. `edge_tiles`: (lower endpoint, family) -> one or two serials. |
| Index | `sum(n) + index_offset`; `index_range` = (1, 4) for the four-level model, `None` for no rule |
| Periodic cell | `periods = (u, v)`, two integer vectors. Every vertex is stored as its canonical representative modulo u and v (`PeriodReducer`: triangular basis of the period lattice, two floor divisions). |
| Not stored | positions (computed by `project`), tile shape (thick when the families are neighbours mod 5), neighbours (read from `edge_tiles`) |

## Flip at vertex c

1. `NOT_THREEFOLD` unless exactly three tiles touch c.
2. Read, for each tile, the direction (+1 or -1) of its two edges at c. `OPEN` unless exactly three
   families appear, each with one direction (this is the closed hexagon; outline and pore edges fail).
3. `PINNED` if one of the three tiles is frozen.
4. New centre `c' = c + sum of the three edge steps`. `FORBIDDEN` if its index leaves `index_range`,
   or if the optional hook `rule(state, c, c', tiles)` says no. Refused moves change nothing, at any
   temperature; the caller counts the four outcomes separately (References cross-check, item 4).
5. `DONE`: each tile moves by the step of the family it does not contain. Only the three tiles, their
   twelve corners entries and twelve edge entries are touched. c' takes the vertex slot of c.

Flipping c' is the inverse. "Restores exactly" covers: the face of every serial number, the present,
pinned and arrow lists, periods, offset and rule, the vertex slot order, and the three tables as sets.
It does not cover the order of serials inside a table entry, nor `flip_count`, which counts both moves.
No sampler may depend on the order inside `vert_tiles` or `edge_tiles`; it picks through `slot_vert`.
Serial number, families, pin and arrow travel with the tile.

A plan returned by `flip_plan` is a description only. The state changes through `flip` and
`flip_counted`, which decide at the moment of the move and check everything before the first change.
Public calls take a vertex by any of its periodic images; a point that is not a vertex raises
ValueError.

## Periodic cells

`approximant.py`: grid of Tang and Jaric Eq. 6.3 in the coordinates (s, t) of the plane s u + t v,
solved in exact fractions. One tile per crossing inside the unit square, lowest corner
`ceil(u_c s + v_c t + gamma_c)` (de Bruijn Eqs. 4.3 to 4.5). Shifts must add to zero; a triple crossing
raises `SingularGrid`.

## Files

`json_io.py`: the existing JSON to a state and back (labels, tile list, metadata and all fields the
core does not own are kept exactly; corner decimals are recomputed), and the core's own save format
(integers only, vertex slot order, the rule in force by name, optional random-generator state and
provenance). Loading refuses, never repairs: missing or inconsistent labels, more than one lift,
overlapping tiles, an index offset that cannot be known, an unknown rule. The index offset comes from
the caller or from the file's record of how it was generated, with the vertex sums only as a check.
`immobile = true` and `flippable = false` both pin a tile. Carried-over legacy fields are marked as
snapshots in `lattice_export`.
`checks.py`: full recount of the tables, local edge-to-edge check from integers (opposite sides of every
shared edge, disjoint corner sectors and one ring at every vertex), overlap test in the plane for open patches, censuses
(orientations, index, hexagons, vertex types), reversed single arrows as a counting tool.

## Exit test (from the plan) and where each line is tested

| Plan line | Test |
| --- | --- |
| JSON to core and back, exact integers and metadata, corners within tolerance | `test_legacy_round_trip` |
| Same flips in old and new engine, identical sets of integer faces | `scripts/m1/compare_with_old_engine.py`, 3,000 flips |
| Flip then inverse restores exactly | `test_hand_example_flip_and_inverse`, `test_flip_inverse_and_invariants`, `test_every_flip_and_its_reverse_seam_included` |
| Tile counts by type, area, edge-to-edge contact after any sequence | `test_flip_inverse_and_invariants`, `test_periodic_invariants_and_save_load` |
| At least 1,000 times faster per real flip proposal | `scripts/m1/benchmark.py` |
| Arrows, pins, neighbour tables, random-generator state | `test_pins_pores_and_arrows`, `test_native_save_load_continues_identically`, `checks.check_tables` |
| Cells of 76 to 3,571 tiles, two forced mismatches, seam flip like any other | `test_cells_of_tang_and_jaric`, `test_seam_is_invisible`, `test_every_flip_and_its_reverse_seam_included` |

Added from the References cross-check of M0: index from the label with a stored offset and a counter of
vertices outside the levels; labels changed only by flips; generator tests (eight vertex types, D and Q
counts, tiles in no hexagon, offsets adding to an integer); four separate outcomes of a pick.

## Limits

Fixed number of tiles. Whole missing tiles only, no gaps or overlaps. Cells so small that a tile would
meet its own image are detected by the checks, not supported.
