# M8 research note: a cold front that moves through a disordered tiling

Milestone M8 of the master plan (rev 288), route 8a. The question in one sentence: when order
spreads because a cold zone moves over a hot, disordered tiling, how good is the order it
leaves behind, how does that depend on the speed of the front, and does the front do anything
that cooling the whole sample at once would not do?

This is an **ordering front**, not growth by attachment. The number of tiles is fixed, there
is no surface at which tiles arrive, and the hot tiling stands in for the liquid. Route 8b
(attachment) is decided after this milestone.

How each source was read is stated in Section 8. "Extract" means a machine summary of the
page or its abstract, not my own reading of it.

## 1. What is known about moving cold fronts

**Cooling everywhere at once (Kibble and Zurek).** A system cooled through a transition at a
finite rate cannot follow equilibrium once its relaxation time is longer than the time left.
It freezes in patches of the size the correlation length had at that moment. Slower cooling
gives larger patches and fewer defects (del Campo and Zurek 2014, extract).

**A front that moves.** When the temperature is not uniform, the part that is already ordered
can hand its choice of order to its neighbour. Whether it does depends on two speeds: the
speed v of the front, and the speed s at which a choice of order can spread; an upper bound for it is
s = (correlation length) / (relaxation time) at the moment of freezing. For v above s every place chooses for
itself and the result is that of uniform cooling. For v below s the choice can be inherited and the formation of
defects is suppressed (del Campo and Zurek 2014, Sec. 9, Eqs. 37 to 39, read on the page by the References thread;
Dziarmaga, Laguna and Zurek 1999, extract). Their case is a continuous transition at a finite temperature, with defects
that are topological. So the common expectation is: **a slow front leaves fewer defects than
uniform cooling at the same local rate.**

**When the transition is at zero temperature.** Krapivsky (2010, extract) cools the
one-dimensional Ising chain, which orders only at T = 0. The domain walls that remain follow a
power of the cooling rate, with a logarithm for schedules in which the wall density falls
exponentially. The four-level Penrose model is of this kind: Tang and Jarić (1990) find
long-range order only at T = 0, so there is no temperature at which an ordered side and a
disordered side meet at a sharp transition. The first part of the expectation above can
therefore fail here, and Section 4 says how.

**Growth of random tilings.** Joseph and Elser (1997, 2000; read) let a square-triangle tiling
grow at a fluctuating surface. Slower growth gives a stiffer tiling, which comes near the equilibrium
value and stays below it; the strain left by growth vanishes with the speed; the distance between tears in the
grown tiling is of the order D / v, with D the diffusion constant of the phasons (1997, Eq. 3 and its derivation; the form printed in
2000, Eq. 3, has D as a factor).
They measure stiffness only from waves along the front, because along the growth direction the
sample records "the statistics of a one-dimensional random walk". In a ten-fold rectangle-triangle tiling with a restricted
number of levels and periodic boundaries they meet a growth instability (2000, p. 255). Our model has four levels, so the plan
asks for a check of it.

**Phason waves relax slowly.** A phason wave of wave number p relaxes at the rate D p^2
(Henley 1991, Sec. 6.5, read by the References thread). A front of speed v that meets a wave
of length L along its line has the time L / v to smooth it, against a relaxation time
L^2 / (4 pi^2 D).

**Growth in other models of quasicrystals.** Achim, Schmiedeberg and Löwen (arXiv:1405.5434, extract)
grow 10- and 12-fold quasicrystals from a seed in a phase-field-crystal model. Near the triple
point (weak driving force) growth is free of defects and the seed is continued exactly; far from it, local
defects, phason flips in groups, appear in numbers that rise steeply with the driving force. So also there
slow growth is good growth, for growth by attachment at a broad front. Hielscher, Martinsons,
Schmiedeberg and Kapfer (arXiv:1906.07045, extract) find in a particle model that the perfect
tiling is far from equilibrium at every temperature they study, and that single particles move by flips whose rate
follows an activation law.

