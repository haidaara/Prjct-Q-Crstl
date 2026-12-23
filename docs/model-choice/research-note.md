# Model choice pilot: research note (10 December 2026)

Re-read for this step, from the PDFs in the papers folder: Tang and Jaric, PRB 41, 4524 (1990),
Sec. VI A to VI D and Figs. 17 to 19 (pp. 4536 to 4541); Flyvbjerg and Petersen (1989) through the
brain map (note 05); brain map notes 01, 09, 10 and the Master plan thread's second reading. The
model, its cells and its numbers are in the plan's section "Model choice"; this note holds only what
the pilot needs and what is new.

## What the paper fixes for the pilot

| Item | Statement | Place |
| --- | --- | --- |
| Energy | eps_SS = 1, eps_SD = eps_DD = infinity: "only unmatched single arrows are allowed at any T" | Sec. VI D, p. 4539 |
| Move | "(i) randomly select a vertex in the system; (ii) if the vertex represents a hexagon, flip the hexagon according to a probability exp(-beta dE) if dE > 0, 1 otherwise" | Sec. VI A, pp. 4536-4537, Eq. 6.1 |
| Why it is valid | both directions are proposed with probability 1/N, N the number of vertices | Eq. 6.2 |
| Sweep | "one basic Monte Carlo move per vertex" | p. 4538 |
| Run length | 2,000 sweeps of equilibration, then 20,000 to 50,000 sweeps, data every 10 to 50 | pp. 4538, 4539 |
| Cells | period vectors of Eq. 6.3 with (P, Q) consecutive Fibonacci numbers; 76 to 3,571 tiles | Eqs. 6.3, 6.7, 6.9 |
| Lowest state | "containing two or more (SS) bonds due to the periodic boundary condition" | p. 4539 |
| Target | Fig. 17, energy per tile at beta = 1 against 1/N; read off: 0.1462 (76), 0.1542 (199) | p. 4540 |

## New in this reading and in the pilot

1. **Eq. 6.11 is not a target for any cell.** Fig. 18 and Eqs. 6.11 and 6.12 give the energy
   "extrapolated for the infinite system at zero phason strain" (p. 4540). The 0.1600 at beta = 1 is
   that extrapolation. A finite cell must be compared with Fig. 17 only. For M5 this means the full
   temperature curve can be compared only after our own extrapolation in 1/N.
2. **The specific heat gives a second, unplanned comparison.** Differentiating Eq. 6.11 gives
   c = -beta^2 de/dbeta = 0.166 at beta = 1 for the infinite system (my arithmetic). The pilot's
   energy fluctuations (their Eq. 6.13) give 0.155 on 76 tiles and 0.163 on 199 tiles.
3. **In absolute lattice positions a periodic cell has no finite list of states.** Found by running:
   a search over flips that kept the integer positions did not end even on the 11-tile cell. A closed
   chain of flips can bring back the same tiling moved by a lattice vector that is not a period. The
   energy and the flip rules do not see the shift. Tilings have to be compared up to a translation
   of the whole cell. This matters for the plan's M4 test (listing all tilings, exact transition
   matrix): the listing must use a translation-free form. One was written (`small_cells.key_of`).
   No single index value can anchor it, because a cell can lose all its index-1 vertices.
4. **Counts on the small cells** (tilings up to translation, reached by flips from the generated
   cell): 11 tiles: 20 tilings, energies 2 (8 tilings), 4 (10), 6 (2). 29 tiles: 13,888 tilings,
   energies 2 (32), 4 (356), 6 (1,478), 8 (3,038), 10 (3,706), 12 (2,916), 14 (1,626), 16 (618),
   18 (110), 20 (8). The plan's estimate from the entropy 0.393 per tile was about 10^2 and 10^5;
   the counts give ln(20)/11 = 0.27 and ln(13,888)/29 = 0.33 per tile.
5. **The energy is always even** on these cells, in the full lists above and in every run. Mismatches
   come and go in pairs. Not stated in the paper in this form (it follows from its picture of a
   mismatch as the end of a shifted piece of a grid line; my inference).
6. **The lowest level is degenerate**, 8 tilings on 11 tiles and 32 on 29, which confirms by counting
   the plan's remark that the entropy of the lowest level of a periodic cell is not zero.
7. **Cells built with other grid shifts are the same ensemble.** On the 11- and 29-tile cells three
   other shift sets give tilings that are in the listed group. On the 76-tile cell a second shift set
   gives the same energy at beta = 1 (0.1466 +- 0.0003 against 0.1464 +- 0.0001). Tang and Jaric do
   not print their shifts; this shows they do not need to.
8. **Forbidden flips on disordered states**: at beta = 1, 0.7% of all picks land on a hexagon whose
   flip is refused (short hexagon, centre index 2 or 3), against 19% accepted and 22% refused by
   temperature. Tested: every refused hexagon is of that kind and every such hexagon is refused.
