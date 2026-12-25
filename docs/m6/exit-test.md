# M6 exit test: protocol and record

Milestone M6 of the master plan (rev 264 to 266): annealing and healing in a clean tiling,
in the four-level model of Tang and Jarić on their periodic cells. Sections 1 and 2 are the
protocol. They, `scripts/m6/parts.py`, `scripts/m6/common.py`, `scripts/m6/production.py` and
`scripts/m6/exit_test.py` were committed before the first production run. Section 3 on is
the record, written afterwards. Anything changed after a result was seen is listed in
Section 4 as an amendment, with the result that prompted it.

Words. A *sweep* is N attempts, N the number of vertices (equal to the number of tiles on a
periodic cell). Time is the sampler's count of attempts. *Healed* means energy 2, the lowest
energy of every cell used here (Tang and Jarić Eqs. 3.3 and 6.6; M5). A *hot start* is the
ideal cell after max(200, N) sweeps at infinite temperature. *Zero temperature* is the
Metropolis rule at beta = infinity: a move is made if it does not raise the energy.

## 1. What was done before the protocol (pilot; not results)

All pilot runs have seeds that begin with `m6/pilot/`; no production run shares a seed with
them. They were made to learn what to measure and how long runs must be. Their numbers are
in the research note (Section 3) and are not results.

1. **Zero-temperature quenches** from hot starts on 29 to 1,364 tiles, 48 to 200 runs each.
   Seen: runs either heal within about 0.5 N sweeps or stay above energy 2 for 20,000 sweeps;
   the share that stays grows with size (15% on 76 tiles, about 60% on 1,364).
2. **Plateaus of five stuck states on 76 tiles**: 8 states at energy 4 or 32 at energy 6,
   none with a lowering flip; a way down exists if the energy may rise by 2.
3. **Holding at one temperature** (beta 2 to 5 and zero temperature, five sizes, 24 to 48
   runs): the temperature with the shortest median time to energy 2 was read off and is the
   table `HEAL_BETA` of `parts.py`.
4. **Cooling schedules** of three kinds on 76, 521, 1,364 tiles (24 to 48 runs), and two
   lengths on 3,571 tiles (24 runs): used to choose the lengths 1/16 to 16 N sweeps.
5. **The temperatures of Tang and Jarić** with 2,000 sweeps each on 76, 521, 3,571 tiles (24
   runs): every run reached energy 2.
6. **Damage** of the ideal cell at beta 0, 1, 2 on three sizes (48 runs), only the amount of
   damage and the share healed were looked at.
7. **Odd mode** on 76 tiles: 400 starts per half-turn image at beta 3, 3.5, 4; decay times
   near 100, 245 and 840 sweeps. Used to choose the range of the readings.
8. **Dry run of the analysis** (`exit_test.py --dry`): the whole script on a tenth of the
   runs, seeds `m6/pilot/dry/...`, to find mistakes in the script before production. Its log
   is kept as `docs/m6/logs/exit_test_dry*.log`.

What the pilot does not fix: no criterion below is a number first seen in a pilot and then
demanded of the production run with a tolerance tighter than the pilot's own scatter. Where
a criterion was informed by the pilot, it says so.

## 2. Protocol

### 2.1 Sampler, clock, outcome

* The compiled sampler of M5 with the general run added in M6 (`FastSampler.run_general`):
  uniform pick over all vertices, Metropolis acceptance unless stated. With its defaults it
  repeats the M5 run move for move (unit test).
* The temperature changes only at the attempt numbers of the schedule, which are whole
  numbers of sweeps fixed in `parts.py`. Readings are taken at attempt numbers fixed in
  `parts.py`.
* The first-passage time of a run is the attempt at which the energy first is 2, counted
  from the start of the schedule (after the damage, where there is one), recorded at the
  flip where it happens. A run that never reaches 2 is *unfinished* and stays in every
  statistic with the length of its wait.
* Every run recounts its energy from scratch at the end (`verify`).
* Success rates: Wilson 95% intervals. Times: quantiles of the Kaplan-Meier curve with a 95%
  interval from 1,000 resamplings of the runs. Means over runs: standard error of
  independent runs. No error bar in M6 comes from inside one chain.
* Zero-temperature references are averages over all lowest tilings of a cell: energy 2 and
  the width W0 of M5 (`zero_temperature.log`): 0.83088, 0.83422, 0.83509, 0.83531, 0.83538
  for 76 to 3,571 tiles.

### 2.2 Parts, runs and criteria

