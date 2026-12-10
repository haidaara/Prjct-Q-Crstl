# M1 exit test: result (10 December 2026)

Environment: Linux container, Python 3.13.18, numpy 2.5.5. Branch `claude/project-thread-82reqd`, built on the
M0 baseline dc9a07f. Logs in `docs/m1/logs/`.

| Plan line | Result | Evidence |
| --- | --- | --- |
| JSON to core and back keeps integer labels, tile list and metadata exactly; corners within a stated tolerance | **Pass.** All 4,406 tiles: labels, strips, metadata and every field the core does not own are equal; corners and centres within 2e-6 (the files are rounded to six decimals); neighbour lists equal as sets | `test_legacy_round_trip` |
| The same few thousand flips in the old and the new engine give identical tilings as sets of integer faces | **Pass.** 3,000 flips chosen at random among the clusters the old engine offers; face sets compared after every flip; the two lists of flippable places compared 12 times (2,142 at the start, 1,421 at the end); largest corner difference 1.78e-6 | `compare_with_old_engine.log` |
| A flip followed by its inverse restores the state exactly | **Pass**, including the vertex slot order, on the reference and on every flippable vertex of the 29, 76 and 199 cells | unit tests |
| Tile counts by type, area and edge-to-edge contact hold after any flip sequence | **Pass.** Ten orientation counts, area, outline edges, vertex and edge numbers unchanged after 60,000 picks (reference) and 30,000 (76 cell); angle sum 360 degrees at every closed vertex | unit tests |
| At least 1,000 times faster per real flip proposal than the old engine | **Pass.** 21 to 26 microseconds per flip carried out, against 0.54 to 0.64 s recorded for the old engine with its energy: 20,000 to 30,000 times. Geometry alone, old engine measured here: 158 ms per flip | `benchmark.log`, `compare_with_old_engine.log` |
| Tests cover arrow states, pinned tiles, neighbour tables and the random-generator state | **Pass.** A run saved after 20,000 picks and reloaded continues to the same state and the same generator state as the uninterrupted run | unit tests |
| Periodic cells of 76, 199, 521, 1,364 and 3,571 tiles, each with two unavoidable reversed single arrows; a flip across the seam behaves like one in the middle | **Pass.** Also the 11 and 29 cells. The same 4,000 picks on six copies with the seam moved elsewhere give the same tiling each time | unit tests |

28 unit tests at first, 33 after the additions below, all passing (`unit_tests.log`).

## What the tests found beyond the plan's list

1. The rule "refuse a short hexagon whose centre has index 2 or 3, and nothing else" was an inference
   on 9 December. It now holds without exception on scrambled states (80,000 picks, every three-fold
   vertex classified).
2. The old engine leaves the four index levels: 87 vertices had index 0 or 5 after the 3,000 random
   flips. The new core refuses those moves when the rule is on, and counts them when it is off.
3. The reference labels need index = sum + 6. No shift by (1,1,1,1,1) can supply that, so the offset
   is stored as an integer of its own.
4. The 11- and 29-tile cells are sound tori (no tile meets its own image).
5. With the default shifts, one tile belongs to no hexagon in the cells of 29, 76, 199 and 521 tiles.
   Other shifts give 0, 1 or 2 such tiles; the two mismatches stay (References cross-check, brain-map/11).

## Not done in this milestone

- Stage L1 of the live lab (the tiling drawn live from this core, click to flip). It has its own
  research step in the plan and is a separate piece of work. The plain-language lesson is `lesson.md`.
- The pilot of the model choice step (energy at beta = 1 on the 76 and 199 cells). The cells and the
  flip are ready for it.
- The comparison was run on Linux only, not on the owner's Windows computer.

## Cross-check by the References thread (10 December)

All ten reference statements confirmed (`/mnt/project-files/brain-map/11-m1-crosscheck.md`), with the
cells rebuilt by an independent script and 1,063 random shift sets. Corrections folded into the
research note: finding 5 above, the nine orientations of the 11 cell, and three citations.

## Requirements from ChatGPT's review of M0 (`/mnt/project-files/m1/requirements-from-m0-review.md`)

| # | Requirement | Answer |
| --- | --- | --- |
| 1 | Integer labels are the state; positions computed | Met. `state.py` stores no position; `project`, `tile_polygon` compute them. |
| 2 | (1,1,1,1,1) fixed once at load; labels change only by flip steps | Met. `from_legacy` sets `index_offset` once; `apply_plan` is the only code that changes a label. |
| 3 | Flip and exact inverse; refused moves change nothing | Met. `test_hand_example_flip_and_inverse`, `test_flip_inverse_and_invariants`, `test_refused_moves_change_nothing`. |
| 4 | Geometric and model refusals are separate statuses | Met. `FlipStatus`; `test_refused_moves_change_nothing`, `test_four_level_rule_and_hook`. |
| 5 | Present or pore, pinned or free: separate flags | Met. `tile_present`, `tile_pinned`; `test_pins_pores_and_arrows`. |
| 6 | Old engine compared by sets of integer faces | Met. `scripts/m1/compare_with_old_engine.py`, 3,000 flips. |
| 7 | Periodic cells and seam convention | Met. `approximant.py`, `PeriodReducer`; `test_cells_of_tang_and_jaric`, `test_seam_is_invisible`. |
| 8 | A tile shifted by (1,1,1,1,1) must be refused | Was not met, now met. `checks.check_single_lift`, called by `from_legacy` and `from_native`: two stored vertices that differ by a multiple of (1,1,1,1,1) are refused (fixed outline); open edges are refused (periodic cell). `test_corrupted_lift_is_refused`. |
| 9 | Index 0 or 5: accepted and counted with the rule off, refused with it on | Was partly met, now met. `from_legacy(four_level=False)` accepts, `checks.outside_four_levels` counts, `four_level=True` raises. The offset is now the one that puts most vertices on 1..4, so a scrambled file keeps offset 6. `test_files_with_index_outside_four_levels`. Note: with the rule off a random walk also reaches index -1 and 6. |
| 10 | Missing or inconsistent labels: refuse, do not repair | Met, same position. `legacy_face` refuses missing, non-integer or strip-inconsistent labels; nothing in `src/lattice` reads a position. The separate "rebuild labels by walking across shared edges" step is not built in M1. The old `penrose_lift.py` does such a walk inside the old engine and is left as it is. |
| 11 | Shared, rim and pore edges told apart from the tables | Was not met, now met. `checks.edge_kinds`: a one-tile edge is a pore edge when an absent tile's stored face has it, otherwise rim. Flips cannot move a pore outline. `test_edge_kinds_and_flips_beside_a_pore`. |
| 12 | Full rebuild after flips beside a pore and across both seams | Now met explicitly. Beside a pore: `check_tables` after each such flip in `test_edge_kinds_and_flips_beside_a_pore`. Seams: `full_check` after every flip in `test_every_flip_and_its_reverse_seam_included`, which now also asserts that a centre wrapped round each of the two period directions. |
| 13 | Saved states carry version, commit, conventions, input hashes, seeds | Was partly met, now met. Format and version, periods, index offset and index rule were stored; `json_io.provenance` adds commit, SHA-256 of inputs, seeds and model name. `test_saved_state_carries_its_conventions`. The model name is free text until M3 defines models. |
| 14 | Number of places that can flip before and after a move | Met. `flip_counted` returns the change, counted on the seven vertices that can change; `count_flippable` recounts. `test_flippable_count_before_and_after`. |

33 unit tests pass after these additions.