9. **Later work found by a fresh search**: Jeong and Steinhardt, "Finite-temperature elasticity phase
   transition in decagonal quasicrystals", PRB 48, 9394 (1993), arXiv cond-mat/9306053. They stack
   the same four-level layers (single-arrow mismatch costs 1, double forbidden, same Metropolis flip)
   on the same cells, 76 x 3 up to 1,364 x 13, with a coupling between layers, and find a locking
   transition at finite temperature in three dimensions. Read only as a web summary of the preprint,
   not in full; it is a candidate reference for M5 and for the write-up, and it shows the
   four-level cells were used again after 1990. No later simulation of the single-layer model with a
   printed energy table was found (two searches; a limited search).

## Still open from the plan's research list for this step

- The labelling rule of Strandburg and Dressel outside the four index values.
- Flip connectivity of the four-level cells listed WITHOUT flips (M4). The lists above are one
  flip-connected group each.
- Why 730 of 1,902 long-short hexagon pairs cost 4. Not looked at in this pilot.

## After the References cross-check (10 December, brain-map/12-model-choice-pilot-crosscheck.md)

Nothing contradicted; the References thread listed the 11- and 29-tile cells with its own code and
found the same 20 and 13,888 tilings and the same exact energies. Precisions taken over:

- The run lengths (20,000 to 50,000 sweeps, data every 10 to 50) are stated in Sec. VI C; Sec. VI D
  refers back to it.
- Specific heat at beta = 1: 0.1659 from Eq. 6.11 and 0.163 from Eq. 6.12. Eq. 6.13 as printed lacks
  the factor N; the pilot uses beta^2 var(E)/N.
- Item 3 above: flips conserve the phason strain but not the mean perpendicular coordinate, which
  wanders (Tang and Jaric Fig. 27). The weight of a translation class is exp(-beta E) divided by the
  number of translations that map the tiling onto itself. That number is 1 on the 11- and 29-tile
  cells (checked for every class); cells with a composite number of tiles and supercells need the
  factor. Any measure built on positions must remove the drift first.
- Item 5 above, sharper: over all 116,656 allowed flips of the 29-tile cell the energy change is
  -2, 0 or +2. The number of reversed pairs per edge family has a fixed parity, so "at least two" and
  "always even" are one fact.
- Item 7 above: on the 29-tile cell only 24 of the 32 lowest tilings come from a grid (3,000 shift
  sets tried); 8 are reached only by flips.
- Fixed-outline patch: scaling 0.160 by the share of hexagons free to flip, 2,142/2,326, gives 0.1473
  against the measured 0.1469. Proposed test: energy per tile against distance from the outline.
- Jeong and Steinhardt: PRB 48, 9394 (1993) confirmed (DOI 10.1103/PhysRevB.48.9394); still read
  only through a summary; no single-layer energy is printed there.
- Henley's review (Table 4, locking at T = 0) supports the choice of benchmark.

## Corrections after the ChatGPT review (10 December 2026)

Weighed by the Master plan thread (`fixes-from-pilot-review.md`, checks in `review-checks/` of the
project files).

- **Item 3, what a state is.** "Tilings up to a translation" means index-labelled tilings up to
  translations that keep the index (shifts whose five components add up to zero); `key_of` does this.
  A tiling that uses three index values, moved one level up, is another state with another energy.
- **Why every listed class has weight exp(-beta E).** "11 and 29 are prime" is not the complete
  reason. A translation that maps a tiling onto itself without being a period would have an order
  k > 1 dividing the number of tiles of every orientation, since a translation keeps a tile's
  orientation. The ten orientation counts of each cell have no common factor, so there is none. It
  was also checked directly for every class.
- **Item 5, the even energy, is now proven** (Master plan thread; Tang and Jaric's counting of
  Sec. III A, Eq. 3.1, with one more step). Every tile has exactly one index 2-3 edge in each of its
  two edge families, so the single-arrow edges pair the tiles off within a family, N edges in all.
  In family a call a tile (a, b) forward-leaning if b - a = 1 or 3 (mod 5), else backward-leaning. A
  pair is reversed exactly when its two tiles lean the same way. Hence (reversed forward pairs) -
  (reversed backward pairs) = D_a/2, with D_a the excess of forward over backward tiles, which flips
  cannot change. For all seven cells D = (0, 0, +-2, 0, -+2): at least one reversed pair in each of
  two families, a fixed parity (0, 0, 1, 0, 1) per family, an even total. Checked on cells of 11 to
  521 tiles (`review-checks/lean_pairing_check.log`). Still only counted: that one flip changes one
  family at most and the energy by at most 2.
- **Item 7, grid shifts.** Narrowed to: for the shift sets tested (three per small cell here, 300 by
  the Master plan thread, 3,000 by References on the 29-tile cell, one other set on the 76-tile cell).
- **Item 9, Jeong and Steinhardt 1993.** Now read in full by the Master plan and References threads
  (brain-map/13). The journal version prints no single-layer number; with the coupling off they "got
  the known 2D Penrose model results". The 1989 letter of Strandburg, Tang and Jaric has no
  four-level number, and Jeong and Steinhardt 1994 and 1997 have no energy curve against temperature.
- **Run lengths in the table** are stated in Sec. VI C (p. 4538); Sec. VI D refers back to it.
