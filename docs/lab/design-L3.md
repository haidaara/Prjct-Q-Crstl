# Lab stage L3: design (11 December 2026)

Stage L3 of the lab studio (master plan, section "The lab studio", lab stages table): "Monte
Carlo microscope and movie mode: decision panel, live curves, temperature slider. On a small
patch, a histogram of visited tilings grows toward the exact Boltzmann weights." Acceptance:
"The decision panel is reproduced by hand for 20 recorded moves. Movie mode stays smooth on the
4,406-tile sample, measured on your computer. The checks read the drawn picture, not only the
page's data, at two screen sizes." The lab leftovers the plan assigns to L3 (A9 paint checks,
A11 event format, A12 one arrow per edge, the decision-bar items of the Claude lab review) are
covered below; section 7 lists what is left on purpose.

The L1 rule holds: **Python is the only physics.** The page draws what the engine sends and
applies the changes it is given; it never decides a move, never computes an energy and never
works out which vertices can flip.

## 1. Who decides a Monte Carlo move

Since L3 every Monte Carlo move in the lab is made by the M4 sampler,
`src.sampler.metropolis.MetropolisSampler` (uniform pick over all vertices, Tang-Jaric Eq.
6.1; a random number drawn only when dE > 0; accepted when it is below exp(-dE/T)). The lab
session (`src/lab/session.py`) does not draw any random number itself. For one microscope
attempt it

1. peeks at the vertex the sampler will pick (`Stream.mark`, `below`, `rewind` on the pick
   stream, so the sampler's own stream is left exactly as it was);
2. lists the twelve edges of that flip (`src/lab/microscope.py`, section 2) and the energy
   change they give;
3. lets the sampler make the attempt (`sampler.step()`) and reads its record `sampler.last =
   (vertex, outcome, dE, number drawn, new centre)`;
4. stops with an error if the sampler picked another vertex or found another dE than the
   strip. So every microscope event is also a check of the M3 two-edge rule against the M4
   sampler.

A hand flip (click, undo, redo) is applied by the lab without a Monte Carlo test, as in L1;
the sampler is then told the new energy. Rejection-free sampling (M4's
`RejectionFreeSampler`) is not used in the lab: the microscope and the movie both run the
plain sampler, and the page says "M4 Metropolis sampler" in the header and in the saved run.

## 2. The twelve edges (microscope strip)

`microscope.hexagon_edges(state, energy, plan)` returns twelve records for a flip of a
hexagon: its **6 outline edges** (before and after), the **3 inner edges before** (they end at
the old centre) and the **3 inner edges after** (they end at the new centre). Each record has
the edge (lowest end, family), its place, its kind before and after (`ok`, `single` =
reversed single pair = mismatch, `open`, `double`, `mixed`, or absent) and the arrow codes of
the tiles on it. `check_strip` asserts the M3 two-edge rule on every record set: an inner edge
is never a mismatch, the only outline edges that change are among the two `toggled_edges` of
M3, and a toggled edge shared by two tiles changes. ΔE = mismatches after − mismatches before
on the strip; the session asserts it equals the sampler's dE (and M3's `flip_cost`).

Mismatches carry a **name** (`MismatchNames`): a flip that heals one and creates one moves
that name (a walk); otherwise names end (pair gone) or start (pair born). The page shows "walk
#12", "born #40, #41", "gone #7, #9" under the strip and draws the last 12 places of each name
as a trail.

## 3. Event format 3 (`qlab-events/3`, runs `qlab-run/3`)

Settled before any long run was recorded (lab leftover A11):

- **No stored sentence.** The "why" text is written on the page from the numbers by one
  versioned template (`qlab-why/1`, `LabL3.whyText` in `app/l3.js`); a run names the template
  it was written for (`why_template`). Runs of format 1 and 2 still carry their sentence and
  are shown with it.
- **Kinds:** `trial` (one microscope attempt), `click`, `undo`, `redo` (hand flips), `set-T`
  (temperature change: `{T, attempt}`; the attempt number from which it holds), `movie` (a
  stretch at full speed) and `keyframe` (a full snapshot). The names `pin`, `pore`, `brush`
  and `front` are **reserved** for stages L4 to L6. A reader (page or Python) **refuses** a run
  with a reserved or unknown kind, with the event number; it never skips it.
