# M5 exit test: protocol and record

Milestone M5 of the master plan (rev 260): equilibrium validation against Tang and Jarić,
PRB 41, 4524 (1990). Sections 1 and 2 are the protocol. They, `scripts/m5/targets.py`,
`scripts/m5/production.py` and `scripts/m5/exit_test.py` were committed before the first
production chain was run. Section 3 on is the record, written afterwards. Anything changed
after a result was seen is listed in Section 4 as an amendment, with the result that prompted it.

## 1. What was settled before the protocol (and is not a result of it)

These were done first because the plan made them conditions for any production run.

1. **Compiled sampler.** `src/sampler/fast` is a second implementation of the four-level
   model on periodic cells (graph of vertices, energy counted from tile angles). It was compared
   with the M1 core and the M3 energy on every move of every state of the 11- and 29-tile cells
   while it was being written. That comparison is repeated as part 1 of the exit test.
2. **Windowed correlation time.** The low reading found in M4 is a cut of the sum while a slow
   tail is still above the noise (Wolff's window on the *exact* autocorrelation function of
   the 36-tile patch gives 1.96 for 100,000 sweeps against the exact 2.08). A tail step was added
   to `tau_int`. `scripts/m5/error_tools.py`, part A, is its test on eight fixtures with exact
   answers.
3. **Fallback of blocking.** A series without a plateau now reports the largest level of 32
   blocks or more (before: of any level).
4. **Plateau rule on real chains.** `scripts/m5/error_tools.py`, part B: 200 chains per fixture
   and length. Result used below: at 3,000 correlation times the plateau is found in 90 to 97%
   of the runs for quantities that are even under the half turn, and where it is found the
   error bar is right (rms z 0.98 to 1.10).
5. **Exploration** (11 December, not a record run): correlation times of the energy, the width
   and the three longest waves on the five cells at beta = 0 to 3, to choose run lengths. It
   showed 0.03 to 0.13 sweeps per tile for the slowest wave. These chains are not used in any
   result. Rough energies were seen in passing (for example 0.157 per tile on 1,364 tiles after
   2,000 sweeps at beta = 1); no criterion below was set from them.

## 2. Protocol

### 2.1 Runs

* **Cells.** The five basic cells of Tang and Jarić (76, 199, 521, 1,364, 3,571 tiles) at
  their fourteen temperatures beta = 0 (0.25) 2.5, 3, 3.5, 4; the 3,571-tile cell is not run
  at beta = 4 (cost). The cells of 304, 684 and 796 tiles at beta = 1 only (their Fig. 17).
  The 29-tile cell at the same fourteen temperatures and at beta = 5 and 6, energy only.
* **Pilot** (`production.py times`). One chain per cell and temperature, 8,000 readings, read again more
  closely if the slowest time comes out below two reading intervals. It
  measures the integrated correlation time of the energy, the width W2 and the six longest
  waves (power of the interpolated surface, M2's estimator) with the repaired window. The
  largest of these is the *slowest time* of the point. All of them are even under the half
  turn. Written to `docs/m5/logs/times.json`. Pilot chains are not used in any result.
* **Production** (`production.py scan`). Eight chains per point: two from the ideal cell, two
  from its half-turn image, four from a random tiling (ten slowest times at beta = 0 first).
  Each discards 30 slowest times (at least 2,000 sweeps, the figure of Tang and Jarić), then
  takes 10,000 readings a quarter of a slowest time apart: 2,500 slowest times per chain. At
  beta = 3.5 and 4 on 1,364 and 3,571 tiles: 4,000 readings (1,000 slowest times).
* **Sampler.** The compiled sampler: uniform pick over all vertices, Metropolis acceptance
  (Tang and Jarić Eq. 6.1); one sweep is one attempt per vertex.

### 2.2 From chains to numbers

* A chain's own error: `mean_with_error` (blocking with a two-sided plateau, and the windowed
  sum; the larger of the two).
* A point's value: the mean of the eight chain means. Its error: the larger of the scatter of
  the eight means divided by sqrt(8) and the error from the chains' own errors.
* A point is *trusted* for a quantity if at least six of its eight series have a plateau and a
  closed window. (With the miss rate of 3 to 10% of Section 1.4 a sound point fails this less
  than once in fifty.) A point that is not trusted is listed and not quoted; its chains are
  made longer.
* Specific heat: beta squared times the variance of the total energy over the number of tiles,
  jackknife over 32 blocks per chain, then combined as above.
* Width: W2 of Tang and Jarić's Eq. 2.30 with the strain of the cell taken out. Where they
  plot the growth with size (Figs. 20 to 22) they subtract the zero-temperature value
  (p. 4541); here the width of the ideal cell of the same size is subtracted.
* Stiffness from a wave: K = 2 A / (q squared times the mean power).
* Fits: weighted least squares; chi-square and its probability are reported with every fit.

### 2.3 Parts and criteria

