# M9 research note: a cold front that meets an obstacle

Milestone M9 of the master plan (rev 291). A cold front (M8) moves through a disordered tiling in
which there is a pore or a pinned region (M7). The question: **how fast do the mismatches left
behind a pore leave, by which door, and what stays for ever?**

As in M8 this is an ordering front with a fixed number of tiles (route 8a), not growth by
attachment. Section 7 says why that is enough here and what it leaves out. Section 8 says how each
source was read, Section 9 what the production runs showed. Numbers called *pilot* come from seeds `m9/pilot/...` and are not results.

## 1. What is known

**Growth of a quasicrystal round pores.** Wang et al. (2025, PRL 135, 166203; read in full by the
References thread, note 13) watch a decagonal quasicrystal grow round pores in the melt and simulate
it with particles. The order drops where the two arms of the crystal meet behind the pore, and
recovers slowly and not completely: roughly with the logarithm of time, to about 0.11 against 0.125.
Size and shape of the pore matter little. In the simulation the pore is a region of frozen, liquid-like
particles, so its wall is disordered. The paper gives no quantity that a tile model could be tested
against number by number. It gives the picture: two arms, a meeting line, a slow and incomplete repair.

**Repair of defects in tile and particle models.** Han et al. (arXiv:2106.14074; about the first half
read) and Zhou et al. (arXiv:2605.13253; first part read) follow the annealing of phason defects and the
energy along a repair path, without an obstacle. When two crystals meet, Schmiedeberg et al. (2017, PRE 96,
012602; extract, and as described by Han et al.) find in a phase-field model that two seeds grow together without
dislocations: phasonic strain takes up what does not fit, and flips can relax it. The two arms behind an obstacle are
the easier case, because they come from one seed.

**Walkers on a line.** Particles that diffuse on a line and annihilate are the nearest solved model to mismatches on
one ribbon. Frachebourg, Krapivsky and Redner (cond-mat/9710252; first part read) treat a half line of them next to
an empty one: how long the n-th particle from the edge survives depends on whether n is odd or even (exponents near
0.225 and 0.865, against 1/2 in the bulk). So already there it matters who has a partner on which side. Our case differs:
mismatches carry a side, and the end of the ribbon is neither empty space nor an absorbing wall (Section 3).

A fresh search on 25 December 2026 found no study of growth round an obstacle on the level of tiles.
That is a statement about the open web, not a proof of absence.

## 2. What M5 to M8 already fix

* Every mismatch sits on a ribbon and has a side, +1 or -1. For a ribbon, or a piece of one between
  two tiles that cannot move, 2 net + exit - entry = D, with D the sum of the leans of its tiles, which
  no flip changes (M7; for pieces M8).
* A pore is an open edge: it costs nothing and lets mismatches through one at a time. A pinned region
  costs like tiles and lets nothing through (M7).
* A lowest energy: the least value that the balance law allows, piece by piece, with the angle the wall
  leaves at the end of each piece (`src/measures/forced.py`). It is a floor and not always reached: the
  Independent review gives a 76-tile cell with a pore whose lowest state has 2 mismatches where the
  law allows 1. The word *healed* therefore means the lowest energy found for the layout, not the floor.
* No hole charge can be trapped behind an obstacle in the four-level model (proof in the review of 25
  December). M9 does not look for one.
* Pairs that annihilate only by first making another pair (traps) live 0.23 exp(2 beta) sweeps (M6).
* The results of M8 are used here only after they have passed its gates. The design uses its sampler,
  its cell and its hot start.

## 3. A wall end is a turnstile (new here)

**Lemma.** Take a piece of a ribbon that ends at the wall of a pore. If its end rung carries a double arrow,
no mismatch ever passes there. If it carries a single arrow, mismatches pass one at a time, with
alternating sides: after a +1 has left, the next to pass is a -1 leaving or a +1 coming in. The net
side of the piece therefore takes at most (number of such ends) + 1 values, for all time.

*Proof.* The end rung joins two vertices of the wall. They never move, so its index, and with it the kind of its
arrow, is fixed. With a double arrow the sign that the end tile puts on it is 0 for ever. With a single arrow the
sign is +1 or -1 and nothing else. In 2 net + exit - entry = D the right side is fixed, so net changes only when
the sign at an end turns over, and then by exactly one. A sign that has turned from + to - can next only turn
back, which changes net the other way. QED.

