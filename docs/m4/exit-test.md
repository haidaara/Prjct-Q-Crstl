# M4 exit test: the record (11 December 2026)

Script `scripts/m4/exit_test.py`, log `docs/m4/logs/exit_test.log`, numbers `docs/m4/logs/exit_test.json`.
Result: **90 of 92 lines pass under the protocol as committed before the full run, 92 of 92 under the
amended protocol** (Section 3). The two lines concern the error tool on one run, not the sampler. A repeat
of the sampling part 5 on other seeds, under the amended rules, is in Section 3a: 48 of 49 lines, the failing
line again an error-tool line. Part 11 (four lines, added after the reviews, Section 1) passes, so the
log now reads 96 of 96. Unit tests: 179
pass (127 from M1 to M3, 52 new; `docs/m4/logs/unit_tests.log`).

How the record was made. The protocol and thresholds were committed before any full run (deab916, ccd104c).
The machine restarted twice during the record run, so the script was given a store: each finished sampling
run is saved under its arguments and read back on the next start (d870612). Every run carries its own seed,
so the numbers are those of an uninterrupted run. The log says which runs were read back. The timings in
parts 9 and 10 were taken while other jobs shared the processors and are good to a factor of about 1.5.

## 1. What the plan asked for, and what was found

| Plan's exit line | Result |
|---|---|
| Histogram of states against exact Boltzmann weights on the small cells | 20 runs (11-tile cell, 29-tile cell, 36-tile fixed-outline patch; beta 0.5, 1, 2; both samplers; two random generators). All 40 chi-square tests pass, 3 below p = 0.05 where 2 are expected, smallest p = 0.0065. Samples are spaced by five exact relaxation times, so they are independent. |
| Detailed balance | Proven by arithmetic in rational numbers on all three systems (34, 58,328 and 16,319 pairs of states): as many picks lead from a state to its neighbour as back, each with the Metropolis factor. No sampling involved. |
| Flow test (as many steps one way as the other) | Passes on 9 system-temperature pairs (rms z 0.5 to 0.9). By itself it shows only reversibility. |
| The program does what the table says | Kernel test: after each visit to a state the next step is an independent draw, so every attempt is used. 18 runs, up to 39,486 degrees of freedom, all pass, and no step occurs that the table forbids. For the rejection-free sampler the waiting times are tested too. |
| Rejection-free sampler equals the plain one | Same exact tests passed by both; on the 76- and 199-tile cells and the 4,406-tile reference tiling their energies and specific heats agree (z between -0.5 and +0.6). The mean clock gives the right time-weighted averages (9 runs, 33 comparisons, largest z 3.1). |
| Every state reachable | Listing by flips equals a census that never flips: 20 and 13,888 states on the cells, and 12 fixed-outline regions of 19 to 42 tiles with a pore or with pinned tiles (69 to 9,766 states). |
| The old engine's rule is biased as predicted | Exactly stationary for F exp(-E/T), F = number of flippable places (arithmetic). Sampled on the 29-tile cell at T = 1: mean energy 4.049(8), predicted 4.053, Boltzmann 4.249 (26 errors away). Both cures give the Boltzmann value. |
| Error bars that can be trusted | Blocking and the windowed sum agree within 0.94 to 1.08 on 19 runs; the specific heat by jackknife agrees with the exact one in all 20; the windowed correlation time agrees with the exact one (rms z 1.9). Limits in Section 4. |
| The law at a set attempt number, across changes of temperature (part 11, added at the plan review's request; M6 to M9 rest on it) | 50,000 independent short runs per sampler on the 29-tile cell and the patch: 2 sweeps at beta 3, 1 at beta 0.5, 1 at beta 3, the rejection-free sampler moved with `advance()`. States after the first stretch and at the end, and levels at the end, follow the exact law (12 chi-square tests, p from 0.037 to 0.95, up to 877 degrees of freedom). The same counts reject the equilibrium law outright. A deliberately wrong sampler that does not cut the wait at a temperature change fails this test already with 1,000 runs. |
| Published numbers | Energy per tile at T = 1: 76 tiles 0.14621(21) against 0.1462 in Tang and Jaric's Fig. 17; 199 tiles 0.15354(15) against 0.1542. The 199-tile difference is stated openly: three independent samplers (this one, the pilot, the Independent review's heat bath 0.15378(50)) agree with one another and sit about 0.0006 below the value read off the figure, 4 to 6 of our standard errors. The figure can be read to about 0.001 and the tolerance 0.003 was set in the pilot, so this passes as a reading of a figure, not as agreement at statistical precision. Pilot values 0.14645(13) and 0.15361(10): z = -1.0 and -0.4. |
| Speed | Pure Python, one core: about 8 microseconds per attempt (plain), 100 to 170 per move (rejection-free). On the periodic 199-tile cell the gain is 0.5, 0.9, 1.9, 2.4 at beta 1, 2, 3, 4. On the fixed outline started from the perfect tiling it is 1.3, 6, 22 and about 3,000 at beta 2, 3, 4, 6. |

