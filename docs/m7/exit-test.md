# M7 exit test: protocol and record

Milestone M7 of the master plan (rev 277): healing with obstacles, pores and pinned regions,
in the four-level model of Tang and Jarić. Sections 1 and 2 are the protocol. They,
`scripts/m7/parts.py`, `scripts/m7/common.py`, `scripts/m7/production.py` and
`scripts/m7/exit_test.py` were committed before the first production run. Section 3 on is
the record, written afterwards. Anything changed after a result was seen is listed in
Section 4 as an amendment, with the result that prompted it.

The plan's exit test for M7: *the clean control reproduces M6; the conserved quantities hold
exactly in every run and agree with the listing of small rings; a result table with at
least 10 seeds and at least 3 obstacle layouts, with error bars.*

Words. A *pore* is a set of tiles removed; its wall is made of open edges, which cost
nothing (M3). A *pinned region* is the same set of tiles kept and never flipped. A *patch*
is a round piece of a cell with an open rim. A *sweep* is N attempts, N the number of
vertices of the layout. *Zero temperature* is the Metropolis rule at beta = infinity. A
*hot start* is the layout after max(200, tiles) sweeps at infinite temperature, the obstacle
present. The *ribbon bound* is the lower bound on the energy of research note Section 3.
*E_ref* of a layout is the lowest zero-temperature energy that any production run of parts
2.4, 2.6 and 2.7 reached; it is at or above the true lowest energy and equals it where it
equals the ribbon bound.

## 1. What was done before the protocol (pilot; not results)

All pilot runs have seeds that begin with `m7/pilot/` (or other names that no production
run uses); none of their numbers is a result.

1. **Ribbon measure and sampler** were checked against M3 and M6 (now unit tests).
2. **Cooling and holding with single pores and pins** on 1,364 tiles, a few tens of runs:
   seen that a clean cell always ends at energy 2, that pins keep the lowest energy at 2 and
   leave some runs in traps, that pores reach energies below 2 (also odd ones) but leave many
   cooled runs above, and that holding at beta 3.5 with a pore does not reach the lowest
   energy within 8 N sweeps. This fixed the two schedules of part 2.4 and the ladder of 2.7.
3. **Mismatches per edge in equilibrium** at beta 2, 3, 4 near a pore and a pinned region:
   about half the bulk density next to pinned tiles at beta 2 and 3. Criterion 4.2 comes
   from this and says so.
4. **Local damage near a pore, then annealing**: runs often end below their starting energy
   with the net side of one to three ribbons changed. Reported in part 2.6, no criterion.
5. **Small rings** (`scripts/m7/rings.py`) and **the exact 29-tile cell with obstacles**
   (`scripts/m7/exact_small.py`) are complete listings, not sampling. Their logs were made
   before production and are read by the exit test (criteria 2.4, 2.5).
6. **Dry run** (`production.py --dry`, `exit_test.py --dry`): the whole chain on a tenth of
   the runs with seeds `m7/pilot/dry/...`, to find mistakes in the scripts. Its log is kept
   as `docs/m7/logs/exit_test_dry.log`. One criterion was changed because of it, before any
   production run: the first form of 4.2 asked that, in the clean cell, the zone where the
   wall would stand has the bulk density of mismatches per shared edge. It read
   0.967(0.008) at beta 2. The cause is the normaliser, not physics: mismatches live only on
   edges joining index 2 and 3, and a small zone of a nearly ideal tiling has its own share
   of such edges. The criterion is now like for like: the zone with the obstacle against the
   same zone of the clean cell.

## 2. Protocol

### 2.1 Sampler, layouts, checks in every run

* Sampler: `OpenSampler` (`src/sampler/fast/open.py`, kernel `kernel_open.c`): uniform pick
  over all vertices and Metropolis acceptance (Tang and Jarić Eq. 6.1), carried out in
  rejection-free form with a geometric clock, so time is the count of attempts as in M4 to
  M6. A flip is refused when the vertex does not have three tiles closing round it (so at
  every wall and rim vertex), when a tile is pinned, or when the new index would leave 1 to
  4. Its attempt-by-attempt form repeats M6's sampler draw for draw on a clean cell (unit
  test).