If the angle that the wall leaves at the rung admits tiles of one sign only, the sign never turns and that end is shut
as well. An end where both signs fit is called a **door**. This is a statement about the angle only: a door may
still never turn because the rest of the tiling does not allow it (seen in 2 of 8 ragged random holes in a 199-tile cell; never
a passage at an end that is not a door). The Lemma is an upper limit and does not need the converse. Nor is an end of a *neck* a door, a piece of two
tiles between two walls with single arrows on both end rungs: it has no single-arrow rung inside and so never holds a mismatch. One flip turns both of its
ends at once, at no cost, and nothing passes. So the pieces fall into three classes, fixed by the wall before
the front arrives:

| class | ends | its mismatches can leave | net side |
|---|---|---|---|
| M (misses the pore) | closed, or between pinned tiles | only in pairs | never changes |
| Z (shut) | at the wall, no door | only in pairs | never changes |
| F (free) | at least one door | in pairs, or alone through a door | moves by at most the number of doors |

For a pore of radius 6 cut from a hot tiling about 35% of the ends at the wall are doors, for radius 10 about 39% (pilot, 12 places each).

**Consequences.**

1. A pore with a rigid wall is not a sink. It can take away one net mismatch per door, and no more. The textbook picture is
   the sink: each mismatch walks at random along its grid line until it walks off the sample or meets another of the same
   family (Janot, *Quasicrystals: A Primer*, pp. 312-313; Socolar, Lubensky and Steinhardt 1986, Sec. II B). That holds for a
   surface at which tiles can appear and vanish (free boundaries; Henley 1991, Sec. 8.3.4, on Monte Carlo boundary conditions), not for a wall that cannot move.
2. **What an obstacle forces is fixed when its wall is made.** The floor of a piece depends on D and on the wall, and the
   front changes neither. No speed, temperature or shape of the front can lower it.
3. The front can only decide about the rest, the excess over the floor.

A flip that turns exactly one door changes the energy by +1 or -1, all others by -2, 0 or +2. One flip never turns ends
of two different pieces: the two edges it changes (M3) are the parallel pair of one ribbon with the two flipped tiles between them. So each
mismatch that is lost can be booked to its door by counting flips. At a temperature above zero doors swing all the
time (cost 1, against 2 for a pair), and the net count through them wanders by tens within 30,000 sweeps while the
pieces lose a few mismatches (pilot). A share can only be read at zero temperature, where every loss is final.

**Checked by another hand.** The Independent review thread tried to break the Lemma with its own code (25 December): 107 random holes, 28 with pinch
points, on cells of 29 and 76 tiles, each as pore, as pinned region and half of each; every tiling listed without flips, 1.15 million flips between
them. No shut end ever turned, no net side took more values than allowed, no floor lay above the energy. It found the neck described above, which an earlier
version of this section and of the code had counted as two doors. In its small cells 80 of 526 doors never turned in any tiling. Numbers of doors are
therefore upper limits.

**What is close to it in the literature** (search by the References thread, its note 25, addendum 2; the statement itself
was not found). Socolar (in DiVincenzo and Steinhardt, ch. 8, pp. 238-241): a dead surface in growth carries a charge of only 0 or
+-2, which bounds what a boundary can hold. Jeong and Steinhardt (1993): near the perfect tiling a worm is an Ising chain and
a mismatch a domain wall, so mismatches alternate along it; the Lemma is what this picture gives at an open end, but holds in every
state of the model. Kleman (2013): a single mismatch cannot be removed by a local movement. Not read, and possibly relevant: Kalugin
and Katz 1993, Misirpashaev 1995, Kleman 2003.

## 4. What the pilots showed

Cell of 9,349 tiles, 55.2 edge lengths along the front, 137.5 across; centre of the obstacle 30 from the seed; ramp 10.
The clean cell itself has a floor of 4.

*Forced mismatches of pores cut from a hot tiling, by perimeter* (4 walls each; discs of radius 2 to 14 and an ellipse
of half axes 12 and 4): (floor - 4) / perimeter = 0.58, 0.40, 0.46, 0.65, 0.61, 0.76, 0.63. About 0.55 per edge
length of wall, whatever the size and shape. Cut from a tiling cooled to beta 1, 2, 3: about 0.23, 0.23, 0.18.

*What is left at the end* (4 runs each, front of speed 0.03, 100,000 sweeps at beta 4, then settled):
no obstacle about 5; pore whose wall fits the ideal tiling 6.8 (floor 3.2); the same pinned 5.5 (floor 4); pore cut from the
hot tiling, radius 3, 30.8 (floor 13.2) and radius 10, 59.8 (floor 40.0). The unpaired mismatches (sum of |net|) come within a few of
the floor; the rest are pairs. The scar sits at the wall: for radius 3, 22 of the 31 lie within 8 edge lengths of it.

