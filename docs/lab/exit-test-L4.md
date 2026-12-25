# Lab stage L4: exit test (11 December 2026)

**Acceptance test of the plan:** "A scripted run and the same run driven from the lab give
identical results for the same seed." **Passed.**

Run on the cloud container (Linux, headless Chromium through Playwright, Python 3.13 with numpy,
the compiled M5 sampler built with cc). Branch `claude/project-thread-nys49c` (L3 at b71f2f5 with
M6 at d3317d6 merged in). Logs: `docs/lab/logs/check-l4.log`, `check-lab-L4.log`, `check-l2-L4.log`, `check-l3-L4.log`,
`pytest-lab-L4.log`; screenshots:
`docs/lab/screens-L4/`.

## 1. The acceptance test (check-l4.cjs, part 1)

Set up and driven by hand on the page, as haidar would: two presets clicked into the plan (β
rising linearly from 1 to 4 in 7 steps over 700 sweeps, then a quench of 100 sweeps), the 199-tile
cell, seed 11, a disc brushed by a click on the tiling (30 % of the vertices round the clicked
vertex, infinite temperature, the rest at T = 0.25, 20 sweeps), then played at 10 sweeps/s,
paused, three single sweeps, 100 sweeps/s, as fast as the engine, paused, run to the end.

Scripted side: `lab-studio/tools/l4_scripted.py --cell 199 --seed 11 --centre-slot 187`, which
uses M6's functions only (`make_sampler`, `disc_zone`, `damage`, `linear_beta`, `quench`,
`anneal`, `WindowCounter`) and does not import the console.

| Compared | Lab | Script | |
|---|---|---|---|
| readings (attempt, energy, W², outside, mean index, accepted moves) | 821 | 821 | identical |
| zone | 60 vertices round slot 187 | 60 | identical |
| healing time (attempt from, at; accepted moves) | 3,980 → 61,502; 7,978 | same | identical |
| energy at the end of each stage | 9 stages | 9 | identical |
| final state (SHA-256 of all arrays, random streams, counters) | dd3aefffc2ebe964 | dd3aefffc2ebe964 | identical |
| on the screen | "E = 2 … healed in 289.1 sweeps" | E = 2, (61,502 − 3,980)/199 = 289.1 | identical |

The record holds two changes, the plan and the brush, both at attempt 0: playing, pausing,
stepping and the speed changed nothing.

## 2. The other checks (check-l4.cjs, 37 of 37)

| Part | What | Result |
|---|---|---|
| 2 | a run steered while it goes on (hot start, painted brush at sweep 600, plan changed at sweep 615): replay by the engine from the record (1,266 readings, 2 passages, 14 stages, 14 stage-end tilings, final state) and the M6-only script of the console | all agree |
| 3 | two runs side by side: same settings and seed differ in 0 of 76 tiles after the shift is removed; another seed in 30 (shift 0, 2, 3, −2, −3), as the engine says; both runs drawn on the curves; stage means from the engine | pass |
| 4 | paint checks at 1440x900 and 1366x768: every red edge red at its midpoint, 12 tile centres in their type colour, 12 in the phason-field colour on one scale for A and B (colour map re-implemented in the check), the outside count shown = engine's, zone rings round the engine's zone vertices (10 of 10) | pass |
| 5 | a saved run shown without Python (static server only): final energy and the energy–temperature curve from its readings; a run holding the kind "pore" is refused | pass |
| 6 | touch: a tap with the brush makes a zone; two fingers spread zoom in (26 → 79 px per edge) | pass |
| 7 | peaks: the page holds the engine's 20 heights and draws each at its \|Q⊥\|² and I/I₀; a click on a peak maps its phase (521 tile phases = engine's); tile hues carry the engine's phase within 4° (12 of 12) | pass |
| — | no page errors | 0 |

## 3. Unit tests and earlier stages

- `pytest tests/lab`: 64 passed, of them 14 new in `tests/lab/test_l4.py` (the console in random
  pieces with brushes and a plan change equals the M6-only script on the 29-, 76- and 199-tile
  cells, all three starts, both rules; damage at the start equals one uncut `anneal`; healing
  time = M6's first passage after the damage; replay catches a changed reading and a changed
  stage-end tile and refuses unknown kinds; frame counts = M2/M6 counts and the phason field
  recomputed from the M1 state; the comparison removes a zero-sum shift; presets = M6 schedules;
  paint zones; bad input refused; peak ratios of the ideal cell and their fall when hot; spot
  phase in step on the ideal cell).
- `pytest tests/m6`: passes (the merged M6 is unchanged).
- Earlier lab stages after the merge: `check-lab.cjs` (L1) 105 of 105, `check-l2.cjs` 79 of 79,
  `check-l3.cjs` 37 of 37.

## 4. Preview

