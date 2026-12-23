# M6 research note: annealing and healing in the four-level model

Written to become the annealing chapter of the thesis and the corresponding section of the
paper. Sections 1 to 6 were written before the production runs, Sections 7 on after them.
Legend for sources: **[P]** read on the page in this milestone, **[X]** read through a text
extract of the full paper (not page by page), **[N]** taken from the notes of the References
thread (brain map), **[C]** computed here.

## 1. The questions

M5 showed that the sampler reproduces the published equilibrium of the four-level model of
Tang and Jarić on their periodic cells. M6 leaves equilibrium. A tiling is disordered, by
heat, and then brought back; the questions are

1. how to cool: is a schedule needed at all, and which one;
2. how long healing takes, and how that grows with the size of the cell and the amount of
   damage;
3. whether the three zero-temperature quenches that stood above the lowest energy in M5
   (3 of 20 on 76 tiles) were traps or only slow;
4. how much of the answer belongs to the model and how much to the acceptance rule.

The model in one paragraph (as in M5). A rhombus tiling with periodic boundaries is lifted
to the five-dimensional lattice; the sum of the five coordinates of a vertex, its index, is
restricted to four consecutive values. Single arrows sit on the edges between index 2 and 3,
and the energy is the number of such edges on which the arrows of the two tiles disagree.
A move picks a vertex at random; if three tiles meet there, the hexagon they form is flipped
with the Metropolis probability, unless the flip would take the vertex out of the four
levels. A sweep is one attempt per vertex. On a periodic cell the lowest energy is 2, not 0:
the cell cannot hold a perfect Penrose tiling.

Because M6 is out of equilibrium, only the local flip dynamics itself may produce its
numbers; no tempering, no cluster move (Newman and Barkema, pp. 264 to 265 **[N]**, brain map
note 05). The compiled sampler of M5 is that dynamics, move for move the same as the M1 core
and the M4 sampler, so it is used here.

## 2. What was read again, and what it gave

**Tang and Jarić 1990, pp. 4539 to 4540 [P]** (text layer of the PDF, the passage on the
four-vertex runs). "Data were taken following a heating sequence, from beta = 4 to 2.5 at
increment 0.5, and from 2.5 to 0 at 0.25. As before, at each temperature the system was
equilibrated for a period of 2000 MC sweeps before data were taken. This seems to be
adequate, as no transient behavior was observed. We did some cooling runs to check the
presence of hysteresis effects, too. Within the statistical errors, the data so obtained
agree well with those from heating studies. The lowest energy state [containing two or more
(SS) bonds due to the periodic boundary conditions, which can be calculated using Eqs. (3.3)
and (6.6)] is always obtained as we continue the simulation down to very low temperatures."
And: "Carrying out the simulation at beta > 4 (or T < 0.25) is hindered by both the small
probability exp(-2 beta) for creating a pair of (SS) bonds, and the large system size
(approximately exp(2 beta) tiles) needed to begin to see the full effect of equilibrium
phason fluctuations."

Three things follow for M6. (a) "Always obtained" is a published claim about cooling that
can be tested with a number (part 5). (b) The two ingredients of M6 are already named: the
pair-creation probability exp(-2 beta), and the size exp(2 beta) at which a cell holds about
one thermal pair. (c) Their schedule is a *stepwise* one in beta, which is the first entry of
the schedule library.

**Bodini, Fernique and Regnault, "Quasicrystallization by stochastic flips" [P]** (Sections
3 to 5 of the HAL file). Their cooling process has a temperature that "starts from a very
high initial value T0 and then varies in a specified way (temperature schedule) up to reach
zero"; convergence "and its rate would moreover depend on the temperature schedule and on
x0". Because that is hard, they study a simplified process: "we choose uniformly at random a
flip which does not increase the number of mismatches. If there is no such flip, the process
stops." They note: "Ergodicity is however no more ensured by the flip-accessibility results
... because some flips are now forbidden. The notion of constrained flip-accessibility shall
be investigated." For planar (n to 2) tilings they conjecture from simulations that the
expected number of steps to zero mismatches is O(N^2) in the worst case and O(N^(3/2)) for
a uniformly random start; proven is O(N^3) for lozenges. Their Penrose section has one figure
and no number.

