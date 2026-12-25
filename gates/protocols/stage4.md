# Stage 4 protocol: physics laws on large cells (G29 to G37), and the follow-ups F1b and F2

Written by the gates thread (Fable 5.2), 22 December 2026, before any of these has run.
The exact tables stop at 29 tiles (36 with the patch). Stage 4 tests laws that must hold on a
cell of ANY size if the sampler draws from exp(-beta E) and the measures are right, so that the
large cells are tested too. The runner builds one script per gate from this text (the text goes
in the docstring), commits it, sends the script to the gates thread, and runs production after
the gates thread has read it. Rule 4 for every statistical line: p > 0.001, else one repeat with
fresh seeds and four times the data at p > 0.01. "z" is a difference over its combined error;
a z line passes at |z| < 3.29. Errors from `errors.mean_with_error` on each chain and the
scatter of independent chains (`combine_runs`); a line whose chains are not "trusted" is not
judged and is run longer. Sampler: the compiled one unless said. E is the total energy, N the
number of tiles, E0 the lowest energy of the cell: 2 on the seven cells with coprime (P, Q),
and 2 k^2 on a k x k supercell (8, 18, 8 on (6,4), (9,6), (10,6)), because every closed ribbon
keeps its own net mismatch (the bound `ribbons.lower_bound`; corrected 22 Dec, before any run,
after the ChatGPT thread computed the bound with the core: the first text said 2 everywhere).

## G29. Fluctuation equals response
Law: beta^2 (<E^2> - <E>^2) = - beta^2 d<E>/d beta (Newman and Barkema Eqs. 1.18-1.19;
Landau and Binder, 5th ed., Eqs. 2.16-2.17).
Cells of 521 and 1,364 tiles; beta = 1, 1.5, 2, 2.5, 3. At each beta and at beta +- 0.05 and
beta +- 0.10: 16 chains of the M5 length. Derivative from the five-point formula
(-E(b+2h) + 8 E(b+h) - 8 E(b-h) + E(b-2h)) / 12h; the three-point value is reported beside it.
- A. z of (fluctuation value at beta) minus (response value), per cell and beta: ten lines.
- B. All ten z^2 summed, as a chi-square with 10 degrees of freedom.

## G30. Two temperatures, one density of states
Law: the energy histograms at two temperatures obey P_b1(E) / P_b0(E) = const x exp(-(b1 - b0) E)
(Ferrenberg and Swendsen 1988; Newman and Barkema Sec. 8.1). No exact table is needed.
Cells of 199, 521 and 1,364 tiles. Pairs (b0, b1): (1.0, 1.1), (2.0, 2.1), (3.0, 3.1) and, with
the rejection-free sampler, (4.0, 4.2). States spaced by at least 5 tau_E (tau_E measured in a
pilot of the same script, reported), 40,000 spaced states per temperature.
- A. Weighted straight-line fit of ln(P_b1(E) / P_b0(E)) against E over the levels with at
  least 100 counts in both histograms: slope = -(b1 - b0), z line; fit chi-square at p > 0.001.
- B. The histogram at b0, reweighted to b1, against the counts at b1: `pooled_chi2`.
- P (power). The same test on chains made at b1' = b1 + 0.02 while b1 is assumed must fail line
  A on the 1,364-tile cell. If it does not, state the smallest temperature error the test sees.

## G31. Entropy sum rule
Law: d ln Z / d beta = -<E>, ln Z(0) = ln(number of states), and for large beta
ln Z = -beta E0 + ln(number of lowest states). Hence
    integral from 0 to infinity of (<E> - E0) d beta = ln(Omega_all / Omega_0),
and for any beta, with p0(beta) the measured share of time in the lowest level,
    ln Omega_all = ln Omega_0 - beta E0 - ln p0(beta) + integral from 0 to beta of <E>.
(Newman and Barkema Sec. 1.2, Eq. 1.9, and Sec. 3.5, Eqs. 3.45-3.47 with footnote 13; Landau and
Binder Sec. 5.8; thermodynamic integration.)
Grid: beta = 0 to 6 in steps of 0.1 (rejection-free sampler from beta 3.5 up); integral by
Simpson's rule, repeated on the grid of step 0.2: the two must differ by less than the
statistical error, else halve the step. The tail beyond beta 6 is 0.5 x (<E> - E0) at beta 6.
- A (exact). 11- and 29-tile cells, and the 22-tile supercell s2u of G20 (weights 1/k):
  the integral against the exact ln(Omega_all / Omega_0), z line each.
- B (large cells, no table). 76 and 199 tiles: ln Omega_all from the second formula at
  beta = 2.5, 3, 3.5 and 4 are four values of one constant: chi-square with 3 degrees of freedom
  (the four share the integral below 2.5; use only the independent pieces in the errors).
  Omega_0 is counted (G32); the line needs only that it is one number.
- C (record). Entropy per tile ln(Omega_all) / N of the 76- and 199-tile cells with its error:
  a number for the thesis. The gates thread compares it with the literature.

## G32. Low-temperature law with a counted coefficient
Law: for large beta, <E> - E0 = 2 (Omega_1 / Omega_0) x + (4 Omega_2 / Omega_0
- 2 (Omega_1 / Omega_0)^2) x^2 + ..., x = exp(-2 beta), where Omega_k is the number of states
of energy E0 + 2k. (Expansion of the partition sum; compare Tang and Jaric Eq. 6.11.)
Counting, separate from all sampling (amended 22 Dec before any run, after ChatGPT's blind
check C2 showed that many first-level states touch no lowest state): breadth-first search by
flips from the generator's tiling and its half-turn image through all states of energy
<= E0 + 4, with hashed state names to save memory; Omega_0, Omega_1 and Omega_2 are the numbers
found at E0, E0 + 2, E0 + 4 (Omega_2 is then a lower bound: states of that level reached only
through higher ones are missed; say so). On the 29-tile cell they must equal the exact table
(32, 356, 1,478). Cells: 76 and 199 tiles; stop a count that passes 20 million states and
report it.
Outside target, not recounted by us: ChatGPT enumerated WITHOUT flips 98, 5,754, 149,136
(76 tiles) and 288, 69,812, 7,936,896 (199 tiles),
`/mnt/project-files/chatgpt-review/gates-dec22/C2_low_temperature_law.md`.
- 0. The counts by flips equal ChatGPT's counts without flips (Omega_0 and Omega_1 exactly;
  Omega_2 not above). Equality says that flips reach every state of the two lowest levels on
  these cells: the question finding 1 left open for cells too large to list. A flip count
  BELOW the flip-free one is a finding for the gates thread, not a slip to repair.
