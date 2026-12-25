# M7 research note: what an obstacle can and cannot change in a rhombus tiling

Written before the M7 runs. It answers the questions the master plan asks of M7's research
step: what is conserved when a tiling has a pore or a pinned region, what Kenyon's theorems
say once the region has a hole, and what the published work on mismatches near walls leads
one to expect. Every statement is marked: **[page]** read on the page of the source,
**[extract]** read in a text extract of the source only (to be read on the page before the
paper), **[web]** seen only through a web text reader (background, not a basis), **[own]**
shown here, with the place where it is checked by the code.

## 1. Sources

| Source | How read | Used for |
|---|---|---|
| R. Kenyon, "Tiling a polygon with parallelograms", Algorithmica 9, 382 (1993) | [page] Lemmas 1, 2, Theorems 3, 5, Lemma 6, Corollary 7, Fig. 8 (as an image), Theorem 13 | ribbons, flips join all tilings of a region without holes, failure with a hole |
| L.-H. Tang and M. V. Jaric, Phys. Rev. B 41, 4524 (1990) | [page] (M3 to M6) | the four-level model, worms (p. 4532), row counts of Sec. III |
| J. E. S. Socolar, T. C. Lubensky and P. J. Steinhardt, Phys. Rev. B 34, 3345 (1986) | [extract, confirmed] | a mismatch moves along its worm, meets a partner or leaves; jags round a dislocation |
| H.-C. Jeong and P. J. Steinhardt, Phys. Rev. B 48, 9394 (1993) | [extract, confirmed] | trails (ribbons) and their two orientations |
| Wang et al. 2025, supplement Secs. 1.5 and 2.6 | [extract, confirmed] | phason strain along a pore wall; local order from filtered Bragg peaks |
| F. Chavanon and E. Remila, "Rhombus tilings: decomposition and space structure" (2006) | [web] | flips in zonotopes; no holes there |
| N. Saldanha, C. Tomei et al., on domino tilings of regions with holes | [web] | flips join two tilings exactly when the flows across cuts agree |

"Confirmed" (25 December 2026): the References thread has read these three in full (brain map
notes 03 and 13), and they support what is taken from them here.

A search for work on flips with pinned tiles or fixed inclusions in rhombus tilings found
nothing. Section 4 below is therefore our own, and is labelled so.

## 2. What Kenyon proves, in the words of this project

A *ribbon* (Kenyon's chain; de Bruijn's row; the trail of Jeong and Steinhardt) is a chain of
tiles whose neighbours share an edge parallel to one of the five edge directions e_a. The
shared edges are its *rungs*.

* **[page] Lemmas 1 and 2.** In a tiled polygon without holes every edge of the outline is
  joined to exactly one other outline edge of the same direction by a ribbon, and this
  pairing is the same for every tiling of the polygon.
* **[page] Theorem 5.** Any two tilings of a polygon without holes are joined by flips (his
  "rotations": the three tiles round an inner vertex turned by a half turn). In the proof:
  two ribbons cross in one tile, so the number of tiles of each shape and orientation is the
  number of crossings and is fixed by the outline.
* **[page] Corollary 7.** A tiling is the only one when no three ribbons cross pairwise.
* **[page] Fig. 8 and Theorem 13.** With a hole the theorem fails: he draws two tilings of
  one ring that no flips join, and deciding whether a region with holes can be tiled at all
  is NP-complete.

What a flip does to ribbons. A flip turns a hexagon of three tiles. The three ribbons that
cross pairwise inside it cross in the other order afterwards; nothing else changes. Hence
**[own, from the above]** for every ribbon, in every region, with or without holes, flips
never change (i) the two rungs where it ends on a rim or a pore wall, or the fact that it
closes on itself, and (ii) which ribbons it crosses, so its list of tiles by shape and
orientation. Checked: `src/measures/ribbons.py` (`invariants`), in every run of M7.

