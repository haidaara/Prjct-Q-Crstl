# M3 research note: the matching-rule energy (10 December 2026)

Method: brain map first (`/mnt/project-files/brain-map`, notes 01, 02, 04, 08, 09, 12, 13, 14), pages reopened
only where the notes did not settle a point. Marks: [R] read on the page for this note, [B] taken from a
brain-map note (read there by the References thread), [C] computed or proven here, [I] my inference or choice.

Reopened for M3: Tang and Jaric, PRB 41, 4524 (1990), Sec. IV and V A-B, journal pp. 4532-4535 (worms, the
motion of an unmatched pair, the two kinds of unmatched single pair), text layer only, prose passages.

The note is written so that Sections 1 to 6 can become the thesis section "The energy model".

## 1. Definitions and notation

- [B] Every rhombus carries two double arrows and two single arrows (Tang-Jaric Fig. 1a; de Bruijn 1981,
  Fig. 1). Thick tile: the double arrows lie on the two edges at one 72-degree corner and point to it; the single
  arrows lie on the edges at the opposite 72-degree corner and point away from it. Thin tile: the double arrows
  meet at a 144-degree corner; the single arrows point into the opposite 144-degree corner. In both tiles a
  single arrow points to the end of its edge where its own tile is obtuse (note 14, read at 900 and 1500 dpi).
- [B] Tang-Jaric Eq. 2.1 (p. 4526). An edge shared by two tiles carries two arrows, one from each tile. Six
  states: (SS)+, (DD)+, (SD)+, (SS)-, (DD)-, (SD)-, "+" meaning parallel. Bond energy 0 for (SS)+ and (DD)+,
  eps_SS for (SS)-, eps_DD for (DD)-, eps_SD for both (SD)+ and (SD)-. Eq. 2.2: E = sum over bonds. All three
  energies positive.
- Names used in the code and in this project: **single** = (SS)-, **double** = (DD)-, **mixed** = (SD)+-.
  Double arrows are the ones on edges that end at a vertex of index 1 or 4 (the 9 December prototype had the two
  names swapped).
- [B] Four-vertex model (Tang-Jaric Sec. III A, p. 4530): the index h_z = sum of the five integers is restricted
  to four consecutive values, 1 to 4; it is the model of Eq. 2.1 at eps_DD = eps_SD = infinity. Corners of a
  rhombus have index (1,2,2,3) or (2,3,3,4); double arrows sit on edges linked to an index-1 or index-4 vertex
  and point to it; conversely any tiling with all double arrows matched is a four-vertex tiling. Simulated with
  eps_SS = 1 (Sec. VI D): "only unmatched single arrows are allowed at any T".
- [B] de Bruijn 1981, lemma before Theorem 5.1: at an edge between an index-2 and an index-3 vertex the two
  rhombi must both be acute or both be obtuse at the same end. This is the arrow-free form of "the two single
  arrows agree", and it is the definition all counts of this project share.
- One tile, one bit [C, as in M2]: the corner where the double arrows meet (the apex) is the lowest corner in
  Z^5 (bit 0) or the highest (bit 1). From the index: lowest corner of index 1 gives bit 0, index 2 gives bit 1.

## 2. How the published simulations chose the energy

| | Tang and Jaric 1990 (four-vertex) | Strandburg and Dressel 1990 | Transported arrows (Bodini, Fernique, Regnault; our reading, 9 December prototype) | This project, benchmark |
|---|---|---|---|---|
| single (SS)- | 1 | 1 | 1 | 1 |
| double (DD)- | infinite | 1 (also run at infinity and at 0) | 1 | infinite |
| mixed (SD) | infinite | said not to occur | 1 | infinite |
| arrows | read from the index after every flip | "from the tiling", rule not given | carried by the tile | read from the index |
| first flip from perfect | 2 | 2 ("two single-arrow matching violations") | 5 to 8 | 2 |
| boundaries | periodic cells, 76 to 3,571 tiles, 2 forced mismatches | periodic cells, 94 to 1,686 tiles, 4 forced | fixed outline | periodic cells; fixed outline for obstacle work |
| open edges | none exist | none exist | not counted | cost nothing |

