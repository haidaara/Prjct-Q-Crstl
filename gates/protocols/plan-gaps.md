# Where the gates ran narrower than the plan of 11 December, and what runs now

Written by the gates thread on 25 December 2026 after the audit of past checks
(https://claude.ai/artifact/Sw9j2FB5W7VnhqikuuSfBy, fix 5). The plan of 11 December
(https://claude.ai/artifact/51mZWzmpAsy722gGV3FDAR) asked in eight gates for more than the
protocols of stage 3 and 4 then fixed and ran. The protocols say what ran; nobody had
listed the difference. I checked each row of the audit's table against the plan's text and
the protocols: all eight are right. None of the narrower runs was presented as the wider
one, but "passes" in the final report read as if the plan had been met.

Decision: every missing part runs, with the pass lines below, fixed here before any of
them runs. They are numbered as the gate with a letter P (for "plan"). Rules as in the
campaign (p > 0.001, one repeat with fresh seeds and four times the data at p > 0.01;
unjudged lines counted; the first verdicts of the gates stay as they are). Order of the
machine: after the gates of M8 and M9. Where a stored chain of M5 or of a gate already
holds the data, it is used and no new chain is run; the runner says which.

| Gate | Planned on 11 December | Ran | Runs now |
| --- | --- | --- | --- |
| G26 | four generators; correlation between the stream of picks and the stream of acceptances; a list of all text seeds of M4 to M7 | four generators against the exact law, two on a large cell; no correlation of the two streams; no seed list (shared seed names were found by ChatGPT's review and tested in G37 E) | G26P |
| G29 | 13 temperatures on three cells | 5 temperatures on 2 cells | G29P |
| G30 | every pair of neighbouring temperatures | four pairs | G30P |
| G32 | cells from 76 to 1,364 tiles | 29, 76 and 199 tiles | G32P |
| G35 | 199 and 1,364 tiles | 199 and 521 tiles | G35P |
| G36 | every stuck state tested for a way down | laws of the two samplers compared; M6 searched on 76 tiles | G36P |
| G37 | every M5 headline number from the halves of its chains and from chains a quarter as long | not done (G21 covers 76 tiles in part) | G37P |
| G45 | 50,000 events, equal event by event | 50 comparisons in 50,000 flips | G45P |

## G26P. The two streams, and the seeds
A. In the compiled kernel the stream that picks the vertex and the stream that accepts are
   read side by side for 1e7 attempts from each of 20 seeds: the correlation of the pick
   (as a fraction of n) with the acceptance number at lags -2 to 2 is zero, z lines with
   p > 0.001 (5 lines), and the 2 x 2 x 2 table (pick in the lower or upper half now and
   one attempt later, acceptance number below or above 1/2) is uniform, chi-square.
B. Every text seed of the production scripts of M4 to M7 is listed from the scripts and the
   stores (`gates/records/G26P_seeds.txt`): no seed string occurs in two runs that are meant
   to be independent. Known and recorded already: M5's chains of one seed number share
   their streams across cells and temperatures (G37 E); these are listed, not judged again.

## G29P. Fluctuation equals response at the 13 temperatures of M5 on three cells
As G29 (stage4.md), on 76, 199 and 521 tiles at every temperature of M5's scan for which
a neighbour on each side exists. Pass: as G29, each z line p > 0.001, and the sum of
squares over all lines of a cell p > 0.001.

## G30P. Every pair of neighbouring temperatures
As G30 on 76 and 199 tiles for every pair of neighbouring temperatures of M5's scan. A
pair whose histograms share fewer than three levels with at least 5 expected counts is
unjudged and counted. Pass: chi-square p > 0.001 for each judged pair; not more than a
fifth of the pairs unjudged.

## G32P. The counted coefficient on larger cells
The law of G32 needs the number of lowest tilings and of tilings one level up, counted
exactly. On 521 and 1,364 tiles the runner first says whether the count is within reach
(G32 line 0 needed the listing with a ceiling). If it is: as G32 at beta 5, 5.5 and 6,
z lines p > 0.001. If it is not, the line is recorded as "not run: the count is out of
reach", with the size of the listing where it stopped, and the plan's range is not met.

## G35P. The samplers on 1,364 tiles
As G35 on 1,364 tiles at beta 1 and 3: Metropolis, heat bath and rejection-free in the
compiled kernel, and the Python sampler with as many sweeps as two hours of one core give
(its error is its own). Energy, specific heat, width. Pass: every pair of samplers agrees,
z lines p > 0.001; a line whose three errors exceed 2% of the value is marked weak.

## G36P. Every stuck state, searched
From 1,000 quenches to zero temperature on 76 tiles and 200 on 199 tiles (seeds
`gates/G36P/<cell>/<k>`): every end state that is not a lowest tiling is searched breadth
first through moves that cost nothing for a state with a move that lowers the energy, the
whole component or up to 2e6 states. Pass: no stuck state has a way down. A component
that passes 2e6 states is unjudged and counted. Reported: sizes of the components and the
energies of the stuck states against M6's traps (8 at energy 4 and 32 at energy 6 on 76
tiles).

## G37P. Halves and quarters
For every headline number of M5's record that comes from chains (energy, specific heat
and width at the 13 temperatures on the cells of the scan; the list is taken from the
requote table): the value from the first half of every chain against the second half, and
from the first quarter against the last quarter. Pass: the differences are zero, z lines
with Student's law on the scatter of the eight chains, p > 0.001 each, and the sum of
squares per cell p > 0.001. Points flagged in the requote are listed and not judged.

## G45P. Event by event
The lab's engine against the Python core on 50,000 random events (the mix of G45),
compared after every event: energy, the set of mismatched edges, and the hash of the
tiling. Pass: equal at all 50,000. If one comparison costs more than 0.1 s the runner
compares the hash at every event and the full state at every 100th, and says so.

## Amendments and outcomes

### 25 December, 14:53 UTC: G37P, choices of the runner accepted before its run

All 768 chains of M5 are still on the runner's machine, so G37P, G30P and part of G29P
need no new chains. For G37P (`gates/g37p_halves.py`, committed before its run and tried
on made-up series only):
- One line per cell, quantity and split, each giving its smallest p; every single
  difference goes to `gates/records/logs/plan/G37P.csv`. A single point below p 0.001
  fails its line unless its repeat with 32 new chains gives p above 0.01.
- Energy, specific heat, width at the 72 points of the scan (14 temperatures with beta 0).
- Listed and not judged: the points flagged in `requote/m5.json` (76 tiles at beta 4 for
  energy and specific heat; specific heat at beta 3.5 on 1,364 and 3,571 tiles), and the
  specific heat at beta 0, which is 0 by its factor.
- The sum per cell turns each Student p into a normal score and judges as written. Chains
  of one seed number share their random numbers across temperatures (G37 E), so the points
  of a cell are not independent; the p from flipping whole seeds is printed beside the sum
  and does not judge. With eight seeds it cannot go below 1/128, so it could never fail
  the line of 0.001; it is there to show whether the sum is misled by the shared numbers.

### 25 December, 15:05 UTC: G37P passes, 40 of 40; six lines to add

Opened on befst5 a6c048d: `gates/records/G37P.json`, `logs/plan/G37P.log`,
`logs/plan/G37P.csv`, and the program `gates/g37p_halves.py` read whole (committed
14:52:51 UTC, my acceptance 14:53:12, the record 14:53:59; the run takes 25 seconds on the
stored chains).

- **G37P PASSES 40 of 40**: 30 lines of single differences (five cells, three quantities,
  halves and quarters) and 10 sums. Smallest single p 0.0041 (1,364 tiles, width at
  beta 1, quarters: 0.00301(0.00072)); with 414 judged differences one expects the
  smallest near 0.002. Lowest sum: 76 tiles, halves, 61.9 on 39, p 0.011 (0.06 by flipping
  whole seeds); the three quantities of one piece of chain are correlated, which the sum
  ignores. No repeat was needed.
- Recounted by me from the table: all 422 rows give the same p from their t with 7 degrees
  of freedom, and difference over error gives t; the ten sums come out the same (61.9,
  52.7, 37.1, 32.5, 32.4, 26.3, 39.6, 35.8, 28.9, 38.3). 8 rows are listed and not judged
  (76 tiles at beta 4, specific heat at 3.5 on 1,364 and 3,571 tiles), as fixed.
- Found in the table and in no line of the record: 18 judged rows for the three cells of
  Tang and Jaric's Fig. 17 (304, 684, 796 tiles at beta 1). They are headline numbers of
  M5 too. All 18 have p above 0.11 (sums 0.7, 1.5, 0.9, 2.1, 4.5, 1.4 on 3). The runner
  adds a line per cell and split (six lines) so that the record judges what its table
  holds. These lines are added with their values in view; they can only add a failure,
  not remove one.

### 25 December, 15:05 UTC: choices for G29P, G30P, G36P, G45P, before their runs

Programs on befst5 a6c048d, none has run on its own seeds. Accepted, with three conditions:
- G29P: the twelve inner temperatures 0.25 to 3.5 on 76, 199, 521 tiles, five
  temperatures 0.05 apart at each, 16 new chains each; G29's own stored chains for 521
  tiles at beta 1, 1.5, 2, 2.5, 3. Flagged points unjudged and counted. Accepted.
- G30P: 13 pairs on two cells, G30's three lines per pair. New chains with own seeds in
  place of M5's stored ones, because chains of one seed number share their random numbers
  at neighbouring temperatures and the test needs independent histograms: accepted, this
  is the stricter reading of "where a stored chain holds the data". Condition: a slope or
  fit line without three levels at 100 counts is recorded as unjudged and counted, never
  as passed; the reweighting line judges the pair.
- G36P: M6's quench of 8 N sweeps, the whole plateau or 2,000,000 states, each plateau
  listed again from three other states of it with the same size. Accepted. Condition: the
  energy at which a quench counts as finished is taken per cell from the exact lowest
  energy of M5's or M6's record, and the record names the source.
- G45P: an event is one Monte Carlo trial, kept or refused; 50,000 on the 199-tile cell
  and 50,000 on the patch of 4,406 tiles, the engine against a copy that only the core
  flips, energy and mismatched edges counted anew; second part, the page's own model
  against the engine at every event. Accepted. Condition: at G45's temperature, the number
  of kept flips is printed and is at least 10,000 on each layout, else the run goes on
  until it is.

### 25 December, 15:28 UTC: G37P with the six lines; choices for G26P, G35P, G32P

- G37P: record of 46 lines on befst5 b0f27b6, passes 46 of 46; the six new lines hold
  the 18 rows I had found (smallest p 0.119). First record kept:
  `logs/plan/G37P_first.json`, `.log` (40 of 40).
- G26P, accepted before its run. A: 76 vertices, each lag pooled over the 20 seeds, the
  table from disjoint pairs of attempts with 7 degrees of freedom; two planted faults of
  the streams must be refused (a line of power, added by the runner). B: every run from
  the scripts' own job lists, checked against the stores that still exist (M4 and M5
  whole; M6 and M7 dry runs only), every place that makes a sampler accounted for; two
  lines, no seed twice inside a condition, and none across conditions except M5's plain
  numbers. The runner expects the second to fail (M4's plateau calibration uses seeds 0
  to 199 for each of 15 series, its timing runs seed 1, M5's error tools the same numbers
  for both patch fixtures). It runs as written. For each shared seed the record says
  whether any number of a record combines the two runs as if independent: that decides
  the class (S1 if an error or a test assumes it, S3 if not).
