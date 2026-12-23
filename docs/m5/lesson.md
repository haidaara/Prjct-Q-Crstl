# M5 lesson: how we know the simulation is right, in plain words

**The idea.** Before a simulation may tell us anything new, it has to give the answers that
are already known. M5 is that exam. One group, Tang and Jarić in 1990, measured the model we
adopted, and printed numbers and figures. We repeat their measurements and compare.

**Two kinds of known answers.**

* *Exact ones.* A cell of 29 tiles has exactly 13,888 tilings. We can list them all, give
  each its Boltzmann weight exp(-E/T), and add up any average by hand. There is no error bar on
  such a number, so it tests the program to as many digits as we care to run.
* *Published ones.* For large cells nobody can list the tilings. There we have the 1990
  numbers, most of them points in figures with error bars of about 1%. Agreement can be shown
  to 1% and no better.

**Why a second program.** The sampler of M4 is careful and slow: a hundred thousand tries a
second. The large cells need a hundred billion tries. So M5 has a second sampler, written in C,
that does twelve million tries a second. It was written again from the definition of the
model, without looking at how M1 to M4 do it. Then the two were compared: from each of the
13,888 tilings of the 29-tile cell, both make exactly the same moves at exactly the same cost.
Two programs written in different ways that agree on every move are much harder to get wrong
together than one program checked against itself.

**What an error bar needs.** Readings taken one after another in a Monte Carlo run are not
independent: the tiling has a memory. The memory has a length, the *correlation time*. If it
is 10 sweeps, a run of 10,000 sweeps is worth about 500 independent readings, not 10,000,
and the error bar is sqrt(20) times larger than a naive one.

Two ways to find the true error bar:

1. *Blocking.* Average neighbouring readings in pairs, then pairs of pairs, and so on. Once a
   block is longer than the memory, the blocks are independent and the error estimate stops
   growing. That flat stretch is the *plateau*. No plateau, no error bar.
2. *Adding up the memory.* Measure how much a reading resembles the one t sweeps later, and
   add this over t. The sum has to be cut somewhere, because far out it is all noise.

**The mistake we found in way 2, and the repair.** The usual rule for where to cut (Wolff's)
supposes that the memory fades at one rate. Our tiling sometimes has a second, slower memory
of small weight. The rule then cuts while that slow part is still there, and the correlation
time comes out too small: 5% for the energy of a small patch, a factor of four for another
quantity. We could see this exactly, because for the small cells the true memory curve can be
computed from the list of all tilings. The repair: after the usual cut, look at the last
stretch before it. If it is still clearly above zero, measure how fast *it* fades and move the
cut out accordingly. On 192 test runs with exact answers the repaired tool is right within its
own error.

**The slowest thing in the tiling.** A tiling is a surface in a higher space, and its long
ripples (phason waves) are the slowest things to change, because a flip moves the surface only
at one spot. Theory says the time grows in proportion to the number of tiles. We measured it:
5 sweeps on 76 tiles, 290 sweeps on 3,571 tiles at infinite temperature. Every run is
2,500 times longer than the slowest time of its cell.

A surprise: on cooling, this time does not grow on the small cells, down to the lowest
temperature we ran. The reason is that a periodic cell always carries two mismatches, and
these two can walk through the cell at no cost, carrying the ripples with them.

**From the top and from the bottom.** How do we know a run has forgotten its start? We start
half of the runs from the perfect tiling (lowest energy) and half from a random tiling (high
energy). If both arrive at the same average, from below and from above, the start is
forgotten. Agreement of two runs that start alike would prove less: both could be stuck in the
same place.

**Small cells and infinite cells.** The 1990 formulas are for an infinitely large tiling.
Ours are finite, and a finite periodic cell is also slightly tilted in the higher space
(strained). Both effects shrink as the cell grows. We measure five sizes and follow the trend
to infinite size; three extra cells, which are copies of smaller ones laid side by side, have
the same tilt at a larger size and separate the two effects.

**A hidden slow mode, now visible.** M4 found that at low temperature the small cells have one
very slow change that the energy cannot see. M5 found what it is. The whole tiling can sit at
different places in the higher space, and the lowest tilings come in two families that sit at
mirrored places. Going from one family to the other needs a costly flip, so it is rare when it
is cold. Measuring where the tiling sits shows the mode with a correlation of 0.9, where the
earlier attempt (the mean index) reached 0.3.

**What the exam said.** 38 of 40 lines passed. The energy on eight cell sizes matches the
1990 figure to the fourth decimal, and at infinite size we get 0.1601 where they give 0.1600.
The specific heat, the entropy and the stiffness of the phason waves at high temperature
match as well. On the 29-tile cell the program reproduces the exact answers to five digits.

**What failed, and what it taught.** One comparison failed: how fast the surface gets rougher
as the cell gets larger, at low temperature. The 1990 paper subtracts the roughness that the
tiling has at zero temperature, and we had subtracted the roughness of the perfect tiling.
These are not the same. At zero temperature a periodic cell is not frozen: its two forced
mismatches wander at no cost, and the tiling visits a whole family of lowest tilings. The
right number is the average over that family. An independent reviewer found this. With the
right number the same runs agree with the 1990 figure at every temperature. The line stays
marked as failed, because the rule was written down before the runs and the rule was wrong.
The lesson: "the value at zero temperature" is itself a measurement, and a second pair of
eyes found in an hour what we had explained away.

**What this lesson would look like in the lab (L4).** Two tilings side by side, one started
perfect and one started random, with their energies drawn on one axis as they approach each
other; below them the blocking curve of each, rising and going flat.
