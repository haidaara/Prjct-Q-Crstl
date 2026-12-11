# Lab stage L4: design (11 December 2026)

Stage L4 of the lab studio (master plan, section "The lab studio", lab stages table): "The
annealing console: schedule editor, damage brush, heating and cooling curves building up, two
runs side by side." Acceptance: "A scripted run and the same run driven from the lab give
identical results for the same seed." The milestone lines of the plan say what is watched:
M5, "heating and cooling curves build up on screen while the tiling and its cloud of points in
perpendicular space change beside them"; M6, "draw a schedule, damage a region with a brush and
watch it heal, with two schedules side by side". The lab leftovers the plan gives to L4 are
covered too (section 6): the phason field, a phase map for a chosen diffraction spot, peak
height against the perpendicular wave vector, and two runs compared after a shift of the whole
tiling is removed.

The L1 rule holds: **Python is the only physics.** The page draws what the engine sends. It
never makes a move, never computes an energy, a zone, a healing time or a comparison.

## 1. Who makes the moves: M6's own runner

The console runs **M6's annealing runner** (`src/annealing/runner.anneal`) on **M5's compiled
sampler** (`src/sampler/fast`), the code that made M6's 41,424 production runs. It does not run
the M4 Python sampler of the microscope (L3). Reasons:

- the acceptance test asks for the same results as a *scripted* run, and the scripted annealing
  runs of the project are M6's;
- M6 already tested the two properties the console relies on (tests/m6): a schedule carried out
  in pieces makes the same moves as the uncut schedule, and stopping at the first passage to a
  target energy and going on changes nothing;
- speed: 12 million attempts per second, so a 1,364-tile cell cools through thousands of sweeps
  while the page watches.

What this costs: the compiled sampler knows **periodic cells only** (no fixed outline, no pins,
no pores) and the four-level energy only. The console offers the cells of 11 to 1,364 tiles.
The 4,406-tile reference patch stays in the microscope. The page says which sampler runs.

## 2. A run: plan, changes, readings (`src/lab/console.py`, `AnnealRun`)

