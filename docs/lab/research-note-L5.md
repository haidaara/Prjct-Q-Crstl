# Lab stage L5: research note (25 December 2026)

Stage L5 brings M7 into the lab: pores and pinned regions placed by hand, and a view of the
ribbons. As in L3 and L4 the research step worked from the project's own tested code and records
(M7's research note, exit test and reviews, References note 21, the plan's lab stages table).
Nothing about the physics was decided here; section 5 lists what was met and is left for the
plan maker. Marks as in M7's note: **[M7]** shown or measured there, **[own]** shown here.

## 1. Why a ribbon cannot cross a pore, in a form that can be watched

M7's note (Section 2) gives two facts that no flip can change: the two rungs where a ribbon ends,
and which ribbons it crosses. The plan asks the page to show that a ribbon "cannot cross a pore".
That is one step more: a ribbon that passes *beside* a pore must stay on the same side of it.

**[own]** Every vertex has five whole-number labels n₀ … n₄ (its position is the sum of n_a e_a).
Crossing a ribbon of family a changes n_a by one, so a ribbon is the line between the vertices
with n_a ≤ k and those with n_a ≥ k + 1: one line for each family a and number k. A flip turns
three tiles round a vertex that they enclose, and moves that vertex only. A vertex on a pore's
wall is not enclosed by tiles, so it never moves and its labels never change. Hence:

1. a wall vertex with n_a ≤ k stays on that side of line (a, k) for ever. If the whole wall lies
   on one side, the line passes beside the pore and stays on that side. If not, the line meets
   the wall, and it does so at the wall edges that join k to k + 1: these are fixed too;
2. a flip re-routes a ribbon only inside the flipped hexagon, between the same two outline edges of
   it **[M7, Section 2]**. So a piece keeps its pair of end rungs, which the labels alone would not
   tell when a line meets a wall more than twice, and a ribbon keeps its line. Hence (family, line)
   names a ribbon for the whole run, and a line cut by a pore falls into pieces whose ends tell
   them apart. The page uses this for its names: 2:0a is family 2, line 0, piece a.

On a periodic cell "side" is meant in the plane that covers the cell: a ribbon never passes any copy
of the pore. There k is counted modulo the number of lines of the family, gcd(p₁ₐ, p₂ₐ) for the
cell's two periods p₁, p₂ (521 tiles: 23 lines in all). Names need no wall: the Independent review
followed every ribbon of clean cells sweep by sweep (4,000 sweeps per case) and found no name changed. Checked: every ribbon of every M7 layout
lies on one line, the names are the same after a run as before (the engine refuses to go on when
a ribbon is lost or a new one appears, at every reading), and M7's own check that all wall
labels are in place is read in the acceptance test.

A pinned region is different in one point only: its tiles stay, so the ribbon runs through it.
The page therefore says "runs through" for pins and "ends at" for pores.

## 2. What the page counts, and where each number is computed

All numbers come from `src/measures/ribbons.py` **[M7]**, called on the sampler's present tiling
at every reading; that function asserts the balance 2 net + exit − entry = D for every ribbon
each time. The page shows M7's own totals under the names of `scripts/m7/common.measure`:
mismatches, pairs, unpaired, net sides changed, bound, and per ribbon the mismatches of side +
and −, the net side, the arrows on its two ends, D and the crossings.

Two readings of the same energy are drawn on the curve: E = 2 × pairs + unpaired. On a cell with
pins only, every ribbon is closed, so its net side is D/2 for ever and "unpaired" is the same
number at every temperature: 2 in the demo run, from E = 184 to E = 2. With a pore it moves (0 to
8 in the demo run) and the energy can be odd. That is the clearest picture of M7's main result.

## 3. Why the lab cuts a run only at recorded places

M7's sampler (`OpenSampler`) is rejection-free: it draws how long to wait until the next accepted
flip. A call that ends before that flip drops the wait and the next call draws a new one. Both
paths follow the same law, but they are not the same path. So "the same seed" gives the same run
only when the run is cut into the same calls. The console of L4 did not meet this, because M5's
sampler counts single attempts.

The engine therefore makes one call per `read_every` sweeps, counted from the start of each stage,
one for the hot start and one for a damage stage, and stores `read_every` in the file. Play,
pause, the speed and the number of pictures never cut a call (tested). With `read_every` = 0 there
is one call per stage, as in M7's production runs, and the page repeats M7's runs move by move.

A difference was found on the way by the unit test and corrected: M7's hot start lasts as many
sweeps as the cell has tiles, but on a round patch as many as are *left after the pore is cut*
(1,408, not 1,545, for M7's layout "patch_pore").

## 4. Sizes and speeds (cloud container, one core, one pore of radius 2)

| Tiling | layout with all names | one sweep with a full reading | picture for the page | picture size |
|---|---|---|---|---|
| 76 | 0.02 s | 3 ms | 1 ms | 3 KB |
| 199 | 0.05 s | 7 ms | 2 ms | 7 KB |
| 521 | 0.12 s | 9 ms | 2 ms | 17 KB |
| 1,364 | 0.14 s | 23 ms | 6 ms | 45 KB |
| patch, 562 | 0.04 s | 8 ms | 2 ms | 22 KB |
| patch, 1,545 | 0.37 s | 24 ms | 6 ms | 57 KB |

Reading the ribbons costs more than the moves (M7's sampler makes a sweep of 1,364 tiles in 2.0, 0.5
and 0.06 ms at β = 0, 2 and 4), so long runs should read every 10 sweeps or more. In headless Chromium a
1,364-tile picture takes about 90 ms from request to screen, half of it drawing.

Colour: five hues, one per family, fail the colour-blind check when all are on the map together,
so the page colours one ribbon, one family or one obstacle at a time in gold and names families by
number. The two bands of the curve (blue and orange) pass it.

## 5. Left for the plan maker

1. **The bound shown is M7's ribbon bound.** For the radius-6 pore on 1,364 tiles it says 0 while
   the true lowest energy is 1 (References note 21, Independent review of M7: the wall's corner
   fixes an end tile). The sharper bound is not in the core, so the page does not show it. It says
   "E is never below", which stays true. Moving the sharper bound into `src/measures/ribbons.py`
   would be a core change.
2. **Obstacles during a run are refused.** Cutting a pore out of a hot tiling is M9's case (growth
   round obstacles), not M7's. The file format would allow it (an obstacle event has an attempt
   number), the reader refuses it until M9 says what it should mean.
3. **Contents of the `pore` and `pin` events are fixed now** (design note, section 3), as the plan
   asks. `front` is the last kind still reserved (L6).
4. **Not shown:** mismatches against distance from the wall (M7's bins). The page could draw the
   bins of one tiling, but one run says little there; M7 needed many.
