# M1 research note: the tiling as integers, and the flip as a lattice move

10 December 2026. Milestone M1 of the master plan (rev 158), "Geometry core". Written in the four rounds the plan asks
for. Rounds 1 and 2 came first; the counts of Round 3 were made with a first version of the code, which
the plan allows ("compared with the existing code and with the prototype"); the design page and the
tests were fixed after this note. Marks: **[R]** read on the page for this note,
**[N]** taken from the brain-map notes of the References thread (`/mnt/project-files/brain-map/`),
**[C]** counted or computed here (script or test named), **[I]** my inference.

Sources opened again for this note: de Bruijn 1981 part 1, Secs. 3 to 6 (text); Tang and Jaric 1990,
pp. 4528, 4537, 4538 and the Appendix pp. 4543 to 4544 (page images); brain-map notes 01, 03, 04, 07,
10 and the README; the M0 record and audit list; `penrose_lift.py`, `flip_engine.py`, the reference
JSON. Not reopened: Levine and Steinhardt, Socolar and Steinhardt (their statements are taken from
note 04 and marked [N]).

## Round 1. Foundations: definitions and one notation

**Grid and labels.** de Bruijn's pentagrid is five families of parallel lines,
`Re(z zeta^-j) + gamma_j` = integer, `zeta = exp(2 pi i/5)` (his Eq. 4.2). Every point z gets five
integers `K_j(z) = ceil(Re(z zeta^-j) + gamma_j)` (Eq. 4.3). They are constant inside a mesh of the
grid. At the crossing of a line of family r with a line of family s the label takes four values,
`K + eps1 e_r + eps2 e_s` with eps = 0 or 1 (Eq. 4.5): the four corners of a rhombus. The vertex set of
the tiling is `sum_j K_j(z) zeta^j` (Eq. 5.2). [R]

So a vertex is a point of Z^5, a tile is a unit square face of Z^5 (lowest corner plus two directions),
and the picture is the projection `n -> sum n_j e_j`. This is the whole state. [I, the design choice]

**Index.** With `sum gamma_j = 0`, `sum K_j` takes only the values 1, 2, 3, 4, and it rises by one along
every edge in a direction `+zeta^j` (Sec. 5). A thick rhombus has index 1 and 3 (or 2 and 4) at its
72 degree corners, a thin one at its 144 degree corners. [R]

**Arrows from the index.** Edges ending at an index 1 or 4 vertex carry the double arrow, pointing to
that vertex. Edges between index 2 and 3 carry the single arrow. (The printed sentence on p. 46 says
"1 to 2" for red; the proof on p. 47 uses 2 and 3.) Lemma before Theorem 5.1: at a single-arrow edge PQ
the two rhombi have angles at P that are both acute or both obtuse. [R] This gives a test for a reversed
single-arrow pair that needs no arrows at all: the two tiles on a 2-3 edge disagree. [N, note 01]

**Any shift of all five labels by (1,1,1,1,1)** moves no projected point and changes the index by 5
(Tang and Jaric p. 4528: indexing "unique mod (1,1,1,1,1)"). [R] So positions can never tell which lift
is meant; only the integers can.

**Which class of tiling.** The grid gives a Penrose tiling only when the shifts add up to an integer
(de Bruijn Sec. 5 uses zero; Socolar and Steinhardt 1986, Theorem 4.1). [N, note 04]

**Perpendicular space.** Tang and Jaric Eqs. 2.9 and 2.10 (basis vectors: Eqs. 2.3 and 2.10): `h = sum n_a e_perp_a`, `h_z = sum n_a`, with
`e_par_a = (cos 2 pi a/5, sin 2 pi a/5)`, `e_perp_a = (cos 4 pi a/5, sin 4 pi a/5)`, no prefactor. [N,
checked against p. 4528 where the same vectors appear in Eqs. 2.17 to 2.21]