A one-file page with two saved demo runs (`lab-studio/runs/anneal-demo-{A,B}.json`, made by
`tools/record_anneal_demo.py`: 199 tiles, seed 21, hot start; A cools slowly, β 0 to 4 over 1,600
sweeps, B is quenched; then both get the same disc damage and heal at β = 4) opens without Python:
https://claude.ai/artifact/7xUqwosFGNbnz6aUik9Xgy (built by `tools/build_preview_l4.py`). It shows the
curves and the tiling at the end of every stage; the live parts need the engine.

## 5. Not tested here

- Smoothness on haidar's computer (Edge, touch screen). Here, headless: 7 to 30 ms per frame on
  199 tiles; the engine's share is in `research-note-L4.md`, section 2.
- The phase colours are checked for hue only (the faded saturation of weak tiles is not).
- The e(T) plot's paint check counts drawn marks only, not where they sit (Independent review).

## 6. Independent review (11 December 2026, 21:17Z): PASS, two fixes made

Review: `/mnt/project-files/independent-review/lab-l4/review.md`. It re-ran the console against
`scripted()` and `replay()` under mid-stage brushes, stacked brushes, mid-stage plan changes,
1-sweep pieces, heat bath and the half-turn start (all equal), and recomputed energy, disc zone
and Q⊥ independently.

- **F1 (Medium), fixed:** a stage cut by a brush was logged as beginning `sweeps × N` before its
  end, and its late mean took in the brush's hot readings (76 tiles, hold at β = 3 for 1,000
  sweeps, brush at 700 for 200: logged from sweep 200, late mean 9.01 against the hold's own
  2.38). Now each stage keeps its first attempt and its own readings; the late half is counted
  in its own attempts (`own_attempts` in the log). Test
  `test_stage_cut_by_a_brush_keeps_its_own_start_and_late_mean` is the reviewer's case.
- **F2 (Low), fixed:** a brush after a finished plan that ended at β = 0 rested at β = ∞; now
  it rests at the plan's last β (∞ only before any stage ran). Test
  `test_brush_after_a_plan_that_ended_hot_rests_at_that_beta`.
- Wording: each passage now carries the energy just before the damage and the page says whether
  the time is a repair; the research note and lesson no longer suggest that heating erases the
  phase of strong spots. Demo runs and the preview were recorded again (same passages).
- After the fixes: `pytest tests/lab` 64 passed; `check-l4.cjs` 37 of 37.

## 7. On the corrected core (23 December 2026)

Put on main, which holds M1 to M7 and the acceptance-gate fixes. Nothing in the console had to
change: `check-l4.cjs` passes, the seven presets are accepted by the stricter schedules, and
both demo runs replay without a difference and equal the M6-only script
(`test_the_committed_demo_runs_replay_on_this_core` now guards the replay).

## 8. On Windows (23 December 2026)

The compiled sampler was built with `cc` into a `.so`, so the console could not run on stock
Windows. It now builds a DLL there, with GCC (MinGW-w64) or the Python package `ziglang`
(`src/sampler/fast/__init__.py`). Checked on GitHub's Windows machines, once with each compiler,
in a folder with spaces in its name (`.github/workflows/windows.yml`):

- the 36 state hashes of `gates/g08_child.py` (plain, two rules with zones, open edges,
  rejection-free) equal those of Linux, and so does the final hash of the acceptance run
  (dd3aefffc2ebe964);
- `check-l4.cjs` passes, 37 of 37.

One difference between the systems was found and handled. The cosines of the C library differ in
the last digit, so positions do too. A run recorded on Linux was therefore refused by
**Check replay** on Windows: vertices at equal distance from the brush centre were taken in
another order at the disc's rim, and keyframes were compared digit by digit. Replay now uses the recorded
zone if it is a correct zone of that brush up to such ties, and compares widths and positions
within 1e-9. Tilings, energies, counts and hashes are still compared exactly. A NEW disc brushed
with the same settings on the two systems can still differ in which of the tied vertices it
takes; the record says which.

## 9. Every line that differs from its first form (25 December 2026)

Asked for by the audit of past checks. Found by comparing `check-l4.cjs` and `tests/lab/test_l4.py` with their first versions (0542adb, 2f347ab).

| Line | First form | Present form | Looser? | Why |
|---|---|---|---|---|
| Replay of a record: widths and positions | equal digit by digit | equal within 1e-9; a brushed disc may differ in vertices at equal distance from its centre | **yes** | Section 8: the last digit of the cosines differs between Linux and Windows. Tilings, energies, counts and hashes are still exact |
| Same healing time as the script | the whole record of the passage equal | its three numbers (from, at, moves) equal | no | The record gained a fourth field that the script does not have, the energy before the damage |
| Text on the screen after healing | "healed in ... sweeps" | "E = 2 reached ... sweeps after the damage (E was 2 before the damage: a repair)" | no, stricter | Independent review: the first text did not say what had healed |
| Two-finger zoom | fingers at the vertex's first place on screen | place looked up again after the button click | no | The click can scroll the page |
| All other lines | as first committed | the same | no | |