- G35P, accepted: G35's rules, 16 chains; the Python sampler two hours a temperature as
  four chains (the error tool refuses one chain), Metropolis at beta 1 and rejection-free
  at beta 3, started from equilibrium; 36 pair lines.
- G32P: the exact number of tilings one level up needs the listing up to energy 6, by
  the runner's estimate 4e8 states on 521 tiles. Recorded as "not run: the count is out
  of reach", with the size where the listing stops; the plan's range of cells is not
  met, and the final report says so. Reported only, not a line: a sample on 521 tiles
  against the count taken up to energy 4, with the known shortfall of that count on 76
  and 199 tiles (0.3%) beside it.

### 25 December, 18:51 UTC: G26P judged: fails as written, 15 of 17; three notes of class S3

Opened: `gates/records/G26P.json`, `logs/plan/G26P.log` and `G26P_first.log` (the first
run, 12 of 14, kept) on befst5 7512bde.
- **A as I wrote it passes, 6 of 6, and proves less than I meant.** Correlation of pick and
  acceptance number at lags -2 to 2 on 20 x 10,000,000 pairs: z -0.14, -0.28, 0.15, 0.91,
  1.23 (smallest p 0.218; over the seeds the smallest p is 0.014 at lag +1); table of
  eight: chi-square 2.49 on 7, p 0.928. The runner planted the fault the line was written
  for, one stream used for both jobs, and the lags do not see it (z 1 and 1): the vertex
  is a remainder by 76 and the acceptance number the upper 53 bits of the 64, so one and
  the same number gives the two without correlation. **My line had no power against a
  shared stream; my error in the design.** The planted line stays failed in the record.
  Two lines were added after that run, both stricter: a fault the lags can see is seen
  (z 31.3 and 34.3), and the two streams are compared number by number: among the first
  10,000,000 numbers of each, for 20 seeds, no value in common (chance 0.22), while the
  pick stream moved by 1 and by 5,000,000 places is found whole. Limit: an overlap that
  begins beyond 10,000,000 numbers is not looked for; the two streams are filled from
  different seeds by splitmix64 (`src/sampler/fast/kernel.c`, line 40), read by me.