Every condition and its number of runs is in `scripts/m6/parts.py`; 41,424 runs in all.
A line marked **[criterion]** is a pass/fail line of the exit test. Everything else is
reported with its interval and has no pass/fail.

**Part 1. Traps: quench at zero temperature.** Hot start, then 8 N sweeps at zero
temperature. 29, 76, 199, 521, 1,364 tiles: 400 runs; 3,571 tiles: 200.
* 1.1 **[criterion]** Control: all 400 runs on 29 tiles heal (exact listing: no trap there).
* 1.2 **[criterion]** The stuck share on 76 tiles agrees with M5's 3 of 20 (binomial
  p > 0.01).
* 1.3 **[criterion]** (76 tiles) For every stuck run the set of states reached by flips of
  cost 0 is listed completely, so that each is decided: a *trap* if no state of the set has
  a lowering flip. The line passes if every run is decided; the number of traps is the
  result. This is the test the plan asks for on M5's three stuck quenches.
* 1.4 **[criterion]** 76 tiles: every trap has a way down that never stands more than 2
  above the trap's energy (depth 2). Informed by the pilot (five traps).
* 1.5 **[criterion]** (76, 199, 521 tiles) Healed runs end in the two sets of lowest states
  equally often (binomial p > 0.001), and none ends in a lowest state outside both sets. The
  sets are listed by free flips from the ideal cell and from its half-turn image. The same
  counts are reported, without a criterion, for 1,364 and 3,571 tiles.
* Reported: stuck share per size; energies at which runs stop; time and number of accepted
  moves of healed runs and their growth with size (the conjecture of Bodini and co-workers,
  N^1.5 moves, is background); the same listing for every stuck run on 199 tiles with a cap
  of 20,000 states and for the first 40 stuck runs on 521 tiles with a cap of 10,000 (a run
  whose plateau is larger stays undecided).

**Part 2. Odd-mode times on 76 tiles.** 2,000 runs from the ideal cell and 2,000 from its
half-turn image at each of beta = 3, 3.5, 4, read 25 times over 300, 750 and 2,400 sweeps.
Signal: half the difference between the two groups of the set indicator (+1 in set A, -1 in
B, 0 above energy 2), of the two shortest torus quantities, and of the mean index. Decay
time from a weighted line through the logarithm over readings 2 onward where the signal is
above three errors; error from leaving out a twentieth of the runs in turn.
* 2.1 **[criterion]** Set indicator and the two torus quantities give the same time at each
  temperature (within three combined errors).
* 2.2 **[criterion]** The times of the set indicator agree with the References thread's 95,
  241 and 744 sweeps within 20% or three errors, whichever is larger. (Pilot: 100, 245, 840.)
* Reported: slope of ln(time) against beta (2 for a single step of cost 2).

**Part 3. Holding temperature.** Hot start, then one temperature until energy 2, at most
8 N sweeps. Five sizes, beta = 2 (0.5) 5; 200 runs (100 on 3,571 tiles).
* 3.1 **[criterion]** (one line per size) The holding temperature chosen from the pilot has
  a median time within a factor 1.5 of the best measured one.
* Reported: share healed, median and 90% time per temperature and size.

**Part 4. Cooling rate.** Hot start; a schedule from T = 2 or hotter to T = 0.25, of total
length 1/16, 1/4, 1, 4, 16 N sweeps; then 2 N sweeps at zero temperature. Linear in beta
(17 steps of 0.25): 76, 521, 1,364 tiles with 400 runs, 3,571 with 100. Linear in T (15
steps) and geometric in T (21 steps, factor 0.90): 76, 521, 1,364 tiles, 200 runs.
* 4.1 **[criterion]** (one line per size) At the slowest schedule, linear in beta with
  16 N sweeps, the lower end of the 95% interval of the success rate is at least 0.90
  (0.85 on 3,571 tiles, where 100 runs cannot show much more). Informed by the pilot and the
  dry run: 87 of 88 on 521 tiles, 19 of 20 on 3,571. The schedule ends at beta = 4 on every
  size, where the largest cell still holds about five thermal mismatches, so a few runs in
  a hundred are expected to end in a trap; the thresholds were set with that in mind, before
  production.
* 4.2 **[criterion]** (one line per size and kind) The mean number of mismatches left does
  not rise as the schedule gets longer (each value at most the one before plus two combined
  errors).
