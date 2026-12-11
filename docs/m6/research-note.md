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
