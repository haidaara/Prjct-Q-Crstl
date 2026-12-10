# M2 research note: order measures (10 December 2026)

Method: brain map first (`/mnt/project-files/brain-map`, notes 01, 03, 04, 07, 08, 09, 11), pages reopened
only where a formula had to be coded. Marks: [R] read on the page for this note, [B] taken from a brain-map
note (read there by the References thread), [C] computed here, [I] my inference or definition.

Reopened on the page for M2: Tang and Jaric, PRB 41, 4524 (1990), pp. 4525-4529 (Eqs. 2.1 to 2.31, Fig. 1);
Jeong and Steinhardt, PRB 55, 3520 (1997), pp. 3522-3523 (definition of the C cluster, Fig. 3).

## 1. Coordinates, strain, the fluctuating coordinate

- [R] Tang-Jaric Eq. 2.8: r = a sum n_a e_par_a. Eq. 2.9: h = sum n_a e_perp_a, h_z = sum n_a. Eq. 2.10: unit
  vectors e_perp_a = (cos 4 pi a/5, sin 4 pi a/5). Eq. 2.11: E = a [<h r> - <h><r>] <r r>^-1 (a plane fit).
  Eq. 2.21: h~ = h - E r / a "denote fluctuations of the deBruijn surface from its average position".
- [B] The printed Eq. 6.6 has the opposite sign to Eqs. 6.4-6.5 (note 11). Not used.
- [C] On a periodic cell E = H R^-1 from the integer periods (R, H = images of u, v in the two planes).
  Closed form in the core's mirrored basis: E_11 = -(Q^2 + PQ - P^2)/(P tau + Q)^2, E_22 = tau E_11,
  E_12 = 0, E_21 = -2 sin 72 E_11. For the 76 cell: [[-0.02129, 0], [0.04049, -0.03444]], the References
  thread's numbers with the sign of E_21 turned by the mirror, as note 11 predicted.
- [C] h~ is a linear map T of the label, T e_a = e_perp_a - E e_par_a, with T u = T v = 0 and
  T (1,1,1,1,1) = 0. So h~ has one value per vertex of the torus, whichever image is stored (tested).
- [C] New identity used as a test: h is affine on every tile, with gradient G_ij fixed by the tile's two
  families. The area-weighted mean of G over a whole periodic cell equals H R^-1 to 1e-15 in every cell. It is
  Tang-Jaric's Eq. 2.14 (tile densities from strain) read backwards, and it shows directly why flips cannot
  change the strain: a flip keeps the three tiles of a hexagon.

## 2. Width

- [R] Eq. 2.30: <(1/N) sum |h - mean|^2> = ln N / (2 pi K) + const, both components together, against the number
  of tiles; the constant depends on the boundary. [B] K = 0.740 +/- 0.032 for the four-level model at infinite
  temperature (Table I), slope 0.2151.
- [C] Answer to the plan's question "the ideal width of a finite patch". For vertices filling the four windows
  uniformly, W2 = (2 + cos 72)/6 x (1 + tau^4)/(1 + tau^2) = 0.8354 (pentagons of circumradius 1 and tau, area
  weights 1 : tau^2 : tau^2 : 1). The reference patch gives 0.8322 and the cells 0.742 (11 tiles), 0.818,
  0.823, 0.833, 0.833, 0.835, 0.8354 (3,571 tiles); the lowest states of the 76 cell range from 0.820 to 0.837
  over 200 shift sets. The plan's sandbox number 0.83 is this value.
- [B] It is a mean square and it grows with size in a disordered tiling, so it is compared at equal size only.

## 3. Window

- [B] de Bruijn 1981 Theorem 8.1, Baake-Grimm Example 7.11 and p. 299 (note 07): a point is a vertex exactly when
  its perpendicular image lies in the pentagon of its index, V_k = image of {lambda in (0,1)^5, sum = k},
  shifted by the image of the grid shifts. [B] Tang-Jaric appendix: on a periodic cell the windows are strained
  pentagons and shifting them does not change the number of mismatches.
- [C] From n = ceil(x + gamma) on the plane of the periods: T n - T gamma = T lambda with lambda in [0,1)^5 and
  sum lambda = index. So the window coordinate of a generated cell is w = T n - T gamma and the windows are the
  hulls of the sums of k columns of T. Checked: 0 vertices outside in all seven cells and in 25 random shift
  sets. For the legacy files (floor convention) the phase is +T gamma: 0 of 4,582 outside, 629 without it,
  the count of the review of M1.
