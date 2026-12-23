# Acceptance gates: state and road to the end

Kept by the gates thread (Fable 5.2). Last change: 23 December 2026, 10:35 UTC.
Goal set by haidar on 22 December: the whole check done, every finding resolved, code and
records updated.

## Where each gate stands

| Gates | State | Who |
| --- | --- | --- |
| G01, G02, G07, G08, G10, G11, G13, G14, G17, G18, G19, G22, G40, G41 (Linux), G42, G43, G45 | passed | done |
| G04, G05, G06, G09, G12 | PASS on the fixed code (door fixes merged 22 Dec, 424 unit tests) | done |
| G15, G16, G44 | PASS on the fixed code (G15 amended: restored run against an uncut run; law line for cut calls) | done |
| G03, G39 | failed on records (S3); clean-ups done in part, rerun at the end | Opus runner |
| G20, F1 | finding 1 answered and closed (S3): F1 14 of 14, the blind fixture gave exactly the four predicted groups | done |
| G21, F2 | finding 2 CONFIRMED on M7's layouts (F2: 130 of 168 lines; all 38 failures on line C, z up to 16): energy and wall density depend on the position x of the tiling on every layout with an obstacle or a fixed edge; x relaxes in 71 to 6,600 sweeps, M7's window was 0.6 to 49 such times. M7's recorded values agree with the long runs (42 of 42, rms z 1.04), but single values move by up to 2 errors. Class S1: M7 part 3 numbers and their ratios are requoted from the long runs | requote Opus runner, amendment Fable |
| G38 | M5, M6 lines equal (floats to 1e-12 across machines, counts exactly); three M4 lines wait for the requote | Fable after G24 |
| G27 | PASS after amendment 1 (23 of 23 judged lines); bias of c below 0.1% in published numbers | done |
| G24 | FAILS as written (first round, 25 of 34 conditions; repeats waived). Line G: L* = 800 slow times (single-series errors 14 to 18% small at 160, 2 to 6% at 400). Line H: 132 of 137 groups of published numbers are long enough; the five others (M4 part 9 on the reference tiling, M5 mean index on 76 tiles at beta 3, 3.5, 4) are S3, each already named as not trusted in its own record. Revised tool committed by the runner (288bf18, L_STAR = 800); G24b PASSES, see next row | Opus runner, verdicts Fable |
| G24b | PASSES, 214 of 214 lines (23 December): every condition is either covered as stated or flagged; no sampler bias at beta 3 (22,000 chains); frozen chains flagged; groups of eight cover 0.742 and 0.973 within 1 and 2 errors. Limits recorded: two-error coverage 0.94 at the edge of the rare regime; specific heat needs 4,000 tau_E per chain | done |
| G25 | FAILS as written, 178 of 199 (repeats done). One S1: M2's slope of W2 against ln N and K = 0.766(4) has an error two times too small (value unbiased). The rest S3: biases of at most 0.37 of the quoted error (odd times, trap time, ratio at the pore wall, quantiles, tau_int) and leaning pulls with unbiased estimates; they become a table of systematic errors. Line C: a second term in 1/N moves e(infinite) by 7 to 36 formal errors | verdict done; table Opus runner; M2 amendment Fable |
| G26 | script committed, in the queue | Opus runner |
| G28 step 1 | ledger of 84 rows, no wrong constant; checking against the papers by ChatGPT (C3) pending | ChatGPT, Fable |
| G23 | CLOSED: 33 of 38 broken copies found (32 by tests, 1 by the code's own check); five gaps, class S2, each now closed by a test. On M5's remade chains the full exit test repeats its log (142 and 74 lines, 0 differ). B33 is caught by the stiffness line; B34 (ideal width for W0) and B35 (wrong size law) pass every exit-test line: the Fig. 22 statement with W0 becomes a judged line of zero_temperature.py, the fit chi-squares go into the requote table | done; M5 amendment Fable |
| G29 to G37, F1b | released for production on 22 December, 21:55 UTC, without waiting for ChatGPT's review R3 (ChatGPT not reachable overnight); R3 is weighed after the fact, a changed pass line is an amendment with the first run kept | Opus runner, verdicts Fable |
| G41 on Windows | waits for haidar's go-ahead | haidar |
| G46 | last | Opus runner, report Fable |

## Open findings and how each ends

| Finding | Class | Ends when |
| --- | --- | --- |
| Generator and samplers accept invalid cells, states, arguments, seeds, files (G04 to G06, G09) | S2 | door fixes 1 to 5 merged, gates rerun and pass |
| Error and survival tools accept NaN, hang, divide by zero (G12) | S2 | door fix 6 |
| Chi-square tools hide counts in impossible cells (G12) | S2 | door fix 7, exit tests rerun |
| Kernel build not safe in forked workers (runner, 22 Dec) | S2 | door fix 8, G10 line D |
| Restored rejection-free run takes another path (G15) | S2 | door fix 10 |
| `window_outside_minimax` not a function of the state (G16) | S2, S1 if a recorded number moves | door fix 11 |
| Three broken copies survive M7's tests (G44) | S2 | door fix 12 |
| Flips miss tilings on a supercell of the 11-tile cell (G20) | S3 | answered; sd3 listed; G32 line 0 and F1b for the large cells |
| Position of the tiling relative to an obstacle is slow and unwatched (G21, F2) | S1 for M7 part 3 equilibrium numbers (not contradicted at M7's errors, requoted from runs twenty times longer) | requote table, M7 record amended, x a monitor from M8 on |
| M4 error bars from the older tool (G38) | S3 | requote M4 after G24 |
| "trusted" can pass a false plateau (ChatGPT C4); constant series returned with error 0 and trusted; `trusted` biases a mean if used to choose chains (no production script does) | S2 for the tool, S1 candidate per number | revision E2 to E6, rule of length against the slowest known time (L* from G24 line G), G24b, requote table with flags |
| Low-temperature points carried by a few excursions: pulls lean, 2-error coverage 0.89 (the estimate itself is unbiased) | S3, S1 candidate per number | flag "rare" in `combine_series`; flagged points named in the records |
| Specific heat error has 31 degrees of freedom; blocks under 100 correlation times give errors 5% small | S3 | degrees of freedom stated, rule U5, G24b line C2 |
| `tau_int` returns the error with the uncorrected variance (ChatGPT C4, confirmed by reading lines 199 to 204: low by tau_int / n of itself) | S3 | one revision of the error tool after G24, then one requote of all error bars |
| Noise scale of the tail test (ChatGPT C4) | S3 | confirmed; fires on noise in about 5% of series and adds under 1% to the error; left as it is (safe side), recorded |
| `Listing.probabilities` without 1/k on supercells | S3 | fix with a unit test in the tool revision batch |
| Lowest energy of a k x k supercell is 2 k^2 | S3 | sentence in the M5 record |
| M5 fits: the width against ln N is good only from beta 0.25 to 1 (with W0), the energy in 1/N only up to beta 1.25; elsewhere chi-square is 9 to 5,000 on 2 or 3 and a 1/N^2 term repairs beta 1.5 and 1.75 only. No verdict changes, values stay | S1 for the error bars of e(infinite) from beta 1.5 on, of the slopes, and of K at infinite temperature | REQUOTE.md with scaled errors; M5 amendment |
| Flips reach every tiling of the two lowest energy levels on 76 and 199 tiles (G32 line 0 equals ChatGPT's flip-free counts); third level short by 64 and 3,584 with the search capped at E0 + 4 | record | count with the cap E0 + 6 on 76 tiles |
| Records: unpinned requirements, stale M6 dry log, untraced numbers, dead February engine | S3 | runner clean-ups; the engine's removal is haidar's decision |
| M7 review findings F1 (pinned table by absolute names) and F2 (pin ratio 0.8) | S1 for two M7 statements | M7 record amended (Independent review, 11 Dec) |

## Order of the remaining work

1. Stage 3 (running). 2. G28 ledger, then its checking. 3. Door fixes, diff read by the gates
thread, reruns. 4. G23 on the fixed tree. 5. Stage 4 (F2 and G32 first). 6. Revision of the
error tool and one requote of all error bars. 7. Amendments to the M4, M5 and M7 records.
8. G46 on the final tree, report, plan document updated. 9. Pull request of the gates branch.
