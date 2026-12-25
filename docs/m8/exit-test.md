# M8 exit test: protocol and record

Milestone M8 of the master plan (rev 288), route 8a: a cold front that moves through a hot,
disordered tiling of the four-level model of Tang and Jarić. Sections 1 and 2 are the protocol.
They, `scripts/m8/parts.py`, `common.py`, `production.py` and `exit_test.py` were committed
before the first production run. Section 3 on is the record, written afterwards. Anything
changed after a result was seen is listed in Section 4 as an amendment, with the result that
prompted it.

The plan's exit test for M8: *density of violations behind the front against front speed, at
least 10 seeds, compared at equal distance behind the front and at equal time since it passed,
against two controls on the same samples: uniform quench, and uniform cooling at the matched
rate. The front has an effect of its own only where it differs from the matched uniform cooling.*

Words. A *front* is two mirror lines that run outward from a pinned strip of ideal tiling (the
*seed*). *v* is its speed in edge lengths per sweep, *w* the width of its temperature ramp,
*cold side* the inverse temperature beta_c behind it. Ahead of it beta = 0. *Y* is the distance
from the seed line to the cold end of the ramp, *D* = Y - y the distance behind the front. A
*sweep* is N attempts, N the number of vertices. *Matched uniform cooling* (the control) takes
the whole cell from beta 0 to beta_c, linearly in w / v sweeps. A *quench* does it at once. A
*hot start* is the ideal tiling with its pinned strip after 72,000 sweeps at beta 0.

## 1. What was done before the protocol (pilot; not results)

Pilot runs have seeds that begin with `m8/pilot/`; none of their numbers is a result.

1. **The sampler** was compared with an exact calculation: all 960 tilings of the 29-tile cell
   with a pinned strip, probabilities carried forward attempt by attempt under a moving front,
   against 6,000 runs, for both acceptance rules. With one temperature it repeats the kernel of
   M5 move for move. Six faults planted in copies of the kernel were all caught (unit tests
   `tests/m8`).
2. **First pilots** (research note Section 5) gave the range of speeds and the first sign of an
   excess behind slow fronts.
3. **Length of the hot start.** The slowest motion of the hot tiling is its sliding away from the
   pinned strip: 14,400 sweeps (four chains of 160,000). Hot starts run five times as long. A
   short hot start changes the control and not the front (research note Section 5), so this
   matters for the comparison.
4. **Diffusion constant of a mismatch**: `scripts/m8/mismatch_walk.py`, log in `docs/m8/logs`.
5. **Two dry runs** (`production.py --dry`, `exit_test.py --dry`): the whole chain on four runs
   per condition. The first one changed the plan of the analysis, before any production run:
   * The first form of 2.3 asked for an excess up to 30 edge lengths behind the front. The dry
     run shows it clearly only in the first 10. The criterion is now for these; the other
     distances are reported.
   * The first form of 6.1 and 6.2 asked for a steady state at v = 0.01. There is none: at that speed
     mismatches spread D / v = 120 edge lengths while the front crosses 65, so the density
     still falls when the fronts meet. The criteria are now for v = 0.1 (D / v = 12), and
     v = 0.01 is reported.
   * A criterion that the long waves along the front line come out smoother than after uniform
     cooling was dropped. The first pilots (short hot starts, no seed) had shown it; the dry run with long
     hot starts and a seed did not. The waves are reported.
   * A hold of 1,000 sweeps after the fronts have met, speeds 3 and 10, and criterion 4.2 were added.
   The log of the second dry run is kept as `docs/m8/logs/exit_test_dry.log`.
6. **The hot starts of the production runs** were made while the dry runs were analysed. They are the
   common beginning of all conditions, and no criterion was read from them.

## 2. Protocol

### 2.1 Sampler, cell, history, checks in every run

* Sampler: `FrontSampler` (`src/sampler/fast/front.py`, `kernel_front.c`): uniform pick over all
  vertices and Metropolis acceptance (Tang and Jarić Eq. 6.1). The temperature of a flip is that at the centre of
  its hexagon at the moment of the attempt. A pinned vertex refuses. Time is the count of
  attempts, as in M4 to M7.
* Cell: periods from the Fibonacci pairs (21, 13) along the front and (55, 34) across it: 9,349
  tiles, 55.2 edge lengths along the front, 137.5 across. Tiles whose centre lies within 4 edge
  lengths of the seed line are pinned. The ribbon bound of this cell is 4 mismatches.
  Other breadths (part 6): 34.1, 89.4 and 144.6, same height.
* History of a front: at time 0 the hot end of the ramp touches the strip. The fronts meet at
  68.75 edge lengths. Then every place is held 1,000 sweeps at beta_c (*held*) and 300 sweeps at
  zero temperature (*settled*). The two controls end at the same total time and have the same hold
  and settling.