For M6: our zero-temperature quench is their simplified process with a different clock (we
pick among all vertices and count attempts; they pick among the flips that do not raise the
energy and count flips made). The count of accepted moves in our runs is their clock, so
both are recorded. Their open question, whether the simplified process can always finish,
gets an answer for the four-level model on periodic cells: it cannot (Section 3). Their
setting differs in three ways that forbid a direct comparison: a fixed outline, lowest
energy 0, and no restriction to four index levels.

**Socolar, Lubensky and Steinhardt 1986, Sec. III C, and Janot, pp. 312 to 313 [N]** (brain
map notes 03 and 07). A mismatch moves along its worm, one line of hexagons, by flips that
cost nothing, and disappears only when it meets a partner on the same line or leaves the
sample. On a periodic cell nothing can leave. Healing is then pairs finding each other by a
random walk on a line of length of order L = sqrt(N). The time for that is of order L^2 = N
steps of the walker, and a walker is moved about once per sweep (one of its two hexagons is
picked with probability 2/N per attempt), so the healing time should grow roughly as N
sweeps, or N^2 attempts. This is an expectation of mine from their picture, not a statement
of theirs.

**Kirkpatrick, Gelatt and Vecchi 1983 [X].** The annealing schedule is "the sequence of
temperatures and the number of rearrangements" attempted at each. Cooling must be slow where
the specific heat is large: "A large value of C signals a change in the state of order of a
system", and annealing a crystal means "spending a long time at temperatures in the vicinity
of the freezing point". Accepting only downhill moves "is like extremely rapid quenching
from high temperatures to" T = 0 and ends in metastable states. Their example lowers T by
the factor 0.9 per step. For M6: the geometric schedule with factor 0.9 is in the library;
and their rule of thumb is a constant to test against the model before use. The specific
heat of the four-level model peaks at beta = 2 (M5: 0.2649), without a transition, so the
rule would spend the time near beta = 2. Section 3 argues that this is the wrong place here.
Landau and Binder's warning **[N]** (Sec. 5.4.4, note 06) belongs with it: "it is very
difficult to judge whether the system has been cooled down sufficiently slowly".

**Hajek, tutorial survey of 1985 on his theorem [X].** A state is a local minimum "if no
state s' with V(s') < V(s) is reachable from s at height V(s)", and its depth "is the
smallest number E, E > 0, such that some state s' with V(s') < V(s) can be reached from s
at height V(s) + E". With d* the largest depth of a local minimum that is not a global one,
annealing reaches the global minima with probability tending to one if and only if the sum
over steps of exp(-d* / T_k) diverges; for T_k = c / log(1 + k) that means c >= d*. For M6
this turns "do we need a schedule" into a countable question: is there a state above the
lowest energy from which no path that never rises leads down, and how deep is it. On the 11-
and 29-tile cells there is none (exact listing, plan and brain map note 17), so d* = 0 there
and a quench at zero temperature always heals. Section 3 finds d* = 2 on 76 tiles.

**Newman and Barkema, ch. 9 to 11, and Landau and Binder, Sec. 10.4 [N]** (notes 05, 06).
Free motion first and activated motion later give two regimes, and one power law across both
misleads. The same energy with different acceptance rules gives different speeds. Quantities
after a quench need averages over 100 to 1,000 runs. These set the number of runs, the
second-rule experiment (part 7), and the reporting of quantiles instead of one mean time.

Not read: Nagao et al. 2015 and Zhou et al. 2026 play no part here (sweeps are not seconds;
plan). Kirkpatrick et al. and Hajek were not read page by page. Fernique and Regnault 2011
was not re-read; brain map note 17 is used.

## 3. What the pilot runs showed [C]

Pilot seeds only; every number here is repeated by the production runs with its interval.

**3.1 A quench at zero temperature either heals fast or not at all.** From a hot start, runs
that reach energy 2 do so within about half of N sweeps (medians 11, 28, 85, 204 sweeps on
76, 199, 521, 1,364 tiles). The others stand at energy 4, 6 or more after 20,000 sweeps:
30 of 200 on 76 tiles (M5 saw 3 of 20), about a fifth on 199, about half on 521 and 60% on
1,364. None on 29 tiles, as the exact listing demands.

