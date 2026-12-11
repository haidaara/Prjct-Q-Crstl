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

**Repair.** After Wolff's window closes, the last two thirds of it are split into two equal
stretches. If the second still stands above its noise, the ratio of the two sums gives the
decay time of the tail, and the window is moved out to where *that* time falls below the
noise. Repeated until nothing changes. Result on eight fixtures with exact answers, 24 runs
of 100,000 sweeps each (`docs/m5/logs/error_tools.log`): the mean windowed time is within 2%
of the exact one for every energy (patch: -0.8% where it was -4.8% and -7.0%), the mean index
at beta = 2 reads 2.49 against 2.50 (was 1.92), at beta = 3 13.5 against 12.3 (was 3.3), and
over all 192 runs the deviations in units of the quoted error have rms 1.11, largest 3.7 (were
rms 30, largest 96). The price: on a series with one decay time the step takes noise for a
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
