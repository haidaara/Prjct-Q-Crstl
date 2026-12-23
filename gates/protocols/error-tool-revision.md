# Revision of the error tool, gate G24b, and the one requote

Written by the gates thread (Fable 5.2), 22 December 2026, after the first round of G24 and
before any of the work below has run. The Opus 5.6 runner does the code, the runs and the
requote; verdicts are the gates thread's. Sources: Wolff 2004 Secs. 2 to 4; Flyvbjerg and
Petersen 1989 Secs. IV and IX; Newman and Barkema Sec. 3.4; Landau and Binder Sec. 5.9.6;
Student's law for an error taken from few blocks or few runs.

## 1. Verdict on G24

G24 FAILS as written: in the first round (400 chains per condition) 25 of 34 conditions miss a
line (`/mnt/project-files/gates/G24_first_round.txt`). The repeats are waived by the gates
thread: the failures are systematic, and for the specific heat the repeat's limit on the pull
width lies at the width a perfect 32-block jackknife has (Student, 31 degrees of freedom: 1.034).
The first round stays in the record as G24's result. Line G (L*) and line H (audit) are kept and
finished: this text needs both.

Class. S2 for two properties of the tool (items a and b below: silent misuse is possible).
S3 for the rest. S1 only through line H: a published number whose series is shorter than L*
slow times, or that sits in the rare-event regime, is "not certified" until the requote.

## 2. What the failures are

Own runs of the gates thread, 1,000 chains per condition, same fixtures, samplers and lengths as
G24 (`gates/diagnostics/g24_study.py`, tables by `g24_study_tables.py`; text seeds "study/...").
"Pull" is (estimate - exact) / error. Coverage of the jackknife is read against Student's law
with 31 degrees of freedom. "All" means every chain, trusted or not.

| Condition (readings) | Quantity | Chains used | Mean pull | Within 1 / 2 errors | Remark |
| --- | --- | --- | --- | --- | --- |
| 29 tiles, beta 1 (5,095) | energy | all | -0.01 | 0.676 / 0.948 | the tool is right |
| 29 tiles, beta 2 (5,369) | energy | all | -0.05 | 0.682 / 0.948 | right |
| 29 tiles, beta 3 (5,487) | energy | all | -0.03 | 0.706 / 0.957 | right, although only 44 times of the odd mode long |
| 36-tile patch, beta 1 (8,307) | energy | all | -0.05 | 0.698 / 0.945 | right |
| 36-tile patch, beta 3 (10,684) | energy | all | +0.03 | 0.707 / 0.960 | right |
| the same five | specific heat | all | -0.03 to -0.09 | 0.668 to 0.686 / 0.938 to 0.954 | right as a 31-degree error |
| 36-tile patch, beta 1 (2,000) | energy | all | -0.06 | 0.655 / 0.934 | 1,100 tau: errors 3% small |
| 36-tile patch, beta 1 (2,000) | energy | trusted only (214) | -0.51 | 0.575 / 0.888 | the choice biases the mean itself, z = -6.4 |
| 11 tiles, beta 3 (2,825) | energy | all | -0.22 (blocks) | 0.635 / 0.922 | about 9 excited readings per chain; some chains constant |
| 29 tiles, beta 4 (5,506) | energy | all | -0.37 | 0.664 / 0.888 | about 20 excited readings per chain |

Readings:

a. Constant series. A chain that never left the lowest energy has variance zero (or 1e-33 from
   rounding), gets the error 0 and `trusted` True. Its pull is infinite. This is the "z +inf"
   of the first round. S2.
b. `trusted` used as a filter. Where few chains have a plateau (21% at 1,100 tau), the chains
   that have one are not a fair sample: their mean energy is low by 0.44 of a chain's scatter.
   The error itself is fine there when every chain is used. G24 judged lines A to C on the
   trusted chains only, so it measured this selection. No production script filters chains this
   way (M5 averages all eight chains and uses `trusted` as a label; M4 lists untrusted runs;
   M6 and M7 average independent runs), so no published mean carries this bias. S2.