## 2. Findings beyond the plan

1. **A symmetry, and a slow mode the energy cannot see.** The half turn (every vertex n goes to c - n, index
   k to 5 - k) keeps the four-level energy. No state is its own image on the seven basic cells of Tang and
   Jaric (checked by listing on 11 and 29 tiles; proof for all seven in the References note 18, part A2:
   the four fixed points of the turn would all have to be midpoints of edges between index 2 and 3, which
   needs P and Q both even). It can fail on cells made of 2 x 2 copies (304, 796 tiles). The exact mean
   index is 2.5 at every temperature. Below about T = 1 the slowest mode of the exact table is odd under the
   half turn. It has no overlap with the energy, the width W2 or the number of flippable places (all even),
   whose correlation times stay near one sweep, while the mode slows as exp(2/T): 17, 125, 917 sweeps at
   beta 2, 3, 4 on the 29-tile cell.
2. **What the mode is** (`scripts/m4/slow_mode.py`). The states of lowest energy form two sets joined
   internally by flips that cost nothing (4 + 4 on the 11-tile cell, 16 + 16 on the 29-tile cell). The half
   turn exchanges the sets. The mode has one sign on each set, and its correlation with "which set" is 0.95,
   0.993, 0.999 at beta 2, 3, 4 on the 29-tile cell. Leaving a set costs one step of energy 2. The mean index
   follows the mode only in part (0.30 on the 29-tile cell, 0.90 on the 11-tile cell).
   Consequence for M5 and M6. The table commutes with the half turn, so an odd mode cannot enter any even
   quantity (energy, specific heat, W2, number of flippable places, diffraction intensities): their averages
   and error bars are not spoiled by it. The References cross-check computed the slowest even mode of the
   29-tile cell from its own table: 2.78, 2.51, 2.43, 2.34, 2.31 sweeps at beta 0.5, 1, 2, 3, 4. The odd mode
   matters for odd quantities, for tests that the run visits both halves, for which set a quench ends in
   (M6), and wherever an outline, a pore or pinned tiles break the symmetry (M7 to M9).
   Range of "the slowest mode is odd": at beta 0.5, 1, 2, 3 on the 11-tile cell; at beta 1, 2, 3 on the
   29-tile cell, where at beta 0.5 the slowest mode is even (2.78 sweeps).
   The References cross-check also found two such sets on larger cells (49 + 49 on 76 tiles, 144 + 144 on
   199), and that no simple count of vertices follows the sets on both small cells.
3. **Rejection-free sampling pays little on periodic cells.** The two forced mismatches always have free
   moves, so about 2 picks in 100 still move at beta 4. The large gains are on fixed outlines without forced
   mismatches (M7 to M9).
4. **Measured limits of the error tools** (Section 4).

## 3. The amendments, and what the original rules gave

