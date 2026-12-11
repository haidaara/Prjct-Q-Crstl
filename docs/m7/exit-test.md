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