c. Rare events. At low temperature the average is carried by a few excursions. The chain's
   own error then rises and falls with the estimate (few excursions seen: low mean and small
   error), the pulls lean to the negative side and the 2-error coverage drops to 0.89. The
   estimate itself has no bias (8,000 fresh chains on the 11- and 29-tile cells at beta 3:
   z = -0.7 and +0.9, `gates/diagnostics/g24_bias_check.py`). The sign of it is the skewness
   of block means: skewness of 64 block means divided by 8 ("skew of the mean") has median 0.39
   and 0.41 in the two failing conditions, 0.18 at 29 tiles beta 3, and 0.02 to 0.07 where the
   tool is right. S3; published low-temperature points are listed by line H.
d. Slow modes. On the obstacle fixtures the series of G24 are 1 to 71 slow times long. No tool
   can see from one series a mode the series did not cross. The cure is a rule of use (length
   against the slowest time known from elsewhere), not a formula. Even quantities on the clean
   cells do not feel the odd mode (row 3 of the table).
e. Specific heat. The jackknife formula is right (independent draws from the exact law: pull
   width 1.007). Its error has 31 degrees of freedom, so intervals follow Student's law, and
   G24's lines B and C, which used the normal law, could not pass. Blocks shorter than about
   100 correlation times of (E - mean)^2 give errors 5% small (64 times: rms error over
   scatter 0.95).
f. Two points from ChatGPT's reading, both confirmed in the code: the error of `tau_int` is
   formed with the uncorrected variance (low by tau_int / n of itself); the noise scale of the
   tail test ignores the correlation between lags, so the tail step sometimes fires on noise
   (in 5% of synthetic series with one decay time of 3 and 2,000 times its length, where it
   raises the error by 0.6%; `gates/diagnostics/g24_tail_step.py`). On the real chains of the
   table the ratio of rms error to scatter is 1.00 to 1.08: at most a few percent cautious.
   The first point is corrected (E1). The tail step is left as it is: it errs to the safe
   side, and changing it would need M5's calibration again. S3, recorded.

## 3. Changes to `src/sampler/errors.py`

Committed under haidar's name with unit tests in `tests/`; the diff goes to the gates thread
before the requote, as for the door fixes. No change to any function's existing return keys
or positional results: old callers run unchanged.

- E1. `tau_int`: the error is sqrt(2 tau (Gamma(0) + C/n) / n) with the same corrected
  Gamma(0) that forms tau (Wolff Eq. 49 applied to both).
- E2. Frozen series. When max = min: `blocking`, `tau_int` and `mean_with_error` return error
  0.0, `plateau`, `ok` and `trusted` False, and the new key `frozen` True (False otherwise).
  An error of 0.0 then means "no change seen in this run", not "exact". `specific_heat` and
  `weighted_mean` are unchanged in value; their docstrings say the same.
- E3. `mean_with_error` gains the key `skew_of_mean`: the skewness of the means of 64 equal
  consecutive blocks, divided by 8 (None with fewer than 640 values).
- E4. `mean_with_error(series, min_blocks=32, slow_time=None)`: `slow_time` is the slowest time
  that the quantity can feel, in units of the spacing of the series, known from elsewhere. New
  keys `length_in_slow_times` (None without `slow_time`) and `long_enough` (None without
  `slow_time`; else n >= L_STAR x slow_time). `trusted` is unchanged. L_STAR is a module
  constant set to the result of G24 line G, with that source in a comment.
- E5. `student_factor(dof, coverage)`: the factor that turns an error with `dof` degrees of
  freedom into the half-width of an interval of the given coverage (0.6827: 1.016 at 31, 1.077
  at 7; 0.9545: 2.084 at 31, 2.43 at 7). `specific_heat`'s docstring states its degrees of
  freedom (n_blocks - 1) and the block length rule of U5.
- E6. New `combine_series(series_list, slow_time=None)`, the one door for a point made of
  several chains (rules U1 to U4): value = plain mean of the chain means; `error_scatter`
  (scatter / sqrt(R), R - 1 degrees of freedom); `error_internal` = sqrt(sum of the chains'
  squared errors) / R, the error of the plain mean (not the weighted form, whose weights rise
  and fall with the estimate under rare events); `error` = the larger; `dof`; `Q` (chi-square
  of the chain means about the plain mean with the chains' own errors, R - 1 degrees; None if
  a chain is frozen); `flags`, a list out of "frozen" (any chain), "rare" (median over the
  chains of |skew_of_mean| above 0.25), "short" (`slow_time` given and a chain not long
  enough), "slow time not given", "no plateau" (fewer than three quarters of the chains
  trusted), "disagree" (Q < 0.001); `certified` = no flag. No chain is ever left out.