- Decision left open by the plan (rev 176: "may place the window where it leaves the fewest vertices outside").
  [C] Centring on the tiling's own mean is not exact for an ideal tiling: a finite ideal tiling samples its
  windows unevenly, and the lowest states of the cells then show 1, 1, 4, 1, 5, 14 vertices outside (29 to 3,571
  tiles). The position with the fewest outside is a hard search with no closed form. Chosen instead: the
  **minimax position**, where the worst vertex sticks out least. It is a linear programme with at most 20
  constraints (only the extreme vertex of each window edge matters), solved exactly, unchanged by a shift.
  Its value, the **window excess**, is negative exactly for tilings of a regular grid.
- [C] What the excess can and cannot say, from all 13,888 tilings of the 29-tile cell: 24 of the 32 lowest
  tilings have negative excess and no other tiling has. The References thread counted 24 grid tilings among
  the 32 by a different route. 4 more lowest tilings and 1,284 higher ones have excess exactly 0 (vertices on
  opposite window edges: a singular grid resolved in a mixed way); the last 4 lowest tilings have a vertex
  outside. So negative excess is sufficient for a lowest state and not necessary. The energy is the
  violation count, not the window.
- Both numbers are reported: outside share at the mean (the plain count for disordered states) and at the
  minimax position, and the excess. With the stored shifts only for open patches.

## 4. Shift of the whole tiling, and drift

