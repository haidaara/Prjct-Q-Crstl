# G03 hand part: claims traced by hand, and core lines the unit tests do not run

Automatic part: `gates/g03_claim_map.py` -> `gates/records/G03_auto.json`, log `logs/G03_auto.log`.
Coverage: `pytest --cov=src` on the merged tree, 289 of 289 tests passed (`logs/G03_cov.log`,
`G03_coverage.json`): 54% of 8,083 statements overall.

## A. Numbers in the M4-M6 result summaries (219 tokens)

215 were traced automatically. The other 4, traced by hand:

| Milestone | Token | Where it comes from |
| --- | --- | --- |
| M6 | 98.4(3.8) | Independent review of M6, `independent-review/m6/odd_mode_equilibrium.log:29` ("98.4 +- 3.8"), quoted as the reviewer's value |
| M6 | 1,089 and 2,916 | (F - 1)^2 for F = 34 and 55, recomputed (G40 did the same for 144) |
| M6 | 4540 | a page number (Tang-Jaric pp. 4539-4540), not a claim |

## B. Numbers in the M1-M3 exit-test records (407 tokens)

319 were traced automatically. 85 more were traced by hand with a helper that drops thousands commas and rounds the log numbers, followed by recomputation where needed:
- **Comma or rounding only:** 54 tokens, for example M2 table values (0.853 from 0.8527) and M3 counts (11,680, 21,277).
- **Rounded half-up by the record:** -0.221 (log -0.2206), -0.059 (-0.0585), 3.63 (3.625), 1.094 (1.0935).
- **Rounded in the text:** "about 6,500" is 6,468 in `docs/m1/logs/benchmark.log`; "22,000 to 31,000" is 22,444 to 30,645; "2.2 million" is 2,159,400 in `docs/m3/logs/exit_test.log:21`.
- **Sums:** 9,880 = 9,700 + 180; 110,201 = the flip counts of the seven cells, `docs/m3/logs/exit_test.log:42-48`.
- **Recomputed from the M2 width log:** slope 0.2105 (unweighted fit, three largest cells) and 0.2089 (199-1,364); K = 0.756 and 0.762 follow from them.
- **Constants, recomputed:** 0.138 and 0.362 are the window shares 1/(2(1+tau^2)) and tau^2/(2(1+tau^2)); 0.6282 = (5 + 5/tau^2)/11; 0.7236 and 1.2311 are vertex densities; 780 = C(40, 2) corner placements in the test; 360 is degrees.
- **Reviewer values quoted:** 0.2076 and 0.767 (`independent-review/m2/hot_runs_summary.log:20`); 0.744, 0.734, 0.748 (same file, lines 3-5).
- **Paper value:** 0.3841 (Tang-Jaric Eq. 6.12 at beta 0). This belongs to the G28 constants ledger (Fable).
- **Test-size parameters, found in the test code:** 60,000, 30,000, 20,000, 4,000, 80,000, 400, 180, 8,637, 0.05.

**3 tokens traced on 22 December** by `gates/g03_trace_three.py`, log `logs/G03_trace_three.log` (the first record, with these as untraced, is `first-runs/G03-run1.json`):
- M1 "about 2,100": it was logged after all, last line of `docs/m1/logs/compare_with_old_engine.log` (ratio 2144).
- M1 "1,063 random shift sets": the sum of the parts in the References note (300 + 300 + 300 + 120 + 40 + 3). Recounted with the core on 1,063 fresh shift sets: energy 2 in every one.
- M2 "patch size: 0.093": 2 pi x 0.89 / 60 = 0.0932 (formula in `docs/m2/research-note.md`, section 8). The 60 is a rounded patch side: the measured sides are 61.3 and 61.8, which give 0.091, the measured peak width.

**G46, 24 December 2026, on the fixed tree.** The amendment of the M2 record (items 10 and 11) brought 27 more tokens: 434 in all, 335 traced automatically. The 11 new ones that the script cannot trace, by hand:

| Token (M2 record) | Where it comes from |
| --- | --- |
| 0.2076 and 0.767 | item 7 of the same record, quoted again; traced above (reviewer values) |
| 46.7% of the sets | `G25_systematics.md`, table of the closure test, "m2 slope": 0.467 of 0.683, 4,000 sets |
| 68.3% | the share that one error claims, 0.683 in the same row |
| 1.97 times too wide | `logs/G25.log`, "B m2 slope", repeat: pull width 1.967 |
| 0.760 (to 0.772) | `docs/m5/exit-test.md`, Section 4, item 8 |
| 68.27% and 95.45% | the shares of one and two standard errors (definition) |
| 1.20 and 3.31 | `errors.student_factor(3, 0.6827)` = 1.197 and `student_factor(3, 0.9545)` = 3.307 |
| 0.620 | `G25_systematics.md`, "m2 K of one wave": 0.620 of 0.683 |