- **Trial event** fields: vertex, index, status, new vertex and index, slot, cube (for the
  lifted-flip view), moves (the three tiles' new bases), arrows of the moved tiles,
  mismatches on the hexagon before and after, dE, energy before and after the trial, attempt
  number, `p_accept`, `draw` (the random number, absent when dE ≤ 0), outcome, `mis` (name
  changes), `dots` (can-flip status of the hexagon's outline vertices after the flip, as the
  engine computes it). The twelve-edge strip (`edges`, `toggled`) is included only when the
  page watches at 50 attempts/s or slower (`detail`): about 1.7 KB of a 2.6 KB event.
- **Movie event:** `{T, from, to, rows, counts}`. One **row per accepted flip** (a rejected
  attempt changes nothing): `[attempt, slot, new centre, dE, [[tile, new base] x 3], [arrow
  codes x 3], name changes, outline dots]`, about 240 bytes. The page places each flip at its
  own attempt number on a screen clock.
- **Keyframe:** a full snapshot, written after a movie stretch once the rows since the last
  keyframe have grown as large as a snapshot (so keyframes stay at most about half of a saved
  movie: 26 KB of 4.3 MB in the demo run). Scrubbing starts from the last keyframe before the
  chosen event; landing on a keyframe compares the replayed screen with it.
- **Replay** (`replay_run`, Python): a format-3 run is made again with the M4 sampler from its
  seed and compared field by field (trial keys including the strip, the names and the dots;
  movie rows exactly; every keyframe snapshot compared whole with the state reached: tiles,
  energy, mismatches and their names, counters). Runs of formats 1 and 2 are replayed with the old
  teaching rule they were recorded with (`_replay_legacy`), so L1 and L2 runs still check.

## 4. Requests (local server, `lab-studio/tools/serve_lab.py`)

New in L3:

| Request | Body | Answer |
|---|---|---|
| `POST /api/trials` | `{count, temperature, until_flips, detail}` | trial events (as L1), strip only with `detail` |
| `POST /api/movie` | `{attempts ≤ 400,000, temperature, panels}` | `[set-T?, movie, keyframe?]`, checksum, panels if asked |
| `GET /api/histogram` | | the histogram report (section 5) |
| `POST /api/histogram` | `{action: "restart"}` | starts a new count |

## 5. Histogram of visited tilings

On the two small cells with an exact list (11 tiles, 20 tilings; 29 tiles, 13,888 tilings,
listed in the background in about 18 s) the engine counts the state once per sweep
(`src/lab/histogram.py`, `state_key` of M4, tilings equal up to a shift). With 64 states or
fewer the bars are tilings; above, energy levels. White ticks are the exact Boltzmann
probabilities at the current T (M4's `Listing.probabilities`). The test is M4's Pearson
`pooled_chi2`; because sweeps are correlated, the chi-square is divided by the largest
statistical inefficiency s = (blocking error / naive error)² over the bars with at least 5
expected counts (M4's `mean_with_error`), and the result is "trusted" only when blocking found
a plateau for every bar with at least 100 expected. A change of T or a hand flip restarts the
count (the page says why).

## 6. Page (`lab-studio/app/lab.js`, `app/l3.js`)

- **Decision panel:** the bar is filled up to p = exp(-ΔE/T) and the random number r is
  dropped on it, only when ΔE > 0; a small Boltzmann curve with ΔE marked; the twelve-edge
  strip with the toggled edges boxed; outcome by shape (✓ kept, ✗ undone) as well as colour.
- **Movie mode:** speeds 10,000 / 100,000 attempts/s and "as fast as the engine". The page asks
  for the next stretch while it shows the current one, never runs its clock past what the
  engine has sent (it then says the movie runs at the engine's pace) and shows its own frame
  rate and draw time. The tile layer is kept between frames; after flips only the boxes round
  the moved tiles are painted again, in one clipped pass (a check compares it pixel by pixel
  with a full repaint).
- **Curves** (time in sweeps): energy, temperature, acceptance, W², I/I₀ of peak 4.
- **Arrows once per edge** (A12): a matched edge one arrow on the line; a red edge the two
  opposite single arrows, each pulled toward its own tile; "each tile's four" stays as an
  option; arrows from zoom 45.
- **Window panel:** the outside count during a run uses the mean placement (stored on a fixed
  outline); the minimax excess stays the yes/no test (plan, lab leftovers).
- Keys: space or n next step, p play/pause, u / r undo / redo, a arrows, ←/→ one move in a replay, ? the list.

## 7. Left on purpose (not decided here)

- The smoothness test is "measured on your computer": the checks here run in headless
  Chromium with no graphics card. Numbers in `exit-test-L3.md`; the measure on haidar's
  computer is still to be made.
- No new physics was decided in L3 (haidar's rule this week). Questions met and noted for the
  plan maker are in `research-note-L3.md`, section 4.
- Not built in L3 (later stages, as the plan lists them): phason field, spot phase map, I/I₀
  against Q_perp (L4); pins, pores, damage brush, growth front (L4-L6, names reserved);
  vertex-star types layer, mismatch count per edge family, Ammann bars (after M7), run hash on
  exported figures.
