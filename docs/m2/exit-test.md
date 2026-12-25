# M2 exit test (10 December 2026)

Record: `docs/m2/logs/exit_test.log` (`scripts/m2/exit_test.py`), `unit_tests.log` (43 tests at this
first record, 47 since the fixes of the same day: corrected 25 December, see Section 7),
`infinite_temperature_width.log`, `spectrum_methods.log`, `derive_c_cluster.log`.

The plan's exit test, line by line.

## 1. "The perfect tiling gives zero violations, four index values, zero strain within finite-size error, and the perpendicular-space width predicted by the reading"

Reference tiling, 4,406 tiles, fixed outline:

| Measure | Value | Expected |
| --- | --- | --- |
| Violations (single, double, mixed) | 0, 0, 0 on 8,637 shared edges | 0 |
| Index values | 4 (shares 0.142, 0.362, 0.363, 0.134) | 4; window areas give 0.138, 0.362, 0.362, 0.138 |
| Strain, plane fit | norm 0.00013 | 0; a patch of 60 edges with h bounded by 1.6 cannot show less than about 1e-4 |
| Strain, tile average | norm 0.010 | 0 up to the rim (77 rim tiles of 4,406) |
| Width W2 | 0.8322 | 0.8354 for uniformly filled windows |
| Vertices outside the window | 0 (stored shifts), 0 (mean), 0 (minimax); excess -0.009 | 0; 629 without the shifts |
| Foreign stars | 0 of 4,232 closed vertices; eight rings | 0; eight |
| Peak heights | 0.148, 0.216, 0.578, 0.815 | window transform 0.146, 0.214, 0.577, 0.814 |
| Peak width | 0.091 by 0.091 | patch size: 0.093 |
| C clusters | 938 for 995 J vertices, ratio 0.902 | at most 1; the rim cuts 57 |

## 2. "On a periodic cell the reference values are those of the ideal cell, which has two unavoidable mismatches"

Cells as generated (one lowest state each):

| Tiles | Violations | W2 | W2 of the strained windows | Outside (stored / minimax / mean) | Excess | Foreign stars | C ratio |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 11 | 2 | 0.7422 | 0.8499 | 0 / 0 / 0 | -0.221 | 3 | 0 (was 0.38, see Corrections 4) |
| 29 | 2 | 0.8179 | 0.8376 | 0 / 0 / 1 | -0.038 | 4 | 0.58 |
| 76 | 2 | 0.8226 | 0.8357 | 0 / 0 / 1 | -0.018 | 4 | 0.78 |
| 199 | 2 | 0.8334 | 0.8355 | 0 / 0 / 4 | -0.011 | 4 | 0.92 |
| 521 | 2 | 0.8333 | 0.8354 | 0 / 0 / 1 | -0.0015 | 4 | 0.97 |
| 1,364 | 2 | 0.8348 | 0.8354 | 0 / 0 / 5 | -0.0033 | 4 | 0.994 |
| 3,571 | 2 | 0.8354 | 0.8354 | 0 / 0 / 14 | -0.0011 | 4 | 0.996 |

The lowest states are a set, so the reference values are ranges. Over 200 shift sets of the 76-tile cell:
violations 2 always; W2 0.820 to 0.837; excess -0.059 to -0.006; outside at the mean 0 to 3 vertices;
foreign stars 3 to 4; hexagons 38 to 41; C ratio 0.67 to 0.89; peak (2,1,-1,-2,0) 0.569 to 0.589.

All 13,888 tilings of the 29-tile cell (listed here a fourth time, with this milestone's own code: same count
and the same ten energy levels):

| Energy | Tilings | Strictly inside a window | On the window edge | Mean W2 | Mean foreign share | Mean C clusters | Mean peak |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | 32 | 24 | 4 | 0.816 | 0.13 | 3.63 | 0.586 |
| 4 | 356 | 0 | 184 | 0.853 | 0.26 | 1.66 | 0.571 |
| 6 | 1,478 | 0 | 458 | 0.897 | 0.37 | 0.67 | 0.553 |
| 8 | 3,038 | 0 | 480 | 0.951 | 0.45 | 0.28 | 0.534 |
| 10 | 3,706 | 0 | 142 | 1.016 | 0.52 | 0.13 | 0.513 |
| 12 | 2,916 | 0 | 20 | 1.094 | 0.57 | 0.02 | 0.489 |
| 14 | 1,626 | 0 | 0 | 1.187 | 0.61 | 0 | 0.458 |
| 16 | 618 | 0 | 0 | 1.302 | 0.64 | 0 | 0.410 |
| 18 | 110 | 0 | 0 | 1.384 | 0.66 | 0 | 0.373 |
| 20 | 8 | 0 | 0 | 1.458 | 0.71 | 0 | 0.355 |