- **B: no seed twice inside one condition** holds (271,305 runs in 654 conditions).
  **B: no seed in two runs fails**, as expected before the run: six pairs of scripts
  share seeds beside M5's chains. Three share no number (the seeds reach the generators
  in different ways). Three share streams, each class S3 by the rule fixed at 15:28, since
  no error or test of a record treats the runs as independent:
  M4's 16 timing runs with seed 1; M4's plateau calibration, whose 15 kinds of series come
  from the same 200 sets of numbers, so its rows are not independent of each other and no
  number combines two rows; M5's error tools, where the 36-tile patch at beta 1 and at
  beta 0.5 uses the same 24 seeds. This last is the nearest case: one pass line pools all
  192 runs, rms z 1.17 against the limit 2. From `docs/m5/logs/error_tools.log` I formed
  it again from the eight fixtures (0.99, 1.12, 1.14, 1.00, 0.76, 0.80, 1.69, 1.54):
  1.17 with all, 1.11 without the patch at beta 0.5. A root mean square needs no
  independence for its value, and the line holds either way. No number of M4 to M7 changes.
- Stores against the list: M4 117 files, M5 768 chains, M6 133 conditions, M7 104
  conditions, all the same names; 49 places that make a stream, all accounted for.
- Outcome: **fails as written, 15 of 17** (first run 12 of 14); one failed line is the
  planted fault that shows the weakness of my line A, the other the expected sharing of
  seeds. Closed with the three notes; nothing to amend in a record of M4 to M7.

