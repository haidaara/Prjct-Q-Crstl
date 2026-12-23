# M5 result summary for the cross-checks

Milestone M5 of the master plan (rev 260): equilibrium of the four-level Penrose model on
periodic cells against Tang and Jarić, PRB 41, 4524 (1990). Branch
`claude/project-thread-2yck3s`, built on the M4 branch (PR 9). Written for the three reviews
(References, Independent review, ChatGPT), in the four parts asked for.

Where things are: protocol and record `docs/m5/exit-test.md`; thesis-style note
`docs/m5/research-note.md`; design `docs/m5/design.md`; plain-language lesson
`docs/m5/lesson.md`; logs `docs/m5/logs/`. To rerun: `python scripts/m5/production.py times`,
`small`, `scan` (576 chains, under 3 hours on 4 cores), then `python scripts/m5/exit_test.py`.

## Headline

* Exit test: **38 of 40 lines pass as committed; 2 failed and stay failed.**
* After the cross-checks (11 December): failed line 1 is traced to the constant subtracted
  from the width, a misreading of the paper fixed in the protocol. With the zero-temperature
  value (average over all lowest tilings) the same chains agree with Fig. 22 at 13 of 13
  temperatures. Found after the fact by both reviewers; the line stays failed.
* Addendum asked by the Master plan thread (9,349 tiles at beta 2.5, 3, 3.5; protocol first):
  12 of 16 lines, four left failed (chain length at two temperatures; six-cell against
  five-cell fit at two). Answer by its rule: the product is still rising, as in Fig. 22.
* Error-tool calibration (a condition of the plan, not part of the exit test): 6 of 8 lines
  with the final tool; the M4 line that had failed (windowed time 5% low on the patch) passes.
* The plan's three conditions before production were met first: plateau rule recalibrated on
  real chains, fallback over levels of 32 blocks or more, longest even correlation time
  measured on every cell and temperature.

| Quantity | This work | Published |
|---|---|---|
| e at beta = 1, eight cells | each within 0.0006 of Fig. 17 | bar 0.001 |
| e at beta = 1, infinite size, zero strain | 0.1601(1) | 0.1600 |
| e(beta), infinite size, beta 0 to 3 | within 0.0006 of Eqs. 6.11/6.12 | |
| specific heat, 13 points | all within two combined errors of Fig. 19 | |
| entropy at infinite temperature | 0.3914 | 0.393(2) |
| K at beta = 0 (longest wave, 3,571 tiles) | 0.739(5) | 0.740(32) |
| 29-tile cell, beta = 1: e, c | 0.146526(48), 0.11989(14) | exact 0.146506, 0.11989 |
| 29-tile entropy difference | 0.20946(4) | exact 0.20942 |

## 1. Physics

1. The model of M3/M4 on the cells of Tang and Jarić reproduces their thermodynamics at every
   temperature where the comparison has power. The energy correction is quadratic in the
   strain at beta = 1 (a linear one is rejected, chi-square 25 on 3), as for a free phason
   field.
2. **Failed line 1: Fig. 22 at low temperature.** The slope of the width against ln N over the
   five cells, times exp(2 beta), is below the figure from beta = 1.75 on. Cause, found by both
   cross-checks (Independent review; References note 19) and reproduced here (`zero_temperature.py`, record 3.8): the committed
   estimator subtracts the width of one ideal tiling, where the zero-temperature value is the
   average over all lowest states (joined by cost-0 flips). With that average subtracted, the
   same chains under the same criterion agree at 13 of 13 temperatures (0.707, 0.784, 0.848,
   0.928, 0.950, 0.949 at beta = 1.75 to 3.5 against 0.737(35), 0.802(50), 0.930(70),
   1.002(90), 1.10(30), 1.10(40)). The line stays failed as committed.
3. Low temperature (with the addendum, `docs/m5/addendum-9349.md`, a 9,349-tile cell under
   its own protocol): the width grows with the size on all six cells down to beta = 3.5. From
   the three largest cells slope times exp(2 beta) = 0.994(11), 1.130(9), 1.150(17) at
   beta = 2.5, 3, 3.5, against Fig. 22: 1.00, 1.10, 1.10. The levelling near 0.94 seen over
   five cells was made by the small cells and is withdrawn. No sign of locking in the
   four-level model; nothing new beyond Tang and Jarić's figure except smaller errors. This
   does not test Strandburg and Dressel's different model.