- E7. `combine_runs`: docstring only: `mean_weighted` is not to be quoted when the runs' own
  errors can rise and fall with their means; new key `dof`.
- E8. `Listing.probabilities` on supercells: the factor 1/k, with a unit test against the
  22-tile supercell (left over from the door fixes; unused in production).

## 4. Rules of use (for the requote, and for M8 onward through the Master plan)

- U1. `trusted` is a label of one series. It never decides which chains enter an average.
- U2. A published equilibrium number is the plain mean over at least 8 independent chains, half
  from a hot and half from an ideal start, through `combine_series`, quoted with its error and
  its degrees of freedom.
- U3. Length. Every chain is at least L* times the slowest time the quantity can feel: on clean
  periodic cells the slowest even time for even quantities and the odd-mode time for odd ones
  (the mean index); with an obstacle or a rim the slowest time of all, which includes the
  position x of the tiling (F2). The time comes from the exact table where one exists, else
  from the longest measured integrated time among the monitors of that class, measured on
  chains at least ten times longer than it.
- U4. A point with a flag is published with the flag in words ("few excursions", "not long
  enough", "chains disagree"), or rerun longer. It is not silently quoted.
- U5. Specific heat: 32 blocks, each at least 100 integrated times of the energy, so a chain of
  at least 3,200 tau_E. G24b line C2 may raise this.

## 5. Gate G24b: the revised tool, judged on every chain

Fixtures, samplers, betas and exact values as G24. R = 1,000 chains per condition (Python
samplers: 200), fresh text seeds "g24b/...". Two lengths: 4,000 and 16,000 tau_E (not fewer
than 2,000 readings). Added conditions, so that the obstacle cells are also judged where they
are long enough: 29-tile cell with pin and with pore at beta 2, one length each of 2 L* slow
times. `slow_time` is passed from the exact table by rule U3 (clean cells, even quantities:
the slowest even relaxation time, which the runner adds to `exact_values`; if that is not at
hand before the run, the largest exact integrated time among energy and flippable count,
and the choice is written in the docstring).

Per condition, length and quantity, on ALL chains:
- A2 (bias of the estimate). |mean of the estimates - exact| < 3.29 x scatter / sqrt(R).
- B2 (coverage). The share of chains within 1 and within 2 errors of the exact value, with the
  errors widened by `student_factor` for the jackknife tools (31 degrees), is not below 0.683
  and 0.954 by more than a one-sided binomial test at p > 0.001 allows.
- C2 (lean). |mean pull| < 0.2, the frozen chains left out and counted.
- Group statistics of `combine_series` on the 1,000 chains taken in 125 groups of 8: the flags
  of each group; the pull of each group's value with its `error`.

Pass lines:
- S (nothing fails silently). For every condition, length and quantity at least one holds:
  (i) A2, B2 and C2 pass; (ii) at least 90% of the groups carry a flag. The dangerous case is
  a condition that is wrong and unflagged.
- U (usable). On the list fixed here, no more than 10% of the groups carry a flag other than
  "no plateau", and A2, B2, C2 pass: energy, flippable count and specific heat on the 11-tile
  cell at beta 1 and 2, the 29-tile cell at beta 1, 2, 3, the patch at beta 1, 2, 3, all at
  both lengths except where the length is below L* slow times by U3; and the two added
  obstacle conditions.
- G (groups). Over all groups of the conditions of line U pooled: the share of group values
  within 1 and within 2 of their error (Student, by the group's `dof` when the scatter error
  is the larger) is not below 0.683 and 0.954, binomial at p > 0.001; and |mean of the group
  pulls| x sqrt(number of groups) < 3.29.
- F (frozen). 200 chains of the 11-tile cell at beta 6, 2,000 readings: every constant chain
  has `frozen` True and `trusted` False, and every group has the flag "frozen".
- C2 for the specific heat sets rule U5: the shortest of the two lengths at which B2 passes on
  every condition of line U becomes the stated minimum, in tau_E.
- Record only: pull widths, rms error over scatter (cautious above 1.25 is an S3 note), the
  share of trusted chains, and the same lines on the trusted chains alone (to keep the size of
  the selection effect in the record).
A failed statistical line is repeated once with fresh seeds and four times the chains at
p > 0.01, as everywhere.

## 6. The requote (once, after G24b passes)

1. Every mean with an error bar in the records of M4 to M7 is computed again from the same
   chains (the stored ones, or rerun from the logged seeds, which G39 shows reproduce digit for
   digit) with the revised tool: M4 lines through `mean_with_error`, M5 points through
   `combine_series` with `slow_time` by U3, M6 and M7 unchanged in method (independent runs)
   but with `dof` stated.
2. Table `gates/records/REQUOTE.md`: old value and error, new value and error, ratio, flags,
   length in slow times, and for each exit-test line whether its verdict changes. Line H of
   G24 is this table's last columns.
3. To the gates thread: every row whose error changes by more than 10%, every flagged row,
   every changed verdict. The gates thread decides per row: requote in the record (S1), rerun
   longer, or note (S3).
4. The records of M4, M5 and M7 are amended in one commit each, with an amendment entry in
   their exit-test documents; no original log is rewritten.

## 7. Order

Line G of G24 (L*) and the diagnostics asked from the stored first-round chains; E1 to E8 with
tests; diff to the gates thread; G24b; requote; amendments. G25 (closure) runs on the revised
tool. Nothing here waits for ChatGPT; this text goes to it as review R4 when its allowance is
back, and a point it raises is weighed before the requote is closed.

## 8. One sharper check of the mean energy (added the same evening, before its run)

In the diagnostic runs of Sec. 2 three of eight conditions, all at beta 3, had the mean energy
above the exact value by 2.0 to 2.4 standard errors (1,000 chains each). Fresh seeds gave
z = +0.9 (29-tile cell, 4,000 chains), -0.7 (11-tile cell, 4,000 chains) and +1.3 (36-tile
patch, 1,200 chains, relative difference +0.11%): no bias shown, and the first three were the
ones that raised the question, so they do not count as evidence. A bias of the sampler would be
the most serious finding there is, so one run with a line fixed beforehand settles it:
`python gates/diagnostics/g24_bias_check.py <fixture> 3.0 <chains> final` with the 29-tile cell
(16,000 chains) and the 36-tile patch (6,000 chains), seeds "final/...", length as G24's long
one. Line: |z| < 3.29 on each. A failure is repeated once with seeds "final2/..." and twice the
chains at |z| < 2.58; if that fails too it is an S1 finding on the kernel named, and everything
else stops for it. The result goes into G24b's record as line A3.

## 9. Notes added on reading the runner's diff (22 December, before G24b runs)

- The diff of E1 to E8 is approved as written by the runner, with three additions of the
  runner accepted: the flag "skew unknown" (no chain has 640 values), 1/k in `weights()` as
  well as in `probabilities()` (k = 1 on every cell whose listing is used in M4 to M7), and
  `ok` False when the variance underflows to zero.
- G24b: a group's specific heat is formed by the rules of `combine_series` from the eight
  jackknife values, with the flags of the energy of the same chains and "disagree" from its
  own Q; the rejection-free rows have no group tool and pass line S only by (i).
- If L* is above 200, the two added obstacle conditions run 400 chains instead of 1,000.
- The threshold 0.25 of the flag "rare" stays as written. On the diagnostic chains the median
  over a group of eight separates sharply: 100% of the groups flagged at a typical value of
  0.39 and 0.41, 1% at 0.18, none below 0.10.
- Rows flagged "short" in the requote are not requoted by rule: where a point is the mean of
  independent chains and its scatter error is the larger one, that error does not rest on the
  chains' own windows. The gates thread decides per row with the table of line G (ratio of
  reported to true error per length) in hand.