## 2. What M5 to M7 already fix

* Equilibrium mismatches per tile: e(beta) = (2 beta - 1.3838) exp(-2 beta) + (2 beta +
  2.1820) exp(-4 beta) (Tang and Jarić Eq. 6.11, met by M5). At beta 4 this is 0.0022, so 21
  mismatches on 9,349 tiles; at beta 6 it is 0.00007, less than one.
* Stiffness K: 0.76 to 0.77 at beta 0, 2.54 to 2.60 at beta 1, 10.4 to 11.3 at beta 2 (gates).
* A quench to zero temperature ends in traps: a pair of opposite mismatches on one ribbon that
  sits in two worms that do not join (M6 and its cross-check). At inverse temperature beta a
  trap lasts about 0.23 exp(2 beta) sweeps: 690 sweeps at beta 4 and 37,000 at beta 6.
* On a periodic cell every ribbon is closed and its net side never changes (M7). Mismatches
  come and go only in opposite pairs. The mismatches the cell cannot lose ("singles") are
  counted by the ribbon bound: 4 on the cell used here.
* Next to a pinned region the position of the tiling relative to it is the slowest coordinate
  (gates). A front that starts at a pinned seed must record it.

## 3. The set-up

Take a long periodic cell with height H across the front and width W along it. A strip of
ideal tiling at height 0 is pinned: the seed. The rest is brought to infinite temperature with
the seed in place. Then two mirror fronts run outward from the seed, up and down, and meet at
height H/2. The inverse temperature at distance y from the seed line is

    beta(y, t) = beta_c * clip((Y(t) + w - y) / w, 0, 1),        Y(t) = Y(0) + v t,

cold (beta_c) up to Y, hot (beta = 0) beyond Y + w, linear between. Three numbers describe a
front: its speed v, the width w of its temperature ramp, and the cold temperature beta_c.

**Local history.** A place that the ramp passes is cooled linearly in beta during
theta = w / v sweeps. The **matched control** is the whole cell cooled with the same history:
beta = beta_c * min(1, t / theta) everywhere. Whatever differs between front and control at
equal time since the cold end passed is the front's own doing. This is the comparison the plan
asks for. The second control is the instant quench, theta = 0.

**Temperature of a flip.** With a temperature that varies in space, the forward and the
reverse move must read the same temperature. The kernel reads it at the centre of the hexagon,
which is the same before and after the flip.

## 4. What to expect here

**Uniform cooling.** Mismatches of free pairs diffuse and annihilate. The distance between
them grows as exp(beta) and the time to cross it as exp(2 beta), so cooling at the rate
R = beta_c / theta falls out of equilibrium when exp(-2 beta) is about R / D, and leaves a
density of the order (R / D) times a logarithm. This is an estimate, not a result.

**The front.** Two effects compete, and they act on different things.

1. *Mismatches cross the front.* In the time it takes the front to pass, mismatches diffuse
   sideways. The number that decides is Pe = v w / (2 D beta_c): the time to diffuse over the
   distance on which the density changes by a factor e, divided by the time in which the
   ramp cools a place by that factor. For Pe well above 1 the front is uniform cooling with a
   delay. For Pe below 1 the warm side keeps feeding mismatches into the cold side, which then
   holds **more** of them than the matched control. There is nothing that would make the
   feeding work the other way round, because the warm side is always the richer one.
2. *The cold side is a stiff wall.* Long waves in the warm side are pinned where they touch
   it. For a slow front the waves **along** the front line are smoothed before they freeze.
   **Across** it, each new row takes over the position of the row before plus a small random
   step, so the tiling drifts away from the seed like a random walk (Joseph and Elser).