* Layouts: the 16 of `scripts/m7/common.py` (`LAYOUTS`), each cut from the ideal tiling of
  its cell: on 1,364 tiles a clean cell, round pores and round pinned regions of radius 3, 6
  and 10 edge lengths (35, 142 and 389 tiles), four pores and four pinned regions of radius
  3, and an elliptical pore; on 521 tiles a clean cell, a pore and a pinned region of radius
  3.7; a round patch of 1,545 tiles with an open rim, alone, with a pore and with a pinned
  region of radius 6. Thirteen obstacle layouts and three controls. Every layout is checked
  when built (`check_layout`).
* Every run ends with six checks, stored with the run: (1) the energy recounted from
  nothing, with the class lists of the sampler recomputed; (2) the mismatches counted ribbon
  by ribbon by `src/measures/ribbons.py` (which shares no code with the sampler or with M3)
  equal to the energy; (3) the end rungs, crossings and lean sums of all ribbons equal to
  those of the start; (4) net side = half the lean sum on every closed ribbon; (5) every
  wall vertex still at its label; (6) the number of tiles as at the start. Building the ribbon table asserts the balance 2 net + exit - entry = D for
  every ribbon.
* Seeds are the text `m7/<part>/<condition>/<number>`. Statistics: shares with Wilson 95%
  intervals; means with the standard error over independent runs; times as Kaplan-Meier
  medians with a bootstrap 95% interval, unfinished runs kept at their cap. "Agree" means
  within three standard errors, or p > 0.0027 in a two-sided rank test.

### 2.2 Part 1: the clean control against M6 (production part p1)

M6's own run function with M6's own seeds: zero-temperature quench on 521 and 1,364 tiles
(400 runs each), holding at beta 3.5 on both (200 each), cooling beta 0 to 4 over N sweeps
on 1,364 tiles (400). The same five conditions with the M7 sampler on the layouts
`clean_521` and `clean`, with M7 seeds.

* **1.1** M6's code gives M6's recorded counts again (three lines: stuck runs on 521 and
  1,364 tiles, healed runs after cooling).
* **1.2** The stuck share after a quench agrees between the two samplers (two lines).
* **1.3** The times to energy 2 when holding have the same distribution (two lines).
* **1.4** The healed share after cooling agrees.

### 2.3 Part 2: what flips cannot change (all runs of the M7 sampler)

* **2.1** Each of the six checks holds in every run (six lines).
* **2.2** In every run with pinned regions on a periodic cell all ribbons are closed and no
  net side has changed.
* **2.3** No run ends below the ribbon bound of its layout, and the bound computed from the
  final state is the bound of the start.
* **2.4** Small rings (two lines): in the five rings cut from cells every tiling has height
  0, all are joined by flips, the ribbon data are the same in all; ring K has two heights
  that flips do not join.
* **2.5** The 29-tile cell, clean and with three obstacles, every state listed: ribbon data
  the same in every state, lowest energy not below the bound.

### 2.4 Part 3: the table (p2)

Every layout, two cooling schedules from a hot start, 100 runs each: *fast* (beta 0 to 4 in
17 steps over N sweeps in all, M6's schedule) and *slow* (beta 0 to 8 in 33 steps over 4 N
sweeps), each followed by 2 N sweeps at zero temperature. Reported per layout and schedule:
final energy, share of runs at E_ref, mismatches left near the wall (within two edge lengths
of a wall edge), near the rim and in the bulk, pairs of opposite side on one ribbon,
unpaired mismatches, open ribbons whose net side differs from the start, window excess and
W2 (M2), mean local order.

* **3.1** The table is complete: at least three obstacle layouts, at least 10 seeds each.
* **3.2** The clean row agrees with part 1's cooling runs (other seeds).
* **3.3** With pinned regions on a cell the lowest energy stays 2 (the ribbon bound).
* **3.4** With a pore on a cell the lowest energy seen is below 2 in each of the six pore
  layouts (pilot: 0 or 1).
* **3.5** In no layout does the slow schedule end higher than the fast one by more than
  three standard errors.

### 2.5 Part 4: equilibrium near walls (p3)

Seven layouts, beta 2, 3 and 4, 16 runs from a hot start (cooled to the temperature in steps
of 0.25, 100 sweeps each) and 16 from the ideal tiling; 2,000 sweeps of settling, then 200
readings 20 sweeps apart. Read: mean energy, mismatches per shared edge near the wall, near
the rim, in the bulk and in bins of one edge length from the wall. The normaliser is the
number of shared edges of the start state in the zone.

