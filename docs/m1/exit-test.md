# M1 exit test: result (10 December 2026)

Environment: Linux container, Python 3.13.18, numpy 2.5.5. Branch `claude/project-thread-82reqd`, built on the
M0 baseline dc9a07f. Logs in `docs/m1/logs/`.

| Plan line | Result | Evidence |
| --- | --- | --- |
| JSON to core and back keeps integer labels, tile list and metadata exactly; corners within a stated tolerance | **Pass.** All 4,406 tiles: labels, strips, metadata and every field the core does not own are equal; corners and centres within 2e-6 (the files are rounded to six decimals); neighbour lists equal as sets | `test_legacy_round_trip` |
| The same few thousand flips in the old and the new engine give identical tilings as sets of integer faces | **Pass.** 3,000 flips chosen at random among the clusters the old engine offers; face sets compared after every flip; the two lists of flippable places compared 12 times (2,142 at the start, 1,421 at the end); largest corner difference 1.78e-6 | `compare_with_old_engine.log` |
| A flip followed by its inverse restores the state exactly | **Pass**, including the vertex slot order, on the reference and on every flippable vertex of the 29, 76 and 199 cells | unit tests |
| Tile counts by type, area and edge-to-edge contact hold after any flip sequence | **Pass.** Ten orientation counts, area, outline edges, vertex and edge numbers unchanged after 60,000 picks (reference) and 30,000 (76 cell); angle sum 360 degrees at every closed vertex | unit tests |
| At least 1,000 times faster per real flip proposal than the old engine | **Pass.** Geometry against geometry, measured in one script on one machine: about 6,500 times (old `apply_flip` without energy 135 ms, new flip 21 microseconds; the comparison run, timed call by call under load, gave about 2,100). Second line, not like for like: against the old run with its energy (0.54 to 0.64 s recorded on 9 December) 22,000 to 31,000 times | `benchmark.log`, `compare_with_old_engine.log` |
| Tests cover arrow states, pinned tiles, neighbour tables and the random-generator state | **Pass.** A run saved after 20,000 picks and reloaded continues to the same state and the same generator state as the uninterrupted run | unit tests |
| Periodic cells of 76, 199, 521, 1,364 and 3,571 tiles, each with two unavoidable reversed single arrows; a flip across the seam behaves like one in the middle | **Pass.** Also the 11 and 29 cells. The same 4,000 picks on six copies with the seam moved elsewhere give the same tiling each time | unit tests |

28 unit tests at first, 33 after the requirements from the M0 review, 40 after the review of M1, 46 after the independent review, all
passing (`unit_tests.log`).

