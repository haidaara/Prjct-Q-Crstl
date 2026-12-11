# Lab stage L1: design

## Files

| File | Role |
|---|---|
| `src/lab/session.py` | the engine side: a `LabSession` holds one tiling, makes moves (by hand or Monte Carlo trial), counts mismatches, writes events, saves runs, replays and checks a saved run (`replay_run`) |
| `lab-studio/tools/serve_lab.py` | local server on 127.0.0.1 (port 8766): the page's files and the `/api/` requests |
| `lab-studio/Start Lab.cmd` | double-click start on Windows (`py -3` or `python`), opens Edge |
| `lab-studio/index.html`, `app/lab.js`, `app/lab.css`, `app/geometry.js` | the page: draws, explains, never decides |
| `lab-studio/tools/check-lab.cjs` | the L1 acceptance checks (Node + Playwright) |
| `lab-studio/tools/record_demo.py`, `build_preview.py` | the demonstration run and the one-file preview |
| `lab-studio/runs/demo-cell-199.json` | the demonstration run (3,302 events) |
| `tests/lab/test_lab_session.py` | engine tests (pytest) |

## Requests

| Request | Answer |
|---|---|
| `GET /api/sources` | the tilings offered: periodic cells of 11, 29, 76, 199, 521, 1,364 tiles (`make_approximant`, Fibonacci P, Q) and the 4,406-tile reference patch with its rim pinned |
| `POST /api/open {source, seed, temperature}` | a new session; answer = snapshot |
| `GET /api/state` | snapshot of the current state |
| `POST /api/flip {vertex, kind}` | one move by hand at a vertex (any periodic image); `kind` = `click` (default), `undo` or `redo`; answer = `{events: [event], checksum}` |
| `POST /api/trials {count, temperature, until_flips}` | up to `count` Monte Carlo trials (at most 20,000), stopping early after `until_flips` changes; answer = `{events, checksum}` |
| `GET /api/run` | the whole run (format `qlab-run/1`) |
| `GET /api/measures` | M2 `measure_all` of the current state (needs numpy; the page says so if it is missing) |

The server holds one session behind a lock. The page may have fetched trials that it has not
yet shown; before a hand flip, an undo or a measurement it shows them all first, so the
screen and the engine are never out of order.

## Snapshot (`qlab-snapshot/1`)

`tiles` (one `[b0..b4, i, j]` per serial, lowest corner), `present`, `pinned`, `periods` and
their projections `plane_periods`, `basis` (E_PAR of M1), `index_offset`, `vertices` in slot
order (the list a uniform pick draws from) as `[vertex, status, tiles meeting]`, `mismatches`
as `[low endpoint, family]`, `energy`, counters, seed, temperature, `checksum`.

## Event (`qlab-events/1`)

| Field | Meaning |
|---|---|
| `n`, `kind` | sequence number; `"click"` (by hand), `"undo"`, `"redo"` (the page takes back or makes again a flip) or `"trial"` (Monte Carlo) |
| `vertex`, `index`, `n_tiles`, `slot` | picked vertex (stored form), its index, how many tiles meet there, its slot (trials) |
| `status` | `DONE`, `NOT_THREEFOLD`, `OPEN`, `PINNED` or `FORBIDDEN` (M1 `FlipStatus`) |
| `new_vertex`, `new_index`, `cube` | when the vertex is a hexagon centre: the opposite corner, its index, and `{centre, signs, tiles}` for the cube |
| `moves` | `[serial, old lowest corner, new lowest corner]` for the three tiles of an allowed flip |
| `mismatch_before`, `mismatch_after` | reversed single pairs on the hexagon's nine edges before and its nine edges after (six outline edges in both, three inner edges each: twelve in all) |
| `dE`, `e_before`, `e_trial` | energy change and energies |
| `T`, `p_accept`, `draw` | temperature, min(1, exp(-dE/T)), the random number (`null` when dE <= 0: none is drawn) |
| `outcome` | `accepted`, `rejected` (flip undone), `flipped` (by hand), `undone`, `redone`, `refused` (pinned or forbidden), `no-hexagon` |
| `changed`, `dots` | whether the state changed; then the statuses of the seven vertices of the new hexagon |
| `why` | one sentence, written by the engine |
| `E`, `flips`, `trials` | energy and counters after the event |

Applying an event on screen: for `changed` events, set the three tiles' lowest corners, remove
the old centre, set the seven vertex statuses, remove `mismatch_before`, add
`mismatch_after`. Nothing is computed on screen except the projection to the plane.

## Run file (`qlab-run/1`)

`initial` (a snapshot), `events`, `settings` (seed, name, sampler), `provenance` (commit,
seeds, model: `json_io.provenance`), `final_checksum`, `final_energy`. `replay_run` re-makes
every move from the initial snapshot, drawing the picks and random numbers again from the seed,
and stops at the first field that differs.

## Checksum

32-bit FNV-1a of the text `b0,b1,b2,b3,b4,i,j;` per serial (`-;` for an absent tile).
Python (`session.checksum`) and the page (`Model.checksum`) compute it the same way; after
each batch the page compares its own with the engine's and shows the result ("Screen =
engine after move n").

## Drawing a periodic cell

Each tile is projected from its stored (reduced) lowest corner and moved by whole periods so
that its centre lies in the parallelogram spanned by the two projected periods; vertices and
red edges likewise by their own position and midpoint. The eight neighbouring repeats are
drawn faded. Clicking any repeat picks the same tile or vertex.