* **4.1** Hot and ideal starts give the same mean energy at beta 2 and at beta 3 in every
  layout (14 lines). Beta 4 is reported without a criterion: the slow modes of M4 to M6 (663
  sweeps on 76 tiles at beta 4, longer on larger cells and with an obstacle) are longer than
  these runs, and whether the energy shows them is one of the things M7 reports.
* **4.2** Next to a pinned region of radius 6 there are fewer mismatches per edge than in
  the same zone of the clean cell, at beta 2 and at beta 3 (two lines; informed by the
  pilot). The same ratio for the pore is reported without a criterion.

### 2.6 Part 5: damage round the obstacle, then annealing (p4)

Thirteen layouts, 100 runs each, from the ideal tiling with the obstacle present. Damage:
the vertices within 4 edge lengths of the wall are held at infinite temperature for 200
sweeps while the rest is at zero temperature. Annealing: 500 sweeps at beta 3.5, 18 steps of
30 sweeps up to beta 8, 2,000 sweeps at zero temperature. In the clean cell the damaged disc
is where the pore of radius 6 would stand. Reported: energy after the damage, final energy,
share back at or below the starting energy, share at E_ref, runs ending below the start and
how many of them changed the net side of an open ribbon, mismatches left by zone.

* **5.1** In the clean control at least 95 of 100 runs return to energy 2.

### 2.7 Part 6: holding at one temperature (p5)

Seven layouts on 1,364 tiles, 100 runs from a hot start, held at beta 3.5 for 8 N sweeps.
The attempt at which each lower energy is first reached is recorded. Reported: median time
to energy 4, to 2 and to E_ref.

* **6.1** In the clean control the time to energy 2 has the same distribution as in part 1.

### 2.8 Order of work

`python scripts/m7/production.py` (resumable; finished runs are never run again), then
`python scripts/m7/exit_test.py`. The exit test must not be started while production runs.
The exit test passes when every line marked [criterion] passes. A failed line stays failed;
a criterion is not changed after its result is seen, except by an amendment in Section 4.

## 3. Record (11 December 2026)

Production: 9,072 runs (1,600 with M6's sampler, 7,472 with M7's) in 104 conditions, 5.8
core-hours, from protocol commit 3921a46. Log: `docs/m7/logs/exit_test.log`; numbers:
`docs/m7/logs/results.json`; figures: `docs/m7/figures/`.

**Exit test: 42 of 42 criterion lines pass as committed. No amendment.**

### 3.1 The clean control reproduces M6 (part 1)

* M6's code gives M6's counts again, run for run: 164 and 216 stuck quenches of 400 on 521
  and 1,364 tiles, 389 of 400 healed after cooling.
* M7's sampler on the clean layouts, other seeds: stuck 154/400 and 208/400 (z = -0.7 and
  -0.6); healed after cooling 388/400 (z = -0.2).
* Holding at beta 3.5, median sweeps to energy 2: 521 tiles 117 [102, 126] against M6's 125
  [110, 139], rank test p = 0.062; 1,364 tiles 409 [358, 450] against 346 [316, 390],
  p = 0.044. Both lines pass at the committed level, both are close to it, and the medians
  differ in opposite directions. See 3.8 for the check made afterwards.

### 3.2 What flips cannot change (part 2)

* All six checks hold in all 7,472 runs of the M7 sampler; the ribbon balance held for
  every ribbon of every final state.
* 1,796 runs with pinned regions on a cell: every ribbon closed, no net side changed.
* No run ended below the ribbon bound.
* Listings: rings A to E one height and one flip group each; ring K two heights, two flip
  groups; the 29-tile cell with obstacles as in the research note.

### 3.3 The table (part 3): cooling from a hot start, 100 runs per cell

E_ref is the lowest energy seen; "at E_ref" counts runs of 100. Energies are means with
standard errors. Fast: beta 0 to 4 over N sweeps. Slow: beta 0 to 8 over 4 N sweeps.