**Periodic cells** (Tang and Jaric Sec. VI B, read on the page): the grid is the trace of the lattice
planes `n_a = const` on the plane spanned by `M1 = (P, 0, -P, -Q, Q)` and `M2 = (0, P, Q, -Q, -P)`
(Eq. 6.3). That plane is normal to (1,1,1,1,1), so the index has no drift. "Once the grid lines are
given, standard methods can be used to construct the tiling (see Ref. 24)", Ref. 24 being de Bruijn.
Cell vectors Eq. 6.4, strain Eq. 6.6, `P = F_k, Q = F_(k-1)` (6.7), `N_k = F_(2k+1) + 2 F_(2k)` (6.9):
76, 199, 521, 1364, 3571 for k = 4 to 8. Appendix (p. 4543): with the shifts adding to zero "or any
other integral value" the number of non-empty `h_z` sections is four. [R]
Taking `ceil` on this plane gives a proper tiling because the grid crosses the same way round as the
star: sign(u_a v_b - u_b v_a) = sign(e_a x e_b) for every pair of families when P > Q > 0 (checked pair
by pair; confirmed by the References thread). That the two mismatches do not depend on the shifts is
supported by the last two paragraphs of the Appendix (p. 4545, as read by the References thread):
shifting the window does not change the number of points in the parallelograms.

**The flip in lattice terms.** [I, from the above; confirmed in Round 3] A vertex c where exactly three
tiles meet and close up has three edges, in three different families i, j, k, leaving in directions
`s_i e_i, s_j e_j, s_k e_k` (s = +1 or -1). The three tiles are the three faces at c of the unit cube
spanned by those edges. The flip replaces them by the three faces at the opposite corner:

- new centre `c' = c + s_i e_i + s_j e_j + s_k e_k`;
- the tile with families (i, j) moves by `s_k e_k`, and likewise for the other two;
- nothing else changes. The hexagon outline, the six outline vertices, the number of tiles of each of
  the ten orientations and every label outside the hexagon stay as they are.

The index of the centre changes by `s_i + s_j + s_k`, which is +1 or -1 (long hexagon, two thick and one
thin) or +3 or -3 (short hexagon, two thin and one thick, whose three edges all point the same way).
So a long hexagon can never leave the four levels and a short one stays inside only as 1 <-> 4.

Fixed notation for the project:

| Symbol | Meaning |
| --- | --- |
| n = (n0..n4) | a vertex, a point of Z^5 |
| (base, i, j), i < j | a tile: lowest corner and two edge families (its face key) |
| serial | the tile's permanent number |
| index(n) = sum(n) + offset | 1..4 in a four-level tiling; offset is fixed once per tiling |
| e_par_a = (cos 2 pi a/5, -sin 2 pi a/5) | physical basis (as in `penrose_lift.py`; y mirrored against Tang and Jaric) |
| e_perp_a = (cos 4 pi a/5, -sin 4 pi a/5) | perpendicular basis, mirrored the same way, unit vectors |
| u, v | integer period vectors of a periodic cell |

## Round 2. How it was actually done

| Paper | State | Move | Boundaries | Index rule |
| --- | --- | --- | --- | --- |
| Tang and Jaric 1990 | vertices with 5D labels; arrows follow from the index in the four-vertex model | pick one of the N vertices at random; "solid circles indicate vertices which identify the corresponding cluster" (Fig. 12); flip with min(1, exp(-beta dE)); sweep = N picks | rhombic periodic cells from Eq. 6.3 | h_z kept in 1..4 (Sec. III A; the "by convention" of Sec. VI D refers to the infinite SD and DD energies); for the binary tiling they restrict to three values (p. 4538) |
| Strandburg and Dressel 1990 | not given | hexagon flip, selection not given | periodic, 94 to 1686 tiles, construction not given | none; index multiple of 5 linked to double-arrow violations [N] |
| Old engine of this project | polygons with decimals; labels attached later (`penrose_lift.py`) | three-tile cluster from a list; ids reassigned to the nearest new centre | fixed outline, 223 rim tiles pinned | none |
| 9 December prototype | integer vertices, Python dictionaries | vertex flip | fixed outline | none (transported arrows) |

Published numbers M1 is compared with: tile counts 76, 199, 521, 1364, 3571; 47 thick and 29 thin in the
76 cell [C from the ten orientation counts]; exactly two reversed single arrows per cell [C by the
Master plan thread from Eqs. 3.3 and 6.6; the paper says "two or more"]; vertex frequencies of the
ideal tiling (Steurer and Deloudi Fig. 1.7 [N, note 07]); flippable fraction 0.5279 [N, notes 07, 08].

