# M6 result summary for the cross-checks

Milestone M6 of the master plan (rev 264 to 266): annealing and healing of the four-level
Penrose model on periodic cells. Branch `claude/project-thread-byjz47`, built on the M5
branch (PR 10, head `d96f0bc`). Written for the three reviews (References, Independent
review, ChatGPT), in the four parts asked for.

Where things are: protocol and record `docs/m6/exit-test.md`; thesis-style note
`docs/m6/research-note.md`; design `docs/m6/design.md`; plain-language lesson
`docs/m6/lesson.md`; logs `docs/m6/logs/`; figures `docs/m6/figures/`. To rerun:
`python scripts/m6/production.py p1 p2 p3 p6 p7 p8 p4 p5` (41,424 runs, 8.3 core-hours),
then `python scripts/m6/exit_test.py`; `--dry` for a tenth on pilot seeds.

## Headline

* Exit test: **41 of 41 lines pass as committed.** Protocol commit `55b1ba2` before
  production; no amendment after it. 24 new unit tests pass (217 in all with M1 to M5).
* The plan's three items: (1) at the slow schedule the clean tiling returns in 400/400,
  400/400, 397/400, 100/100 runs on 76, 521, 1,364, 3,571 tiles (lower 95% bounds 0.990,
  0.990, 0.978, 0.963); (2) remaining mismatches against cooling rate with error bars, ten
  curves; (3) healing time against size on five sizes with intervals: 11.6, 32.0, 125, 398,
  1,167 sweeps.

| Quantity | This work | Reference |
|---|---|---|
| stuck share of zero-temperature quenches, 76 tiles | 48/400 = 0.120 [0.092, 0.156] | M5: 3 of 20 |
| the same, 29 / 199 / 521 / 1,364 / 3,571 tiles | 0 / 0.223 / 0.410 / 0.540 / 0.650 | |
| stuck runs on 76 tiles that are true traps | 48 of 48, all of depth 2 | |
| odd-mode time, 76 tiles, beta 3 / 3.5 / 4 (sweeps) | 102(6) / 254(10) / 663(35) | References note 19: 95 / 241 / 744 |
| best holding beta, 76 to 3,571 tiles | 3, 3, 3.5 to 4, 3.5, 4 | pilot choice within 1.17 of best |
| published schedule, 22,000 sweeps per step: reach energy 2 | 100/100, 100/100, 24/24 | Tang and Jarić: "always obtained" |
| width of healed cells, 1,364 tiles | 0.83528(3) | M5 W0: 0.83531(8) |

## 1. Physics

1. **Zero temperature traps the model from 76 tiles on.** A quench that accepts moves of
   cost 0 or less gets stuck in a share that rises with size. On 76 tiles all 48 stuck runs
   sit on closed free-flip plateaus (8 states at energy 4, 32 at energy 6) with no lowering
   flip, and each has a way down that climbs by 2 at most. M5's "3 of 20" were traps.
2. **The traps are not held by the index rule** (no forbidden hexagon touches a mismatch in
   any trap state on 76 tiles). Their local cause was found by the References
   cross-check (brain-map note 20, A1): Each mismatch is a rung of one ribbon and has a side. In the lowest states one mismatch of each
   side sits on the single ribbon of family 2 and of family 4. A trap at energy 4 has in addition a
   pair of opposite sides on one ribbon of family 0 or 1, each in its own worm, the worms not
   joined, so the two can move freely but never meet; at energy 6 there are two such pairs. The
   shortest way out (7 flips) creates a new pair on another ribbon at cost 2.
   Not derived or rerun in M6. The conserved net side per ribbon is proved for every
   periodic cell in the master plan (rev 273; `/mnt/project-files/m6-review-checks/ribbon_sign_check.py`).
3. **One activated step rules the low-temperature dynamics.** Changing between the two sets
   of lowest states (odd mode) and leaving a trap take times of the same order with the same growth,
   exp(2 beta) (at beta 3.5: 152(38) against 254(10) sweeps): slope of ln(time) 1.87(8). The Independent
   review's equilibrium values confirm the times: 98.4(3.8), 253(3), 688(7) sweeps, slope 1.95;
   1.87 against 2 is within the spread between methods.
4. **Best holding temperature rises with size**, because a cell holds thermal mismatches in a number that falls as
   exp(-2 beta) (about 5 N exp(-2 beta) at beta = 4 on the large cells; Tang and Jarić's
   Eq. 6.11 has the leading term (2 beta - 1.38) exp(-2 beta) per tile, so the factor is not a
   constant) (as independent pairs: the share of runs at energy 2 equals
   exp(-excess/2) on every cell). Too hot never heals: 0 of 200 on 1,364 tiles at
   beta 2.5.
