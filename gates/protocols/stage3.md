# Stage 3 protocol: G24 to G27 (statistics tools), and three amendments

Written by the gates thread (Fable 5.2), 22 December 2026, before any of these gates has run.
The Opus 5.6 runner builds one script per gate from this text, puts the text of the gate in the
script's docstring, commits the script, and only then runs it. A statistical line passes at
p > 0.001; if it fails, one repeat with fresh seeds and four times the data must pass at p > 0.01.
Nothing in `src/` or `scripts/` is edited. Every number named "exact" comes from the exact tables
(`src/sampler/exact.py`; obstacle cells named by absolute faces, as G18 does).

Fixtures: the five exact fixtures of G18 (11-tile cell, 29-tile cell, 36-tile patch, 29-tile cell
with a pore, 29-tile cell with a pin). "tau_E" is the exact integrated autocorrelation time of the
energy from the exact chain; "tau_slow" the slowest relaxation time of the chain.

## G24. Do the error bars cover the truth as often as they say?

Sources: Wolff 2004 Secs. 3 and 4; Flyvbjerg and Petersen 1989 Sec. IV; Newman and Barkema
Sec. 3.4. The test itself is the standard pull test: with the exact answer known,
pull = (estimate - exact) / error.

Chains: compiled sampler (plain attempts) on every fixture at beta 1, 2, 3 (29-tile cell also
beta 4); Python Metropolis and Python rejection-free on the 11- and 29-tile cells at beta 2.
Two lengths per condition: the series holds 400 tau_E and 4,000 tau_E (not fewer than 2,000
recorded values), recorded with the spacing rule of `scripts/m5/common.run_chain`, after a
burn-in of 20 tau_slow. R = 400 chains per condition and length (Python: 100), text seeds.