* Reported: the curves; and on 521 and 1,364 tiles at N sweeps in all, two unevenly spread
  schedules: half of the time at the specific-heat peak (beta 1.5 to 2.5), as the rule of
  Kirkpatrick, Gelatt and Vecchi would have it, against half of the time at the three
  coldest steps. No criterion: this is the test of a constant from a paper against the model.

**Part 5. The published schedule.** The fourteen temperatures of Tang and Jarić, cooling.
2,000 sweeps each: five sizes, 200 runs (100 on 3,571). 22,000 sweeps each (their wait plus
their shortest measurement): 76 and 521 tiles 100 runs, 3,571 tiles 24.
* 5.1 **[criterion]** With 22,000 sweeps each, every run reaches energy 2 (their sentence:
  the lowest energy state "is always obtained").
* 5.2 **[criterion]** With 2,000 sweeps each, the share that reaches energy 2 has a lower
  95% bound of at least 0.9 on every cell. (Pilot: 24 of 24 on three sizes.)
* Reported: share standing at energy 2 when the last step ends.

**Part 6. Damage and healing.** Ideal cell; damage for N sweeps; then the holding
temperature of the size until energy 2, at most 8 N sweeps. Whole cell heated to beta = 0:
five sizes; to beta = 1 and 2: 76, 521, 1,364 tiles. A disc of 10% or 30% of the vertices
heated to beta = 0, the rest at the holding temperature: 521 and 1,364 tiles. 200 runs
(100 on 3,571).
* 6.1 **[criterion]** After full damage the median healing time is reached on all five
  sizes and grows with size.
* 6.2 **[criterion]** Healing after full damage takes as long as healing from a hot start
  at the same temperature (part 3; rank test, p > 0.001 on each size).
* 6.3 **[criterion]** (76, 521, 1,364 tiles) More damage does not heal faster: the median
  for damage at beta = 2 is at most the upper end of the interval for beta = 1, and that
  one at most the upper end for beta = 0.
* Reported: medians with intervals, the exponent of their growth with size (five sizes, the
  holding temperature differs between sizes), accepted moves, the discs.

**Part 7. Second acceptance rule.** Heat bath, 1 / (1 + exp(beta dE)). Zero-temperature
quench on 76 and 521 tiles (400 runs, 16 N sweeps); linear in beta on 521 tiles at 1/4, 1,
4 N sweeps (400 runs); hold on 521 tiles (200 runs, at most 16 N sweeps).
* 7.1 **[criterion]** (76 and 521 tiles) Healed quenches take between one and two times as
  long as with Metropolis (interval of the ratio of medians overlaps [1, 2]): lowering moves
  keep their rate, free moves have half of it.
* Reported: stuck shares and mismatches left under both rules.

**Part 8. Order against time.** 1,364 tiles, hot start, 200 runs each of: quench (6 N
sweeps); hold at the holding temperature (4 N) then zero temperature (2 N); linear in beta
(4 N) then zero temperature (2 N). Read at 0 and at 30 attempt numbers spaced by a constant
factor: energy, width, vertices outside their window (window at the mean), torus
quantities, mean index.
* 8.1 **[criterion]** 'hold': the width of the healed runs at the end equals the average
  over all lowest tilings, W0 = 0.83531(8), within three combined errors.
* 8.2 **[criterion]** (one line per protocol) The odd quantities average to zero over runs
  at every reading (largest deviation below 4 standard errors; about 90 tests per line).
* Reported: the three gauges side by side against time.

### 2.3 What counts as the exit test of the plan

The plan's three items are: the clean tiling returns at the slow schedule, with the
interval of the success rate (4.1); a curve of remaining defects against cooling rate with
error bars (part 4, with 4.2); healing time against size for three sizes or more with
intervals (6.1, on five). The other lines test the method and the points of the M6 brief.

### 2.4 If a line fails

It stays failed in the record. A cause is looked for and written down; a second outcome may
be added beside it, labelled as made after the result.

## 3. Record of the production run (11 December 2026)

Protocol commit `55b1ba2`; production started after it. 41,424 runs, 8.3 core-hours, stored
under `data/m6/runs` (not in git). Log: `logs/exit_test.log`; numbers: `logs/results.json`;
figures: `figures/`. Command: `python scripts/m6/production.py p1 p2 p3 p6 p7 p8 p4 p5`,
then `python scripts/m6/exit_test.py`.

**Result: 41 of 41 lines pass as committed.** (Section 2 has 19 numbered criteria; several
are one line per size or per kind of schedule, which makes 41 printed lines.) No amendment
was made after the protocol commit.