D here is the diffusion constant of a mismatch, not the relaxation constant of phason waves.
Measured on this cell at zero temperature (`scripts/m8/mismatch_walk.py`): 1.2 to 1.3 square
edge lengths per sweep over distances of 2 to 6, falling to about 0.6 over 40. A mismatch
moves by flips that cost nothing, which are accepted at every temperature, so the cold side does
not slow it down. With D = 1.2 and beta_c = 6, Pe = 1 at v = 1.4 for w = 10.

A second length is D / v, how far mismatches spread while the front advances by the same
distance. For v = 0.1 it is 12 edge lengths, for v = 0.01 it is 120, more than the front travels
on our cell (69). Behind a slow front there is therefore no place that is "far away" from the
warm side. What a slow front leaves can only be judged on the finished cell.

So the expected suppression by a slow front should be seen, if anywhere, in the long waves along the front
line, and **not** in the count of mismatches. (The runs of Section 7 did not find it in the waves either.)

This does not contradict Kibble and Zurek; their expectation is about another object. First, mismatches are not topological
defects: they are thermal excitations, which a warm region makes all the time in pairs and which flips move and remove. The topological
defects of a tiling, dislocations and tears, cannot arise from flips. Second, there is no transition at a finite temperature and no small
set of choices to inherit: the order here is a continuous displacement.

**What stays behind.** Far behind the front the free pairs are gone and the trapped ones
remain. They live 0.23 exp(2 beta_c) sweeps. If the cold side is warm enough to open traps
within the time the front takes to pass, the front also repairs; if it is colder, the traps
and the drift they hold are frozen in. The cold temperature then matters as much as the speed.

## 5. What the pilot runs showed

Pilot runs have seeds `m8/pilot/...`; they are not results. Cell of 9,349 tiles, H = 137.5,
W = 55.2 edge lengths. Densities are mismatches per 1,000 tiles, errors in brackets (the first version of this
section counted by area; converted with 1.231 tiles per unit area).

*Instant front (w = 0), no seed, 8 runs per speed.* At equal time since it passed, the density
agrees with that of the uniform quench within the errors of 8 runs at every speed tried (0.003 to 0.1).

*Ramped fronts against the matched control, no seed, beta_c = 6, 12 runs each.* First column:
within a quarter of theta behind the cold end.

| theta | front w = 3 | front w = 10 | front w = 30 | uniform |
|---|---|---|---|---|
| 30 | 86 | 63 | 60 | 60 |
| 120 | 60 | 30 | 26 | 24 |
| 480 | 52 | 18 | 9.3 | 8 |

The narrow front leaves more, and the front approaches the control as it widens. The values of
Pe are, from the top, 0.02, 0.23, 2.1; 0.005, 0.06, 0.5; 0.001, 0.014, 0.13. The order of the excess
follows Pe.

*The hot start matters for the control.* These runs began after 1,500 hot sweeps. The References
thread repeated the table with 20 hot sweeps: the same fronts, but only half the mismatches in
the uniform control (note 24). The reason is the memory of the ideal tiling. At theta = 120 the control gives
11.5(0.6), 19.3(0.8), 27.5(0.7), 27.2(1.1) after 20, 200, 2,000 and 20,000 hot sweeps, while the
fronts of w = 3 and 10 stay where they are. After 20 sweeps the long waves of the hot tiling have
not grown yet, so uniform cooling only has to repair short distances; a front that takes 13,000 sweeps to
cross the cell gives them the time. For the production runs the hot start is five times the
slowest time of the hot tiling, which is its sliding away from the pinned strip: 14,400
sweeps (pilot, four chains of 160,000).

*Long waves after the whole cell is cold (24 runs), theta = 120.* 1/K of the longest wave along
the front line: 0.013(2), 0.024(4), 0.034(7) for w = 3, 10, 30 against 0.062(8) after uniform
cooling. Across the front, third wave, theta = 480: 0.173(34), 0.142(40), 0.061(14) against
0.040(9). Smoother along, rougher across. **Not confirmed:** in the production runs, with a seed and hot starts of 72,000 sweeps, the wave
along the front line is not smaller behind the front than after uniform cooling (Section 7).

