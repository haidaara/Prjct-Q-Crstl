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
