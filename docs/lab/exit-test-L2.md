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
