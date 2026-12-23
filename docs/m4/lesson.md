# M4 lesson: how the tiling is given a temperature, in plain words

**The idea.** M3 gave every tiling an energy: the number of shared edges whose arrows disagree. A temperature
means that the tiling is not stuck in the best arrangement. It keeps trying small changes, and it accepts a
change that costs energy now and then, more often when it is hot. Monte Carlo is the recipe for "now and then".

**The recipe (Metropolis, as used by Tang and Jaric).**
1. Pick one corner of the tiling at random, every corner with the same chance.
2. If three tiles meet there and form a small hexagon, work out what the flip would cost (M3: -2, 0 or +2).
3. If the cost is zero or negative, flip. If it is positive, flip with probability exp(-cost/T).
4. If there is no hexagon, or the flip is forbidden, do nothing. This still counts as one try.

One "sweep" is as many tries as there are corners. Time in this project is counted in tries and sweeps.

**Why this gives the right answer.** Think of two tilings A and B that differ by one flip as two towns joined
by a road. In equilibrium the traffic from A to B must equal the traffic from B to A. The traffic from A is
(how often we are in A) x (chance to pick the right corner) x (chance to accept). With our recipe the chance to
pick the corner is the same in both directions, 1/N, so the acceptance rule alone fixes how often we are in A
and in B, and it fixes it to the Boltzmann weights exp(-E/T). This is called detailed balance.

**A worked example by hand.** The smallest cell has 11 tiles and exactly 20 tilings: 8 with energy 2, 10 with
energy 4, 2 with energy 6. At T = 1 their weights are exp(-2), exp(-4), exp(-6) each. So

- total weight Z = 8 x 0.13534 + 10 x 0.01832 + 2 x 0.00248 = 1.2708
- chance of energy 2: 1.0827/1.2708 = 85.2%, of energy 4: 14.4%, of energy 6: 0.4%
- mean energy = 2 x 0.852 + 4 x 0.144 + 6 x 0.004 = 2.304

The program must visit the 20 tilings with exactly these chances, and it does (exit test).

**Why the old engine was wrong.** It picked only among the corners that can flip. Their number F is different
in every tiling. Then the road from A to B is entered with chance 1/F(A) and the road back with 1/F(B), and the
traffic balances at the wrong place: a tiling is visited too often by exactly the factor F. On the 29-tile
cell at T = 1 this lowers the mean energy from 4.249 to 4.053. Three cures are known; we use the first.
- Pick among all corners (this project).
- Keep the old pick and multiply the acceptance by F(old)/F(new).
- Keep the old pick and count each step with weight 1/F.

**The fast version.** When it is cold, almost every try is refused: on the perfect 4,406-tile tiling at T = 1/6
only 13 tries in 100,000 move anything. The rejection-free sampler does not make the refused tries. It keeps
lists of the flips that are possible, sorted by cost, picks one with the right chance, does it, and adds to the
clock the number of tries that would have been wasted. That number is drawn from the right distribution, so
both samplers tell the same story try for try. The price is bookkeeping after every flip (about twenty corners
are re-examined), so the fast version is slower when it is warm and far faster when it is cold.

**Why error bars need care.** Two measurements taken one sweep apart are nearly the same tiling. A thousand
such measurements are not a thousand independent ones. If you pretend they are, the error bar is too small and
a correct program looks wrong (this happened in the review of the pilot). Two tools fix it:
- blocking: average neighbours in pairs, again and again, until the error estimate stops growing;
- the correlation time: how many sweeps it takes to forget. Independent samples are two correlation times apart.
If the error estimate never stops growing, the run was too short and gets no error bar at all.

**How we know the sampler is right: three checks that cannot be fooled.**
1. *The rule, by arithmetic.* For the small systems we write the full table "from every tiling to every other
   tiling, with what probability" and check the traffic balance with fractions. No dice involved.
2. *The program follows the rule.* Whatever the history, from tiling A the next step goes to B with a fixed
   probability. So we count what followed every visit to A and compare with the table.
3. *The outcome.* We take samples far enough apart to be independent and compare how often each tiling
   appears with its Boltzmann weight.

**Do flips reach every tiling?** Only then is the answer complete. We listed all tilings twice: by following
flips, and by a search that never flips (it lays tiles corner by corner). Both lists agree on the 11-tile cell
(20), the 29-tile cell (13,888), and twelve small patches, some with a hole in the middle and some with frozen
tiles. For large systems nobody can list the tilings, so there the evidence is that runs from different starts
agree.

**Something we did not expect.** Turn a tiling upside down (by 180 degrees) and you get another allowed tiling
with the same energy. On a periodic cell the tilings therefore come in mirror-like pairs. At low temperature
the cell lives in one half of the pairs for a long time before it crosses to the other half, and the crossing
slows down as exp(2/T). The energy cannot see this at all, because both halves have the same energies. So
"the energy has settled" does not mean "every part of the system has settled". A quantity that can see it is the average
of the corner numbers (the index, 1 to 4): its true mean is exactly 2.5.

This does not spoil the energy itself. Quantities that look the same after the half turn (the energy, the
specific heat, the width, the heights of diffraction peaks) contain none of the slow motion, by symmetry, so
their averages and error bars are sound. The slow motion matters for quantities that change sign under the
half turn, for the question of which half a cooled tiling ends in, and as a warning that large-scale
rearrangements can be slow on bigger cells.

We then looked at what the two halves are. The tilings of lowest energy fall into two sets (4 and 4 on the
11-tile cell, 16 and 16 on the 29-tile cell). Inside a set the cell wanders freely, by flips that cost
nothing. To go from one set to the other it must climb one step of energy 2 first, which is why the crossing
time grows as exp(2/T): 17 sweeps at T = 1/2, 125 at T = 1/3, 917 at T = 1/4 on the 29-tile cell. Turning
the tiling upside down swaps the two sets. The average corner number sees the difference only faintly on the
29-tile cell, so the next milestone needs a sharper witness.

**What this does not do.** Skipping refused tries does not remove energy barriers. And Monte Carlo time is
not time in seconds: it tells in which order things happen under this recipe, not how fast a real material
does them.

**Try it in the lab (L3).** Watch one try at a time: the picked corner, the cost, the bar filled to
exp(-cost/T) with the random number dropped on it. Then let it run on the 11-tile cell and watch the histogram
of the 20 tilings grow toward 85.2%, 14.4%, 0.4%.