Sources: [B] note 01 for the first two columns. Third column: [B] Bodini, Fernique and Regnault,
"Quasicrystallization by stochastic flips" (HAL hal-00436517; read in full by the References thread, note 17):
a decoration is a function on the tile boundary, a flip translates the tiles so the decoration travels with
them (their footnote 1 names Penrose arrows), E = number of mismatches, fixed boundary. The paper does not say
how a mismatch is counted and has no Penrose numbers; counting one per bad shared edge with the three kinds of
Eq. 2.1 is our reading [I], and the first-flip costs are our own counts with nothing published to compare with.
[C] First-flip counts: Section 7. [B] Strandburg and Dressel report that with eps_d = infinity the low-temperature energy, the first
specific-heat peak and the h fluctuations are unchanged: below T of about 1 the two 1990 models are the same
model in practice, which is one more reason to take the four-vertex model as the common ground.

[B] Why two scales (Ingersent, in DiVincenzo-Steinhardt ch. 7, pp. 219-222; note 08): matching rules at T > 0
need allowed configurations within an energy eps_1 and disallowed ones above eps_2 much larger than eps_1. The
four-vertex model is that picture with eps_1 = 1 (single pairs) and eps_2 = infinity (double and mixed).

## 3. Decisions of M3

1. **Benchmark energy** = number of reversed single-arrow pairs on shared edges, arrows read from the vertex
   index; double and mixed pairs have infinite weight. This is Tang-Jaric's four-vertex model with eps_SS = 1,
   the model haidar approved on 10 December. In the code: `MatchingRuleEnergy.four_level()`.
2. **The three weights stay in the interface** (`MatchingRuleEnergy(e_single, e_double, e_mixed, source)`), as
   Eq. 2.1 has them. With `source="stored"` the arrow bit travels with the tile and all three kinds occur
   (the second model). With unit weights this is the 9 December prototype. No paper gives finite values of
   eps_DD or eps_SD for a simulation, so none is recommended here.
3. **A state outside the model gets no number.** With index arrows the counter first checks that every vertex
   index is 1 to 4 with the stored offset; otherwise it raises `OutsideModel`. A move that would create a pair
   of infinite weight, or a tile without a decoration, costs +infinity. Nothing is clipped or repaired.
4. **Open edges cost nothing**, at the outer rim and at a pore wall alike. Every result carries the sentence
   "shared edges only; open edges (rim, pore) cost nothing". Reasons in Section 5.
5. **The change of a flip** is computed from the twelve edges of the small cube without touching the state
   (`flip_cost`). In the four-level model it reduces to two edges (Section 4, `four_level_delta`), which M4 can use.
6. **The old energy** is retired. `LegacyEnergy` (src/energy/legacy_adapter.py) calls it through the same two
   methods, only to reproduce the Zenodo v1 numbers: 705.187278569 on the reference (M0 record 705.18727857).
   Both were removed from `main` on 25 December 2026; commit 181eaa0 is the last one that has them.

## 4. The two-edge rule: why a flip changes the energy by -2, 0 or +2 [C]

The plan listed this as "counted, not proven". Here is a proof for the four-level model. It needs only the
angles of the tiles and de Bruijn's lemma.

**Setting.** A vertex c where exactly three tiles meet and close up. Their edges at c run along s_a e_a, s_b e_b,
s_m e_m (three families, signs +1 or -1). The hexagon has six outline vertices: three *near* ones, c + s_x e_x,
and three *far* ones, c + s_x e_x + s_y e_y. The flip moves the centre to c' = c + s_a e_a + s_b e_b + s_m e_m;
afterwards the far vertices are the ones joined to the centre. Angles are in units of 36 degrees; theta_xy is the
angle at c of the tile with families x and y, and the three add up to 10.

**Step 1: the angles of the hexagon.** At a far vertex one tile ends, with the angle it has at c (opposite
corners of a rhombus): theta_xy. At the near vertex c + s_x e_x two tiles meet, each with the supplement of its
angle at c: (5 - theta_xy) + (5 - theta_xz) = theta_yz. A long hexagon (two thick, one thin) has 3, 3, 4 at the
centre, so all six outline angles are obtuse. A short hexagon (two thin, one thick) has 4, 4, 2: four outline
angles are obtuse and two are acute, namely the far vertex of the thick tile and the near vertex opposite to it.