- [B] Flips can move a periodic tiling by an integer vector that is not a period (review of M1).
- [C] Such a shift d adds the constant T d to every h~. Every measure of M2 is unchanged (tested with
  d = (0,0,1,0,-1) on a scrambled 199 cell) except the mean of h~, which moves by T d. That mean is the q = 0
  phason coordinate; it is reported as the drift. T maps the zero-sum integer vectors onto a lattice in the
  plane, so shifts move the mean by lattice steps; single flips move it by T(c' - c)/N.

## 5. Violations in three kinds

- [R] Tang-Jaric Fig. 1 and Eq. 2.1: on each bond two arrows; (SS)+ and (DD)+ matched at energy 0, (SS)- at
  eps_SS, (DD)- at eps_DD, (SD)+ and (SD)- at eps_SD.
- [B] Double arrows end at index 1 or 4 and point to it; single arrows join index 2 and 3; two tiles agree on a
  single arrow when both are acute or both obtuse at the same end (de Bruijn, Sec. 5 and the lemma before
  Theorem 5.1).
- [C] A tile's decoration is one bit: at which of its two like corners the double arrows meet. Index-derived:
  base index 1 gives the base, 2 gives the top corner. With the bit read from the index, double and mixed
  violations cannot occur and the single count is the four-level energy (equal to M1's counter on walks).
  With the bit carried by the tile through flips (the 9 December prototype), a flip from the perfect tiling
  costs 8: 6 mixed edges and 2 reversed pairs (2 double in 1,549 hexagons, 2 single in 593). The prototype's
  "8 x 2,142" is reproduced and now has its composition.
- A tile whose base index is not 1 or 2 (rule off) has no index decoration: reported, never counted as zero.

## 6. Vertex stars by full ring

- [B] Eight vertex stars with frequencies tau^-2 ... tau^-7/sqrt5 (Steurer-Deloudi Fig. 1.7, de Bruijn Fig. 7).
- [C] Ring = cyclic sequence of (corner angle in units of 36 degrees, role of the corner: apex / opposite /
  side), up to rotation and mirror. The reference has exactly eight rings, one per old name, same counts. The
  atlas in the code is this census. (I first wrote two of the eight rings from memory and both were wrong;
  the census corrected them. Nothing in the atlas is from memory now.)
- [C] Lowest states of the cells have 3 to 4 foreign stars round the two mismatches, as note 11 said. At
  infinite temperature about half of the stars are foreign, and some of them carry an old name: the old
  census is kept only as a generator test.

## 7. Fluctuation spectrum

- [R] Eq. 2.26: beta F = integral (K/2)[(grad h_1)^2 + (grad h_2)^2]. [B] Henley 8.4.2: measure <|h(p)|^2> at
  small wave vectors, better than the fit of the width.
- [C] Normalisation for a sum over vertices: <|S_j(q)|^2> = N rho /(K q^2), rho = N/A. Summed over modes it gives
  (1/(2 pi K)) ln N, Eq. 2.30. Tested on a synthetic Gaussian field of known K (10 %).
- [I] Sampling on the vertices and not on a continuous surface differs at large q only.
- Mihalkovic and Henley (2004) is listed in the plan as read; it is not in the papers folder and I did not
  open it. The estimator rests on Tang-Jaric and on Henley as noted in the brain map.

## 8. Diffraction

- [R] Eqs. 2.16-2.24: S_N(Q) = sum exp(i Q.r), I_N = |S_N|^2/N; peaks at Q = (4 pi/5a) sum m_a e_par_a, with
  Q_perp = (4 pi/5) sum m_a e_perp_a and Q_z = (2 pi/5) sum m_a; under strain the peak moves by Eq. 2.22.
- [C] On a cell the peak m sits on the reciprocal vector with Q.r(u) = 2 pi m.u, Q.r(v) = 2 pi m.v. Then
  2 pi m.n - Q.r(n) is a function of h~ and the index alone, and the peak height of an ideal tiling is the
  transform of the four windows. Measured against predicted on the reference: 0.148/0.146, 0.216/0.214,
  0.578/0.577, 0.815/0.814; on the 1,364 cell 0.576/0.577 and 0.814/0.814. Width of a peak of the reference:
  0.091 in both directions, the size of the patch (2 pi x 0.89/60 = 0.093).
- [B] No true Bragg peaks in a 2D random tiling, heights fall with size, average over samples (note 07).

## 9. C clusters

- [R] Jeong-Steinhardt p. 3522-3523: "A C cluster is composed of five fat and two thin rhombi plus two side
  hexagons composed of two fat and one thin rhombus each"; the central seven tiles are "a Jack
  configuration"; each side hexagon may be filled either way (types C_a, C_b, C_c). [B] Density in the Penrose
  tiling 1/(3 tau + 1) per thin-rhombus area, the unique maximum over all rhombus tilings (note 04).
- [C] 1/(3 tau + 1) = 0.1708 is exactly the density of J vertices (tau^-3 per vertex x 0.7236 vertices per
  unit area). So each J vertex of a Penrose tiling centres one C cluster. `derive_c_cluster.py` takes the 560
  J vertices well inside the reference: nine tiles are common to all of them, nine long-hexagon outlines too.
  Read against Fig. 3(a): the seven central tiles are the J star (3 thick, 2 thin) plus the two thick tiles
  that close the top of the drawing; the two side hexagons are the mirror pair that touches the core.
  **This reading of a small drawing is the one item I ask the References thread to check on the page.**
- [C] Counts: 938 complete clusters in the reference for 995 J vertices (the rim cuts 57); ratio to the ideal
  density 0.58, 0.78, 0.92, 0.97, 0.994, 0.996 in the cells of 29 to 3,571 tiles, never above 1; below 0.03
  at infinite temperature.

## 10. Local strain next to a pore (the plan's question)

[I] Definition of this project: the coarse-grained strain at a point is the area-weighted mean of the tile
gradients G_ij over the tiles present within a radius. Nothing is differentiated across the hole, the cover
(tiled share of the disc) is reported with every value, and below a set cover the value is withheld.

## 11. Added after the plan's revision 205 (Jeong-Steinhardt 1993 and Wang 2025 read by other threads)

- **Spectrum on the smoothed surface.** [R] Jeong-Steinhardt, PRB 48, 9394 (1993), p. 9397-9398 (page image):
  the phason field is the representative surface, "piecewise linear interpolating function" of the perp
  coordinate, smeared with the kernel of Eq. 15, K(x) = (1/(4 pi r)) Theta(2 - r). It is a 1/r kernel inside
  radius 2, not a flat disc; it integrates to 1. They state that with it "the known elastic constants are
  recovered" for |p| below about 1.5, and with the plain vertex sum only below about 0.5.
  [C] Built as `phason_spectrum(state, method="surface", radius=2.0)`: the integral of h~ exp(-i q.r) over every
  tile in closed form (h~ is affine on a rhombus), times the transform of the kernel,
  (1/(qR)) integral_0^(qR) J_0. Checked against a brute-force sum over 900 points per tile. On a reciprocal
  vector of the cell a constant in h~ drops out by itself, so this estimator needs no mean.
  [C] Result of the comparison at infinite temperature (exit test, section 4): the interpolated surface alone
  gives K = 0.73 to 0.75 flat up to |q| = 1.5; the vertex sum falls beyond 0.5; the kernel, applied and not
  divided out, inflates K. Default is therefore the surface with radius 0.
  [I] Their Eq. 14 interpolates inside a face by the half-sum of the two edge projections; I use the affine
  interpolation of the rhombus, which is the continuous surface through the four corners. To be compared by
  the References thread if the difference matters.
- **Strain.** [B] Their Eq. 6 agrees with the integers (note 13). Nothing to change: the code uses the integers.
- **A state is a tiling with its index values** (review of the pilot). Every measure here reads the index
  through `state.index`, with the stored offset. The shift test moves the tiling by a zero-sum vector, which
  keeps every index.
- **Three further candidates, not built in this round.** Lane widths and trail magnetisation (Jeong-Steinhardt
  1993, Sec. IV B-C), Bragg filtering (Wang 2025, Supplement 2.6). Reasons and what I found:
  - [C] Lane widths are already inside the perp coordinate. From cos(72 d) = (5 delta_d0 - 1)/2 - cos(144 d):
    r.e_par_a = (5/2) n_a - (1/2) sum(n) - h.e_perp_a. So the spacing between neighbouring trails of
    family a is 5/2 minus the difference of the trail averages of (h.e_perp_a + index/2). The lane-width
    distribution is therefore a one-directional reading of the same fluctuation the width W2 measures. On a
    torus it needs the trails as closed loops and a rule for ordering them, which is a piece of work of its own.
  - Trail magnetisation needs each hexagon's orientation along its trail; by the same paper a worm is a
    one-dimensional Ising chain, so this is a per-trail count of the mismatches the violation map already has.
  - Bragg filtering is the local form of the peak heights. Its use is the wake of an obstacle (M7, M9);
    `local_strain` is the local measure offered for now.
  - Proposal: build them where they are first needed, the two trail measures in M6 (time course of ordering),
    Bragg filtering in M7. The decision is haidar's and the Master plan thread's.

## 12. Not built, and why

- Ammann-line jags: one jag is one mismatch (Socolar-Lubensky-Steinhardt, note 03), so the count would repeat
  the violation count. Left for the lab if a picture is wanted.
- Inflation depth as an order measure (my idea in note 03 terms): not in any source, not built.
- Pardo-Guerra et al. (2026): still abstract only, not in the papers folder. Grunbaum-Shephard: not at AUB.
- Rebuilding labels from positions for old run files: the plan builds it only if the loader refuses a file.
  M2 loaded no old run file, so it is not built.
- Averages over runs, error bars, K against temperature: M5. Here one state gives one sample.

## 13. Corrections after the cross-checks (10 December 2026)

From the References cross-check (brain-map/14-m2-crosscheck.md) and the independent review
(/mnt/project-files/independent-review/m2/review.md), weighed by the Master plan thread. No headline number of M2
changes.

1. Single arrow direction. Tang and Jaric's Fig. 1(a) and de Bruijn's Fig. 1 point the single arrow to the end
   where its own tile is OBTUSE. The code and the summary said acute. `arrow_on_edge` now follows the figures. No
   count changes, because reversing every single arrow keeps matched pairs matched and a mixed pair is a violation
   either way (test `test_single_arrow_points_to_the_obtuse_end`).
2. "0.7236 vertices per unit area" is per area of one thin rhombus; per unit area with edge 1 it is 1.2311.
3. Jeong-Steinhardt 1993 Eq. 14: the printed half-sum (1/2)[S(x1) + S(x2)] does not reach the corner values, so it
   cannot be coded as it stands. The affine rule S(x1) + S(x2) - S(O), which the code uses, is the right reading.
4. C cluster on the 11-tile cell (review F1). The template wrapped onto 11 distinct tiles and was counted as one
   cluster (ratio 0.38). A cluster now needs 13 different tiles; the 11-tile cell has none (ratio 0). Cells of 29
   tiles and more are unchanged.
5. `local_strain` (review F2) refuses a radius above half the shortest cell side, because it uses one image per
   tile. Summing over images is left to M7 if it is needed.
6. Docstrings (review F3, F4): the factor in `ideal_width` is (1 + tau^4)/(1 + tau^2); on a strained cell the four
   window centroids differ and only their area-weighted mean is the common origin.
7. Errors of the infinite-temperature run (review F5). The error 0.0006 of the 199-tile W2 is about five times too
   small (four chain means; ten independent chains of the review scatter by 0.0057 each, so about 0.0029 for four).
   Refit of the five W2 values with realistic errors: slope 0.2076 +- 0.0012, K = 0.767 +- 0.004. That error is
   statistical only. The three estimators of M2 span 0.73 to 0.77, and that spread is the honest uncertainty.
8. The column "K from the two longest modes" (review F6) was the vertex sum, which reads low above |q| = 0.5, so
   its rise from 0.695 to 0.757 with cell size is mostly estimator bias. With the interpolated surface the review
   finds 0.744, 0.734 and 0.748 on 76, 199 and 521 tiles: flat. No rerun; M5 uses the surface estimator and at
   least eight chains or binning for errors.
9. New from the review: a listing of the 11- and 29-tile cells made without flips gives exactly the same 20 and
   13,888 states, and "excess < 0 means grid tiling" holds on every level of the 29-tile cell. On the 11-tile cell
   all 12 higher tilings have excess exactly 0.