**3.2 The stuck states are traps of depth 2.** For five stuck runs on 76 tiles everything
reachable by flips of cost 0 was listed: 8 states (energy 4) or 32 states (energy 6), none
with a lowering flip. If the energy may rise by 2 once, a lower state is reached in every
case. In Hajek's terms d* >= 2 on 76 tiles (it is 0 on 11 and 29), and Bodini and
co-workers' simplified process does not always finish in this model.

**3.3 The lowest level itself.** Listing by free flips from the ideal cell and from its
half-turn image gives two sets that share no state: 16 + 16 tilings on 29 tiles (known from
M4), 49 + 49 on 76, 144 + 144 on 199, 400 + 400 on 521, 1,089 + 1,089 on 1,364 and
2,916 + 2,916 on 3,571. These are 4^2, 7^2, 12^2, 20^2, 33^2, 54^2: each time the square of a
Fibonacci number minus one (5, 8, 13, 21, 34, 55). The natural reading is two forced
mismatches, each free to stand at F - 1 places on its own closed worm, independently. That
reading is mine and is not proven here.

**3.4 Holding at one temperature: a best temperature that falls with size.** Hot start, then
a fixed beta until energy 2 (24 to 48 runs):

| tiles | best beta | median sweeps there | never in 20,000 sweeps at | zero temperature: stuck |
|---|---|---|---|---|
| 76 | 2.5 to 4 | 11 | | 7 of 48 |
| 199 | 3 | 32 | | 9 of 48 |
| 521 | 3.5 | 105 | beta 2 (42 of 48) | 14 of 48 |
| 1,364 | 3.5 to 4 | 330 | beta <= 2.5 | 22 of 48 |
| 3,571 | 4 | 1,015 | beta <= 3 | 13 of 24 |

Two limits, as Tang and Jarić's sentence says. Too hot: the cell holds thermal pairs all the
time. At the end of their beta = 4 step the mean energy above 2 was 0.67 on 521 tiles and
5.25 on 3,571 (pilot), so about 4.4 N exp(-2 beta) mismatches; energy 2 is then reached only
as a fluctuation, and the wait explodes once that number is well above 1. Too cold: a run
that falls into a trap waits for a step up of 2, about exp(2 beta) sweeps (on 76 tiles the
longest wait was 231, 425, 4,396 sweeps at beta 3, 3.5, 4). The best temperature keeps
N exp(-2 beta) of order one, so it rises as half the logarithm of N.

**3.5 Cooling works at almost any rate.** Three kinds of schedule from T = 2 to T = 0.25
followed by zero temperature: with N sweeps in all, linear in beta healed 48 of 48 on 76,
521 and 1,364 tiles (24 of 24 on 3,571 with 4 N). Even N/4 sweeps healed 83 to 92%, where
the plain quench heals 40 to 85%. The curve of remaining mismatches against length therefore
needs short schedules to show any structure; lengths from N/16 to 16 N were chosen.

**3.6 The odd mode on 76 tiles.** 400 runs from each half-turn image; the difference between
the two groups decays as a single exponential after the first reading, with times near 100,
245 and 840 sweeps at beta = 3, 3.5, 4 for the exact set indicator, and the same within
errors for the torus quantities. The References thread's 95, 241, 744 (one run, two lags)
are confirmed in order of magnitude before any schedule uses them. No single torus quantity
has one sign on each set on 76 or 199 tiles (it has on 29); its average over a set is
+-0.62, which is enough for averages over runs but not to name the set of one state. The
set of a state is therefore read from the lists of 3.3.

**3.7 What the odd mode means for a schedule.** Passing from one set to the other needs the
same step up of 2 as leaving a trap. Both are the activated process of this model at low
temperature, with the same exp(2 beta). The time a schedule must grant at its cold end is
therefore of the order of the odd-mode time at that temperature, and that is how the low
temperature times of M6 are to be read.

## 4. Expectations written down before the production runs

1. Zero-temperature quench: stuck share above zero from 76 tiles on, rising with size; all
   stuck runs on 76 tiles are traps of depth 2.