| Layout | Tiles in obstacle | Bound | E_ref | Fast: energy | Fast: at E_ref | Slow: energy | Slow: at E_ref |
|---|---|---|---|---|---|---|---|
| clean cell, 1,364 tiles | 0 | 2 | 2 | 2.04(3) | 98 | 2.06(4) | 98 |
| pore, radius 3 | 35 | 0 | 0 | 2.99(21) | 5 | 1.60(14) | 23 |
| pore, radius 6 | 142 | 0 | 1 | 2.21(16) | 40 | 1.72(10) | 52 |
| pore, radius 10 | 389 | 0 | 0 | 0.63(11) | 64 | 0.21(6) | 88 |
| pinned, radius 3 | 35 | 2 | 2 | 3.48(25) | 58 | 2.38(8) | 82 |
| pinned, radius 6 | 142 | 2 | 2 | 2.64(18) | 85 | 2.06(3) | 97 |
| pinned, radius 10 | 389 | 2 | 2 | 2.24(8) | 91 | 2.02(2) | 99 |
| four pores, radius 3 | 136 | 0 | 0 | 0.46(11) | 73 | 0.15(4) | 86 |
| four pinned, radius 3 | 136 | 2 | 2 | 2.16(5) | 92 | 2.22(6) | 89 |
| elliptical pore | 138 | 0 | 0 | 2.09(23) | 40 | 0.83(13) | 68 |
| clean cell, 521 tiles | 0 | 2 | 2 | 2.12(6) | 96 | 2.04(3) | 98 |
| pore, 521 tiles | 58 | 0 | 0 | 1.31(9) | 11 | 1.03(7) | 20 |
| pinned, 521 tiles | 58 | 2 | 2 | 2.50(10) | 77 | 2.12(6) | 95 |
| open patch, 1,545 tiles | 0 | 0 | 0 | 0.76(12) | 52 | 0.19(4) | 81 |
| open patch with pore | 137 | 0 | 0 | 0.55(9) | 67 | 0.06(2) | 94 |
| open patch with pinned region | 137 | 0 | 0 | 0.10(3) | 91 | 0.06(2) | 94 |

What the table shows:

1. **A pinned region never lowers the energy below 2 and slows healing; the smaller the
   region, the more.** After the fast schedule 58, 85, 91 of 100 runs are healed with
   radius 3, 6, 10, against 98 without obstacle. The slow schedule repairs most of it (82,
   97, 99).
2. **A pore lowers the lowest energy** (to 0, or to 1 for radius 6) because the forced
   mismatches of the cell can leave through the wall, as the balance law says. In every run
   that ended below its starting energy an open ribbon had changed its net side.
3. **But a pore does not make the lowest energy easy to reach.** With the small pore only 5
   (fast) and 23 (slow) of 100 runs reach it; most stop at 1 or 2. A large pore (88 of 100)
   or four small ones (86) do much better: more wall means more ribbons cut open.
4. **Radius 6 never reached energy 0** in 300 zero-temperature endings and 100 holding runs, although
   the ribbon bound is 0. Whether 1 is its true lowest energy is open (Section 3.9).
5. The slower schedule ended lower than or level with the faster in every layout (largest
   difference the other way: +0.7 standard errors, four pinned regions).
6. An open patch behaves like a cell with a very large pore: lowest energy 0, reached by
   81 to 94 of 100 runs on the slow schedule.

Other columns (log): the window excess and W2 of the final states change little (W2 0.827 to
0.836). The local order map does not tell the layouts apart (0.6123 to 0.6151): at one or
two mismatches per thousand tiles the Bragg peaks do not see the difference. It is kept for
M8 and M9, where disorder is larger.

### 3.4 Equilibrium near walls (part 4)

* Hot and ideal starts agree at beta 2 and 3 in all seven layouts (largest z: +2.97, patch
  with pore at beta 2; 14 lines, one this large is not surprising but is noted).
* **Next to pinned tiles there are half as many mismatches** as in the same zone without
  them: 0.530(6) at beta 2, 0.501(14) at beta 3, 0.40(3) at beta 4. The effect fades over
  about five edge lengths (figure `mismatches_by_distance.png`).
* **Next to a pore wall the density is close to that of the bulk**: 0.892(7) at beta 2,
  1.05(3) at beta 3, 1.10(6) at beta 4, like for like. No depletion like that of the pinned
  region, and at most a weak gathering at low temperature.