Every reference-free measure is monotonic in the energy on average, though none of them is the energy: the
W2 ranges of neighbouring levels overlap. 24 lowest tilings lie strictly inside a window, the number of grid
tilings the References thread counted by another route. Exact mean W2 with equal weights (infinite
temperature) on this cell: 1.036562, a fixture for M4.

## 3. "A scrambled tiling is clearly worse on the mismatch count and the perpendicular-space width, and on the index spread where the four-level rule is switched off"

100 sweeps with every allowed flip accepted (300 on the cells):

| Measure | Reference, perfect | Reference, rule on | Reference, rule off | 1,364 cell, lowest | 1,364 cell, hot |
| --- | --- | --- | --- | --- | --- |
| Reversed single pairs | 0 | 1,564 | 1,136 (+3,476 edges without decoration) | 2 | 534 |
| Index values | 4 | 4 | 10 (462 vertices outside 1..4) | 4 | 4 |
| W2 | 0.832 | 1.557 | 1.605 | 0.835 | 1.900 |
| Outside the window (mean) | 0 | 0.36 | 0.47 | 0.004 | 0.45 |
| Window excess | -0.009 | 1.89 | 2.05 | -0.003 | 1.81 |
| Foreign stars | 0 | 0.51 | 0.78 | 0.003 | 0.54 |
| Flippable share | 0.493 | 0.308 | 0.302 | 0.528 | 0.308 |
| Peak (2,1,-1,-2,0) | 0.578 | 0.374 | 0.363 | 0.576 | 0.289 |
| C ratio | 0.902 | 0.017 | 0.006 | 0.994 | 0.009 |

The index spread moves only with the rule off, as the plan says. With the rule on, the test rests on the
other rows. The flippable share at infinite temperature, 0.31, is Henley's 0.32 +/- 0.03 for the random
tiling (brain-map/11, item 7); 0.528 is the ideal value tau^-2 + tau^-4.

## 4. "In the four-level model the test rests on the perpendicular-space width against size, the diffraction pattern and the C-cluster density"

Width against size at infinite temperature (every allowed flip accepted; four chains per cell from the
generated state, first fifth discarded):

| Tiles | Sweeps per chain | W2 | Two halves of the run | Energy per tile | Flippable share | K from the two longest modes (vertex sum, see Corrections 8) |
| --- | --- | --- | --- | --- | --- | --- |
| 76 | 20,000 | 1.2407 +- 0.0015 | 1.2408 / 1.2407 | 0.3705 | 0.3204 | 0.695 +- 0.006 |
| 199 | 20,000 | 1.4397 +- 0.0006 | 1.4394 / 1.4400 | 0.3792 | 0.3164 | 0.730 +- 0.004 |
| 521 | 31,260 | 1.6377 +- 0.0037 | 1.6401 / 1.6352 | 0.3817 | 0.3150 | 0.751 +- 0.012 |
| 1,364 | 81,840 | 1.8419 +- 0.0043 | 1.8387 / 1.8452 | 0.3833 | 0.3144 | 0.757 +- 0.012 |
| 3,571 | 107,130 | 2.0428 +- 0.0048 | 2.0321 / 2.0534 | 0.3837 | 0.3142 | 0.745 +- 0.008 |

- Straight line through the five cells, W2 against ln N: slope 0.2079 +- 0.0010, so K = 0.766 +- 0.004
  (statistical error only). Through the three largest cells: slope 0.2105, K = 0.756.
- Published for this ensemble: K = 0.740 +- 0.032 (Tang and Jaric, Table I), slope 0.2151 (0.206 to 0.225). Both
  routes of M2, the size law and the longest Fourier modes, land inside the published error bar.
- Energy per tile at infinite temperature: 0.3837 on 3,571 tiles. Tang and Jaric's Eq. 6.12 gives 0.3841 for
  the infinite system at beta = 0. The values rise with size towards it (0.3705, 0.3792, 0.3817, 0.3833, 0.3837).