4. The odd slow mode of M4 is the position of the whole tiling on a torus in perpendicular
   space; s_b = sin(b . (x - x0/2)) follows the exact slowest mode with correlation 0.87 to
   0.90 (single) and 0.95 to 0.96 (three combined) on 29 tiles, where the mean index gave 0.30.
   Tested on 11 and 29 tiles only.
5. Fixed-outline patch of 4,406 tiles at beta = 1: 0.14681(11) as a whole, 0.1045 in the outer
   three edge lengths, 0.161 beyond nine. The deficit of the pilot is a rim effect.
6. Low-temperature energies: the exit test's infinite-size values were below Eq. 6.11 by
   0.0006 and 0.0007 at beta = 3 and 3.5. The addendum shows this was our extrapolation (the
   energy is not monotonic in the size); the 9,349-tile cell lies within 0.00015 of Eq. 6.11. The size extrapolation is not clean there (see 3.3 of the record).

## 2. Computation

1. `src/sampler/fast` is a second implementation in C (vertex graph, energy from tile angles,
   xoshiro256** streams), 1.2e7 attempts per second. Against the M1 core with the M3 energy:
   identical moves from all 20 and all 13,888 states of the small cells (116,656 moves);
   60,000 attempts on 76 tiles mirrored one by one; sixteen histograms of visited states
   against exact weights (smallest p 0.068).
2. `src/sampler/errors.py` changed: `tau_int` has a tail step after Wolff's window and the
   bias term of Wolff's Eq. 49; `blocking` falls back to levels of 32 blocks or more. M4's 52
   tests still pass. The tail step is this milestone's own device; it is one-sided since the short-run fix
   (it refuses an extension that lowers the sum) and reads 1 to 3% high on a series with a
   single decay time (References' measurement); error bars stay right.
3. Chains are stored by a name made from all settings and rebuilt from the seed if missing;
   they are not in git (3 GB).
4. Unit tests: `docs/m5/logs/unit_tests.log`.

## 3. Conclusions from the data

1. Where a published number has an error bar of 1% we agree to 1%; we cannot claim more than
   that against figures. The exact 29-tile numbers are the precision test (energy rms z 0.91
   over sixteen temperatures).
2. Heating against cooling: 72 points, energy rms z 0.99, width rms z 1.06, largest 3.0.
3. **Failed line 2:** the longest wave has a plateau in fewer than six of eight chains at two
   points (1,364 and 3,571 tiles at beta = 3.5, the reduced runs). Second outcome with chains
   four times longer (`docs/m5/logs/rerun_untrusted.log`, Section 3.6 of the record): plateau
   in 8 and 7 of 8 chains, values unchanged within 1.2 combined errors. The first chains were
   short, not wrong; the line stays failed as committed.
4. The mean index 0.0059(13) above 2.5 on 76 tiles at beta = 4 (two chains from the half-turn
   image) is explained by References (note 19, C3): the odd mode decays in 744 sweeps there,
   the chains were 13 such times long, the true error is about 0.0036. Flag closed.
5. The printed statistical errors of the infinite-size energy at beta of 1.75 and more and of
   the entropy are not the real errors (the fit in 1/N is rejected there).

## 4. Method

1. Protocol, targets and criteria were committed (a2236e4) before the first production chain.
   Nothing in them was changed afterwards. Section 4 of the record lists what was done after
   results were seen: the short-run fix of the tail step (analysis tool only; calibration run
   again in full, first run kept), the calibration numbers quoted in the protocol, the scan
   settings committed a minute after the scan started, and two scripts written afterwards.
2. Failed lines are left failed: 2 in the exit test, 2 in the calibration (windowed time of
   one fixture 2.01% high against 2%; rms z where a plateau is found 0.81 to 1.25 against 0.85
   to 1.2).
3. Figures 17, 19 and 22 were read at 500 dpi from the page; Figs. 20 to 22 subtract the
   zero-temperature width (p. 4541), which earlier notes had missed.
4. Not read on the page in this milestone: Strandburg and Dressel; Wolff 2004; Sokal's notes.
