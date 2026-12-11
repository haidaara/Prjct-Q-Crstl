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