**Amendment 0** (commit ccd104c, after trial runs at reduced size, before any full run). That commit's
message said "thresholds unchanged"; for two lines of part 4 this was wrong. "The slowest mode is odd under
the half turn" was first required at beta 0.5, 1, 2, 3 with a tolerance of 1e-6, and the even quantities had
to be uncorrelated with it to 1e-6. It became: beta 2 and 3, even part of the mode below 1e-8 of its norm,
correlations below 1e-4. Reasons: the claim is false on the 29-tile cell at beta 0.5 (see finding 2), and
the mode comes from a power iteration good to about 1e-6.

**Addition** (a2f2397): part 11, criteria committed before its full-size run. It adds four lines.

**Amendment 1.**

Under the protocol as first committed, the first full pass through part 5 gave two FAIL lines, both from one
run (patch36, beta 0.5, plain sampler). In that run every physical comparison passes (states p = 0.21, levels
p = 0.77, energy z = 0.0, specific heat z = -0.9). What failed was the extra requirement that blocking finds
its plateau. The blocking table of the run has a plateau over six levels (6,875 to 214 blocks: 0.00432 to
0.00439, the windowed value is 0.00435), but the level of 107 blocks reads 0.00496 +- 0.00034, which the rule
counts as a later rise by a margin of 0.00002. With no plateau the tool falls back to its largest level
(0.0070, from 3 blocks), which made the second line (ratio of the two error bars, 1.62) fail as well.

`scripts/m4/plateau_calibration.py` measures this miss rate on series of known error: 0 to 2 in 100 for long
runs. The References cross-check counted 12 misses in 900 long series with the same function. On timing: a
first probe of the rule (200 series per setting, not kept) was made before any full run; the script in the
repository was run to its end after the failing line had been seen, and was committed together with the
amendment (d870612). Requiring a plateau in each of 20 runs would fail a correct sampler one time in three. Amendment 1
(committed in d870612 before the record log was written, text in the head of the script): the plateau is
required in all but at most two of the 20 runs, a line without a plateau says so, and the two error bars are
compared on the runs that have a plateau. Seeds, sample sizes and all other thresholds are unchanged. This
is a change made after seeing a result, and reviewers should judge it as such.

## 3a. Part 5 again on other seeds

Asked by the References cross-check, so that the amended rules are applied to data they were not made on.
`python scripts/m4/exit_test.py --repeat-part-5`, seeds 701000 to 702002, committed before the run (a00c1e6).
Log: `docs/m4/logs/exit_test_part5_other_seeds.log`.

Result: **48 of 49 lines pass; one fails and is left as a failure.**

- All 20 runs pass every comparison with the exact values: 40 chi-square tests (4 below p = 0.05 where 2 are
  expected, smallest p = 0.027), energies, specific heats, flippable counts, widths, mean indices.
- Blocking found its plateau in 20 of 20 runs; the two error bars agree within 0.99 to 1.04. So on these
  seeds the original rule (a plateau in every run) would have passed too.
- The failing line is "the windowed correlation time of the energy agrees with the exact one" (rms z below
  2 and largest below 5): rms 1.97, largest 5.24. The largest comes from the patch at beta 1, rejection-free
  sampler: 1.97(2) against the exact 2.08. This is the low reading of the windowed time on the patch that
  Section 4 describes (in the first set of seeds the largest z was 4.72, just inside). It is a bias of the
  estimator of about 5% at most, not of the sampler, whose energy on that run, 3.1843(37), sits on the exact
  3.1842. The criterion is not changed; the line stands as failed, and the remedy (Wolff's bias correction,
  or a wider window where a slow mode is known) is left to M5.

## 4. Limits, stated plainly

