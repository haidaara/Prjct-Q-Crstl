# Lesson L5: ribbons, pores and pins, watched (25 December 2026)

A plain-language lesson for stage L5 of the lab studio. It goes with milestone M7. Start the lab
with `Start Lab.cmd` and press "Obstacles and ribbons (L5)" at the top.

## 1. What a ribbon is

Take a tile and look at one of its edges. Step over that edge into the next tile, then over the
opposite edge of that tile, and so on. You always cross edges of the same direction, so the tiles
form a chain: a **ribbon**. There are five edge directions, so there are five families. Every tile
lies on two ribbons. In a periodic cell without a pore each ribbon comes back to its first tile.

Every red edge (mismatch) lies on one ribbon and has a side, + or −. M7 found a simple balance:

    2 × (number of + minus number of −) + (arrow at the end) − (arrow at the start) = D

D never changes, whatever flips are made. A closed ribbon has no ends, so its number of + minus
number of − can never change either: a + can only vanish together with a −.

## 2. Try this

1. **Highlight.** Tap any tile. The gold chain is one of its ribbons; tap again for the other one.
   The card on the right says where it ends and what it crosses.
2. **See that it cannot cross the pore.** Highlight a ribbon that starts at the pore, tick "start
   route", press "Start run" and Play. The gold chain bends and shakes, and its two ends stay on the
   same two edges. Now highlight a ribbon that passes beside the pore: however long you run, it
   stays on its side. The reason: a flip turns three tiles that close round a corner point. The
   points on the pore's wall are not closed in by tiles, so they never move, and a ribbon could only
   cross the pore if they did.
3. **Pore against pin.** Run the default plan with the pore. Then "Back to the editor", press ⇄ to
   pin the same disc instead of cutting it, and run again. Look at the blue band of the curve, the
   mismatches without a partner. With the pin it stays at 2 from the hottest moment to the last.
   With the pore it goes up and down, because a mismatch can walk out through the wall.
4. **Watch one leave.** With a pore, look in the list for orange numbers in the column "net": those
   ribbons have lost or gained a mismatch through the wall. Highlight one: the arrow on one of its
   ends is orange, it has turned over. One arrow turned, one mismatch passed.
5. **Heat the walls.** On a finished run set reach 4 and press "Heat the walls", add stages, press
   "Use plan now", and Play. Damage starts at the pore and heals away from it.
6. **Repeat M7.** Load the layout "pore_521", set "Read every" to 0, type the seed
   `m7/p2/cool_fast_pore_521/0`, and run. This is run 0 of M7's table, move by move: it ends at E = 2.

## 3. What to read from it, and what not

- A pin holds tiles but cuts nothing, so the two mismatches forced by the cell stay for ever. A
  pore opens ribbons, so the energy can go below 2, and it can be odd.
- "Can go below" is not "does". In M7, after fast cooling of 1,364 tiles, only 5, 40 and 64 of 100
  runs with a pore of radius 3, 6 and 10 were at their lowest energy, against 98 of 100 without one.
- The dashed line "ribbon bound" is a floor from the balance alone. A pore's corner can make the
  true floor higher (M7's pore of radius 6: bound 0, true lowest 1).
- One run is one sample. M7's conclusions rest on 9,072 runs.

## 4. Why you can trust what you see

The page only draws. Obstacles, moves and counts come from M7's own code. The acceptance test placed
obstacles by hand on the page, drove the runs, read every count and every ribbon from the screen,
and compared them with M7's scripts: all equal (`exit-test-L5.md`).
