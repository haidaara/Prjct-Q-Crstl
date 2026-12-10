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

28 unit tests, all passing (`unit_tests.log`).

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
