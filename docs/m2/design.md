# M2 design: order measures (src/measures)

Built on the M1 core (`src/lattice`), which it only reads. Pure functions of a `TilingState`; no measure
changes the state. numpy is used for the Fourier sums only.

| File | What it gives | Source of the definition |
| --- | --- | --- |
| `perp.py` | strain (exact from periods, plane fit, tile average, local field), h~, width W2, windows and the three placements, ideal width | Tang-Jaric Eqs. 2.8-2.11, 2.21, 2.30; de Bruijn Thm 8.1 |
| `violations.py` | reversed single pairs, reversed double pairs, mixed edges, with their edges; per direction; weighted sum | Tang-Jaric Eq. 2.1, Fig. 1; de Bruijn Sec. 5 |
| `stars.py` | full-ring name of a vertex, atlas of the eight Penrose rings, census with foreign share | de Bruijn Fig. 7; census of the reference |
| `fourier.py` | phason spectrum by vertex sum and on the interpolated, smoothed surface; stiffness estimators; structure factor, peak positions, heights, profile, window-transform prediction | Tang-Jaric Eqs. 2.16-2.26; Henley 8.4.2; Jeong-Steinhardt 1993 Eq. 15 |
| `clusters.py` | C-cluster centres and density | Jeong-Steinhardt 1997, Fig. 3 |
| `summary.py` | `overlap` (needs a reference, refused on a cell), `measure_all` (flat record for run files) | plan |

## Conventions fixed in M2

1. **Window coordinate** w = T n + phase, T e_a = e_perp_a - E e_par_a, E exact from the periods (zero on an
   open patch). Phase from the stored grid shifts: -T gamma for `make_approximant`, +T gamma for legacy files.
2. **Shift rule.** Every measure is unchanged by a shift of the whole tiling, except `perp_mean` (the drift,
   reported because it changes) and the window count with the stored shifts (open patches only).
3. **Window placement.** `minimax` (exact, the default), `mean`, `stored`, or a given point. Negative excess =
   tiling of a regular grid. See the research note, section 3, for what it does not say.
4. **Decoration** = one bit per tile, from the index (four-level model) or stored with the tile (transported
   arrows). An undecorated tile is reported and makes `weighted_violations` raise.
5. **Rings** up to rotation and mirror; the old two-number census stays in `checks` as a generator test.
6. **Width** is W2, a mean square in units of the squared edge, with the mean removed and the cell strain
   subtracted. Compare at equal size.
7. **Peaks** are named by integer indices m; on a cell the wave vector is the reciprocal vector m selects.
   `DEFAULT_PEAKS` are four bright peaks of ideal height 0.146, 0.214, 0.577, 0.814.
8. **Overlap** raises on a periodic cell.

## What `measure_all` writes

Counts of the three violation kinds and undecorated edges; index values, count outside 1..4 and the four
populations; W2; drift; strain norms (exact or fitted, and from the tiles); window shares and excess; foreign
star share; hexagons and flippable share; four peak heights; C-cluster ratio. 0.17 s on the 4,406-tile
reference, 0.02 s on the 521-tile cell.

## For the next milestones

- M3: `violation_census(state, source)` is the count the energy must equal; `single_by_family` gives the five
  parities of the plan (rev 186).
- M4: the measures need no comparison of tilings up to a shift. The exit test has its own small version
  (`translation_key`, anchored on the rarest index value), a third working one beside the two the plan names.
- M5: `phason_spectrum` gives one sample per state, by either method; average `power`, then
  `stiffness_from_power` or `stiffness_from_surface_power`.
- M7: `local_strain` reports its cover; the window and ring measures run on the tiles present.
- L2 (lab): `violation_census` lists the red edges; `window_report(...)["excess_by_vertex"]` and
  `perp_coordinates` feed the perpendicular-space panel; `structure_factor` the diffraction panel.