Every criterion is in `scripts/m5/exit_test.py`; the published numbers and their errors are in
`scripts/m5/targets.py`. Numbers read off a figure were read at 500 dpi with the frame located
in pixels, and the reading was checked against the derivative of the printed fits.

1. **Compiled sampler against exact tables.** Every move of all 20 and 13,888 states equal to
   the M1 core with the M3 energy. Histograms of visited states on both cells at beta = 0.5, 1,
   2, 3, from the ideal start and from its image, readings five exact relaxation times apart:
   every chi-square probability above 0.001, at most three of sixteen below 0.05.
2. **The 76-tile cell move by move.** 20,000 attempts at each of beta = 1, 0 and 3 are
   mirrored one by one in a state kept by the M1 core: same state, same energy after every
   attempt, with moves across the seam of the cell among them. The lowest energy is 2: the
   ideal cell, and 20 quenches to zero temperature that never go below it.
3. **29-tile cell at full precision.** Energy and specific heat against the exact values at
   sixteen temperatures (rms z below 1.5, largest below 3.5); the two targets named in the
   plan (0.146506 and 0.11989 at beta = 1) within 3 standard errors; the entropy difference
   ln(13888/32)/29 = 0.2094 from the integral of the measured energy above the lowest level.
4. **beta = 1 on eight cells** against Fig. 17: each within two combined errors (their bar
   0.001, reading error 0.0005, ours). The two lines of equal strain parallel within 3
   standard errors, the intercept larger at larger strain. Infinite size and zero strain:
   common slope from the two lines, taken off each basic cell, then a fit against the strain
   of the cell. The form quadratic in the strain is the one quoted (a phase without locking
   has a free energy quadratic in the strain); the linear form and a plain line in 1/N through
   the three largest cells are given beside it as the spread between estimators. Criterion:
   within 0.001 plus two standard errors of 0.1600.
5. **Against temperature.** At each temperature a straight line in 1/N through the cells of
   199 to 3,571 tiles gives the energy at infinite size (along this family the strain falls as
   1/N too, so the line removes both). Within 0.0015 of Eq. 6.12 (beta < 1) or Eq. 6.11 at
   each of the twelve temperatures from 0 to 3; beta = 3.5 and 4 are reported without a
   criterion. Specific heat of the largest cell within two combined errors of each point of
   Fig. 19. Entropy at infinite temperature from the integral of the energy at infinite size:
   within two combined errors of 0.393(2).
6. **Phason fluctuations.** Slope of W2 minus the ideal width against ln N over the five cells.
   At beta = 0: within two combined errors of 1/(2 pi K), K = 0.740(32). At every temperature
   up to 3.5: slope times exp(2 beta) within two combined errors of the point of Fig. 22.
   Reported without criterion: the slope without the subtraction and from the three largest
   cells, K from the longest waves, and how many standard errors the slope stands above zero
   at beta = 2.5, 3, 3.5 and 4 (the range where Strandburg and Dressel report an ordered phase).
7. **Equilibrium.** Chains from the lowest energy against chains from a random tiling, energy
   and width, at every point: rms z below 1.3, largest below 4. Every quoted point trusted for
   the energy, the width and the longest wave. The eight chains agree within their own errors
   (Q below 0.01 at no more than 3 points). Independent readings n / (2 tau_int) summed over
   the chains: at least 5,000 for the energy and for the longest wave (2,000 for the reduced
   runs). This is the floor that the plan left to the design step. The mean vertex index, odd
   under the half turn, is reported for the 76- and 199-tile cells at beta of 2 and more as a
   diagnostic, not as a condition (plan, M5).

Not part of the pass/fail lines, reported in the research note: the energy in rings of the
fixed-outline patch of 4,406 tiles (`scripts/m5/ring_profile.py`), and the search for an odd
quantity that follows the two sets of lowest states (`scripts/m5/odd_quantity.py`).

### 2.4 What would count as failure

A failed line stays failed in the record. A point that is not trusted is rerun longer with
new seeds added to the old chains, and both the first and the second outcome are recorded.
No target, tolerance, seed or run length is changed after a production chain has been seen,
except as an amendment in Section 4.

## 3. Record (11 December 2026)

Logs: `docs/m5/logs/exit_test.log` (and `.json`), `error_tools.log`, `times.json`,
`odd_quantity.log`, `ring_profile.log`, `rerun_untrusted.log`, `low_temperature.log`,
`zero_temperature.log`,
`unit_tests.log`. The chains themselves (576 of the scan, 128 of the 29-tile cell, 16 of the
rerun; about 3 GB) are in `data/m5/chains`, which is not in git; every script rebuilds a
missing chain from its seed.

**Headline: 38 of 40 lines of the exit test pass as committed. Two lines failed and stay
failed.** The error-tool calibration, which is a condition and not a part of the exit test,
passes 6 of its 8 lines with the final tool.

### 3.1 Parts 1 to 3: the sampler against exact answers (13 of 13)

* Part 1. The compiled sampler makes the same moves as the M1 core with the M3 energy from
  all 20 states of the 11-tile cell (68 moves) and all 13,888 states of the 29-tile cell
  (116,656 moves). Sixteen histograms of visited states against the exact weights: smallest
  probability 0.068, none below 0.05.
