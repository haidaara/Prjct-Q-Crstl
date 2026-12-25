# Lab stage L5: exit test (25 December 2026)

**Acceptance test of the plan:** "The ribbon counts on screen equal those computed in M7."
**Passed.**

Run on the cloud container (Linux, headless Chromium through Playwright, Python 3.13 with numpy,
M7's compiled sampler built with cc). Branch `claude/project-thread-qvdcm5`, from main 181eaa0 (M0 to
M7, gates and L1 to L4). Logs: `logs/check-l5.log`, `logs/check-lab-L5.log`,
`logs/check-l2-L5.log`, `logs/check-l3-L5.log`, `logs/check-l4-L5.log`; screenshots: `screens-L5/`.

## 1. The acceptance test (check-l5.cjs, parts 1 and 2)

Obstacles are placed on the page by clicks and sliders, the run is driven by hand (Play at three
speeds, Pause, single readings, run to the end), and at several moments the counts are read from the
**text on the screen**: 13 totals and every row of the list of ribbons. The other side is
`lab-studio/tools/l5_scripted.py`: M7's `Layout`, `one_run` and `measure` from
`scripts/m7/common.py`, the code of M7's production. It does not import the lab's engine.

| Run | Moments | Energies on the screen | Ribbons compared | |
|---|---|---|---|---|
| two pores by hand (disc 3.2, ellipse 4.5 × 1.8 at 54°), 521 tiles, a reading every 3 sweeps | 5 | 162 … 0 | 37 | equal |
| a pinned region by hand (disc 4.1), 521 tiles, every 5 sweeps | 4 | 178 … 2 | 23 | equal |
| a pore and a pinned region together, 199 tiles, end of stages | 3 | 59, 7, 4 | 16 | equal |
| round patch with a pore, damage at the wall, from the ideal tiling | 2 | 46, 0 | 66 | equal |
| the same patch from M7's hot start | 1 | 3 | 66 | equal |
| M7's production run `m7/p2/cool_fast_pore_521/0` | 3 | 167 … 2 | 28 | equal |
| M7's production run `m7/p2/cool_fast_pin_521/0` | 2 | 162, 2 | 23 | equal |

The moments in the middle of the first two runs depend on how fast the machine plays; the script is
given the readings at which the screen was read. The 13 totals: energy, mismatches, pairs, unpaired,
ribbons with a pair, net sides changed, closed and open ribbons with a net side, bound, open, closed,
by family, flips. Per ribbon: family, tiles, open or closed, mismatches of side + and −, net, D. Also
equal: all 90 energies of the first run's curve and the size of the damage zone (125 vertices). M7
has no layout with pores and pins together; there the script cuts and pins the listed tiles with M7's
state functions and measures with M7's `measure`, its check of the wall labels included.

## 2. "Highlight any ribbon and see that it cannot cross a pore" (part 3)

- Each of the 28 ribbons of a 521-tile tiling with a pore was highlighted in turn after a run at
  T = 0.6: the gold pixels are the tiles of that ribbon and no others (926 tiles), and none of the 58
  tiles taken out is ever gold.
- After 70,972 flips all 32 ribbon ends sit on the same wall edges as at the start, one on each of
  the 32 edges of the wall.
- A tap picks one ribbon of a tile, a second tap the other.

## 3. The other checks (44 of 44 in all)

| Part | What | Result |
|---|---|---|
| 4 | editor: tile by tile and back, ⇄, slider, Remove; too large, unknown kind and empty obstacles refused with a reason, the layout stays; locked during a run | pass |
| 5 | a run steered on the way (walls heated, plan replaced) made again by the engine from its file; one changed number is found; the file shown without Python with the same counts; `front` refused | pass |
| 6 | touch: tap places and highlights, two fingers zoom, one finger drags and places nothing | pass |
| 7 | paint at 1440x900 and 1366x768: 23 of 23 mismatches red and none of the 964 other edges (all 987 edges looked at), pore dark, every pinned tile hatched, nothing cut off or overlapping | pass |
| – | no page errors | 0 |

## 4. Unit tests and earlier stages

- `pytest`: 531 passed, 2 skipped (515 before L5, 16 new in `tests/lab/test_l5.py`): all 16 M7
  layouts built equal (tiles, invariants, bound, hot start, both schedules); four production runs of M7
  and one with damage equal at every stage; ends, lengths and balances after every reading; names;
  driving changes nothing; replay catches changes; refusals; the demo runs equal M7's runs.
- L1 `check-lab` 105 of 105, L2 79 of 79, L3 37 of 37, L4 37 of 37.

## 5. Found and corrected on the way

1. On a round patch with a pore the hot start was as long as the tiling *before* the cut; M7 counts
   the tiles left. Found by the unit test on M7's layout "patch_pore", corrected, and a hot patch
   added to part 1.
2. The faded copies were painted over mismatches at the edge of the cell; the cell is now painted
   last. Found by part 7.
3. Choosing "hold one temperature" squeezed the plan's fields to a few pixels. Seen in a screenshot;
   part 7 now checks field widths.

## 6. Not tested here

Edge and the touch screen on haidar's computer. The same check runs on GitHub's Windows machines with
both compilers (`.github/workflows/windows.yml`).

First Windows run (d68f0ef): 528 unit tests passed on both machines, `check-l5` passed with gcc and
stopped with ziglang. The page was right: that machine finished a plan while the check still meant to
press "Run to the end", a button that is off by then. The check now allows for it.

## 7. Independent review (25 December 2026): passed, three findings corrected

The reviewer's own energy, ribbon list and wall check, sharing no code with `src/measures/ribbons.py`,
agreed with the engine at 65 of 65 moments on five layouts. Corrected since:

1. For pores and pins together `l5_scripted.py` had left M7's layout kind at "none", which switches
   M7's check of the wall labels off. It is on now, and reads false when a wall vertex is moved.
2. "No other edge is red" looked at two edges of each tile and so missed a third of all edges. It
   now looks at every edge once.
3. The dashed line of the curve now says "a floor; not always reached".

The hatching of pinned tiles was accepted at 90 %; all are now required. The research note's label
argument cites M7's local fact about flips where it needs it.
