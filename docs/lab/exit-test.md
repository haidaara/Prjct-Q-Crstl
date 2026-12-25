# Lab stage L1: acceptance test record (10 December 2026)

Plan (rev 211, lab stages table), stage L1: "The picking tests of the panel criteria pass on
all tiles. After 10,000 flips the state on screen equals the engine's state. A saved run
replays to the same final state." All three are met.

Run: `node lab-studio/tools/check-lab.cjs` (Node 22, Playwright with Chromium, Python 3.13),
log `docs/lab/logs/check_lab.log`: **105 of 105 checks pass** (61 at first; 24 added on
10 December for Undo and Redo, section 5; 20 for painted pixels and laptop window sizes,
section 7). Engine tests: `python -m pytest tests/lab -q`, log
`docs/lab/logs/unit_tests.log`: **13 passed** (31 s).

## 1. Picking on all tiles

On the 199-tile and 1,364-tile cells and the 4,406-tile reference patch, before and after
10,000 flips:

| Check (panel criteria, "Explore the plane") | Result |
|---|---|
| every tile is found at its centre | 199/199, 1,364/1,364, 4,406/4,406 |
| every tile is found at its centre in a repeat of the cell | 199/199, 1,364/1,364 |
| a point 1e-4 inside each of a tile's four edges picks that tile | 796/796, 5,456/5,456, 17,624/17,624 |
| a point exactly on an edge picks the lowest serial of the tiles that hold it (the studio's tie rule) | same counts |
| a point outside the open patch picks nothing | yes |
| every vertex is found at its own position (the click target of a flip) | 199/199, 1,364/1,364, 4,582/4,582 |

## 2. After 10,000 flips the screen equals the engine

On each of the three tilings: 25 flips by hand, then Monte Carlo trials through the page until
10,000 flips were made (T = 2.0, 1.5 and 1.0; 39,797, 42,643 and 64,167 events). Then the
page's own state was compared with the engine's snapshot:

| Compared | Result |
|---|---|
| all tile faces (lowest corner and families of every serial) | equal on all three |
| checksum (FNV-1a, computed separately in Python and in the page) | df08d0e6, c6187cdc, f3d553da on both sides |
| status and tile count of every vertex (the dots) | equal: 199, 1,364, 4,582 vertices |
| red edges and energy | equal: 54, 302, 614 |

The page also does this comparison by itself while running: after each batch it compares its
checksum with the engine's and shows "Screen = engine after move n".

## 3. A saved run replays to the same final state

Each of the three runs was saved (`/api/run`) and loaded into the page opened from disk with
no engine. Played to the end, the screen reached the recorded final checksum on all three.
Stepping back and forth at the middle of the run gives the same screen state. In Python,
`replay_run` re-makes every move from the seed and compares 13 fields of every event; a run
with one random number changed is caught (test `test_saved_run_replays_and_a_changed_record_is_caught`).

## 4. Engine tests (tests/lab)

- The energy change counted on the hexagon's twelve edges (six outline, three inner before
  and three after) equals a full recount after every move, with M2's violation census and with the model choice pilot's independent acute/obtuse
  rule (29 and 199 cells, reference patch, 3,000 trials each). No double or mixed violation.
- Lowest states: 2 mismatches on the 199 and 1,364 cells, 0 on the reference patch.
- Metropolis: dE <= 0 is always accepted and draws no number; dE > 0 is accepted exactly when
  r < exp(-dE/T).
- Forbidden flips occur only at short hexagons (one thick, two thin) with centre index 2 or 3.
- A hand flip followed by its inverse restores the state and the energy.
- A snapshot rebuilds the same state, slot order and vertex statuses.
- The teaching sampler on the 11-tile cell at T = 1: mean energy 2.2999 over 20,000 sweeps
  against the exact 2.30386 (0.20908 against 0.209442 per tile). The tolerance (0.04) is loose on
  purpose; it would not catch a small bias, which is M4's job with error bars.

## 5. Undo and Redo (fix from the independent review, 10 December)

The first Undo flipped back the newest changed event; since the undo was itself a changed
event, pressing it twice made the flip again. Now the page keeps a stack of done flips (Monte
Carlo or by hand): Undo takes back the newest one still standing by flipping at its new centre
(all later flips are already taken back, so that hexagon is still there) and moves it to a Redo
stack; Redo makes it again; any other flip clears Redo. The engine records these moves as kinds
`undo` and `redo` (outcomes `undone`, `redone`), so a saved run replays them. Checked on all
three tilings: two Undos after two flips restore the starting tiling one flip at a time, two
Redos make both flips again, a new flip clears Redo, Monte Carlo flips are taken back too, and
the screen still equals the engine afterwards. Engine test:
`test_undo_and_redo_moves_replay_and_restore`.

