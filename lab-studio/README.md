# Qcrystal Lab Studio (live lab)

The live lab of the master plan, stages L1 to L5. L1: the tiling drawn live from the M1 core,
flips by click, and a Monte Carlo microscope that shows every pick, the energy change, the
acceptance probability, the random number and the outcome, with one sentence saying why.
L2: the arrows on every edge, vertex index colours, the perpendicular-space (window) panel and
the diffraction panel, every number from the M2 measures. Lesson: `docs/lab/lesson-L2.md`.
L3: every Monte Carlo move is made by the project's M4 sampler. Microscope: a decision bar
filled to p with the random number dropped on it, a Boltzmann curve, the twelve edges of the
flip, named mismatches. Movie mode (10,000 to 100,000 attempts/s), live curves in sweeps, and
on the 11- and 29-tile cells a histogram of visited tilings against the exact Boltzmann
weights. Lesson: `docs/lab/lesson-L3.md`.
L4: the **annealing console** (button "Annealing console (L4)" at the top, or `anneal.html`):
a plan of temperatures built from M6's schedules, a damage brush (a disc or painted strokes
heated while the rest stays cold), runs A and B side by side, energy against temperature and
against sweeps building up, healing times, the phason field, perpendicular space, diffraction
peaks against |Q⊥|² and the phase map of a chosen spot. Every move is made by M6's annealing
runner on M5's compiled sampler (periodic cells of 11 to 1,364 tiles); a saved run is a script
that the engine makes again exactly. Lesson: `docs/lab/lesson-L4.md`.
L5: **obstacles and ribbons** (button "Obstacles and ribbons (L5)" at the top, or `obstacles.html`):
tap the tiling to cut pores or pin regions (disc, ellipse, tile by tile, or one of M7's 16
layouts), run M7's sampler on it, and highlight any ribbon to see where it ends, what it crosses
and which mismatches it carries. Every ribbon number comes from M7's measure. Lesson:
`docs/lab/lesson-L5.md`.

## Start

Double-click **`Start Lab.cmd`** (Windows), or from the repository folder:

    python lab-studio/tools/serve_lab.py

It starts the Python engine on this computer only (127.0.0.1, port 8766) and opens the page.
Needs Python 3.10 or later; numpy only for the "Order measures (M2)" panel.

The annealing console (L4) and the obstacle page (L5) also need numpy and a C compiler, which they
run once, on first use.
On Windows, install both for the Python that starts the lab (no administrator needed):

    py -3 -m pip install numpy ziglang

GCC from MinGW-w64 is used instead when it is on the PATH.

Opened without the server (double-clicking `index.html`), the page replays saved runs only:
use **Load run** and pick a file such as `runs/demo-cell-199.json`.

The demonstration run starts with two flips by hand on the 199-tile cell: the first costs +2
(two mismatches appear), the second is a neighbouring flip picked because it costs nothing, so
one mismatch is seen to move on for free. Not every neighbouring flip is free: on the reference
tiling about 6 in 10 long-short neighbours across a single-arrow edge keep the energy, the rest
cost 2 more. Then, at T = 2.5 and again at T = 0.4: 300 attempts in the microscope and a movie
stretch of 12,000 attempts.

## What you can do

- Touch screen: pinch with two fingers to zoom, drag with one to pan, tap a yellow dot to flip.
- Pick a tiling: periodic cells of 11 to 1,364 tiles, or the 4,406-tile reference patch.
- Click a yellow dot to flip that hexagon by hand. Orange rings are flips the four-level rule
  forbids. Red edges are mismatches; each costs 1.
- **Next step** walks one Monte Carlo trial through its three stages: Selected, Trial flip,
  Result. **Play** runs on at the chosen speed; the temperature slider acts on the next trials.
- **Undo** takes back flips one at a time (Monte Carlo or by hand), **Redo** makes them again; **Save run**, **Load run**, **Measure this state**.
- Zoom in to see the arrows: two double arrows meet at each tile's apex, two single arrows point
  to its obtuse ends; on a red edge the two single arrows clash. **Dots** switches between
  "can it flip?" and the vertex index 1-4.
- **Perpendicular space**: every vertex at its hidden position, one pentagon window per index;
  points outside their window are ringed there and in the tiling. Hover a point to find its
  vertex. **Diffraction**: spot area = intensity; M2's four tracked peaks are ringed and listed.
  Both panels say which move their numbers belong to, and update about twice a second while
  the run goes on (needs numpy).
- **Movie** speeds show only the kept flips, each at its own attempt number; the frame rate and
  draw time are shown under the controls. **Arrows**: one per edge (default), each tile's four,
  or off. **Mismatch names and trails**: where each mismatch has walked.
- **Histogram** (11- and 29-tile cells): bars = share of sweeps in each tiling (or energy
  level), white ticks = exact Boltzmann probability; a chi-square test corrected for
  correlated sweeps. A change of T or a hand flip starts a new count.
- Keys: space or n = next step, p = play / pause, u or Ctrl+Z = undo, r or Ctrl+Y = redo,
  a = arrows, ← / → = one move in a replay, ? = the list.

## For developers

- Engine: `src/lab/session.py`, `src/lab/panels.py`, `src/lab/microscope.py`, `src/lab/histogram.py`.
  Formats and requests: `docs/lab/design.md` (L1), `docs/lab/design-L3.md` (format 3, movie, histogram).
  Annealing console: `src/lab/console.py`, run format `qlab-anneal/1`, `docs/lab/design-L4.md`.
  Obstacles and ribbons: `src/lab/obstacle_lab.py`, run format `qlab-obstacles/1`, `docs/lab/design-L5.md`.
- Acceptance checks: `node lab-studio/tools/check-lab.cjs` (L1), `check-l2.cjs` (L2) and
  `check-l3.cjs` (L3; `--only 3` runs one part, `--shots DIR` saves screenshots) and `check-l4.cjs`
  (L4, the acceptance test against `tools/l4_scripted.py`, an M6-only script) and `check-l5.cjs` (L5,
  against `tools/l5_scripted.py`, M7's scripts only), all need Playwright; stop any running `serve_lab.py` first. Engine tests: `python -m pytest tests/lab -q`. `tools/planted_l5.py` plants 19 errors one at a time and shows that `check-l5.cjs` notices each.
- `tools/record_demo.py` records the demonstration run; `tools/build_preview.py RUN OUT.html`
  makes a one-file page that replays a run anywhere. For L4: `tools/record_anneal_demo.py DIR`
  and `tools/build_preview_l4.py A.json [B.json] OUT.html`. For L5: `tools/record_obstacle_demo.py DIR`
  and `tools/build_preview_l5.py OUT.html RUN.json "title" ...`.
- `app/geometry.js` is a copy of the learning studio's camera; the learning studio is untouched.