**Status of "pass" (revised after ChatGPT's review of M1).** At the first record (e7788f2) four of the
seven lines were met in substance but their tests had gaps: the round trip (index offset guessed,
`flippable` ignored, stale fields unmarked), the inverse (what "exactly" covers was not stated), the
invariants (an overlap could pass the checks) and the seam (public calls needed a reduced vertex).
These gaps are closed in the commit that adds this paragraph; the table of fixes is at the end.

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

## Fixes from ChatGPT's review of M1 (`/mnt/project-files/m1/fixes-from-m1-review.md`)

| # | Fix asked | Answer |
| --- | --- | --- |
| A1 | Index offset not guessed from the vertices present | Done. `json_io.legacy_index_offset`: argument first, then the file's record (`cut_and_project` with offsets adding to S gives 5 + S; `lattice_index_offset` written by `to_legacy`). Sums are only a check; with no record and fewer or more than four values the file is refused. `test_index_offset_is_not_guessed`: tiles 1, 0, 5 alone and a cut-out of 400 tiles keep the indices they have in the full file. |
| A2 | `flippable = false` is a pin | Done. `immobile = true` or `flippable = false` pins; `metadata["legacy_pinned_by"]` records the field. `test_flippable_false_is_a_pin`. |
| A3 | Carried-over fields are snapshots; no new `immobile` field | Done. `to_legacy` writes `lattice_export` with `derived_fields_stale`, the flip count and the list of snapshot fields; the raw fixture keeps exactly its field names. `test_raw_file_round_trip_adds_no_field_and_marks_snapshots`. |
| B | What "exactly" covers after flip plus inverse | Option (b): stated in `design.md`, in `state.py` and in the docstring of `test_flip_inverse_and_invariants`, which now also asserts the tables as sets and `flip_count` + 2. The order inside table entries is declared meaningless. |
| C1, C2, C3 | Opposite-side check, one ring per closed vertex, run at import | Done. `checks.side_of_edge`, `checks.check_fan`, both inside `check_edge_to_edge`; `checks.validate_import` is called by `from_legacy` and `from_native`. `test_overlapping_tiles_are_refused`. |
| C4 | Rule tested on hand-written stars | Done. `test_four_level_rule_on_stars_written_by_hand` (long 3 to 2 and back, short 1 to 4, short 2 to 5 forbidden, three-tile fan open). Argument added to the research note, 3.6. |
| D1, D2 | Public calls reduce their vertex; no bare KeyError | Done. `flip_plan`, `can_flip`, `flip`, `flip_counted`, `edges_at`, `canonical` take any periodic image; a non-vertex raises ValueError "not a vertex". `index` needs no reduction (period sums are zero). `test_public_calls_accept_any_periodic_image` passes c + u, c + v, c - u - v unreduced. |
| D3 | Refuse periods with non-zero sums when four levels are promised | Done, in the `four_level` setter. Same test. |
| E | Speed headline geometry against geometry | Done. `scripts/m1/benchmark.py` measures both sides and says what each includes. |
| F1 | Soften "all seven pass" | Done above and in `M1-result-summary.md`. |
| F2 | Author lists | Corrected in the research note, round 4. |
| F3 | Census docstring | Done, `checks.vertex_type_census`. |
| G1 | Stale plan cannot be carried out | Done now. `apply_plan` is private (`_apply_plan`); `flip` and `flip_counted` decide and act in one call. `test_no_public_way_to_carry_out_a_stale_plan`. |
| G2 | No half-changed tables | Done now. All new faces and the new centre are checked before the first change. Same test, with a planted collision. |
| G3 | Checkpoint stores the rule | Done now. `"rule": {"name": "index_range", "range": [1, 4]}` or `{"name": "none"}`; an unknown name is refused on load; a state with an unnamed hook refuses to be saved. `test_saved_state_carries_its_conventions`. |

The 500-flip comparison with the old engine was rerun after these changes: identical
(`compare_with_old_engine_after_review.log`). The 3,000-flip run was not repeated.

## Fixes from the independent review of M1 (`/mnt/project-files/independent-review/m1/review.md`)

| # | Finding | Answer |
| --- | --- | --- |
| F1 | Two tiles overlapping at a shared corner without a shared edge were accepted (angle sum below 360 degrees was the only test at an open vertex) | Fixed. `checks.corner_sector` and `checks.vertex_sectors`: at every vertex the tile corners must cover pairwise different 36-degree slots; a closed vertex has all ten. This replaces the angle-sum test. `test_tiles_overlapping_at_a_corner_are_refused` (the reviewer's minimal pair) and `test_every_pair_of_tiles_at_one_corner` (all 780 pairs at one corner, against a separate wedge test in floats). The reviewer's own script now reports 0 accepted overlaps, was 180 (`overlap_minimal_after_fix.log`). |
| F2 | The integer checks are local; sheets with no common vertex can overlap | Docstring of `check_edge_to_edge` says "locally". New `checks.check_plane_overlap` for tilings with an open rim: projected tiles whose centres are closer than two edges and that share no vertex are compared by the separating-axis test. It runs in `validate_import` and `full_check` (0.05 s on the reference). Periodic cells are not covered by it. `test_plane_overlap_between_tiles_without_a_common_vertex`. |
| F3 | Legacy files do not keep the vertex slot order or the arrows | Stated in the `to_legacy` docstring: a legacy file is not a checkpoint; use the native format to save a run. `test_legacy_file_is_not_a_checkpoint`. |
| F4 | `copy()` shared nested metadata | Fixed with a deep copy. `test_copy_does_not_share_metadata`. |
| extra | Found by the Master plan thread while rechecking: a periodic file holding two full copies of a tiling, one shifted, passed every local test | Fixed. A periodic cell must hold exactly \|u_i v_j - u_j v_i\| tiles of each orientation, pores counted. `test_doubled_periodic_cell_is_refused` (11, 29 and 76 cells). |

The comparison with the old engine was rerun on 250 flips after the F1 change: identical.

## The old engine is no longer on main (25 December 2026)

The old engine was the referee of two lines above. It was removed from `main`; no result of this record changes.

- `scripts/m1/compare_with_old_engine.py` is kept as the record of the comparison and runs on commit 181eaa0, the last
  one with both engines.
- `scripts/m1/benchmark.py` measures the new core and compares it with the recorded 135.1 ms of the old engine
  (`logs/benchmark.log`), so its ratio is no longer taken on one machine.

## Every line that differs from its first form (25 December 2026)

Asked for by the audit of past checks of 25 December 2026; found by going through the history of `scripts/m1` and `tests/m1`. **Looser** means that a result could pass now that would have failed before.

| Line | First form | Present form | Looser? | Why |
| --- | --- | --- | --- | --- |
| Same flips in the old and the new engine | 3,000 flips, compared after every flip | the 3,000 stand as the result; repeated on 500 flips after the review of M1 and on 250 after the independent review; since 25 December runnable on commit 181eaa0 only | **yes, for the repeats**: the code after the fixes was compared on fewer flips | 250 flips take the old engine 78 s. The move is covered since by the listings of M3 and M4 (every flip of all 20 and 13,888 states) |
| 1,000 times faster | against the old run with its energy | geometry against geometry (6,500 times) | no, stricter | Review of M1: the first comparison was not like for like |
| Same line, since 25 December | both sides measured in one script | new core against the recorded 135.1 ms | not in the limit, but the ratio now mixes two machines | Old engine removed |
| Round trip, exact inverse, invariants, seam | met "in substance", with four gaps in the tests | gaps closed | no, stricter | Review of M1 (table above) |
| No overlap | angle sum at closed vertices | ten different 36-degree slots, and a plane test for open rims | no, stricter | Independent review F1, F2 |
| Unit test of a move at a place that is no vertex | `KeyError` | `ValueError` "not a vertex" | no | Same refusal, clearer message |
| Unit test of the projection | compared with the matrix of the old engine | compared with the closed form, five directions 72 degrees apart | no | Old engine removed; the same matrix is asked for |
