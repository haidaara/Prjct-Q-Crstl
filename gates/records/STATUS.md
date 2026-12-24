# Acceptance gates: state and road to the end

Kept by the gates thread (Fable 5.2). Last change: 24 December 2026, 01:57 UTC.
Times of day written by the gates thread inside the records of 22 and 23 December (for example
"amendments of 23 December, 11:40 UTC" in the stage 4 protocol, committed 11:11 UTC) were not
read from a clock and can be off by up to about two hours. The commit times in git are the record.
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
| G21, F2 | finding 2 CONFIRMED and RESTATED after ChatGPT's review R3: the position x of the tiling relative to an obstacle is the slowest coordinate on every layout with an obstacle or a fixed edge (71 to 6,559 sweeps); energy and wall density are ASSOCIATED with x (F2 line C, 38 lines, z up to 16), which is ordinary equilibrium behaviour and no bias by itself. M7's window held 0.6 to 49 times of x (rule: 800). Long runs agree with M7's values (42 of 42; 8 of 102 requoted numbers move over 2 errors, none over 3; none of M7's 16 criteria changes). Class S3: M7's values stand, the long-run values are quoted beside them. Clean cell at beta 4 settled: the tiling does not move there (hot starts included), so a zone fixed in space is measured at one position (0.960(9) of the bulk in 80 chains); with the zone at a random place per chain the ratio is 1.006(8), as the shift symmetry demands (pre-stated test (c), M7_clean_ratio.txt); like for like at beta 4 uses the pooled clean value 0.9973(14). M7 record AMENDED (Section 4, 23 December). Burn-in judged with the exact table G24c: beta-4 numbers superseded by the long runs | done |
| G38 | CLOSED: M5, M6 lines equal (floats to 1e-12 across machines, counts exactly); the three M4 runs equal the log in every value, the error of the mean differs by +0.1%, +0.2% and by a factor 0.55 on the short reference-tiling run without plateau (flagged, not certified by either tool; G38_m4_revised.txt, M4 record Sec. 6 item 5) | done |
| G27 | PASS after amendment 1 (23 of 23 judged lines); bias of c below 0.1% in published numbers | done |
| G24 | FAILS as written (first round, 25 of 34 conditions; repeats waived). Line G: L* = 800 slow times (single-series errors 14 to 18% small at 160, 2 to 6% at 400). Line H: 132 of 137 groups of published numbers are long enough; the five others (M4 part 9 on the reference tiling, M5 mean index on 76 tiles at beta 3, 3.5, 4) are S3, each already named as not trusted in its own record. Revised tool committed by the runner (288bf18, L_STAR = 800); G24b PASSES, see next row | Opus runner, verdicts Fable |
| G24b | PASSES, 214 of 214 lines (23 December): every condition is either covered as stated or flagged; no sampler bias at beta 3 (22,000 chains); frozen chains flagged; groups of eight cover 0.742 and 0.973 within 1 and 2 errors. Limits recorded: two-error coverage 0.94 at the edge of the rare regime; specific heat needs 4,000 tau_E per chain Added after ChatGPT's review R4: G24b_certified PASSES 86 of 86 (certified never against a flag; coverage of the certified groups alone passes in all 30 testable conditions; specific heat with its own rare-event flag) | done |
| G25 | FAILS as written, 178 of 199 (repeats done). One S1: M2's slope of W2 against ln N and K = 0.766(4) has an error two times too small (value unbiased): AMENDED in docs/m2 (0.766 +- 0.008). The rest S3: estimator biases of at most 0.37 of the quoted error, four 90% times from short runs, means of few events: notes in docs/m6. Tables in G25_systematics.md | done |
| G26 | script committed, in the queue | Opus runner |
| G28 step 1 | ledger of 84 rows, no wrong constant found by our own extraction. The blind check against the papers by ChatGPT (C3) was NOT done: haidar stopped ChatGPT work on 23 December; open for when it resumes | open (ChatGPT, GPT-6.2 Sol only) |
| G23 | CLOSED: 33 of 38 broken copies found (32 by tests, 1 by the code's own check); five gaps, class S2, each now closed by a test. On M5's remade chains the full exit test repeats its log (142 and 74 lines, 0 differ). B33 is caught by the stiffness line; B34 (ideal width for W0) and B35 (wrong size law) pass every exit-test line: the Fig. 22 statement with W0 becomes a judged line of zero_temperature.py, the fit chi-squares go into the requote table | done; M5 amendment Fable |
| G32 | PASSES 25 of 25, as first committed and as amended, no unjudged line (23 December). The low-temperature law (<E> - E0) / exp(-2 beta) = 2 Omega_1 / Omega_0 holds with the COUNTED coefficients on 29, 76 and 199 tiles (22.25, 117.4, 484.8) at beta 5 to 6; largest z 2.27. Line 0: flips reach every tiling of the three lowest levels on 76 tiles (count with the ceiling at energy 8: 98 / 5,754 / 149,136 / 2,263,806) and of the two lowest on 199. Note: on 76 tiles at beta 5 two of 32 chains sat for a whole bin in one of the 16 first-level tilings that can be left only through energy 6 (the traps of M6); the scatter error carries it (six times larger), the mean agrees | done |
| G33 | PASSES 16 of 16 (23 December): time reversal in equilibrium on a large cell; 40 two-time differences per sampler and temperature are zero (smallest p 0.0067 of 120), Hotelling tests per lag pass; the same test sees a cooling run at z -30.7 | done |
| G29 to G37, F1b | protocol amended 23 December 11:40 UTC after ChatGPT's review R3 (14 findings, accepted nearly whole) and BEFORE any of the nine ran: unjudged lines counted (a gate with one is INCOMPLETE), Student's law for z lines on scatter errors, G31's "step" line withdrawn (a correct run fails it 46% of the time), G36 B a record with intervals, G37 line E (M5's random streams recur across cells and temperatures), F1b duplicate start on 684 tiles. G31 amended before any result (23 December, 16:00 UTC): 76 and 199 tiles from beta 3.5 up drop 5 exp(2 beta) sweeps (random starts can sit in M6's traps; 10 to 20% had not left after 2,000 sweeps at beta 5 and 6), loops in C with a same-chain check. G30 PASSED: first run 39 pass, 0 fail, 1 unjudged of 40 (fit on 199 tiles at beta 4.0 and 4.2 had two levels only); extension fixed before its run passes 3 of 3 (fit judged on three levels, p 0.88; random against ideal starts +0.0075(32) and -0.0015(26), the first run's lean does not repeat). G35 PASSED 54 of 54 (smallest p 0.0022, chance among 30 lines; the plain sampler's energy time on 521 tiles leans 6% low at beta 2 and 3, about two errors each: the direct test G35x with 64 chains each passes 2 of 2, the lean was chance). G36 PASSED 7 of 7 (exact slopes to 2 on 29 tiles; measured local slopes 1.85 to 2.02, errors 0.12 to 0.16; times agree with M6). G34 FAILED as written, 12 pass, 1 fail, 1 unjudged of 14: mirror lines 10 of 10, isotropy at beta 1 passes; at beta 2 the assumed size law a_inf + A / N fails (chi-square 531 on 3, repeat 2,273 on 3) and its intercept is unjudged. The anisotropy alternates in sign from cell to cell (-0.00208(8), +0.00208(5), -0.00069(4), +0.00013(4), -0.00014(4) on 76 to 3,571 tiles), signs repeated on fresh seeds. Class S3, closed: a wrong assumption of the protocol; no recorded number uses the isotropy. Line C (record): K at beta 2 is 10.4 to 10.5 from the slope on three sizes and 10.3 to 11.3 from single waves (the longest wave of a cell reads 3 to 12% high, and K still grows with the wavelength); quoted as a range in the M5 record; inside Fig. 22. G31 PASSED 5 of 5 (sum rule against exact counts z -0.9, -0.5, +0.3; one constant on 76 and 199 tiles p 0.96 and 0.44; ln Omega 27.224(6) and 74.749(9); entropy per tile consistent with 0.393(2); entry in the M5 record). G29 PASSED 11 of 11 (fluctuation against response, largest |z| 1.89, all together p 0.50). G37 PASSED 13 of 13 (splitting a run, schedule steps, size line on the three large cells predicts 9,349 tiles, reading interval; record: infinite-size energy at beta 2 is 0.049925(30) from the large cells, entry in the M5 record). F1b PASSED 36 of 36 (supercells of 304, 684, 796 tiles: starts agree in E, c, W2; lowest energies 8, 18, 8 reached); four W2 lines lean low (p 0.033 to 0.039), so a direct test F1bx is fixed (do a start's deviations repeat on fresh seeds). All nine stage 4 gates have run. G26 running, then F1bx, G39 for M6 and M7, then G29, G37, F1b | Opus runner |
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
| Position of the tiling relative to an obstacle is slow and unwatched (G21, F2) | S1 for M7's beta-4 numbers of part 4 (no criterion): by the exact burn-in table G24c their 2,000-sweep burn-in was 0.3 to 4.3 times of x where 5 are needed, bias of the order of one error; S3 at beta 2 and 3, which stand. (The association with x seen in F2 line C is no bias by itself: R3.) | DONE: M7 record amended (times of x, burn-in verdict, long-run values supersede beta 4); rule U3 for groups = burn-in of 5 slowest times; x a monitor from M8 on |
| M4 error bars from the older tool (G38) | S3 | requote M4 after G24 |
| "trusted" can pass a false plateau (ChatGPT C4); constant series returned with error 0 and trusted; `trusted` biases a mean if used to choose chains (no production script does) | S2 for the tool, S1 candidate per number | revision E2 to E6, rule of length against the slowest known time (L* from G24 line G), G24b, requote table with flags |
| Low-temperature points carried by a few excursions: pulls lean, 2-error coverage 0.89 (the estimate itself is unbiased) | S3, S1 candidate per number | flag "rare" in `combine_series`; flagged points named in the records |
| Specific heat error has 31 degrees of freedom; blocks under 100 correlation times give errors 5% small | S3 | degrees of freedom stated, rule U5, G24b line C2 |
| `tau_int` returns the error with the uncorrected variance (ChatGPT C4, confirmed by reading lines 199 to 204: low by tau_int / n of itself) | S3 | one revision of the error tool after G24, then one requote of all error bars |
| Noise scale of the tail test (ChatGPT C4) | S3 | confirmed; fires on noise in about 5% of series and adds under 1% to the error; left as it is (safe side), recorded |
| `Listing.probabilities` without 1/k on supercells | S3 | fix with a unit test in the tool revision batch |
| Lowest energy of a k x k supercell is 2 k^2 | S3 | DONE: sentence in docs/m5 Section 4, item 8 |
| M5 fits: error bars of extrapolated numbers are formal where the fit is poor (87 of 130 fits have p < 0.05). M5's record already said so for the energy from beta 1.75 and for the width; new: it starts at beta 1.5, a 1/N^2 term repairs 1.5 and 1.75 only, K at beta 0 is 0.76 to 0.77 by four fits | S1 for those error bars (values stand, no verdict changes) | AMENDED in docs/m5 (Section 4, item 8): error of the infinite-size energy = difference of the two forms |
| Flips reach every tiling of the three lowest energy levels on 76 tiles and of the two lowest on 199 (G32 line 0 equals ChatGPT's flip-free counts; the 64 tilings missing at the third level are reached through energy 8) | record | DONE: count((76, 8)) repeated by the runner, in the G32 record; 199 tiles third level not testable |
| Records: unpinned requirements, stale M6 dry log, untraced numbers, dead February engine | S3 | runner clean-ups; the engine's removal is haidar's decision |
| `state_key` merges shifted copies on a periodic cell with pinned tiles (Independent review of M7, F1; confirmed 23 Dec: docs/m7/logs/exact_small.log has 5,844 states where 6,624 exist) | S1 for the pinned table of that log, S2 for the door | door fix 13 DONE (approved, committed, tests; new log exact_small_absolute_names.log; lines 2.4 and 2.5 pass); M7 record amended |
| Pin ratio next to pinned tiles counts frozen edges (Independent review of M7, F2) | S1 for one M7 statement | DONE: M7 record, Section 4: on changeable edges 0.772(2), 0.704(6), 0.673(9) at beta 2, 3, 4 |
| M5's random streams are named by seed and label only: chains of seed 0 to 7 use the same random numbers on every cell and at every temperature (R3, confirmed in src/sampler/streams.py) | S3, closed: G37 E2 passes 4 of 4 (1,000 seeds, beta 1): shared names +0.087(32) and +0.044(32), together +0.066(22), z 2.9; names with the cell -0.002(22). A small correlation is likely; formal fit errors across cells move by 10% at most; entry in the M5 record; seed names hold layout and temperature from M8 on; no core change | done; G37 line E still prints its record |
| ChatGPT's review R4 of the error tool: the requote's replay of M5's lines and fits did not use the new combination rule; three holes (frozen branch of M5's combine, zero jackknife error, the specific heat's own flags); G24b never read `certified`; rule U3 too crude for groups of chains | S1 candidate for fit statistics, S2 for the holes | R4-1 replay through E6 and M5 amendment corrected; R4-2 changes E9 to E11 (diff read); R4-3 lines Z and K of G24b; R4-4 exact burn-in table G24c; record in error-tool-revision.md Section 12 |
| Citations to confirm on the page before the report: Newman-Barkema Eq. 3.60 (entropy), Landau-Binder Eq. 2.13 against 2.14 and Sec. 5.9.6, Henley 1991 (1/N) | S3 | References notes do not settle them; ask through the coordinator at the end |

## ChatGPT reviews

Done and weighed: C1, C2, C4, C5 (22 December), R3 (stage 4 protocol) and R4 (error tool
revision). NOT done: R2 (the three findings; it gave two slips, both corrected, and no answer
to its three questions), C3 (ledger against the papers), R1 (gate plan). haidar, 23 December
15:20 UTC: ChatGPT has stopped for now, finished work is not held for a ChatGPT review, and
later ChatGPT work uses only GPT-6.2 Sol at High or Extra high. State and what to do on
resuming: `/mnt/project-files/chatgpt-review/gates-dec22/R2_findings.md`.

## Order of the remaining work

Done: stages 0 to 3, door fixes 1 to 13, G23, G38, error tool revision (E1 to E11) and
requote, burn-in rule (G24c), amendments of M2, M4, M5, M6, M7, G32, G33. On haidar's word
of 23 December the whole milestone stack was merged into main (pull requests 15, 12, 11,
10, 9, 8, 5, 3, 2; main at 564bebd, equal in content to the gates tree at 7bd3356). The
lab pull requests 6, 7, 13, 14 are not merged (not part of the tested tree). What follows
goes to main as a follow-up pull request. Left, in order: the eight remaining stage 4 gates as amended (G31 and G30 running); G26; G39 for M6 and M7; G46 on the final tree; final
report and plan document.