* Part 2. On the 76-tile cell 60,000 attempts at beta = 1, 0 and 3 were mirrored one by one in
  a state moved by the M1 core: same state and energy after every attempt (10,425 accepted
  moves, 3,523 of them across the seam of the cell). The lowest energy is 2: 20 quenches from
  random tilings ended at 2 (17 times), 4 (twice) and 6 (once) after 5,000 sweeps at zero
  temperature, never below 2. (The three that stopped above 2 are a note for M6.)
* Part 3. 29-tile cell at sixteen temperatures: energy rms z 0.91 (largest 2.19), specific
  heat rms z 0.74 (largest 1.32). At beta = 1: e = 0.146526(48) against 0.146506, c =
  0.11989(14) against 0.11989. Entropy difference from the measured energies 0.20946(4)
  against 0.20943 for the same sum over exact energies and 0.20942 exactly.

### 3.2 Part 4: beta = 1 on eight cells (11 of 11)

| tiles | this work | Fig. 17 | difference |
|------:|----------:|--------:|-----------:|
| 76 | 0.14642(26) | 0.1462 | +0.0002 |
| 199 | 0.15374(19) | 0.1542 | -0.0005 |
| 304 | 0.16039(15) | 0.1600 | +0.0004 |
| 521 | 0.15760(11) | 0.1574 | +0.0002 |
| 684 | 0.16279(9) | 0.1630 | -0.0002 |
| 796 | 0.15905(9) | 0.1596 | -0.0006 |
| 1,364 | 0.15925(5) | 0.1590 | +0.0003 |
| 3,571 | 0.15974(3) | 0.1597 | +0.0000 |

Allowed: 0.0022 to 0.0023 each. Lines of equal strain: slopes -1.398(23) and -1.410(55)
(figure: about -1.45), common slope -1.400(21) with chi-square 0.9 on 2; the intercept is
higher by 0.0041 at the larger strain. Infinite size and zero strain: 0.16016(2) with the
form quadratic in the strain (chi-square 5.7 on 3, p = 0.13); linear in the strain 0.16004(3)
(chi-square 25 on 3: rejected by the data); line in 1/N through the three largest cells
0.16010(4). Published: 0.1600. The spread between estimators (0.0001) is larger than the
statistical error and is the error to quote: **e(beta = 1) = 0.1601(1)**.

### 3.3 Part 5: against temperature (4 of 4)

Energy at infinite size against the published fits: largest difference -0.0006 (at beta = 3)
against the allowed 0.0015. (The published error of the energy is 0.0005, so the differences
at beta = 3 and 3.5 are 1.2 and 1.4 published errors: not a disagreement.) To be said plainly: from beta = 1.75 on the straight line in 1/N
does not describe the four cells (chi-square 63 to 1,540 on 2), so the statistical error of
the extrapolated value there means nothing; the differences from the published fit are of one
sign from beta = 1.5 on (-0.0002 to -0.0006, and -0.0007 at 3.5 and 4, where no criterion was
set). In relative terms our energy is 5% below Eq. 6.11 at beta = 3 and 15% below at 3.5.
Specific heat of the largest cell against the thirteen points of Fig. 19: all within two
combined errors (closest to the limit: beta = 4, -0.0115 of 0.0117, measured on 1,364 tiles).
Largest value on the grid 0.2649(13) at beta = 2 (their fit: 0.268 at 1.91). Entropy at
infinite temperature 0.3914 against 0.393(2); the error of our number is the error of the
integration and of the size extrapolation at low temperature, not the printed statistical one,
and was not estimated. Until it is, the two numbers are consistent, not a confirmation.

### 3.4 Part 6: phason fluctuations (2 of 3)

* Passed: at beta = 0 the slope of the width (ideal width taken out) against ln N is
  0.2062(5), that is K = 0.772, against 1/(2 pi K) = 0.2151(93) for K = 0.740(32). The
  stiffness from the longest wave of the largest cell is 0.739(5), and all 30 waves of the five
  cells give 0.70 to 0.78.
* **Failed: slope times exp(2 beta) against Fig. 22.** Inside two combined errors up to
  beta = 1.5, below the figure from 1.75 on (1.75: -0.095 of an allowed 0.073; 2: -0.114 of
  0.102; 2.25: -0.238 of 0.142; 2.5: -0.228 of 0.181; 3: -0.650 of 0.600; 3.5: -1.345 of
  0.801). The straight line in ln N does not describe the five cells at any temperature
  (chi-square 29 to 7,200 on 3). The estimator fixed beforehand uses all five cells; from the
  three largest (reported beside it, without a criterion) the product is 0.70, 0.78, 0.85,
  0.86, 0.77 at beta = 1.75, 2, 2.25, 2.5, 3, inside the allowed band there, and 0.2 at 3.5,
  outside it. Section 3.7 gives what was found about the cause.