## Round 3. Our own case, by hand and against the code

**3.1 One flip by hand.** Centre c = (0,0,0,0,0), edges `+e0, -e1, -e4`. In units of 36 degrees the
three angles are 3 (between +e0 and -e4), 4 (between -e1 and -e4) and 3: sum 10, a closed long hexagon.
Tiles: (0,1) with base (0,-1,0,0,0); (0,4) with base (0,0,0,0,-1); (1,4) with base (0,-1,0,0,-1).
Flip: c' = (1,-1,0,0,-1); tile (0,1) moves by -e4 to base (0,-1,0,0,-1); tile (0,4) moves by -e1 to
(0,-1,0,0,-1); tile (1,4) moves by +e0 to (1,-1,0,0,-1). Index of the centre drops by one.
This is `test_hand_example_flip_and_inverse`.

**3.2 The reference tiling (4,406 tiles) in the new representation.** [C, `tests/m1`]

- 4,582 vertices, 8,987 edges, 8,637 of them shared: 4,331 between index 2 and 3, 2,165 between 1 and 2,
  2,141 between 3 and 4. Zero reversed single arrows. Same as 9 December.
- Label sums run from -5 to -2. The index is therefore sum + 6. This cannot be produced by shifting the
  labels by (1,1,1,1,1), which changes the sum by 5, so the offset is stored as its own integer.
  (The generator uses floor where de Bruijn uses ceil, and offsets that add to 1 instead of 0.)
  The five offsets in the file add to exactly 1.0: integer, as the Penrose class requires.
- 2,258 closed three-fold vertices: 1,634 long (centre index 2 or 3) and 624 short (centre 1 or 4);
  77 tiles in no hexagon; 2,142 flippable with the 223 pinned rim tiles. One flip from the perfect
  tiling makes 2 reversed single arrows (2,205 vertices) or 1 at the rim (53). All as recorded in M0.
- Eight vertex types, counted over the 4,232 closed vertices, against Steurer and Deloudi:
  D 0.386 (0.382), J 0.235 (0.236), Q 0.147 (0.146), K 0.088 (0.090), S 0.039 (0.040),
  S3 0.056 (0.056), S4 0.033 (0.034), S5 0.015 (0.015). No vertex of any other type.

**3.3 The forbidden flip, tested on disordered states.** Open point 2 of the brain map was an inference:
only a short hexagon whose centre has index 2 or 3 must be refused. After 80,000 random picks with the
rule on, every three-fold closed vertex was classified: the move is refused exactly when the hexagon is
short and its centre has index 2 or 3, with no exception (`test_four_level_rule_and_hook`). [C]

**3.6 Why the rule has this form** (argument from the review of M1, checked on hand-written stars in
`test_four_level_rule_on_stars_written_by_hand`). In a long hexagon the three edges at the centre do
not all point the same way, so the six outline vertices already span four consecutive index values;
the centre sits on one of the two middle values and the flip moves it to the other: 2 <-> 3, never
out. In a short hexagon the three edges all point the same way, so the outline alternates between two
values j and j+1 and the centre jumps by three, between j-1 and j+2. That stays inside four levels
only for j = 2, centre 1 <-> 4. A short hexagon with centre 2 or 3 would land on 5 or 0.

**3.4 Periodic cells.** Built for (P, Q) = (1,1), (2,1), (3,2), (5,3), (8,5), (13,8), (21,13): 11, 29,
76, 199, 521, 1,364, 3,571 tiles. In every cell: vertices = tiles, edges = 2 x tiles, four index
values, exactly 2 reversed single arrows, the ten orientation counts equal `|u_a v_b - u_b v_a|`, no
tile meets its own image (so the 11- and 29-tile cells are sound, which was still unchecked). Three
different sets of shifts give the same counts and the same two mismatches for the 76 cell. [C]

**3.5 Disagreements found.**

1. The existing files store the *highest* corner of a face (`lattice_coords`); the core stores the
   lowest. The converter handles it; nothing is wrong, the convention is now written down.