### 3.1 Part 1: traps

| tiles | runs | stuck above energy 2 | share [95%] | stop at energy | healed: median sweeps | healed: mean accepted moves | end set A / B |
|---|---|---|---|---|---|---|---|
| 29 | 400 | 0 | 0.000 [0.000, 0.010] | | 2.7 | 17(1) | 186 / 214 |
| 76 | 400 | 48 | 0.120 [0.092, 0.156] | 4: 29, 6: 19 | 9.5 | 101(2) | 177 / 175 |
| 199 | 400 | 89 | 0.223 [0.184, 0.266] | 4 to 14 | 27.6 | 517(9) | 152 / 159 |
| 521 | 400 | 164 | 0.410 [0.363, 0.459] | 4 to 34 | 80.3 | 2,449(40) | 98 / 138 |
| 1,364 | 400 | 216 | 0.540 [0.491, 0.588] | 4 to 54 | 218.8 | 11,308(179) | 89 / 95 |
| 3,571 | 200 | 130 | 0.650 [0.582, 0.713] | 4 to 66 | 640.9 | 49,570(1,010) | 31 / 39 |

* 1.1 PASS: 400 of 400 on 29 tiles. 1.2 PASS: 48 of 400 against M5's 3 of 20, p = 0.73.
* 1.3 PASS: all 48 stuck runs on 76 tiles are decided, and all 48 are traps. Plateaus: 8
  states at energy 4 (29 runs), 32 states at energy 6 (19 runs).
* 1.4 PASS: 48 of 48 traps have a way down that climbs by 2 at most.
* 1.5 PASS on 76, 199, 521 tiles (p = 0.96, 0.73, 0.011); no healed run on any size ends
  outside the two sets. The 521-tile split, 98 against 138, is the least even; it passes
  the committed bound and is noted here.
* Reported: 199 tiles: 87 of 89 stuck runs are traps, 2 undecided (plateau above 20,000
  states); plateau sizes 112 (energy 4), 1,792 (6), 200 (8), 288 and 6,896 (10), 19,968
  (14). 521 tiles: 19 of the first 40 are traps (all on a plateau of 1,344 states at
  energy 4), 21 undecided. No stuck run on any size had a lowering flip on its plateau.
* Reported: healed runs, five sizes: mean time grows as N^1.082(10) in sweeps (chi-square
  1.3 on 3), mean accepted moves as N^1.606(7) (chi-square 21 on 3: not a single power).

### 3.2 Part 2: odd mode on 76 tiles

| beta | set indicator | torus (1,0) | torus (0,1) | mean index | References thread |
|---|---|---|---|---|---|
| 3 | 102(6) | 103(5) | 101(6) | 106(8) | 95 |
| 3.5 | 254(10) | 259(11) | 252(10) | 256(12) | 241 |
| 4 | 663(35) | 658(35) | 662(41) | 639(36) | 744 |

Sweeps; 2,000 starts in each half-turn image. 2.1 PASS (largest difference 0.4 errors; the
quantities share their chains, so this is a loose test). 2.2 PASS. Slope of ln(time)
against beta: 1.87(8). Amplitudes: set indicator 0.88 to 1.00, torus quantities 0.60 to
0.64, mean index 0.012 to 0.014.

### 3.3 Part 3: holding temperature

Median sweeps to energy 2 (share healed within 8 N sweeps where below 1):

| beta | 76 | 199 | 521 | 1,364 | 3,571 |
|---|---|---|---|---|---|
| 2 | 12.5 | 68.1 | none (5/200) | none (0/200) | none (0/100) |
| 2.5 | 11.2 | 42.9 | 251 | none (0/200) | none (0/100) |
| 3 | **10.2** (199/200) | **36.4** | 127 | 1,058 | none (0/100) |
| 3.5 | 10.5 | 32.7 | **125** | **346** | 3,955 (99/100) |
| 4 | 11.0 (184/200) | 31.3 (197/200) | 108 | 387 | **1,156** |
| 4.5 | 10.7 (175/200) | 33.6 (185/200) | 110 (194/200) | 411 | 1,316 |
| 5 | 10.2 (172/200) | 31.0 (172/200) | 115 (173/200) | 561 (193/200) | 1,857 |

Bold: the holding temperature chosen from the pilot. 3.1 PASS on all five sizes (ratios to
the best median 1.00, 1.17, 1.15, 1.00, 1.00). The median hides the cold side's cost, which
is in the tail: the time by which nine runs in ten have healed is 29, 27, 425, not reached,
not reached sweeps on 76 tiles at beta 3, 3.5, 4, 4.5, 5 (log for all sizes).

