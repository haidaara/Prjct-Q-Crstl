# M4 exit test: the record (11 December 2026)

Script `scripts/m4/exit_test.py`, log `docs/m4/logs/exit_test.log`, numbers `docs/m4/logs/exit_test.json`.
Result: **92 of 92 lines pass**, after one documented amendment of the protocol (Section 3). Unit tests: 179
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
| Published numbers | Energy per tile at T = 1: 76 tiles 0.14621(21) against 0.1462 in Tang and Jaric's Fig. 17; 199 tiles 0.15354(15) against 0.1542 (difference 0.0007, inside the reading tolerance 0.003 set in the pilot). Pilot values 0.14645(13) and 0.15361(10): z = -1.0 and -0.4. |
| Speed | Pure Python, one core: about 8 microseconds per attempt (plain), 100 to 170 per move (rejection-free). On the periodic 199-tile cell the gain is 0.5, 0.9, 1.9, 2.4 at beta 1, 2, 3, 4. On the fixed outline started from the perfect tiling it is 1.3, 6, 22 and about 3,000 at beta 2, 3, 4, 6. |

## 2. Findings beyond the plan

1. **A symmetry, and a slow mode the energy cannot see.** The half turn (every vertex n goes to c - n, index
   k to 5 - k) keeps the four-level energy. On a periodic cell no state is its own image; the exact mean
   index is 2.5 at every temperature. Below about T = 1 the slowest mode of the exact table is odd under the
   half turn. It has no overlap with the energy, the width W2 or the number of flippable places (all even),
   whose correlation times stay near one sweep, while the mode slows as exp(2/T): 17, 125, 917 sweeps at
   beta 2, 3, 4 on the 29-tile cell.
2. **What the mode is** (`scripts/m4/slow_mode.py`). The states of lowest energy form two sets joined
   internally by flips that cost nothing (4 + 4 on the 11-tile cell, 16 + 16 on the 29-tile cell). The half
   turn exchanges the sets. The mode has one sign on each set, and its correlation with "which set" is 0.95,
   0.993, 0.999 at beta 2, 3, 4 on the 29-tile cell. Leaving a set costs one step of energy 2. The mean index
   follows the mode only in part (0.30 on the 29-tile cell, 0.90 on the 11-tile cell).
   Consequence for M5 and M6: even quantities (energy, specific heat, W2, peak heights) have zero overlap
   with the mode by symmetry, so their averages and error bars are not spoiled by it. The mode matters for
   odd quantities, for which set a quench ends in, and as a sign of slow global moves on larger cells. A
   settled energy alone does not show that the whole system has settled.
3. **Rejection-free sampling pays little on periodic cells.** The two forced mismatches always have free
   moves, so about 2 picks in 100 still move at beta 4. The large gains are on fixed outlines without forced
   mismatches (M7 to M9).
4. **Measured limits of the error tools** (Section 4).

## 3. The amendment, and what the original rule gave

Under the protocol as first committed, the first full pass through part 5 gave two FAIL lines, both from one
run (patch36, beta 0.5, plain sampler). In that run every physical comparison passes (states p = 0.21, levels
p = 0.77, energy z = 0.0, specific heat z = -0.9). What failed was the extra requirement that blocking finds
its plateau. The blocking table of the run has a plateau over six levels (6,875 to 214 blocks: 0.00432 to
0.00439, the windowed value is 0.00435), but the level of 107 blocks reads 0.00496 +- 0.00034, which the rule
counts as a later rise by a margin of 0.00002. With no plateau the tool falls back to its largest level
(0.0070, from 3 blocks), which made the second line (ratio of the two error bars, 1.62) fail as well.

`scripts/m4/plateau_calibration.py` measures this miss rate on series of known error: 0 to 2 in 100 for long
runs. Requiring a plateau in each of 20 runs would fail a correct sampler one time in three. Amendment 1
(committed in d870612 before the record log was written, text in the head of the script): the plateau is
required in all but at most two of the 20 runs, a line without a plateau says so, and the two error bars are
compared on the runs that have a plateau. Seeds, sample sizes and all other thresholds are unchanged. This
is a change made after seeing a result, and reviewers should judge it as such.

## 4. Limits, stated plainly

- The plateau rule is strict: found in 98 to 100 of 100 runs longer than about 2,000 correlation times, 80 at
  500, almost never below 130. Wolff's window reports "found" even for runs of 5 correlation times, where
  its error bar is 40% too small, so only the plateau decides whether an error bar is trusted.
- The fallback when no plateau is found takes the largest level, including levels of 3 blocks. It is safe
  but noisy. A fallback over levels of at least 32 blocks would be better; left unchanged here so that the
  record is not tuned.
- The windowed correlation time of the energy reads 3 to 4% low on the fixed-outline patch (2.32(2) against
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
- No compiled speed-up. At 8 microseconds per attempt a 1,172-tile cell does about 100 sweeps per second.
