# Model choice: one-page decision

**Approved by haidar on 10 December 2026 (11:46 UTC), points 1 to 5 as written.**

10 December 2026. Evidence: `results.md`, `research-note.md`, `pilot-protocol.md` in this folder.

## Proposed decision

1. **Benchmark model: the four-level (four-vertex) model of Tang and Jaric** (PRB 41, 4524 (1990),
   Sec. III A and VI D). The vertex index stays within four values. The energy is the number of
   reversed single-arrow pairs, each costing 1 (p. 4539). A flip that would leave the four values is
   refused at every temperature.
2. **Boundaries of the benchmark: their periodic cells**, period vectors of Eq. 6.3 with (P, Q)
   consecutive Fibonacci numbers (Eq. 6.7): 76, 199, 521, 1,364 and 3,571 tiles, each with exactly
   two unavoidable mismatches. The cells of 11 and 29 tiles are the exact-test fixtures.
3. **Move of the benchmark**: a vertex picked uniformly among all vertices, flipped with the
   Metropolis probability if it is a hexagon centre (Sec. VI A, Eq. 6.1); a sweep is N picks.
4. **Second model, kept separate: transported arrows** (the 9 December prototype). It has no
   published benchmark.
5. **Which model carries the obstacle and growth studies is decided after M5**, on evidence.

## Why

- It is the only candidate with published numbers that can be tested, and the test passed: at
  beta = 1 the pilot gives 0.1464 +- 0.0001 on 76 tiles and 0.1536 +- 0.0001 on 199 tiles against
  0.1462 and 0.1542 read off Fig. 17 (p. 4540), inside the tolerance of 0.003 written down before the
  runs.
- The sampler was also tested against exact values where every tiling can be listed: 0.20944 on 11
  tiles and 0.146506 on 29 tiles, both reproduced within the error bar.
- The model of Strandburg and Dressel cannot be rebuilt from their paper (no rule for the arrows
  outside the four index values, no cell construction). The full decorated model has no published
  numbers.

## What the M1 core must support, and whether it does

| Need | State of the M1 core |
| --- | --- |
| Periodic cells from integer period vectors, seam flips like any other | present (`make_approximant`), used by the pilot |
| A rule that refuses a move outright | present (`index_range`, status FORBIDDEN) |
| Outcomes of a pick kept apart (not a hexagon, open, pinned, forbidden) | present; the thermal refusal is the sampler's |
| An arrow state per tile, for the second model | slot present (`tile_arrow`), unused so far |
| Fixed outline, pins, pores | present, used in the separate patch test |
| Comparing tilings up to a shift of the whole cell | NOT in the core. Needed by M4's exact tests. A working version is in `scripts/model_choice/small_cells.py` |

## Limits of this decision

The benchmark rests on one paper of 1990 and on two numbers read off a figure. One temperature and
two sizes were run. The pilot code is not the production energy model or sampler.

## Corrections after the ChatGPT review (10 December 2026, after the approval)

The approved points 1 to 5 above are left as written. The review (weighed by the Master plan thread
against the papers, `fixes-from-pilot-review.md`) rejected nothing and changes no result. These
corrections make the wording exact.

- **Order of events.** The M1 core was built before the pilot ran, on the plan's proposed outcome.
  The approval therefore confirms a working choice after M1 was built, not before its design.
  Nothing had to be rebuilt.
- **Citations for point 2.** Tile counts: Eq. 6.9, N_k = F_(2k+1) + 2 F_(2k), "Systems of 76, 199,
  521, 1364, and 3571 tiles are obtained for k ranging from 4 to 8" (p. 4537). Two unavoidable
  mismatches: Sec. III A with Eq. 3.1 (p. 4531) and p. 4539, "two or more (SS) bonds due to the
  periodic boundary conditions, which can be calculated using Eqs. (3.3) and (6.6)". The printed
  Eq. 6.6 has the opposite sign to Eqs. 6.4 and 6.5.
- **Citations for point 3.** Sweep: p. 4538. Run lengths: pp. 4538-4539.
- **Strandburg and Dressel.** What their paper leaves unspecified (labelling outside the four index
  values, cell construction, how a hexagon is picked): pp. 2469-2472; the four defects and the 250
  attempted flips per tile: p. 2472.
- **Point 4.** "It has no published benchmark" is narrowed to: no published equilibrium numbers that
  it could be tested against. (ChatGPT reports a cooling run with transported decorations in Bodini,
  Fernique and Regnault 2010, Fig. 5; not rechecked.)
- **The tolerance.** 0.003 is a practical agreement tolerance fixed beforehand, not a standard error.
  The published values are read off Fig. 17. The error of about 0.0005 quoted on p. 4540 belongs to
  the extrapolated data of Fig. 18, not to Fig. 17.
- **The 29-tile exact test.** The sampler's value lies about one standard error (1.02) from the exact
  one.
- **Table row "Fixed outline, pins, pores".** The patch test has a fixed outline and 223 pinned
  tiles and no pore. Pore support is shown by the M1 tests, not by the pilot.
- **Table row "Comparing tilings up to a shift".** Precisely: index-labelled tilings up to
  translations that keep the index (shifts whose five components add up to zero).

## Correction after the independent review (10 December 2026, late evening)

Under "Why": the agreement with Fig. 17 is agreement within a tolerance fixed beforehand for values
read off a printed figure. On 199 tiles the gap is about 6 of our own standard errors. The
full-precision test is the exact comparison on the 11- and 29-tile cells. Details: `results.md`.