* The same 40 hot starts serve every condition of the cell, each run with streams of its own.
  Differences and ratios are taken over pairs with the same hot start (jackknife for ratios).
* Density: mismatches per 1,000 tiles. For a front, in bins of D one edge length wide, read each
  time Y has grown by one edge length, from Y = 30 on; a bin counts only where it lies at least 3
  edge lengths clear of the strip. For the controls, the density of the whole free part at the time (k + 1/2) / v
  after the end of its cooling stands for the bin k <= D < k + 1 of the front of speed v: this is the
  comparison **at equal time since the cold arrived**. Comparing one bin at different v is the
  comparison **at equal distance**. Zones: *near* D = 0 to 10, *mid* 10 to 30, *far* 30 to 55.
* Every run ends with seven checks: energy recounted; mismatches counted ribbon by ribbon by M7's
  measure equal to the energy; ribbon data as at the start; net side of every ribbon as at the start;
  pinned strip where it was; energy not below the ribbon bound; number of tiles.
* Seeds are the text `m8/<part>/<condition>/<number>`; the condition holds kind, cell, speed,
  width, cold side and rule. Hot starts: `m8/hot/<cell>/<number>`. Errors are standard errors over
  independent hot starts. "Agree" means within three standard errors.
* Equilibrium at the cold side is not zero mismatches: 0.065 per 1,000 tiles at beta 6 and 2.2 at
  beta 4 (Tang and Jarić Eq. 6.11). Both are printed.

### 2.2 Part 1: checks of the machine

* **1.1** Each of the seven checks holds in every production run (seven lines).
* **1.2** The rate scan of the References thread (note 23: 1,364 tiles, beta 0 to 5 in 100 steps over
  10 to 3,000 sweeps, 60 runs each) is repeated with the front sampler, 200 runs each: six
  mean energies agree.

### 2.3 Part 2: the plan's exit test (production parts p1 and p2)

w = 10, speeds 0.003, 0.01, 0.03, 0.1, 0.3, 1, 3, 10, cold side 6 and 4, 40 runs each, with matched uniform
cooling and quench. Lines a (cold side 6) and b (4).

* **2.1** At equal distance the density falls at each step from v = 1 to 0.3, 0.1 and 0.03, near and
  mid (each paired difference at least three standard errors).
* **2.2** Far behind the front it is lower at v = 0.01 than at v = 1.
* **2.3** At equal time, just behind the front (near), there are more mismatches than in the matched
  uniform cooling at v = 0.03, 0.01 and 0.003 (each paired difference at least three standard errors).
* **2.4** This excess goes away with speed: the ratio front / uniform (near) is lower at v = 1 than at
  v = 0.003 by at least three standard errors, and at v = 10 it is within 5% of 1, near and mid.

The table prints all zones, speeds and both controls, whatever the criteria say. A note on the
plan's words "approach the quenched value when fast": at a fixed ramp width the cooling time w / v
and the time since the cold arrived D / v shrink together, so at a fixed distance the front
approaches its matched cooling, not the instant quench. The quench is printed beside it.

### 2.4 Part 3: what decides (p3, with p1 and p2)

Ramps of 3 and 30 at v = 0.01 and 0.1 with their own matched controls, and instant fronts (w = 0).

* **3.1** The ratio front / uniform (near) falls with Pe = v w / (2 D beta_c): rank correlation at most
  -0.8 over the 12 conditions with beta_c = 6. D = 1.2 only sets the scale of Pe.
* Reported: instant front against quench; mismatches as charges of their ribbons: how many of those
  behind the front have their partner on the same ribbon outside the region, and how they are shared
  among the five edge families.

### 2.5 Part 4: the order that is left (p1, p2)

* **4.1** The rows 34 to 49 edge lengths from the seed line have drifted less from the place the seed
  asks for behind the front of v = 0.003 than behind v = 1 (lines a and b as above). Drift of a row:
  its mean place in perpendicular space relative to that of the pinned strip, minus the same number in
  the ideal tiling. The mean square of it over both sides is compared.
* **4.2** No suppression: in none of the 32 comparisons (two cold sides, eight speeds, held and settled)
  does the finished cell of the front hold fewer mismatches than that of the matched uniform cooling
  by three standard errors. This is the direct test of the expectation that a slow front
  suppresses defects.
* **4.3** At v = 0.003 the cold side at beta 4 leaves fewer mismatches after settling than that at 6.
* Reported: drift row by row beside the linear wave theory (`wave_theory.py`, with K and D measured by
  `wave_rates.py`); the long waves along and across the front.

### 2.6 Part 5: the best cold temperature (p4)

