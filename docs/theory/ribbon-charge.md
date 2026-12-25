# The ribbon charge: a conservation law for mismatches, and an energy bound with obstacles

25 December 2026. This note collects, in one place and with every assumption written out,
the statements about mismatches that were proved piece by piece in M3, M6 and M7
(`docs/m3/research-note.md` Sec. 4, the master plan rev 273, `docs/m7/research-note.md`
Secs. 2 to 4). Two things are added here: the charge of a ribbon as the drift of its closing vector
(Theorem 4), and the check of every statement on every
state of the small cells (`scripts/theory/ribbon_charge_check.py`, Section 6).

In plain words. Every mismatch sits on one ribbon of tiles and has a side, plus or minus.
On a ribbon that closes on itself, the number of plus mismatches minus the number of minus
mismatches can never change, whatever flips are made, and it is fixed by the shape of the
cell alone. Where a ribbon ends at an open edge (a pore wall or an outer rim), one mismatch
can enter or leave there. So a pore can swallow mismatches; a pinned region cannot.

Status words used below: **proved** (argument given here or in the note named, every step
checked), **checked** (true in every case of the script, no proof), **open**.

## 1. Setting and assumptions

**A1 (tiles).** A tiling is a finite set of rhombi with unit edges along five directions
e_0 .. e_4 at 72 degrees from each other, meeting edge to edge. A tile is named by its two
edge *families* (a, b), a != b. Every vertex carries a label n in Z^5 with position
sum of n_a e_a, and going along an edge of family a in the direction +e_a raises n_a by one.

**A2 (region).** Either a *periodic cell* (labels are taken modulo a lattice L spanned by
two vectors u, v of Z^5, each with components adding up to zero), or a finite patch with an
open rim. Tiles may be missing (a *pore*). An edge with a tile on both sides is *shared*; an
edge with a tile on one side only is *open*. No tile meets its own periodic image.

**A3 (index, four levels).** The index of a vertex is the sum of its n_a plus a fixed
offset. It is well defined on a periodic cell because the periods add up to zero. Every
vertex has index 1, 2, 3 or 4.

**A4 (decoration and energy).** (Tang and Jaric 1990, Sec. III A, Fig. 1a; de Bruijn 1981.)
An edge whose ends have index 2 and 3 is a *single-arrow* edge. On such an edge each of the
(one or two) tiles that own it draws an arrow pointing to the end where *that tile* has its
obtuse angle. A shared single-arrow edge is a *mismatch* when its two tiles disagree. The
energy E is the number of mismatches. Edges between index 1 and 2 or 3 and 4 never count,
and open edges never count.

**A5 (moves).** A *flip* turns the three tiles round a vertex where exactly three tiles meet
by a half turn inside their hexagon. A flip is allowed only if no moving tile is pinned and
every index stays within 1 to 4. Pinned tiles are tiles like the others in everything else.

Nothing below needs the tiling to be a Penrose tiling, to be near one, or the cell to be one
of the Fibonacci cells.

## 2. Definitions

**Ribbon, rung.** Fix a family a. Every tile with an edge of family a has exactly two such
edges, opposite to each other. A *ribbon* of family a is a maximal chain of tiles in which
neighbours share an edge of family a; these edges, and the open edges of family a at the two
ends of an open ribbon, are its *rungs*. Each edge of family a is a rung of exactly one
ribbon, and each tile (a, b) lies on exactly two ribbons, one of family a and one of family
b. A ribbon is *closed* (possible only on a periodic cell) or *open* (it ends at two open
edges). This is de Bruijn's row, Kenyon's chain, the trail of Jeong and Steinhardt.

**Walking direction.** A ribbon of family a is walked in the direction w_a = e_a turned by a
quarter turn, in one fixed sense for all families: the sense for which the leans of Lemma 2
are +1, -1, +1, -1 (a turn by -90 degrees with y upward; the code stores y mirrored). A tile (a, b) on it has a *back* rung and a
*front* rung; the front rung is the back rung moved by f e_b, where f = f(a, b) = +1 if
e_b . w_a > 0 and -1 otherwise.

