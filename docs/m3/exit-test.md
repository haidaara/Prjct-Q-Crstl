# M3 exit test (10 December 2026)

Run: `python scripts/m3/exit_test.py` (about 3 minutes) and `python scripts/m3/exit_test.py --listing` (9 minutes).
Logs: `logs/exit_test_with_old_energy.log` (20 of 20 lines pass; see the amendment at the end), `logs/exit_test_listing.log` (5 of 5), `logs/unit_tests.log`
(34 tests), `logs/second_flip_table.log`. Convention with every count: shared edges only; open edges (rim, pore)
cost nothing.

| Plan line | Result | Where |
|---|---|---|
| Perfect tiling with a fixed outline has energy 0 | **Met.** 0 bad edges on 8,637 shared edges (350 open). A count cannot go below 0. | log 1-2 |
| Every possible single flip from it raises the energy, exhaustively | **Met.** 2,258 flips: 2,205 cost 2, 53 (one worm edge on the rim) cost 1. With the file's pins: 2,142, all cost 2. | log 1-2 |
| Energy equals the weighted violation count of M2 on 10,000 random states | **Met.** 11,680 states: 9,700 on periodic cells of 11 to 521 tiles, 180 with rim and pores, 1,800 with stored arrows and weights (1, 2.5, 0.75). No disagreement. | log 3-4 |
| Arrow-free count against arrows drawn on every tile, edge by edge, on disordered states, across the seam, at open edges | **Met.** Four routes (this module, M2 census, M1 arrow-free count, arrows drawn as vectors from the papers' words) give the same list of bad edges on 9,880 states; 2.2 million shared edges compared on the cells. | log 3-4 |
| Local change equals the difference of two full recounts for every flip of a test run | **Met.** 21,277 flips on five cells, 596 next to a rim and a pore, 5,792 with transported arrows and three weights, 5,000 tile turns. 0 wrong. | log 5 |
| The note names the variant of the 1990 papers with page references | **Met.** research-note.md Sections 1-2: Tang-Jaric Eq. 2.1 (p. 4526), four-vertex model Sec. III A (p. 4530), eps_SS = 1 in Sec. VI D; Strandburg-Dressel as read in note 01. | note |
| On each periodic cell the lowest energy is 2, and the generated cell starts there | **Met with its scope stated.** All seven cells (11 to 3,571 tiles) start at 2; 30 random grid shifts of the 76-tile cell start at 2. At least 2: proven (plan). Exactly 2 as the minimum over all states: shown by full listing on the 11- and 29-tile cells (20 and 13,888 states). | log 7-8, listing |
| Energy on a periodic cell is even and never below 2; a flip steps by -2, 0 or +2 and changes one direction | **Met, and the second part is now proven** (research-note.md Section 4, the two-edge rule). 110,201 flips on the seven cells: totals even and at least 2, steps only -2, 0, +2, family parities (0,0,1,0,1) at the end, running total equal to a recount. 116,656 flips between all states of the 29-tile cell: no disagreement. | log 7-8, listing |
| A forbidden move is rejected, the state never adjusted; no number for a state outside the four levels | **Met.** `OutsideModel` for a state with one vertex outside 1..4; 168 forbidden flips all cost +infinity; transported arrows with infinite double and mixed weights refuse every first flip. | log 9 |
| The legacy energy is callable through the same interface | **Met.** 705.187278569 on the reference (M0 record 705.18727857). It falls in 9 of 12 random single flips where the new energy rises in all 12. | log 10 |
| Open edges cost nothing by default | **Met.** Pores of 15 to 558 tiles cut from the reference: energy 0; a flip costs the number of its two worm edges that are shared (1 beside a wall, once 0). | log 11 |

## Worked example by hand (the star of five thick tiles)

Five thick rhombi round a vertex of index 1 (unit test `test_star_of_five_thick_tiles_by_hand`). The centre has
index 1, the five near vertices index 2, the five tips index 3. Every tile has corners 1, 2, 2, 3, so bit 0:
the double arrows meet at the centre. The five shared edges are centre-to-near edges: double arrows, all pointing
to the centre, all matched. The ten outer edges join index 2 to index 3: single arrows, each with one tile
only, so they are open and count nothing. Energy 0, 5 shared edges, 10 open edges, all ten "rim, single".
Now turn the arrows of one tile by hand (stored arrows): its two edges at the centre become single arrows facing
the neighbours' double arrows, two mixed edges, cost 2 with unit weights and infinite in the benchmark.

## Findings beyond the plan's lines

1. The two-edge rule (proof in the research note): a four-level flip turns over exactly the two outline edges
   through which the ribbon of its two like tiles passes.
2. It explains the 9 December puzzle of the 1,172 against 730 long-short pairs (`logs/second_flip_table.log`).
3. With open edges, energy 0 is not unique: at least 2 states for the free-rim reference, at least 4 with a 245-tile pore, reached
   through energy 1 (log 1-2). By the M2 window test the rim-to-rim state is a piece of a grid tiling; the two
   states that use the free flip on the pore wall are not (`logs/zero_energy_states.log`).
4. A pore wall and the rim let a single mismatch be born for 1 and absorb it again.

## Not done

- No sampler: thermal acceptance is M4.
- No preset for Strandburg and Dressel's model (not reproducible from the paper).
- No surface term for open edges (no source), no vertex-atlas energy (M8b).

## Amendment of 25 December 2026: the old energy removed

The February engine, its energy and the adapter `LegacyEnergy` were removed from `main`. The line "The legacy energy is
callable through the same interface" was met on 10 December and stays as recorded; its log is now
`logs/exit_test_with_old_energy.log` (20 of 20 lines). The exit test no longer runs that part, and `logs/exit_test.log`
is the run without it: 19 of 19 lines, every other line equal digit for digit apart from running times. To repeat the
old line, use commit 181eaa0.

## Every line that differs from its first form (25 December 2026)

Asked for by the audit of past checks of 25 December 2026; found by going through the history of `scripts/m3` and `tests/m3`. **Looser** means that a result could pass now that would have failed before.

| Line | First form | Present form | Looser? | Why |
|---|---|---|---|---|
| 10, the old energy through the same interface | reproduces 705.18727857 to 1e-6 | not run; one unit test removed with it | **yes**, one line fewer (19, was 20) | Old engine removed (amendment above). First log kept: `logs/exit_test_with_old_energy.log` |
| 11, zero-energy states | the number of tiles moved | also the flips that lead there, for the window test | no | Addition of 10 December (4abaa19); no limit changed |

No other limit, count or seed of this exit test has changed since its first commit (dce58cd).