*With a pinned seed, w = 10 (8 runs per point).* Density 10 to 20 and 40 to 55 behind the cold
end, and the mean square drift of a row 40 edge lengths from the seed:

| v | density at 10-20 | at 40-55 | drift, beta_c = 6 | density at 10-20 | at 40-55 | drift, beta_c = 4 |
|---|---|---|---|---|---|---|
| 1 | 71 | 42 | 0.83 | 73 | 41 | 0.78 |
| 0.3 | 34 | 20 | 0.73 | 37 | 21 | 0.72 |
| 0.1 | 18 | 13 | 0.57 | 18 | 14 | 0.60 |
| 0.03 | 11.0(1.3) | 10.6(1.6) | 0.39 | 10.0(0.8) | 8.9(0.8) | 0.21 |
| 0.01 | 9.8(1.8) | 8.5(1.2) | 0.39 | 8.4(0.4) | 8.5(1.0) | 0.21 |
| 0.003 | 5.0(0.6) | 7.5(1.4) | 0.16 | 6.3(0.4) | 4.1(0.4) | 0.02 |

(The left three columns are for beta_c = 6.) The density falls as the front slows. Far behind a slow and very cold front it stops falling:
what is left does not heal. With the warmer cold side the slowest front follows the seed.

*Relaxation of the longest waves in equilibrium* (measured again after the pilot, `scripts/m8/wave_rates.py`, log `wave_rates.log`; the pilot's
first values were up to a third too high):

| beta | 0 | 0.5 | 1 | 1.5 | 2 | 2.5 | 3 |
|---|---|---|---|---|---|---|---|
| K | 0.760(0.011) | 1.338(0.021) | 2.586(0.035) | 5.219(0.061) | 10.982(0.220) | 25.070(0.341) | 55.672(0.954) |
| D, square edge lengths per sweep | 0.153(0.005) | 0.262(0.006) | 0.362(0.007) | 0.438(0.007) | 0.496(0.024) | 0.536(0.003) | 0.489(0.011) |

K agrees with the gates' values at beta 0, 1 and 2 (Section 2). D rises by a factor of three and then stays near 0.5. The errors of D are
from four groups of chains; the single waves scatter more than that, by up to a quarter at beta 3.

*A linear wave theory with these K and D and no fitted number* (`scripts/m8/wave_theory.py`, log `wave_theory.log`) gives the drift of the rows 34 to 49.
For fast fronts it agrees with the production runs: at v = 1, 3 and 10 the six differences are within 2.0 standard errors (cold side 4, v = 1: runs
0.978(0.114), theory 0.9959). Close to the seed it is too low also at v = 1 (figure `drift_from_the_seed.png`). For v = 0.3 and slower it fails
completely: with cold side 4 at v = 0.01 it gives 0.0028 where the runs have 0.188(0.035), with cold side 6 almost nothing. It
assumes that the cold tiling still flows as in equilibrium. The runs say that it does not: what drift is there when the cold arrives, mostly
stays. I read this as the memory held by single mismatches and traps, but have not tested it.

## 6. An exact statement: which mismatches a front has to leave

A ribbon is a row of tiles that share edges of one direction e_a. M7 gives each mismatch on it a
side, +1 or -1, and a balance law for the whole ribbon (`docs/m7/research-note.md`, Section 3). The proof
adds up one tile at a time, so it also holds for any piece of a ribbon. The two facts about single
tiles that it uses:

* *One single-arrow rung.* A tile (a, b) has two rungs of family a, one a step e_b above the other, so
  their lower ends have indices i and i + 1. A tile of the four-level model has its lowest corner at
  index 1 or 2, so i is 1 or 2. A rung carries the single arrow when its lower end has index 2. Exactly
  one of the two does.