### 3.4 Part 4: cooling rate

Linear in beta, then 2 N sweeps at zero temperature. Mean mismatches left above 2 / share
healed:

| length (N sweeps) | 76 | 521 | 1,364 | 3,571 |
|---|---|---|---|---|
| 1/16 | 0.300(46) / 0.890 | 1.45(16) / 0.680 | 3.19(30) / 0.575 | 6.98(92) / 0.41 |
| 1/4 | 0.225(37) / 0.907 | 0.340(50) / 0.875 | 0.500(64) / 0.835 | 0.340(86) / 0.85 |
| 1 | 0.020(10) / 0.990 | 0.050(16) / 0.975 | 0.060(18) / 0.973 | 0.060(34) / 0.97 |
| 4 | 0.005(5) / 0.998 | 0.010(7) / 0.995 | 0.000 / 1.000 | 0.020(20) / 0.99 |
| 16 | 0.000 / 1.000 | 0.000 / 1.000 | 0.015(9) / 0.993 | 0.000 / 1.00 |

* 4.1 PASS: 400/400 [0.990, 1.000], 400/400 [0.990, 1.000], 397/400 [0.978, 0.997],
  100/100 [0.963, 1.000] on 76, 521, 1,364, 3,571 tiles.
* 4.2 PASS for all ten curves (linear in beta on four sizes, linear in T and geometric in
  T on three; tables in the log). Linear in T is the weakest kind at equal length (1,364
  tiles, 4 N sweeps: 186 of 200 healed against 400 of 400 and 198 of 200).
* Reported, N sweeps in all: half of the time at the specific-heat peak against half at the
  three coldest steps against evenly spread: healed 396, 388, 390 of 400 on 521 tiles and
  384, 393, 389 of 400 on 1,364 tiles. No difference beyond two standard errors, and the
  two sizes point in opposite directions.

### 3.5 Part 5: the published schedule

| tiles | sweeps per step | reached energy 2 at some attempt | at energy 2 when the beta = 4 step ends | mean excess there |
|---|---|---|---|---|
| 76 | 2,000 | 200/200 | 196/200 | 0.04 |
| 199 | 2,000 | 200/200 | 192/200 | 0.08 |
| 521 | 2,000 | 200/200 | 153/200 | 0.54 |
| 1,364 | 2,000 | 200/200 | 65/200 | 2.26 |
| 3,571 | 2,000 | 99/100 [0.946, 0.998] | 4/100 | 6.76 |
| 76 | 22,000 | 100/100 | 99/100 | 0.02 |
| 521 | 22,000 | 100/100 | 77/100 | 0.54 |
| 3,571 | 22,000 | 24/24 | 2/24 | 6.33 |

5.1 PASS, 5.2 PASS. Both criteria are about *reaching* energy 2, as committed. The last two
columns show what the criteria do not: at beta = 4 a large cell reaches energy 2 and leaves
it again.

### 3.6 Part 6: damage and healing

| damage | 76 | 199 | 521 | 1,364 | 3,571 |
|---|---|---|---|---|---|
| whole cell, beta 0 | 11.6 [10.4, 12.7] | 32.0 [29.7, 35.6] | 125 [112, 139] | 398 [358, 420] | 1,167 [1,042, 1,303] |
| whole cell, beta 1 | 4.7 [3.9, 5.4] | | 81.0 [70.2, 89.5] | 296 [263, 322] | |
| whole cell, beta 2 | 0.5 [0.1, 0.9] | | 49.8 [43.0, 56.6] | 216 [201, 240] | |
| disc of 10%, beta 0 | | | 46.3 [40.1, 55.1] | 175 [156, 193] | |
| disc of 30%, beta 0 | | | 75.1 [68.7, 83.0] | 252 [237, 268] | |

Median healing time in sweeps with its 95% interval. All runs healed within 8 N sweeps but
one (76 tiles). 6.1 PASS. 6.2 PASS (smallest p = 0.148). 6.3 PASS on the three sizes.
Reported: median after full damage grows as N^1.227(17) (chi-square 10.8 on 3; the holding
temperature differs between sizes, so this is not one law), accepted moves as N^1.600(17).

### 3.7 Part 7: heat bath

