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