## 6. References cross-check (10 December)

Brain map note 15 (`brain-map/15-lab-L1-L2-crosscheck.md`): none of the eight statements of the
result summary fails. Folded in: the edge count is nine before and nine after (six shared outline
edges, three inner edges that differ, twelve in all); the exact 11-tile mean is 2.30386; the
demonstration's second flip is chosen to be free (see the demo note in `lab-studio/README.md`).

## 7. Claude lab review (10 December)

A second Claude read the page and the engine (`/mnt/project-files/lab/claude-lab-review.md`); it
found no physics error. Applied in L1:

- Pause and a temperature change now wait for the request in flight, show the moves already
  fetched, and redraw, so the next step uses the new temperature (A3). Moves are fetched about
  0.15 s ahead instead of a fixed batch.
- A pick that cannot flip (no hexagon, forbidden, pinned, open) goes straight to Result; the
  Trial flip stage is shown only when there is a trial tiling (A4).
- The trial text says the red edges are on the hexagon's edges (six outline, three inner) (A5).
- The new or would-be centre is written as the picked vertex plus the cube's signs, for example
  "= picked +e1 +e2 +e4", with the stored image in small type when it differs (A6).
- Speeds read "picks/s", the skip box says the speed then counts hexagon picks only, and the
  energy curve's axis reads "N moves (trials and hand flips) · S sweeps" (A7). The sync line says
  "last checked at move n" (A8). The legend shows the dashed "Removed by the last flip".
- Painted pixels (A9): on every tiling, after 10,000 flips and zoomed in 2.7 times, the middle of
  each red edge is red on the canvas, each tile centre has its tile's colour (dots hidden; centres
  under a red line not judged) and, when zoomed, each flippable vertex is yellow. The 199-tile cell
  is also run at 1366 x 768 and 1280 x 720 (tiling on the left, all picking and paint checks pass).

Not in L1: the narrow-window break (A1, in L2's 1400 px rule) and stale L2 panels (A2) belong to
the L2 branch; slimming the event format for recorded runs (A11) is a decision before L3 records.

## Not part of L1 (later stages)

Arrows on the edges, index colours, perpendicular space, diffraction (L2); the validated
sampler, histograms against exact weights, movie mode measured on haidar's computer (L3).
Hover, wheel, drag and touch were exercised only in headless Chromium, not in Edge on haidar's
computer.

## Every line that differs from its first form (25 December 2026)

Asked for by the audit of past checks. Found by comparing `check-lab.cjs`, the page's paint check and `tests/lab` with their first versions.
**Looser** means that a page could pass now that would have failed before. This record had not named the first two changes; they were made for
L3, a day after it was written.

| Line | First form | Present form | Looser? | Why |
|---|---|---|---|---|
| Painted tile centres | every centre judged, except under a red line (1f78744) | also not judged: centres within 3 px of the tile's own outline (d2ee399), since e1d9917 within 2.5 px | **yes** | A thin tile seen small: its own outline can reach its centre. On the 4,406-tile patch in full view the centres left out went from 426 to 1,688 (first and present `logs/check_lab.log`; the two runs are not the same moves). Zoomed in 2.7 times none is left out there, but only the 1,229 centres in view are judged. On 1,364 tiles 17 are left out, on 199 tiles none |
| Painted dots of flippable vertices | every dot judged | dots within 3 px of the dashed outline of the periodic cell not judged; the marks of L2 and L3 (vertices outside the window, trails) hidden | **yes** | The dashed outline, new in L2, and these marks are drawn over the dots (d2ee399) |
| Reason given for a pick without a hexagon (engine test) | the sentence says how many tiles meet | the event holds the number of tiles, not 3, and no sentence | **yes**, for the wording only | Since L3 the page writes the sentence from the numbers; no test reads it there |
| Exact mean of the 11-tile cell in the engine test | 2.30387 | 2.30386, the same tolerance 0.04 | no | References cross-check (section 6) |
| Undo and Redo, painted pixels, two laptop window sizes | not there | added | no, stricter | Sections 5 and 7 |
| All other lines | as first committed | the same | no | Only the way the page is asked for its state changed |