| | heat bath | Metropolis |
|---|---|---|
| quench, 76 tiles: stuck | 62/400 | 48/400 (difference 1.4 errors) |
| quench, 76 tiles: median time of healed runs | 13.2 | 9.5, ratio 1.39 [1.26, 1.55] |
| quench, 521 tiles: stuck | 166/400 | 164/400 |
| quench, 521 tiles: median time of healed runs | 141.4 | 80.3, ratio 1.76 [1.61, 1.92] |
| 521 tiles, linear in beta, N/4, N, 4 N sweeps: healed | 303, 383, 397 of 400 | 350, 390, 398 of 400 |
| 521 tiles held at beta 3.5: median | 183 [168, 217] | 125 [110, 139] |

7.1 PASS on both sizes.

### 3.8 Part 8: order against time (1,364 tiles)

8.1 PASS: healed runs after 'hold' have width 0.83528(3) against W0 = 0.83531(8), -0.4
errors. Healed runs of the other two protocols: 0.83521(4) (quench, 100 runs) and
0.83530(4) (cool, 199 runs). 8.2 PASS three times (largest deviation 2.4, 2.7, 2.7
standard errors). Healed runs keep 9.4(4), 9.7(4), 10.5(5) vertices outside the window
placed at the mean: the lowest tilings are not the ideal tiling. Quenches as a whole end
with 4.0(5) mismatches above 2, width 0.0105(14) above W0 and 48(3) vertices outside.

### 3.9 Readings made after the exit test (no criteria; `scripts/m6/after_the_fact.py`)

1. **Escape from traps against the odd-mode time.** Runs of part 3 still above energy 2
   after 60 sweeps (76 tiles) or 150 sweeps (199 tiles) wait further with a time constant
   of 107(28), 152(38), 891(238), 2,594(1,059), 5,398(3,116) sweeps at beta 3 to 5 on 76
   tiles and 111(34), 225(44), 502(86), 1,764(405), 4,297(1,296) on 199. The odd-mode
   times of part 2 are 102(6), 254(10), 663(35). Same order, same growth by about exp(2)
   per unit of beta.
2. **Thermal mismatches at beta = 4 come as independent pairs.** The share of runs standing
   at energy 2 when the published schedule ends equals exp(-excess/2) on every cell: 0.980
   against 0.980, 0.960 / 0.961, 0.765 / 0.763, 0.325 / 0.323, 0.040 / 0.034.
3. **Accepted moves of healed quenches.** Local exponent between neighbouring sizes: 1.83,
   1.70, 1.62, 1.59, 1.54 (29 to 3,571 tiles): falling towards the 1.5 of Bodini and
   co-workers, not settled at it. Only healed runs are counted, and their share falls with
   size.
4. `scripts/m6/trap_anatomy.py`: in none of the trap states on 76 tiles does a hexagon whose
   flip is forbidden by the four index levels touch a mismatch (0 forbidden hexagons in
   the final states of all 48 stuck runs). The traps are not held by the index rule.

6. **Local cause of the traps** (References cross-check, note 20, A1; not rerun here): a
   trap holds a pair of mismatches of opposite sides on one ribbon, each in its own worm,
   the worms not joined.

7. **Independent review of M6** (`/mnt/project-files/independent-review/m6/review.md`; own
   tiling, flips, energy and state names): PASS. End sets: 12,000 further quenches on 521
   tiles, 1,881 same image against 1,875 opposite with N sweeps of scrambling (share 0.487
   opposite with 8 N): item 5 is chance. Traps: 65 stuck runs, every one a closed plateau
   of 8 or 32 states of depth exactly 2. Odd-mode times by another route (autocorrelation
   in equilibrium): 98(4), 253(3), 688(7) sweeps at beta 3, 3.5, 4, slope 1.95, against
   102(6), 254(10), 663(35) here; the slope 1.87(8) of part 2 lies within the spread
   between the two methods and is not a physical correction to 2. The decay-time fit of part 2 returns the exact times on
   the exact 29-tile curves.

### 3.10 An incident during production

While production was still running part 4, the exit-test script was started on parts 3, 6
and 7. Its part 7 reads part 4, and the script runs whatever it does not find stored, so
for some minutes two programs ran the same part-4 conditions and both appended to the
store. It was stopped by hand. 4,030 runs were stored twice; all 4,030 pairs are identical
in every stored number except the wall-clock seconds. The loader keeps one line per seed,
so every condition has exactly its planned number of runs (41,424 in all). No result
depends on it; it is an unplanned test that a run is fixed by its seed.