### 25 December, 19:55 UTC: G36P passes 4 of 4; G32P not run, the count is out of reach

Opened on befst5 b53b639: `G36P.json`, `logs/plan/G36P.log`, `G32P.json`.
- **G36P passes, 4 of 4.** 76 tiles: 126 of 1,000 quenches stuck, none has a way down, no plateau
  above 2,000,000 states; the search from three other states of each plateau finds the same plateau.
  199 tiles: 42 of 200 stuck, none has a way down, largest plateau 185,072 states (M6 had left two
  undecided above 20,000). Reported: on 76 tiles 80 runs on plateaus of 8 states at energy 4 and 44
  on 32 states at energy 6, as M6's traps, **and 2 runs at energy 12 on a plateau of 2 states, a kind
  that M6's 48 traps did not contain.** M6's criterion 1.4 (every trap has a way out that climbs by 2
  at most) was judged on those 48 and is not known for this kind; class S3 until it is: the runner is
  asked for the depth of the traps at energy 12, and of those above energy 6 on 199 tiles, reported.
- **G32P: not run, the count is out of reach; 0 of 2, both unjudged, and the plan's range is not met
  beyond 199 tiles.** 521 tiles: 800 lowest tilings and 706,038 at energy 4 are listed in full; the
  level above would hold about 290,000,000 states and the listing was stopped at 2,000,001. 1,364
  tiles: stopped at 200,001 states already at energy 4. A sample against the count up to energy 4 on
  521 tiles is running, reported only, as accepted at 15:28.

### 25 December, 20:16 UTC: G45P passes 6 of 6; G30P: no line fails, 75 of 79, four unjudged

Opened on befst5 e49a104: `G45P.json`, `G30P.json` (every line read by program, the smallest p and
the six lines of the two pairs concerned by eye).
- **G45P passes, 6 of 6.** The lab's engine against a copy that only the core flips, at every event:
  199 tiles, 50,000 events with 12,566 kept flips; the patch of 4,406 tiles, 62,987 events with
  10,000 kept flips (the run went on until 10,000, as the condition of 15:05 asks); none differs.
  The page's own model against the engine: 198,101 and 294,127 events with 50,000 flips each, none
  differs, 500 whole states equal. A planted difference is seen at the first event after it in all
  four. Strength: an event-by-event equality has none to state; its limit is the two layouts and
  the two temperatures (2 and 1) it ran at.
- **G30P: 75 of 79 lines pass, 4 are unjudged and counted, none fails.** 13 neighbouring pairs on
  76 and 199 tiles, new chains with seeds of their own. Unjudged by the condition of 15:05 (fewer
  than three levels above 100 counts): slope and fit of the pairs beta 3.0/3.5 and 3.5/4.0 on 76
  tiles, where the histograms hold two levels. Their reweighting lines judge these two pairs and
  pass (chi-square 0.1 on 2, p 0.97; 1.3 on 2, p 0.52), so no pair is unjudged (0 of 26, limit a
  fifth). Smallest p of all lines 0.0149 (slope, 199 tiles, beta 0 and 0.25), then 0.0215 and 0.038;
  with 76 lines a smallest p near 1 in 76 is what chance gives. By the rule the record stands as
  incomplete in four lines, not as passed in 79.

### 25 December, 20:32 UTC: a ninth gap, G20P, found by the table of first forms

**G20P. The 44-tile supercell.** The plan of 11 December asks G20 on a 44-tile supercell and
allows a 22-tile cell only if the listing passes 5 million states, which was not shown; G20 ran on
22, 22 and 33 tiles after the listing of 44 tiles had passed 2.4 GB without ending. Pass line,
fixed before any new run: the runner first says whether the listing of the 44-tile supercell is
within reach of the present lister with a ceiling. If it is: the lines of G20 on that cell, as
written at 297b252, with line P at beta 0 as first written and at beta 1 beside it. If it is not:
recorded as "not run: the listing is out of reach", with the number of states where it stopped,
and the plan's cell is not met. Lowest priority, after M9's gates.

### 25 December, 20:38 UTC: four more gaps, found by the audit thread's check of the table of first forms

Source: `/mnt/project-files/audit-2025-12-25/gates-first-forms/check.md`. Pass lines fixed
here before any run; all at the lowest priority, after M9's gates.

**G24P. The error bar of the width.** The plan asks coverage of the error bars of energy,
specific heat, width and the odd quantity; G24, G24b and the certified part have no line for the
width W2, and the stiffness rests on it. As G24b's certified lines (R, Z, K, S, U as they stand
at d46ede9), for W2 on the conditions of G24b that have an exact value of W2 (29 tiles at beta 1,
2, 3 from the exact chain), 1,000 chains each at the certified length: coverage of the stated
error within the limits G24b uses for the energy. A condition whose chains the tool does not
trust is unjudged and counted.

