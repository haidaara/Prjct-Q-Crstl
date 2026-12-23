# Model choice pilot: results (10 December 2026)

Protocol and tolerance: `pilot-protocol.md` (commit c70d5cd, made before the runs).
Code: `scripts/model_choice/` on the M1 core. Logs: `logs/`. Figure: `pilot_vs_fig17.png`.

## Result

The four-level model of Tang and Jaric, run with their move on their cells at beta = 1, reproduces
both published numbers.

| Cell | Published (read off Fig. 17, about +-0.001) | This pilot | Difference | Tolerance fixed beforehand | Verdict |
| --- | --- | --- | --- | --- | --- |
| 76 tiles | 0.1462 | 0.14645 +- 0.00013 | +0.0002 | 0.003 | agrees |
| 199 tiles | 0.1542 | 0.15361 +- 0.00010 | -0.0006 | 0.003 | agrees |

Each value is the mean of 8 independent runs of 65,536 sweeps after 2,000 discarded sweeps. The error
is from the blocking method; every run reached a plateau. The scatter of the eight run means gives
0.00017 (76) and 0.00007 (199), the same size.

![Pilot against Fig. 17](pilot_vs_fig17.png)

## The checks behind it

| Check | Outcome |
| --- | --- |
| Cells: tiles, vertices = tiles, edges = 2 x tiles, four index values, 47 thick + 29 thin (76) | pass, cells of 11, 29, 76, 199 |
| Two unavoidable mismatches in the generated cell | 2 in each cell; never fewer in any run (lowest energy seen: 2 on 76 tiles) |
| Every allowed flip and its reverse, seam included, on scrambled 76 and 199 cells | state restored exactly |
| Energy change of a flip against a full recount | equal for every flip tested; running energy = recount at the end of all 22 production runs |
| Refused flip | exactly the short hexagons with centre index 2 or 3; they would create index 0 or 5 |
| Exact test, 11-tile cell (20 tilings listed) | exact 0.20944, sampler 0.20939 +- 0.00015 |
| Exact test, 29-tile cell (13,888 tilings listed) | exact 0.146506, sampler 0.14671 +- 0.00020 (1.0 standard error) |
| Same listing made independently by the Master plan thread | same counts and same exact values |
| Low start against scrambled start | 76: 0.14639 and 0.14650; 199: 0.15359 and 0.15362; within 0.5 standard errors |
| First half against second half of each run | no drift (table in `logs/pilot_cells.json`) |
| Other grid shifts, 76 tiles | 0.14655 +- 0.00027, same value |
| Replay after merging the later M1 fixes | seed 1 of both cells reproduces the stored series exactly |

Tests: `python -m pytest tests/model_choice -q`, 13 pass.

## Other numbers from the same runs

| Quantity | 76 tiles | 199 tiles | Published |
| --- | --- | --- | --- |
| Specific heat per tile, beta^2 var(E)/N | 0.155 | 0.163 | 0.166 for the infinite system, from the derivative of Eq. 6.11 (my arithmetic) |
| Picks that are not a hexagon centre | 58.1% | 58.5% | |
| Picks accepted | 18.9% | 19.4% | |
| Picks refused by temperature | 22.3% | 21.4% | |
| Picks refused by the index rule | 0.66% | 0.73% | |
| Correlation time of the energy | about 2 sweeps | about 3 sweeps | |
| Speed | about 20 microseconds per pick in pure Python | | |

The equilibration of 2,000 sweeps that Tang and Jaric used is far longer than needed at beta = 1:
the energy forgets its past in 2 to 3 sweeps, and for the scrambled starts the mean over the first
100 sweeps is already within 0.035 of the equilibrium value on 76 tiles and 0.015 on 199 tiles.

## Separate test: the fixed-outline patch (no published number)

The 4,406-tile reference, outline fixed, rim tiles pinned as in the file, edges on the outline
without energy, beta = 1: 0.1469 +- 0.0004 per tile (4 runs of 2,048 sweeps after 500 discarded; the
error is the scatter of the four runs, which is larger than the blocking estimate). The two starts
differ by 1.8 standard errors (0.1472 from perfect, 0.1466 from scrambled), so these short runs are
enough for a first number and not for a third decimal. The value lies below the periodic cells of
comparable size (0.160 for an infinite cell). A fixed outline holds the tiling in place and its rim
carries no energy; both lower the count. This is a different ensemble from the paper's and is not a
test of it.

## What the pilot does not show

- One temperature, two sizes. The low-temperature region, where the two 1990 papers disagree, is M5.
- The published values are read off a figure. The agreement is within 0.0006, below the reading
  uncertainty of 0.001, so the pilot cannot say more than "agrees".
