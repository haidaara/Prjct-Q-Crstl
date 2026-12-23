# Opus gate run, 11-12 December 2026: handover to the Fable gates thread

The thread "Run Opus gates" ran on Opus on branch `claude/project-thread-bq7nlg`. The branch is the gates branch `06d4ce` (5ba19a5) with the final M7 head (9227268) merged into it.

Scope covered: stage 0 G02-G03, the rest of stage 1, stage 2 except G23, stage 5, and G42-G45. Not run: G23, G28, stage 4 (Fable), G24-G27 (stage 3: not assigned in the split, to be decided) and G46.

No core file was changed. Every protocol was committed before its run, and every amendment is in the gate script's docstring with the first run kept in `first-runs/`.

Records are in `gates/records/<gate>.json` and logs in `gates/records/logs/`.

| Gate | Result | What it says |
| --- | --- | --- |
| G02 | PASS 3/3 | Fresh clone and venv: 289/289 tests. S3: requirements.txt is unpinned and does not list pytest. |
| G03 | FAIL 2/4 | Claims: 219/219 numbers in the M4-M6 summaries are traced. In the M1-M3 records, 404/407 are traced; 3 have no log line (S3). Coverage is 54%. About 3,450 lines of the legacy February engine are dead. About 20 core lines have no known gate (S3). See `G03_claims.md`. |
| G06 | FAIL 38/57 | Rerun gave the same result as the design thread: silent coercions (S2). |
| G10 | PASS 3/3 | Amendment 1 (seed without "/"). S3: the M5 chain store breaks on a seed that contains "/". |
| G11 | PASS 2/2 | Labels stay far below 2^30. The largest energy change is 2. |
| G13, G14 | PASS | 200 walks, 60,000 moves, 0 violations. |
| G15 | FAIL 3/4 | S2: a restored rejection-free run follows the same law but not the same path (the class order is rebuilt). |
| G16 | FAIL 3/4 | S2: `window_outside_minimax` is not a function of the state (the minimax origin is not unique). |
| G17 | PASS | Compiled measures equal the M2/M3 measures and an independent code on 2,650 states. |
| G18 | PASS 257/257 | Every sampler and rule matches the exact tables of five fixtures (11, 29, patch 36, pore 29, pin 29), state by state. Amendment 1 corrected my harness, which paired the mean-clock weight with the wrong state; the first run is kept. |
| G19 | PASS 13/13 | Schedules, first passages and the rejection-free clock agree with the exact chains. |
| G20 | FAIL 44/46 | See finding 1. Weights exp(-beta E)/k are exact, and the samplers follow them on all 36 lines. Line P was too weak by design. |
| G21 | FAIL 12/13 | See finding 2. No drift in 20 runs of 1.2e6 sweeps. |
| G22 | PASS 24/24 | 23 starts on 76 and 521 tiles at beta 1, 2, 3 agree in E/N, W2 and two odd quantities. One line needed its 4x repeat. |
| G38 | FAIL 5/8 | M5 and M6 conditions are equal to the digit. Three M4 runs differ only in error and tau_int (finding 3). |
| G39 | FAIL 10/12 | M2, M3, M5 and M7 (dry) reproduce their committed logs digit for digit; pilot and M4 --quick pass every line. M6 --dry: the data reproduce, and 7 lines differ only because the exit-test script changed after the dry log was written (S3). The run line fails as designed for a dry run (38 of 41, committed dry 36 of 41). |
| G40 | PASS | 60/60 summary numbers traced. |
| G41 | PASS 2/2 | Python 3.11 and 3.12 in fresh venvs: 289/289. The Windows part waits for haidar. |
| G42, G43 | PASS 2/2 each | 200 obstacle layouts, 59,400 checked moves. Amendment 1. S3: `OpenSampler.to_state` drops pore tiles. |
| G44 | FAIL 1/2 | 7 of 10 broken copies are caught. K5 (rejection-free wait one short), O2 (tile in two shapes) and O3 (weaker lower bound) survive (S2: add unit tests). The 5% rerun of M7 part 4 (500 runs) equals results.json to the bit. |
| G45 | PASS 5/5 | The lab page equals the engine over 50,000 flips on two sources, and replay works. Amendment 1: a 130 MB run is loaded through the file input. |

## Findings that need physics judgement (Fable)

1. **G20: flips do not connect all tilings on one supercell.** On the 22-tile supercell with periods u+v and u-v, flips miss a whole component. The census without flips finds 514 states, while the flip listing from the generator's start finds 342. The other 172 are valid tilings that form one flip component of their own, with lowest energy 8. On the cells 2u,v and 3u,v the census and the listing agree. Open questions: do the M5 supercells (304, 684, 796 tiles, Tang-Jaric Fig. 17) have such components, and should the ensemble hold them? Tang-Jaric also used flips, so the comparison is like for like.
2. **G21: the slowest modes of the pore cell have no monitor.** On the 29-tile cell with a 3-tile pore, the slowest modes take 1,428 and 364 sweeps at beta 3, and 212 and 54 sweeps at beta 2. None of the 12 monitors correlates above 0.5 with them; the best are s_b at 0.34-0.48 and W2 at 0.50. M7 reads energy only.
3. **G38: M4's error bars come from the pre-M5 error tool.** The current tool gives up to 1.8x larger errors on the same series: on the patch run (Metropolis, beta 1) it gives 0.00105, against 0.00058 recorded. With M4's errors.py the runs reproduce. A larger error makes the M4 comparisons with exact values easier to pass, so no pass turns into a fail. Any M4 number quoted with an error should be requoted with the current tool.
4. **Earlier design-thread items are still open:** G04, G05, G09, G12 (see their records).

## Addendum, 22 December 2026: record clean-ups

| Item | Result |
| --- | --- |
| Tracked `.pyc` files | Already gone: commit 9227268 (final M7 head) removed them. Nothing to do. |
| `requirements.txt` | Pinned to the versions of the runs, pytest listed. Resolves for Python 3.11, 3.12 and 3.13. |
| G03 | 3 of 4 lines (was 2). The three numbers are traced (`gates/g03_trace_three.py`). Line D (about 20 core lines with no known gate) still fails. |
| G05 | 35 of 52 lines (was 32), after amendment 1. |
| G06 | 39 of 57 lines (was 38), after the `linear_beta` amendment. |
| G12 | Still 6 of 14. In line 9 the bounds now pass; the line fails only because `wilson(2.5, 2)` is not refused. |

**New, S3: building the kernel in forked processes can fail.** The first start of `scripts/m6/exit_test.py --dry`
in a fresh clone stopped with FileNotFoundError in `src/sampler/fast/__init__.py:46`. The temporary file is named
with `id(code)`, which is the same number in every forked worker, so two workers write and rename the same file.
In 20 rounds of four forked workers with an empty `_build`, 10 rounds failed. The failure is loud. G10 did not see
it because its eight builders are separate programs, not forks. `open.py:41` uses the same name. Building once
before the workers start avoids it.