**Step 2: one outline edge.** Take the outline edge from a near vertex P to a far vertex Q. Before the flip its
inside tile is the single tile that ends at Q, so its angle at P is 5 - theta(Q). After the flip the inside tile
is the single tile that ends at P, with angle theta(P) there. The inside tile therefore changes between acute
and obtuse at P exactly when theta(P) and theta(Q) are alike (both obtuse or both acute). The outside tile
does not move and the indices of P and Q do not change. (Assumed here: the tile on the outside of an outline
edge is not one of the three hexagon tiles. On a periodic cell so small that a hexagon touches its own image this
can fail; the core refuses cells where a tile meets its own image, and the rule was counted on every flip of the
11- and 29-tile cells, by this code and by the References thread's own listing.) By de Bruijn's lemma a single-arrow pair is bad exactly
when its two tiles differ at one end. So: **a single-arrow outline edge turns over (bad to good or good to bad)
exactly when the hexagon's angles at its two ends are alike.**

**Step 3: long hexagon.** Its three edges at the centre cannot all have one sign (the angles 3, 3, 4 need two
pairs of opposite signs), so the outline spans four index values, centre - 1 to centre + 2 or centre - 2 to
centre + 1. With only the values 1 to 4 allowed, the centre has index 2 or 3; at index 1 or 4 an outline vertex
would need index 0 or 5. Say the centre has index 2 and moves to 3; the other case is its mirror. The centre moves from
index 2 to 3, so two signs are + (families a, b) and one is - (family m). Near vertices have index 3, 3, 1 and
far vertices 4, 2, 2. The outline edges between index 2 and 3 are the two edges of family m that start at
c + e_a and c + e_b; the other four are double-arrow edges. All outline angles are obtuse, so both single-arrow
edges turn over. The inner edges: before the flip two of them join the centre (index 2) to an index-3 vertex.
All three tiles are obtuse at the centre, so these pairs are matched. After the flip the same holds at c'. So
the inner edges never count. Which family is m: tiles at c with equal signs span 72 or 144 degrees, with opposite
signs 108 or 36; the angles 3, 3, 4 force the thin tile to be the one of a and b, and the two thick tiles share m.

**Step 4: short hexagon** (allowed only with centre index 1 or 4, the forbidden-flip rule of M1). Its angles
4, 4, 2 at the centre are all between edges of equal sign, so the three signs are equal: all + at index 1, all -
at index 4 (the other choice would put the near vertices at index 0 or 5). All outline
vertices have index 2 or 3, alternating, so all six outline edges are single-arrow edges, and all inner edges
are double-arrow edges before and after (always matched in the four-level model). By Step 2 an outline edge
turns over only if both its ends are obtuse. Going round, with (a, b) the thick tile and t the third family:
the only two edges with two obtuse ends are the edges of family t that start at c + s_a e_a and c + s_b e_b.
Here t is the family shared by the two thin tiles.

**Result (the two-edge rule).** In the four-level model a flip changes the state of exactly two edges: with m
the family shared by the two like tiles of the hexagon (the two thick tiles of a long one, the two thin tiles of
a short one) and a, b the other two families, they are the edges that leave c + s_a e_a and c + s_b e_b along
s_m e_m. They are opposite sides of the hexagon: the two edges through which the ribbon of family m enters and
leaves it. Each of them, if it is shared by two tiles, turns over; if it is open, it counts nothing.

**Consequences.**
- On a periodic cell, and anywhere away from open edges, the energy changes by -2, 0 or +2, and only the count
  of one edge family changes. With the proven parity (0,0,1,0,1) of the five family counts (plan, exit test of M3;
  Tang-Jaric Eq. 3.1) both tests of the plan are now theorems: an odd energy, or a step other than -2, 0, +2,
  in a periodic run is a program error.
- From a state without mismatches a flip costs exactly 2 in the bulk, 1 if one of the two edges is open, 0 if
  both are. This is the counted "2 x 2,205, 1 x 53" of 9 December.
- [R] Tang-Jaric state the special case for a perfect worm (p. 4532): "The two sides of each hexagon in a worm
  are symmetrically decorated with arrows, thus flipping one or more hexagons ... does not create (or destroy)
  unmatched arrow pairs on the two sides of the worm", and (p. 4533) each (SS)- bond "can be moved independently
  to any other shared edge of two hexagons in the same worm". [B] Ingersent (ch. 7, pp. 213-214, Fig. 6): a flip
  "alters the marking of two exterior edges of the hexagon - those connecting the hexagon to other tiles in the
  same worm". The rule above is the same fact, shown for every state of the four-level model, ordered or not,
  with the two edges named and the short hexagon included. The References cross-check (brain-map/16) confirms
that the sources state it for worms of a Penrose tiling only. It is their observation, proven in general: the
index values round a hexagon that can flip, and so its arrows, are the same in every state. It should be
presented that way, not as a new result; no full literature search was made.
- [B] Jeong and Steinhardt 1993: one worm is like a chain of spins. The rule makes this exact for any state:
  an edge of family m between two tiles of a ribbon is a link of the chain; a flip turns over two links that are
  neighbours along the ribbon (they are the entry and exit of one hexagon). Two walls are made (+2), one wall
  moves (0), or two walls meet and vanish (-2).
- The unexplained count of 9 December (two neighbouring hexagons across a single-arrow edge: long-short stays at
  2 in 1,172 pairs and goes to 4 in 730) follows at once: the energy stays at 2 exactly when the shared edge is a
  worm edge of both hexagons. `scripts/m3/second_flip_table.py` reproduces 1,172 and 730 (and 229, 443, 2,135,
  half of the ordered counts 458, 886, 4,270) with zero wrong predictions on 4,817 pairs.

Tested, not only proven: on every flip of the exit test the edges that `flip_cost` (twelve edges, no rule built
in) reports as created or healed are exactly the two predicted ones (about 60,000 flips on cells of 11 to 3,571
tiles), and the energies carried by the rule through all 116,656 flips between the 13,888 states of the 29-tile
cell never disagree with one another.

## 5. Open edges at a rim or a pore

What the sources say:
- [B] Both 1990 simulations use periodic cells; no open edge exists there, so neither paper defines one.
- [B] Wang et al. 2025: the pore in their simulation is a body of frozen, liquid-like particles (note 13,
  point 4). Such a wall imposes no matching rule on the crystal beside it.
- [B] Socolar's growth rules (ch. 8; note 08): the arrows on surface edges decide where a tile may attach; they
  are not given an energy.
- [B] Ingersent's footnote h: breaking the edge-to-edge packing is a separate, much larger energy scale than a
  mismatch; a tile model keeps it out of the Hamiltonian.

[I] Decision: an open edge carries one arrow and no pair, and costs nothing. No source supports a surface term,
so none is built. If a later reading supplies one, `open_edge_census` lists the open edges by place and arrow
kind (reference: 150 single and 200 double on the rim; stored pore file: 106 and 116 on the pore walls).
An obstacle that does impose the rule on its neighbours is a different object: tiles that are present and
pinned. M7 can compare the two.

What follows from the decision [C] (exit test, lines 1-2 and 11):
- A pore cut out of the perfect tiling leaves energy 0 (five pore shapes, 15 to 558 tiles).
- A flip costs the number of its two worm edges that are shared. Next to a pore wall: 1 (5, 8, 13, 24 and 39
  flips for the five pores) and once 0 (245-tile pore: a hexagon with both worm edges on the wall).
- So a pore wall, like the free rim, is a place where a single mismatch can be made for 1 and can leave again.
  A mismatch that walks along its ribbon into a pore is gone.
- **Energy 0 does not mean "the perfect tiling" when there are open edges.** The counts that follow are lower
  bounds: they list only the states reached without passing energy 2 (the Independent review searched 80,000
  states through energy 2 on the free rim and found no third one, without exhausting the search). From the perfect 4,406-tile patch
  with the rim free there is a second state of energy 0, reached through states of energy 1: a chain of
  flips that starts at one open rim edge and ends at another (24 tiles moved). With the 245-tile pore there are 4 such states (3, 24 and 27
  tiles moved). Tang-Jaric p. 4532 describes the first kind: Penrose tilings are brought to one another by
  flips of worms that run across the system. Are they legal Penrose patches? "All shared edges matched" does not
  show it, so each state was put through the M2 window test (`logs/zero_energy_states.log`): the 24-tile state
  lies strictly inside one window (excess -0.0041, the perfect patch -0.0091), a piece of a grid tiling. The
  3-tile state, the single free flip on the pore wall, does not (excess +0.276), and neither does the 27-tile
  state that contains it. So a pore can hide a state with every shared edge matched that is not a piece of any
  Penrose tiling: the mismatch sits inside the hole (compare Socolar's decapod, note 08). For M6 and M7: "healed" is
  "energy 0", not "identical to the reference"; overlap with the reference is not the test (the same was found
  on the periodic cells in the pilot).
- So with pores "energy 0" and "piece of a Penrose tiling" are two different tests, and M7 should report both
  (energy and window excess).
- [B] Joseph and Elser 1997, Eq. 1, has a cohesion term per covered angle. A flip keeps the covered region, so
  the term is constant here; it matters only where tiles attach (M8b, M9).
- Odd energies and steps of -1 and +1 occur only through open edges.

## 6. The explicit-arrow cross-check

The energy is counted by four routes that share only de Bruijn's lemma and the picture of the arrows:
1. this module: one bit per tile, arrows from the bit, pair by pair;
2. M2 `violations.violation_census` (written by another thread);
3. M1 `checks.single_arrow_violations`: no arrows, acute or obtuse at the index-2 end;
4. `scripts/m3/common.drawn_arrows`: arrows drawn on every tile from the papers' words (double arrow to the
   index-1 or index-4 end; single arrow to the end where the tile, measured on the projected picture, is obtuse),
   compared as vectors in the plane, each tile at its own stored place.

They agree edge by edge on 9,700 disordered states of periodic cells (2.2 million shared edges, across the seam),
180 states with a rim and pores, and (routes 1 and 2, stored arrows, three weights) 1,800 states with random
arrow bits.

## 7. Numbers [C]

- Reference, fixed outline: energy 0; 8,637 shared and 350 open edges; 2,258 possible flips cost 2 (2,205) or 1
  (53); none costs 0 or less. With the pins of the stored file: 2,142 flips, all cost 2.
- Transported arrows, first flip from the perfect tiling: 6 mixed edges plus 2 reversed pairs, which are double
  pairs in a long hexagon (1,549) and single pairs in a short one (593); at the rim up to three mixed edges are
  open. Cost 8 x 2,142, 7 x 51, 6 x 43, 5 x 22 (the 9 December counts). With infinite double and mixed weights
  every one of these flips is refused: transported arrows need finite weights or the tile-turning move.
- Legacy energy: falls in 9 of 12 random single flips from the perfect tiling (the M0 finding, again).
- Periodic cells 11 to 3,571 tiles: generated state has energy 2, family counts odd in families 2 and 4.
  29-tile cell listed in full by flips with the energy carried by the two-edge rule: 13,888 states, levels
  32, 356, 1478, 3038, 3706, 2916, 1626, 618, 110, 8 (energies 2 to 20), 116,656 flips, no disagreement;
  exact mean energies 6.561196, 4.248673, 2.387839 at beta 0.5, 1, 2 (the fixtures of periodic-cells).
- Speed, pure Python: twelve-edge change 61 microseconds, two-edge rule 7 microseconds, full recount of 521 tiles
  0.9 ms.

## 8. Limits and open points

- A matching-rule energy is the simplest model whose ground state is a Penrose tiling. It is not a model of an
  alloy. [B] Henley: such models are "primarily mathematical" in interest. [B] Lim, Mihalkovic and Henley (2008)
  find 80 meV for one violated edge in a model Al-Co system, which would make one temperature unit about 930 K;
  that is a scale, not a calibration.
- The exit test line "every single flip raises the energy" is a statement about single flips. Section 5 shows
  that with open edges the perfect tiling is a ground state but not the only one.
- "Lowest energy is 2" on a periodic cell: proven as a lower bound for all seven cells; shown to be reached by
  the generated state; shown to be the minimum over all states on the 11- and 29-tile cells by listing.
- Strandburg and Dressel's model cannot be rebuilt from the paper (no arrow rule, no cell construction); it has
  no preset here.
- The vertex-atlas energy (Ingersent Eq. 5; note 08 point 4) is a second legitimate matching-rule energy and the
  natural one for attachment growth. Not built; it belongs to M8b if that route is taken.
- The tile-turning move of the full decorated model (Tang-Jaric p. 4537) has its energy change here
  (`turn_delta`), but no sampler uses it yet.
- Not reopened on the page image for this note: Strandburg-Dressel, Jeong-Steinhardt 1993, Ingersent. Their
  statements above are quoted from notes 01, 08 and 13.