* Passed: every width comes from chains with a plateau.
* Reported: at beta = 2.5 and 3 the width grows with the size (W2 from 0.8371 to 0.8647 and
  from 0.8333 to 0.8465 between 76 and 3,571 tiles). ~~At 3.5 and 4 the growth is that of the
  ideal cell's own width and no more (slope after subtraction -0.0002 and -0.0009).~~
  Withdrawn after the cross-checks: with the right zero-temperature value the width grows
  with the size at 3.5 and 4 as well (Section 3.8).

### 3.5 Part 7: equilibrium (8 of 9)

* Chains heated from the lowest energy against chains cooled from a random tiling, 72 points:
  energy rms z 0.99 (largest 2.62), width rms z 1.06 (largest 3.01, both at 796 tiles).
* Energy and width: a plateau in at least six of eight chains at all 72 points; the eight
  chains disagree (Q below 0.01) at 1 and 2 points of 72.
* **Failed: the longest wave is trusted at 70 of 72 points.** Not trusted: 1,364 and 3,571
  tiles at beta = 3.5 (plateau in 4 and 3 of 8 chains). These are reduced runs of 4,000
  readings; the wave's correlation time there is 46 and 141 sweeps, so the chains are 1,700 and
  900 correlation times long, where the calibration finds a plateau in 70 to 95% of runs.
  Second outcome, by Section 2.4: see 3.6.
* Independent readings: at least 8,950 at every point against the floor of 5,000 (2,000).
* Diagnostic, the mean vertex index (odd under the half turn), all chains together: zero
  within errors at every point of the 76- and 199-tile cells from beta = 2 to 4 (largest
  +0.0017(9) on 76 tiles at beta = 3.5). On 76 tiles its correlation time rises from 3 sweeps
  at beta = 2 to 78 at beta = 4 and its plateau is found in 0 of 8 chains from beta = 3 on:
  the chains are too short for this odd quantity there, as the plan expected. One group stands
  out, the two chains from the half-turn image on 76 tiles at beta = 4: +0.0059(13). Taken at
  face value that is 4.5 standard errors. The References cross-check (brain-map note 19, C3)
  explained it, with long chains of the compiled sampler: the two sets of lowest tilings have
  a mean index of 2.5 +- 1/76, and the odd mode that carries the tiling from one set to the
  other decays in 95, 241 and 744 sweeps at beta = 3, 3.5 and 4. Our "78 sweeps" was a window
  that stopped early. A chain of 10,000 sweeps at beta = 4 is 13 relaxation times of this
  mode; the true error of the mean of two such chains is about 0.0036, and the value is 1.4
  standard errors from what is expected. The flag is closed. For M6: run lengths at low
  temperature are to be compared with these times, not with an integrated time.

### 3.6 Second outcome for the two points without a plateau

`scripts/m5/rerun_untrusted.py`, `docs/m5/logs/rerun_untrusted.log`: eight new chains per
point (seeds 8 to 15, the same kinds of start), 16,000 readings each at the same spacing.

| point | run | energy per tile | W2 | power of the longest wave | plateau (wave) |
|---|---|---|---|---|---|
| 1,364 tiles, beta 3.5 | first, 4,000 readings | 0.005268(20) | 0.83843(3) | 842.6(9.1) | 4 of 8 |
| | second, 16,000 readings | 0.005261(10) | 0.83843(1) | 855.6(5.5) | 8 of 8 |
| 3,571 tiles, beta 3.5 | first, 4,000 readings | 0.005016(17) | 0.83944(2) | 3,582(49) | 3 of 8 |
| | second, 16,000 readings | 0.005027(7) | 0.83943(1) | 3,558(22) | 7 of 8 |

With the longer chains both points are trusted, and the first and second outcomes agree
(largest difference 1.2 combined errors). So the first chains were short, not wrong. One
thing the longer chains correct: on 1,364 tiles the correlation time of the longest wave is 88
sweeps, where the short chains gave 46 and the pilot 76; the first chains were about 900
correlation times long there, not 1,700. The line of the exit test stays failed as committed.
The numbers of the exit test are those of the first chains; using the second would change
nothing in any line.

### 3.7 After the exit test: why the width falls short of Fig. 22 at low temperature (SUPERSEDED by 3.8)

*This explanation was plausible and wrong. It is kept as it was written. Its last sentence
names the real cause without drawing the consequence. See 3.8.*

`scripts/m5/low_temperature.py` was written after the failed line was seen. It has no
criterion. The ideal tiling of a cell is itself a rough surface in perpendicular space (width
0.82 to 0.84), so it has a power of its own at every wave vector, different from cell to cell
and from wave to wave. At beta = 0 this static part is under 1% of the measured power of the
longest waves on 3,571 tiles and 9 to 15% on 76 tiles; at beta = 3 it is 18 to 28% on 3,571
tiles and 68 to 98% on 76. The number of thermal mismatches in the whole cell (N e - 2) is 175
at beta = 2 on 3,571 tiles, 39 at beta = 3 and 16 at 3.5; on 76 tiles it is below 1 from
beta = 2.5 on. A fit over the five cells at low temperature therefore mixes cells that hold
thermal fluctuations with cells that hold almost none.