2. Healed runs: time of order N sweeps (a power of N near 1 in sweeps, near 2 in attempts);
   accepted moves near the N^1.5 of Bodini and co-workers, if their conjecture carries over
   to a model it was not made for.
3. Odd-mode times near 100, 245, 840 sweeps; slope of ln(time) against beta near 2.
4. Best holding temperature rising by about 0.5 per factor e^1 = 2.7 in size.
5. Slow cooling heals essentially always; the specific-heat peak is *not* where the time is
   needed; time at the cold end is.
6. Healing after full damage takes as long as healing from a hot start: the model has no
   memory of the ideal tiling once it is scrambled.
7. Heat bath: the same traps (they are a property of the energy, not of the rule), times
   longer by a factor between 1 and 2 at zero temperature.

## 5. Design decisions

* **Healed** is energy 2 at the end of the schedule, after a zero-temperature stretch. The
  first-passage time to energy 2 is recorded at the flip, and unfinished runs are kept.
* **Zero temperature accepts free moves.** With moves of change < 0 only, 326 states of the
  29-tile cell would already be stuck (plan). Free moves are the motion of the mismatches.
* **Time is attempts**; temperature changes at preset attempt numbers; every schedule is a
  list of stages of whole sweeps.
* **Sizes in units of N sweeps.** Healing takes of order N sweeps, so schedule lengths,
  waits and quench lengths are multiples of N; this keeps the five sizes comparable.
* **Errors from independent runs only.** A run at low temperature relaxes in bursts
  (Independent review of M5), so no error bar is taken from inside a chain.
* **Ribbon measures are not built.** Healing here is decided by a handful of mismatches and
  by traps, which the energy and the plateau listing show directly. They are proposed for
  M7, where ribbons meet pores.
* **Regional damage is a heated disc inside a periodic cell.** Fixed outlines, pores and
  pins need the M4 sampler and belong to M7.

## 6. Open before the runs

Why the traps exist (which local arrangement holds a pair of mismatches apart); whether the
growth of the healing time with size is N with a logarithm or a larger power; whether the
stuck share tends to one for large cells.

## 7. Results of the production runs [C]

41,424 runs under the protocol of `exit-test.md` (commit `55b1ba2`, before production).
Exit test: 41 of 41 lines pass as committed, no amendment. All tables are in the record,
`exit-test.md` Section 3; this section says what they mean. Figures in `figures/`.

**7.1 Zero temperature is not enough (Fig. `traps_by_size`).** A quench that accepts only
moves of cost 0 or less heals every time on 29 tiles and gets stuck in 12, 22, 41, 54, 65%
of the runs on 76 to 3,571 tiles. On 76 tiles every one of the 48 stuck runs is a trap in
the strict sense: its closed set of states joined by free flips (8 states at energy 4, 32
at energy 6) contains no state with a lowering flip. This settles M5's question about its
3 stuck quenches of 20 (12% here, p = 0.73 against 3 of 20). On 199 tiles 87 of 89 are
traps and two are undecided; no plateau on any size showed a lowering flip.

Every trap on 76 tiles has depth 2: a path to energy 2 that never stands more than 2 above
the trap. In Hajek's terms the depth of the deepest local minimum seen is 2 (one accepted
step of cost 2), so, if no deeper trap exists (the theorem needs the largest depth over all local
minima, and only the traps met on 76 tiles were measured, so 2 is a lower bound and the
condition is shown necessary, not sufficient), cooling with beta rising no
faster than (1/2) ln t reaches the lowest energy with probability one [X]; any practical schedule is faster and is judged by
measurement.

The traps are not made by the rule that forbids flips leaving the four index levels: no
forbidden hexagon touches a mismatch in any trap state on 76 tiles (`trap_anatomy.py`).
What holds the mismatches apart was found by the References cross-check of M6 (brain-map
note 20, A1, its own listing code on 76 tiles; not rerun here): every mismatch is a rung of
one ribbon and has a side; a trap holds a pair of opposite sides on one ribbon, each in its
own worm, the worms not joined, so the pair moves freely and never meets. The way out
creates a new pair on another ribbon at cost 2. That the net side per ribbon is conserved is
proved for every periodic cell in the master plan (rev 273). This is the ribbon measure to build in M7.