**Sign of an arrow.** For a tile and one of its single-arrow rungs, sigma = +1 if the tile's
arrow points to the index-3 end, -1 if to the index-2 end. A shared single-arrow rung is a
mismatch exactly when the sigma of the tile behind it differs from the sigma of the tile
ahead of it. The *side* of a mismatch is the sigma of the tile behind it.

**Charge of a ribbon.** net = (number of its mismatches of side +1) - (number of side -1).
If the walking sense is reversed, every side and every net changes sign together; no
statement below depends on the sense.

**End arrows.** For an open ribbon, *entry* is the sigma of its first tile on its first
(open) rung if that rung is a single-arrow rung, else 0; *exit* likewise for the last tile
on the last rung. For a closed ribbon both are 0.

## 3. The lean of a tile

**Lemma 1 (one single-arrow rung per tile and family; proved).** A tile (a, b) has corners of
index i, i+1, i+1, i+2 with i = 1 or 2. Exactly one of its two rungs of family a joins index
2 to index 3: the rung at its lowest corner if i = 2, the opposite rung if i = 1.

*Proof.* Its corners are n, n + e_a, n + e_b, n + e_a + e_b in labels, so the indices are i,
i+1, i+1, i+2, and A3 leaves i = 1 or 2. The rung at the lowest corner joins i to i+1, the
other joins i+1 to i+2. One of these pairs is (2, 3) and the other is not. []

**Definition.** The *lean* of a tile on a ribbon of family a is q = +sigma if its
single-arrow rung is its front rung, and q = -sigma if it is its back rung.

**Lemma 2 (the lean is a property of the shape; proved; in substance Fig. 3(b) of Tang and Jaric).** q = f(a, b) g(a, b), where
g = +1 if the angle between +e_a and +e_b is obtuse (b - a = 2 or 3 modulo 5) and -1 if it
is acute (b - a = 1 or 4). With the walking sense of the code, q = +1, -1, +1, -1 for
b - a = 1, 2, 3, 4 modulo 5.

*Proof.* The tile is obtuse at its lowest corner and at the opposite corner when g = +1, and
at the other two corners when g = -1. Case i = 2: the single-arrow rung is at the lowest
corner, whose index is 2; the arrow points to the obtuse end, so sigma = -g; this rung is
the back rung when f = +1; so q = -sigma f = f g. Case i = 1: the single-arrow rung is the
opposite one, and its index-3 end is the corner opposite to the lowest; so sigma = +g; this
rung is the front rung when f = +1; so q = sigma f = f g. []

The lean does not depend on where the tile stands, on i, or on the state.

## 4. The invariant D and the balance law

**Definition.** D = the sum of the leans of the tiles of a ribbon.

**Theorem 1 (D never changes; proved).** A flip changes neither the two end rungs of an open
ribbon, nor whether a ribbon is closed, nor the number n_b of its tiles of each shape (a, b).
Hence D = n_1 - n_2 + n_3 - n_4, with n_k the number of its tiles (a, a + k), is the same in
every state that flips reach. This holds with pores, pins and open rims.

*Proof.* A flip moves the three tiles (a, b), (a, m), (b, m) of a hexagon. The outline of
the hexagon has two edges of each of the three families, on opposite sides, and it does not
move. The ribbon of family a enters by one of the two a-edges of the outline, crosses the
tiles (a, b) and (a, m), and leaves by the other; after the flip it crosses the same two
shapes in the other order between the same two outline edges. The same holds for families b
and m, and no other tile or rung changes. So each ribbon keeps its tiles outside the
hexagon, its two shapes inside it, and its ends. (Kenyon 1993, Sec. 3, for regions without
holes; the argument is local and needs no assumption on holes.) []

**Theorem 2 (balance law; proved).** For every ribbon, in every state,

    2 net + exit - entry = D.