Cold sides 2, 2.5, 3, 3.5, 5 beside 4 and 6, at v = 0.01 and 0.1, fronts and controls.

* **5.1** At v = 0.01 cold sides 3, 3.5 and 4 together leave fewer mismatches (a) and less drift (b)
  after settling than cold side 6.

### 2.7 Part 6: steady state and breadth (p5)

* **6.1** At v = 0.1 the density behind the front in the later part of its way (Y from 53 to 68) equals that in
  the earlier part (38 to 53) within 15%, beyond three standard errors: near and mid, four breadths.
* **6.2** At v = 0.1 the breadths 34, 89 and 145 agree with 55 within 10%, beyond three standard errors, near
  and mid.
* **6.3** No growth instability as Joseph and Elser met with restricted levels: the longest wave along
  the front line stays below its value in the hot tiling (1/K = 1.31) in all four breadths, at v = 0.01 and 0.1.

### 2.8 Part 7: the other rule, and one slower front (p6, p7)

* **7.1** With the heat-bath rule at v = 0.01, there are more mismatches just behind the front than in its
  matched uniform cooling.
* Reported: heat bath at v = 0.1; a front of v = 0.001 with both cold sides, 20 runs.

### 2.9 Part 8: mismatches made unavoidable by the frozen drift

Research note, Section 6: on a piece of a ribbon cut at two edges, the net side of the mismatches equals
-2 / sqrt 5 times the drift of the piece along its own edges, within 1. This is proved; the runs test that
code and proof speak of the same thing.

* **8.1** The bound holds on every cut piece of every ribbon in every production run, read when the front has
  passed 36 edge lengths from the strip (controls: at time 18.5 / v).
* Reported: how many of the mismatches behind the front are unpaired, and how many the drift alone makes
  unavoidable, front and control, by speed.

This part was added after the dry runs. The reading does not touch the course of a run. Six conditions
of the dry run were made again with it: 24 runs, every other number the same digit for digit.

### 2.10 Power

From the scatter of the dry run (four runs per condition), with 40 runs and the size of the effects seen
there, the expected distances from zero in standard errors are: 2.1 at least 9; 2.2 above 30; 2.3 at least 5; 2.4
about 6; 4.1 at least 7; 4.3 about 6; 5.1 at least 7. The scatter of four runs is itself uncertain by 40%,
so these are rough. The criteria most at risk are:

* 7.1: the dry run showed no excess with the heat-bath rule at v = 0.01 (ratio 0.96 with an error near 0.13) and a small one at
  v = 0.1. With 40 runs an excess of 15% would be seen. The physical argument (mismatches move freely
  at every temperature, also under heat bath) says it should be there, so the criterion stays.
* 6.1 and 6.2: a real change of 15% (10%) is allowed for; the errors of the wide cells (20 runs) are about 5%.
* 1.1 and 8.1 have no tolerance: one failure in 3,320 runs fails it.

Among the 32 comparisons of 4.2 one would fall below -3 by chance in about 7% of all repetitions if front and control were equal.
A failed criterion is reported as failed, with its explanation in Section 3.

*Added while production ran, before any of it was analysed (asked for by the gates thread, 25 December,
12:46 UTC): beside each of the 32 comparisons of 4.2 the log prints the largest advantage of the front that the data do
not exclude (one-sided 95%). It is a reported number. No criterion changed.*

## 3. Record (25 December 2026)

Log `docs/m8/logs/exit_test.log`, numbers `results.json`, production `production.log`, checksums of all run files `store_sha256.txt`.
3,320 production runs in 88 conditions. **27 of 28 criteria pass as committed. 3.1 fails.** Errors in brackets are one standard error over
the hot starts; z is a difference over its error.

### 3.1 Checks of the machine (part 1)

Each of the seven checks held in 3320 of 3320 runs (1.1a to 1.1g). The rate scan of the References thread is repeated, largest |z| 1.5 over
six rates (1.2).

### 3.2 The plan's exit test (part 2)

Mismatches per 1,000 tiles just behind the front (0 to 10 edge lengths), cold side 6; the controls at equal time since the cold arrived:

| v | front | uniform cooling | quench | front / uniform | z |
|---|---|---|---|---|---|
| 0.003 | 8.93(0.20) | 4.14(0.42) | 10.46(0.48) | 2.15(0.24) | +9.6 |
| 0.01 | 10.93(0.36) | 7.85(0.46) | 15.79(0.50) | 1.39(0.09) | +5.6 |
| 0.03 | 15.34(0.57) | 11.17(0.45) | 28.93(0.50) | 1.37(0.06) | +7.2 |
| 0.1 | 27.47(0.63) | 23.93(0.56) | 59.30(0.49) | 1.15(0.03) | +4.8 |
| 0.3 | 50.00(0.84) | 47.06(0.67) | 105.63(0.62) | 1.06(0.02) | +3.6 |
| 1 | 98.23(0.94) | 96.41(0.62) | 180.64(0.69) | 1.02(0.01) | +2.0 |
| 3 | 167.25(1.02) | 166.23(0.76) | 256.03(0.77) | 1.01(0.01) | +1.0 |
| 10 | 258.12(1.40) | 257.88(0.82) | 325.33(0.79) | 1.00(0.01) | +0.2 |