**G34P. Elasticity at infinite temperature.** The plan asks, at beta 0: mode power flat in the
wave vector and equal in all directions, and the stiffness from the modes equal to that from
the width; G34 ran at beta 1 and 2 and kept the two routes as a record. At beta 0 on 521, 1,364
and 3,571 tiles, chains as G34 as amended (1,000 slow times of the quantity itself, else
unjudged): (A) the off-diagonal element of the mode tensor is zero and the two diagonal ones
agree, z lines; (B) the fit of the size law, as G34 B, two lines; (C) new: the stiffness from the
slope of the mode power against the stiffness from the growth of the width with ln N agree,
Welch, p > 0.001, with the usual repeat. No prediction is made for C: at beta 1 the two routes
differed in M2's record on small cells (vertex sum reads low). A failure of C is a finding on
how the stiffness is quoted, class decided when the numbers are in and before M10 uses them.

**G33, a sentence, no run.** The plan's control (two zones at different temperatures must
fail detailed balance) was replaced by a cooling run, which the gate sees (z -30.7). It is a
substitute with the same purpose; the plan's control itself was not run.

**G11, a sentence, no run.** The plan asks 1e10 attempts on the 11-tile cell; the gate ran
2e9 and extrapolated. The claim it supports is bounded by what was run.

**G35y. One line of G35 again.** "A 199 tiles, beta 3.0: s_b" with every sampler's chains
at least 800 of the quantity's own times long (heat bath 77.5 sweeps, Hastings 78.0), 16 chains
each (Python samplers 8), fresh seeds: the line as written in G35 A, p > 0.001. Until its
record is in, G35 stands as 53 passed and 1 unjudged.

### 25 December, 20:39 UTC: G35y, the unjudged rule fixed before its run

Asked by the audit thread after reading 3a06abf, and right: the pass line of G35y named
the length of the chains and not what happens when the chains are still not trusted,
which is the condition the first text of G35 named and the one that was let through
(heat bath 0 of 16). Fixed here, before the runner has started it:
- a sampler enters the line only if at least three in four of its chains are trusted by
  the tool (12 of 16; 6 of 8 for the Python samplers) and every chain holds at least 800
  of the quantity's own times, measured on the new chains themselves;
- if a sampler does not meet this, its chains are lengthened once, by a factor of four,
  with the same seeds continued; if it still does not, **the line is unjudged and
  counted**, and G35 stays incomplete. No reason written after the record lets it pass;
- the record prints, per sampler, the trusted count and the length in the quantity's own
  times, before and after a lengthening.

### 25 December, 20:53 UTC: the table of first forms corrected; G20P step one; G35y's program

- `gates/records/G01-G46_first_forms.md` at befst5 763b4cf: rows 15, 26, 45, 53 and 55 corrected
  and row 58 (G31) added, as the audit asked; read by me; `first_forms.py check` run by me on
  7bbb451: 87 commit times, 65 files, none missing.
- G35y: program `gates/g35y_odd_quantity.py` committed before its run (7bbb451) with the rule of
  20:40. The runner's choices, accepted: chains of 2,500 of the quantity's own times (Python
  samplers 1,400), the time measured chain by chain, a lengthened chain must repeat the first
  one reading by reading. It also made G35P stricter before its run: a line is unjudged where
  fewer than three in four chains of one of its samplers are trusted. Accepted.