*Doors* (6 runs each, zero temperature behind the front). Share of the losses of F pieces that went through a door,
beside the walk model of Section 5 started from the same mismatches:

| | quench | v = 0.3 | v = 0.03 |
|---|---|---|---|
| radius 6: tiling / model | 0.04 / 0.05 | 0.18 / 0.27 | 0.43 / 0.41 |
| radius 10: tiling / model | 0.04 / 0.05 | 0.11 / 0.24 | 0.27 / 0.52 |

Most mismatches leave in pairs even on the ribbons that end at the pore.

*Open or shut* (4 runs each, v = 0.3, beta 4). Excess over the floor on the same pieces, when they end at a pore (door
open) and when they end at the same region pinned (door shut), at 0, 100, 1,000, 10,000, 30,000 sweeps: 10.2, 8.0, 5.5, 2.2, 2.5
and 6.5, 7.0, 4.5, 2.5, 2.0. No difference is visible.

*The dry run* (4 hot starts of full length, 152 runs; `logs/exit_test_dry.log`) repeats these numbers and adds four things.

* The scar of a hot wall comes out at 0.65(0.04) per edge length; the two pilots together give about 0.6. Walls made at beta 1, 2 and 3
  give 0.28, 0.17 and 0.08.
* The floor is not what the tiling reaches. Pores of radius 6 have a floor of 21.2; the best of three long anneals without a front ends at 36.8, the front
  with its hold at 42.2. The unpaired ones, 23.2 and 23.8, are close to the floor and to each other. The rest are pairs.
* A cut wall also keeps pairs on ribbons that miss the pore: 15 at the end, against 4 without an obstacle and 1 for a pore that fits. The floor knows
  nothing of these.
* When the two arms have just met there may be somewhat more mismatches on the meeting line than beside it (3.9 against 3.1 per run without an obstacle). Eight runs cannot tell
  whether anything of it is left after 1,000 sweeps (2.8 against 2.0).
* On ribbons that end at the pore, more excess is left after 3,000 sweeps than on the same ribbons when the region is pinned: the fraction is 2.2(0.2) times
  as large. Open doors may slow the repair rather than help it. This is not what P4 below predicts; the production runs will show whether it is real.

## 5. The predictions, written before any production run

The numbers of the pass lines are in `exit-test.md`.

**P1. The scar.** The forced number grows with the length of the wall, 0.6 per edge length for a wall as
disordered as a hot tiling, equally for discs and ellipses. *Why:* the number of ribbons that a convex obstacle cuts grows with its
perimeter, and each cut piece keeps the lean it had when the wall was made. A better ordered wall forces less, a wall that fits
the ideal tiling next to nothing. Beside the forced ones a cut wall keeps pairs on ribbons that miss the pore.

**P2. The front has no part in it.** The unpaired mismatches that remain are the same for every speed, for a bent or a
straight front and for uniform cooling. The forced part is the same by the Lemma. The prediction is that relaxation
brings the unpaired ones down to it.

**P3. By which door.** Classes M and Z: only in pairs, without exception (theorem, checked in every run). Class F: the share
that leaves alone is a **minority**: about 0.05 after a quench, below a quarter behind a fast front, below a half behind a slow one.
This differs from the first expectation in the plan, that mismatches on ribbons ending at the pore leave alone. *Why:* a
door passes alternating sides, so it only serves the mismatches nearest to it, while neighbours of opposite side
are close everywhere on the ribbon.

*Model without a fitted number.* Every piece is taken alone. Its mismatches walk at random on the single-arrow rungs,
opposite ones annihilate, equal ones block each other, a door lets out the side its sign allows and then turns
(`scripts/m9/walk_model.c`). It starts from the mismatches of the real tiling. The share after a given loss does not depend on the
speed of the walkers. The model leaves out the traps, which in the tiling stop long walks. They hinder walks to a door
more than walks to a near neighbour, so the model should lie at or above the tiling.

**P4. How fast.** An open door does not make the excess leave noticeably faster than a shut one, nor slower: on the same pieces, the fractions left
behind a pore and behind the same region pinned are equal within a factor of 1.5. *Why:* by P3 doors serve a minority. The time
scale is that of the traps and grows with beta. The dry run speaks against the second half: after 3,000 sweeps 2.2(0.2) times as much is left behind the pore. Some
doors never turn (Section 3), so behind a pore a remainder may stay longer. Both halves are tested (5.1, 5.3), and the second is expected to fail.

**P5. Where.** Most of the excess over the cell without an obstacle sits at the wall and not along the line where the arms meet. Without an
obstacle a front bent in the same way (the *ghost*) leaves no seam.