2. The old engine gives the three new rhombi to the three tile ids by nearest centre. The core keeps a
   tile's two families (its shape and orientation) with its serial number. After a flip the same face
   can therefore have a different id in the two engines. They are compared as sets of faces.
3. The old engine has no index rule. In the comparison run it took vertices outside the four levels
   (2 after 500 random flips, 87 after 3,000). This is audit item B1 seen from the
   other side: `phason_strain.py` searched label sums in two values only, and the engine can leave them.
4. Baake and Grimm (p. 184) say every rhombus of a Penrose tiling lies in at least one hexagon. With
   the default shifts, one tile lies in none in the cells of 29, 76, 199 and 521 tiles. Not a
   contradiction: these cells are not Penrose tilings. Corrected after the References cross-check
   (brain-map/11): the count depends on the shifts, not on the cell. Over random regular shifts the 76
   cell has 0, 1 or 2 such tiles and 38 to 41 hexagons, always with exactly 2 reversed single arrows.
   It is a property of the particular lowest-energy tiling, and no test fixes it.
5. The 11-tile cell has only nine of the ten orientations: with P = Q families 2 and 4 are parallel.

## Round 4. Challenge

Fresh search, 10 December (two queries, titles and abstracts only, nothing read in full):
Widom, Destainville, Mosseri and Bailly, "Random tilings of high symmetry II" (arXiv cond-mat/0310515):
Monte Carlo of rhombus tilings with fixed boundaries; Desoutter and Destainville, "Flip dynamics in
three-dimensional random tilings" (cond-mat/0406728; J. Phys. A 38, 17 (2005)); Bodini, Fernique, Rao
and Remila, "Distances on rhombus tilings" (arXiv 0911.2804). (Author lists corrected after the review
of M1. The paper already in the plan is a different one: Bodini, Fernique and Regnault,
"Crystallization by stochastic flips", J. Phys.: Conf. Ser. 226, 012022 (2010).) A page of M. Widom's group offering
"Monte Carlo simulation of random Penrose tilings" software exists but could not be opened from here.
None of these was found to contradict the lattice statement of the flip. They are candidates for the M4
reading (ergodicity, flip distances), not read here.

Second reading of this note, looking only for errors:

- The statement "three tiles that close up are three faces of one cube" needs the three edge families
  to be different. Two edges of one family at c would be opposite, and the tile between them would be
  flat. The code does not assume it: it checks that the three tiles name exactly three families with
  consistent directions, and reports anything else as "open".
- The single-arrow test uses the index, so it means something only inside the four levels. The
  function says so and M3 owns the energy.
- The speed comparison is against a figure recorded on 9 December (0.54 to 0.64 s per proposal with the
  old energy). The geometry-only time of the old engine was measured again here (exit-test log).

Corrections after the review of M1 (10 December, `/mnt/project-files/m1/fixes-from-m1-review.md`):
the index offset of a loaded file is taken from how the file was generated (offset 5 + S for the
project's generator with grid offsets adding to S), not from the vertices present; a tile marked
`flippable = false` is pinned; imported tilings are checked for overlap (two tiles on the same side of
an edge) and for a single ring of tiles round every closed vertex; public calls accept any periodic
image of a vertex. Found by the Master plan thread and kept for M2 and M4: the window coordinate of a
vertex is h plus the projection of the generator's grid offsets (which therefore stay in the state's
metadata), and six flips on the 11-tile cell return the starting tiling shifted by a vector that is
not a period, so listings must be made up to such shifts.

**Still open, not blocking M1:**

1. The model choice step of the plan (pilot at beta = 1 on the 76 and 199 cells, decision page) has not
   been run as its own step. M1 builds everything the proposed outcome needs (periodic cells, index
   rule, arrow slot, rule hook), and nothing that a different choice would have to undo.
2. Whether flips connect all four-level tilings of a periodic cell (M4, by listing the 29-tile cell).
3. What a reversed arrow costs on an open edge of a fixed outline (M3). The 53 rim flips of cost 1 are a
   convention of the counting tool, not of a published model.
4. Whether cells built from different shifts belong to one flip-connected set (M4).
5. How the live lab talks to this core (stage L1 has its own research step).