- **G20P, step one (the runner's report; its record is judged when the lines have run): the
  listing of the 44-tile supercell is within reach.** By flips 200,358 states; without flips
  226,740. So line C of G20 will fail there as written, as it does on the cell "suv": 26,382
  tilings are not reached by flips from the others. That is the known fact that flips do not
  join all four-level tilings of a supercell (F1b C, the record of G20), now on a third cell;
  it bears on the open question of ergodicity, not on a milestone number. The remark in G20's
  docstring that 44 tiles hold about a million states was wrong.

### 25 December, 21:06 UTC: G34P, the runner's three choices accepted, and a line D added, all before its run

Program `gates/g34p_infinite_temperature.py` committed before its run; it runs after M9's gates.
- Accepted: (1) both tensors are judged in A, that of the six shortest waves themselves and
  G34's M of the whole width, 12 lines; B uses M's a(N) as in G34. (2) C: power / 2A against
  1/q^2 over the six shortest waves gives 1/K, the three cells joined to one constant; from the
  width 1/K = 2 pi times the slope of W2 against ln N; the two routes from different chains
  (16 each per cell); if the cells' slopes differ or W2 is no straight line in ln N
  (p <= 0.001), C is unjudged, not passed. (3) The slow time is the slowest of every judged
  quantity in a pilot and of M5's; 1,000 of them per chain.
- **Line D, added now (the plan's words "flat in the wave vector, equal in all directions"
  had no line in my text):** on each cell, q^2 times the power of the six shortest waves is one
  constant: chi-square of the six values about their weighted mean, p > 0.001 by the resampled
  law of stage 4, three lines. Prediction, before any number: holds on 3,571 tiles; unsure on
  521, where the waves are shorter and corrections of order q^2 to the continuum law are
  expected (M2 found the vertex sum reading low above |q| = 0.5). Class, fixed now: if a cell
  fails and the spread of the six values falls with the size of the cell, S3, a limit of the
  continuum law to be stated where the stiffness from modes is quoted; if it does not fall, S1
  for that stiffness.
- G24P stopped once at its own check before any number (the runner's loop lost 1.6e-12 of
  the width in a long chain); the loop is corrected, the limit stays, all chains start again.

### 25 December, 22:30 UTC: G24P passes, 18 of 18: the error bar of the width

`gates/records/G24P.json` on befst5 d5abe9c, every line read. The width W2 on 29 tiles at beta 1,
2, 3 against its exact mean, with the lines R, Z, K, S, U of G24b's certified part:
- R: the six rows of the energy of G24b come back text for text, so the chains are the same.
- K, certified groups at 4,000 energy times: 255, 255 and 256 of 256 groups certified; within one
  error 0.757, 0.710, 0.699, within two 0.965, 0.969, 0.988.
- S and U, single chains (2,048 at 4,000 and 1,000 at 16,000 energy times): within one error 0.672
  to 0.696, within two 0.954 to 0.963; all chains against the exact value z from -1.23 to +1.94;
  reported error over true scatter 0.995 to 1.040; trusted 96 to 99%.
The bar of the width is right to a few percent and not too small, on 29 tiles. Limit: one cell,
where the exact value exists; the width on the large cells, on which the stiffness rests, has
no exact value to be tested against, and its error there rests on this and on the scatter of
independent chains.

### 26 December, 00:43 UTC: G20P fails as written, 15 of 17; depth of the traps of G36P

Opened on befst5 7d8f30b: `gates/records/G20P.json` (all 17 lines read), the end of
`gates/records/logs/plan/G36P_depth.log`.

**G20P, the 44-tile supercell s2u2v: fails as written, 15 of 17.** The plan's cell is now met.
- **C fails, as said before the run** (entry of 25 December, 20:53). Without flips the cell has
  226,740 tilings, by flips from the ideal one 200,358. The 26,382 others are valid tilings,
  share no state with the listing and form a flip component of their own; their lowest energy
  is 16, that of the cell is 8. Class S3, a finding and not a fault of the code: flips do not
  join all four-level tilings of a supercell, now on a third cell. All tilings of the lowest
  levels 8 to 14 lie in the component the samplers walk in. It bears on the open question of
  ergodicity for the cells of the milestones, which stays open and is not answered by this.
- **P in its first form (beta 0) fails**: the weights without 1/k are not refused, p 0.737.
  At beta 0 the states with k > 1 are 0.28% of all, so 1,500 samples cannot see the missing
  weight; the runner wrote that down before the run. The line as first written had no power
  on this cell and stands as failed. Beside it, at beta 1, the same test refuses the weights
  without 1/k, p 1.0e-4. Class S3.
- K passes (k by census equal to k by the core's route, 22 classes of energy and k). B passes
  (exact balance with x^E/k: 0 violations; without 1/k 7,008 pairs violate it).
- The twelve lines of S pass, smallest p 0.15 (three samplers, beta 0, 0.5, 1, 2).
  **Strength, from the record's own numbers:** as a test of the weight 1/k these lines have
  power only where the wrong weights are refused: at beta 2 for all three samplers (p 1.8e-17,
  1.5e-20, 8.7e-7) and at beta 1 for `fast` (1.7e-5). At beta 1 `fast_general` gives 0.00102
  and the Python sampler 0.35; at beta 0 and 0.5 no sampler's data refuse them (0.13 to 0.74).
  So six of the twelve lines say nothing on 1/k, and the Python sampler's 1/k rests on one
  line. They still test the weights of the energy levels.

**Depth of the traps found in G36P (reported, no pass line; asked on 25 December).** All 168
traps have depth exactly 2. The two at energy 12 on 76 tiles leave by 6 flips; the largest,
energy 14 on 199 tiles with a plateau of 185,072 tilings, leaves by 11 flips after 12.7
million tilings had been listed. Every way was walked again in Python and its heights counted
by the core's energy; none disagrees. M6's statement that traps have depth 2 (criterion 1.4)
holds on these too. It is shown for the 168 traps found, not for all traps.

### 26 December, 02:20 UTC: G35y passes, so G35 is complete; G29P 38 of 39, one unjudged

Opened on befst5 c79b2d9: `gates/records/G35y.json`, `logs/plan/G35Y.log` (lines 20 to 28,
one per sampler), `gates/records/G29P.json` (all lines at beta 0.5, 3 and 3.5 and the three
sums read), `logs/plan/G29P.log` (the unjudged line and the last line).

**G35y passes, 1 of 1.** "A 199 tiles, beta 3.0: s_b", eight samplers, fresh seeds: mean
-0.0003, chi-square 10.3 on 7, p 0.061 by resampled chains (chi-square law 0.17).
- The rule of 25 December, 20:39, checked sampler by sampler from the log: trusted chains
  15, 16, 15, 15, 13 of 16 (12 asked) and 6, 8, 7 of 8 (6 asked); shortest chain in the
  quantity's own times 2,192, 2,012, 1,864, 1,536, 1,993, 1,523, 1,033, 1,109 (800 asked).
  Every sampler is in at the first length; no lengthening was needed.
- Strength: the largest values are the Python rejection-free sampler, +0.0162(0.0101), and
  the heat bath, +0.0106(0.0057). A difference of a compiled sampler from the others above
  about 0.03, and of a Python sampler above about 0.05, would have been seen.
- **G35 is complete with this: 53 lines passed on 23 December, the 54th passes here.** The
  judgement of 23 December on that line stays recorded as my easing after the result; this
  record replaces it and does not rest on it.

**G29P: 38 of 39 pass, none fails, 1 unjudged; the gate is INCOMPLETE in that one line.**
Fluctuation against response at the twelve inner temperatures of M5 on 76, 199 and 521 tiles.
- The unjudged line is 76 tiles at beta 3 (flag "c short"); its numbers, not judged: z -0.93.
- Smallest p of the judged points 0.028 (199 tiles, beta 0.5, z +2.29); the sums of z squared
  have p 0.61, 0.11 and 0.61.
- **Strength, from the record's numbers:** the error of the slope is under 1% of c at beta 0.5
  on 521 tiles (0.00038 of 0.0569) and about 2% on 76 tiles; at beta 3 it is 14%, 6% and 3% of
  c (from the fluctuations) on 76, 199 and 521 tiles, and at beta 3.5 it is 33%, 11% and 7%.
  So at beta 3.5 three errors are 21% on 521 tiles and the whole of c on 76: the lines at the
  two lowest temperatures pass and can see little.
- A remark of the runner, not a line: at beta 3 the slope lies above the fluctuations on all
  three cells, by 13, 10 and 6% (z -0.93, -1.71, -1.89). With twelve temperatures looked at
  that is not rare. If M10 quotes the specific heat at beta 3, both routes should be given.
- One unjudged line of 39 does not turn G29 over: G29 itself passed on its five temperatures,
  and no judged line fails. It is recorded as unjudged and not as passed.

### 26 December, 03:16 UTC: G34P fails as written, 17 of 18; class S3 by the rule fixed before its run

Opened on befst5 (merged at 090daa1): `gates/records/G34P.json` (all 18 lines read),
`gates/records/logs/plan/G34P_small_cells.log` (read whole), and the commit of the diagnostic,
639e68e, 03:02 UTC, whose docstring states its expectation before its run.

**G34P, elasticity at infinite temperature on 521, 1,364 and 3,571 tiles.**
- A passes, 12 of 12. Smallest p 0.0036: on 1,364 tiles the two diagonal elements of the
  tensor of the six shortest waves differ by 0.0075(0.0022) of a trace of 1.34, z +3.4. It
  passes the line and is the weakest pass of the gate.
- B passes, 2 of 2: a(N) = a_inf + A/N describes the cells (p 0.19), a_inf = +0.0004(0.0004).
- **C passes: the two routes to the stiffness agree.** 1/K from the modes 1.3325(0.0033),
  K 0.7505(0.0019); from the growth of the width with ln N 1.3295(0.0050), K 0.7522(0.0028);
  difference +0.0030(0.0060), p 0.61. Strength: a difference above 1.6% of 1/K would have
  been seen. I had made no prediction.
- **D fails on 521 tiles**, first run p 5e-05 and the repeat with 64 chains p 5e-05: q^2 times
  the power of the six shortest waves is not one constant there. Left of the spread after the
  errors: 0.73%, in the repeat 0.42%. D passes on 1,364 (p 0.16) and 3,571 tiles (p 0.027),
  nothing left, with errors of 0.4%. My prediction (holds on 3,571, unsure on 521) was right.

**Class.** The rule of 25 December, 21:06: S3 if the spread falls with the size of the cell,
S1 if it does not. The runner said rightly that the two passes do not show a fall by
themselves: with errors of 0.4% they would have refused the pattern of 521 tiles with a chance
of 0.2 to 0.3 only. So it ran a diagnostic on 76 and 199 tiles, 64 chains each, reported and
not a line. From its log:
- left of the spread: 3.29% on 76, 1.20% on 199, 0.42% on 521 tiles; it falls by 2.7 and 2.9
  from cell to cell, where 1/N gives 2.62;
- on 199 to 3,571 tiles a pattern that does not fall is refused (chi-square 312 on 15); one
  that falls as 1/N with a sign that changes from cell to cell fits (13.3 on 15, p 0.58);
  with 76 tiles included no form fits (178 on 20 at best).
**The spread falls with the size: class S3.** It is a limit of the continuum law on small
cells, to be stated wherever a stiffness from the modes is quoted: at infinite temperature the
six shortest waves of a cell give stiffnesses that differ by 3% on 76 tiles, 1% on 199 and
about half a percent on 521, and the one constant itself reads low there (K 0.740, 0.740,
0.743 against 0.7485 and 0.7487 on the two large cells). The quoted value should come from
1,364 tiles or more, or carry this.
- Not judged, the runner's reading: the alternating sign is that of the cell's own phason
  strain (Jeong and Steinhardt 1993, Eq. 6), so the stiffness would feel the strain linearly.
  A lead for the References thread and M10, not a result of this gate.

### 26 December, 03:50 UTC: G32P stays unjudged; a sample on 521 tiles, reported

Opened on befst5 4ab8dbf: `gates/records/G32P.json` (both lines and the key "sample,
reported"), the last 14 lines of `gates/records/logs/plan/G32P_sample.log`.

- **The pass line of G32P stays unjudged, 0 of 2,** as recorded on 25 December: the full count
  of the two lowest levels is out of reach on 521 tiles (the listing up to energy 6 would hold
  about 2.9e8 states) and on 1,364. The plan's range of cells is not met there. Nothing below
  changes that.
- Reported, not a line: on 521 tiles the lowest level has 800 tilings and the next at least
  706,038, from a count that stops at energy 4. Sampled (<E> - E0) exp(2 beta), 32 chains
  each, against the law built on that count: quotient 1.0045(0.0036) at beta 5,
  1.0038(0.0037) at 5.5, 0.9974(0.0064) at 6; the runner's mean 1.0032(0.0024). A count that
  stops at energy 4 misses 0.28% of the first level on 76 tiles and 0.32% on 199, so about
  +0.3% was expected. The sample agrees with that and with no shortfall; it does not measure
  the shortfall. A deviation of 0.7% from the law would have been seen at three errors.
- One number of the law is not counted for 521 tiles, the share of the second level, taken
  from 199 tiles (0.938); with independent excitations in its place the quotients are 1.0020,
  1.0029, 0.9970.
- Beside it, the stored means of G32 on 76 and 199 tiles against their full counts: six
  quotients from 0.992 to 1.054; the largest in errors is 199 tiles at beta 5,
  0.9954(0.0020), z 2.3.
- What this is worth: the low-temperature law of G32 is supported on 521 tiles to 0.7% by a
  sample against a partial count. It is not the gate the plan asked for, and it is recorded
  as support, not as a pass.

### 26 December, 04:41 UTC: G35P passes, 36 of 36; one point of M5's scan lies high (S3, note in M5's record)

Opened on befst5 694c202: `gates/records/G35P.json` (all 36 lines read),
`gates/records/logs/plan/M5_beside_gates.log` (first 30 lines, lines 75 to 87, the summary).

**G35P passes, 36 of 36.** 1,364 tiles at beta 1 and 3; plain, heat bath, open rejection-free
and the Python sampler; energy, specific heat, width; every pair.
- Smallest p 0.14; largest z 1.6, the specific heat at beta 3 of the Python sampler,
  0.1554 against 0.1535 to 0.1540 of the compiled ones.
- Trusted chains: at least 14 of 16 compiled and 3 of 4 Python in every line, so the stricter
  rule (three in four) is met; no repeat was needed.
- **Strength, from the record:** three errors are 0.09 to 0.16% of the energy at beta 1 and
  0.6 to 0.7% at beta 3; 0.01 to 0.2% of the width; 1.6 to 2.7% of the specific heat. Seven
  lines are marked weak (above 2%), all of the specific heat, six of them with Python.

**Beside it, found by the runner and not a line: M5's energy on 1,364 tiles at beta 1.**
M5's record has 0.159247(47). G35P's three compiled samplers give 0.159078(21), z +3.28; G29's own
chains 0.159053(37), z +3.23; the width of M5's chains is high by 2.9 errors. At the 41 points
that M5's scan shares with the gates' chains the sum of z squared of the energy is 35.5 on
41, and no other point has p below 0.05; the plain sampler with M5's settings and new seeds
gives the lower value.
- My judgement: **class S3.** One number of M5's record lies 3.5 combined errors from two
  independent determinations. One such point among 41 is not rare (about 0.2), and nothing
  points to a fault of the sampler, which the 36 lines above test on this very cell. It is
  not S1, because no quoted result moves: the infinite-size value goes from 0.16016(2) to
  0.16010(2) in the quadratic form (chi-square 1.9 in place of 5.6 on 3), and the quoted
  0.1601(1), whose error is the spread of the estimators, stands, as do all 11 lines of
  Section 3.2.
- Closed by a dated note in `docs/m5/exit-test.md`, Section 3.2, added on this branch with
  the numbers above and the log named. The table's value is left as it was measured.

**All plan gaps have run.** G41 on haidar's own Windows computer is the only gate left, and it
waits for haidar's word.

### 26 December, 04:43 UTC: three wordings on M5's energy corrected, on the runner's reading

The runner read my entry and the note in M5's record against its records. Numbers and class
are unchanged; three wordings of mine were wrong and are corrected in place, in the entry
above, in `gates/records/STATUS.md` and in `docs/m5/exit-test.md`:
1. 0.159078(21) is the mean of G35P's three compiled samplers, not of four; the Python
   sampler, 0.159064(74), is not in it (docstring of `gates/diagnostics/m5_beside_gates.py`,
   line 9, read by me).
2. "3.3 of its errors" was wrong: 3.3 and 3.2 are in combined errors against each set, 3.5
   combined errors against both together, and 3.7 in M5's own error alone (0.000175 over
   0.000047, computed by me). The texts now say 3.5 combined errors.
3. There are two independent sets of chains, G35P's and G29's, not three determinations.
