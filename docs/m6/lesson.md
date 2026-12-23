# M6 lesson: how a scrambled tiling finds its way back, in plain words

**The question.** Take a perfect Penrose tiling in a box that repeats (a periodic cell).
Scramble it with heat until nothing of the order is left. Now cool it. Does the perfect
order come back? How fast must we cool, and how long does it take when the box is larger?

**What "perfect" means here.** Every edge of the tiling carries arrows. Where the arrows of
two tiles on one edge disagree, we count one *mismatch*. The energy is the number of
mismatches. A repeating box cannot be free of them: it always keeps two (M3 and M5). So
"healed" means *two mismatches left*. There is not one healed tiling but a whole family, all
with two mismatches, and the two mismatches can wander through them at no cost.

**The move.** One move is a *flip*: three tiles around a point trade places. A flip can
remove two mismatches, add two, or change nothing. At temperature T a flip that adds two is
accepted with probability exp(-2/T). We write beta = 1/T, so cold means large beta.

## 1. The simplest idea fails: never go uphill

Cool instantly to zero temperature: accept a flip only if it does not add mismatches. It
sounds safe, since the energy can only fall.

*What we measured.* In the 29-tile box this always works (400 of 400). From 76 tiles up it
does not: 12% of the runs stop for ever above two mismatches in the 76-tile box, 22% with
199 tiles, 41% with 521, 54% with 1,364 and 65% with 3,571.

*Why "for ever" is a fact and not a guess.* A stuck tiling can still make free flips, so it
keeps moving. To prove it is trapped we listed every tiling it can reach by free flips, a
closed set called a *plateau*, and checked each one for a flip that lowers the energy. On
the 76-tile box all 48 stuck runs sit on plateaus of 8 tilings (four mismatches) or 32
tilings (six mismatches), and none of those 8 or 32 has a way down. That is a *trap*.

*How deep is the trap?* One step up. From every one of the 48 traps a path leads down to two
mismatches that never stands more than two above the trap. So a trap is a shallow dip,
depth 2, but at zero temperature even a shallow dip holds for ever.

**Picture.** A ball rolling downhill on a landscape with small hollows. With no shaking it
stops in the first hollow. The hollows are all one step deep.

## 2. A little heat opens every trap, and too much heat spoils the result

Hold the tiling at one temperature and wait until it first has two mismatches.

* *Too cold* (beta 5): the uphill step out of a trap is accepted once in exp(10) = 22,000
  tries. Most runs heal fast, the trapped ones wait very long.
* *Too hot* (beta 2 in a 1,364-tile box): the heat itself keeps making new mismatches,
  about 4.4 N exp(-2 beta) of them at any moment. The larger the box, the more there are,
  and the moment when all are gone at once never comes. None of 200 runs healed.
* *In between* there is a best temperature, and it is colder for a larger box: beta 3 for 76
  and 199 tiles, 3.5 for 521 and 1,364, 4 for 3,571.

The time to heal at the best temperature grows a little faster than the box: 10, 36, 125,
346, 1,156 sweeps (one sweep = one try per vertex) for 76 to 3,571 tiles.

**Picture.** Shake the landscape. Shake too gently and the ball stays in its hollow. Shake
too hard and it never settles anywhere. The right shaking depends on how large the landscape
is.

## 3. Cooling slowly does both jobs

Start hot and lower the temperature in steps, then finish at zero temperature. While it is
warm the traps cannot hold; when it is cold the heat no longer makes mismatches.

*What we measured.* The share of runs that end with two mismatches rises with the length of
the cooling. With the slowest schedule (16 N sweeps in all, N the number of tiles) the
perfect state came back in 400 of 400 runs on 76 and on 521 tiles and in 397 of 400 on
1,364 tiles. Cooling in a quarter of N sweeps leaves one run in six unhealed on 1,364 tiles.

So the answer to the question at the top: **yes, the order comes back, if the cooling takes
a few sweeps per tile, and not if it is instant.**

## 4. Healing a damaged tiling

Heat a perfect tiling for a while (damage), then hold it at the best temperature. It heals
in the same time as a tiling that was never perfect: the tiling does not remember that it
was once ordered. Less damage heals faster. A hot disc covering 10% of the box heals in
less than half the time of the whole box.

## 5. Which healed tiling comes back?

The healed tilings of a box fall into two families that free flips cannot join (M4): family
A contains the ideal tiling, family B its mirror under a half turn. A run that heals lands
in A or in B like a coin toss (177 against 175 on the 76-tile box). To get from A to B the
tiling must climb one step, so at low temperature it changes family very rarely: on 76
tiles once in about 100 sweeps at beta 3, 250 at beta 3.5, 660 at beta 4. This is the slow
*odd mode* of M4 and M5, now timed from 4,000 runs per temperature.

**Why it matters.** A quantity that looks different in A and in B is not settled until the
tiling has changed family many times. The energy and the width look the same in both, which
is why they settle quickly. Anyone measuring an *odd* quantity must wait for the slow time.

## 6. How we kept ourselves honest

* The rules for passing were written down and committed before the 41,424 production runs,
  with other random seeds than the trial runs.
* A run that did not finish is kept and counted as "not finished yet". Throwing such runs
  away would make every healing time look shorter than it is.
* Every error bar comes from many independent runs, never from inside one run.
* By accident part of the production was run twice by two programs at once: 4,030 runs.
  All 4,030 pairs are identical, number for number. A run is fixed by its seed.

## Try it yourself

```python
from scripts.m6.common import one_run
r = one_run({"tiles": 76, "seed": "my/seed/11", "start": "hot",
             "stages": [(float("inf"), 8 * 76, None)]})      # quench at zero temperature
print(r["first_passage"], r["final_energy"])                 # None and 4: this seed ends in a trap
```

Change `float("inf")` to `3.0` and the same seed heals (after 1,360 tries). Most other
seeds heal at zero temperature too; about one in eight does not.