Sampling: rejection-free sampler at beta = 4, 4.5, 5, 5.5, 6; 32 chains each.
- A. 29 tiles: (<E> - E0) / x at each beta against the exact value from the table, z lines.
- B. 76, 199 (and 521 if counted): the measured (<E> - E0) / x at beta 5, 5.5 and 6 against
  2 Omega_1 / Omega_0 plus the x^2 term where Omega_2 was counted; where it was not, the three
  values extrapolated linearly in x to x = 0, z line against 2 Omega_1 / Omega_0.
  A measured coefficient ABOVE the counted one means first-level states that the closure
  missed: that would be a finding about connectivity, sent to the gates thread.
- C. The share of time in the lowest level, p0, against 1 / (1 + (Omega_1 / Omega_0) x + ...).

## G33. Time reversal in equilibrium
Law: with detailed balance, <A(0) B(t)> = <B(0) A(t)> for all A, B, and
<A(0)^2 A(t)> = <A(0) A(t)^2> (Newman and Barkema Sec. 2.2.3; reversibility of the chain).
521 tiles, beta 2 and 3; A, B among E, W2, the number of flippable vertices F and the odd
quantity s_b; lags 1, 5, 20 and 100 sweeps; 64 chains of the M5 length; error from the scatter
of the 64 chain values.
- A. Each difference is zero: z lines (2 betas x 6 pairs x 4 lags, and the 4 cubic ones per
  beta and lag); all z^2 together as one chi-square.
- B. The same for the rejection-free sampler with time-weighted averages, beta 3.
- P (power). During a linear cooling from beta 1 to 3 over 400 sweeps (not equilibrium) the
  E, W2 line at lag 20 must fail. If it does not, the test has no teeth here: say so.

## G34. Symmetry and isotropy of the perpendicular-space fluctuations
(a) Exact symmetry. The periods u = (P,0,-P,-Q,Q), v = (0,P,Q,-Q,-P) go into each other under
the mirror that exchanges families 1 with 2 and 3 with 5 and keeps 4. If G16 lists it as a
symmetry of energy and measures, every quantity that is odd under it has mean zero at every
size and temperature. (b) In the infinite tiling the 2 x 2 matrix M = <h h^T> - <h><h>^T of the
perpendicular coordinate is a multiple of the unit matrix (a rank-two tensor that is unchanged
by the five-fold rotation; Tang and Jaric Sec. II; Henley 1991, Sec. 6.3.1, Eq. 6.12,
and Sec. 5.2.3). On a periodic cell the strain of the cell breaks this, less and less as the
cell grows; the 1/N form of line B is this project's assumption.
Cells 76, 199, 521, 1,364, 3,571; beta 1 and 2; 16 chains each of the M5 length. Axes: along
and across the mirror line in perpendicular space.
- A. The off-diagonal element of M in these axes is zero: z line per cell and beta (ten lines).
- B. a(N) = (M_11 - M_22) / (M_11 + M_22): fitted as a_inf + A / N per beta; a_inf = 0, z line;
  fit chi-square at p > 0.001. If the fit fails, report a(N) and stop: the form of the
  approach is then a physics question for the gates thread.
- C. Stiffness by two routes on the same chains: K from the slope of W2 against ln N, and K
  from the smallest wave vectors of the height field (the M2 estimators): report both with
  errors (M2 found 0.73 to 0.766); no pass line, the gates thread judges.

## G35. Seven samplers, one answer
199 tiles at beta 1, 2, 3: compiled plain, compiled general with one zone, `OpenSampler` plain
and rejection-free (periodic cell, no obstacle), Python Metropolis, Python rejection-free, and
the heat-bath variant of `variants.py`. 521 tiles: the four compiled ones. 16 chains each
(Python: 8, shorter, same total error target stated in the script).
- A. For E / N, the specific heat, W2, F and the mean of s_b: chi-square of the samplers' values
  about their weighted mean, one line per quantity, cell and beta.
- B. Dynamics where they must agree: tau_E in attempts of compiled plain, compiled general and
  Python Metropolis agree (z lines); rejection-free time in the same clock agrees.

## G36. Kinetics: activation and zero temperature
Law: every flip costs -2, 0 or +2 (G11), so the slowest relaxation time grows as exp(2 beta)
at low temperature: the slope of ln(tau) against beta tends to 2 (Arrhenius; M6 record).
- A (exact). 29-tile cell: tau_slow from the exact table at beta = 4, 5, 6, 7, 8: the local
  slopes rise or fall monotonically to 2 and the last one is within 0.01 of 2.
- B. 76 and 199 tiles: tau of the odd quantity s_b from its autocorrelation, beta = 3, 3.5, 4,
  4.5 (rejection-free; runs of at least 200 tau, 16 chains): slope of ln tau against beta = 2,
  z line, with the prediction that the slope lies BELOW 2 by the amount seen on 29 tiles at
  the same betas (state that amount before the run).
- C. Zero temperature. Quench from beta 0 on 76 tiles, 2,000 runs each with compiled plain,
  rejection-free (compiled) and Python Metropolis at beta = infinity, and compiled plain at
  beta = 40: the distribution of final energies agrees among the four (`pooled_chi2` of each
  against the pooled one), and the time to the last move, in attempts, agrees between compiled
  plain at infinity and at 40 (two-sample Kolmogorov-Smirnov). The share of stuck runs is
  compared with M6's recorded shares (binomial).

## G37. Steps in time and in size
- A. Splitting a run changes nothing: 1,000 random splittings of 10^6 attempts into 1 to 50
  calls (plain, general, open plain): the final state hash is that of one call.
  The compiled rejection-free sampler is different by construction (runner, 22 Dec, G15): a
  call that ends inside a wait draws the rest of the wait anew at the next call. The law is
  unchanged (a geometric wait has no memory) but the path is not. For it the line is: on the
  exact fixture pore29 at beta 2 and 3, 20,000 runs of 40 sweeps made in 1 call and 20,000
  made in 10 calls of random lengths: the final states of each against the exact law after
  that time (`pooled_chi2`), and the two against each other. The property is to be stated in
  the docstring of `OpenSampler.advance` (text only).