All zones and the cold side 4 are in the log; figures `density_against_speed.png` and `front_over_uniform.png`.

* **2.1, 2.2 pass.** At equal distance the density falls with the speed at every step (smallest z +10.5 and +11.2).
* **2.3 passes.** Just behind the front there are more mismatches than after uniform cooling with the same local history at the three lowest
  speeds (smallest z +5.6 at cold side 6, +8.4 at 4).
* **2.4 passes.** The excess goes away with speed: 2.15(0.24) at v = 0.003 against 1.02(0.01) at v = 1; at v = 10 front and control are within
  0.4%. For cold side 4: 2.22(0.12), 1.02(0.01), 0.1%.

**The control at the same place** (`scripts/m8/same_place.py`, log `same_place.log`: 880 controls made again, and 640 of them once more for the far zone, all with the stored counts digit for
digit; the Independent review had found the same numbers for 480 of them with a program of its own, `independent-review/place_compare.log`). The control is read over the whole free part, the front's near zone lies 20 to 68 edge lengths from the seed line. Next to
the pinned strip a slowly cooled cell holds up to twice as many mismatches as further out, which raises the control. At the same time and the same place the
excess is larger:

| v | cold side 6, as committed | at the same place | cold side 4, as committed | at the same place |
|---|---|---|---|---|
| 0.003 | 2.15(0.24) | 2.55(0.28) | 2.22(0.12) | 2.55(0.12) |
| 0.01 | 1.39(0.09) | 1.65(0.10) | 1.51(0.08) | 1.68(0.08) |
| 0.03 | 1.37(0.06) | 1.55(0.08) | 1.38(0.06) | 1.52(0.05) |
| 0.1 | 1.15(0.03) | 1.17(0.04) | 1.15(0.03) | 1.16(0.03) |
| 0.3 | 1.06(0.02) | 1.06(0.02) | 1.04(0.02) | 1.03(0.02) |
| 1 | 1.02(0.01) | 1.01(0.01) | 1.02(0.01) | 1.01(0.01) |

The affected criteria in both forms (asked for by gate G52 B; the first form is the committed one and decides):

| | control over the whole free part (committed) | control at the same place |
|---|---|---|
| 2.3, cold side 6 and 4: smallest z of the excess (at least 3) | +5.62, +8.39: pass | +8.26, +12.34: pass |
| 2.4, cold side 6 and 4: z of its fall with speed (at least 3) | +4.79, +10.23: pass | +5.44, +12.72: pass |
| 3.1: rank correlation with Pe (at most -0.8) | **-0.72: fail** | -0.91: pass |
| 7.1: heat bath, z of the excess (at least 3) | +4.71: pass | +7.42: pass |
| 4.2: whole finished cells | pass | the same numbers: place is the same already |

**How far back the excess reaches.** From v = 0.01 on it sits close behind the front. The slowest front is different.

* *10 to 30 behind,* ramp 10: it is left at v = 0.003 (1.44(0.20) with cold side 6, 1.65(0.12) with 4), is not seen at 0.01 (1.02(0.08), 1.07(0.07)), and is small at 0.1
  (1.08(0.03) with both, z +2.7 and +3.1). Behind the sharper ramp of 3 it is larger: 1.31(0.10) at 0.01 and 1.16(0.04) at 0.1 (z +3.5 and +5.0).
* *30 to 55 behind,* ramp 10 only: the front's bins lie 7 to 38 from the seed line, where a slowly cooled cell holds more. The exit test's log gives front / uniform there as 1.28(0.06) at v = 0.1
  with cold side 6 (z +4.4) and 1.35(0.06) with 4 (z +6.3). At the same place it is 0.98(0.04) and 1.07(0.05); for v from 0.01 to 10 none of the 14 comparisons
  differs from 1 by three errors. These runs exclude an excess above 35% at v = 0.01 and above 21% for v = 0.03 and faster (three standard errors), not a smaller one. At
  these speeds the ratios above 1 of the far zone in `exit_test.log`, and in the upper row of the figure `front_over_uniform.png`, are therefore an effect of the
  control's place, not of the front. No criterion used them.