* *The lean belongs to the shape.* Let q be the sign of that arrow if its rung is the front one for a walker
  along the ribbon, and minus it if it is the back one. Raising the tile by one index changes which rung is
  the single one, and with it the angle at the obtuse corner that the arrow points to: both signs turn over, and
  q stays. So q depends only on the pair (a, b): with g = +1 if +e_b leads forwards and -1 if backwards,
  and b - a = 1, 2, 3, 4 (mod 5), q = -g, +g, +g, -g (M7, Lemma; found again by `src/measures/ribbons.py` for
  every tile it meets, which stops if it is ever wrong).

**Statement.** Cut a ribbon of family a at two rungs. Let net be the sum of the sides of the
mismatches strictly between them. Let s_in and s_out be the arrow signs that the first and the last
tile of the piece put on the two cut rungs (0 if the rung carries a double arrow or none). Let d be
the displacement in the lattice from the first cut rung to the second, with parts d_par in the plane
of the tiling and d_perp in the conjugate plane. Then, in every state,

    2 net + s_out - s_in = -(2 / sqrt 5) (d_par . e_a - d_perp . e_a^perp).

*Proof.* Every tile (a, b) has exactly one single-arrow rung among its two rungs of family a (first
fact). Its signed contribution q depends only on the pair (a, b) and on g (second fact). Adding q
along the piece counts every inner single-arrow rung twice when it is mismatched, with its side, and
zero times when it is matched. Each cut rung is counted once. This is the left side. On the right, a tile moves the cut by g e_b. For b - a = 1, 2, 3, 4 the difference
e_b . e_a - e_b^perp . e_a^perp is +, -, -, + (sqrt 5) / 2, and -(2 / sqrt 5) g times it is q. The sum
over the tiles is the right side. QED.

**Corollary (drift and mismatches).** Let x = d_par . e_a, the distance by which the ribbon drifts
along its own edges over the piece. Then

    | net + (2 / sqrt 5) x | <= 1.

*Proof.* d is a sum of steps +-e_b with b different from a. Let m be the sum of its five components.
Because cos 72 + cos 144 = -1/2, the two projections of a step along e_a add to minus a half of its
component, so d_perp . e_a^perp = -m / 2 - x. The statement becomes
net = -(2 / sqrt 5) x - m / (2 sqrt 5) + (s_in - s_out) / 2. The lower index of a rung is 1, 2 or 3,
and s is not 0 only at 2. Both cut rungs at 2: m = 0 and the last term is at most 1. One of them at
2: |m| = 1, and at most 1 / (2 sqrt 5) + 1/2 = 0.72. Neither: |m| <= 2, at most 0.45. QED.

What it says for a front:

* A piece of ribbon without mismatches drifts by at most sqrt 5 / 2 = 1.12 edge lengths, however
  long it is. A piece that drifts by x holds at least (2 / sqrt 5) |x| - 1 mismatches.
* Behind the front the ribbons are held at the seed. At the front they join the hot tiling, whose
  ribbons wander. If the ribbon crosses the front line at a distance x from where the seed would have it,
  the cold piece behind the front holds that charge, within 1, and no flip inside the piece can remove
  it, as long as the cut rungs stay where they are. It leaves only across the front line. So a drift by x forces at least
  (2 / sqrt 5) |x| - 1 single mismatches on the piece. The other single ones (up to 1 per piece) lie within the slack of the bound; summed over the many
  pieces behind the line they are the larger part (Section 3.8 of the record: at v = 0.003 the drift forces 4.3(0.8) of 21.2(1.5) single
  mismatches). Pairs (+1 and -1 on the same piece) are the part that annealing at rest can still remove, or that sits in traps.
* In the finished periodic cell the ribbons close, so the charge of each is fixed by the cell, and
  the sections cut by the two meeting fronts exchange the rest where they meet.