- B. Schedule steps. Linear cooling beta 0 to 4 over N sweeps on 521 tiles (M6's standard has
  17 steps): 9, 17, 33, 65 and 129 steps, 1,000 runs each: the share of runs ending at the
  lowest energy. Line: 17 steps against 129 steps, binomial z. If it fails it is S3 (the
  published shares belong to the 17-step schedule and must say so), not a code fault.
- C. Size. E / N at beta 1 and 2 on 76, 199, 521, 1,364 and 3,571 tiles from M5's stored chains:
  fit e_inf + a / N; the 9,349-tile value predicted from the fit, z line. Beta 3: reported only
  (M5 found the energy not monotonic in N there).
- D. Reading interval. On 521 tiles at beta 2 the mean and error of E, W2 from readings every
  1, 5, 20 and 100 sweeps of the same chains agree (the means exactly where the readings
  coincide; the errors within 15%).

## F1b. Supercells of M5: do different starts agree? (follow-up of G20, finding 1)
Background: `gates/f1_ribbon_order.py` and its record. Flips keep the cyclic order of ribbon
families that never cross; this needs a tile orientation that is absent from the cell, which
of all cells in use is true only for the 11-tile cell. The supercells of 304, 684 and 796
tiles have all ten orientations, so that cause cannot act there. What remains untested is
whether four-level flips connect their tilings; a listing is impossible, so starts are compared.
Cells (6,4), (9,6), (10,6); beta 1, 2, 3. Starts: (i) the generator's default (a repeat of the
small cell); (ii) eight tilings from `make_approximant` with random shifts (the grid of a
supercell has the small cell's periods, so these are repeats of other small-cell tilings; the
number of ribbons per family must be 6,6,2,4,2 / 9,9,3,6,3 / 10,10,2,6,2); (iii) each of these
after 200 sweeps at beta 0 (check that these are no longer repeats of the small cell).
16 chains per start of the M5 length.
- A. E / N, the specific heat, W2 per start agree: chi-square about the weighted mean, per cell
  and beta.
- B. From every start the chain reaches the lowest energy of the cell (8, 18, 8; first check
  that `ribbons.lower_bound` gives the same number for every start) at beta 4 (rejection-free,
  cap 8 N sweeps), or the shares of runs that do agree between starts (binomial).
- C. `ribbons.invariants` of every start: the starts of one cell must have the same list of
  ribbons (family, crossings, lean sum). If two starts differ, flips cannot join them and the
  two belong to different ensembles: report it and judge A and B per list.