* *30 to 55 behind at v = 0.003:* here the place is not the reason. With cold side 4 the excess is there at the same place too: 4.61(0.25) against 2.80(0.10) mismatches per
  1,000 tiles, 1.65(0.11) (z +6.7; as committed 1.77(0.10)). With cold side 6 it is 1.23(0.19) (z +1.4; as committed 1.85(0.26)), too uncertain to tell. The gate runner found
  the same numbers with its own program. An earlier version of this record (7f887d7) named no speed when it called the far-zone ratios an effect of the place; that was wrong here.

So the size of the excess at the slowest speed depends on where and when it is read. With the front read from Y = 30 to 68 it is 2.15 against the whole free part and 2.55
at the same place; early on the way, Y = 30 to 37, it is 2.71 and 2.16 on the same runs, and 2.51 and 2.10 on the new runs of Section 5 (cold side 6,
`independent-review/followup_check.log`). **To be quoted as a factor of about 2.1 to 2.7 at v = 0.003**, not as one number. That there is an
excess, and that it falls with the speed, is the same in every reading.

By the plan's own rule the front has an effect of its own only where it differs from the matched cooling. It has one for v up to 0.1 with both cold
sides and at 0.3 with cold side 6 (z +3.6; with cold side 4 z +2.2), and it is an excess.

### 3.3 What decides (part 3): 3.1 FAILS

The rank correlation of front / uniform (near) with Pe is -0.72 over the 12 conditions; the line asks for -0.8 or less. The two conditions with the wide
ramp break the order: 0.83(0.09) at v = 0.01 and 0.97(0.04) at v = 0.1, while other widths at the same Pe give 1.37(0.06) and 1.34(0.02), and
1.06(0.02). So Pe alone does not order these runs. (The program computed Pe with rounding errors, which put conditions of equal Pe in an
accidental order; taken as equal they give -0.75, `same_place.log`. The line fails either way.) A likely reason, seen only afterwards, is that the cell is too short for the wide ramp. New runs with
lines fixed beforehand agree with it (Section 5).

Reported: at speeds up to 0.1 a third to a half of the mismatches behind the front have no partner on their piece of ribbon behind the line (0.50 at v = 0.003, 0.36 at
0.1, cold side 6; after uniform cooling 0.27 and 0.32). Front and control are counted alike: the region from the strip to 36 edge lengths, every ribbon cut
where it leaves the region, the control at time 18.5 / v. A mismatch whose partner lies across that line counts as single in both. Most of the excess over uniform cooling at v = 0.003 is such unpaired mismatches: 14.5(1.8) of 17.9(3.5) with cold side 6, a part of 0.81(0.13), and
13.8(1.2) of 21.1(2.4) with cold side 4, a part of 0.65(0.08). At 0.01 and 0.03 the parts are 1.58(1.03) and 1.03(0.45) with cold side 6 and 1.11(0.32)
and 0.92(0.20) with 4; at 0.1 they are 0.52(0.12) and 0.47(0.09) (`after_the_fact.log`, looked at after the exit test). This is consistent
with an excess that comes from the hot side. It does not tell two ways apart: mismatches that walk in after the place is cold, and more of them left
because the place cooled next to a warmer neighbour.

### 3.4 The order that is left (part 4)

* **4.1 passes** (z +7.0 and +8.3): behind the slowest front the rows 34 to 49 from the seed have drifted less, 0.191(0.026) against 0.999(0.113)
  at v = 1 (cold side 6), and 0.036(0.006) against 0.978(0.114) (cold side 4). Figure `drift_from_the_seed.png`.
* **4.2 passes:** in none of the 32 comparisons does the finished cell of the front hold fewer mismatches by three standard errors; the lowest z is
  -0.9. **Strength of this:** at three standard errors the runs exclude an advantage of the front above 24% in all comparisons, and above 13% for v = 0.3
  and faster. A smaller advantage would not have been seen. **What it compares:** two finished cells after the same
  total time. In that time a place behind the front has been cold for about half as long as a place of the control, and over the other half the control
  loses 4 to 19% of its mismatches (cold side 6) or 17 to 35% (cold side 4; `independent-review/m8_own.log`, part C, v up to 0.1). So 4.2 bounds the
  outcome in practice, not the front's own effect; the direct test of that is 2.3, at equal time since the cold arrived. This is no statement that front and uniform cooling are equal: with cold side 4 the slow
  fronts end worse (after settling 1.26(0.13) against 0.73(0.05) at v = 0.003, z +3.9; 3.29(0.36) against 2.26(0.28) at 0.01, z +3.3; 6.08(0.44) against
  4.83(0.43) at 0.03, z +3.5). Figure `finished_cell.png`.
