# Qcrystal Lab Studio (live lab)

The live lab of the master plan, stage L1: the tiling drawn live from the M1 core, flips by
click, and a Monte Carlo microscope that shows every pick, the energy change, the acceptance
probability, the random number and the outcome, with one sentence saying why.

## Start

Double-click **`Start Lab.cmd`** (Windows), or from the repository folder:

    python lab-studio/tools/serve_lab.py

It starts the Python engine on this computer only (127.0.0.1, port 8766) and opens the page.
Needs Python 3.10 or later; numpy only for the "Order measures (M2)" panel.

Opened without the server (double-clicking `index.html`), the page replays saved runs only:
use **Load run** and pick a file such as `runs/demo-cell-199.json`.

The demonstration run starts with two flips by hand on the 199-tile cell: the first costs +2
(two mismatches appear), the second is a neighbouring flip picked because it costs nothing, so
one mismatch is seen to move on for free. Not every neighbouring flip is free: on the reference
tiling about 6 in 10 long-short neighbours across a single-arrow edge keep the energy, the rest
cost 2 more. Then come 3,300 Monte Carlo trials at T = 1.0 and T = 0.4.

## What you can do

- Pick a tiling: periodic cells of 11 to 1,364 tiles, or the 4,406-tile reference patch.
- Click a yellow dot to flip that hexagon by hand. Orange rings are flips the four-level rule
  forbids. Red edges are mismatches; each costs 1.
- **Next step** walks one Monte Carlo trial through its three stages: Selected, Trial flip,
  Result. **Play** runs on at the chosen speed; the temperature slider acts on the next trials.
- **Undo** takes back flips one at a time (Monte Carlo or by hand), **Redo** makes them again; **Save run**, **Load run**, **Measure this state**.
- Keys: space or n = next step, p = play / pause, u or Ctrl+Z = undo, r or Ctrl+Y = redo.

## For developers

- Engine: `src/lab/session.py`. Formats and requests: `docs/lab/design.md`.
- Acceptance checks: `node lab-studio/tools/check-lab.cjs` (needs Playwright). Engine tests:
  `python -m pytest tests/lab -q`.
- `tools/record_demo.py` records the demonstration run; `tools/build_preview.py RUN OUT.html`
  makes a one-file page that replays a run anywhere.
- `app/geometry.js` is a copy of the learning studio's camera; the learning studio is untouched.
