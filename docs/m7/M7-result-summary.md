# M7 result summary for the cross-checks

Milestone M7 of the master plan (rev 277): healing with obstacles (pores and pinned
regions) in the four-level Penrose model. Branch `claude/project-thread-guj70a`, built on
the M6 branch (PR 11, head `d3317d6`). Written for the three reviews (References,
Independent review, ChatGPT), in the four parts asked for.

Where things are: protocol and record `docs/m7/exit-test.md`; thesis-style note
`docs/m7/research-note.md`; design `docs/m7/design.md`; plain-language lesson
`docs/m7/lesson.md`; logs `docs/m7/logs/`; figures `docs/m7/figures/`. To rerun:
`python scripts/m7/rings.py` (10 minutes), `python scripts/m7/exact_small.py` (1 minute),
`python scripts/m7/production.py` (9,072 runs, 5.8 core-hours, resumable), then
`python scripts/m7/exit_test.py` (never while production runs) and
`python scripts/m7/figures.py`; these last three take `--dry` for a tenth of the runs on
pilot seeds. Needs `pip install scipy matplotlib` and a C compiler.

*Wording changed on 25 December 2026 after the References cross-check (note 21): items 1.3
and 3, the table row on pores, and the reviewers' list. No number, criterion or verdict
changed. The densities next to pinned tiles below are the first ones and count edges that
cannot change; the values to quote are in Section 4 of the record (entry of 23 December).*

## Headline

* Exit test: **42 of 42 lines pass as committed.** Protocol commit `3921a46` before
  production; no amendment after it. One criterion (4.2) was changed after the dry run on
  pilot seeds and before the protocol commit (exit test, Section 1 item 6). 26 new unit
  tests pass (243 in all with M1 to M6).
* The plan's three items: (1) the clean control reproduces M6: M6's own code repeats M6's
  counts run for run, and M7's sampler agrees with it on stuck share, healed share and
  holding times (the last confirmed with 1,000 extra runs per sampler); (2) the conserved
  quantities hold in all 7,472 runs and agree with the listings of six small rings and of
  the 29-tile cell; (3) a table of 13 obstacle layouts and 3 controls, two schedules, 100
  seeds each, every number with its error.

| Quantity | This work | Reference |
|---|---|---|
| stuck quenches, 521 / 1,364 tiles, M6's code rerun | 164 / 216 of 400 | M6: 164 / 216 |
| the same, M7's sampler, other seeds | 154 / 208 of 400 | z = -0.7 / -0.6 |
| sweeps to energy 2 at beta 3.5, 1,364 tiles, 1,000 runs each | M7 376 [361, 395] | M6's sampler 379 [361, 391] |
| runs with all six conservation checks true | 7,472 of 7,472 | |
| lowest energy with a pinned region (5 layouts on cells) | 2 | ribbon bound 2 |
| lowest energy with a pore (6 layouts on cells) | 0, 1, 0, 0, 0, 0 | ribbon bound 0; with the wall angles 0, 1, 0, 0, 0, 0 |
| healed after fast cooling: clean / pinned radius 3, 6, 10 | 98 / 58, 85, 91 of 100 | |
| at lowest energy after fast cooling: pore radius 3, 6, 10 | 5, 40, 64 of 100 | |
| mismatches next to pinned tiles, relative to the same zone without them | 0.530(6), 0.501(14) at beta 2, 3 | pilot: about half |
| the same next to a pore wall | 0.892(7), 1.05(3) | |
| ring K (decagonal hole): tilings, heights, flip groups | 786, two (393 each), two | Kenyon 1993, Fig. 8 |

## 1. Physics

1. **A balance law per ribbon (own, research note Section 3).** Every tile has exactly one
   single-arrow rung on each of its two ribbons. With the side of a mismatch defined by the
   tile behind it, 2 net + exit - entry = D for every ribbon, D fixed by the ribbon's
   crossings. On a closed ribbon net = D / 2: the conserved sign of References note 20 and
   plan rev. 273 follows in two lines, and so do the two forced mismatches. On a ribbon cut
   by a pore or a rim the net side changes by one exactly when an arrow on the wall turns
   over. Asserted for every ribbon of every final state.
2. **Pinned regions keep the ground energy at 2 and slow healing; small ones most.** Median
   sweeps to two mismatches at beta 3.5: 393 clean; 3,383 / 1,163 / 350 with radius 3 / 6 /
   10. Next to pinned tiles the equilibrium density of mismatches is halved, fading over
   about five edge lengths.