*Proof.* Go along the ribbon. By Lemma 1 every tile has exactly one single-arrow rung among
its back and front rungs. A shared rung is single-arrow for both of its tiles or for
neither, since that depends on the indices of its ends only. So the tiles are paired off
through the shared single-arrow rungs: such a rung is the front rung of the tile behind it
(lean +s_1) and the back rung of the tile ahead (lean -s_2), where s_1, s_2 are their
sigmas. The two leans add up to s_1 - s_2, which is 0 if the rung is matched and 2 s_1 = 2 x
(its side) if it is a mismatch. The tiles not paired in this way are exactly: a first tile
whose single-arrow rung is the open first rung (lean -entry), and a last tile whose
single-arrow rung is the open last rung (lean +exit). Adding all leans gives D = 2 net -
entry + exit. []

**Corollary 2a (conservation on a closed ribbon; proved).** On a closed ribbon net = D / 2 in
every state. In particular D is even, and a closed ribbon with D != 0 carries at least
|D| / 2 mismatches in every state. Mismatches on a closed ribbon are made and removed only
in pairs of opposite side on that ribbon. Pinned tiles change nothing in this.

**Corollary 2b (what an open end does; proved).** On an open ribbon, net changes by exactly
one each time the arrow on one of its open single-arrow end rungs turns over, and not
otherwise. That is one mismatch entering or leaving through the wall.

**Theorem 3 (two-edge rule; proved in `docs/m3/research-note.md` Sec. 4).** An allowed flip
changes the state (matched or mismatched) of the two outline edges where one ribbon, of the
family m shared by the hexagon's two like tiles, enters and leaves the hexagon, and of no
other edge. Each of the two, if shared, turns over; if open, it counts nothing. Published for
worms of a perfect Penrose tiling (Tang and Jaric 1990, p. 4532; Ingersent 1991, pp.
213-214; Entin-Wohlman, Kleman and Pavlovitch 1988); the proof in M3 covers every state.

Theorems 2 and 3 together give the picture of a ribbon as a chain: a flip makes a pair of
opposite sides (+2), moves one mismatch by one rung (0), removes a pair of opposite sides
(-2), or, at an open rung, makes or removes a single mismatch (+1, -1).

## 5. The charge of a closed ribbon from the shape of the cell

**Definition.** The *closing vector* T of a closed ribbon is the sum of its steps f(a, b) e_b
in Z^5 over its tiles: T_b = f(a, b) n_b, T_a = 0. Going once round the ribbon moves a rung
by T, so T is a nonzero vector of the period lattice L, and its components add up to zero
(A2).

**Theorem 4 (charge = drift of the ribbon along its own edge direction; proved).** For a
closed ribbon of family a with closing vector T,

    net = D / 2 = T_{a+2} + T_{a+3} = -(2 / sqrt 5) (T_par . e_a),

where T_par = sum of T_b e_b is the closing vector in the plane (edge length 1).

*Proof.* By Lemma 2, D = sum over b of g(a, b) f(a, b) n_b = sum of g(a, b) T_b
= -(T_{a+1} + T_{a+4}) + (T_{a+2} + T_{a+3}). Since T_a = 0 and the components of T add up to
zero, T_{a+1} + T_{a+4} = -(T_{a+2} + T_{a+3}), so D = 2 (T_{a+2} + T_{a+3}). For the last
form, e_{a+k} . e_a = cos(72 k degrees) = c_1 for k = 1, 4 and c_2 for k = 2, 3, with
c_1 - c_2 = sqrt 5 / 2, so T_par . e_a = c_1 (T_{a+1} + T_{a+4}) + c_2 (T_{a+2} + T_{a+3})
= (c_2 - c_1)(T_{a+2} + T_{a+3}). []

Reading. In an infinite Penrose tiling a ribbon of family a runs, on average, at right
angles to e_a: it has no drift along e_a. A periodic cell forces every ribbon to close on a
period, and the period nearest to that direction may have a drift along e_a. Theorem 4 says
that this drift, in units of sqrt 5 / 2 edge lengths, is exactly the number of mismatches
the ribbon can never lose. The forced mismatches of an approximant are the price of closing
its ribbons.