## C. Claims without a number (11 sentences)

All 11 sentences were mapped:
- **M4:**
  - "48 of 49" is in `docs/m4/logs/exit_test_part5_other_seeds.log`.
  - "96 of 96" is in `docs/m4/logs/exit_test.log`.
- **M5:**
  - "38 of 40 lines pass" is in `docs/m5/logs/exit_test.log`.
  - "6 of 8 lines pass" is in `docs/m5/logs/error_tools.log`.
  - The cause of the failed line rests on `scripts/m5/zero_temperature.py` and record 3.8.
  - "Reproduces their thermodynamics where the comparison has power" and "agree to 1%" are judgements resting on exit-test lines 1-38 and the addendum. Fable should judge them; they are not counts.
- **M6:**
  - "41 of 41 lines pass" is in the M6 logs.
  - Protocol commit 55b1ba2 exists.
  - `ribbon_sign_check.py` exists in project files.
  - `quick_key` against `state_key` is covered by `tests/m6/test_annealing.py`.

## D. Core lines the unit tests do not run

**Legacy code: dead for the record.** These modules are the February engine. Only the pre-M1 scripts (`scripts/experiments`, `viz`, `validation`, `dev_tools`) import them, and no milestone record does:
- `src/viz` (14 files)
- `src/obstacle_healing` (7)
- `src/utils` (5)
- `src/tilings/penrose_lift.py` (99 of 113 lines; only the legacy import in `json_io` touches it)
- `src/energy/{phason_strain, widom_inspired_energy, combinatorial_classifier}.py`

`src/simulation`, `src/growth` and `src/obstacle` are not imported at all. Together these hold about 3,450 of the 3,685 lines that do not run.

**Core (lattice, energy, sampler, measures, annealing): 240 lines.**

92 of them are refusals (`raise`). Stage 1 (G04-G06, G09, G12) probes the doors. The refusals that gate found missing are recorded there; the rest are error paths that no test triggers.

The other 148 lines, by function:

| Function (file) | Run by |
| --- | --- |
| `legacy_adapter.flip_delta` | M3 exit test (rerun in G39) |
| `obstacles`: ellipse shape, rim edges, wrap, joining pieces | M7 layouts (elliptical pore, open patch); G42 walks (ellipses, round patches) |
| `local_order.bright_peaks` | M7 local-order map (M7 exit test, G39 `--dry`) |
| `ribbons`: family summary, `state_ribbons` | G43 |
| `fast/open`: snapshot/restore | G15 line C, G42 |
| `fast/open`: `bad_edges`, mismatch positions, properties | `scripts/m7/figures.py`, M7 wall densities |
| `fast/__init__`: compiler build lines | G02 and G41 (fresh clones) |
| `fast/__init__`: sweeps and index counts | M5/M6 scripts (not checked) |
| `metropolis`: sweep, acceptance rate | `scripts/m5/ring_profile.py` and M4 scripts |
| `schedules.describe` | `scripts/m6/common.py`, G19 |
| `errors`: window-limit branches, constant series, zero-expectation cells | G12 (zero-expectation cells: found S2 there) |
| `errors`: numpy ImportError fallback | dead (numpy is required) |
| `json_io`: save/load to a path, legacy branches | G09, G10 |
| `exact`: FORBIDDEN in the listing, self-loops, `bad.append` | G18 pore/pin fixtures (not checked) |
| `perp`: strain options "fit"/None | M2 exit test (G39) |
| `state.py:117` (sign branch of the extended gcd) | G04 (cells with P < Q) |

**No gate known, or not checked:**
- `perp.py:253-257` (grid of centres) and `perp.py:104, 352`
- `stars.py:61-62`, `summary.py:59-60`, `torus.py:87`, `fourier.py:178`
- `classes.py:80, 135`, `rejection_free.py:198, 205`, `variants.py:61`
- `matching_rules.py:269, 275, 335-336` (forbidden-plan returns)

**G46, 24 December 2026** (`pytest --cov=src` on commit 7e5856e, 477 passed and 2 skipped): 56% of 8,419 statements. 3,445 lines of the legacy engine and 219 core lines do not run (before: 3,445 and 240). 96 of the 219 are refusals (`raise`). Core lines that are new in this list: refusals of the door fixes and the error tool (schedules, survival, arguments, approximant, json_io, classes, streams, errors, fast), the fallback of `errors._autocovariance` without numpy (dead), the flag "disagree" of `errors.combine_specific_heat`, and the clean-up after a failed compiler run. The list above without a known gate is as it was.

Proposal: one coverage run over the gate and exit-test scripts (`coverage run` on G13/G14, G18, G39, G42) would settle these lines. It was not run here.
