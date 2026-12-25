# Lab stage L2: acceptance test record (10 December 2026)

Plan (rev 220), lab stages table, stage L2: "The perfect tiling shows no red edge and every
point inside the window. Inspector values equal the M2 measures." M2 section, "In the live lab
(L2)": "no red edge on the perfect tiling with a fixed outline, and exactly two on a periodic
cell in its lowest state". All are met.

Run: `node lab-studio/tools/check-l2.cjs` (Node 22, Playwright with Chromium, Python 3.13 with
numpy), log `docs/lab/logs/check_l2.log`: **77 of 77 checks pass**. The L1 checks still pass
on the merged code (`check-lab.cjs`, 85 of 85, `docs/lab/logs/check_lab.log`). Engine tests:
`python -m pytest tests/lab -q`: **30 passed** (`docs/lab/logs/unit_tests.log`), 17 of them new
in `tests/lab/test_panels.py`.

How the checks compare: the page's numbers are read from the screen (the tables under the
panels and the inspector's text), and M2's numbers are computed separately from the engine's
snapshot by `lab-studio/tools/m2_values.py`, which calls only `src.measures` (no lab code).
Numbers on screen have six decimals; agreement means within 6e-7.

## 1. Lowest states

| | reference patch, 4,406 tiles (fixed outline) | cell, 199 tiles | cell, 1,364 tiles |
|---|---|---|---|
| shared edges with two arrows of one kind | 8,637 | 398 | 2,728 |
| edges whose two arrows point opposite ways | **0** | **2** | **2** |
| red edges = energy = M2 reversed single pairs | 0 | 2 | 2 |
| points outside their window (screen = M2) | **0 of 4,582** | **0 of 199** | **0 of 1,364** |
| window excess (screen = M2) | -0.009090 | -0.010831 | -0.003319 |
| width W2 (screen = M2) | 0.832203 | 0.833426 | 0.834792 |
| four tracked peaks (screen = M2) | 0.148037, 0.216332, 0.578357, 0.814928 | 0.146787, 0.213543, 0.575604, 0.813469 | 0.145951, 0.214273, 0.576423, 0.813914 |
| inspector excess = M2, sampled vertices | 30 of 30 | 30 of 30 | 30 of 30 |
| index values present | 4 | 4 | 4 |

The arrow check is made from what the page draws (`qlab.arrowAudit`): for every edge it
pairs the two tiles' arrows by the edge's midpoint (in any periodic repeat) and compares
kind and direction. So "no red edge" is checked on the picture itself, and so is the reason
an edge is red.

## 2. Disordered states

| | cell 199, 400 flips at T = 3 | reference, 400 flips at T = 2 |
|---|---|---|
| arrows opposite exactly on the red edges | 54 = 54 | 428 = 428 |
| outside their window (screen = M2) | 62 of 199 | 378 of 4,582 |
| window excess (screen = M2) | 0.859345 | 0.639320 |
| W2 (screen = M2) | 1.184115 | 0.885127 |
| four tracked peaks (screen = M2) | yes | yes |
| inspector excess = M2 | 30 of 30 | 30 of 30 |

(Seeds 9; the same numbers came out on two runs of the checks.)

## 3. Saved runs

- A run saved from the lab carries panel keyframes (24 on the cell, 8 on the reference patch).
  Opened from disk without Python, it replays to the recorded final state; at the last move it
  shows the last keyframe, labelled "the state on screen"; scrubbing to the middle shows the
  keyframe of that move; the arrows still clash on exactly the red edges.
- `replay_run` (Python) computes the keyframes again and compares W2, excess, outside count
  and the four peak heights; a changed W2 is caught (test).
- An L1 run (format `qlab-run/1`: no arrows, no panels) still loads and replays, and the page
  says it has no arrows and no panels.

## 4. Engine tests (tests/lab/test_panels.py)

- Arrows as in the 1990 figures, on disordered states of three tilings: double arrows meet at
  the apex (72 degrees thick, 144 thin); single arrows point to the obtuse end; in a thick tile
  both leave the opposite corner, in a thin tile both point into it.