3. **Pores lower the ground energy but do not make it easy to reach.** The forced
   mismatches can leave through the wall (energies 0 and 1, odd energies occur), yet with a
   small pore only 5 of 100 fast coolings reach the lowest energy. More wall helps: radius
   10 gives 64, four small pores 73. No trap is needed for this: at a wall a single mismatch
   costs 1, not 2, so a cell with a pore keeps single mismatches down to low temperature (at
   beta 4 the radius-10 pore holds 1.5 of them in equilibrium, and 1.1 in pairs). A pore
   wall does not deplete mismatches (0.89 to 1.10 of the clean zone).
4. **Damage next to a pore often ends below the starting energy** (48, 52, 79 of 100 runs
   for radius 3, 6, 10), always with a net side changed on an open ribbon, as the balance
   law requires.
5. **A hole cannot hold a twist in this model.** Kenyon's obstruction is a height h of the
   hole; it shifts the index by 5 h, which four index levels forbid. Ring K, rebuilt in the
   Penrose directions, has 786 tilings in two flip groups and none is a four-level tiling.
6. **The half-turn slow mode with an obstacle.** On the exact 29-tile cell a three-tile pore
   slows the slowest mode 11 times at beta 4 and lets it touch the energy weakly (energy
   autocorrelation time 4.1 against 1.3 sweeps). On 1,364 tiles no trace of it is seen in
   the energy within the errors.

## 2. Computation

* New sampler `OpenSampler` (own kernel, rejection-free, geometric clock). Its plain form
  repeats M6's sampler draw for draw on a clean cell; energy and every flip cost agree with
  M3 with pore and pins; its law agrees with the exact listing of a 202-state cell with a
  pore and with its own plain form (unit tests).
* The ribbon measure shares no code with the sampler, M3 or the References scripts; their
  agreement in 7,472 runs is a test of all of them.
* Every layout passes `check_layout` when built. Runs are deterministic from text seeds;
  the store resumes after a restart.
* Known weak points: refusals by kind are counted only in the plain form; the local order
  map sums over all vertices per window (slow, used on a third of the vertices); the wall
  check can only catch a code fault.

## 3. Conclusions drawn from the data, and how far they reach

* "Pinned regions slow healing, small ones most" rests on 100 runs per layout and two
  schedules plus the holding runs; the order radius 3 > 6 > 10 holds in all three. It is a
  statement about these three sizes on 1,364 tiles, with time counted in sweeps of the
  layout's own vertices. The order also holds per free vertex (about 3,470, 1,300, 490
  sweeps against 393 clean). Why small regions slow healing most is not explained.
* "Half as many mismatches next to pinned tiles" is a like-for-like ratio at beta 2 and 3,
  16 + 16 runs each, hot and ideal starts in agreement. At beta 4 it is reported, not
  claimed.
* "The lowest energy with a pore" means the lowest seen. For five of six pore layouts it
  equals the ribbon bound and is therefore proven lowest. For the radius-6 pore it is 1
  against a bound of 0, and 1 is proven lowest too: the wall leaves room for only one tile at
  the end of one ribbon, which then always carries a mismatch (record, Section 4, 25
  December). A pore's lowest energy depends on the exact shape of its wall, not on its size.
* The local order map does not separate the layouts (0.612 to 0.615). No conclusion is
  drawn from it.
* Nothing is concluded about growth, about other models, or about obstacles that are not
  cut from an ideal tiling.

## 4. Method

* Research before design: Kenyon read on the page; three sources as text extracts and two
  through a web reader, marked as such. A search for published work on pinned tiles in
  rhombus tilings found none, so Sections 3 and 4 of the research note are our own.
* Protocol, scripts and criteria committed before production (`3921a46`); pilot and dry
  runs use other seeds; the dry run changed one criterion before that commit and this is
  recorded.
* One check after the fact, labelled so: two control lines passed with p = 0.062 and 0.044;
  1,000 new runs per sampler gave p = 0.52 and 0.79.
* Shares with Wilson intervals, means with standard errors over independent runs, times as
  Kaplan-Meier medians with bootstrap intervals, unfinished runs kept.

## What the reviewers are asked to look at

1. The proof of the lemma and the balance law (research note Section 3), and whether the
   lower bound can be sharpened to explain energy 1 for the radius-6 pore. *Answered: it
   can, by the angles the wall leaves at the end rungs (record, Section 4, 25 December).*
2. The radius-6 pore: is 0 reachable? (record 3.9 item 1.) *Answered: no.*
3. The like-for-like normalisation of densities near walls (record 3.9 item 3) and the raw
   rim ratio of the patch.
4. The claim that the four index levels exclude a hole height, and ring K as its test.
5. Whether "small obstacles slow healing most" survives another way of counting time
   (attempts per free tile instead of per vertex). *Answered: it does.*
6. The sources still to be read on the page (record 3.9 item 4). *The three text extracts
   were read in full by the References thread; the two web items stay background.*