- The two halves of each run agree within the errors up to 1,364 tiles. On 3,571 tiles the second half is
  higher by 0.02, about three standard errors: that run is 30 N sweeps long and may not have reached its
  plateau, which would raise the slope a little. Without that cell the slope from 199 to 1,364 tiles is 0.2089
  (K = 0.762). This is a check of the measures, not the equilibrium study: no correlation times and no error
  analysis beyond the spread of four chains (M4 and M5).
- Note added 10 Dec 2026 (Master plan thread's check): the error 0.0048 quoted for the 3,571-tile cell is too small. Its two halves differ by 0.021, about four times that error, so the run is not yet stationary; M5 runs this cell longer. Refit without relying on it: slope 0.2106 +- 0.0031 on the three largest cells, 0.2079 +- 0.0010 on all five; both inside the published range.
- The 29-tile cell gives W2 = 1.036562 exactly (table above); it lies on the same curve below the fitted range.

Stiffness against wave vector, three estimators, 1,364-tile cell:

| Wave vector | Modes | Vertex sum | Interpolated surface | Surface with the kernel of radius 2 |
| --- | --- | --- | --- | --- |
| below 0.20 | 2 | 0.729 +- 0.013 | 0.731 +- 0.013 | 0.749 +- 0.013 |
| 0.20 to 0.35 | 2 | 0.730 +- 0.010 | 0.734 +- 0.010 | 0.772 +- 0.011 |
| 0.35 to 0.50 | 7 | 0.730 +- 0.002 | 0.741 +- 0.002 | 0.836 +- 0.002 |
| 0.50 to 0.75 | 12 | 0.721 +- 0.002 | 0.746 +- 0.002 | 0.978 +- 0.003 |
| 0.75 to 1.00 | 22 | 0.695 +- 0.001 | 0.744 +- 0.001 | 1.263 +- 0.002 |
| 1.00 to 1.50 | 33 | 0.645 +- 0.001 | 0.744 +- 0.001 | 2.064 +- 0.003 |

(54,560 sweeps in each of four chains, 1,616 samples each; errors from the spread of the chains.)

- The interpolated surface gives one constant, 0.73 to 0.75, at every wave vector up to 1.5. Published:
  0.740 +- 0.032.
- The vertex sum agrees with it below 0.5 and falls beyond, which is what Jeong and Steinhardt report for the
  plain sum ("recovered for only |p| below 0.5").
- With their kernel applied and not divided out again, the estimate rises with the wave vector. The flat
  result up to 1.5 that they report is reached here by the interpolation alone. Whether they divided the
  kernel out is not stated on the page I read; a point for the References thread.
- Consequence for M5: use `phason_spectrum(state, method="surface")`, all modes up to |q| = 1.5, which is 81
  modes on this cell against 11 for the vertex sum.

## 5. "Every measure is also checked by hand on a patch of fewer than 50 tiles"

Worked example in the tests (`test_hand_example_star_of_five_thick_tiles`): five thick tiles round one
vertex, 11 vertices. Centre at h = 0, five vertices at |h| = 1, five at |e_a + e_(a+1)| = 2 cos 72 = 1/tau:
W2 = (5 + 5/tau^2)/11 = 0.6282, mean 0. Five-fold symmetry: strain 0 by both routes. All five tiles have base
index 1, so every shared edge is a double arrow pointing to the centre: 0 violations; ring = five thick
corners at the apex = the star S. Diffraction against the direct sum over the 11 points.
Also by direct count: the 29-tile cell (table above) and the 11-tile cell (2 violations on edges of two
different directions, 3 foreign stars, 1 C cluster).
The closed forms that replace hand work elsewhere: ideal W2 (pentagon moments), strain of a cell (Eqs. 6.4-6.5
of Tang and Jaric against the integers), the surface transform against a brute-force sum.

## 6. Shift rule

`test_measures_do_not_change_under_a_shift_of_the_whole_tiling`: a scrambled 199-tile cell moved by
(0,0,1,0,-1), not a period. Every entry of `measure_all` and both spectra agree to 1e-9; the mean of h~ moves
by T d = the predicted vector. `test_measures_do_not_depend_on_the_stored_periodic_image`: same state stored
through other periodic images, same record.

## Not met or left open

- The C-cluster template rests on my reading of a small drawing (research note, section 9).
- Lane widths, trail magnetisation and Bragg filtering (plan rev 192) are not built (research note, section 11).
- One state gives one sample of the spectrum; error bars and temperature scans are M5.
- Peak widths on a periodic cell are not defined (delta peaks on the reciprocal lattice); only heights are.

## Corrections after the cross-checks (10 December 2026)

From the References cross-check (brain-map/14-m2-crosscheck.md) and the independent review
(/mnt/project-files/independent-review/m2/review.md), weighed by the Master plan thread. No headline number of M2
changes.

1. Single arrow direction. Tang and Jaric's Fig. 1(a) and de Bruijn's Fig. 1 point the single arrow to the end
   where its own tile is OBTUSE. The code and the summary said acute. `arrow_on_edge` now follows the figures. No
   count changes, because reversing every single arrow keeps matched pairs matched and a mixed pair is a violation
   either way (test `test_single_arrow_points_to_the_obtuse_end`).
2. "0.7236 vertices per unit area" is per area of one thin rhombus; per unit area with edge 1 it is 1.2311.
3. Jeong-Steinhardt 1993 Eq. 14: the printed half-sum (1/2)[S(x1) + S(x2)] does not reach the corner values, so it
   cannot be coded as it stands. The affine rule S(x1) + S(x2) - S(O), which the code uses, is the right reading.
4. C cluster on the 11-tile cell (review F1). The template wrapped onto 11 distinct tiles and was counted as one
   cluster (ratio 0.38). A cluster now needs 13 different tiles; the 11-tile cell has none (ratio 0). Cells of 29
   tiles and more are unchanged.
5. `local_strain` (review F2) refuses a radius above half the shortest cell side, because it uses one image per
   tile. Summing over images is left to M7 if it is needed.
6. Docstrings (review F3, F4): the factor in `ideal_width` is (1 + tau^4)/(1 + tau^2); on a strained cell the four
   window centroids differ and only their area-weighted mean is the common origin.
7. Errors of the infinite-temperature run (review F5). The error 0.0006 of the 199-tile W2 is about five times too
   small (four chain means; ten independent chains of the review scatter by 0.0057 each, so about 0.0029 for four).
   Refit of the five W2 values with realistic errors: slope 0.2076 +- 0.0012, K = 0.767 +- 0.004. That error is
   statistical only. The three estimators of M2 span 0.73 to 0.77, and that spread is the honest uncertainty.
8. The column "K from the two longest modes" (review F6) was the vertex sum, which reads low above |q| = 0.5, so
   its rise from 0.695 to 0.757 with cell size is mostly estimator bias. With the interpolated surface the review
   finds 0.744, 0.734 and 0.748 on 76, 199 and 521 tiles: flat. No rerun; M5 uses the surface estimator and at
   least eight chains or binning for errors.
9. New from the review: a listing of the 11- and 29-tile cells made without flips gives exactly the same 20 and
   13,888 states, and "excess < 0 means grid tiling" holds on every level of the 29-tile cell. On the 11-tile cell
   all 12 higher tilings have excess exactly 0.

## Corrections after the acceptance gates (23 December 2026)

From gate G25 (closure of the published errors: 4,000 synthetic data sets drawn from the model
that each analysis assumes; `gates/records/G25_systematics.md`, table 1). No value of M2 changes.
Two error bars do.

10. Error of the slope of W2 against ln N, and of K (Section 4: slope 0.2079 +- 0.0010,
    K = 0.766 +- 0.004; the refit of item 7 above: 0.2076 +- 0.0012, K = 0.767 +- 0.004). The
    fit weights each cell with the error from its four chain means, and an error from four
    values is itself uncertain by about 40%, which the fit ignores. In the closure test the
    stated interval holds the true slope in 46.7% of the sets where it claims 68.3%, the pulls
    are 1.97 times too wide, and the value has no bias (-0.03%). The error is two times too
    small. To quote: **slope 0.2079 +- 0.0020, K = 0.766 +- 0.008** (statistical). This agrees
    with M5's independent values at infinite temperature, 0.760 to 0.772 by three ways of
    fitting (M5 exit test, Section 4, item 8), and stays inside Tang and Jaric's 0.740(32).
    The statement of item 7 holds: the spread of the three estimators, 0.73 to 0.77, is the
    honest uncertainty of M2's K.
11. K of one wave is the mean of four chains, so its error has three degrees of freedom: a
    68.27% interval is 1.20 quoted errors wide on each side and a 95.45% interval 3.31, not
    1 and 2. Measured coverage of one quoted error: 0.620.

## 7. The lines, judged by the script (25 December 2026)

An audit of past checks found that `scripts/m2/exit_test.py` printed numbers and could not fail: the verdict above was read
off by hand. It also found "43 tests" in the first lines of this record, where the committed log says 47. The count was 43 at the
first record (9dae115), 46 after the first corrections (841d49d) and 47 in the log since b81e767.

The script now judges 64 lines and returns 1 when one fails. Log: `logs/exit_test_judged.log`. Its numbers equal those of
the first run, `logs/exit_test.log`, line for line apart from one running time. `tests/m2/test_exit_lines.py` shows that the
lines fail on a flipped or scrambled tiling, on a wrong cell, on a wrong listing and on changed records.

**Result: 63 of 64 lines pass, one fails.**

* **Failed: 5.2 on 76 tiles.** K from the two longest waves (vertex sum) is 0.695, outside the published 0.740 +- 0.032 (0.708 to
  0.772). Section 4 says that the longest Fourier modes "land inside the published error bar"; that holds for the four larger cells
  only. The cause was found on 10 December (Corrections, item 8): the vertex sum reads low above |q| = 0.5, and the longest wave of this
  cell has |q| = 0.82. The Independent review's value with the interpolated surface is 0.744. The line stays failed.
* The halves of the 3,571-tile run differ by +0.0213(0.0159), 1.3 errors, when the error is taken from the four differences,
  chain by chain. Section 4 says "about three standard errors" and the note of 10 December "about four times that error"; both
  used the error of the mean of the whole run. The line passes, but with four chains it would have seen only a difference
  of about 0.06, so it does not show that the run was stationary. The remark that M5 runs this cell longer stands.

**Where the limits come from.** The plan gave no numbers, so limits had to be chosen now, with the results known. To keep
that choice small they are taken from places that are older than the first run of the script or independent of it:

| Lines | Limit | Source |
| --- | --- | --- |
| 1.1, 1.2, 1.7, 2.1, 2.2, 2.4, 2.5, 3.1h to 3.4h | exact: 0 violations, 4 values, 0 outside, 2 violations, ratio at most 1 | the plan's words |
| 1.4 to 1.6, 1.9 to 1.12, 2.3 | the tolerances of the unit tests | `tests/m2/test_measures.py`, committed (40c9e38) before the first log (d843c68). That test covers 76 and 521 tiles; 2.3 judges 76 tiles and more |
| 1.3 | 0.01, as for the star frequencies | **chosen now**, by analogy; largest difference 0.0044 |
| 3.1a to 3.4f | the limits of `test_scrambled_cell_is_worse_on_every_measure` | same commit; written there for the 521-tile cell, used here for four states |
| 3.1g to 3.4g | 0.32 +- 0.03 | Henley's value, quoted in Section 3 |
| 4.1 | the ten counts of the pilot's own listing | `docs/model-choice/logs/small_cells.json` |
| 4.2, 4.3 | 24 tilings; each level against the one below | **chosen now**: the statements of Section 2, which were themselves read off the first run. These two lines show that the result repeats, not that it was predicted |
| 5.1, 5.2, 5.4 | 0.740 +- 0.032 | Tang and Jaric, Table I |
| 5.3 | three errors | **chosen now**, the level used in M7 and M9 |

**Not judged.** W2 of a generated cell against the value of its strained windows (table of Section 2): no limit was ever set and
none is made up here. With 0.01, the limit of 1.6, the cells of 11, 29 and 76 tiles would miss (by 0.108, 0.020 and 0.013).
The peak heights of the cells of 11 and 29 tiles against the window transform: line 2.3 leaves them out. With the limit of 76 tiles, 0.03, the
11-tile cell would miss (0.627 against 0.574, by 0.053) and the 29-tile cell would pass (by 0.012).
The hand example (Section 5) and the shift rule (Section 6) are unit tests.

### Every line that differs from its first form

| Line | First form | Present form | Looser? | Why |
| --- | --- | --- | --- | --- |
| All lines of the script | numbers printed, verdict read by hand | 64 judged lines, exit code | no, stricter | Audit of 25 December |
| C clusters on 11 tiles (Section 2) | ratio 0.38 counted | a cluster needs 13 different tiles; ratio 0 | no, stricter | Review F1, 10 December |
| Unit test of the local strain on a whole cell | a disc of radius 1,000 round the cell gives strain 0 | the average over all tiles equals the cell's strain to 1e-12, and a disc wider than half the cell is refused | no | Review F2: a disc uses one image per tile, so the old call was wrong |
| Error of K from the slope (Section 4) | 0.766 +- 0.004 | 0.766 +- 0.008 | not a limit | Gate G25. The wider error enters no line: 5.1 asks for the value itself to be inside the published bar |