* At the open rim of the patch the raw ratio to the bulk rises on cooling: 0.927(3),
  1.09(1), 1.31(2) at beta 2, 3, 4. This ratio is not like for like (no clean partner for a
  rim), so its size is uncertain; its trend with temperature is not.
* Beta 4 (no criterion): hot and ideal starts agree within errors in every layout (largest
  z: -1.4); the small pore has one hot-start run far from the rest (4.56(67) against
  3.76(17)). No sign in the energy of a slow mode on the scale of these runs.

### 3.5 Damage round the obstacle, then annealing (part 5)

* Clean control: 97 of 100 runs back at energy 2.
* Pinned regions: 90, 98, 84 of 100 back at 2 (radius 3, 6, 10); four pinned regions 82.
* Pores: 90 to 95 of 100 back at or below the starting energy 2, and 48, 52, 79 runs
  (radius 3, 6, 10) end **below** it. All of those have a net side changed on an open
  ribbon. This must be so: the start has two unpaired mismatches and no pairs, so fewer
  mismatches needs a smaller net side, which only a wall arrow turning over can give.
* Damage next to a pore therefore often leaves the tiling with fewer mismatches than the
  ideal start had. "Healed" has to be defined against E_ref, not against the start.

### 3.6 Holding at beta 3.5 (part 6), 1,364 tiles, median sweeps

| Layout | to energy 4 | to energy 2 | to E_ref below 2 |
|---|---|---|---|
| clean | 273 [242, 304] | 393 [324, 492] | |
| pore, radius 3 | 652 [425, 1067] | 1,269 [852, 2152] | energy 0: 48 of 100 reached in 8 N sweeps |
| pore, radius 6 | 1,089 [636, 1357] | 1,744 [1294, 2252] | energy 1: 2,373 [2034, 2773] |
| pore, radius 10 | 260 [230, 311] | 457 [340, 645] | energy 0: 1,560 [1182, 1892] |
| pinned, radius 3 | 1,180 [840, 2327] | 3,383 [2886, 3888], 94 of 100 | |
| pinned, radius 6 | 908 [761, 1102] | 1,163 [915, 1368] | |
| pinned, radius 10 | 210 [171, 267] | 350 [291, 485] | |

Small and medium obstacles slow the descent to two mismatches by a factor of 3 to 9; the
largest ones do not. A sweep is N attempts with N the number of vertices of the layout, so
the large layouts also have fewer free tiles.

### 3.7 What was not found

* No run, no listing and no small ring showed a four-level tiling that flips cannot reach.
* No effect of the obstacle on the half-turn slow mode could be seen in the energy on 1,364
  tiles; the exact 29-tile cell shows that it exists in principle (energy autocorrelation
  time 4.1 against 1.3 sweeps with a three-tile pore at beta 4).

### 3.8 One check made after the fact (not part of the protocol)

Because criterion 1.3 passed close to its level on both sizes, the comparison of holding
times was repeated with 1,000 new runs per sampler and size (`scripts/m7/after_the_fact.py`,
seeds `m7/after/...`, log `docs/m7/logs/after_the_fact.log`):

| Tiles | M6's sampler, median | M7's sampler, median | Means | Rank test |
|---|---|---|---|---|
| 521 | 114 [109, 119] | 114 [109, 119] | 180.4(5.5), 177.3(5.4) | p = 0.52 |
| 1,364 | 379 [361, 391] | 376 [361, 395] | 438.2(7.6), 438.5(7.4) | p = 0.79 |

The two samplers agree. The two low p values were chance. A by-product: M6's published
median of 346 [316, 390] sweeps on 1,364 tiles (200 runs) sits in the low part of its own
interval; 1,000 runs give 379 [361, 391].

### 3.9 Open points for the reviewers

1. **Lowest energy with the radius-6 pore.** Bound 0, lowest seen 1 in 400 runs, while the
   radius-3 and radius-10 pores reach 0. Either 1 is the true minimum (then the ribbon bound
   is not sharp and something beyond it is conserved or blocked) or 0 is merely hard to
   reach. A listing is out of reach at 1,222 tiles; a pore of the same kind in a small cell
   could decide it.
2. **Wall labels, criterion 2.1 line 5.** A wall vertex can never flip, so this check can
   only fail through a fault of the code. It is a guard, not evidence about physics.
3. **Normaliser of densities.** Mismatches per *shared edge of the start state*; only the
   like-for-like ratios (pinned or pore zone against the same zone of the clean cell) are
   used for claims. The rim of the patch has no such partner.
