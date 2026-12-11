# Lab stage L1: research note (10 December 2026)

Stage L1 of the lab studio (master plan rev 211, section "The lab studio"): the lab shell in its
own folder beside the learning studio, the tiling panel driven live by the M1 core, click a
vertex to flip it and the cube follows, the event format fixed. haidar's must-have for the lab
as a whole: watch the Monte Carlo run and see which flips are accepted or rejected and why.

The research step worked from the project's notes, as asked ("efficient"): the brain map
(`brain-map/05-monte-carlo-method.md`, `12-model-choice-pilot-crosscheck.md`), the memory notes
on the four-level model, M1, M2 and the pilot, the plan's lab section, and the code of the
learning studio. Sources were re-opened only for the transport question (two web searches).

## 1. What L1 has to show, and from where

| Item on screen | Comes from | Checked against |
|---|---|---|
| Whether a vertex can flip, and why not | `TilingState.flip_plan` (M1): DONE, NOT_THREEFOLD, OPEN, PINNED, FORBIDDEN | M1 tests; forbidden = short hexagon with centre index 2 or 3 (M1 finding, re-tested in `tests/lab`) |
| The energy and the red edges | reversed single-arrow pairs with the index-derived decoration, M2 `violations.arrow_on_edge` / `tile_bit` | full recount with M2 `violation_census` AND the pilot's independent acute/obtuse rule after every move in 3,000 trials on three tilings |
| Energy change of a flip | recount on the hexagon's edges: nine before and nine after (six outline edges, the same in both, plus three inner edges that differ), twelve edges in all, the twelve edges of the cube | the recount above; de Bruijn 1981 part I Sec. 5 (only the hexagon's edges change) |
| The Metropolis decision | uniform pick among ALL vertices, accept with min(1, exp(-dE/T)), random number drawn only when dE > 0 | Tang-Jaric 1990 Sec. VI A, Eq. 6.1; Newman-Barkema Eqs. 2.16-2.17 [R in brain map 05]: the reverse move is picked with the same probability 1/N, so no correction factor is needed |
| The lifted flip (cube) | centre, three families and their signs from the flip plan | a flip moves the centre to the opposite corner of the unit 3-cube (M1 design) |

**Teaching sampler, not M4.** The lab's Monte Carlo step is the rule of the model choice pilot,
which reproduced the published beta = 1 energies. It is shown so that haidar can watch it now.
The validated sampler with its own clock, rejection-free variants and the transition table is
M4; L3 will switch the lab to it. The lab's sampler was checked once more against an exact
number: on the 11-tile cell (20 tilings up to translation: 8 at E = 2, 10 at E = 4, 2 at E = 6)
the exact mean energy at T = 1 is 2.30386 (0.209442 per tile, as in the pilot). 220,000 trials
of the lab engine gave 2.2999 (0.20908 per tile), within the test's tolerance of 0.04. That
tolerance is several times the statistical error (References, brain map 15): enough for a
teaching sampler, too loose to catch a small bias. M4 needs proper error bars.

**Trap from the pilot cross-check (brain map 12):** on a periodic cell flips can shift the
whole pattern, so any picture tied to positions drifts. In L1 this is harmless: the cell is
drawn wrapped into one fundamental parallelogram with its eight neighbouring repeats faded
around it, so a drift slides the picture without breaking it. Measures that depend on position
(L2 onward) must remove the drift, as M2 does.

## 2. Transport: how the browser reaches the Python engine

The plan recommended a local server started by `Start Studio.cmd`, to be confirmed here.

| Option | For | Against |
|---|---|---|
| Local Python server (standard library `http.server`) + the page in Edge | one engine (the same code as the research runs); no install beyond Python, as for the learning studio's `serve.py`; nothing leaves the machine (127.0.0.1) | needs Python running while watching live |
| Pyodide (Python compiled to WebAssembly, in the page) | no server | a large download or a bundled distribution (Pyodide docs, "Downloading and deploying"); numpy and the core would run in a second interpreter, which weakens "one engine"; offline use needs the files deployed locally |
| Desktop GUI (tkinter, Qt) | no browser | the studio's working parts (camera, picking, cube, panels) are web components and would be lost |

**Decision: local Python server.** Requests and answers are plain JSON over HTTP (`fetch`).
L1 needs no push channel: the page asks for a batch of trials and plays them at the chosen
speed. Movie mode (L3) can add server-sent events, which `http.server` can serve without any
package (`text/event-stream`, MDN "Using server-sent events"); not needed yet.

Consequence: anything that must be viewable without Python is a saved run. The page replays
a run file with no engine, and `tools/build_preview.py` makes a one-file page with a run
inside it.

## 3. Event format

"A move is one vertex plus its numbers" (plan, design point 4). The L1 event carries the picked
vertex, the verdict, the three tile moves (serial, old and new lowest corner), the mismatches on
the hexagon before and after, dE, p, r, the outcome, one sentence, and the statuses of the seven
vertices that can change. That is about 500 bytes for a flip and 200 for a pick that is not a
hexagon, against about 1 KB per move of outlines in the learning studio's replays. Details in
`design.md`.

## 4. Learning studio parts reused

| Part | Use in L1 |
|---|---|
| `app/geometry.js` (camera: project, world, fit, zoom about the cursor) | copied unchanged into `lab-studio/app/` |
| Polygon picking rule of the atlas (convex test with the perimeter included, ties to the lower ID) | same rule in `lab.js`, extended to the repeats of a periodic cell |
| Cube camera and drawing of `app/cube.js` | re-written for live moves: the faces are made from the centre and the signs the engine sends, not reconstructed from recorded outlines |
| Selected / Trial flip / Result stages of `app/mc-replay.js` | the decision panel's three stages |
| Panel criteria (capability, behaviour, verification) | the acceptance checks in `tools/check-lab.cjs` |
| `serve.py` and `Start Studio.cmd` | pattern for `serve_lab.py` and `Start Lab.cmd` (port 8766, Edge on Windows) |

The learning studio itself is untouched.

## Sources
- Master plan rev 211, lab studio section (https://claude.ai/artifact/YWj4uvUKSVDy4EUo3X1L5t).
- Brain map 05 (Newman-Barkema Sec. 2.3, 3.1; Tang-Jaric Sec. VI A), 12 (drift on periodic cells).
- Pyodide, "Downloading and deploying Pyodide": https://pyodide.readthedocs.io/en/latest/usage/downloading-and-deploying.html
- MDN, "Using server-sent events": https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events/Using_server-sent_events