With the ideal cell's power taken out wave by wave, the three longest waves of the largest
cell give K exp(-2 beta) = 0.216, 0.186, 0.179, 0.189 at beta = 2, 2.5, 3, 3.5, that is slope
times exp(2 beta) = 0.74, 0.86, 0.89, 0.84, against Fig. 22: 0.80(5), 1.00(9), 1.10(30),
1.10(40). The three waves differ among themselves by more than their statistical errors (at
beta = 3.5: 0.150 to 0.235), because one ideal tiling is not the static part of every low
state, so these numbers carry a systematic error of about 20%. Within it they agree with the
figure and with its claim that the stiffness grows as exp(2 beta) and stays finite.

### 3.8 After the Independent review: the zero-temperature width is an average

Both cross-checks of M5, made independently on 11 December (Independent review,
`/mnt/project-files/independent-review/m5/`; References, brain-map note 19, which also lists
all lowest tilings of the 76- and 199-tile cells and compares our widths with Fig. 21 point
by point), found what 3.7 had only circled. Tang and Jarić subtract "the corresponding zero-temperature
value" of the width. The exit test subtracted the width of one ideal tiling. But the lowest
level of a periodic cell is a set of states joined by flips of cost 0, and the
zero-temperature limit of the equilibrium width is the average over that set. Both
measured it and refitted our widths.
`scripts/m5/zero_temperature.py` is our own run of the same (compiled sampler at beta = 60,
four chains per cell, two from each half-turn start; `docs/m5/logs/zero_temperature.log`):

| tiles | width of the ideal tiling | zero-temperature average W0 | Independent review's W0 |
|---:|---:|---:|---:|
| 76 | 0.82259 | 0.83088(2) | 0.83087 |
| 199 | 0.83343 | 0.83422(1) | 0.83423 |
| 521 | 0.83335 | 0.83509(1) | 0.83508 |
| 1,364 | 0.83479 | 0.83531(1) | 0.83532 |
| 3,571 | 0.83537 | 0.83538(0) | 0.83538 |

With W0 subtracted, the same widths of the same scan under the same criterion agree with
Fig. 22 at **13 of 13** temperatures (committed estimator: 7 of 13):

| beta | committed (ideal tiling) | with W0 | Fig. 22 |
|---:|---:|---:|---:|
| 1.75 | 0.642(2) | 0.707(2) | 0.737(35) |
| 2 | 0.688(2) | 0.784(2) | 0.802(50) |
| 2.25 | 0.692(3) | 0.848(3) | 0.930(70) |
| 2.5 | 0.774(4) | 0.928(4) | 1.002(90) |
| 3 | 0.450(7) | 0.950(7) | 1.10(30) |
| 3.5 | -0.245(14) | 0.949(15) | 1.10(40) |

(and 0.848(41) at beta = 4, where the figure has no point). The chi-square of the line in
ln N falls from 1,605 to 126 at beta = 2 and from 7,221 to 18 at beta = 3.5; it is still not a
good line at middle temperatures (254 on 3 at beta = 2.25): the points curve upward, the
logarithm is an asymptotic law and the small cells are not in it. The product levels off at
0.93 to 0.95 from beta = 2.5 to 3.5; an unweighted fit gives about 0.03 less (References), and
that 0.03 is the systematic error to quote, not the statistical 0.007. The figure of Tang and
Jarić still rises there (1.00, 1.10, 1.10), inside its much larger errors. At beta = 0 the slope becomes
0.2082(5), K = 0.764.

