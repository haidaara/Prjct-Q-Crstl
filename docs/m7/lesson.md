# M7 lesson: what an obstacle does to a tiling that is trying to heal

For the learning track. No formulas beyond one line; the full account is in
`research-note.md` and `exit-test.md`.

## The picture to keep

Think of the tiling as woven from **ribbons**: chains of tiles that share parallel edges.
Five families of ribbons, one for each edge direction, criss-cross the whole tiling. A flip
only changes the order in which three ribbons cross. It never cuts a ribbon, never changes
where a ribbon ends, never changes which ribbons it meets.

A **mismatch** sits on one rung of one ribbon, and it has a side, left or right. M7's one
formula says that for every ribbon

    2 x (mismatches of one side minus those of the other) + (arrow at its exit) - (arrow at its entry)

is a fixed number, set by the ribbons it crosses.

* In a closed cell a ribbon has no entry and no exit. Its surplus of one side is fixed for
  ever. Two ribbons of a Tang-Jaric cell have surplus one: those are the two mismatches that
  can never be removed. Mismatches can only vanish in pairs of opposite side on one ribbon.
* **Pinned tiles** are still tiles. Every ribbon stays whole. Nothing in the count changes;
  the tiling just has fewer ways to move.
* A **pore** cuts ribbons open. A cut ribbon has an entry and an exit on the pore wall, and
  the arrow there can turn over. Each turn lets one mismatch leave or enter.

## What the runs showed

1. With pinned tiles the best possible state still has two mismatches, and it is harder to
   reach. A small pinned region is the worst: after a quick cooling only 58 of 100 runs heal,
   against 98 without it.
2. With a pore the best state has fewer mismatches (none, or one), because the two that are
   forced in a closed cell can leave through the wall. But reaching it is slow. With a small
   pore only 5 of 100 quick coolings get there.
3. Mismatches avoid pinned tiles: next to them there are a quarter to a third fewer than
   usual on the edges that can change. (The first count said "half as many", but it included
   edges between two pinned tiles, which can never hold a mismatch.) They do not avoid a pore
   wall.
4. Damage next to a pore and anneal again, and the tiling often ends with **fewer**
   mismatches than the perfect start had. So "healed" cannot mean "back where it started".
5. A hole can in principle carry a twist that no flip removes (Kenyon's example, 786
   tilings in two families). In our model the four index levels forbid it.

## What went wrong on the way, and what it teaches

* A density "per edge" near the wall came out 3% below the bulk in a cell with no obstacle
  at all. Nothing physical: mismatches live on a special kind of edge, and a small zone has
  its own share of them. Compare a zone with the same zone, never with the average.
* The first wall check only looked at patches. It was widened to all layouts before the
  production runs.
* Two control lines passed, but only just, and in opposite directions. A pass close to the
  line is a reason to look again with more runs, not a reason to relax (record 3.8).

## Try it yourself

`python scripts/m7/rings.py K A` lists every tiling of two small rings in a few seconds.
`python scripts/m7/exact_small.py` lists every state of the 29-tile cell with a pore and
with pinned tiles and prints how slowly each relaxes.