* **4.3 passes** (z +10.0): at v = 0.003 the cold side 4 leaves 11.8(1.3) mismatches in the cell after settling, the cold side 6 leaves 42.6(2.8).
* The long waves along the front line are not smoother behind the front than after uniform cooling. The first pilots had suggested it.

### 3.5 The best cold temperature (part 5)

**5.1 passes** (z +7.2 for mismatches, +4.1 for drift). At v = 0.01 the finished cell is best with a cold side at beta 3 to 3.5: 27.4(1.7) and 27.1(3.3)
mismatches, against 59.9(4.1) at beta 6. Uniform cooling has its best place there too and does better: 16.1(0.9) at beta 3, where the
front leaves 1.70(0.10) times as many (z +7.6; this comparison was made after the fact). At v = 0.1 the best is near beta 2.5 to 3, about 50 for both.
Figure `cold_side_temperature.png`.

### 3.6 Steady state and breadth (part 6)

**6.1, 6.2, 6.3 pass** at v = 0.1: earlier and later part of the way agree within 15% beyond the errors (largest change beyond the errors 2%), breadths 34 to 145
agree with 55 within 10% beyond the errors (3%), and the longest wave along the line stays below that of the hot tiling (largest 0.367(0.050) against 1.31).
At v = 0.01 there is no steady state, as said in Section 1: the density still falls along the way (later over earlier part 0.76(0.04) near, at breadth 55), and
the narrowest cell holds more (mid zone 13.15(0.75) at breadth 34 against 7.88(0.47) at 55 and 5.05(0.37) at 145). The numbers at v = 0.01
therefore belong to this cell, not to an endless front.

*The two lengths that part 6 leaves alone* were changed by gate G56 (another hand; six lines, all pass within 10% beyond three errors; its record is copied to
`docs/m8/logs/gates/G56.json`), v = 0.1, ramp 10, cold side 6, 40 runs of each kind. Given is the value there over the one of our cell. Pinned strip twice as wide: near
1.033(0.035), mid 1.052(0.063), front / uniform near 1.018(0.042). Taller cell, 15,127 tiles, height 222.5 in place of 137.5: near 1.063(0.030), mid **1.162(0.061)**, front /
uniform near 0.998(0.036). The mid line passes only through its three errors. I read the same runs with my own functions (`taller_cell.py`, log `taller_cell.log`): behind the
front 18.69(0.63) mismatches per 1,000 tiles in the mid zone against 16.09(0.65) (z +2.9), and more at each of four parts of the way (z +1.9 to +2.6); after uniform cooling
16.79(0.62) against 15.00(0.50) (z +2.2). Front / uniform is the same in both cells, near 1.145(0.026) against 1.148(0.032), mid 1.114(0.031) against 1.073(0.037).
So at v = 0.1 the densities themselves may depend on the height, by 6 to 16% at about two to three errors. From cell to cell only the ratios carry over, within 11%.

### 3.7 The other rule, and the slowest front (part 7)

**7.1 passes** (z +4.7): with the heat-bath rule at v = 0.01, 11.77(0.36) just behind the front against 9.19(0.54). The dry run with four runs had not seen it. At v = 0.001 (20
runs, no control): near 7.61(0.26) with cold side 6 and 10.12(0.18) with 4; after settling 25.3(3.2) and 6.4(0.4) mismatches in the cell.

### 3.8 Drift and unavoidable mismatches (part 8)

**8.1 passes:** the bound of the research note, Section 6, holds on every cut piece in all 3320 runs; the largest value is 1.000000, so it is reached. What the drift alone
makes unavoidable is a small part, also of the unpaired ones: at v = 0.003, cold side 6, at least 4.3(0.8) of the 42.6(1.9) mismatches in the region behind the front, of
which 21.2(1.5) are unpaired. The bound leaves room for one more on every piece.

### 3.9 Open points

1. The control is the mean over the whole free part, the front's near zone lies 20 to 68 edge lengths from the seed line. The Independent review has measured what
   that does (Section 3.2): it changes the size of the excess, not its sign. Gate G52 B measures the same by another hand.
2. Whether Pe alone fixes the size of the excess, and not only its order (Section 5).
3. The gates by another hand (G48 to G57) have their pass lines and verdicts in `gates/protocols/m8.md`, not here. Test suite and G47 on the final
   version: `tests_final.log` and `g47.log` in `docs/m8/logs`.
4. All numbers at v = 0.01 and below depend on the height of the cell. A taller cell is needed for a front in its steady state. At v = 0.1 the densities may depend
   on the height too, by 6 to 16% (Section 3.6); the ratios front / uniform do not, within 11%.
5. A linear wave theory without a fitted number (`wave_theory.py`, log `wave_theory.log`) gives the drift behind fast fronts (v = 1 and more, within 2.0 standard
   errors) and fails for v = 0.3 and slower, where the runs keep far more drift. Why is open (research note, Section 5).