**Theorem 4' (any piece of a ribbon; found and proved in M8, `docs/m8/research-note.md`
Sec. 6; proof checked here step by step, 25 December 2026).** Cut a ribbon of family a at two
rungs. Let net be the sum of the sides of the mismatches strictly between the cuts, s_in and
s_out the sigma that the first and the last tile of the piece put on the cut rungs (0 if that
rung is not the tile's single-arrow rung), and d the displacement in Z^5 from the first cut
rung to the second, with parts d_par in the plane and d_perp in the conjugate plane. Then in
every state

    2 net + s_out - s_in = -(2 / sqrt 5) (d_par . e_a - d_perp . e_a^perp),

and, with x = d_par . e_a the drift of the piece along its own edge direction,

    | net + (2 / sqrt 5) x | <= 1.

*Proof.* The pairing of Theorem 2 holds tile by tile, so the left side is the sum of the leans
of the piece. With S_1 = d_{a+1} + d_{a+4} and S_2 = d_{a+2} + d_{a+3} that sum is S_2 - S_1
(Lemma 2), while d_par . e_a = c_1 S_1 + c_2 S_2 and d_perp . e_a^perp = c_2 S_1 + c_1 S_2, whose
difference is (sqrt 5 / 2)(S_1 - S_2). For the bound, m = S_1 + S_2 is the difference of the
indices of the two cut rungs, and d_par . e_a + d_perp . e_a^perp = -m / 2, so
net = -(2 / sqrt 5) x - m / (2 sqrt 5) + (s_in - s_out) / 2. The lower index of a rung is 1, 2
or 3, and s is nonzero only at 2: both cuts at 2 give m = 0 and a last term of at most 1; one
at 2 gives |m| = 1 and at most 1 / (2 sqrt 5) + 1/2 = 0.72; neither gives |m| <= 2 and at most
0.45. [] Theorem 4 is the case of a closed ribbon (m = 0, no cut). The sign of x follows the
handedness of the axes, as everywhere in this note.

Reading: a stretch of ribbon without mismatches never drifts more than sqrt 5 / 2 = 1.12 edge
lengths along its own edges, however long it is, and a stretch that drifts by x holds at
least (2 / sqrt 5) |x| - 1 mismatches of one side. This needs no periodic cell and no zero-sum
periods. The credit for the use on pieces and the bound by the drift is M8's.

Prior art for Theorem 4' (References, brain map note 25, addendum of 25 December 2026). No
source read states the inequality for any piece of a ribbon in every state. Its content is
older: Socolar, Lubensky and Steinhardt (1986), Sec. IV, Eq. 18 and Fig. 9, count one jag,
which is a mismatch, each time the phason coordinate of a grid line changes by one, for
ideal grids with slowly varying phases and without signs; Tang and Jaric's Eq. 3.3 is the
averaged form. Theorem 4' should be presented as the exact form of that jag count at the
level of the tiling, valid in every state, and both must be cited.

**Corollary 4a (all closed ribbons of one family have the same charge, and there are
gcd(u_a, v_a) of them; proved; the proof is the Independent review's, finding F2).** In the
plane that covers the cell, all rungs of one ribbon of family a have the same n_a at their
low end, and there is exactly one ribbon for each value k of it, because ribbons of a family
are crossed in the same sense along e_a. A period t maps ribbon k to ribbon k + t_a. So the
periods that map a ribbon to itself are L_a = {t in L : t_a = 0}, of rank 1 when the family
has tiles. Going once round a closed ribbon is the first return to the same rung, so its
closing vector T is the generator of L_a, T = +-(v_a u - u_a v) / gcd(u_a, v_a), with the sign
for which T_par . w_a > 0 (every step has a positive part along w_a; in particular T != 0).
Hence all closed ribbons of the family have the same T and the same D, and their number is
the number of classes of k modulo u_a Z + v_a Z, which is gcd(u_a, v_a).

**Corollary 4b (the cells of Tang and Jaric; proved).** For u = (P, 0, -P, -Q, Q),
v = (0, P, Q, -Q, -P), first with P, Q coprime, the vectors of L with third component zero are the
multiples of Q u + P v = (PQ, P^2, 0, -Q^2 - PQ, Q^2 - P^2), so every ribbon of family 2 has
|D| = 2 |Q^2 + PQ - P^2|; the same value holds for family 4 (shortest vector P u + Q v);
families 0, 1 and 3 have D = 0 (shortest vectors v, u and u - v). Therefore, with k_2 and k_4 the numbers of ribbons of families 2 and 4 (each at least 1),
every state of the (P, Q) cell has

    E >= (k_2 + k_4) |P^2 - PQ - Q^2| >= 2 |P^2 - PQ - Q^2|.

For neighbouring Fibonacci numbers |P^2 - PQ - Q^2| = 1: the two
forced mismatches of the cells of 11 to 3,571 tiles, on the ribbons of families 2 and 4, and
there the energy is even (E has the parity of the sum of the charges). This bound is that of Tang and Jaric (their Eqs. 3.1 to 3.3, which hold for every four-vertex
tiling), evaluated for a cell; it is not new. What is added is that it holds ribbon by ribbon
as an equality, net = D / 2, with a sign.

**Corollary 4c (any P and Q; proved).** By Corollary 4a families 2 and 4 have g = gcd(P, Q)
ribbons each, and each carries |P^2 - PQ - Q^2| / g, so E >= 2 |P^2 - PQ - Q^2| for every
(P, Q), coprime or not (Independent review, F3; checked there on the supercells of 304, 684
and 796 tiles). A second, independent route to the same total is in the thesis (Chapter 3):
add the balance law over all ribbons of one family, using only the numbers of tiles of each
shape, |u_a v_b - u_b v_a|.

*Checked here; argued by Tang and Jaric in their Appendix for tilings made by projection:*
the grid tiling reaches the bound. True in the eight cells tried here,
(P, Q) = (3,2), (5,3), (8,5), (3,1), (4,1), (5,2), (4,3), (7,2), with 2, 2, 2, 10, 22, 22,
10, 62 mismatches, and in the 54 cells with P <= 9 of `thesis/check/check_model.py`.

## 6. The energy bound with pores, pins and rims

**Theorem 5 (lower bound; proved).** In every state of a region,

    E >= sum over ribbons of max(0, ceil((|D| - s) / 2)),

s = the number (0, 1 or 2) of the ribbon's open end rungs that are single-arrow rungs. The
right-hand side is the same for all states joined by flips, and is computed from one state.

*Proof.* Each mismatch lies on exactly one ribbon, so E is the sum over ribbons of (plus +
minus) >= sum of |net|. By Theorem 2, 2 |net| = |D + entry - exit| >= |D| - s, and D, s are
invariant by Theorem 1 (the index of the ends of an open rung never changes: a flip moves
only a vertex strictly inside a hexagon). []

Consequences, all proved:

* **Pinned region in a periodic cell.** All ribbons stay closed. The bound is that of the
  clean cell: 2 on the Fibonacci cells. A pinned inclusion cannot lower the energy.
* **Pore.** Every ribbon through the removed tiles is cut open. If a charged ribbon is cut
  and its end rungs are single-arrow rungs, its forced mismatches can leave: the bound
  drops, to 0 when both charged ribbons are cut in this way. Odd energies occur.
* **A single mismatch costs 1 at a wall** (Corollary 2b), against 2 for a pair in the bulk.

**Refinement (proved as a bound; not sharp either, see Section 7).** The arrow on an open end rung is
drawn by the one tile standing on it, and its sigma is the lean of that tile up to the sign
fixed by front or back. If the wall leaves room for one tile shape only at that rung, the end
arrow is frozen, and the ribbon needs |D + entry - exit| / 2 mismatches with that frozen
value. This is the reason the radius-6 pore of M7 has lowest energy 1 and not 0 (References
note 21; Independent review of M7, `wall_angles.py`).

**Theorem 6 (a pore has no height in the four-level model; proved in
`docs/m7/research-note.md` Sec. 2).** Round a hole the labels are fixed by the positions
only up to h (1, 1, 1, 1, 1), h a whole number (Kenyon's height of the hole). Flips never
change h. A change of h by one changes the index by 5, so with the outer boundary or the
periodic cell fixed, A3 allows one value of h only.

**Corollary 6a (growth cannot give a hole a height; proved by the thread "Test the
groundbreaking idea", 25 December 2026; checked here).** In a connected four-level tiling the
label of a vertex is fixed by its position and the label of any one vertex. *Proof.* Two
paths of tile edges from the base vertex to the same point give labels that differ by
k (1, 1, 1, 1, 1), so indices that differ by 5 k; both lie between 1 and 4 (A3); so k = 0. []
Hence the labels are single-valued round any obstacle, whatever the history of the tiling
(grown from a seed, two arms meeting behind the obstacle, with or without flips), and its
hole has the same height as a pore cut from a finished tiling. The seed plays the part of
the fixed outline in Theorem 6. The argument holds for any index range of at most five
values in a row and fails from six on; a growth pilot with independent code found height 0
in 207 of 207 closings with four levels and 108 of 170 nonzero with no index rule
(`/mnt/project-files/idea-review/`).

## 7. What is not proved

1. **The bound of Theorem 5 is not sharp, even where every end arrow is free** (Independent
   review, F1). Counterexample, listed in full: the 76-tile cell with the pore
   ("disc", 0, 1/6, 2.7), 29 tiles removed, 316,810 tilings in one flip group; lowest energy 2,
   bound 1, simple and refined. An open ribbon of family 2 with D = 0 has a frozen exit +1;
   its entry can be +1 on its own, but every tiling in which that ribbon has net 0 has energy
   at least 3. Ribbons are coupled through the tiles at their ends, and the bound treats them
   one by one. In anneals, 27 of 275 pores on 76 tiles stay 1 or 2 above the bound. The 58 of
   58 small pores of Section 8 are no evidence of sharpness. What decides the true lowest
   energy of a pore is open.
2. **Connectivity.** Whether flips join all four-level tilings of a region with a pore. True
   in every listed case (M7).
3. **Arrows carried by the tiles** (the model of Bodini, Fernique and Regnault). Lemma 1
   fails there, and nothing here is claimed for it.
4. **The grid tiling reaches the cell bound** on every cell: checked on 54 Tang-Jaric cells and
   22 cells of the Independent review, argued by Tang and Jaric in their Appendix, not proved here.
5. **Growth: closed, not open (corrected 25 December 2026).** An earlier version of this
   item said that Theorem 6 does not force h = 0 when a tiling grows round an obstacle and
   closes behind it. That was wrong. Corollary 6a below shows that no four-level tiling,
   however made, can surround an obstacle with h != 0.

## 8. Checks

`python scripts/theory/ribbon_charge_check.py` (log: `docs/theory/logs/ribbon_charge_check.log`).
The ribbon module shares no code with the energy of M3, so their agreement is a test.

Result of the run of 25 December 2026: no statement failed.

| Part | What was listed | Count | Statements |
|---|---|---|---|
| A | every state and every allowed flip of the 11-tile cell | 20 states, 68 flips | 1 to 5 hold; every flip changes exactly 2 rungs |
| A | the same for the 29-tile cell | 13,888 states, 97,216 ribbons, 116,656 flips | 1 to 5 hold; every flip changes exactly 2 rungs |
| A | 29-tile cell with a pore of one hexagon | 6,624 states, 45,256 flips | 1 to 5 hold; 4,280 flips change 1 rung (at the wall), 40,976 change 2 |
| A | 29-tile cell with the same three tiles pinned | 6,624 states, 45,256 flips | 1 to 5 hold; every flip changes 2 rungs; all ribbons closed |
| B | random flips on eight cells of 55 to 521 tiles, three Fibonacci and five not | 6,850 states, up to energy 250 | 2, 4, 5 and Theorem 4 hold; D = +-2 (Q^2 + PQ - P^2) in all; the grid tiling reaches the bound in all |
| C | every pore of one tile (29), one hexagon (14) or one vertex star (15) of the 29-tile cell, all states listed (202 to 27,776 each) | 58 pores | lowest energy = the bound of Theorem 5 in 58 of 58 (values 0, 1 and 2 all occur) |

In Part A the lowest energy equals the bound in all four systems (2, 2, 2, 2). The pore of
one hexagon keeps the bound 2 because the hexagon chosen is not on a charged ribbon; among
the 58 pores of Part C those that cut one charged ribbon have lowest energy 1 and those that
cut both have 0.

Limits of these checks. The 29-tile cell is small: a pore there is at most seven tiles. The
agreement in Part C says nothing about larger pores: the bound is not sharp in general
(Section 7, item 1). Part B samples states; it does not list them.

Independent referee check (25 December 2026, `/mnt/project-files/independent-review/ribbon-charge/review.md`,
own code throughout): Lemmas 1 and 2, Theorems 1, 2 and 4 and Corollaries 2a, 2b hold, on 22
cells (Tang-Jaric, non-coprime, elongated, five general pairs of periods), 3,000 flipped
states and 4.4 million ribbons of a pore listing, with no failure. The grid tiling reaches
the cell bound in all 22 cells (still checked only). Findings F1 to F5 are taken into this
note.

## 9. Words used here and in the thesis

Thesis Chapter 3 states the same results with other names: *direction* for family, n_+ - n_-
for net, sigma_in and sigma_out for entry and exit. Its text takes the axes with the other
handedness, so its leans are -1, +1, -1, +1 for b - a = 1, 2, 3, 4 where the code and this
note have +1, -1, +1, -1; every side and every D changes sign together, and no statement
changes.

## 10. Nearest published statements

| Source | What it has | What it does not have |
|---|---|---|
| Tang and Jaric, Phys. Rev. B 41, 4524 (1990), Sec. III A, Fig. 3(b), Eqs. 3.1 to 3.3, Appendix, and p. 4532 [read on the page, again on 25 December] | the four-level model; the pairing of tiles along a row that is Lemma 2 here (which two shapes make a matched or a mismatched bond); from it a lower bound on the mismatches of each set of rows from the excess of tile shapes, for every four-vertex tiling; the statement that tilings made by projection reach it; free motion of a mismatch along a perfect worm | a sign per mismatch; the equality net = D / 2 for each ribbon and its conservation under flips; open ends, pores and pins; the drift form of Theorem 4 |
| Entin-Wohlman, Kleman and Pavlovitch, J. Phys. France 49, 587 (1988) [partial copy only] | approximants need at least one shift, hence two mismatches, per cell; the two separate along a worm | signs; a law per ribbon; holes |
| Kleman, arXiv 1303.5563 (2013) [web copy of part I; part II not read] | a mismatch as a topological defect; the two made by a flip have opposite signs | a conserved signed count along a line; a formula; holes |
| Jeong and Steinhardt, Phys. Rev. B 48, 9394 (1993) [read] | a worm as a chain of spins | the charge and its value from the cell |
| Kenyon, Algorithmica 9, 382 (1993) [read on the page] | ribbons, their invariance, the height of a hole, for unmarked tilings | matching rules |

| Socolar, in DiVincenzo and Steinhardt (eds.), ch. 8, pp. 238-241 [read by the References thread] | the decapod *charge*: the signed circulation of single arrows round a loop that encloses a hole, zero when the inside can be filled without defects | a law per ribbon; a balance with open ends; an energy bound |
| Socolar, Lubensky and Steinhardt, Phys. Rev. B 34, 3345 (1986) [read] | a mismatch annihilates only with one on the same Ammann line | signs counted per line; the value from the cell; walls |

Reading by the References thread, 25 December 2026 (brain map note 25). The forced count of
two mismatches per Fibonacci cell is prior art (Entin-Wohlman et al. 1988, abstract only,
paywalled; Kleman 2013 parts I and II, read) and must be cited, not claimed. Kleman has the
opposite signs of the two mismatches of a flip, but no signed count along a line and no
balance law. The decapod charge of Socolar is the nearest idea and must be cited: it is a
charge of a hole, read on a loop round it, where the charge here is a charge of a ribbon,
read along it. Against all sources read, the balance law per ribbon with open ends
(Theorem 2), the closed formula (Theorem 4) and the bound with pores and pins (Theorem 5)
were not found. Xie and Han (arXiv 2612.38759) use no matching-rule energy; arXiv
2603.13553 never counts violations. Still to read before writing a paper: Grunbaum and
Shephard on holes in Penrose tilings (no online copy at AUB), Frenkel, Henley and Siggia,
Phys. Rev. B 34, 3649 (1986), Misirpashaev (1995), and Entin-Wohlman et al. in full.