4. **Sources not read on the page**: Socolar, Lubensky and Steinhardt 1986, Jeong and
   Steinhardt 1993 and the supplement of Wang et al. as text extracts; two background items
   only through a web reader (research note Section 1).
5. **Scope.** One model (four levels), one damage protocol, obstacles cut from the ideal
   tiling, sizes 521 and 1,364 tiles and one patch. Nothing here is a statement about growth.

## 4. Amendments

None to a protocol or criterion after the commit. The one change to a criterion (4.2, like for like) was made after the dry run on pilot
seeds and before the protocol commit; it is described in Section 1, item 6.

22 December 2026 (acceptance gates, door fix 11): the position of the minimax window is now
unique (the mean of the best positions). The window excess of the final states, stored with
all its digits in `logs/results.json`, may differ in the last digits (up to about 1e-12) when
the runs are made again. No printed number changes.

23 December 2026 (acceptance gates). No criterion and no verdict of this record changes
(42 of 42 as committed; the 16 criteria of part 4 give the same verdicts on runs 24 times
longer). The beta-4 numbers of Section 3.4, which carry no criterion, are superseded (item
2). Four things are corrected or added; the original text above stays as it was.

1. **The exact table of the pinned 29-tile cell was wrong** (`logs/exact_small.log`, read by
   criteria 2.4 and 2.5; found by the Independent review, F1, and fixed as door fix 13). The
   listing named a state by its shift class, and with pinned tiles two tilings that are
   shifted copies of each other are different states. Correct table, in
   `logs/exact_small_absolute_names.log`: 6,624 states (not 5,844); 32 lowest states in three
   groups 16 + 8 + 8 (not 24 in 16 + 8); slowest mode 196, 1,363 and 9,987 sweeps at beta 2,
   3, 4 (not 49, 420, 3,189); correlation time of the energy 3.4, 11.0, 66.5 sweeps (not
   1.6, 1.5, 1.5); mean energy 2.33248, 2.04680, 2.00637 (not 2.35058, 2.04962, 2.00676).
   The clean cell and both pore cells are unchanged, and criteria 2.4 and 2.5 pass on the
   new log. The samplers were never affected. So the pinned cell is as slow as the cell with
   the 3-tile pore (10,286 sweeps at beta 4), not three times faster.
2. **The position of the tiling relative to an obstacle is the slowest coordinate, and part 4
   did not watch it** (gates G21 and F2). With x the mean perpendicular coordinate of the
   tiling in the frame the obstacle fixes, its correlation time on the layouts of part 4 is
   82 to 897 sweeps at beta 2, 167 to 3,057 at beta 3 and 461 to 6,559 at beta 4 (longest:
   the small pore; column "Time of x" of `gates/records/REQUOTE_M7.md`). Part 4 read 4,000
   sweeps after a burn-in of 2,000: the burn-in was 0.3 to 24 of these times and the window
   0.6 to 49. Whether such a burn-in forgets the start has an exact answer on the
   29-tile cells with the pin and with the pore (gate G24c, `gates/records/G24c_burn_in.txt`):
   the mean of a group of 32 runs, half hot and half ideal starts, is biased by less than a
   tenth of its error once the burn-in is 5 slowest times (2 for runs of 10 times or longer);
   below that the ideal starts are remembered. Part 4 meets this at beta 2 on every layout
   but the small pore (2.2), at beta 3 on four of six obstacle layouts (not the small pore,
   0.7, nor the radius-6 pore, 3.6), and at beta 4 on none (0.3 to 4.3). On the 29-tile cells
   part 4's own setting gives at beta 4 a bias of 1.0 to 1.4 group errors in the wall count
   and 0.1 to 0.4 in the energy; at beta 3 at most 0.12 (0.23 in x itself); at beta 2 none. On 1,364 tiles the
   hot starts do not spread x either (item 3, last point), so there the bias is if anything
   larger. **So the beta-4 numbers of Section 3.4 (which carry no criterion) are superseded
   by the long-run values of item 3; those of beta 2 and 3 stand.** The long runs drop
   24,000 sweeps: 3.7 times of x for the small pore at beta 4, 7.9 for it at beta 3, 9 or
   more elsewhere; the
   small pore at beta 4 stays provisional (its time of x, 6,559 sweeps, is a lower limit
   from chains without a plateau).
   Energy and wall density are associated with x on every layout with an obstacle
   or a fixed edge; that is ordinary equilibrium behaviour and no bias. The sentence of
   Section 3.4, "no sign in the energy of a slow mode on the scale of these runs", is true
   of the energy and misses x. Runs of 96,000 sweeps on the same layouts, half hot and half
   ideal starts (32 chains per row, `gates/records/REQUOTE_M7.md`) agree with part 4: 42 of 42 comparison lines, 8 of 102
   numbers apart by more than two errors (about 5 are expected by chance; three of the eight
   hold the clean cell at beta 4, see item 3), none by three. The long-run values are
   quoted in item 3. On the clean cell x
   diffuses freely and does not relax within any of these runs (see item 3, last point).
   From M8 on x is a monitor of every run with an obstacle.