5. **The uneven end sets on 521 tiles, followed up with new seeds** (`after_the_fact.py
   sets memory`). 1,200 more quenches scrambled from the ideal cell: healed runs end in A /
   B 337 / 389. 1,200 scrambled from the half-turn image: 379 / 346. Together 716 / 735:
   even. But counted as "same image as the start" against "the other image", with the
   production runs added: 781 against 906, three standard errors, in the direction *away*
   from the start. A direct test finds no memory: the odd torus quantities of 4,000 runs
   from the ideal cell average +0.006(11), +0.014(11), +0.014(11) and +0.007(11),
   -0.010(11), -0.022(11) after N/4, N, 4 N sweeps at beta = 0 (start: +0.97, +1.00). This
   count was put together after seeing the numbers, so three standard errors overstate it.
   It was left open and handed to the reviewers; the hot start of M6 is max(200, N) sweeps.
   **Closed as chance** by the References cross-check (brain-map note 20, C1; M6's
   protocol and `which_set`, new seeds): 10,000 quenches, 6,195 healed, same image as the
   start 3,163, the other 3,032. All runs together: 3,944 same against 3,938 opposite.
   The Independent review, 12,000 further quenches: 1,881 same against 1,875 opposite
   after N sweeps of scrambling, 1,868 against 1,774 after 8 N.

## 4. Amendments

None after the protocol commit. Changes made before it (thresholds of 4.1 after the dry
run, 1.3 restricted to 76 tiles, caps of the plateau listing, the like-for-like length of
the heat-bath schedules) are described in Section 2 and in the commit message of `55b1ba2`.

Known weak points, for the reviewers:

* 4.1's thresholds were set after seeing the dry run (pilot seeds). The production numbers
  would also pass the first thresholds (0.95 on three sizes, 0.90 on the largest).
* 5.1 and 5.2 test "reaches energy 2", which is the weaker reading of the paper's sentence.
* 2.1, 2.2, 4.2, 6.3 and 7.1 are one-sided or overlap tests with little power: checks of
  consistency, not measurements (Independent review). 2.2 is judged against another
  thread's number with a margin of 20%.
* 2.1 compares quantities measured on the same runs.
* The 521-tile end-set split (98 / 138, p = 0.011) passes a bound of 0.001 chosen for three
  tests. Followed up in 3.9 item 5 and closed as chance after 10,000 more runs by the
  References cross-check.