## 4. Amendments and changes since the protocol

haidar's rules of 25 December (14:11 UTC): checks are not to be weakened, and a verdict comes with its evidence. This
section lists every change, with its reason and where to see it.

**After the protocol commit (`db804d6`, 25 December 2026, 12:06:04 UTC) and the start of production: no criterion, no limit, no
zone, no number of runs changed.** To check: `git diff db804d6 -- scripts/m8/parts.py scripts/m8/common.py
scripts/m8/production.py` is empty, and in `git diff db804d6 -- scripts/m8/exit_test.py` no line with a criterion is touched. What
was changed:

1. *Reported numbers added to the analysis* (before the analysis was run on production): beside each comparison of 4.2 the
   largest advantage of the front that is not excluded (asked for by the gates thread, 12:46 UTC, and in three standard errors
   after gate G55 C); the criteria in their first version (haidar's rule).
2. *`front.py` refuses numbers given as text or bool* (found by gate G47 line B on its first run, 7 of 8). The production had
   loaded the file before the change. A number gives the same run before and after: gate G52 B makes stored control runs again with
   the new file and must return them digit for digit.
3. *A test of the reading times* (`test_a_run_is_read_at_the_right_times`), because a fault planted by gate G49 (the control read one
   cooling time too early) passed all tests: 15 of 16 faults caught at first, 16 of 16 with the new test.
4. *Gate G47 line G* (a killed and resumed store equals an uninterrupted one) was rewritten after a remark of the gates thread. First form:
   the text said "killed 40 times", the code asked for more than 0 kills; three runs of it had 20, 40 and 19 kills and passed. New form: the
   code goes on, with a fresh store where needed, until it has killed 40 times, and compares every finished store. The new form asks for
   more. Record: `gates/records/G47.json`.
5. *Research note, Section 6:* the sentence that mismatches on a ribbon measure the stiffness is withdrawn (gate G54 C). No criterion
   rested on it.
6. *Wording after the References review* (`brain-map/27-m8-record-crosscheck.md` in the project folder; no criterion, no verdict): that single
   mismatches are "the frozen drift and nothing else" was more than the statement and the numbers carry; the drift forces the smaller part of them.
   The share of single mismatches in the excess is given with its paired error in place of "about as large as". Four wordings of sources corrected.
7. *After the Independent review* (passes; `independent-review/m8/review.md` in the project folder, three of its logs in `docs/m8/logs/independent-review/`; no
   criterion, no verdict): the place-matched ratio is reported beside the committed one (Section 3.2). Section 2 calls 4.2 "the direct test of the
   expectation that a slow front suppresses defects". That is wrong and is left there because the protocol is not edited: 4.2 compares two finished
   cells after equal total time; the direct test is 2.3 (Section 3.4). "Fed from the hot side" is now "consistent with".
8. *The affected criteria with the control at the same place* (asked for by the gates thread for G52 B): both forms stand in Section 3.2. One verdict differs between them:
   3.1 fails as committed and would pass at the same place. The committed form decides: 3.1 stays failed. The same reading showed that the excess in the far zone,
   which the log prints and no criterion uses, comes from the control's place for v = 0.01 and faster. At v = 0.003 with cold side 4 it is real.
9. *After gate G56* (passes, 6 of 6): the numbers of the taller cell and the wider strip in Section 3.6, and the limit in Section 3.9, item 4, that at v = 0.1 only ratios
   carry over from cell to cell. The record had named a dependence on the height for v = 0.01 and below only. No criterion, no verdict.

**Before the protocol commit, after the first dry run on pilot seeds** the criteria below were changed. Some changes made them
easier to meet. That is allowed before production and with other seeds, but a reader should see what it did, so the first versions are
read on the production runs too (end of the log, "FIRST VERSION"; the first dry run is `docs/m8/logs/exit_test_dry1.log`):

| First version | On production | What replaced it, and why |
|---|---|---|
| 2.3 excess at v = 0.03 and 0.01 near **and mid** | does not hold (mid z +1.6, +1.7 at cold side 6; +3.0, +3.5 at 4, the first just under 3) | near only, with v = 0.003 added: the dry run showed the excess clearly only in the first 10 edge lengths |
| 2.4 at v = 1 front and control differ by at most 10% | holds (3.1%, 2.1%) | the ratio must fall from v = 0.003 to 1 by three errors, and be within 5% at v = 10. There is no limit at v = 1 any more |
| 4.2 at v = 0.003 cold side 4 follows the seed better than 6 | holds (z +5.5) | the test of "no suppression" (new); mismatches in place of drift in 4.3 |
| 4.3 cold side 6, v = 0.1: longest wave along the line smaller behind the front | does not hold (z -1.5) | dropped: the dry run did not show it. The claim is withdrawn, not only the line |
| 6.1 same density in the later and the earlier part of the way, both speeds, within 3.5 errors | does not hold (11.9 errors at v = 0.01, near, breadth 145) | v = 0.1 only, within 15% beyond the errors: at v = 0.01 there is no steady state |
| 6.2 breadths within 10% beyond the errors, both speeds | does not hold (v = 0.01, mid, breadth 34) | v = 0.1 only, same reason |
| 7.1 heat bath: excess near **and mid** | does not hold (z +4.7 near, +1.6 mid) | near only, as 2.3 |

Counting the two cold sides of 2.3 and 2.4 as lines, six of nine first versions do not hold and three do. They were expectations that the dry
run had already put in doubt; the text of Sections 3.2 to 3.7 says the same in words.

## 5. Follow-up on criterion 3.1, fixed before its runs

Written 25 December 2026, before the first run of `scripts/m8/followup_pe.py`. Criterion 3.1 failed, and it stays failed: the
follow-up does not replace it.

*What was seen after the fact* (`scripts/m8/after_the_fact.py`, log `after_the_fact.log`). The two conditions with the wide ramp, w = 30,
break the order. A ramp of width w reaches its mirror image once Y + w passes half the height of the cell, 68.75. For w = 30 that is at
Y = 38.75, so most of the readings (Y from 30 to 68) were taken when no hot tiling was left to feed the cold side. That is a mistake in
the design of this part: the cell is too short for w = 30. Read only from Y = 30 to 37, the same runs give a rank correlation of -0.98
over all 12 conditions. But this window was chosen after seeing the data, so it proves nothing by itself.

*The test.* The 12 conditions again with 40 new hot starts and new random numbers, read from Y = 30 to 37 only. Lines, limits and runs are
in the head of the program:

* **F1** the line of 3.1, unchanged: rank correlation of the ratio front / uniform (near) with Pe at most -0.8.
* **F2** conditions of equal Pe and different width agree within three standard errors (five comparisons).

The program was checked before its runs: four production runs, begun again with it, give the same readings digit for digit.

**Result** (25 December 2026, 15:29 UTC; 960 runs, energy recounted and strip in place in all; log `docs/m8/logs/followup_pe.log`, numbers
`followup_pe.json`; program unchanged since its commit `0337fc1`). **Both lines pass. Criterion 3.1 stays failed.**

| Pe | v | w | front / uniform | control at the same place |
|---|---|---|---|---|
| 0.0021 | 0.01 | 3 | 2.49(0.12) | 2.63(0.16) |
| 0.0021 | 0.003 | 10 | 2.51(0.24) | 2.10(0.24) |
| 0.0069 | 0.01 | 10 | 1.49(0.09) | 1.57(0.11) |
| 0.0208 | 0.03 | 10 | 1.51(0.09) | 1.58(0.09) |
| 0.0208 | 0.01 | 30 | 1.60(0.14) | 1.35(0.14) |
| 0.0208 | 0.1 | 3 | 1.39(0.03) | 1.36(0.03) |
| 0.0694 | 0.1 | 10 | 1.21(0.04) | 1.20(0.05) |
| 0.2083 | 0.3 | 10 | 1.07(0.03) | 1.05(0.03) |
| 0.2083 | 0.1 | 30 | 1.08(0.05) | 1.13(0.05) |
| 0.6944 | 1 | 10 | 1.03(0.01) | 1.02(0.01) |
| 2.0833 | 3 | 10 | 1.03(0.01) | 1.01(0.01) |
| 6.9444 | 10 | 10 | 1.01(0.01) | 1.01(0.01) |

* **F1 passes:** rank correlation -0.97 over the 12 conditions (limit -0.8); also -0.97 with the control at the same place.
* **F2 passes:** the largest difference at equal Pe has z = 1.5. How strong that is: differences below 0.80, 0.50, 0.28, 0.42 and 0.17 (in the order of the log)
  would not have been seen.
* With the control at the same place (reported, no line) and errors paired over the hot starts, two of the five pairs differ by z = -2.6 and +2.3
  (`after_the_fact.log`, part 4). So the runs show that Pe **orders** the excess as long as a hot part is left. That Pe alone fixes its size
  is shown only within the limits above, and these two pairs leave a doubt.
* The window is early: at v = 0.01 the front has not reached a steady state there (Section 3.6; remark of the References thread). The lines
  speak about that part of the way.
* The control at the same place does not always raise the ratio in this window (y from 20 to 38): at v = 0.003 it lowers it, 2.10(0.24) against 2.51(0.24).
  The larger ratios of Section 3.2 are for y from 20 to 68.