If P1 to P5 hold, the answer to the picture of Wang et al. in this model is: the incomplete repair is not a memory of
how the arms met. It is written into the wall, can be counted from the wall alone, and a wall that fits leaves none.

## 6. What would refute this

* A share through doors above one half, or above the model by more than its error, or an excess that goes clearly faster behind a pore than behind a pin:
  pores then work as sinks after all.
* Unpaired mismatches that differ between front speeds after the long hold: the front then leaves something that the
  floor does not count.
* A forced number that does not follow the perimeter: the ribbons cut by the wall are then not independent.
* Excess along the meeting line of the ghost or of the fitting pore after the hold.

## 7. Limits

* Route 8b (attachment) is not needed for these questions: the Lemma and the floor hold for any flips and any history
  of temperature. It would be needed for voids behind the pore and for a surface that chooses its own shape.
* The front is imposed and bends round the obstacle by the shortest way. A real front has a surface tension.
* A pore here is a hole with a fixed wall in a tiling, not a hole in a melt. A wall cut from the hot tiling is the nearest
  thing to Wang's frozen liquid that the model has.
* One cell, one distance from the seed for the runs with a front. Distances from 25 to 45 enter only the count of
  forced mismatches.
* The floor is not always reached (Section 2), so "excess over the floor" is an upper limit of what could still heal.

## 8. How each source was read

Wang et al. 2025: in full by the References thread; its note 13 was used here. Han et al. 2021 and Zhou et al. 2026: parts, as
said. Schmiedeberg et al. 2017 and *Physics* 18, 171: extracts by a reader. Frachebourg, Krapivsky and Redner: abstract and first part.
M5 to M8, the notes 13, 21, 23 and 24 of the References thread, the referee report on the ribbon law and the review of the hole
charge: read. Janot, Socolar et al. 1986, Socolar ch. 8, Henley ch. 15, Jeong and Steinhardt 1993 and Kleman 2013: read by the
References thread for the question of Section 3.

## 9. What the production runs showed

1,440 runs, 40 hot starts, one standard error in brackets; the record with every limit is Section 3 of `exit-test.md`. Numbers hold for this cell only; ratios may be carried further.

* **The turnstile.** In 1,280 runs none of 123,668 pieces moved its net side beyond the number of its doors, and no mismatch left alone from a ribbon that misses the pore or ends at a shut wall. This is the Lemma, checked and not measured.
* **The scar.** A pore cut from a hot tiling forces 0.715(0.038) mismatches per edge length of its wall, whatever its size and shape; at beta 1, 2, 3 it is 0.30 to 0.33, 0.11 to 0.15 and 0.07 to 0.09 (perimeter above 18). The number predicted in Section 5 was about 20% too low.
  A wall that fits leaves nothing: at most 1.3 mismatches more than no pore, with three errors.
* **The front has no part in it.** The unpaired mismatches that stay are the same for speeds of 0.03, 0.3 and 1, a bent and a straight front, and uniform cooling, within 1.5%, and the same as after long anneals without a front, 1.01(0.01).
* **By which door.** On the ribbons that end at the pore 3.6(0.1)% of the losses go alone through a door after a quench, 17(1)% behind a front of speed 0.3 and 34(2)% at 0.03. The walk model, which has no fitted number and is read at the same loss, gives 4.5, 21.9 and 38.6% (*afterwards*, `logs/after_the_fact.log`, F). Why it lies above is open: the traps of Section 5 (P3), doors that are slower than other steps, and, for a small part, doors that never turn (record, Section 3.5).
* **How fast.** Behind an open door the excess goes as fast as behind a shut one: 0.91(0.04), 0.97(0.06) and 0.94(0.08) of what is left there after 1,000, 3,000 and 10,000 sweeps. The trial runs' factor of 2.2 (Section 4) was chance.
* **No wake.** Behind the pore, from 8 edge lengths on, there are as many mismatches as behind the same front without a pore; an addition of a third would have been seen, and more than half at first, a third after 1,000 sweeps, is excluded with three errors. What stays sits at the wall.
* **Not explained:** the pairs. The cell keeps 25 mismatches above the floor after 30,000 sweeps, 16.5(1.9) of them more than without a pore on ribbons that do not touch it, and the best state found by any run is still 17.6(2.9) above the floor. That mixes pairs that the layout forces with pairs that no run removed (record, Section 3.10).

Seen against the picture of a pore as a sink: in this model a pore neither draws mismatches out nor leaves a trail. It keeps what its wall had when it was made.