3. **Section 3.4 with the long runs.**
   - Next to pinned tiles, like for like: 0.524(1), 0.476(2), 0.455(6) at beta 2, 3, 4
     (Section 3.4: 0.530(6), 0.501(14), 0.40(3)).
   - That ratio counts all edges of the zone, and 257 of its 516 edges lie between two
     pinned tiles and cannot carry a mismatch (Independent review, F2). On the edges that
     can change the ratio is **0.772(2), 0.704(6), 0.673(9)**; on the 54 edges of the wall
     itself 0.608(6), 0.583(10), 0.570(15); on the 205 near edges 0.816(3), 0.737(6),
     0.702(9). So "half as many mismatches next to pinned tiles" is to be read as: a quarter
     to a third fewer on the edges that are free to change, and about 40% fewer on the wall.
     Criterion 4.2 passes either way.
   - Next to the wall of the radius-6 pore, like for like: 0.895(2), 1.000(4), 1.179(12)
     (Section 3.4: 0.892(7), 1.05(3), 1.10(6)). "At most a weak gathering at low
     temperature" becomes: no excess at beta 3, and 18% more mismatches at the wall at beta 4.
     Raw ratios to the bulk at beta 4: small pore 1.80(8), radius 6 1.175(12), radius 10
     1.290(6).
   - Open rim of the patch, raw ratio to the bulk: 0.922(1), 1.084(2), 1.310(5) (Section 3.4:
     0.927(3), 1.09(1), 1.31(2)); with the pore in the patch 0.930(1), 1.074(2), 1.235(4).
   - Wall density of the small pore at beta 4: 0.00236(12) (part 4: 0.0045(15), the run
     named in Section 3.4 as far from the rest).
   - The clean partner. Like for like divides by the same zone of the clean cell. By the
     shift symmetry of the cell that clean ratio is one number at every temperature, and it
     is measured at beta 2 and 3: 0.9975(14) and 0.9959(45), pooled 0.9973(14). At beta 4
     the clean runs give 1.03(4) in part 4 and 0.960(9) in 80 long chains, because there the
     tiling does not move (x spreads by 0.2 within a chain and by less than 1 between chains,
     hot starts included, where the average needs about 2): such a run measures the zone at
     one position of the tiling, not the equilibrium average. The beta-4 values above
     therefore use the pooled clean value. Tested beforehand-stated: 96
     clean chains at beta 4, each with its zone at a random place of the cell, give 1.006(8)
     (`gates/records/M7_clean_ratio.txt`).
4. **Means over few events.** Many "mismatches left" and like means of parts 3, 5 and 6 rest
   on fewer than 20 events, some on none (printed 0 with error 0). For those the printed
   standard error is not an interval; exact intervals and upper limits are in table 3 of
   `gates/records/G25_systematics.md`. Example: damage round the radius-6 pin, 0.08(6) from 4
   events: the exact 68.27% interval is 0.042 to 0.143.

25 December 2026 (References thread, cross-check note 21). No criterion and no verdict
changes. The original text above stays as it was.

1. **Item 3.9.1 is closed: the radius-6 pore's lowest energy is 1.** One family-2 ribbon
   (116 tiles, D = -2) ends at a rung where the wall leaves an angle of 36 degrees; only the
   family-0 thin tile fits there, its lean is +1 and frozen, so the ribbon keeps |net| >= 1.
   The ribbon bound of research note Sec. 3 is not sharp where the wall fixes the end tile;
   with the wall angles taken into account it equals the lowest energy seen on all ten layouts
   tested (References script `m7_sharper_bound.py`; Independent review script `wall_angles.py`;
   both in the project files, not in this repository). A pore's lowest energy depends on the
   exact shape of its wall, not on its size.
