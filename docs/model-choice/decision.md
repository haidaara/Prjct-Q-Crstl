# Model choice: one-page decision (for haidar to approve)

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

## Asked of haidar

Approve points 1 to 5, or say what to change. Until then the later milestones treat them as the
working assumption, which is what the plan already proposes.
