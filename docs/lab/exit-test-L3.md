# Lab stage L3: acceptance test record (11 December 2026)

Plan, lab stages table, stage L3: "The decision panel is reproduced by hand for 20 recorded
moves. Movie mode stays smooth on the 4,406-tile sample, measured on your computer. The checks
read the drawn picture, not only the page's data, at two screen sizes."

Run: `node lab-studio/tools/check-l3.cjs` (Node 22, Playwright with Chromium, Python 3.13 with
numpy), log `docs/lab/logs/check_l3.log`: **37 of 37 checks pass** (32 for the acceptance
lines, 5 for the touch screen added on haidar's request, section 7). The earlier stages' checks
pass on the L3 page: `check-lab.cjs` **105 of 105** (`logs/check_lab.log`), `check-l2.cjs`
**79 of 79** (`logs/check_l2.log`). Engine tests: `python -m pytest tests/lab -q`: **50
passed** (`logs/unit_tests.log`), 17 of them new in `tests/lab/test_l3.py`.

Two of the three acceptance lines are met here. The third (smoothness **on haidar's
computer**) cannot be measured in the cloud container and is still open; section 2 gives what
was measured here.

## 1. The decision panel reproduced by hand: 20 of 20

Table: `docs/lab/logs/hand-check-L3.md` (written by the check). The 199-tile cell is first
disordered by a 4,000-attempt movie at T = 1.2; then the check steps through attempts until 20
Monte Carlo moves on a hexagon have reached their result (costly moves are the point; free
ones are kept up to 6). For each, from the **screen**: the red edges of the twelve-edge strip
before and after, ΔE, p and r as printed, the outcome; and from the **pixels** of the decision
bar: its filled fraction and the marker's place. The checker works each move out by hand:
ΔE = red after − red before; p = exp(−ΔE/T) (1 when ΔE ≤ 0); kept exactly when r < p; no r
when ΔE ≤ 0; energy after = energy before + ΔE if kept. **All 20 agree** (14 moves at +2, 12 undone and 2 kept; 4 at −2 and 2 at 0,
all kept), and the bar's fill and
marker sit at p and r.

Every microscope event is also checked inside the engine: the vertex the lab shows is the one
the M4 sampler picks, and the ΔE of the strip equals the sampler's dE (an error otherwise).

## 2. Movie mode on the 4,406-tile reference patch

| Measured in headless Chromium in the cloud container (no graphics card) | |
|---|---|
| after a 60,000-attempt movie at T = 1.5, screen = engine | E = 998, 13,293 flips, at 1440x900 and 1366x768 |
| 10,000 attempts/s chosen | 22 to 43 frames/s over four runs; map drawn in 9 to 19 ms typical; 0 full repaints |
| 100,000 attempts/s chosen | 23 to 30 frames/s; 22,000 to 32,000 attempts/s on screen (the engine's pace: the page says so) |
| tile layer kept between frames vs a full repaint | 0 of 351,000 pixels differ |
| after Pause in movie mode | screen = engine (checksum and move count) |

The check asks for at least 8 frames/s and a typical map draw under 40 ms here (a full repaint
of the 4,406 tiles costs about 120 ms in this software-only browser). The numbers vary between
runs because the engine and the browser share the container's CPU. **Still to do: run the
movie on haidar's computer (Edge) and read the frame rate the page prints under the controls.**

## 3. Paint checks read from the picture (A9), at 1440x900 and 1366x768

| | 1440x900 | 1366x768 |
|---|---|---|
| red edge midpoints painted red (reference, 998 mismatches) | 998 / 998 | 998 / 998 |
| tile centres in their colour (centres within 2.5 px of the tile's own outline not judged) | 2,718 / 2,718 | 1,569 / 1,569 |
| zoomed in: red edges / tiles | 15 / 15, 68 / 68 | 18 / 18, 73 / 73 |
| arrows one per edge: a point on each chevron's arm in its colour | 204 / 204 (30 on red edges) | 235 / 235 (36 on red edges) |
| red edges on screen = energy, one name per mismatch | 998 = 998 | 998 = 998 |
| histogram bars painted to their counts, exact ticks white at their height (cell-11) | 20 / 20 | 20 / 20 |

The decision figures are read from their pixels in the hand check (section 1).

## 4. Histogram against the exact Boltzmann weights (11-tile cell)

After 200 sweeps to forget the start, the count is restarted and 20,000 sweeps are made at
T = 1. All 20 tilings of the exact list are visited, none unknown. Pearson chi-square divided
by the statistical inefficiency (s = 2.66, from M4's blocking): **9.8 for 19 degrees of
freedom, p = 0.96**, every bar with a blocking plateau. The table on the page shows the
engine's numbers. (The two screen sizes run the same chain from the same seed, so they are one
test, drawn twice.) A unit test shows the same machinery failing at a wrong temperature.

## 5. Saved runs (A11)

- A run saved from the live lab after microscope trials, a temperature change and movie
  stretches holds trial, set-T, movie and keyframe events (format `qlab-run/3`).
- `replay_run` (Python) makes it again with the M4 sampler from its seed and agrees on every
  field; tampered runs are caught (unit tests), including a keyframe whose tiles, energy, names
  or present flags were edited (since the Independent review's F2: keyframes are compared whole,
  not by checksum only).
- Opened from disk without Python, it replays to the recorded final state; scrubbing onto a
  keyframe compares the replayed screen with the engine's copy ("Keyframe at move 6: screen =
  the engine's full copy"), and scrubbing starts from the last keyframe yet reaches the final
  state.
- Runs holding a reserved kind (`pore`, `front`) or an unknown one are refused with the event
  number, not skipped. L1 and L2 runs (formats 1 and 2) still replay (unit test with a
  format-2 run recorded by the L2 engine; `check-lab` replays L1 runs).
- No page errors in any check.

## 6. Demo run and preview

`lab-studio/runs/demo-cell-199.json` (4.3 MB, 608 events: 2 hand flips, 600 microscope
trials, 2 movie stretches of 12,000 attempts at T = 2.5 and 0.4, 30 panel keyframes),
recorded by `tools/record_demo.py`. The one-file preview built from it replays to the recorded
final state (checksum f92e9295) with no page errors.

## 7. Touch screen (added 11 December, haidar: zooming by touch did not work well)

The map had no two-finger pinch (a second finger was ignored, and lifting a finger could flip a
hexagon), and every zoom step painted all tiles again. Now: two fingers zoom about their midpoint
and pan with it; one finger pans; a finger lifted after a pan or pinch never flips; a tap picks
within 20 px; while a gesture runs the kept tile layer is drawn scaled and the tiles are painted
again every 200 ms and when it stops; a touchpad pinch zooms faster per step. Checked with
Chromium's touch events at 1366x768 on the reference patch: pinch 80 -> 240 px gives 3.000x with
the point between the fingers staying under them; a drag of (96, 48) px pans (96, 48) px; neither
flips anything; a tap 5 px beside a dot flips its hexagon (screen = engine); afterwards the kept
layer equals a full repaint (0 pixels differ). Not yet tried on haidar's touch screen.

## 8. On the corrected core (23 December 2026)

L1 to L3 were put on main, which holds M1 to M7 and the acceptance-gate fixes. One thing broke:
the demo run no longer replayed. Its panel keyframes held the minimax `outside` counts from
before door fix 11, which made the minimax origin unique (at event 59, for example, 33 recorded
and 39 now). The demo was recorded again with the same script and seed: every event and the
final checksum are unchanged; only the minimax window numbers of the panels differ (origin,
points, `outside`, `fraction`, `on_edge`). `test_the_committed_demo_run_replays_on_this_core`
now guards it. A run saved by the lab before door fix 11 still plays on
the page, but `replay_run` refuses it for the same reason when it holds panel keyframes.