Quantities, each with the production tool and its default arguments: energy per tile and the
number of flippable vertices (`errors.mean_with_error`), one odd quantity (the mean index, as in
M4's exit test), the specific heat (`errors.specific_heat`), and for the rejection-free sampler
the energy by `errors.weighted_mean`.

Lines, one per condition, length and quantity:
- A (mean pull). |mean of the pulls| x sqrt(R) < 3.29. This sees a bias of the estimate itself.
- B (width of the pulls, one-sided). The sum of pull^2 over the R chains, as a chi-square with R
  degrees of freedom, has upper-tail probability > 0.001. Too small error bars fail; cautious
  ones do not.
- C (coverage, one-sided). The share of chains with |pull| < 1 is not below 0.683, and the share
  with |pull| < 2 not below 0.954, by more than a binomial test at p > 0.001 allows.
- D (not too cautious). Median error / (scatter of the R estimates) is below 1.35.
  Record only if it fails (S3).
- Lines A to C are judged on the chains the tool calls trusted (`trusted` is True; all chains
  for the jackknife tools). With fewer than 50 trusted chains the line is "not judged" and the
  share of trusted chains is recorded. The dangerous case is "trusted and wrong".
- E (runs against each other). Chains in groups of 8 through `errors.combine_runs` with their own
  errors: the share of groups with Q < 0.1 is not above 0.1 by more than a binomial test at
  p > 0.001 allows.
- F (finding 3 of the Opus run, record only). The same chains through M4's version of the tool
  (`git show 71d9a5f:src/sampler/errors.py`, loaded as a separate module): lines B and C are
  computed and reported, with the ratio of the two tools' errors per quantity. No pass line;
  the gates thread uses the table to say which M4 numbers must be requoted.

- G (synthetic series with a small slow part; added 22 Dec after ChatGPT's blind check C4,
  `/mnt/project-files/chatgpt-review/gates-dec22/C4_error_bars.md`, before any G24 result was
  seen by the gates thread). Sum of two independent AR(1) series: (i) 95% of the variance with
  tau 3 and 5% with tau 100; (ii) 98% with tau 3 and 2% with tau 300. Lengths 8, 16, 40, 80,
  160, 400 and 800 times the slow tau; 4,000 series each. Lines B and C on the trusted series
  only. ChatGPT's own runs say the trusted series at 16 slow times report 61% of the true
  error, so the short lengths are EXPECTED to fail; the result of the line is L*, the smallest
  length in slow times from which B and C pass for both mixtures. G24 passes line G if L*
  exists (at most 800) and line H is clean.
- H (audit with L*). For every mean with an error bar published in the M4 to M7 records: the
  length of its series divided by the slowest time known for that quantity and condition (the
  exact table on small cells; on large cells the largest measured tau_int among the monitors
  of the same symmetry, and for layouts with an obstacle also the position x of F2). List
  every number whose series is shorter than L* slow times. Each is "error bar not certified"
  and goes to the gates thread, which decides between requoting (S1) and leaving it (S3).
- Record for the gates thread (no line): two points of ChatGPT's reading of `tau_int` to confirm
  or refute on the page and in the code: the error is returned with the uncorrected variance
  while tau is formed with the corrected one (Wolff Eq. 49); and the noise scale of the tail
  test ignores the correlation between neighbouring lags. Do not change the tool.

## G25. Does each analysis return the answer that was put in?

Source: the closure test of data analysis (feed the analysis data made from a known truth).

Step 1, inventory (commit it as `gates/records/G25_inventory.md` before step 2): every function
in `scripts/m2` to `scripts/m7`, `src/annealing/survival.py` and `src/measures` that fits,
extrapolates, subtracts a constant, or quotes an interval, and the published number each one
feeds. It must hold at least: the stiffness from the width against ln N (M2, M5); the
infinite-size energy per strain family in 1/N (M5); the zero-temperature width W0 and its
subtraction, and the slope x exp(2 beta) of Fig. 22 (M5); `tau_int` and `blocking`; the
Kaplan-Meier curve, `quantile_time` and `wilson` (M6, M7); the holding-time and odd-time
estimates (M6); the like-for-like mismatch density ratio near a wall (M7).

Step 2, per entry: 1,000 synthetic data sets drawn from the model the analysis itself assumes,
with the truth set to the published value and the noise to the published errors (survival data:
exponential times with the published median, censored at the run length used).
- A. |mean pull| x sqrt(1000) < 3.29.
- B. The quoted interval (one sigma, or 95% where the tool quotes that) covers the truth at
  least as often as it says, one-sided binomial at p > 0.001.
- C (record only, no pass line). The same with the model broken in the way the data could be
  broken: a 1/N^2 term as large as the last point's error in the size fits; a second slow mode
  of 5% weight and ten times the time for `tau_int`; Weibull shape 0.7 and 1.5 for the survival
  tools. Report the bias in units of the quoted error. These numbers become the systematic
  errors of the thesis's validation chapter.

## G26. Do the results depend on the random number generator?

Sources: Ferrenberg, Landau and Wong 1992 (good generators that give wrong Monte Carlo answers);
Newman and Barkema Sec. 16.1.

Generators: (1) xoshiro256** of the compiled kernel as shipped; (2) and (3) the Python sampler's
MT19937 and PCG64; (4) the compiled kernel in a copy of the tree (as G07 copies it) with the
generator function replaced by PCG-XSL-RR 128/64; (5) power line: the same copy with a linear
congruential generator of period 2^16.
- A. 29-tile cell, beta 1, 2, 3, generators 1 to 4: histogram of 20,000 spaced states against
  the exact weights (`pooled_chi2`), p > 0.001. Python generators: 4,000 states.
- B. 521-tile cell, beta 2 and 3, generators 1 and 4, 16 chains each of the M5 length: energy
  per tile, specific heat, width W2 and the mean index agree (difference over combined error,
  |z| < 3.29 each).
- C. Neighbouring seeds: 64 chains of generator 1 on the 76-tile cell at beta 2 with text seeds
  "s0" to "s63": the 2,016 correlations between the energy series of two chains, each times
  sqrt(n_eff), have a variance below the 0.999 point of their chi-square.
- P (power). Generator 5 must fail line A at p < 0.001 on at least one beta. If it passes all
  three, line A cannot see a bad generator and G26 is not passed.

## G27. Bias of the specific heat on short runs

Source: Newman and Barkema Sec. 3.4.1 and Wolff 2004 Sec. 2 (a variance taken about the sample
mean is low by 2 tau_int / n of itself).

29-tile cell and 36-tile patch, beta 1, 2, 3, compiled sampler. Lengths holding 40, 100, 400 and
4,000 tau_E. Chains: 8,000, 4,000, 2,000, 500.
- A. Jackknife value of `errors.specific_heat` (32 blocks): |mean - exact| below 3.29 standard
  errors of the mean at the lengths 400 and 4,000 tau_E.
- B. The plain value (third return of `errors.jackknife`): its measured bias at 40 and 100 tau_E
  divided by the predicted -c x 2 tau_E / n lies in 0.7 to 1.3.
- C. Report the shortest series, in units of tau_E, behind any specific heat in the M5 record
  (from the stored chains or their logs). Line A must have been judged at a length not above it;
  if not, add that length.
- D (record only). The pilot's formula (`scripts/model_choice/run_pilot.py`, variance per run,
  no correction): size of its bias at the pilot's run length.

## Amendments to earlier gates (rerun only the named lines, keep the first runs)

- G12 line 7, fresh seeds: 200 series of 8,192 independent values; the mean of error / exact is
  in 0.97 to 1.10, every single ratio in 0.75 to 1.35, at least 180 trusted. Reason: the tool
  takes the larger of two estimates by design, so single ratios above 1.2 are expected.
- G10 gains line D: four workers forked from one parent (`multiprocessing`, start method fork)
  build the kernel into an empty build folder, 20 rounds, for both kernels. Expected to FAIL
  before the door fix (temporary name from `id(code)`, equal in every fork) and pass after.
- G20 line P: beta 1 instead of beta 0.