- Flip connectivity is shown only inside one flip-connected group on the 11- and 29-tile cells.
- The pilot code is throwaway. The energy model is M3 and the sampler is M4.

## Corrections after the ChatGPT review (10 December 2026)

Weighed by the Master plan thread (`fixes-from-pilot-review.md`). No number above changes and no run
was repeated.

- **Tolerance and targets.** 0.003 is a practical agreement tolerance fixed beforehand, not a standard
  error. The targets are read off Fig. 17. The 0.0005 on p. 4540 is the error of the extrapolated data
  of Fig. 18. Eqs. 6.11 and 6.12 give 0.159990 and 0.160000 at beta = 1, both for infinite size at
  zero strain. Fig. 17's legend lists N = 76, 304, 684 on one line and 199, 796 on the other.
- **Specific heat.** The published side has two values at beta = 1: 0.1659 from the derivative of
  Eq. 6.11 and 0.1630 from Eq. 6.12 (the two fits meet there with different slopes). Pilot: 0.1554
  (76 tiles) and 0.1634 (199 tiles), from beta^2 var(E)/N with E the total energy of the cell.
- **What the "agrees" flag covers.** In `run_pilot.py` the flag tests the tolerance and the size of
  our error only. The two other checks of the protocol were verified separately on the stored runs
  and pass: every run has a plateau, and the low and scrambled starts differ by 0.42 (76) and 0.17
  (199) combined standard errors, against a limit of three.
- **What "reached a plateau" means here.** The rule in `pilot.blocking` tests one direction: no later
  blocking level with at least 16 blocks rises above the chosen level beyond the two uncertainties,
  and at least one later level exists. It is weaker than a plateau held over several levels both
  ways. The scatter of the eight run means (0.000168 and 0.000070) supports the error bars
  independently.
- **Equilibration remark.** "Far longer than needed" holds for the mean energy only. No phason
  quantity was measured, and the slowest phason fluctuation relaxes in a number of sweeps that grows
  with the number of tiles (Henley, as read by the References thread).
- **States in the exact tests.** The 20 and 13,888 are index-labelled tilings up to translations that
  keep the index (zero-sum shifts). The same tiles one index level up or down are a different state:
  on the 11-tile cell the energies 4 and 6 swap under that relabelling
  (`review-checks/three_level_shift.log`).
- **Fixed-outline patch.** It has 223 pinned tiles and no pore. The explanation given for its lower
  value (outline held, rim without energy) is a hypothesis that was not tested; pinning changes the
  ensemble, and the direction of the effect needs a matched comparison with rim and interior counted
  apart.

## Change after the independent review (10 December 2026, evening)

The final M1 core (d68d8c8) made `apply_plan` private, and the pilot called it in six places, so 8 of
the 13 pilot tests failed on that core although the merge showed no conflict (found by the
independent review, `independent-review/pilot/review.md` in the project files). The pilot now flips
and undoes through the public `state.flip`. The final M1 branch is merged in. All 13 pilot tests and
the 40 M1 tests pass. A replay of seeds 1 and 2 on the 76- and 199-tile cells (2,000 sweeps discarded,
8,192 measured) reproduces the stored production series sweep by sweep
(`logs/recheck_final_m1.json`). No number on this page moved. The same review reproduced both beta = 1
targets with a heat-bath sampler of its own and confirmed the small-cell lists against a listing made
without flips.

Later the same evening the M1 branch moved to ef0800f (stricter load checks, flips unchanged). It is
merged in as well: 59 tests pass (13 pilot, 46 M1), the replay is again identical, and the reference
patch still loads.

## Corrections after the independent review's summary (10 December 2026, late evening)

Source: `independent-review/pilot/review.md`, item 3, with `patch_rim_profile.py` and its log, in the
project files; accepted by the Master plan thread. No number changes.

- **What the agreement with Fig. 17 means.** On 199 tiles 0.15361 +- 0.00010 against 0.1542 is a gap
  of about 6 of our standard errors. It passes because the tolerance of 0.003 was fixed beforehand
  for a value read off a printed figure, not because the two agree to statistical precision. The
  full-precision test of the sampler is the exact small-cell comparison (0.209442 on 11 tiles and
  0.146506 on 29 tiles).
- **The fixed-outline patch at 0.1469: the explanation now has evidence.** The review measured the
  energy against distance from the outline. The whole deficit sits in a layer about 3 edge lengths
  wide along the outline: 0.083 mismatches per single-arrow edge next to it, 0.155 to 0.161 more than
  about 5 edge lengths away, near the published bulk value 0.160. Two causes share it: the 223 pinned
  rim tiles account for about 0.005 of the 0.013 deficit (with the pins off the patch gives 0.1515),
  and the free open rim for the rest. This replaces "hypothesis, not tested" above. A patch value is
  not to be compared with bulk numbers.