## 10. Lines G and H of G24, weighed (22 December, 21:50 UTC)

- Line G: L* = 800 slow times (400 for 5% of the variance at a decay time of 100, 800 for 2%
  at 300). Reported over true error on the trusted series: 0.82 and 0.86 at 160 slow times,
  0.98 and 0.94 at 400, 1.01 and 0.99 at 800. L_STAR = 800.
- Line H: 132 of 137 groups of published numbers hold at least 800 slow times per chain. The
  five others are class S3: M4 part 9 on the 4,406-tile reference tiling with both samplers
  (1,200 sweeps, 8 slow times), which M4's own record names as too short for a plateau, and
  M5's mean index on 76 tiles at beta 3, 3.5 and 4 (97, 39, 15 odd-mode times), which M5's own
  record names as too short and explains by the odd mode. No published physics number rests on
  them.
- Added to the requote, record only: the mean index on 76 tiles at beta 3, 3.5 and 4 from 8
  chains of 1,000 odd-mode times each, through `combine_series`; expected 2.5 by the half turn.
- The M5 production chains are made again as soon as G24b's own runs are through; they do not
  depend on the tool. The requote itself waits for the verdict on G24b.

## 11. Verdict on G24b (23 December, 04:35 UTC)

G24b PASSES, 214 of 214 lines, read line by line by the gates thread
(`gates/records/logs/G24b.log`, table `gates/records/G24b_table.json`). The revised tool is
accepted and the requote is released.
- S: 156 of 156 rows. Error bars are too small only where every group is flagged.
- U: 54 of 54 rows; one condition (36-tile patch, beta 2, 4,000 tau_E) passed on its repeat
  with 4,000 fresh chains (p 0.74 for the energy, 0.054 for the specific heat).