- The plateau rule is strict: found in 98 to 100 of 100 runs longer than about 2,000 correlation times, 80 at
  500, almost never below 130. The automatic window always comes to an end, so its "found" flag (ours, not
  Wolff's) is no test of the run length: it is set even for runs of 5 correlation times, where the error bar
  is 40% too small. Only the plateau decides whether an error bar is trusted.
- That calibration used series with a single exponential decay, and is optimistic. On real chains the
  Independent review found the plateau in 28 of 40 runs (76-tile energy, beta 1, about 1,400 correlation
  times) and in 19 of 40 (29-tile mean index, beta 2). The reported error stayed safe there (scatter of the
  run means over the reported error 0.68 to 0.79). Recalibrating the rule on real chains belongs to M5,
  before its runs.
- For a slow odd quantity the windowed error alone can be far too small: mean index, 29 tiles, beta 3, runs
  of 6,000 sweeps: windowed time 2.24 against the exact 12.31, error bar 2.6 times too small (Independent
  review, F1). `mean_with_error` reports the larger of its two error bars and marked every one of those runs
  "not trusted". M5 must never use the windowed error by itself and must treat "not trusted" as a stop.
- The fallback when no plateau is found takes the largest level, including levels of 3 blocks. It is safe
  but noisy. A fallback over levels of at least 32 blocks would be better; left unchanged here so that the
  record is not tuned.
- For the energy, the windowed correlation time reads 3 to 4% low on the fixed-outline patch (2.32(2) against
  the exact 2.43; largest z 4.7). There the energy has a small share of a mode of 8.6 sweeps, which the
  window cuts. The error bar it implies is about 2% small. Cells are not affected (1.42 against 1.44).
- In part 9 the error bars of two comparisons are flagged "not trusted" (199 tiles at beta 3; the reference
  tiling, runs of 1,200 sweeps). The samplers agree there, but those runs are too short for a plateau. M5
  needs runs of more than 1,000 correlation times of the slowest quantity it reports.
- One of the 33 mean-clock comparisons sits at z = -3.1 (mean index, 29-tile cell, beta 2), inside the 3.5
  threshold. The index carries the slow mode there (17 sweeps), and its jackknife of 40 blocks is the least
  secure error bar of the test.
- Connectivity is shown only where states can be listed. Larger cells rest on independent starts agreeing.
- The rejection-free sampler in pure Python is 10 to 20 times dearer per move than a plain attempt.

## 5. Not done

- No temperature sweep and no size extrapolation (M5). No annealing (M6).
- The 730- and 1,172-tile cells were not run.
- Sokal's notes, Metropolis 1953, Hastings 1970 were not read on the page; Wolff 2004 and Voter's review were
  read through a text reader only. Their equations must be confirmed on the page before the paper cites them.
- Wolff's bias correction of the windowed correlation time (his Eq. 49) is not applied; for the runs here it
  is far below the statistical error. The flag "window found" is this code's own, not Wolff's.
- Rejection-free runs with a changing temperature (M6) must change it at attempt numbers fixed in advance,
  through `advance()`. Changing it after a `step()` would tie the change to a move and bias the clock.
- No compiled speed-up. At 8 microseconds per attempt a 1,172-tile cell does about 100 sweeps per second.

## 6. After the acceptance gates (23 December 2026)

The gates tested the error tool of M4 and M5 against exact answers (G24), revised it
(`gates/protocols/error-tool-revision.md`: changes E1 to E8, rules of use U1 to U5), tested the
revision (G24b, 214 of 214 lines) and recomputed every mean of this record with it
(`gates/records/REQUOTE.md`). For M4:

1. **No line of the exit test changes** (96 of 96 as recorded), and all 149 means are equal
   to the last digit. Two error bars move by more than 10%, both on series without a plateau:
   the energy of the 36-tile patch at beta 0.5 (Metropolis, mt19937), 4.7457(70) becomes
   4.7457(51); the energy per tile of the reference tiling at beta 1 (rejection-free, part 9),
   0.15219(27) becomes 0.15219(22). Two more part 9 rows carry "no plateau" with an unchanged
   error: (5, 3) at beta 3 (rejection-free) and the reference tiling at beta 1 (Metropolis).
   Section 4 already names these part 9 comparisons as not trusted; the reference-tiling runs
   hold 8 of their slowest times, where the gates now ask for 800 (rule U3).
2. **What the tool's "trusted" means, corrected.** A series can show a plateau while a small
   slow part is unresolved: at 16 slow times the reported error was 61% of the true one, at
   160 it is 82 to 86%, at 800 it is right (G24 line G). So the rule for a published number
   is: a plain mean over at least eight independent chains whose starts are forgotten or
   checked against each other, combined by `errors.combine_series` (an error taken from one
   chain alone needs 800 of the slowest times the quantity can feel); "trusted" never
   selects chains (a mean over the trusted chains alone is biased: z = -6.4 in the test).
   A constant series now returns "frozen" and no error, where it returned error 0 and
   "trusted". The specific heat needs 4,000 energy times per chain, and its jackknife error
   has 31 degrees of freedom. None of this moves an M4 number.
3. **Mean index of the 76-tile cell** (the odd quantity of Section 2), on new chains of 1,000
   of its slow times: 2.49972(21), 2.49997(24), 2.49950(26) at beta 3, 3.5, 4, against the
   exact 2.5: -1.35, -0.14 and -1.91 errors. (The starts are the ideal tiling and its half
   turn in equal numbers: this tests the error bar, not equilibration.)
4. **Samplers.** No bias of the sampler at the level tested: 16,000 chains on 29 tiles and
   6,000 on the 36-tile patch at beta 3 give the exact mean energy at z = +0.78 and +0.16.
5. **The three runs of gate G38** (stored series of this record, recomputed;
   `gates/records/G38_m4_revised.txt`). Mean, specific heat and its error, attempts, moves
   and half means equal the log to the last digit in all three, and the kernel job in every
   field. The error of the mean differs: +0.1% and +0.2% on the two cells (76 and 199 tiles,
   rejection-free, beta 1; the corrected variance of change E1), and a factor 0.55 on the
   reference tiling (Metropolis, 1,200 readings: 0.00105 logged, 0.00058 now). That run has
   no plateau and holds 8 of its slow times; its two halves differ by 0.0027, which fits the
   larger error better. Neither error is certified, as Section 4 says of these runs, and no
   line leans on it.

## 7. Every line that differs from its first form (25 December 2026)

Asked for by the audit of past checks of 25 December 2026; found by going through the history of `scripts/m4` and `tests/m4`. The first
form is that of commit deab916, before the first full run. **Looser** means that a result could pass now that would have failed before.

| Line | First form | Present form | Looser? | Why, and what had been seen |
|---|---|---|---|---|
| Part 4: the slowest mode is odd | at beta 2 and 3, mode values matching to 1e-6 | same temperatures, even part below 1e-8 of the norm | no | ccd104c. Section 3 describes the first form as asked at four temperatures; the committed first script asked for oddness at 2 and 3 only |
| Part 4: even quantities hold none of the mode | at beta 0.5, 1, 2 and 3, to 1e-6 | at beta 2 and 3, to 1e-4 | **yes** | Trial runs at reduced size. False at beta 0.5 on 29 tiles; the mode is good to about 1e-6. The commit message said "thresholds unchanged", corrected in Section 3 |
| Part 5: blocking finds its plateau | in each of 20 runs | in all but at most 2 of 20, and a miss is printed | **yes, after a failure** | One of 20 had failed. Amendment 1. First form: 90 of 92 lines |
| Part 5: the two error bars agree | on all 20 runs | on the runs with a plateau | **yes, after a failure** | Same run |
| Part 5 on other seeds | not there | the present rules on seeds they were not made on | no, added | 48 of 49; the failed line stays failed. The first plateau rule would have passed there (20 of 20) |
| Part 11 | not there | the law at set attempt numbers | no, added | Plan review |
| Unit test of the kernel, 11-tile cell | more than 60 degrees of freedom | the same, and chi-square per degree between 0.6 and 1.5 | no, stricter | deab916: small cells are pooled inside each group |
| Unit test of the kernel, patch of 27 tiles | more than 300 degrees of freedom | more than 150, and chi-square per degree between 0.7 and 1.3 | **yes in the first limit**, stricter in the second | The pooling leaves fewer degrees. Until now only visible in the commit |
| Error tool under all lines | version of 11 December | revised 22 and 23 December (E1 to E11) | no: its flags became stricter, and no verdict of M4 changed | Gate G24, `gates/protocols/error-tool-revision.md` |
