# M8 lesson: what happens when the cold comes from one side

For the learning track. No formulas beyond one line; the full account is in `research-note.md` and `exit-test.md`.

## The picture to keep

Take a hot tiling, completely shuffled by flips. There are two ways to make it cold.

* **All at once, slowly.** Every place gets colder at the same rate, like a pan cooling on the table.
* **From one side.** A cold line moves across the tiling, like frost creeping over a window. Behind the line it is cold,
  ahead of it still hot. On the line there is a band in which the temperature falls.

Look at one place in the tiling. It can have exactly the same history in both cases: hot, then falling for the same time,
then cold. So any difference in the result cannot come from the place itself. It must come from its **neighbours**, because
behind a front the neighbours on one side are already cold and those on the other side are still hot.

That is the question of M8: do the neighbours matter, and do they help or hurt?

People often expect them to help. The already ordered side could show the next row how to stand, as a crystal does
when it grows from a seed. For defects that form at a phase transition this is known to work when the front is slow.

## What the runs showed

1. **A slower front leaves a better tiling.** No surprise: more time to repair.
2. **But just behind a slow front there are more mismatches than after cooling everything at once with the same history.** About
   twice as many at the slowest speed (0.003 edge lengths per sweep). At high speed there is no difference.
3. **Why.** In this model a mismatch can walk along its ribbon for free, at any temperature. Mismatches vanish when a pair of
   opposite side meets. Behind a front many have their partner on the other side of the line, in the hot part. The hot part
   makes new ones all the time, and some walk into the cold or find no partner while the line passes. When everything is cooled
   together there is no hot part left to send them. The runs fit this picture; they do not prove it.
   The count agrees: at the slowest speed half of the mismatches just behind the front have no partner on their piece of ribbon
   behind the line. After uniform cooling it is about a quarter.
   They stay close to the line: from 30 edge lengths behind it the difference is gone (speeds from 0.01 on).
   The slowest front reaches further back: with the milder cold side it still has about 1.6 times as many there.
4. **Once the fronts have crossed the whole cell, most of the difference is gone.** At no speed is the front clearly better. The
   runs could have missed an advantage of up to 24% in the worst case, and of up to 13% at high speed. With the milder cold side,
   slow fronts end clearly worse.
5. **Very cold is not best.** A cold side that is a little warmer (beta 4 instead of 6) leaves about a quarter of the
   mismatches at the slowest speed. At a speed of 0.01, where seven values were tried, beta 3 and 3.5 did best. A bit of heat opens the traps in which pairs get stuck (M6).

## The one line that can be proved

Follow a ribbon across the cold part. It should run nearly straight. If it wanders sideways by a distance x along its own
edges, then

    (mismatches of one side) - (mismatches of the other side) = -0.894 x,   up to 1.

So a ribbon that wanders **must** carry mismatches, and a ribbon without them never wanders by more than 1.12 edge
lengths. Wandering is what physicists call phason strain. The line says that a mismatch and a step of the phason field
are the same thing, counted along a ribbon. The runs obey it in every piece of every ribbon, as they must.

## What went wrong on the way, and what it teaches

* **The first sign of an effect was false.** Early trial runs showed that long waves along the front came out smoother. They
  had begun from tilings shuffled for too short a time and without a seed. With longer shuffling it disappeared. Before asking
  what a process does, make sure that the starting point has forgotten its own past.
* **Two threads disagreed by a factor of two** on the control. The cause was again the length of the shuffling (20 against
  1,500 sweeps). Comparing runs in detail found it within an hour; averaging the two answers would have hidden it.
* **A test was missing.** A gate planted a mistake in the reading time of the control, and no test noticed. The code was right,
  but nobody would have known if it had not been. There is a test now.
* **One of my own predictions failed its test.** A single number (how far mismatches walk while the band passes) was to order all
  conditions. It did not, for the widest band. The likely cause is that my cell was too short for that band. The failed line stays
  in the record. New runs, read only while there is still a hot part, did follow the order. A failed test that is taken seriously
  can teach more than a passed one: here it showed where the cell ends.
* **Compare at the same place, not only at the same time.** My comparison averaged the cooled cell over its whole breadth, while the front was read
  where it stood. Near the pinned seed a cooled cell holds more mismatches, so far behind the front I seemed to see an effect that was only the
  place. Both reviews asked about it; close to the front the effect became larger, far behind it
  the effect vanished, except for the slowest front with the milder cold side. That exception came out only when the slowest speed was read
  as well, by my program and by the one of the gate runner.
* **"Nothing was found" needs a number.** "The front is not better" is worth only as much as the smallest advantage the runs
  could have seen. That number stands beside the claim.

## Try it yourself

`python -m pytest tests/m8` runs the checks in a quarter of a minute (needs a C compiler).
`python scripts/m8/figures.py` draws the figures from the logs, among them the picture of a front half way across a cell.
