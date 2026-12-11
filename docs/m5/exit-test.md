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