- Drawn arrows disagree exactly on M2's reversed single pairs (three tilings, disordered).
- Lowest states: 0 disagreements on the reference patch, 2 on the 199- and 1,364-tile cells.
- Every point inside its window in the lowest states (four tilings).
- Panel numbers equal `window_report`, `perp_width` and `measure_all` (two tilings, disordered).
- A shift of the whole cell by a lattice vector moves no point of the window panel.
- Heating a cell lowers the brightest spots.
- Snapshots and events carry the engine's arrows; a run with keyframes replays and checks them.

## 5. Not tested here

- Edge on haidar's computer: the checks run in headless Chromium.
- How smooth the panels are in movie mode on 4,406 tiles (L3's test). They are throttled to
  one update every 0.5 s (1.5 s above 600 vertices) and can be switched off.
- The arrow picture was checked by the rule above, not by comparing pixels with the papers'
  figures. A reviewer should look at screenshot 02 (a red edge zoomed in).

## Changes after the Claude lab review (10 December 2026)

Review: `/mnt/project-files/lab/claude-lab-review.md` (L1 + L2, run on head 26a4adb; no physics
error). Applied here:

- A1: below 1,400 px the tiling keeps the wide column and the controls sit beside it (it was
  squeezed into 400 px). New check at 1366x768.
- A2, A3: Pause, a step taken while playing, and a temperature change put the moves the engine
  already made on the screen, then ask for the panels of that state. The panel cache now keys on
  the screen's move, so "the state on screen" is only said when true. New check: after Pause the
  screen, the engine and the panels are at the same move.
- A4-A6: a forbidden pick skips the trial stage (L1's choice, merged from L1 1f78744; the
  decision panel still names the index the centre would get); the mismatch text says "the hexagon's nine edges (six on its outline,
  three inside)"; the new centre is shown as old centre + the cube's signs, with the stored cell
  image in small type.
- A8: the sync line says "last checked at move N".
- A13: dashed outline of the fundamental cell, repeats at 0.3 opacity, and a "Repeats of the
  cell" toggle.
- A14: on a periodic cell the window panel says its points form a finite lattice.
- A15: tracked peaks show I/I0 beside the height (I0 = the same peak when the view opened).
- A16: lesson qualifies the log growth of W² (high enough temperature; locking near beta 2.5
  reported by Strandburg-Dressel, disputed by Tang-Jaric) and gives index = coordinate sum +
  `index_offset`.
- A17: smaller panel canvases and a wider panel column, so the diffraction pattern is above the
  fold at 1440x900.

Not applied, passed on for weighing: A9 (paint checks on canvas pixels), A11 (slimmer event
format and new event kinds before L3), A12 (one arrow per edge by default), and the part B ideas.

Checks after these changes: check-l2 79/79, check-lab 85/85. After merging L1 1f78744 (its own
review fixes, paint checks, sweeps on the energy axis, 0.15 s prefetch): check-l2 79/79,
check-lab 105/105, pytest tests/lab 33.

## Every line that differs from its first form (25 December 2026)

Asked for by the audit of past checks. Found by comparing `check-l2.cjs` and `tests/lab/test_panels.py` with their first versions.

| Line | First form | Present form | Looser? | Why |
|---|---|---|---|---|
| After Pause the screen, the engine and the panels are at the same move | compared as soon as the panels show the move on screen (61ae759) | the check first waits until the pause has finished (31249b0) | **yes, slightly** | The engine's last batch can still be on its way. A page that shows an old panel for a moment after Pause passes now |
| The same line, speed chosen | the last entry of the list, 3,000 picks/s | 3,000 by name | no | L3 added faster movie speeds after it |
| Format of a saved run | `qlab-run/2` | `qlab-run/3` | no | L3 changed the format |
| Pause and 1366x768 lines | not there | added | no, stricter | Claude lab review A1 to A3 |
| All other lines | as first committed | the same | no | |

The L2 check does not use L1's painted-pixel check, so the change described in the L1 record does not touch it.
