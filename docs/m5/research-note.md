# M5 research note: equilibrium of the four-level model against Tang and Jarić (1990)

Written to become the equilibrium chapter of the thesis and the validation section of the
paper. Sections 1 to 6 were written before the production runs, Sections 7 on after them.
Legend for sources: **[P]** read on the page image in this milestone, **[N]** taken from the
notes of the References thread (brain map), **[C]** computed here.

## 1. The question

M1 to M4 built a tiling, order measures, an energy and a sampler, each tested against exact
small cases. M5 asks whether the whole chain reproduces the one published equilibrium study of
the model we adopted as benchmark: the "four-vertex" Penrose model of Tang and Jarić, PRB 41,
4524 (1990), Sec. VI D. Only after that is a new result of this project worth anything.

The model in one paragraph. A rhombus tiling with periodic boundaries is lifted to the
five-dimensional lattice; the sum of the five integer coordinates of a vertex, its index, is
restricted to four consecutive values. Single arrows then sit on the edges between index 2
and 3, and the energy is the number of such edges on which the arrows of the two tiles
disagree ((SS)- bonds, energy 1 each). A move picks a vertex at random; if three tiles meet
there, the hexagon they form is flipped with the Metropolis probability. A sweep is one such
attempt per vertex. Temperature enters as beta = 1/T.

## 2. What was read again, and what it gave

**Tang and Jarić, pp. 4538 to 4541 [P]** (page images at 110 dpi for the text, 500 dpi for the
figures).

* Protocol (p. 4538, 4539): 2,000 sweeps of equilibration at each temperature, then data
  every 10 to 50 sweeps over 20,000 to 50,000 sweeps; a heating sequence from beta = 4 to 2.5
  in steps of 0.5 and from 2.5 to 0 in steps of 0.25; "some cooling runs" agreed within
  errors. Correlation between successive data "is taken into account"; how is not said.
* Fig. 17 (p. 4540): energy per tile at beta = 1 against 1/N for eight cells; values as read by
  the References thread at 600 dpi (brain map 01), kept here.
* Eqs. 6.11 and 6.12: fits of the energy "extrapolated for the infinite system at zero phason
  strain", error on the data about 0.0005. How the extrapolation was made at temperatures other
  than beta = 1 is not described.
* Eq. 6.13 and Fig. 19: specific heat; thirteen points with error bars, read here at 500 dpi.
  The readings agree with the derivatives of the two fits to 0.006 or better at every
  temperature, which checks the reading (table in `scripts/m5/targets.py`). For which cell
  size the points were measured is not said.
* **New in this reading.** Figs. 20 and 21 plot the mean-square fluctuation of the
  perpendicular coordinate "[We have subtracted out the corresponding zero-temperature
  value.]" (p. 4541). So the published slopes are slopes of W2(N, beta) - W2(N, 0), not of W2.
  The width of the ideal cell depends on the cell (Section 9), so the subtraction changes the
  slope. M2 and the plan compared the unsubtracted slope with the published one.
* **New in this reading.** Fig. 22 gives the slope times exp(2 beta) at thirteen
  temperatures with error bars: a published target for the stiffness at every temperature,
  not only at infinite temperature. Read here at 500 dpi. At beta = 0 the reading, 0.220,
  agrees with 1/(2 pi K) = 0.2151(93) from Table I.
* p. 4541: logarithmic growth "is observed for beta <= 2.5"; below that "the data is not
  accurate enough to provide a meaningful test". p. 4539: beyond beta = 4 the method is
  "hindered by both the small probability exp(-2 beta) for creating a pair of (SS)- bonds, and
  the large system size (approximately exp(2 beta) tiles) needed".

**Strandburg and Dressel, PRB 41, 2469 (1990) [N]** (brain map 01). Same energy for single
arrows; cells of 94 to 1,686 tiles of another construction; 250 attempted flips per tile and
temperature. They report an ordered phase below T = 0.5(1), that is beta above 2. Their runs
are about a hundred times shorter than those of Tang and Jarić and several thousand times
shorter than the ones here.

**Henley, "Random tiling models" (1991) [N]** (brain map 08). Flips conserve the phason strain
of the cell (Sec. 6.5), each wave relaxes at a rate proportional to the square of its wave
number, so the slowest wave of a cell needs a number of sweeps proportional to its number of
tiles; with periodic boundaries the strain of the cell must be subtracted before the
perpendicular coordinate is measured (Sec. 8.4.1); the stiffness is better taken from the
waves than from the fit of W2 against ln N, which short waves pollute (Sec. 8.4.2).