## F2. The tiling's position relative to an obstacle (follow-up of G21, finding 2)
Background: `gates/f2_position_monitor.py` and its record. On the 29-tile cell with a pore or
a pin the slowest modes are moves of the whole tiling relative to the obstacle in perpendicular
space; x = the mean perpendicular coordinate of the vertices (`perp_width(state)["mean"]`, no
reduction by shifts: the obstacle fixes the frame) follows the slowest mode at 0.92 to 0.97.
M7 read its equilibrium numbers (energy, mismatch density near the wall) after 2,000 sweeps,
over 4,000 sweeps, without watching x.
Layouts of M7 part 3 (`EQ_LAYOUTS`: clean, pore_s, pore_m, pore_l, pin_m, patch, patch_pore);
beta 2, 3, 4; 16 chains from the hot start and 16 from the ideal start exactly as M7 made them,
each 120,000 sweeps (twenty times M7's), reading every 20 sweeps: E, the mismatch density in
M7's wall zone, x1, x2.
- A. tau_int of x1, x2 and x1 x2 in sweeps, per layout and beta, with the trusted flag; and the
  mean of x per start. Record only.
- B. Do M7's numbers stand? For each layout and beta: the long-run mean of the energy and of
  the wall density (all 32 chains, first 20% dropped) against M7's recorded value, z line.
- C. Does the wall density depend on where the tiling sits? Split each long chain into windows
  of 4,000 sweeps; regress the window means of the wall density (and of E) on the window means
  of x1, x2 and x1 x2 (errors by the scatter over chains): the three slopes are zero, z lines.
- D. Hot and ideal starts give the same distribution of x in the last half of the long runs
  (two-sample test on chain means, p > 0.001). If not, x has not settled at that beta in
  120,000 sweeps, and line B is not judged there.
- E (record). Hot minus ideal start, last half of the runs: z of the energy and of the wall
  density.
Amendment 1 (gates thread, 22 Dec, after reading the runner's script and before production):
line C is judged at every beta, also where D fails. Where x has not settled the chains differ
most in x, so the regression is strongest there; C asks whether the numbers depend on x, not
whether x is in equilibrium. Reading of the outcomes where D fails: C passes and E is within
3.29: M7's numbers do not depend on x within the errors and stand (S3). C fails: M7's numbers
at that beta are averages over starts, not equilibrium values (S1).
A failed B or C at some beta makes M7's number at that beta class S1 (to be requoted from the
long runs); the gates thread decides.

## Amendments of 22 December, 18:30 UTC (gates thread, after reading the nine scripts, before any production)

The runner's choices written in the docstrings of g29 to g37 and f1b are accepted. Four pass
lines of the first text were wrong or too crude and are replaced:

- G30 B and G33 "all together": accepted as the runner wrote them (binomial odds test given
  the level totals; Hotelling's T^2 over the chains). `pooled_chi2` would treat a reweighted
  sample as exact, and the summed z^2 of correlated differences is no chi-square. For G33 add
  one T^2 per beta and lag (ten differences, 64 chains), which has more power than the single
  one of dimension 40; the single one stays as a record.
- G36 B. The slope of ln(tau) against beta reaches 2 only where (Omega_1 / Omega_0)
  exp(-2 beta) is small: it is 0.15 at beta 3 and 0.02 at beta 4 on 76 tiles, 0.6 and 0.08 on
  199 tiles (counts of G32). M6's 1.85(7) over beta 3 to 4 on 76 tiles is in line with that.
  Judged line: the slope between the two highest temperatures (beta 4 and 4.5) is 2, z line,
  on each cell; if the runs allow it add beta 5 on 76 tiles and judge 4.5 to 5. The fit over
  all four betas is record only. Prediction on record: the local slope rises towards 2 from
  below as beta grows.
- G37 C. M5's own record gives chi-square 126 on 2 for the straight line in 1/N through the
  five cells at beta 2, so the first form of the line would fail by a known property of the
  data, not of the code: the 76- and 199-tile cells are not yet in the range where the size
  correction is a/N (the low-temperature coefficient of G32 still grows like ln N there:
  0.77, 1.55, 2.44 on 29, 76, 199 tiles). Judged line: fit e_inf + a/N through 521, 1,364 and
  3,571 tiles (chi-square at p > 0.001, one degree of freedom), and the 9,349-tile value
  against the fit's prediction, z line, at beta 1 and 2. The five-cell fit is record only.
  A failure is S3 (a statement about the form of the size dependence for the thesis).
- G37 D. As the runner wrote: the ratio of the errors at reading intervals 1, 5, 20, 100 is
  compared with the ratio the autocorrelation of the one-sweep series demands, within 15%.
  The first text ("errors within 15%") cannot hold when the interval passes the correlation
  time.

## Amendments of 23 December, 07:00 UTC (gates thread; two faults named by ChatGPT's review R3 and confirmed in the code; no result of the gates concerned had been seen by the gates thread)

- Shared tool (`gates/stage4_tools.py`). `combine` replaced an error of zero by 1e-300 and
  `combine_runs` then divided by its square, which is zero in floating point: any group with
  a frozen chain stopped the gate (G31 on the 11-tile cell at beta 6). Stage 4 now uses the
  group rule of the revised error tool (`gates/protocols/error-tool-revision.md`, E6): plain
  mean over all chains, error the larger of the scatter error and sqrt(sum of the chains'
  squared errors) / R, `mean_of` through `errors.combine_series` with its flags kept in the
  record. A group with a frozen chain is judged with its scatter error and named.
- G36 line B, pilot. A crossing at reading 11 to 16 fell to reading 3 or 4 when the length and
  the reading interval were both multiplied by 4, and the script stopped. Now: when the first
  crossing falls at reading 4 or earlier, the length is kept and the reading interval halved
  (not below 1 sweep) until the crossing is past reading 4. The pilot sets lengths only.

## Amendments of 23 December, 11:40 UTC (gates thread, after weighing ChatGPT's review R3; none of the nine gates had run, F2 and G32 line 0 had)

R3 is in `/mnt/project-files/chatgpt-review/gates-dec22/R3_stage4.md` (14 findings). The ChatGPT
thread recomputed nine of its claims with our own code; I checked the rest that I use below in
the scripts. Accepted, with the changes that follow. Nothing here was written after seeing a
result of the gate concerned, except for F2 (its item says so).

Rule 4, for every gate of this stage (R3 finding 13):
- Unjudged lines. A line whose input is missing, singular, has no degree of freedom, has an
  undefined logarithm, or whose group carries the flag "frozen", "rare" or "short", or fewer
  trusted chains than the line asks for, is printed as UNJUDGED with the reason and stays in the
  record. It is never counted as a pass. The gate's status reads "p pass, f fail, u unjudged of
  n"; a gate with an unjudged line is INCOMPLETE, not PASS, until the line is run longer or the
  gates thread waives it in writing. Trust counts and flags are printed on every line.
- Calibrated z lines. Where the error of a z comes from the scatter of R chains, 3.29 is not
  p = 0.001 (true p 0.013, 0.005, 0.0025, 0.0016 for 8, 16, 32, 64 chains). Such a line is
  judged by the two-sided Student probability of z with the degrees of freedom of its error
  (R - 1 against an exact number; Welch's rule for a difference of two groups), at p > 0.001
  and p > 0.01 in the repeat: cut-offs 5.41, 4.07, 3.63, 3.45 for 8, 16, 32, 64 chains. One
  helper in `stage4_tools` (`p_of_z(z, dof)` from `errors.student_factor`'s law); z and p are
  both printed. A sum of squared z's is judged by Hotelling's T^2 or by resampling chains
  (20,000 resamples, centred), with the chi-square p printed beside it.
- Repeats. A repeat renews only our side. Where the other side is a fixed recorded number (M6's
  stuck share, M7's values, an exit-test number), a confirmed rejection says that the two
  differ, not which is wrong: it comes to the gates thread as a finding, never as an automatic
  class. On record: about 350 judged lines at p = 0.001 give a chance near 0.3 of at least one
  first rejection with a perfect code; the repeat brings that to 0.004.
- Streams. Every new chain of this stage has a seed name that contains the gate, the cell and
  the temperature. (The core names a stream by seed and label only, so M5's chains of seed 0
  to 7 use the same random numbers on every cell and at every temperature: see G37.)
- Cache. The name of a stored job contains every setting that changes its result (lengths,
  reading interval, chain count); raising a length must never reload an older, shorter job.

Per gate:
- G29. B: the ten first-pass differences are judged with the calibrated rule above; on a
  rejection all ten are repeated together, not the rejected ones alone. The citation of the
  energy form was checked on the page on 25 December 2026: Landau and Binder, 5th ed.,
  Eqs. 2.16-2.17 (not 2.13 or 2.14, as first written).
- G30. A slope needs two levels above 100 counts, the fit test three. With two levels the fit
  line is UNJUDGED ("no degree of freedom"), not a pass. The planted-error line must be
  rejected by the slope itself, in the predicted direction.
- G31. The line "step" is withdrawn as a judged line: the coarse grid is a subset of the same
  data, so (fine - coarse) scatters with 1.34 of the fine error and a correct calculation
  fails the line with probability 0.46 per cell (confirmed with our code). In its place:
  (i) on the exact cells the simulation is compared with the SAME discretised target, that is
  Simpson's sum on the same grid with the same tail rule applied to the exact <E> (z line,
  calibrated), and the exact mesh-and-tail bias is printed (it is -6.6e-8 and -6.3e-7 on 11
  and 29 tiles); (ii) on the other cells the fine-grid bias is estimated as
  (I_coarse - I_fine) / 15 with its paired error from the chains; the grid is refined only if
  that estimate is both resolved (calibrated p < 0.001) and larger than a quarter of the
  statistical error. B is judged by resampling chains. C states the counting convention of
  Omega_all (states as `list_states` names them, shifts merged or not: a factor N moves the
  entropy per tile by 0.057 on 76 tiles and 0.027 on 199). On record: a common wrong Omega_0
  would pass B; Omega_0 is tested by G32 line 0, not here.
- G32. A line with fewer than 24 trusted chains is "incomplete" and makes the gate INCOMPLETE.
  Line 0 records the counts with ceilings E0 + 4 and E0 + 6. What line 0 proves: the flips
  reach every tiling of the two lowest levels on 76 and 199 tiles (reached count = flip-free
  count, and the reached set lies inside the other). Level E0 + 4 is short by 64 and 3,584
  with both ceilings. Added 12:30 UTC: the ChatGPT thread ran the committed counter on 76
  tiles with the ceiling one step higher (energy 8): 98 / 5,754 / 149,136, equal to the
  flip-free count, so the 64 are reached through a tiling of energy 8 and flips join every
  tiling of the three lowest levels on 76 tiles (the runner repeats `count((76, 8))` for the
  record). On 199 tiles the same is likely for the 3,584 and not tested (the level is too
  large). Their weight moves the prediction at beta 5 by 0.0001 and 0.002 at most. No
  statement on connectivity above what was counted.
- G33. Kept as amended on 22 December.
- G34. A is run only on chains that cover the slow time of the off-diagonal moment itself
  (pilot first). B: ratio of ensemble means with a chain jackknife; the adequacy of the size
  fit is a line of its own, and when it fails the intercept is UNJUDGED. C records W2 and W2
  minus the zero-temperature width W0, for five and for three sizes. No 1/N law is assumed
  from symmetry.
- G35. Quantities are judged only where their rule of use holds: means on chains of 800 slow
  times, the specific heat on 4,000 energy times; otherwise the chains are lengthened or the
  line is UNJUDGED ("c short"). The Hastings sampler gets its own pilot. Trust counts are kept
  (`mean, error, trusted`), not dropped. B compares integrated times at the same reading
  interval and duration.
- G36. A as written (monotone local slopes, last within 0.01 of 2). B is no longer a z line
  against 2: a barrier of 2 gives slope 2 only in the limit, with a correction of unknown
  size at beta 4 to 4.5. B records the local slopes (4 to 4.5 on both cells, 4.5 to 5 on 76
  tiles) with 68% and 95% intervals and a second lag window. Prediction on record: the slopes
  lie below 2 and rise towards it. A slope whose 99.9% interval lies wholly above 2, or wholly
  below 1.5, is a finding for the gates thread (a physics statement, class S3 unless a fault
  of the code is found); anything else is recorded. An undefined logarithm: all chains of the
  point are extended, UNJUDGED meanwhile. C as the script has it (runs censored at 8 N sweeps,
  last lowering move, each sampler against the other three); the comparison with M6's 48 of
  400 is a line of its own, and the repeat does not renew M6's side.
- G37. C uses M5's stored chains, whose streams recur across cells (seed 0 to 7). Added line
  E (record, cheap, from the M5 store): for every pair of neighbouring temperatures on one
  cell, and every pair of neighbouring cells at one temperature, the correlation across the
  eight seeds of the chain means of the energy; the mean correlation over all pairs with its
  error (null: 0, each pair scatters by 0.38). A mean correlation resolved from 0 is an S3 or
  S1 point for M5's fits across temperature or size (the gates thread decides), and C is then
  judged on seed-paired residuals. D: the ratio is quoted with its chain interval; a boundary
  inside the interval is "inconclusive", not a pass. The endpoint of the quench is labelled.
- F1b. Grid starts 4 and 6 on 684 tiles are the same tiling up to a shift (`state_key`): they
  count as one start with two replicates; the cell has eight distinct starts, the other two
  nine. For each start the record holds ribbon counts, bound, energy and shift class. On
  record: 32 hits of 32 still allow a miss rate of 19% at p = 0.001.
- F2 (already run; this item is written after its result). R3 finding 3 is right and I
  confirmed its example: at exact equilibrium the energy has a slope against the position x
  that is not zero on pin29 and pore29, so line C shows an ASSOCIATION of the readings with
  x, not a bias of M7's averages. My pre-stated reading (amendment 1: "C fails means class
  S1") was wrong in that form and is withdrawn. What stands, by measurement: x is the slowest
  coordinate on every layout with an obstacle or a fixed edge (71 to 6,559 sweeps), M7's
  window held 0.6 to 49 of its times against the 800 that rule U3 asks, and line B finds no
  discrepancy (42 of 42; in the requote 8 of 102 numbers move by more than 2 errors (corrected 15:10 UTC from 5), none by
  3). Class of finding 2: S3 for M7's values (they stand), with the amendment that the error bars
  of M7's part 4 (equilibrium near walls, production part p3) were not certified by their runs and that the long-run values are quoted beside
  them as the better estimates. Added 15:50 UTC, after the exact burn-in table
  G24c: at beta 4 M7's burn-in was 0.3 to 4.3 times of x where 5 are needed, so the beta-4
  numbers of part 4 are superseded by the long runs (S1 for those; beta 2 and 3 stand, S3).
  This rests on G24c, not on line C. D and E are records. KS on 16 against 16 chains has little
  power (12.6% at a shift of one chain SD): on record.

## Amendments and outcomes of 23 December, afternoon (commit times in git are the record)

- G31 (amended by the runner before any chain of the gate was finished, commits 002c3a3 and
  fd98b0d of 15:50 and 16:00 UTC; read and accepted by the gates thread). (a) The loops over
  the readings run in C; the script first checks on every cell and at four temperatures that
  the chain is the same number for number as with the loop in Python, and stops if not.
  (b) On 76 and 199 tiles from beta 3.5 up every chain drops 5 exp(2 beta) sweeps where that
  is more than M5's rule gives. Reason: rule U3 (five of the slowest times from every start).
  A random start is a quench, and a share of quenches ends in one of M6's traps, whose way
  out costs 2 and opens once in about exp(2 beta) sweeps. Measured on 200 quenches a point:
  after M5's 2,000 sweeps 20 (76 tiles) and 28 (199 tiles) had not yet seen the lowest level
  at beta 5, 33 and 40 at beta 6; after exp(2 beta) sweeps one on each cell at beta 6; after 2 exp(2 beta) sweeps none. Line B ends at
  beta 4 and would hardly feel it; the entropy of line C integrates the energy to the
  lowest temperatures and would. The cells of 11 to 29 tiles have no such trap (0 of 400
  later than 18 sweeps). The time that matters here is that of the energy (an even
  quantity): the half-turn mode of M4 does not enter. No judged line and no limit changes.
- The same question for the other gates (runner's check, accepted): G29, G33, G35, F1b go to
  beta 3 at most, where 2,000 sweeps are five trap lifetimes; G32 has no random start; G30
  at beta 4.2 was already sampling and is not changed: the runner's bound is an excess of
  0.1 to 0.25 in energy for about 2,000 of at least 270,000 sweeps on the random half. Added
  as a record to G30, from its stored chains: the difference of the mean energy between the
  random and the ordered starts at each temperature from beta 3.5 up, with its error.
- G37 E2 (direct test of shared seed names; script and prediction committed before the run).
  Outcome: PASSED 4 of 4 as written (each p above 0.001). Reading by the gates thread: the
  prediction "zero" for the shared names is not confirmed and not refuted line by line
  (+0.087(32), +0.044(32)); the two together give +0.066(22), z = 2.9, p = 0.003, while
  the names that hold the cell give -0.002(22). The trial number of line E, +0.129(51), is
  what prompted the test and is not pooled with it. Class S3: a small positive correlation
  between cells is likely; it changes formal fit errors of M5 by 10% at most (entry in
  docs/m5/exit-test.md, Section 4 item 8); rule for M8 on: a seed name holds layout and
  temperature (already Rule 4 for the gates). No change of the core.

- G30, first run (23 December, ended 17:00 UTC): INCOMPLETE, 39 pass, 0 fail, 1 unjudged of
  40 (log G30.log). Slopes 12 of 12 (largest |z| 2.08), fits 11 of 11 judged (smallest p
  0.055), line B 12 of 12 (smallest p 0.153), the planted temperature error is seen in all
  four pairs (z -20.4 to -6.5). Unjudged: the fit on 199 tiles at beta 4.0 and 4.2, where
  only two levels reach 100 counts in both histograms (the third level, energy 6, is
  expected about 60 times in 40,000 states at beta 4.2). Record line of the starts (random
  minus ideal, four chains each): five of six differences negative, -0.0079(58) and
  -0.0070(52) on 199 tiles, sum of z-squared 7.4 on 6; sum of the six z over root 6 is -2.4.
  That is the opposite sign of a slow start-up from traps (+0.0015 at most) and is not
  resolved; it gets a judged line below.
- G30 extension, fixed at 17:06 UTC before it is run; the first run stays as it is. Cell of
  199 tiles, pair (4.0, 4.2), fresh seed names, the same layout of chains (half from the
  ideal tiling, half from a random one), four times the states (160,000 per temperature),
  the same spacing rule, and 5 exp(2 beta) sweeps dropped from every start (rule U3, as
  G31). Judged: (1) "A fit": at least three levels with 100 counts in both histograms,
  chi-square at p > 0.001; if there are still only two levels the line is waived on line B
  of the same pair, which reweights all levels (written here in advance). (2) "starts":
  random minus ideal mean energy at beta 4.0 and at 4.2, Student's law with Welch's degrees
  of freedom, p > 0.001 each; prediction: no difference (the first run's -0.007 would stand
  at about 3.5 errors of the extension). A failure of (2) is a finding for the gates thread
  to class. Slope and line B of the extension are records. G30 is PASSED when (1) is judged
  and passes or is waived as written, and (2) passes.
- G30 extension, outcome (script 79b3635 at 17:11 UTC, result 4082c0e at 17:16 UTC, log
  G30_extension.log): PASSED 3 of 3. The fit has three levels (chi-square 0.0 on 1, p 0.88),
  no waiver used. Starts: +0.0075(32) at beta 4.0 (p 0.024 on 30) and -0.0015(26) at 4.2
  (p 0.58); the first run's lean of -0.007 does not repeat (opposite sign at 4.0), so it
  was chance. The runner used 32 chains of 5,000 states a temperature (the chain length of
  the first run, four times the chains) in place of 8 of 20,000: accepted, it was committed
  before the run and gives line 2 thirty degrees of freedom. Checks without any start: the
  mean energy from G32's counted levels is 2.1619 and 2.1087; both runs together give
  2.1615(14) and 2.1076(12). M5's stored chains at beta 3.5 and 4, random minus ordered
  starts on nine points: signed sum of z over root 9 is -0.01 (M5_starts.txt).
  **G30 is PASSED: 39 of 40 lines in the first run, the fortieth judged and passed in the
  extension, the starts line passed.**
- G35, outcome (bb029d5, log G35.log): PASSED 54 of 54, no repeat, no unjudged line. Weighed
  by the gates thread at 20:19 UTC:
  (1) Smallest p of the gate, 0.0022 (s_b on 199 tiles at beta 2, chi-square 17.2 on 7): one
  such value among 30 lines A is expected 6% of the time, Fisher's sum over the 30 gives
  0.72, and no single sampler is more than 2.3 errors from the exact mean 0. Chance.
  (2) s_b on 199 tiles at beta 3 is judged although its chains hold 387 to 680 of its own
  times: the length of 800 slowest times is the rule for the error of ONE chain; here the
  error comes from the scatter of 16 chains after a burn-in of more than 20 of s_b's times
  (rule U3 as amended), so the line stands as printed.
  (3) The energy time of the compiled plain sampler on 521 tiles lies below the other three
  at beta 2 and 3 (7.50(16) against 7.91 to 8.39; 9.85(22) against 10.35 to 10.54), about two
  errors of the plain group each time; the three comparisons at one temperature share that
  group. All six cells and temperatures: sum of z-squared 9.9 on 6, p 0.13. Not a finding.
  Because two temperatures lean the same way it gets a direct test, fixed here before it is
  run ("G35x"): 521 tiles, beta 2 and 3, compiled plain against compiled general, 64 chains
  each, fresh seed names, same reading interval and duration as G35; tau_E compared by Welch
  and Student, p > 0.001 each. Prediction: equal (the first run's lean of 6% would stand at
  about four errors). A failure is a finding for the gates thread to class; the equilibrium
  lines of G35 are not touched by it.
- G36, outcome (6d4a695, log G36.log): PASSED 7 of 7. A: exact local slopes on 29 tiles
  1.999477, 1.999929, 1.999990, 1.999999 between beta 4 and 8. B (record): times of the odd
  quantity on 76 tiles 99.3(5.1), 272(13), 686(42), 1,844(75), 4,859(338) sweeps at beta 3 to
  5 (M6: 103(5), 259(11), 658(35)) and on 199 tiles 83.7(4.2), 217(11), 554(16), 1,420(84) at
  beta 3 to 4.5; local slopes 1.85 to 2.02 with errors 0.12 to 0.16, every 99.9% interval
  holds 2; lines through all temperatures 1.938(35) and 1.887(46). The runs cannot show the
  slopes rising to 2; they do not contradict a barrier of 2. C: final energies agree among the
  four samplers (p 0.27 to 0.82), stuck share 1,034 of 8,000 against M6's 48 of 400 (p 0.65),
  zero temperature against beta 40 in the time of the last lowering move p 0.032.
- G35x, outcome (script 8127cbc before the run, result 836e050, log G35_extension.log):
  PASSED 2 of 2. Energy time on 521 tiles, general against plain, 64 chains each: 7.819(84)
  against 7.948(122) at beta 2 (p 0.39), 10.365(171) against 10.610(221) at beta 3 (p 0.38).
  The sign is opposite to the first run at both temperatures: the lean was chance. Closed
  at 20:36 UTC.
- G34, first round, weighed at 21:41 UTC while the gate's own repeat runs (the script is left
  to finish as committed; nothing is changed in mid-run). Lines A pass ten of ten (largest
  |z| 1.59): the exact mirror holds. B at beta 1 passes (fit p 0.12, a_inf -0.00004(13)).
  B at beta 2: the adequacy line of the fit a_inf + A / N FAILS (chi-square 531 on 3) and no
  repeat can save it, so the intercept at beta 2 is UNJUDGED, as the protocol says. a(N) at
  beta 2: -0.00208(20), +0.00203(12), -0.00096(8), +0.00004(8), -0.00028(9) on 76 to 3,571
  tiles. Reading by the gates thread: the form of line B was my assumption and it is wrong
  at beta 2. The sign of a alternates from one cell to the next, as the strain of
  successive cells does (the cells approach the golden ratio from alternate sides) and as
  the ideal tilings' own a does (+0.0152, -0.0257, +0.0066, -0.0046, -0.0002); a term linear
  in that strain is allowed by symmetry. a times N is not constant either (-0.16, +0.40,
  -0.50, +0.06, -1.0), so the first-round data give no law of approach, only a bound: |a|
  is 0.002 on the two smallest cells and at most 0.001 from 521 tiles on. Class S3: no
  number of M2 to M7 uses the isotropy of M (W2 is its trace). The gate will read "FAILS as
  written, one line; one line unjudged"; the statement that survives is the bound. Fixed now
  for the repeat (fresh seeds, 64 chains, beta 2): record whether the signs -, +, -, ., -
  repeat (prediction: yes on 76, 199, 521 and 3,571 tiles; 1,364 open) and the value on
  3,571 tiles against zero (first round 3.1 errors). No new judged line, no new fit.
  Added after the runner's axis check (b3abd7c, gates/diagnostics/g34_axes.py): the two
  perpendicular axes are the same vectors on all five cells (difference 1e-16) and the mirror
  is exact on each, so the alternation is not made by the axes. The strain of the cells in
  the mirror axes is diagonal and alternates: +0.0557, -0.0213, +0.0081, -0.0031, +0.0012
  (first component), shrinking by 0.382 per cell, that is as 1 / N. a has the opposite sign
  of the strain on 76, 199, 521 and 3,571 tiles, but a over the strain is not one number
  (-0.04, -0.10, -0.12, -0.01(3), -0.24(8)): a response linear in the strain alone does not
  describe beta 2 either. Nothing is fitted.
- G34, outcome (4093929, log G34.log), weighed at 23:24 UTC: FAILED as written, 12 pass, 1 fail,
  1 unjudged of 14. Fail: the size law a_inf + A / N at beta 2 (chi-square 531 on 3, repeat
  2,273 on 3). Unjudged: its intercept. The records fixed before the repeat: (1) all five
  signs come again on fresh seeds, and the open one, 1,364 tiles, is positive (+0.00013(4)
  over both rounds), so the sign alternates on all five cells; (2) a on 3,571 tiles is
  -0.00014(4) over both rounds, 3.8 errors from zero. Values over both rounds (80 chains):
  -0.00208(8), +0.00208(5), -0.00069(4), +0.00013(4), -0.00014(4). The two rounds differ by
  3.4 errors on 521 tiles (one of five comparisons, p 0.002); the runner found no dependence
  on the start, on halves of the chains, or excess scatter: taken as chance, on record.
  Verdict: the mirror symmetry (a) holds; isotropy (b) holds at beta 1 within 0.0001 in the
  limit of the fit; at beta 2 the anisotropy is below 0.001 from 521 tiles on, alternates
  with the cell, and is still resolved at 0.00014 on the largest cell; no law of approach
  is claimed. Class S3, closed: a wrong assumption of this protocol, not a fault of the code
  or of a recorded number. Line C (stiffness by two routes) is judged separately below.
- G34 line C (records in G34.log), weighed at 23:25 UTC. K from the slope of W2 against ln N:
  beta 1: 2.489(4) on five sizes (chi-square 36.8 on 3), 2.539(10) on three; with W0 taken
  out 2.534(4) and 2.545(10). Beta 2: 10.31(2) and 10.40(5); with W0 taken out 11.05(3)
  (chi-square 288 on 3) and 10.50(5). K from single waves on 3,571 tiles rises towards long
  waves: 2.54 to 2.60 at beta 1 and 10.34 to 11.27 at beta 2 for q-squared from 0.054 to
  0.014. Two things are in that rise. (i) The same wave is stiffer when it is the longest
  wave of its cell than on the next larger cell: at beta 2 by 12% (q-squared 0.257: 7.84 on
  199 tiles, 7.02 on 521), 4% (0.098: 10.01 and 9.61) and 3% (0.0375: 10.96 and 10.68); at
  beta 1 by under 1%. So the longest wave of a cell reads high. (ii) Beyond that K still
  grows with the wavelength on one cell (beta 2, 3,571 tiles: 10.33, 10.68, 11.12 at
  q-squared 0.054, 0.0375, 0.020). The two routes do not contradict each other; neither is
  yet the long-wave K at beta 2. To quote: K(beta 1) = 2.54 to 2.60, K(beta 2) = 10.4 to
  11.3, the range being the systematic error. Fig. 22 of Tang and Jaric at beta 2, 0.80(5),
  stands for K = 10.9 (10.2 to 11.6): every value above lies inside. Class S3 (record): M5
  already puts a systematic error of about 20% on its low-temperature stiffness; entry
  added to docs/m5/exit-test.md.
- G31, outcome (3ef45b3, log G31.log), weighed at 00:02 UTC: PASSED 5 of 5, no repeat, no
  unjudged line. A: the integral against the same sum over the exact energies, z -0.91 (11
  tiles), -0.49 (29 tiles), +0.25 (22-tile supercell). B: one constant from four
  temperatures, p 0.96 (76 tiles) and 0.44 (199 tiles); mesh bias not resolved. C (record,
  flag "rare" at the coldest temperatures): ln Omega_all = 27.224(6) on 76 tiles and
  74.749(9) on 199, shifted copies merged. Comparison with the literature (gates thread):
  Tang and Jaric's 0.393(2) per tile is the infinite-size integral of the energy. Per cell
  the same integral is (ln Omega_all - ln Omega_0) / N = 0.2979 and 0.3472 (Omega_0 = 98 and
  288), still far from the limit because of terms in ln N / N; counting placed tilings
  instead, (ln Omega_all + ln N) / N = 0.41519(8) and 0.40222(5), and the straight line in
  1 / N through these two cells ends at 0.394. Two points give no error, so this is
  "consistent with 0.393(2) and with M5's 0.3914", not a measurement of the limit. The
  runner's check of the start-up amendment on the finished chains (integral from beta 4.5 to
  6 against G32's counted levels: z -1.1 and -2.1; random minus ordered starts z -0.6 and
  +0.1) shows no trace of trapped starts.
- G29, outcome (a9674cb, log G29.log), weighed at 00:19 UTC: PASSED 11 of 11, no repeat, no
  unjudged line, no flag. Specific heat from the fluctuations against the five-point slope of
  the energy on 521 and 1,364 tiles at beta 1 to 3: largest |z| 1.89 (521 tiles, beta 3:
  0.1320(7) against 0.1403(43), p 0.067); all ten together chi-square 7.8 on 10, p 0.50.
  Power, from the errors of the slope side (0.4% to 3% of c): a disagreement of 1.3% (1,364
  tiles, beta 1) to 10% (521 tiles, beta 3) would be seen at 3.3 errors (corrected by the runner: 1.9% to 11% with both errors combined).
- G37, outcome (031cac7, log G37.log), weighed at 00:49 UTC: PASSED 13 of 13, nothing unjudged.
  A: 3,000 random splittings end where one call ends. B: share at the lowest energy 0.977 to
  0.985 for 9 to 129 steps (17 against 129: z 0.18). C: the line e_inf + a / N holds on 521,
  1,364 and 3,571 tiles at beta 1 (p 0.030) and 2 (p 0.20) and predicts the 9,349-tile cell
  (z +0.17 and +2.24, p 0.040). D: means equal where read together, six error ratios within
  15%. E (record): unchanged, see G37 E2. Records of C for M5: one line through all five
  cells fails at every temperature (chi-square on 3: 36.6, 1,947, 4,030 at beta 1, 2, 3); at
  beta 3 not even the three large cells follow a / N (269 on 1). Infinite-size energy from
  the three large cells: 0.160103(36) at beta 1 and 0.049925(30) at beta 2. Entry added to
  docs/m5/exit-test.md. (Runner's correction to G29: with both errors combined the test
  sees a disagreement of 1.9% to 11% of c, not 1.3% to 10%.)
- F1b, outcome (b20fc9e, log F1b.log), weighed at 01:57 UTC: PASSED 36 of 36, no repeat, nothing
  unjudged. Bounds 8, 18, 8 and one list of ribbons per cell; grid starts 4 and 6 on 684
  tiles are one start. B: every run reaches the lowest energy on 684 and 796 tiles; on 304
  tiles 284 of 288 (four heated starts miss once in 32; the cap of 2,432 sweeps is below one
  trap life of 2,981, so these are M6's traps). A: 27 of 27, smallest p 0.033. On record:
  five of the 27 resampled p lie between 0.033 and 0.043, four of them on W2 (304 tiles at
  beta 2, 684 at beta 1, 796 at beta 1 and 2), where 1.4 are expected below 0.05; by the
  chi-square law the same lines stand at 0.07 to 0.24, and the runner's F test on the chain
  means gives 0.022 to 0.93 (Fisher over the nine W2 lines 0.064) with no difference between
  grid and heated starts (|t| at most 1.5). Not a finding. Because the question of the gate
  is exactly whether starts differ, one direct test is fixed here before it is run
  ("F1bx"): the four W2 conditions named above, the same starts, fresh seed names, the same
  lengths. For every start the deviation of its W2 from the mean of its cell and temperature
  is taken in the first run and in the new run; judged: the correlation of the two
  deviations over all starts of the four conditions together (about 70), Student's law,
  p > 0.001. Prediction: zero (a start that truly sat high would sit high again). A failure
  is a finding for the gates thread to class.
- F1bx, outcome (script 1928a40 before the run, log F1bx.log), weighed at 02:45 UTC: PASSED 1 of
  1. Correlation of the deviations of W2 between the first run and the new run over 71
  starts: +0.223 with error 0.122, p 0.068 on 66 degrees of freedom. Per condition +0.34,
  +0.16, +0.32, +0.10 (all positive, none resolved). The new run alone shows no spread
  between starts (chi-square law p 0.71 to 0.98). Reading: a dependence of W2 on the start
  is not shown; if there is one, its size is at most 0.6 of the error of one start (3e-5 to
  1.8e-4 in W2), which no quoted number resolves. The energy shows nothing (F test, Fisher
  0.49). Closed, record only.
- G39 for M6 (runner, 24 December): the dry run repeats the committed dry log digit for
  digit, 240 of 240 lines (38 of 41 lines pass in both; the three misses ask for lower 95%
  bounds that the dry run's 20 to 40 runs cannot reach; the production log has 41 of 41).
