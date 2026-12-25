# Lab stage L5: design (25 December 2026)

Stage L5 of the lab studio (master plan, lab stages table): "The obstacle editor and a ribbon
view. Highlight any ribbon and see that it cannot cross a pore." Acceptance: "The ribbon counts on
screen equal those computed in M7." The plan's M7 section adds: place pores and pins by hand, place
and remove pinned tiles, highlight any ribbon to see how it passes each pore.

The L1 rule holds: **Python is the only physics.** The page draws what the engine sends. It
computes no ribbon, no count and no obstacle; it only finds which tile lies under a tap.

## 1. Whose code does what

| Step | Code |
|---|---|
| which tiles an obstacle takes, tidying, checks, walls, rim | `src/lattice/obstacles.py` (M7) |
| every move | `src/sampler/fast/open.py`, `OpenSampler` (M7) |
| every ribbon number | `src/measures/ribbons.py` (M7) |
| names, cutting into calls, record and replay, positions for drawing | `src/lab/obstacle_lab.py` (new) |
| page | `lab-studio/obstacles.html`, `app/l5.js`, `app/l5.css` (new) |

## 2. A layout and a run

- **Tilings**: cells of 76, 199, 521 and 1,364 tiles; round patches of radius 12 (cut from 1,364
  tiles) and 20 (M7's own, 1,545 tiles).
- **Obstacles**: up to 12, each a pore or a pinned region, cut in the order they were placed; a
  tile in two shapes belongs to the first. Shapes: disc, ellipse (tiles whose centre lies inside,
  M7's rule), or tiles picked one by one. M7's `tidy_tiles` then adds tiles that would hang on by
  less than an edge; the page says how many. At most 60 % of the tiles may be taken; M7's
  `check_layout` refuses what it cannot run, and the page shows the reason and keeps the old layout.
- **M7's 16 layouts** can be loaded by name.
- **Run**: a seed (text, as in M7), a hot start (M7's length by default) or the ideal tiling, a
  plan of stages (M7's fast and slow cooling, a hold, a quench), a reading every so many sweeps or
  at the end of every stage.
- **Damage at the walls**: every vertex within the reach of a wall at infinite temperature, the
  rest at a chosen one, for so many sweeps, then the plan goes on (M7's part 4).
- **During a run** the plan can be replaced and the walls heated. Obstacles stay where they are.

## 3. The run file (`qlab-obstacles/1`)

`config` (base, seed, start, hot_sweeps, read_every), `events`, `readings`, `stage_log`,
`keyframes` (at most about 40 pictures, thinned by a rule that depends only on the number of
readings), `info` (the fixed facts), `final` (with a SHA-256 of the sampler's arrays, random
streams, counters and clock).

**Contents of the kinds, fixed here** (reserved in L3):

- `{"kind": "pore" | "pin", "attempt": 0, "shape", "tiles"}`. `shape` is `["disc", fx, fy, radius]`,
  `["ellipse", fx, fy, a, b, degrees]` (centre in fractions of the cell, as in M7) or
  `["tiles", serial, …]`; `tiles` are the serials taken from the ideal tiling, after tidying.
- `{"kind": "plan", "attempt", "stages"}`, as in L4.
- `{"kind": "brush", "attempt", "zone", "slots", "how": {"mode": "wall", "reach"}, "stage"}`: L4's
  brush event with one more mode.

A reader refuses any other kind (`front` is still reserved), and an obstacle after the run has
started. `replay(record)` makes the run again from `config` and `events` and compares everything.
A tile or vertex exactly on an outline (within 1e-9) may be recorded on either side, because
Linux and Windows can round it differently; any other difference is refused.

## 4. Requests (`lab-studio/tools/serve_lab.py`)

| Request | Body | Answer |
|---|---|---|
| `POST /api/obstacle/m7` | `{}` | M7's 16 layouts |
| `POST /api/obstacle/layout` | `{base, obstacles}` | the layout, its ribbons, a picture of the start |
| `POST /api/obstacle/cooling` | `{size, schedule}` | M7's fast or slow plan |
| `POST /api/obstacle/start` | `{base, obstacles, seed, start, hot_sweeps, read_every, stages}` | layout, status, picture |
| `POST /api/obstacle/advance` | `{pieces, seconds}` | status, new readings, picture |
| `POST /api/obstacle/plan` | `{stages}` | status |
| `POST /api/obstacle/damage` | `{reach, sweeps, rest_beta}` | status, number of vertices heated |
| `POST /api/obstacle/record`, `/replay` | `{}`, `{record}` | the file; ok, differences |

## 5. The page

- **Editor** (left): tiling, tools Look, + Pore, + Pin, Remove; shape and sliders; the list of
  obstacles, each with ⇄ (pore to pin and back) and ×. The sliders change the chosen obstacle at once.
- **Map**: pores dark with a light wall, pinned tiles hatched, mismatches red, their side + or −
  when zoomed in. Faded copies of the cell round it. Drag or one finger pans, wheel or two fingers
  zoom, a tap places or highlights; a gesture never ends in a tap.
- **Highlight**: tap a tile for its ribbon, tap again for the other ribbon through it. Gold = the
  ribbon, with its two ends and the arrow on each; brown and dashed = what it was joined to before
  the pore was cut; dotted = its route at the start. Tap an obstacle: the tiles at its wall and all
  ribbons that end there or run through.
- **Readings** (right): the ribbon in words, how it stands to every obstacle, its balance written
  with its numbers; the totals; the list of all ribbons.
- **Curve**: paired and unpaired mismatches stacked, the ribbon bound dashed, the temperature below.
- Without Python the page shows saved runs.

## 6. Left on purpose

See the research note, section 5: sharper bound, obstacles during a run, distance profile. Edge
and the touch screen on haidar's own computer are still to be tried.