**7.2 Which lowest tiling comes back.** The lowest states of a cell fall into two sets,
one holding the ideal cell and one its half-turn image, of 16, 49, 144, 400, 1,089, 2,916
states each on 29 to 3,571 tiles. These are (F - 1)^2 for the Fibonacci numbers F = 5, 8,
13, 21, 34, 55 (an observation; no derivation is offered here). Every healed run of M6, on
every size and under every protocol where it was read, ends in one of the two sets, never
in a third. The split is even within the committed bound on 76, 199 and 521 tiles; the
521-tile split (98 / 138) was followed up and closed as chance (record 3.9, item 5).

Healed runs have the equal-weight average width of the lowest states: 0.83528(3) after a
hold, 0.83530(4) after cooling, 0.83521(4) after a quench, against M5's W0 = 0.83531(8) on
1,364 tiles. So the zero-temperature reference of M5 (an average over all lowest tilings,
not the ideal tiling) is what annealing delivers. Healed cells keep about 10 of 1,364
vertices outside the window placed at the mean: a healed tiling is not the ideal tiling.

**7.3 The odd mode, remeasured (brief; References note 19).** Decay of the difference
between 2,000 runs from each half-turn image on 76 tiles: 102(6), 254(10), 663(35) sweeps
at beta = 3, 3.5, 4, the same from the exact set indicator and from the two torus
quantities. The References thread's 95, 241, 744 are confirmed within 20% or three errors;
the largest difference is at beta = 4 (663(35) against 744). Slope of ln(time) against
beta: 1.87(8), for one step of cost 2: 2. The Independent review measured the same times
by another route (autocorrelation in equilibrium): 98.4(3.8), 253(3), 688(7) sweeps, slope
1.95. The difference between 1.87 and 2 is within the spread between the two methods, not a
physical correction.

Read after the exit test: runs caught in a trap at a fixed temperature leave it with a time
constant of 107(28), 152(38), 891(238) sweeps at the same three temperatures on 76 tiles
(111, 225, 502 on 199), and 2,600 and 5,400 at beta 4.5 and 5. Leaving a trap and changing
set are the same activated step: same order of time, same exp(2 beta). The time a schedule
must grant at its cold end is the odd-mode time there.

**7.4 Holding at one temperature (Fig. `hold_time_by_temperature`).** Two limits, as
Tang and Jarić wrote [P]. Too hot, the cell is never free of thermal mismatches: no run of
200 healed on 1,364 tiles at beta 2.5 or below, none of 100 on 3,571 at beta 3 or below.
Too cold, the trapped share waits: on 76 tiles at beta 5, 14% are unhealed after 608
sweeps. The best temperature rises with size: beta 3 (76, 199), 3.5 to 4 (521), 3.5
(1,364), 4 (3,571). The temperatures chosen from the pilot were within a factor 1.17 of
the best measured median on every size.

**7.5 Cooling (Fig. `cooling_rate`): the plan's exit test.** With a schedule linear in beta
from 0 to 4 of 16 N sweeps, followed by zero temperature, the cell returns to energy 2 in
400 of 400 runs on 76 tiles (lower 95% bound 0.990), 400 of 400 on 521 (0.990), 397 of 400
on 1,364 (0.978) and 100 of 100 on 3,571 (0.963). The mean number of mismatches left falls
with the length of the schedule on every size and for all three kinds of schedule; at N/16
sweeps it is 0.3, 1.4, 3.2, 7.0 on the four sizes, at N sweeps 0.02 to 0.06. Linear in T
is the weakest kind at equal length, as it spends its steps hot.

Where the time goes makes no measurable difference at N sweeps in all: half of the time at
the specific-heat peak, half at the three coldest steps, or evenly spread heal 99.0, 97.0,
97.5% on 521 tiles and 96.0, 98.3, 97.3% on 1,364. Expectation 5 of Section 4 (time is
needed at the cold end, not at the peak) is **not supported**, and neither is the opposite
rule of Kirkpatrick and co-workers [X]: 400 runs per schedule cannot tell them apart.