**The same in the phason field.** Put x = -m / 2 - d_perp . e_a^perp into the last formula:

    net = (2 / sqrt 5) d_perp . e_a^perp + m / (2 sqrt 5) + (s_in - s_out) / 2,

so also | net - (2 / sqrt 5) d_perp . e_a^perp | <= 1. The net side between two edges of a ribbon is the
difference of the perpendicular-space height h of the tiling between them, taken along the
ribbon's own direction, in units of sqrt 5 / 2 and up to 1. In words: a mismatch is one step of
the phason field along its ribbon, up or down. An ideal stretch has steps that cancel to within 1.

**An expectation that did not hold on our cells.** If the long waves of h have the elastic free energy
(K / 2) [(grad h_1)^2 + (grad h_2)^2] (Tang and Jaric Eq. 2.26), the mean square of the difference of one
component over a distance r grows as ln(r) / (pi K). The end term m / (2 sqrt 5) + (s_in - s_out) / 2 stays
bounded, so <net^2> should approach a slope of 4 / (5 pi K) against ln r for very long pieces. I first
wrote that counting mismatches in this way measures K. It does not on these cells:

* gate G54 C (another hand, own program): K = 0.675(4) and 0.686(6) at beta 0 on 3,571 and 9,349 tiles, against
  0.766(8) from waves and width, 10 to 12% too low; <net^2> is not a straight line in ln r, with dips every four
  to five edge lengths far outside the errors;
* my own check (`scripts/m8/charge_stiffness.py`, log `docs/m8/logs/charge_stiffness.log`, 3,571 tiles): 0.762(22) at beta 0,
  which only looked right because its error is large, and 4.88(8) at beta 2, half of the known 10.4 to 11.3.

The end term is not small beside a logarithm, and it is not independent of the height difference. What
stands is the exact statement and its bound. What can be said of screening is only the bound itself: the net
side of a piece follows the height difference of its ends within 1, however many mismatches it holds.

The statement is checked in `tests/m8/test_ribbon_pieces.py` on random pieces of all ribbons of a
199-tile cell at three temperatures, and by gate G54 A on every piece in all 13,888 states of the 29-tile
cell (6,582,912 pieces; the bound 1 is reached).

**What is new here and what is not.** It is a corollary of the balance law, not a new law. The References thread (note 25 and its
addendum) names two older results that hold the same content in part, and they are to be cited wherever the statement is used:

* Socolar, Lubensky and Steinhardt (1986, Sec. IV, Eq. 18, Fig. 9) count jags in the rows of a tiling, one jag for each unit by which
  the phason coordinate changes along the row, for ideal grids and without signs.
* Tang and Jaric (1990, Fig. 3b, Eqs. 3.1 to 3.3) pair the shapes along a row and bound the mismatches of a whole set of rows from
  the tile counts.

What was not found in the sources read is the exact form with a sign, for any piece of a ribbon in any state, and the bound by the drift in the
plane. It is Theorem 4' in the note of pull request 21, with its proof checked there by another hand.

## 7. What M8 measures because of this, and what came out

1. Mismatch density behind the front at equal distance and at equal time since it passed, for
   speeds from 0.003 to 1, with the matched uniform cooling and the instant quench from the
   **same** hot starts.
2. The same at other widths of the ramp, to test that Pe decides.
3. The drift from the seed row by row, and the waves along and across the front.
4. Cold temperatures from 2 to 6, each followed by the same short quench, to separate frozen
   from thermal mismatches: which cold side leaves the best tiling at a given speed?
5. Cells of different width W, for steady state and for the instability of Joseph and Elser.
6. The heat-bath rule at one speed, to see that the sign of the effect is not a property of
   the Metropolis rule.

**What came out** (3,320 runs; the record with every number is `docs/m8/exit-test.md`, Section 3):