**Landau and Binder [N]** (brain map 06). Sec. 4.2.4.4: equilibrium must not be judged from
the energy alone; Sec. 4.2.4.5: the relative error of a fluctuation quantity such as the
specific heat is sqrt(2/n) whatever the size, so it needs many independent readings, not large
cells; Katzgraber's test: approach the same number from two sides.

**Not read on the page in this milestone:** Wolff (2004) and Sokal's notes (not reachable from
this machine; the equation numbers of Wolff quoted in `src/sampler/errors.py` rest on the M4
reading through a text reader and on his published program). To be confirmed before the paper.

## 3. Published numbers and how each can be compared

| Quantity | Source | Published | Kind of comparison |
|---|---|---|---|
| e at beta = 1, eight cells | Fig. 17 | 0.1462 to 0.1630, bars 0.001 | figure: two combined errors |
| e(beta), infinite size | Eqs. 6.11, 6.12 | fits, data error 0.0005 | 0.0015 at each temperature |
| specific heat | Fig. 19 | 13 points with bars | figure: two combined errors |
| entropy at infinite temperature | Eq. 6.14 | 0.393(2) | two combined errors |
| stiffness at infinite temperature | Table I | K = 0.740(32) | two combined errors on the slope |
| slope times exp(2 beta) | Fig. 22 | 13 points with bars | figure: two combined errors |
| 29-tile cell | exact listing | e, c, entropy difference | full precision, in standard errors |