* The errors of the zero-temperature widths (`W0_ERROR` in `parts.py`, 0.00004 to 0.00008)
  are not M5's statistical errors (0.00001 to 0.00002). They are an allowance set here
  before production for the scatter between the independent measurements of W0 (M5's
  runs and the References thread's; 0.83531 to 0.83534 on 1,364 tiles). Line 8.1 passes
  with either.
* The trap listing is complete only on 76 tiles; on 199 two runs and on 521 twenty-one of
  forty are undecided.

**23 December 2026, after the acceptance gates.** No line and no value of this record
changes. Gate G25 tested every analysis of this record on synthetic data drawn from the model
the analysis assumes (`gates/records/G25_systematics.md`); the remade runs repeat the logs.
Notes for whoever quotes these numbers:

* Small biases of the estimators, all below 0.4 of the quoted error: the odd-mode times of
  part 2 read 0.9, 0.8 and 1.5% high at beta 3, 3.5, 4; the mean escape time from a trap
  reads 7 to 8% high where few escapes are seen (199 tiles at beta 5, 76 tiles at beta 4),
  its median is right; a 90% time reads about 1% low and its 95% interval holds the truth in
  93% of the sets.
* Four 90% times of part 3 come from runs shorter than twice the value, where a quantile
  reads low (measured: -4.4% for a median with runs of 1.5 times its length): 76 tiles at
  beta 4 (425 sweeps, runs of 608, upper end of the interval not reached), 199 tiles at beta
  4.5 (1,043, runs of 1,592, upper end not reached), 521 tiles at beta 4.5 (2,529, runs of
  4,168), 1,364 tiles at beta 5 (7,866, runs of 10,912).
* Means over few events. 84 of the 137 published means of M6 and M7 ("mismatches left" and
  the like) rest on fewer than 20 events, and 13 on none, printed as 0 with error 0. For
  those the standard error is not an interval: table 3 of the G25 record gives the exact
  68.27% and 95.45% intervals and, for no event in n runs, the upper limits. Example: 1 event
  in 400 runs is printed 0.0050(50); the exact 95.45% interval is 0.0001 to 0.0284.
* Slope of ln(odd time) against beta, 1.85(7) over beta 3 to 4: a barrier of 2 gives slope 2
  only in the limit of low temperature; at beta 3 to 4 on 76 tiles the correction is of the
  size seen (the share of the first excited level is 0.15 at beta 3). Gate G36 records the
  local slopes at lower temperature.
* Shares of stuck and healed runs: the Wilson intervals hold the truth in 93 to 96% of the
  sets where they claim 95%.

## 5. Every line that differs from its first form (25 December 2026)

Asked for by the audit of past checks of 25 December 2026; found by comparing Sections 1 and 2 and `scripts/m6` with the protocol commit 55b1ba2.
**Looser** means that a result could pass now that would have failed before.

| Line | First form | Present form | Looser? | Why, and what had been seen |
|---|---|---|---|---|
| 4.1 on 76, 521, 1,364 tiles | lower end of the interval at least 0.95 | at least 0.90 | **yes** | Changed after the dry run, before the protocol. The first dry log (in 55b1ba2) shows all four lines failing in the first form: with 40 and 20 runs even 40 of 40 gives only 0.912. **The production data pass the first form too: 0.990, 0.990, 0.978** |
| 4.1 on 3,571 tiles | at least 0.90 | at least 0.85 | **yes** | As above. **Production: 0.963, passes the first form** |
| 1.3 | trap listing wanted on more than one size | 76 tiles only; 199 and 521 reported | **yes** in scope | Changed before the protocol: on larger cells the plateaus are too large to list. 2 of 89 and 21 of 40 runs stay undecided there. The exact first wording is not in the history |
| Heat-bath schedules (part 7, no line) | other lengths | the same lengths as with Metropolis | no | Before the protocol; first form not in the history |
| All other lines | as committed in 55b1ba2 | the same | no | `exit_test.py` and `parts.py` have not changed since |

Two corrections to Section 4. It says that the changes made before the protocol are described "in the commit message of `55b1ba2`"; that
message does not mention them. And the dry-run log in `logs/` is the one made again on 22 December with the present limits (38 of 41); the
first one, with the first limits (36 of 41), is in the history at 55b1ba2.

**Unit tests.** "217 in all" had no log. The tests were run again on commit 1ec73c9, the version of this record: 217 passed, none skipped, every
test named in `logs/unit_tests.log`.

### 5.1 How small a difference the "equal" lines could see

Asked for by the same audit. No line, limit or verdict changes. The last column is the true difference that would have failed the line in four
runs out of five; in brackets, in one run out of two. Script `scripts/visible_difference.py`, log `logs/visible_difference.log`. The runs of 6.2
and 8.2 were made again from their seeds (2,400 runs): the smallest p of 6.2 is again 0.148, and part 8 repeats the committed log digit for digit.

| Line | Measured | Smallest visible difference |
|---|---|---|
| 1.1 all quenches on 29 tiles heal | 400 of 400 | a stuck share of 0.4% (0.2%) |
| **1.2 stuck share on 76 tiles against M5's 3 of 20** | 12.0% against 15% | **a share of 42% (33%) or more in M5's runs; no smaller share, not even zero, could have failed it** |
| 1.5 both end sets equally often, 76, 199, 521 tiles | p = 0.96, 0.73, 0.011 | a split of 61 to 39, 62 to 38, 63 to 37 (59 to 41, 59 to 41, 61 to 39) |
| 2.1 three odd quantities, one decay time | 0.4 errors | below 30%, 23%, 31% at beta 3, 3.5, 4 (24%, 18%, 24%) |
| 2.2 decay times against the References thread | 7%, 5%, 11% apart | 25%, 24%, 24% (20% each) |
| 6.2 healing after damage and from a hot start | smallest p = 0.148 | times longer by 24 to 40%, by size (20 to 29%) |
| 8.1 final width against W0 | -0.00003 | 0.00033 (0.00026), or 0.03% of what the hot start has above W0 |
| 8.2 odd quantities average to zero | at most 2.7 errors | 0.22 to 0.26 for the torus quantities (0.18 to 0.21), where the ideal cell has 0.97 |

So 1.2 is a check that nothing is badly wrong, not evidence that the two shares are equal; 2.1, 2.2, 6.2 and 8.2 show equality only to
about a quarter. 1.1 and 8.1 are sharp. The one-sided lines (3.1, 4.2, 6.3, 7.1) ask for something else and are not in the table; Section 4 says
what little power 4.2, 6.3 and 7.1 have.