* The slower the front, the fewer mismatches at equal distance behind it. Compared with uniform cooling of the same local history
  it leaves **more** just behind it: with the control read at the same distance from the seed line 2.55(0.28) times as many at v = 0.003 (cold side 6),
  1.65(0.10) at 0.01, 1.17(0.04) at 0.1 and 1.01(0.01) at 1; with the control read over the whole free part, as the protocol has it, 2.15(0.24), 1.39(0.09),
  1.15(0.03) and 1.02(0.01). The factor at v = 0.003 also depends on the part of the way that is read, about 2.1 to 2.7; the excess and its order
  with the speed do not. How far back it reaches, front and control read at the same place, ramp 10: for v = 0.01 and faster none is found from 30 edge lengths on (above 35%
  excluded at v = 0.01, above 21% for faster fronts), and between 10 and 30 the ratios are 0.99 to 1.10. At v = 0.003 it is still 1.65(0.11) at 30 to 55 with cold side 4, and 1.23(0.19)
  with 6, too uncertain to tell. Behind a ramp of 3 it is larger between 10 and 30: 1.31(0.10) at v = 0.01, 1.16(0.04) at 0.1.
* The finished cell of a front is in no comparison better than that of uniform cooling by three standard errors. The runs exclude an advantage
  above 24% (three standard errors; 13% for v = 0.3 and faster), not a smaller one. This is at equal total time; a place behind the front has then been
  cold for about half as long as in the control. With the cold side at beta 4 slow fronts end worse.
* At the slowest speed most of the excess is mismatches without a partner on their piece of ribbon behind the line: 0.81(0.13) of it with cold
  side 6, 0.65(0.08) with 4. At v = 0.1 it is half. This is consistent with mismatches that come from the hot side, but does not tell whether
  they walk in later or were left when the place cooled. Front and control are cut at the same line.
* The best cold side for a front of v = 0.01 is at beta 3 to 3.5, not the coldest: there the traps open while the front passes.
* The waves along the front line are not smoother than after uniform cooling.
* That Pe orders the excess: the criterion for it failed (rank correlation -0.72, limit -0.8), because the cell was too short for the widest
  ramp. New runs that are read only while a hot part is left, with lines fixed beforehand, confirm the order (-0.97); that Pe
  alone fixes the size of the excess is not shown (Section 5 of the record).

## 8. Sources and how they were read

| Source | Read |
|---|---|
| Tang and Jarić, Phys. Rev. B 41, 4524 (1990) | on the page, earlier milestones |
| Joseph and Elser, Phys. Rev. Lett. 79, 1066 (1997) | whole paper, text layer; checked by the References thread, note 27 |
| Joseph and Elser, Mater. Sci. Eng. A 294-296, 254 (2000) | whole paper, text layer |
| Socolar, Lubensky and Steinhardt, Phys. Rev. B 34, 3345 (1986) | by the References thread (note 25) |
| References thread, note 24 (`brain-map/24-m8-research-crosscheck.md`), check of the first version of this note | whole |
| Henley, in *Quasicrystals: The State of the Art* (1991), Secs. 6.5, 6.6, 11.8 | by the References thread (brain map 13, 20, 23) |
| del Campo and Zurek, arXiv:1310.1600 | Sec. 9 on the page by the References thread (`brain-map/27-m8-record-crosscheck.md`, Sec. 1) |
| Dziarmaga, Laguna and Zurek, cond-mat/9810396 | extract |
| Volovik, cond-mat/9905320 | extract |
| Krapivsky, arXiv:1001.0741 | extract |
| arXiv:2401.04342 (slowly quenched Ising chains) | extract |
| Hielscher, Martinsons, Schmiedeberg and Kapfer, arXiv:1906.07045 | extract |
| Achim, Schmiedeberg and Löwen, arXiv:1405.5434 | extract |
| Gómez-Ruiz and del Campo, arXiv:1805.00525 (quantum chain, front against speed of sound) | extract |
| Han et al., Nature Communications 12, 5790 (2021) | extract |

Before the paper, the extracts in this table must be read on the page.