Why a hole breaks Theorem 5. The five directions add up to zero in the plane, so the label
of a vertex (five whole numbers n_a with position sum of n_a e_a) is fixed by its position
only up to adding h (1, 1, 1, 1, 1). In a region without holes the outline fixes all labels.
Round a hole the labels of the wall can differ between two tilings by such a shift: the hole
has a *height* h. A flip moves one vertex by a sum of three edge vectors and never changes
h. Tilings with different h are Kenyon's Fig. 8. **[own]** We rebuilt his example in the
Penrose directions (ring K: a decagon of side 2 with a decagonal hole of side 1): 786
tilings, 393 of height 0 and 393 of height 1, two flip groups
(`scripts/m7/rings.py`, `docs/m7/logs/rings.log`).

Consequence for our model **[own]**. The Tang-Jaric four-level model keeps the index (the
sum of the n_a plus an offset) of every vertex within 1 to 4. A shift by h changes the index
by 5 h. So with the outline or the periodic cell fixed, a pore in the four-level model has
only height 0: none of ring K's 786 tilings is a four-level tiling, and in five rings cut
from ideal cells (28 to 45 tiles, up to 187,880 tilings each, listed without using flips)
every tiling has height 0 and all are joined by flips. Whether flips join all four-level
tilings of every pore layout is not proven; it holds in every case small enough to list.

## 3. The ribbon balance (own result of M7)

Decoration (Tang and Jaric, Sec. III A, Fig. 1a) **[page]**. A rung whose ends have index 2
and 3 carries single arrows; every other rung carries double arrows and always matches. A
tile puts its single arrow on such a rung pointing to the end where the tile has its obtuse
angle. Write sigma = +1 when that is the index-3 end and -1 when it is the index-2 end. The
rung is mismatched (cost 1) when its two tiles disagree.

Walk a ribbon of family a in the direction w = e_a turned by a quarter turn. A tile on it is
spanned by e_a and one other direction e_b; it has a back rung and a front rung. Its corner
indices are i, i+1, i+1, i+2 with i = 1 or 2, so **exactly one of its two rungs joins index 2
to index 3**: the rung at its low corner when i = 2, the opposite one when i = 1. Define the
*lean* of the tile, q = +sigma when its single-arrow rung is its front rung, q = -sigma when
it is its back rung.

**Lemma [own].** q depends only on the pair (a, b), not on where the tile stands or on i.
*Proof.* Let f = +1 when e_b points forward (e_b . w > 0), else -1, and let g = +1 when the
angle between e_a and e_b is obtuse, else -1. The corners with the obtuse angle are the low
corner and the one opposite to it when g = +1, the other two when g = -1. For i = 2 the
single-arrow rung is at the low corner (index 2), so sigma = -g, and it is the back rung
when f = +1: q = -sigma f = g f. For i = 1 the single-arrow rung is the opposite one, whose
index-3 end is the corner opposite to the low corner, so sigma = +g, and it is the front
rung when f = +1: q = sigma f = g f. In both cases q = f g. The code asserts this for every
tile it visits.

So D = the sum of q over the tiles of a ribbon is fixed by its crossings (Section 2) and
never changes under flips.

**Balance law [own].** Along a ribbon a shared single-arrow rung has behind it a tile whose
single-arrow rung is its front rung (lean +s1) and ahead of it a tile whose single-arrow
rung is its back rung (lean -s2). The two leans add to s1 - s2: zero when the rung matches,
2 s1 when it does not. Call s1 the *side* of the mismatch. The only tiles not paired in this
way are a first tile whose single-arrow rung is the open rung where the ribbon starts (lean
-entry) and a last tile whose single-arrow rung is the open rung where it ends (lean +exit).
Summing,

    2 net + exit - entry = D,     net = (mismatches of side +1) - (mismatches of side -1),

with entry or exit put to 0 for a closed ribbon or a double-arrow end rung.

What follows:

1. **Periodic cell, and pinned regions inside one:** every ribbon is closed, so net = D / 2
   in every state. This is the conserved sign found by the References thread on small cells
   and proven by the Master plan thread (plan rev. 273); here it is a two-line corollary. A
   ribbon with D = +-2 must always carry a mismatch: the two forced mismatches of the
   Tang-Jaric cells. Pinned tiles change nothing in this count: they are tiles like the
   others.