- **Start**: a cell, a seed, a start (the ideal cell, its half-turn image, or hot = so many
  sweeps at β = 0 first, as M6's `make_sampler(hot_sweeps)` does, the clock then set to zero),
  an acceptance rule (Metropolis or heat bath, both M6's), and the reading step (every k sweeps).
- **Plan**: a list of stages, each a β held for a whole number of sweeps (M6's `Stage`). The
  page builds stages with M6's own functions (`schedules.linear_beta`, `linear_temperature`,
  `geometric_temperature`, `hold`, `quench`, `tang_jaric_cooling`, and the same temperatures in
  the heating direction) through `preset`, and the user may edit the table.
- **Changes while it runs** are recorded with the attempt number from which they hold:
  - `plan`: from this attempt on, the rest of the plan is this list (the running stage may be
    cut; the page sends what is left of it as the first row);
  - `brush`: a zone (a list of vertex slots), its description, and a stage heating it
    (`hot_beta` for the zone, `beta` for the rest, so many sweeps) put before the rest of the
    plan. This is M6's `damage(beta_hot, sweeps, beta_rest)` with M6's zone mechanism.
- **Whole sweeps only.** The page asks the engine to advance whole sweeps, so every change falls
  on a whole sweep and the attempt numbers in the record are exact. Inside a piece, `anneal`
  runs a one-stage M6 schedule with the stage's zone.
- **Readings** at attempt numbers fixed at the start (multiples of the reading step, counted
  from zero): attempt, the stage's β, energy, W² (M5), number of vertices outside their window
  with the window at the mean (M6's `WindowCounter`, the run placement set in L3), mean vertex
  index (odd under the half turn, M4/M5), accepted moves, and the zone being heated (or none).
- **Healing time** (M6's first passage): watched from the start if the start is above energy 2,
  and again from the end of every damage stage; the attempt and the number of accepted moves at
  the flip that first brings the energy to 2 (the lowest energy of a periodic cell, M5) are
  recorded. Damage stages are never watched.
- **Stage log**: for every finished stage, its attempts, the energy at its end, and the mean
  energy over the readings of its second half (drawn on the energy–temperature plot; a display
  summary, not an equilibrium average: that is M5's job).
- **Light frames** at the end of every stage (up to 80): tiles and red edges, so that a saved
  run can be looked at without Python.

## 3. The run file (`qlab-anneal/1`) and the acceptance test

A console run is saved as one JSON file: configuration, every change with its attempt, every
reading, the passages, the stage log, the light frames, and the final state (attempt, energy,
and a SHA-256 of the sampler's arrays, random streams and counters). It is a script:

- `replay(record)` makes the run again from the configuration and the changes alone, through the
  console, and compares every field (readings, passages, stage log, light frames, final hash);
- `scripted(record)` makes it again **with M6's functions only** (`make_sampler`, `disc_zone`,
  `schedules`, `anneal`), cutting the plan at the recorded changes; it shares no code with
  `AnnealRun.advance`;
- `lab-studio/tools/l4_scripted.py` is a stand-alone script that does not import the console at
  all: it writes one fixed M6 run (disc damage, then β rising linearly, then a quench).

**Acceptance test** (`check-l4.cjs`, part 1): the same run is set up and driven by hand on the
page (presets clicked into the plan, a disc brushed on the tiling, played at three speeds,
paused, stepped, run to the end), and compared with `l4_scripted.py` for the same seed. Every
reading, the zone, the healing time, the energy at the end of every stage and the final hash
must be identical, and the screen must show the script's final energy and healing time.
Part 2 does the same for a run steered while it goes on (painted brush, plan change), against
the engine's replay and the M6-only script.

Kinds: a console run holds `plan` and `brush` only. A reader refuses any other kind (the page and
`check_events`), as L3's reader does. The microscope's format 3 still refuses `brush`: the
microscope has no zones.

**Content of the brush, fixed here** (reserved in L3): `{"kind": "brush", "attempt", "zone",
"slots", "how", "stage"}`. `how` is either `{"mode": "disc", "fraction", "centre_slot"}` (M6's
`disc_zone`: the given share of the vertices nearest that vertex, nearest periodic image) or
`{"mode": "paint", "radius", "points"}` (every vertex within the radius of a drawn point,
nearest periodic image). `stage` = `{"beta", "sweeps", "hot_beta", "zone"}`. A zone is a list of
vertex slots; a vertex keeps its slot when it flips (M6).

## 4. Requests (local server, `lab-studio/tools/serve_lab.py`)

| Request | Body | Answer |
|---|---|---|
| `POST /api/anneal/new` | `{label A/B, cell, seed, start, hot_sweeps, rule, read_every, stages}` | info, status, frame, readings |
| `POST /api/anneal/preset` | `{kind, parameters}` | stages built by M6's schedules |
| `POST /api/anneal/advance` | `{label, sweeps, frame}` | status, new readings, frame |
| `POST /api/anneal/plan` | `{label, stages}` | status (a `plan` event recorded) |
| `POST /api/anneal/zone` | `{label, how}` | the zone's slots (nothing recorded) |
| `POST /api/anneal/brush` | `{label, how, hot_beta, sweeps, rest_beta}` | status, frame, zone id and slots |
| `POST /api/anneal/record` | `{label}` | the run file |
| `POST /api/anneal/replay` | `{record}` | ok, differences, final state |
| `POST /api/anneal/compare` | `{}` | A against B after the best shift |
| `POST /api/anneal/peaks` | `{label}` | I, I₀, I/I₀, \|Q⊥\|² per peak |
| `POST /api/anneal/phase` | `{label, m, radius}` | local phase and amplitude per tile |

## 5. The page (`lab-studio/anneal.html`, `app/l4.js`, `app/l4.css`)

- **Run card**: cell, seed, start, rule, reading step; tabs A and B; "Copy to B".
- **Plan card**: presets (M6's schedule functions, built by the engine), the table (T and β both
  editable, sweeps), "Use this plan now" (a `plan` event), a small plot of T against sweeps
  (done stages green, damage orange).
- **Damage brush**: disc (M6's share of vertices round the clicked vertex) or paint strokes;
  hot T (1000 or more stands for β = 0), sweeps, rest temperature (default: the running one).
  The zone is shown ringed before and after it is heated.
- **Two maps side by side**, each with an inset of perpendicular space (the four windows, every
  vertex at h̃ − ⟨h̃⟩, outside points drawn as ×, a shape of their own). The tiles are drawn
  in the cell with the eight neighbouring copies faded. Colour layers: tile type, **phason
  field** (each tile's |h̃ − ⟨h̃⟩| averaged over its corners, one viridis scale for A and B),
  **A vs B** (tiles the other run does not have after the best shift), **phase of a chosen
  spot**. Pan by drag, zoom by wheel or two fingers (touch), brush by click, tap or drag.
- **Curves**: energy per tile against T (every reading as a dot, the mean of each stage's second
  half as a mark whose shape says whether the stage followed a cooling ● or a heating ▲ step,
  colour = run; Tang–Jarić's fitted equilibrium curve dashed for orientation); a chosen measure
  against sweeps for both runs (energy, T, W², share outside, mean index with its exact mean 2.5,
  acceptance), with the healing times marked.
- **Peaks**: I/I₀ against |Q⊥|² for both runs, log scale; a click on a peak chooses the spot whose
  phase the maps show; a phase wheel.
- **Save run / Load run / Check replay**: a loaded run is shown without Python (curves from its
  readings, the tiling at the end of its last stage).
- Keys: space or p play/pause, n one sweep, b brush on/off.

## 6. The L4 leftovers of the plan

| Leftover | Where |
|---|---|
| Phason field: each tile's perpendicular displacement with the drift removed | layer "phason field" (h̃ already has the cell's strain removed, M2; the mean is subtracted) |
| Phase map for a clicked diffraction spot | click on the peak plot; layer "phase of the chosen spot" (section 7 of the research note) |
| Peak height against perpendicular wave vector | the peak plot; shown, not fitted (research note, section 4) |
| Two runs compared after removing a shift of the whole tiling | layer "A vs B" (`compare`) |

## 7. Left on purpose (not decided here)

- No new physics was decided (haidar's rule this week). Points for the plan maker are in
  `research-note-L4.md`, section 4.
- Smoothness on haidar's computer (Edge, touch screen) is still to be seen; the checks here run in
  headless Chromium.
- The console has no fixed outline, pins or pores (compiled sampler); those come with M7 and L5.
- Smaller leftovers not taken: vertex-star layer, mismatch count per edge family, Ammann bars,
  run hash on exported figures.