## Amendment of 23 December 2026, 16:50 UTC (gates thread; G26 has not run)

- G26 line B. The two groups of 16 chains are compared by errors taken from the scatter of the
  chains, so the difference over the combined error follows Student's law, not the normal law.
  As in stage 4 (Rule 4 as amended on 23 December) the line is judged by the two-sided p of
  Student's law with Welch's degrees of freedom: pass at p > 0.001, one repeat with fresh
  seeds and four times the data at p > 0.01. The limit "|z| < 3.29" is withdrawn (at 30
  degrees of freedom it stands for p = 0.0026). Proposed by the runner before the gate ran,
  tried on 4,000 made-up comparisons (4.8% below 0.05, 0.7% below 0.01). Lines A, C and P are
  unchanged.

## G26, outcome (7cfd045, log G26.log), weighed by the gates thread on 24 December 2026, 02:08 UTC

FAILED as written, 21 of 22; the first run is kept and the gate is not relabelled. What
passed: A 12 of 12 (four generators against the exact weights on 29 tiles, smallest p 0.047),
B 8 of 8 (shipped generator against PCG on 521 tiles, Student's law, smallest p 0.062), C
(2,016 pairs of neighbouring seeds, variance 1.014 against a limit of 1.100). What failed:
the power line P. The planted generator of period 2^16 passes line A at all three
temperatures (p 0.86, 0.11, 0.52).

Reading. The fault lies in my choice of the planted generator, not in the code and not in
line A. (i) The kernel draws the vertex and the acceptance from two streams with separate
states. A vertex stream that repeats is a fixed order of visits, and single-vertex Metropolis
moves keep the Boltzmann law for ANY order of visits that does not depend on the state. (ii)
A full-period congruential stream takes every value once per period, so the acceptance
numbers are as evenly spread as numbers of 16 bits can be. A period of 2^16 therefore does
not distort the law by an amount 20,000 states can show. The runner's measurements
(gates/diagnostics/g26_power.py, G26_power_A.txt): at beta 1 periods 2^4, 2^6 and 2^8 fail
line A (the last at p 4e-41) and 2^10 to 2^16 pass; at beta 2 periods up to 2^10 fail (2^10
at p 2e-96) and 2^12 to 2^16 pass. So line A sees a congruential generator of period up to
2^8 or 2^10 and nothing longer; that is its power, on record. (Why the limit moves with
temperature is not settled: a coarser acceptance number matters more where the acceptance
probability is small, and the vertices repeat more often in the longer chain.)

On the resampled p used in stage 4 (runner, gates/diagnostics/resampled_p.py and
gates/records/resampled_p.txt, measured on correct made-up data): where the error is the
larger of scatter and internal error, the resampled p falls below 0.05 in 6.8% to 9.3% of
correct sets and below 0.01 in 1.7% to 2.8%, while the chi-square law gives 2.5% to 3.7% and
0.3% to 0.75%. The resampled p leans low, the law leans high; every pass of F1b A, G35 A,
G34 B (beta 1), G37 C and G29 B is therefore safe, and the one fail (G34 B at beta 2,
chi-square 531 on 3) fails by any law. G31 B uses scatter errors only and is not affected.

Class S3, closed: no sign that a result depends on the generator (four generators of three
families give the exact law; two agree on 521 tiles in E, c, W2 and the mean index). The line
P is not restated after the fact. Records still to come from the runner, fixed here before
they exist: line B's comparison on 521 tiles with the planted generators of period 2^16 and
2^12 against the shipped one. Prediction: the means agree (E, c, W2, mean index), for the
reason given in (i) and (ii); the correlation time of the energy is reported beside them and
not predicted.

### Correction, 24 December 2026, 02:51 UTC: my prediction for line B failed

The record fixed above has come (gates/records/G26_power_B.txt, 521 tiles, 16 chains, planted
generator against the shipped one), and the means do NOT all agree. Period 2^16: specific
heat 0.12876(65) against 0.13322(49) at beta 3 (z -5.5, p 7e-6) and z -3.1 at beta 2; energy,
W2 and mean index within 1.9 errors; tau_E 6.75(10) against 7.78(13) sweeps at beta 2
(z -6.4). Period 2^12: energy z +7.2 and +8.1, c z +9.5 and -10.7, W2 z +4.0 and +6.9.
So points (i) and (ii) of my reading above hold for the 29-tile test only and are withdrawn
as a general statement: on 521 tiles a generator of period 2^16 does distort the law, and it
shows first in the specific heat. (Both planted streams use one formula; whether that or the
period itself does it is not examined.) What follows for the gate: line A has little power
(periods up to 2^8 or 2^10), but line B has real power: it sees the period-2^16 generator at
p 7e-6 against its limit of 0.001, and it passed 8 of 8 for the shipped generator against
PCG. The verdict stays: FAILED as written on line P, class S3, closed; the statement "no
sign that a result depends on the generator" now rests on line B with a measured power, and
on line A for gross faults only.

