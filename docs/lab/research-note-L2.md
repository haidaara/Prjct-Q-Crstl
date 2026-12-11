# Lab stage L2: research note (10 December 2026)

Stage L2 of the lab studio (master plan rev 220, section "The lab studio", and the "In the live
lab (L2)" line of M2): arrows on the edges with mismatches in red, index colours, the
perpendicular-space panel and the diffraction panel, "so that every order measure can be seen
as well as computed". Acceptance test: "The perfect tiling shows no red edge and every point
inside the window. Inspector values equal the M2 measures", and from the M2 section: "no red
edge on the perfect tiling with a fixed outline, and exactly two on a periodic cell in its
lowest state".

The research step worked from the brain map, as haidar asked on 10 December ("do whatever is
efficient"): notes 07 (Baake and Grimm, Janot), 13 (Wang et al. 2025, Jeong and Steinhardt
1993), 14 (References cross-check of M2), and the M2 code and records. No source had to be
reopened: every point below is settled in those notes or in M2's tested code.

## 1. What each panel shows, and from where

| On screen | Engine source (M2) | Settled by |
|---|---|---|
| Arrow kind on each edge, double-arrow head (apex) | `violations.arrow_on_edge` with the index decoration | de Bruijn 1981 Sec. 5; M2 tests |
| Single-arrow head | the end of the edge where the tile is obtuse, found from the corner angles in `src/lab/panels.py` | Tang-Jaric 1990 Fig. 1(a) (read at 900 and 1500 dpi, References note 14), de Bruijn 1981 Fig. 1 (notes 01, 14), Strandburg-Dressel 1990 Fig. 2(a) (read by References for L2, note 15) |
| Red edges | reversed single pairs (`violation_census`), as in L1 | L1 checks |
| Vertex index colours | index = sum of the label + offset (the definition, M1) | Baake-Grimm Example 7.11: the index is the coset kappa; four values, four windows (note 07) |
| Window panel: points | h~(n) - origin, h~ = T n with the cell's strain removed (Tang-Jaric Eq. 2.21), origin of `window_report` (minimax) | M2 research note; review of M1 (stored shifts) |
| Window panel: pentagons | `perp.window_polygons` | Baake-Grimm Example 7.11: W1 = P, W4 = -P, W3 = tau P, W2 = -tau P. Checked: the engine's windows are exactly these (k = 1 vertex at (1, 0), k = 4 at (-1, 0), k = 3 at (tau, 0), k = 2 at (-tau, 0), zero strain) |
| Inside / outside, excess | `window_report` excess per vertex | M2 exit test part 4 |
| W2, outside count, excess | `perp_width`, `window_report` | M2 |
| Diffraction spots | `fourier.structure_factor`, I = abs(sum exp(i Q.r))^2 / N^2 | Tang-Jaric Eqs. 2.16-2.24 (M2 docstring; References note 14 statement 10) |
| Tracked peaks | `DEFAULT_PEAKS`, `peak_height` = the `peak_*` entries of `measure_all` | M2 |

## 2. Choices made here

**Single arrows point to the obtuse end.** When L2 was built, M2's internal rule pointed them
to the acute end. Turning every single arrow round keeps which pairs agree, so no count changed
(note 14), but drawn that way every single arrow would have been backwards against the papers'
figures. The lab therefore finds the obtuse end itself, from the corner positions. Since the
M2 corrections of 10 December (commit f36c5f1) M2's `arrow_on_edge` also points to the obtuse
end, and `test_drawn_heads_agree_with_m2_arrow_on_edge` checks that the two agree on every
arrow. The
tests check the figure's description directly: double arrows meet at a 72-degree corner of a
thick tile and at a 144-degree corner of a thin one; in a thick tile both single arrows leave
the opposite corner, in a thin one both point into it.

**Each tile draws its own arrows, inside itself.** On a matched edge the two tiles' arrows are
side by side and point the same way; on a red edge they point against each other across the
red line. This shows *why* an edge costs energy, which L1 could not show. The page checks this
from what it draws (`qlab.arrowAudit`): reversed pairs and red edges are the same set.

**Window placement: minimax.** A periodic cell can shift as a whole under flips (review of
M1). The minimax placement does not change under such a shift, so the points do not drift in
the panel during a run (tested). The stored-shift placement would show the drift instead.

**Four facets, one per index.** The four windows share one centre (their centroids
coincide), so on one plot they would cover each other. Each index gets its own facet on one
common scale, which also gives the index a second cue besides colour.

**Index colours.** Blue, orange, aqua and light violet: as a set of four they pass the colour
check for all pairs (normal vision and colour-blind separation) on the lab's dark surface;
the number is also written in the facet titles, in the legend and in the inspector, and on the
dots themselves when zoomed in.

**Diffraction: two grids, said on the panel.** On a periodic cell the only wave vectors with
information are the reciprocal vectors of the cell (M2 docstring); all of them up to
|Q| = 21 are computed (|Q| = 14 on cells above 600 vertices, to keep the live panel under half
a second), so Bragg peaks and the diffuse scattering between them both show. On the open
reference patch there is no such grid; the spots are computed at the Bragg positions only
(m with |Q_perp| <= 6), and the panel says that diffuse scattering is not shown there.
Spot area is proportional to intensity (a log option is offered); the four tracked peaks of M2
are ringed and numbered and their heights listed.

**What one pattern can and cannot say.** In two dimensions the random-tiling state has no true
Bragg peaks beyond the origin, only power-law peaks, and the diffraction of one finite sample
fluctuates strongly; figures must average over independent samples (Baake-Grimm pp. 468-477,
note 07). The lab shows one state's pattern, for watching; the lesson says so. Phason disorder
weakens peaks with large Q_perp first (Janot p. 313, note 07), which the panel lets one watch.
Checked here with the lab engine on the reference patch (1,500 flips at T = 2, energy 694):
the ratio of hot to cold height, averaged over the spots brighter than 0.01 at each |Q_perp|,
falls from 0.99 at |Q_perp| = 0.37 through 0.87 (1.48), 0.71 (2.42) and 0.49 (3.34) to 0.37
(3.70). One sample, no error bars: an illustration, not a result.

**Panels follow the screen, not the engine.** The page may hold trials it has not shown yet.
A panel record names its event, and the page shows it when the screen reaches that event; a
label above each panel says which move the numbers belong to. Saved runs carry panel
keyframes computed at save time by replaying the run, so a replay without Python shows them.

## 3. What L2 does not do

- No Bragg-filtered local order map (Wang et al. 2025, Supplement 2.6): planned for M7.
- No lane widths or trail magnetisation (Jeong and Steinhardt 1993): planned for M6.
- No colour by local phason strain or by time since the last flip (tiling panel, plan table):
  to come with L3/L4, when the M4 sampler's clock exists.
- Movie-mode smoothness on haidar's computer is the L3 test; the panels are throttled (about
  twice a second, every 1.5 s above 600 vertices) and can be switched off while playing.
