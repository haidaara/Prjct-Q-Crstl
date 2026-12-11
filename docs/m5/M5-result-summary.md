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
   five cells, times exp(2 beta), is below the figure from beta = 1.75 on. Cause proposed
   (analysis after the fact, `low_temperature.py`): the ideal cell's own roughness is most of
   the measured power on small cells when it is cold (76 tiles hold less than one thermal
   mismatch from beta = 2.5 on). With that static part removed, the longest waves of the
   largest cell give 0.74, 0.86, 0.89, 0.84 at beta = 2, 2.5, 3, 3.5 against the figure's
   0.80(5), 1.00(9), 1.10(30), 1.10(40), with a systematic error of about 20%.
   **Please judge:** whether this explanation holds, whether the subtraction is sound, and
   what Tang and Jarić actually fitted (the paper does not say which cells enter at each
   temperature).
3. Tang and Jarić against Strandburg and Dressel: no sign of locking down to beta = 2.5 on
   cells holding many mismatches (stiffness finite, equal across waves within 8%, converging
   with size). At beta = 3 and 3.5 the same law continues on the largest cell only (39 and 16
   thermal mismatches): open at these sizes. A cell of about 25,000 tiles would be needed.
4. The odd slow mode of M4 is the position of the whole tiling on a torus in perpendicular
   space; s_b = sin(b . (x - x0/2)) follows the exact slowest mode with correlation 0.87 to
   0.90 (single) and 0.95 to 0.96 (three combined) on 29 tiles, where the mean index gave 0.30.
   Tested on 11 and 29 tiles only.
5. Fixed-outline patch of 4,406 tiles at beta = 1: 0.14681(11) as a whole, 0.1045 in the outer
   three edge lengths, 0.161 beyond nine. The deficit of the pilot is a rim effect.
6. Low-temperature energies are below Eq. 6.11 by 5% at beta = 3 and 15% at 3.5 (absolute
   0.0006 and 0.0007). The size extrapolation is not clean there (see 3.3 of the record).

## 2. Computation

1. `src/sampler/fast` is a second implementation in C (vertex graph, energy from tile angles,
   xoshiro256** streams), 1.2e7 attempts per second. Against the M1 core with the M3 energy:
   identical moves from all 20 and all 13,888 states of the small cells (116,656 moves);
   60,000 attempts on 76 tiles mirrored one by one; sixteen histograms of visited states
   against exact weights (smallest p 0.068).
2. `src/sampler/errors.py` changed: `tau_int` has a tail step after Wolff's window and the
   bias term of Wolff's Eq. 49; `blocking` falls back to levels of 32 blocks or more. M4's 52
   tests still pass. **Please check the tail step**: it is one-sided since the short-run fix
   (it refuses an extension that lowers the sum) and reads 1 to 2% high on a series with a
   single decay time.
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
4. One thing to look at: on 76 tiles at beta = 4 the two chains started from the half-turn
   image have a mean index 0.0059(13) above 2.5. The chains are only about 130 correlation
   times long for this odd quantity and its error bar is known to be too small there (2 to 3.5
   standard errors after allowing for that). The plan made the odd quantity a diagnostic, not
   a condition. Is that still the right call for M6?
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