5. **Slow cooling heals; the kind of schedule matters little.** Linear in beta, from N sweeps on,
   97% or more heal on every size (linear in T: 91% on 1,364 tiles at N sweeps). Weighting the specific-heat peak or the cold end makes no
   measurable difference at 400 runs each.
6. **Healing has no memory.** A damaged ideal cell heals as fast as a hot start (rank test,
   smallest p = 0.15). Less damage and smaller damaged regions heal faster.
7. **Healed cells are the equal-weight ensemble of lowest tilings**, not the ideal tiling:
   width equals M5's W0 under three protocols; about 10 of 1,364 vertices stay outside the
   window. Every healed run ends in one of the two sets, sizes (F - 1)^2 = 16, 49, 144,
   400, 1,089, 2,916.
8. **The traps belong to the energy, not to the acceptance rule**: heat bath gives the same
   stuck shares and times 1.4 to 1.8 times longer.

## 2. Computation

1. The compiled sampler of M5 has a general run (`qc_run_general`): stops at the attempt
   that first reaches a target energy, optional heat-bath rule, optional temperature per
   vertex. With defaults it repeats the plain run draw for draw (unit test at beta 0, 1, 3
   and zero temperature).
2. Schedules are lists of stages of whole sweeps; temperature changes only at preset
   attempt numbers; a unit test compares a schedule with the same run made one attempt at
   a time.
3. Runs are fixed by their seed. By accident 4,030 production runs were made twice by two
   programs; all pairs are identical (record 3.10).
4. `quick_key` names a tiling up to shifts 14 times faster than M4's `state_key`; the two
   agree on the 11-, 29- and 76-tile cells (unit test). The plateau listings rest on it.
5. Hot start: max(200, N) sweeps at beta = 0 from the ideal cell.
6. Core code in the Claude-authored protocol commit: `src/annealing/runner.py` gained the
   count of accepted moves at first passage (`first_passage_moves`) there. Everything else
   in `src/` is in the commit authored for haidar.

## 3. Conclusions drawn from the data, and how far they reach

1. "Traps of depth 2" is shown on 76 tiles completely, on 199 for 87 of 89 runs, on 521 for
   19 of 40. Depth was computed on 76 tiles only. For larger cells it is supported by the
   exp(2 beta) growth of the escape time, not by listing.
2. "Stuck share rises with size" holds to 3,571 tiles; whether it tends to one is open.
3. Exponents (time N^1.08, moves N^1.61, healing N^1.23) are descriptions over five sizes.
   Two of the three fits have poor chi-square, and the move count's local exponent falls
   from 1.83 to 1.54. No claim about the conjecture of Bodini and co-workers is made.
4. The peak-against-cold comparison has no power to separate the schedules; it says only
   that neither rule matters much here.
5. 5.1 and 5.2 show that the published schedule *reaches* energy 2. At beta = 4 a
   3,571-tile cell stands at energy 2 only 4% of the time.
6. **Was open, now closed:** healed quenches on 521 tiles end in the two sets
   98 / 138 (p = 0.011, passes the committed bound). With 2,400 more runs from both start
   images the sets are even overall (716 / 735), but runs end in the image *opposite* to
   the one scrambled 906 times against 781 (three standard errors, counted after the fact).
   A direct test finds no memory of the start in the odd quantities after N/4 sweeps at
   beta = 0. Record 3.9 item 5. **Closed as chance** by the References cross-check (note
   20, C1): 10,000 new quenches give 3,163 same against 3,032 opposite, and by the Independent
   review (12,000 more: 1,881 against 1,875); References' and M6's runs together
   3,944 against 3,938.

## 4. Method

1. Research step before the build: Tang and Jarić pp. 4539 to 4540 and Bodini, Fernique and
   Regnault read on the page; Kirkpatrick, Gelatt and Vecchi and Hajek only as text
   extracts, marked [X] wherever used. Plain-language summary given before design.
2. Pilot on pilot seeds, then protocol with 19 criteria committed, then production on
   other seeds. A dry run of the whole analysis on pilot seeds came before the commit; it
   informed the thresholds of 4.1 (lowered from 0.95 / 0.90 to 0.90 / 0.85; production
   passes the first ones too).
3. Every error bar is from independent runs: Wilson intervals, bootstrap intervals of
   Kaplan-Meier quantiles, standard errors of means over runs. Unfinished runs are kept.
4. The brief's points: zero-temperature references are averages over lowest tilings (8.1);
   the constant from a paper was tested against the model before use (part 4, part 5);
   odd indicator recorded from both half-turn images (part 2, 8.2); odd-mode times
   remeasured before use (part 2); stuck quenches decided by free-flip closure (1.3); time
   in attempts with preset temperature changes; errors from independent chains.
5. One expectation written before the runs failed (time is needed at the cold end): said
   so in the note, Section 8.
6. Not done: ribbon measures (proposed for M7); fixed outlines, pores, pins (M7); cells
   above 3,571 tiles.