The same correction wave by wave (zero-temperature power of each wave in place of one ideal
tiling's) removes the scatter of 3.7: the three longest waves now agree with each other. On
3,571 tiles K exp(-2 beta) = 0.216, 0.187, 0.180, 0.187 at beta = 2, 2.5, 3, 3.5 (3.7 had
0.216, 0.186, 0.179, 0.189 with waves that differed by 20% and more). The value falls with
the size at every low temperature (at beta = 3: 0.42, 0.31, 0.25, 0.21, 0.18 from 76 to 3,571
tiles) and has not converged; Fig. 22 corresponds to 0.145.

**Corrected by the addendum** (`docs/m5/addendum-9349.md`, a 9,349-tile cell run under its
own protocol): the levelling at 0.93 to 0.95 is made by the small cells. The three largest
cells give 0.994(11), 1.130(9), 1.150(17) at beta = 2.5, 3, 3.5: still rising, as in
Fig. 22. The addendum also shows that the infinite-size energies of 3.3 at beta of 2.5 and
more were too low (the energy is not monotonic in the size there); the new cell lies within
0.00015 of Eq. 6.11.

**The line of the exit test stays failed as committed.** What failed was our reading of
"zero-temperature value", fixed in the protocol before the runs, not the sampler and not the
paper. This is the second outcome of that line, obtained after the result and after a
reviewer's finding, and it is reported as such.

## 4. Amendments and things done after results were seen

Nothing in Sections 1 and 2 was changed: no target, tolerance, seed or run length. What was
done after a result had been seen:

1. **Tail step of `tau_int`, short-run fix (commit 422adcf).** The first calibration run
   (kept as `error_tools_before_short_run_fix.log`, 7 of 8 lines) showed windowed errors far
   too small in a few short runs: the tail test had taken noise for a tail. The step now
   refuses an extension that lowers the sum. This changes the analysis tool, not a chain. It
   was made while the scan was running and before any scan point was analysed with it; part 3
   had been seen with the earlier tool and gives the same lines with the final one. The
   calibration was run again in full with the final tool: 6 of 8 lines. The two failed lines:
   the windowed time of the energy on the 29-tile cell at beta = 2 reads 2.01% high against a
   line of 2% (the tail step adds only when the sum grows, which leaves a bias of this size);
   and where a plateau is found the rms z is 0.81 to 1.25 against the line 0.85 to 1.2 (low end:
   the 36-tile patch, whose runs scatter less than its error bars say; high end: the odd mean
   index in runs of 1,000 to 3,000 correlation times, whose error bar is 10 to 20% small).
   The line that failed in M4 (windowed time 5% low on the patch) passes: 192 runs, rms z 1.17,
   largest 3.67; without the tail step rms z 29.8.
2. **Section 1.4 quoted the first calibration** ("90 to 97% at 3,000 correlation times, rms z
   0.98 to 1.10"). With the final tool the plateau is found there in 90 to 97.5% of the runs of
   the three energy fixtures and the width on the cells, and in 80% on the 36-tile patch; where
   found, rms z is 0.98 to 1.10 on the cells and 0.81 on the patch. For the odd mean index it
   is found in 41 to 47% of such runs. The trust rule (six of eight) was not changed.
3. **The settings of the scan were committed a minute after the scan was started** (commit
   8c27a9e says so): a commit failed on an ignored log file while the run command went
   through. The settings are those of the commit.
4. **`rerun_untrusted.py` and `low_temperature.py`** were written after the exit test of the
   scan. The first carries out Section 2.4; the second is an analysis without a criterion.
5. **`zero_temperature.py`** was written after the two cross-checks of M5 and follows their
   finding (Section 3.8): the constant subtracted in part 6 was a misreading of the paper,
   fixed in the protocol before any data. It changes no line of the exit test. Two cheap tests
   would have caught it and belong in later protocols: check each constant taken from a paper
   against the model before committing the criterion (does the width at the lowest
   temperature run into it?), and compare with the published points (Fig. 21), not only with
   a fitted slope (Fig. 22).
6. **The tail step of `tau_int` is this milestone's own device**, not Wolff's and not
   Sokal's. Measured by References on series with one decay time: it moves the window in 3 to
   15% of them and reads 1 to 3% high on average; error bars of the mean stay right.
7. The first exit-test run of parts 1 to 3 was made before the scan had finished; the log in
   the record is from one run of all seven parts on the finished scan.
8. **After the acceptance gates (23 December 2026).** The gates revised the error tool
   (`gates/protocols/error-tool-revision.md`), remade every chain of this record from its
   seed, and recomputed every number (`gates/records/REQUOTE.md`, 1,052 rows with M4's).
   (Chi-squares below are those of the table remade on 23 December with the new combination
   rule in the replay too, after ChatGPT's review R4: they moved in the second digit at most,
   no value and no verdict moved.)
   - *The record repeats.* On the remade chains the unchanged exit test gives the committed
     logs line for line (33 of 33 lines of parts 3 to 7 to the digit; the addendum 12 of 16
     as recorded). With the revised tool no mean moves and no line changes its verdict. Six
     error bars grow by more than 10%, at most by 22% (widths of 199 tiles at beta 3 and 3.5;
     wave powers of 199 and 521 tiles at beta 3.5; mean index of 76 tiles at beta 3.5).
   - *Degrees of freedom.* Every point is a mean of eight chains. Where the scatter of the
     eight sets the error it has seven degrees of freedom: a 68.27% interval is then 1.08
     quoted errors and a 95.45% interval 2.43, not 1 and 2. The interval to use is the larger
     of that and the plain one from the chains' own errors. With the factor on every point no
     line changes either.
   - *Points whose error bar is not certified* (they stay, with the mark): "rare" (few
     excursions: the error and the value are correlated, coverage of two errors 0.89 to 0.92
     in the test) for the energy and specific heat of 76 tiles at beta 4, and for wave 2 of
     521 tiles at beta 3, whose chains also disagree; "c short" (fewer than 4,000 energy
     times per chain) for the specific heat of 76 tiles at beta 4 and of 1,364 and 3,571
     tiles at beta 3.5 (shortest 2,907); "no plateau" for the waves of 1,364 and 3,571 tiles
     at beta 3.5 and wave 2 of 9,349 tiles at beta 2.5. The mean index of 76 tiles at beta 3,
     3.5, 4 was already named as short in Section 3.5 (97, 39 and 15 of its slow times); on
     new chains of 1,000 slow times it is 2.49972(21), 2.49997(24), 2.49950(26) (starts: the
     ideal tiling and its half turn in equal numbers, so this tests the error bar).
   - *Fits whose error is only formal.* 87 of the 130 fits behind this record have a
     chi-square probability below 0.05; for those the table gives the error times
     sqrt(chi-square / dof). Section 3.3 says this for the energy from beta 1.75 on. New here:
     (a) it starts at beta 1.5 (chi-square 9.1 on 2); (b) a term in 1/N^2 through five cells
     repairs the fit at beta 1.5 and 1.75 only (chi-square 0.5 and 5.0 on 2) and moves the
     infinite-size energy from 0.09286 to 0.09298 and from 0.06867 to 0.06883; from beta 2 to
     4 neither form describes the cells (chi-square 19 to 880 on 2 with the extra term, 15 on
     1 at beta 4) and the two forms differ by 0.0002 at beta 2 to 3, 0.0001 at 3.5 and
     0.00005 at 4 (beta 2: 0.04970 and 0.04991; 2.25: 0.03523 and 0.03547; 2.5: 0.02433 and
     0.02458; 3: 0.01087 and 0.01105; 3.5: 0.00438 and 0.00448; 4: 0.00153 and 0.00157).
     **The error to quote for the infinite-size energy from beta 1.5 on is that difference
     between the two forms (0.0001 to 0.0003; 0.00005 at beta 4),** not the printed 0.00002
     to 0.00003. No criterion is touched (allowed 0.0015). The coefficient of 1/N changes sign near beta 2.5 and tends to
     +2 (1.85 at beta 4): at low temperature the size dependence is the lowest energy of the
     cell, 2, shared among N tiles.
   - *K at infinite temperature.* The line of Section 3.4, slope 0.2062(5), has chi-square 49
     on 3, so its error is formal (0.0019 when scaled). Three fits side by side: ideal width
     subtracted, five cells, 0.2062(19), K = 0.772; zero-temperature width W0 subtracted,
     0.2082(10), K = 0.765 (chi-square 13.7 on 3, error scaled); nothing subtracted,
     0.2094(5), K = 0.760 (chi-square 4.9 on 3, a good fit); three largest cells, 0.2094(11),
     K = 0.760. **To quote: K = 0.76 to 0.77 at beta 0.** The line passes with each (target
     0.2151(93)). With W0 subtracted the straight line in ln N is a good fit only from beta
     0.25 to 1; with the ideal width it is good nowhere, as Section 3.4 says.
   - *Fig. 22 with W0* (Section 3.8) is now a judged line of `zero_temperature.py` (13 of 13
     temperatures): gate G23 showed that no line of the exit test guarded that statement.
   - *Supercells.* The lowest energy of a k x k supercell is 2 k^2, not 2: 8, 18 and 8 on the
     304-, 684- and 796-tile cells (each closed ribbon keeps its own net mismatch). Where
     this record says "the lowest energy is 2" it speaks of the 76-tile cell; that holds for
     the seven cells with coprime (P, Q). No number of part 4 depends on it. Flips do not reach every tiling of the
     11-tile cell's supercells (a ribbon order is conserved where two ribbon families never
     cross); the supercells of this record have every orientation and are not affected.
   - *Two addendum lines* (six-cell against five-cell slope at beta 3 and 3.5) would turn
     from fail to pass with the scaled errors, only because those fits are poor (chi-square
     287 and 78 on 4). They stay as recorded: failed.
   - *Random numbers shared between cells.* The core names a random stream by seed and
     label only, so the chains of seed 0 to 7 of this record draw the same random numbers on
     every cell and at every temperature. Gate G37 E2 measured what that does (1,000 seeds,
     beta 1, correlation of the chain means of the energy between two cells): with the shared
     names +0.087(32) for 76 and 199 tiles and +0.044(32) for 521 and 1,364 tiles, together
     +0.066(22); with names that hold the cell -0.023(32) and +0.020(32). Each line passes
     the gate's limit (p above 0.001); the two shared lines together stand at z = 2.9
     (p = 0.003), so a small positive correlation is likely and is expected (the same
     uniform number decides the acceptance of attempt k on both cells). Its size: with a
     correlation of 0.07 between all cells, the formal error of a value extrapolated across
     cells is too small by up to about 10% and that of a slope too large by about 4%. The fit
     errors of this record are already replaced by larger ones above; no value and no
     verdict is touched. From M8 on a seed name holds the layout and the temperature.
   - *Stiffness at low temperature depends on the route* (gate G34, line C, new chains on the
     same five cells). From the slope of the width against ln N on the three largest cells:
     K = 2.54 at beta 1 and 10.4 to 10.5 at beta 2. From single waves of the 3,571-tile cell:
     2.54 to 2.60 and 10.3 to 11.3, rising towards long waves. A wave reads stiffer when it
     is the longest wave of its cell than the same wave on the next larger cell (by 3% to
     12% at beta 2, under 1% at beta 1), and beyond that K still grows with the wavelength.
     **To quote: K = 2.54 to 2.60 at beta 1 and 10.4 to 11.3 at beta 2;** the range is the
     systematic error and neither route has reached the long-wave limit at beta 2. Fig. 22
     at beta 2 (0.80(5), that is K = 10.2 to 11.6) holds every one of these values. The
     perpendicular fluctuations are isotropic to 0.1% from 521 tiles on at beta 1 and 2;
     the small remainder alternates in sign from one cell to the next.
   - *Entropy, cell by cell* (gate G31, new chains, beta 0 to 6 in steps of 0.1). The sum
     rule is confirmed against the exact counts on the 11- and 29-tile cells and a 22-tile
     supercell (z -0.9, -0.5, +0.3). On the large cells it gives the number of tilings
     itself: ln Omega = 27.224(6) on 76 tiles and 74.749(9) on 199 (shifted copies counted
     once). Counting placed tilings, the entropy per tile is 0.41519(8) and 0.40222(5); a
     straight line in 1/N through the two ends at 0.394, beside this record's 0.3914 and the
     published 0.393(2). Two cells give no error for the limit, so the statement of Section
     3.3 stays: consistent, not a confirmation.
   - *Infinite-size energy from the large cells only* (gate G37, line C, this record's own
     chains). A straight line in 1/N through 521, 1,364 and 3,571 tiles is a good fit at
     beta 1 and 2 and predicts the 9,349-tile cell of the addendum (difference +0.000008(48)
     and +0.000068(30)). It gives 0.160103(36) at beta 1 and 0.049925(30) at beta 2; the
     9,349-tile cell alone has 0.159977(37) and 0.049840(16). Beside them: Eq. 6.11 gives
     0.15999 and 0.04999 (published error 0.0005), and the four-cell line of Section 3.3
     gave 0.04970 at beta 2. **At beta 2 the value to quote is 0.0499(2):** the large cells
     sit at the upper end of the range of the two forms given above, next to the published
     fit. At beta 3 no straight line holds even on the three large cells (chi-square 269 on
     1); the value there keeps the error from the difference of the two forms.

## 5. Every line that differs from its first form (25 December 2026)

Asked for by the audit of past checks of 25 December 2026; found by comparing Sections 1 and 2, `scripts/m5` and `tests/m5` with the protocol
commit a2236e4, and the addendum with 49979ba. **Looser** means that a result could pass now that would have failed before.

| Line | First form | Present form | Looser? | Why |
|---|---|---|---|---|
| All 40 lines of the exit test | as committed | the same limits and seeds; the same run lengths except for the 29-tile cell, next row | no | 38 of 40; the two failed lines stay failed |
| Part 3 (29-tile cell), length of the runs behind its lines | a reading every 2 exp(2(beta - 2)) sweeps above beta = 2 (109 at beta = 4); warm-up of 100 such spacings; 400,000 readings a chain | a reading every 2 sweeps; warm-up 2,000 sweeps; 400,000 readings, 2,000,000 at beta = 5 and 6 | **yes, slightly**, at beta 2.25 to 4: error bars up to about a quarter wider, so a small bias is harder to see. Sharper at 5 and 6 | Changed in 8c27a9e, after the protocol. A chain at beta = 4 fell from 43.6 to 0.8 million sweeps. The reason is in the script: the energy forgets its past in about 1.3 sweeps at every temperature (measured in M4), so rare readings waste sweeps |
| All 16 lines of the addendum | as committed | the same | no | 12 of 16; the four failed lines stay failed |
| Pilot of the scan (no line) | 4,000 readings | 8,000, read again more closely where the time is short | no | 8c27a9e, committed a minute after the scan was started (Section 4, item 3) |
| Two points without a plateau | failed | failed, with a second outcome from chains four times longer beside it | no | Section 3.6 |
| Fig. 22 with the right zero-temperature width | not there | 13 of 13, in `zero_temperature.py` | no, added; it does not replace the failed line | Section 3.8; made after the result, and says so |
| Windowed time in the error tool | no guard for short runs | an extension of the window that lowers the sum is refused | no line changed | Section 4, item 1: made while the scan ran, before any scan point was analysed |
| Error tool | version of 11 December | revised 22 and 23 December (E1 to E11) | no: stricter flags, no verdict changed | Section 4, item 8. With scaled errors two failed lines of the addendum would pass; they stay failed |

**Correction to Section 4.** It opens with "no target, tolerance, seed or run length" was changed, and its item 3 calls the settings those of the commit
8c27a9e. That commit did change the run lengths of the 29-tile cell, as in the second row above, and neither place says so. The limits of part 3 are
in units of the error bar and did not move; all its lines pass (largest z 2.19 for the energy, 1.32 for the specific heat). The first form of this
section, earlier the same day, missed the change too; the audit thread found it.

How large a difference the "equal" lines of the addendum could have seen: `addendum-9349.md`, Section 3.
