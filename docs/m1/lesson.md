# M1 lesson: a Penrose tiling is a sheet of unit squares in five dimensions

**The idea.** Take the ordinary grid of whole-number points, but in five dimensions. Every corner of a
Penrose tile is the shadow of one such point: five whole numbers. Every tile is the shadow of one unit
square of that grid. A thick tile is a square whose two directions are neighbours on the five-pointed
star, a thin tile one whose directions are not.

**Why bother.** The old program stored each tile as four corner positions with six decimals. To decide
whether two tiles touched, it compared decimals. The new core stores only whole numbers, so two things
are equal or they are not. Nothing is ever rounded, and the picture is drawn from the numbers when it
is needed.

**The flip.** Find a corner where exactly three tiles meet. Their shadows form a hexagon. In the grid,
those three tiles are three faces of one small cube, the three you see from one corner. The flip swaps
them for the three faces on the far side of the same cube. On paper the hexagon keeps its outline and
its inside is redrawn. In numbers, each of the three tiles takes one step, and the middle corner jumps
to the opposite corner of the cube. Doing it twice brings everything back exactly.

**The index.** Add up the five numbers of a corner (plus one fixed constant). In a Penrose tiling the
result is always 1, 2, 3 or 4. A flip of a long hexagon changes the middle corner's index by one, so it
stays legal. A flip of a short hexagon changes it by three: from 1 to 4 or back is fine, but from 2 or 3
it would land on 5 or 0. The four-level model forbids that move outright. We checked this rule on
scrambled tilings and it held in every case.

**The seam.** A periodic cell is a tiling drawn on a torus: walk off the right edge and you come back
on the left. In numbers, two five-number labels that differ by a "period vector" are the same corner.
The core always writes such a corner in one agreed way, so a tile lying across the seam is an ordinary
tile and a flip there is an ordinary flip.

**What the numbers said.** The reference tiling of 4,406 tiles has 2,258 corners that could flip. The
periodic cells have 76, 199, 521, 1,364 and 3,571 tiles, as in the 1990 paper, and each carries exactly
two unavoidable arrow mismatches: a torus cannot hold a perfect Penrose tiling. One flip now takes
about 25 millionths of a second, against roughly half a second in the old program.

**Try it** (from the repository root):

```
python -m pytest tests/m1 -q
python scripts/m1/benchmark.py
python scripts/m1/compare_with_old_engine.py --flips 300
```