2. **At a wall a flip at an open rung makes or removes one mismatch at cost 1.** On the
   radius-10 pore at equilibrium the unpaired mismatches are 3.35, 1.49, 0.72 at beta 3, 4, 5
   against paired 7.86, 1.12, 0.18 (References log `m7_wall_singles.log`). Slow reaching of the
   lowest energy after fast cooling needs no trap.
3. **Item 3.9.4:** the three sources read in extract were read in full by the References
   thread (brain map notes 03 and 13) and support what M7 takes from them.
4. **"Small pins slow most" holds also per free vertex:** about 3,470, 1,300, 490 sweeps for
   radius 3, 6, 10 against 393 clean, at beta 3.5. No explanation is offered.

## 5. Every line that differs from its first form (25 December 2026)

Asked for by the audit of past checks of 25 December 2026; found by comparing Sections 1 and 2 and `scripts/m7` with the protocol commit 3921a46.
**Looser** means that a result could pass now that would have failed before.

| Line | First form | Present form | Looser? | Why, and what had been seen |
|---|---|---|---|---|
| 4.2 | the first line of the criterion: in the clean cell the zone has the bulk density | not asked; the zone with the pin is compared with the same zone of the clean cell | **yes**, the first form had failed | Changed after the dry run, before the protocol (Section 1, item 6): 0.967(8) at beta 2, from the normaliser. The production runs give 0.991(5) and 0.966(17) at beta 2 and 3, both within three errors of 1, and the long runs 0.9973(14) |
| 2.4 and 2.5, the exact table they read | `exact_small.log`, one state name per shift class | the criteria are the same and pass on both tables; the right one is `exact_small_absolute_names.log` | no | Independent review F1, door fix 13. The first table had too few states with pinned tiles. The script still reads the first log |
| All other lines | as committed in 3921a46 | the same | no | `exit_test.py`, `parts.py` and `common.py` have not changed since |

**Unit tests.** "243 in all" had no log. The tests were run again on commit 9227268, the version of this record: 243 passed, none skipped, every
test named in `logs/unit_tests.log`.

### 5.1 How small a difference the "equal" lines could see

Asked for by the same audit. No line, limit or verdict changes. The last column is the true difference that would have failed the line in four
runs out of five; in brackets, in one run out of two. Script `scripts/visible_difference.py`, log `logs/visible_difference.log`. The 900 runs of 1.3 and
6.1 were made again from their seeds and give the committed p values.

| Line | Measured | Smallest visible difference |
|---|---|---|
| 1.1 M6's code repeats M6's counts | equal | one run |
| 1.2 stuck share of the two samplers, 521 tiles | 41.0% against 38.5% | 28% or 55% against 41% (31% or 52%) |
| 1.2 the same, 1,364 tiles | 54.0% against 52.0% | 40% or 67% against 54% (43% or 64%) |
| 1.3 times to heal, 521 and 1,364 tiles | p = 0.062, 0.044 | times longer by 29% and 24% (22% and 17%) |
| 1.4 healed share after cooling | 97.3% against 97.0% | 91% against 97% (93%); a better share could not be seen |
| 3.2 clean row against part 1 | 98% against 97% | 87% against 97% (90%); a better share could not be seen |
| 4.1 hot and ideal starts, energy at beta 2, seven layouts | at most 1.3% apart | 1.5 to 2.1% (1.1 to 1.6%) |
| 4.1 the same at beta 3 | at most 2.6% apart | 4.2 to 6.6% (3.3 to 5.2%) |
| 6.1 clean control against part 1 | p = 0.584 | times longer by 29% (22%) |

So 1.2 and 1.3 show that M7's sampler agrees with M6's only to about a quarter. The sharper evidence that the two are the same process is
elsewhere: the attempt-by-attempt form repeats M6's sampler draw for draw (Section 2.1, a unit test), and with 1,000 runs per sampler the mean
times agree within 2(4)% on 521 and 0(2)% on 1,364 tiles (Section 3.8).