Only the last line is a test at statistical precision. The published numbers are known to
1% at best, most of them from figures, so M5 can show agreement at that level and no better
(plan, M5: "published values read off a figure are compared at the precision of the figure,
and the exact small cells are the test at full precision").

## 4. A second implementation of the sampler

The runs need 1e10 to 1e11 attempts. The M4 sampler makes 1e5 a second. Instead of speeding
it up, M5 adds a second implementation, `src/sampler/fast/kernel.c`, written from the
definition of the model and not from the M1 to M3 code:

* the tiling is a graph: for every vertex, the neighbour in each of the ten directions;
* two edges that are neighbours round a vertex bound a tile, whose angle there is 36 degrees
  times the difference of their directions;
* an edge between index 2 and 3 is mismatched exactly when the angles of its two tiles at one
  end are one acute and one obtuse (de Bruijn's lemma, as M3 proved for the arrows of Tang
  and Jarić);
* a vertex with three edges is a hexagon; the flip moves it to the opposite corner of the
  small cube; the energy change is counted on the twelve edges before and after.

It makes 1.2e7 attempts a second. Because it shares no code with M1 to M3, agreement is a test
of both. Every move from every one of the 13,888 states of the 29-tile cell leads to the same
state with the same energy change in both (116,656 moves); the energies of long runs agree
with a recount by the M3 energy on cells up to 9,349 tiles; the width and the wave powers
agree with the M2 functions to rounding. The fractions of the four outcomes of an attempt at
beta = 1 on 199 tiles (19% accepted, 21% refused thermally, 59% not a hexagon, 0.7% index
rule) are those the pilot found with the first sampler.

## 5. Error bars

**The low reading of the windowed correlation time (found in M4) is a truncation.** Wolff's
automatic window stops the sum of the autocorrelation function where a single decay time of
about 1.5 tau_int would have fallen below the noise. Applied to the *exact* autocorrelation
function of the energy of the 36-tile patch (from the full table of the chain) it gives 1.96
for runs of 100,000 sweeps, against the exact 2.077: the 5% that M4 measured. The patch has a
slow tail of small weight (rho = 0.012 still at 20 sweeps). For the mean index of the 29-tile
cell at beta = 3 the same cut gives 3.3 against 12.3.

**Repair** (this milestone's own device, not Wolff's or Sokal's). After Wolff's window closes, the last two thirds of it are split into two equal
stretches. If the second still stands above its noise, the ratio of the two sums gives the
decay time of the tail, and the window is moved out to where *that* time falls below the
noise. Repeated until nothing changes. Result on eight fixtures with exact answers, 24 runs
of 100,000 sweeps each (`docs/m5/logs/error_tools.log`): the mean windowed time is within 2%
of the exact one for four of the five energies and 2.01% high for the fifth (patch: +1.2% and
-0.3% where it was -4.8% and -7.0%), the mean index at beta = 2 reads 2.49 against 2.50 (was
1.92), at beta = 3 13.6 against 12.3 (was 3.3), and over all 192 runs the deviations in units
of the quoted error have rms 1.17, largest 3.7 (were rms 30, largest 96). In short runs the
step could take noise for a tail and then sum noise only; it now refuses an extension that
lowers the sum. That makes it one-sided, and the reading of a series with a single decay time
comes out 1 to 2% high. The price: on a series with one decay time the step takes noise for a
tail about once in eight runs and the quoted error of tau then grows; the value stays right.

**Plateau rule on real chains.** See Section 8.

## 6. Size and strain

On a periodic cell flips cannot change the phason strain, and the cells of Tang and Jarić have
a small strain that falls as 1/N along the family 76 to 3,571 [P, their Eq. 6.10]. So along
that family a correction for size and one for strain cannot be told apart. They separate them
with three supercells (2 x 2 and 3 x 3 copies of the 76-tile cell, 2 x 2 of the 199-tile
cell): same strain, larger size. M5 does the same at beta = 1 (exit test, part 4).

Which power of the strain? At zero temperature the energy of the four-level model is linear in
the strain (their Eq. 3.3). At a temperature where the phason field is unlocked the free
energy is quadratic in it (their Eq. 2.26), and so is the energy. The quadratic form is
therefore the one quoted at beta = 1, with the linear form beside it.

For the curve against temperature a line in 1/N through the basic cells is used: along the
family both corrections fall at least as fast as 1/N.

## 7. Results against the published numbers

All numbers are from `docs/m5/logs/exit_test.log`; the protocol and the full record are in
`docs/m5/exit-test.md`. 576 chains: five basic cells at fourteen temperatures and three
supercells at beta = 1, eight chains each (two from the ideal cell, two from its half-turn
image, four from a random tiling).

**Energy at beta = 1.** All eight cells agree with Fig. 17 within 0.0006, well inside the
reading error of the figure and their bar of 0.001. The two lines of equal strain have the
slopes -1.398(23) and -1.410(55); the paper quotes about -1.45 for both. At infinite size and
zero strain we find 0.1601(1), where the error is the spread between three ways of removing
the strain, against their 0.1600. The data reject a correction linear in the strain
(chi-square 25 on 3) and accept a quadratic one (5.7 on 3): at beta = 1 the energy behaves as
that of a phase with a free phason field (Section 6).

**Energy against temperature.** At infinite size, from a line in 1/N through the cells of 199
to 3,571 tiles: within 0.0002 of Eq. 6.12 for beta below 1 and of Eq. 6.11 at beta = 1 and
1.25; below Eq. 6.11 by 0.0002 to 0.0006 from beta = 1.5 to 3 and by 0.0007 at 3.5 and 4.
From beta = 1.75 on the four cells do not lie on a line in 1/N (chi-square 63 and more on 2),
so the last digits of the extrapolated values are not established. In relative terms the
published fit is 5% above our value at beta = 3 and 15% above at 3.5; in units of the
published error of the energy (0.0005) that is 1.2 and 1.4, so not a disagreement. Tang and
Jarić give the reason for the trouble themselves (p. 4542): the strain energy is linear when
the forced mismatches outnumber the thermal ones and quadratic otherwise, and from beta of
about 1.75 the small cells cross from one regime to the other, so one line in 1/N through all
cells must fail. Their fit is an
expansion fitted to their points, which are not printed, so this is a statement about the fit
formula at its low-temperature end and not about their data.

**Specific heat.** The largest cell agrees with all thirteen points of Fig. 19. The maximum on
our grid is 0.2649(13) at beta = 2; the derivative of their fit has its maximum, 0.268, at
beta = 1.91.

**Entropy.** The integral of the infinite-size energy gives 0.3914 per tile at infinite
temperature (above the lowest states), against their 0.393(2): consistent, but our number has no error estimate yet (the size
extrapolation is not clean at low temperature). The 29-tile cell, where the
answer is known exactly, tests the integration: 0.20946(4) against 0.20942.

**Stiffness at infinite temperature.** K = 0.739(5) from the longest wave of 3,571 tiles, and
0.745 on average over the three longest waves of the three largest cells, against the
published 0.740(32). The slope of the width against ln N over all five cells gives K = 0.772;
the three largest cells give 0.760. The wave estimate is the better one: it does not mix
sizes and it is free of the ideal cell's own roughness there (below 1% of the power).

## 8. The plateau rule on real chains

M4's rule calls a blocking curve flat when two neighbouring levels agree within their own
uncertainty on both sides. On series cut from the exact autocorrelation function it missed 2
runs in 100. On real chains (200 chains per fixture and length, `error_tools.log`):

| run length in correlation times | plateau found, even quantities on the cells | error / true error where found |
|---|---|---|
| 300 | 1 to 70% | 0.74 to 0.91 |
| 1,000 | 70 to 95% | 0.95 to 0.97 |
| 3,000 | 90 to 97.5% | 0.99 to 1.00 |
| 10,000 | 98 to 99% | 1.00 to 1.01 |
| 30,000 | 98 to 100% | 1.00 to 1.01 |

So a found plateau in a run of 1,000 correlation times or more is a sound error bar, and a
run without one is usually just short. For the mean index, which is odd under the half turn
and carries the slow mode, the plateau is found far later (in 41 to 47% of runs of 3,000 of
its own integrated times, 92 to 99% at 30,000), and where it is found early the error is 10 to
20% small. The reason is that the integrated time understates the slowest time of such a
quantity: at beta = 3 on the 29-tile cell its integrated time is 12 sweeps and its slowest
mode 125. Run lengths for an odd quantity must be set from the slowest mode. Without a
plateau the tool now reports the largest level with 32 blocks or more: for even quantities 1.07 to 1.19
of the true error at 1,000 correlation times and beyond (0.78 to 1.16 for the mean index),
and down to 0.5 at 300.

## 9. Correlation times

Slowest of the measured even quantities (energy, width, six longest waves), in sweeps, from
the pilot (`times.json`):

| tiles | beta 0 | beta 1 | beta 2 | beta 3 | beta 3.5 | beta 4 |
|---:|---:|---:|---:|---:|---:|---:|
| 76 | 5 | 4 | 8 | 3 | 3 | 3 |
| 199 | 17 | 8 | 12 | 10 | 7 | 11 |
| 521 | 38 | 20 | 18 | 20 | 14 | 19 |
| 1,364 | 91 | 47 | 31 | 65 | 76 | 190 |
| 3,571 | 290 | 121 | 74 | 132 | 125 | not run |

(Rounded; the file has every value with its error.) At infinite temperature the slowest
quantity is always one of the longest waves and its time grows in proportion to the number of
tiles, 0.07 to 0.08 sweeps per tile, as a diffusing wave must (time proportional to 1/q
squared). The energy needs 2 to 3 sweeps on 76 tiles at every temperature and up to 65 on 3,571
tiles (at beta = 0; 15 to 44 below). Each value is from one pilot chain and good to about 10
to 20%. On the cells up to 521 tiles cooling does not slow the even quantities: the two
mismatches that the cell forces move at no cost and carry the tiling around. On 1,364 tiles
the time triples between beta = 3 and 4. The production chains were 2,500 slowest times long
(1,000 for the three coldest points of the two largest cells: 1,364 tiles at beta = 3.5 and 4,
3,571 tiles at 3.5).

A trap met on the way: a series read every d sweeps cannot show a correlation time below d/2.
The first exploration read the cold chains too coarsely and returned this floor as if it were
a measurement. The pilot now reads again more closely until the time is at least two reading
intervals.

## 10. The width at low temperature, and the question of an ordered phase

Strandburg and Dressel reported an ordered phase below T = 0.5 (beta = 2) in a related model
(by the brain map's notes their energy counts single- and double-arrow violations alike, so
it is not the four-level model; their paper was not read on the page for this milestone); Tang
and Jarić found none down to their lowest temperature, with a stiffness that grows as
exp(2 beta) and stays finite. Their Fig. 22 shows the slope of the width against ln N times
exp(2 beta) rising to a plateau near 1.1. The plan asked M5 to look.

**What the committed test found.** The slope over all five cells follows Fig. 22 up to
beta = 1.5 and falls below it from 1.75 on; at beta = 3.5 it is zero. The line of the exit
test failed.

**Why.** Tang and Jarić subtract "the corresponding zero-temperature value" of the width
(p. 4541). We had read this as the width of the ideal tiling of the cell. That is not the
zero-temperature value. The lowest level of a periodic cell is a set of states joined by
flips of cost 0, because the two mismatches that the cell forces move freely, and the
equilibrium width at zero temperature is the average over this set. Both cross-checks of M5 (Independent review; References, note 19) found this and measured
the average; `zero_temperature.py` repeats it with walks at
beta = 60, where only cost-0 moves happen. The average W0 exceeds the ideal tiling's width by
0.0083 on 76 tiles, 0.0008 on 199, 0.0017 on 521, 0.0005 on 1,364 and nothing on 3,571. These
are small numbers, but at beta = 3 the whole thermal width of a cell is of the same size.

**With the right subtraction.** The same widths of the same chains, with W0 subtracted and
the criterion unchanged, agree with Fig. 22 at all thirteen temperatures: 0.707(2), 0.784(2),
0.848(3), 0.928(4), 0.950(7), 0.949(15) at beta = 1.75, 2, 2.25, 2.5, 3, 3.5 against
0.737(35), 0.802(50), 0.930(70), 1.002(90), 1.10(30), 1.10(40). The product rises and levels
off at 0.93 to 0.95 from beta = 2.5 on, with a systematic error of about 0.03 from the choice
of cells and weights (the line in ln N is still rejected by chi-square: the small cells are
not in the asymptotic law). Their figure still rises there, to 1.1, inside errors of 0.3 to
0.4; they remark on that upward trend against their own prediction (Eq. 5.18). With errors
25 to 40 times smaller the trend stops at beta = 2.5. That would be a small new result; it
needs the 9,349-tile cell at beta = 3 and 3.5 before it is claimed. References also compared
our corrected widths with the points of their Fig. 21 one by one: they agree on all five
cells, so their fit did use all five. The line of the exit test remains failed as
committed; this is its second outcome, obtained after a reviewer's finding.

**Wave by wave.** The same correction for the power of each wave gives the thermal part of
the stiffness. On every cell and at every temperature from beta = 2 to 4 the three longest
waves agree with each other, and K exp(-2 beta) is nearly independent of the temperature at
fixed size:

| tiles | beta 2 | beta 2.5 | beta 3 | beta 3.5 |
|---:|---:|---:|---:|---:|
| 76 | 0.44 | 0.44 | 0.42 | 0.43 |
| 199 | 0.32 | 0.32 | 0.31 | 0.31 |
| 521 | 0.25 | 0.24 | 0.25 | 0.25 |
| 1,364 | 0.224 | 0.205 | 0.209 | 0.215 |
| 3,571 | 0.216 | 0.187 | 0.180 | 0.187 |

(mean of the three longest waves; errors from 0.002 on the largest cell to 0.1 on the
smallest at beta = 3.5, `zero_temperature.log`). Fig. 22 corresponds to 0.145 at its plateau.

**One more cell** (`docs/m5/addendum-9349.md`, protocol committed before the runs). The
9,349-tile cell at beta = 2.5, 3, 3.5 shows that the levelling near 0.94 is made by the small
cells. Slope times exp(2 beta) from the three largest cells (1,364, 3,571, 9,349), where the
line in ln N is acceptable: 0.994(11), 1.130(9), 1.150(17), against Fig. 22: 1.00(9),
1.10(30), 1.10(40). It rises between 2.5 and 3 as their figure does. The thermal stiffness
of the longest waves of the new cell is K exp(-2 beta) = 0.181, 0.167, 0.165, lower than on
3,571 tiles (0.187, 0.180, 0.187).

The same cell corrects the energies of Section 7 at low temperature. The energy per tile is
not monotonic in the size there (beta = 3: 0.01594, 0.01167, 0.01103, 0.01135, 0.01162 from
199 to 9,349 tiles), so the line in 1/N gave infinite-size values that were too low. The new
cell lies 0.00015, 0.00012, 0.00003 above Eq. 6.11 at beta = 2.5, 3, 3.5, inside the
published error of 0.0005. The published fit is right; our "5% and 15% below" is withdrawn.

**Conclusion, with its limits.** In the four-level model the width grows with the size on
every cell up to 9,349 tiles down to beta = 3.5, at the rate of Tang and Jarić's Fig. 22, and
the thermal stiffness of the longest waves falls as the cell grows, where a locked phase
would show a stiffness growing without bound. No sign of locking. This confirms Tang and
Jarić for their model and adds nothing beyond their figure except smaller errors. It does
not test Strandburg and Dressel, whose model is a different one. Not decided: whether the
product levels off above beta = 3, and the limit of the stiffness for an infinite tiling.
A fit of the width over all cells has a systematic error of at least 0.1 at beta of 3 and
more; only fits to the largest cells may be quoted.

## 11. The odd slow mode, found

M4 found that at low temperature the slowest mode of the small cells is odd under the half
turn and invisible to the energy; the mean vertex index followed it with a correlation of only
0.30 on 29 tiles. M5 looked for a quantity that sees it (`odd_quantity.py`).

A flip moves the mean perpendicular coordinate of the tiling, so the tiling as a whole has a
position x in perpendicular space. Two positions that differ by a shift of the form T w, with
w an integer vector of zero sum, describe the same tiling moved along itself; x is therefore a
point on a torus, the plane modulo the lattice L of these shifts (its cell has an area of
17.1/N). The half turn sends x to x0 - x. An odd quantity is then s_b = sin(b . (x - x0/2))
for b in the lattice reciprocal to L. On the 29-tile cell the best single s_b has a
correlation of 0.87 (beta = 2) and 0.90 (beta = 3) with the exact slowest mode, and the best
combination of three reaches 0.95 and 0.96; on 11 tiles 0.95 and 0.99.

So the slow mode is the position of the whole tiling in perpendicular space: the two sets of
lowest states sit at mirrored places on the torus, and to pass from one to the other the
tiling must cross states of higher energy. This is a statement about exact tables of two
small cells. On the 76- and 199-tile cells the exit test followed the mean index only: zero
within errors except one group of two chains at beta = 4 on 76 tiles (+0.0059). References
explained it (note 19, C3): the two sets have a mean index of 2.5 +- 1/76, the odd mode
decays in 95, 241, 744 sweeps at beta = 3, 3.5, 4 on 76 tiles, growing as exp(2 beta), and
our chains of 10,000 sweeps were 13 such times long. The value is 1.4 true standard errors
from expectation.

## 12. The rim of a fixed-outline patch

The pilot found 0.1469(4) per tile at beta = 1 in the 4,406-tile patch with a pinned rim,
against 0.160 in the bulk. `ring_profile.py` repeats the run with M4's sampler (eight chains,
12,000 sweeps each after 3,000 discarded) and counts mismatches in rings three edge lengths
wide by their distance from the outline: whole patch 0.14681(11), and

| distance from the outline | energy per tile |
|---|---|
| 0 to 3 | 0.1045(2) |
| 3 to 6 | 0.1576(3) |
| 6 to 9 | 0.1467(3) |
| 9 to 12 | 0.1603(3) |
| 12 to 15 | 0.1668(3) |
| 15 to 18 | 0.1567(4) |
| 18 to 21 | 0.1594(4) |
| 21 to the centre | 0.1597(6) |

The deficit sits in the outermost ring, where edges on the outline cost nothing and 223 tiles
are pinned. Beyond nine edge lengths the rings average 0.161, the bulk value. The rings do
not fall smoothly: a mismatch is counted at the middle of its edge and a tile at its centre,
so neighbouring rings trade counts, and the values of single rings carry a systematic error of
about 0.005 that their statistical errors do not show. For M7 to M9: energies of open patches
must be compared ring by ring or in the interior, never as a whole with the bulk.

## 13. Limits of this milestone

* Two lines of the exit test failed (Fig. 22 at low temperature; trust of the longest wave at
  two points) and two lines of the error-tool calibration failed narrowly. They are listed in
  exit-test.md and left as they are.
* Published numbers taken from figures (17, 19, 22) carry our reading error; the comparison
  has no power below it. The exact 29-tile targets are the precision test of the sampler.
* Size extrapolation against temperature is a straight line in 1/N that the data reject from
  beta = 1.75 on, and the 9,349-tile cell shows that it gave values too low by up to 0.0008 at
  beta of 2.5 and more. The entropy integral inherits a small error from this (not estimated).
* The low-temperature stiffness and the agreement with Fig. 22 come from an analysis made
  after the results were seen and after the Independent review; the committed line failed.
* The odd quantity was tested on exact tables of 11 and 29 tiles only.
* Sources not read on the page in this milestone: Strandburg and Dressel (their claim is taken
  from Tang and Jarić's account and the brain map); Wolff 2004 and Sokal's notes (as in M4).
