# Lesson L2: seeing order three ways

*For watching the lab (live, or the preview replay). About ten minutes.*

The lab now shows the same tiling three ways at once: in the plane with its arrows, in the
two hidden dimensions, and as a diffraction pattern. A perfect Penrose tiling looks perfect in
all three; disorder shows up in all three, each in its own way.

## 1. Arrows: why a red edge costs energy

Zoom in on the tiling until small chevrons appear inside the tiles. Every tile carries four
arrows on its edges (the decoration of the rhombi as de Bruijn, 1981, writes it down):

- **two double arrows** (pale blue, two chevrons) on the edges that meet at one corner, the
  *apex*: a 72-degree corner of a thick tile, a 144-degree corner of a thin one;
- **two single arrows** (white, one chevron) on the other two edges. Each points to the end of
  its edge where its own tile has an **obtuse** angle, as in the 1990 papers' figures.

Each tile draws its arrows just inside itself, so on every edge you see two arrows side by
side, one from each tile. The matching rule is simple: **the two arrows on an edge must be the
same kind and point the same way.** Look at a red edge: its two single arrows point against
each other. That is the mismatch, and in the four-level model each one costs 1. (Double
arrows never disagree in this model; the index rule prevents it.)

*Try:* open the 199-tile cell. It has exactly two red edges in its lowest state, because a
periodic cell cannot be a perfect Penrose tiling. Find them and check the arrows. Then open
the reference patch: zero red edges anywhere.

## 2. Vertex index colours

Switch **Dots** to **Vertex index 1-4**. Every vertex has an index: the sum of its five integer
coordinates, plus a fixed offset that belongs to the tiling (`index_offset`, the same for every
vertex). In a Penrose tiling it is always 1, 2, 3 or 4, and in this model a flip is
forbidden if it would make it 0 or 5. Look for patterns: index 1 and 4 vertices are the rarer
ones (about 28 per cent together).

## 3. Perpendicular space: the hidden two dimensions

Every vertex has five integer coordinates. Two combinations of them give its position in the
plane (what you see in the tiling). Two other combinations give a second position, in
**perpendicular space**, which you never see in the tiling. The panel draws that second
position, one small plot per index value.

The key fact (de Bruijn, 1981): **a perfect Penrose tiling puts every vertex inside a pentagon
"window"**, a small one for index 1 and 4, a large one for 2 and 3. That is what "a
quasicrystal is a slice through a higher-dimensional crystal" means: the slice only keeps the
points whose hidden position falls in the window.

*Watch:* on the reference patch, the four windows are filled evenly and completely: 4,582
points, none outside. Heat it (T = 2, Play) and points start to leave their windows (they get
a pink ring, here and in the tiling). The numbers under the panel:

- **vertices outside their window**: zero in a perfect tiling;
- **window excess**: how far the worst point sticks out (negative means every point is
  strictly inside);
- **width W²**: how spread out the points are. A perfect tiling has 0.835. A disordered
  tiling at high enough temperature keeps growing with the size of the tiling (slowly, like
  the logarithm), which is how Tang and Jarić measure the stiffness of the phason field. Below
  some temperature it may stop growing: Strandburg and Dressel report such a locking near
  beta = 2.5, which Tang and Jarić dispute (brain map note 01). M5 tests where the growth holds.

Hover a point in the panel: its vertex lights up in the tiling. A point outside its window
does not need a red edge next to it: a flip moves the hexagon's centre in hidden space, and
the mismatches it made can then walk away at no cost, so they tend to end up at the two ends
of a chain of flipped hexagons (References thread, an inference). On the 29-tile cell four of
the lowest tilings even have a point outside with no extra mismatch at all. So "outside its
window" and "red edge" are two different signs of disorder.

## 4. Diffraction: sharp spots mean order

The diffraction panel shows what an X-ray or electron beam would see if every vertex were an
atom: bright spots where all the atoms scatter in step. The spot's area shows its intensity
(the lab divides by N², so 1 = every vertex perfectly in step; Tang and Jarić divide by N). The tenfold star of spots is the famous fingerprint of a
quasicrystal. Four spots are ringed and numbered: these are the four peaks M2 tracks, and
their heights are listed below the pattern.

*Watch:* in the preview run, the cell is heated and the bright spots shrink while a haze of
small spots (diffuse scattering) appears between them. When it is cooled the haze thins again.
The spots that fade first are the ones whose hidden-space wave vector Q⊥ is large (Janot
describes this weakening with Q⊥ for phason disorder, p. 313). Checked on the reference patch: after 1,500 flips at
T = 2, spots with |Q⊥| = 0.4 kept 99 per cent of their height, spots with |Q⊥| = 3.6 only
about 40 per cent, falling steadily in between. On the reference patch, hover a spot to see
its |Q⊥|.

Two cautions, so the picture is not over-read:
- one pattern of one state is noisy; real comparisons average over many samples (M5 onward);
- in two dimensions a random tiling, in an infinite sample, is expected to have no true Bragg
  peaks apart from the one at the centre, only power-law peaks that stay very sharp where Q⊥
  is small. Baake and Grimm say this is not yet proved ("still not completely clear"): it is
  expected from scaling arguments and numerics. A finite cell always shows spots.

## 5. What to remember

| Order seen as | Perfect | Disordered |
|---|---|---|
| Arrows | every edge's two arrows agree | red edges where single arrows clash |
| Perpendicular space | every point inside its pentagon, W² = 0.835 | points spill out, W² grows |
| Diffraction | a few very bright spots | weaker spots, a haze between them |

The three views are three readings of the same thing, and the lab checks that every number
it shows equals the one M2 computes (77 automatic checks).