**7.6 The published schedule.** With the fourteen temperatures of Tang and Jarić and 2,000
sweeps each, every run on 76 to 1,364 tiles and 99 of 100 on 3,571 reach energy 2 at some
attempt; with 22,000 sweeps each, all do. Their sentence that the lowest energy "is always
obtained" [P] holds in this sense. It does not mean the cell *stands* at energy 2 at
beta = 4: when that step ends, 196 of 200 runs do on 76 tiles, 153 of 200 on 521, 65 of 200
on 1,364 and 4 of 100 on 3,571, where the mean excess is 6.8 mismatches. These shares equal
exp(-excess/2) on every cell, so the thermal mismatches at beta = 4 are independent pairs.
The excess per vertex in units of exp(-8) rises with size (1.2 to 1.6 on the two smallest
cells, 3.1, 4.9, 5.3 to 5.6): small cells hold fewer thermal pairs per vertex.

**7.7 Healing after damage (Fig. `healing_time_by_size`).** An ideal cell heated for N
sweeps at beta = 0 and then held at its holding temperature heals with median 11.6, 32.0,
125, 398, 1,167 sweeps on 76 to 3,571 tiles (intervals in the record), the same as a cell
started hot (rank test, smallest p = 0.15): no memory of the ideal tiling survives the
damage. The growth is N^1.23(2) over the five sizes; the chi-square (10.8 on 3) and the
holding temperature changing with size say this is a description, not a law. Less damage
heals faster (beta 2, 1, 0: 216, 296, 398 sweeps on 1,364 tiles), and a hot disc of 10% or
30% of the cell heals in 175 or 252 sweeps against 398 for the whole cell: healing time is
not proportional to the damaged area.

**7.8 The process of Bodini, Fernique and Regnault as background.** Their conjecture, for a
different process on planar tilings without our index rule, is N^1.5 flips on average [P].
Healed zero-temperature quenches here take a mean number of accepted moves with local
exponent 1.83, 1.70, 1.62, 1.59, 1.54 between neighbouring sizes: falling towards 1.5, not
a single power (the fit gives 1.606(7) with chi-square 21 on 3). Only healed runs count,
and their share falls with size, so this is not a test of the conjecture.

**7.9 A second acceptance rule.** With the heat-bath rule the stuck shares are the same
(62 against 48 of 400 on 76 tiles, 166 against 164 on 521): the traps belong to the energy,
not to the rule. Healed quenches take 1.39 [1.26, 1.55] and 1.76 [1.61, 1.92] times as
long, inside the expected band from one to two.

**7.10 Order against time (Fig. `order_against_time`).** Energy, width and the count of
vertices outside the window fall together. The quench is the fastest of the three
protocols down to about 5 mismatches and then stops for ever (4.0(5) above 2 on average);
hold and cooling arrive at zero. The window count separates a trapped cell (48 vertices
outside) from a healed one (10) more clearly than the width does (0.0105 above W0).

## 8. Expectations of Section 4 against the results

| | Expectation | Result |
|---|---|---|
| 1 | traps from 76 tiles on, share rising, depth 2 | held |
| 2 | time near N^1 sweeps; moves near N^1.5 | N^1.08; local exponent 1.83 falling to 1.54 |
| 3 | odd-mode times near 100, 245, 840; slope 2 | 102, 254, 663; slope 1.87(8); 1.95 by the Independent review's route |
| 4 | best beta rising by about 0.5 per factor 2.7 in size | from 3 to 4 between 76 and 3,571 tiles (predicted 1.9; the minimum is flat) |
| 5 | time is needed at the cold end, not at the peak | not supported; no difference seen |
| 6 | no memory after full damage | held |
| 7 | heat bath: same traps, times 1 to 2 times longer | held |

## 9. Open after M6

* Whether the stuck share tends to one (it rises by
  about 0.1 per factor 2.6 in size up to 3,571 tiles).
* Whether the growth of the healing time is N with a logarithm or a power above 1; M6 has
  five sizes and a holding temperature that changes with size.
* Fixed outlines, pores and pins: M7. The compiled sampler does not have them.
* Sources read only as text extracts [X] (Kirkpatrick, Gelatt and Vecchi 1983; Hajek 1985)
  must be read on the page before the paper cites them.