2. **Pore or rim:** an open ribbon's net side can change, by exactly one, exactly when the
   single arrow on one of its open end rungs turns over. This is the precise form of "a
   mismatch walks along its worm and leaves through the surface" (Socolar, Lubensky and
   Steinhardt [extract]; Tang and Jaric p. 4532 [page]). A pore cuts closed ribbons open and
   so lets the forced mismatches of the cell leave: the lowest energy with a pore can be
   below 2, and odd energies occur. A mismatch made or removed at a wall costs 1, not 2, so
   single mismatches are common near a wall down to low temperature.
3. **A lower bound on the energy:** every state has at least the sum over ribbons of
   max(0, (|D| - s) / 2) mismatches, s the number of the ribbon's open end rungs that join
   index 2 to 3 (`ribbons.lower_bound`). It is 2 for every clean cell and every pinned
   layout, and 0 for the pore layouts of M7. *The bound is not sharp where the wall fixes the
   end tile* (References note 21, added 25 December 2026). The arrow on an open end rung is
   set by the tile that stands on it, and wall edges never move, so the tile must fit the
   angles that the wall leaves there. With c_start and c_end the leans of the end tiles (0 at a
   double-arrow end), a ribbon has at least the least value of |D - c_start - c_end| / 2 over the
   end tiles that fit. For the radius-6 pore one family-2 ribbon (D = -2) ends where only a
   36-degree corner fits; the tile there has lean +1, so |net| >= 1 and the lowest energy is 1.
   For the other layouts of M7 the value is that of the simple bound. So the lowest energy
   depends on the exact shape of the wall, not on the size of the pore.
4. **Traps.** M6's traps are a +1 and a -1 mismatch on one ribbon in two worms that are not
   joined (References note 20). The balance shows why the pair costs nothing to keep and 2
   to remove by any path that must first create another pair. With a wall the pair has a
   second way out: one of the two leaves through the wall.

## 4. Answers to the plan's questions

* *Is the arrow circulation round a pore fixed?* No. The arrows on the wall rungs are the
  entry and exit terms above; each can turn over, and each turn changes the net side of one
  ribbon by one. What is fixed is D of each ribbon and its end rungs.
* *What does a pinned region conserve beyond a pore?* Its tiles, hence every ribbon stays
  closed and whole: the periodic rule net = D / 2 survives, the lowest energy stays 2, and
  the pinned tiles keep demanding matching arrows from their neighbours. A pore demands
  nothing: open edges cost nothing (M3).
* *Can a pore hold a topological charge (Kenyon's height, or a dislocation)?* Not in the
  four-level model with the cell fixed (Section 2). A pore cut out of an ideal tiling has
  height 0 and no Burgers vector, and flips cannot give it either.
* *Does the half-turn symmetry of M4 survive?* The half turn maps the cell onto itself only
  if the obstacle is mapped onto itself too. In general it is broken, so the slow mode of M4
  to M6 (odd under the half turn, invisible in the energy) may show in the energy. The exact
  29-tile cell with an obstacle (`scripts/m7/exact_small.py`) gives the size of the effect
  before any run: with a three-tile pore the slowest mode is 11 times slower than on the
  clean cell at beta 4 and the autocorrelation time of the energy rises from 1.3 to 4.1
  sweeps.

## 5. What the published work leads one to expect near a wall

* **[extract] Socolar, Lubensky and Steinhardt 1986.** A mismatch moves along its worm at no
  cost and disappears by meeting a partner or by leaving the sample. So a free surface is a
  sink for mismatches.
* **[extract] Wang et al. 2025, supplement 1.5 and 2.6.** In their growth round a pore the
  phason strain is read along the pore wall, and local order is mapped by filtering the
  image at the bright Bragg peaks. M7 measures the same two things in the model: mismatches
  against distance from the wall, and a local order map built from the ten strongest peaks
  of the ideal tiling with a Gaussian window (`src/measures/local_order.py`). Wang's systems
  grow round the pore; ours anneal with the pore present. The limits set for M7 to M9 in the
  project notes stay: no claim about growth is made here.

## 6. What M7 can and cannot claim

Damage is made by flips with the obstacle already present, so the starting tiling stays
reachable; a pore or pin that makes the perfect tiling impossible (a hole with a height, a
dislocation) is outside M7. "Lowest energy" with a pore is the lowest energy any run
reached; it is proven lowest only where it equals the ribbon bound.