- G: 6,300 groups of eight, 0.742 and 0.973 within 1 and 2 errors.
- F: 198 of 200 chains at beta 6 constant, exactly those frozen, every group flagged.
- A3: z +0.78 (29 tiles, 16,000 chains) and +0.16 (patch, 6,000 chains): no bias of the sampler.
Limits, stated and not failures: at the edge of the rare regime (14 to 30% of groups flagged)
the two-error coverage is 0.94; rule U5 is 4,000 tau_E per chain for the specific heat, and
its pulls still lean there (mean pull -0.13 to -0.18 on the patch at beta 2); the mean index
on the clean cells passes only by its flags.

## 12. ChatGPT's review R4, weighed (23 December, 14:20 UTC)

R4 is in `/mnt/project-files/chatgpt-review/gates-dec22/R4_error_tool.md`. Its verdict: sound
with fixes; the tool and G24b's pass stand; the requote is not closed before its replay is
redone. The ChatGPT thread confirmed seven of its claims in our code. My decisions:

Accepted, with work for the runner (R4-1 to R4-4):
- R4-1. The replay of M5's exit lines and fits in the requote went through
  `scripts/m5/analysis.combine`, which keeps the old weighted internal error (never larger than
  E6's). The point table is right; the verdict table and the fit table are remade through E6,
  with an assertion that both paths hold the same errors. Until then the chi-squares quoted in
  the M5 amendment are those of the old combination. Class: S1 candidate for those fit
  statistics only; no verdict is expected to move (ChatGPT rebuilt 21 of 33, none changed).
- R4-2. Three holes of the tool: the frozen branch of `analysis.combine` (eight constant
  chains: trusted, error 0, Q 1); a specific heat with jackknife error 0 returned without a
  flag; the specific heat took only the ENERGY's flags, though its slow quantity is
  Y = (E - mean)^2. Changes E9 to E11: frozen means not trusted in that wrapper; a zero
  jackknife error is "frozen"; the group rule for c applies the skewness statistic to Y with
  the same limit. Class S2 (silent misuse; no published number has a frozen chain).
- R4-3. G24b never read `certified`. Added line Z (certified equals "no flags" on every
  group, with one deliberately short group) and line K (pull and coverage of the certified
  groups alone, per condition): R4's point that publishing only what passes a diagnostic
  brings the selection bias back at the level of groups is right in principle
  (E[X | A] - E[X] = Cov(X, A) / P(A)) and G24b had not measured it.
- R4-4. Rule U3 was too crude. L* = 800 belongs to an error taken from ONE chain. For a group
  of independent chains judged by its scatter no least length follows; what is needed is that
  the starts are forgotten (burn-in) or are themselves equilibrium draws, and that slow
  coordinates such as the position x are spread over the starts. M7 and its clean cell are
  the case in point. The burn-in rule is set from an exact table (G24c: bias of a chain mean
  against burn-in and length on pin29, pore29 and the clean 29-tile cell).

Rules of use as amended:
- U3 (replaces the first sentence): a single-chain error is certified only on a chain of L*
  slowest times. A group error from the scatter of at least 8 independent chains is certified
  when the burn-in passes the G24c rule and the starts are checked against each other (hot
  against ideal; for a quantity tied to a place, starts at different positions). The fallback
  "longest measured integrated time" is a lower limit of the slowest time, not a measurement
  of it (R4: for a slow part of 2% at 300, 800 integrated times are 24 slow times).
- U4 (added): a scan is published whole, failed and flagged points included. A point rerun
  after a failed diagnostic uses fresh seeds and a length fixed beforehand, and both results
  are kept.
- Intervals (replaces "its error has R - 1 degrees of freedom"): the half-width for a
  coverage q is max(t(R - 1, q) x scatter error, z(q) x internal error). Coverage by R4's
  quadrature, confirmed: 0.735 and 0.976 with right own errors, 0.691 and 0.959 with own
  errors 30% small. Student's law on the maximum, as stage 4 uses it for its z lines,
  over-covers a little (0.753, 0.989): safe for a gate.
- The limit 0.25 on the skewness of the mean is an empirical warning (R4: it is 16 equal
  excursions, or 72 with exponential lengths); it certifies nothing. From M8 on a low-
  temperature point also records its number of excursions above the lowest level.

Corrections to this text:
- Section 1: the first round has 40 pairs of condition and length, 25 failing, not "25 of 34".
- Section 2, item on the specific heat: "G24's lines B and C could not pass" is wrong; ideal
  Student pulls with 31 degrees of freedom pass both lines 63% of the time. The lines were
  mis-specified, not impossible.
- Section 11: "the mean index on clean cells passes only by flags" is too broad: 10 of its 14
  rows pass directly. And line A3 shows no DETECTED bias at its precision, not "no bias".
- The new mean-index chains of the requote start from the ideal tiling and its half turn in
  equal numbers, so their agreement with 2.5 tests the error bar, not equilibration.

Not taken: Johnson's skewness correction (R4 itself finds it insufficient); a stored tool
version in every group record (noted for M8). The tail step stays (R4 proves it can only raise
the error).

Outcome of R4-1 and R4-2 (23 December, 15:30 UTC). R4-1: the replay and the point table
hold the same mean and error in 787 rows by assertion; no verdict of M5's 33 lines moves; 87
of 130 fits have p below 0.05, as before; the chi-squares move in the second digit at most
(the M5 amendment is corrected). The requote is closed. R4-2: changes E9 to E11 read and
committed with tests; M5's exit lines repeat on the changed code (33 of 33); no published
specific heat takes the new "rare" flag (88 rows: 79 without a flag, 6 exact at beta 0, 2
"c short", 1 "rare, c short" as before, its "rare" from the energy). R4-3 and G24c follow.

Outcome of R4-4, gate G24c (23 December, 15:50 UTC; `gates/records/G24c_burn_in.txt`, exact,
two routes agree to 2e-10). Smallest burn-in, in slowest times, from which the bias of a group
of 32 chains stays below 0.1 of its error (worst over pin29, pore29, the clean 29-tile cell and
beta 2, 3, 4; kept lengths 0.5, 2, 10, 50 slowest times): ideal starts 5, 5, 5, 2 for x and for
the slowest mode of the clean cell, 5, 5, 2, 2 for the wall count, 2, 2, 1, 0.5 for the energy;
M7's mix of hot and ideal starts 5, 5, 2, 2 for x. Hot starts need almost none on 29 tiles,
because 200 sweeps at beta 0 spread x fully there; on 1,364 tiles they do not (clean-cell
test), so that column does not carry over.
RULE (U3, group errors): burn-in of at least 5 slowest times of the quantity's slowest
coordinate, from every start; a hot start counts as forgotten earlier only where the hot
phase is shown to spread that coordinate. M7's part 4 judged by it: met at beta 2 except on
the small pore, at beta 3 on four of six obstacle layouts, at beta 4 on none; its beta-4
numbers are superseded by the long runs (M7 record, Section 4).

Outcome of R4-3 (23 December, 17:45 UTC; `gates/records/logs/G24b_certified.log`): PASSED, 86
of 86 lines, no repeat. Line R: 4,100 stored groups of G24b come back digit for digit. Line
Z: 24,784 groups, 12,898 certified, none certified against its flags; the deliberately short
group is flagged and not certified, for the energy and for c. Line K: the 30 conditions and
quantities with 200 or more certified groups all pass as line G (within 1 error 0.693 to
0.793, within 2 errors 0.953 to 0.988; largest mean pull x sqrt(n) +2.71): no sign of a
selection bias among certified groups. Lines S and U for the specific heat with its own
rule pass. Record: on pin29 and pore29 no group of 4,000 tau_E is certified, and the runs of
2 L* are certified 48 to 50 of 50 with 0.92 to 0.98 inside two errors. With this every item
of R4 is closed; the tool stands as revised (E1 to E11).
