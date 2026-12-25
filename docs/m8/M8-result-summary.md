# M8 result summary for the cross-checks

Milestone M8 of the master plan (rev 288), route 8a: a cold front that moves through a hot, disordered tiling of the
four-level Penrose model. Branch `claude/project-thread-h4vmuz`, on main. Written for the reviews (References, Independent
review), in the four parts asked for.

**Exit test: 27 of 28 criteria pass as committed. Criterion 3.1 fails and stays failed.** Log `docs/m8/logs/exit_test.log`.

Where things are: protocol and record `docs/m8/exit-test.md`; thesis-style note `docs/m8/research-note.md`; design
`docs/m8/design.md`; plain-language lesson `docs/m8/lesson.md`; logs `docs/m8/logs/`; figures `docs/m8/figures/`. All run files, with
checksums, are in the project folder `m8/store`. To rerun: `python scripts/m8/hot_starts.py` (about an hour on four cores),
`python scripts/m8/production.py` (3,320 runs, resumable), then `python scripts/m8/exit_test.py` (never while production runs)
and `python scripts/m8/figures.py`. Side checks: `mismatch_walk.py`, `wave_rates.py`, `wave_theory.py`, `charge_stiffness.py`,
`after_the_fact.py`, `followup_pe.py`, `same_place.py`. The dry run takes `--dry`. Needs scipy, matplotlib and a C compiler.

## Main numbers

Cell of 9,349 tiles, ramp 10 edge lengths, 40 runs per condition, one standard error in brackets. Mismatches per 1,000 tiles just
behind the front (0 to 10 edge lengths), at equal time since the cold arrived.

"As committed" has the control read over the whole free part of the cell; "same place" has it read at the distance from the seed line where the front is. The two
differ because a slowly cooled cell holds more mismatches near the pinned strip. At v = 0.003 also the part of the way that is read matters: **the factor there is about
2.1 to 2.7, not one number** (record 3.2).

| v (edge lengths per sweep) | front, cold side 6 | uniform cooling | ratio, as committed | ratio, same place | cold side 4, as committed | same place |
|---|---|---|---|---|---|---|
| 0.003 | 8.93(0.20) | 4.14(0.42) | 2.15(0.24) | 2.55(0.28) | 2.22(0.12) | 2.55(0.12) |
| 0.01 | 10.93(0.36) | 7.85(0.46) | 1.39(0.09) | 1.65(0.10) | 1.51(0.08) | 1.68(0.08) |
| 0.03 | 15.34(0.57) | 11.17(0.45) | 1.37(0.06) | 1.55(0.08) | 1.38(0.06) | 1.52(0.05) |
| 0.1 | 27.47(0.63) | 23.93(0.56) | 1.15(0.03) | 1.17(0.04) | 1.15(0.03) | 1.16(0.03) |
| 1 | 98.23(0.94) | 96.41(0.62) | 1.02(0.01) | 1.01(0.01) | 1.02(0.01) | 1.01(0.01) |
| 10 | 258.12(1.40) | 257.88(0.82) | 1.00(0.01) | 1.00(0.01) | 1.00(0.00) | 1.00(0.00) |

## 1. Physics

* **A slow front leaves more mismatches just behind it than uniform cooling with the same local history.** The effect goes away with
  speed. It holds for both cold sides and for the heat-bath rule (z +4.7). For v = 0.01 and faster it sits close behind the front: from 30 edge lengths on none is found once both are
  read at the same place (an excess above 35% is excluded at v = 0.01, above 21% for faster fronts; the log's far-zone ratios above 1 at these speeds come from the control's place).
  At v = 0.003 it reaches further: 30 to 55 behind the front it is still 1.65(0.11) with cold side 4; with cold side 6 it is 1.23(0.19), too uncertain to tell. At v = 0.01 and below there is no steady state on this cell, so
  the numbers there belong to its height. At v = 0.1 a taller cell (15,127 tiles, gate G56) gives the same ratio, 1.145(0.026) against 1.148(0.032), but
  densities that are 6 to 16% higher at about two to three errors: only ratios carry over from cell to cell. The size of the excess at v = 0.003 depends on where and when it is read: a factor of about 2.1 to 2.7
  (record 3.2, with the readings of the Independent review).
* **Why, as far as the data say:** mismatches move at no cost at every temperature, and the hot side keeps making them. At v = 0.003 half of
  the mismatches behind the front (0.50, against 0.27 after uniform cooling) have no partner on their piece of ribbon behind the
  line. These single mismatches are most of the excess: a part of 0.81(0.13) with cold side 6 and 0.65(0.08) with 4. That is consistent with an excess
  that comes from the hot side; it does not tell mismatches that walk in later from more of them left when the place cooled.
* **The finished cell** of a front is in none of 32 comparisons better by three standard errors than that of uniform cooling. The runs exclude an
  advantage above 24% at three standard errors (13% for v = 0.3 and faster), not a smaller one. This compares outcomes after equal total time, in which a place behind the front has been cold for about half as long as in the control;
  the direct test of suppression is the excess above. With the cold side at beta 4 slow
  fronts end worse: 1.26(0.13) against 0.73(0.05) at v = 0.003.
* **The coldest cold side is not the best.** At v = 0.01 the front leaves 27.4(1.7) mismatches in the cell at beta 3 and 59.9(4.1) at beta 6.
* **One number orders the excess**, Pe = v w / (2 D beta_c), as long as a hot part is left ahead of the front. The criterion for this, 3.1, failed: the cell was too
  short for the widest ramp. (With the control at the same place the line would pass, -0.91; the committed form decides.) A follow-up with new hot starts, read only while hot tiling is left and with lines fixed before its runs, passes: rank correlation -0.97 (limit
  -0.8), equal Pe gives equal ratios within the errors (largest z 1.5 of five). That Pe alone fixes the size is not shown (record, Section 5).
* Not confirmed: the pilot's smoother waves along the front line.

## 2. Computation

* New sampler `FrontSampler` (`kernel_front.c` includes the gated kernel of M5 unchanged): the inverse temperature of a
  move is that of the profile at the centre of the hexagon, which the move does not shift, so the move and its reverse
  read the same temperature. With one temperature it repeats M5's kernel move for move.
* Its law was compared with an exact calculation on the 29-tile cell with a pinned strip: 960 tilings, probabilities
  carried forward attempt by attempt under a moving front, both acceptance rules.
* Every run ends with seven checks; the ribbon measure of M7 counts the mismatches a second time. All held in all 3,320 runs.
* Runs are deterministic from text seeds; the store resumes after a kill (G47 line G).
* Known weak points: hot starts are shared by all conditions (differences are paired; two different conditions are not
  independent of each other); the control is read over the whole free part and the front at places 20 to 68 edge lengths from the
  strip for the nearest zone (this changes the size of the excess, not its sign, record 3.2); wide cells have 20 runs; the cell is too short for the ramp of 30 edge
  lengths and for a steady state at v = 0.01 and below.

## 3. Conclusions drawn from theory

* **Exact statement** (note, Section 6, with proof): on any piece of a ribbon the signed count of mismatches equals the drift of the
  ribbon along its own edges times -2 / sqrt 5, up to 1. A piece without mismatches drifts at most 1.12 edge lengths. It
  is a corollary of M7's balance law. Checked by a gate on every piece of all 13,888 tilings of the 29-tile cell (listing: `docs/m4/logs/exit_test.log`) and on every cut piece
  of the 3,320 runs (largest value 1.000000, limit 1).
* What it says for a front: where a ribbon has drifted by x when it crosses into the hot part, at least (2 / sqrt 5) |x| - 1 single mismatches are
  forced on its cold piece, and no flip behind the line removes them. That is the smaller part of the single ones (4.3(0.8) of 21.2(1.5) at
  v = 0.003); the others lie within the slack of 1 per piece.
* **Withdrawn:** that the squared signed count measures the stiffness K. A gate and my own check at beta 2 disagree with it.
* The usual expectation that a slow front suppresses defects is about topological defects at a transition above zero temperature, with a small
  set of choices to inherit. Mismatches are thermal excitations, and this model has no such transition. That is an argument, not a proof.

## 4. Method

* The protocol was committed (`db804d6`) before the first production run. No criterion, limit, zone or number of runs changed after it.
* Before it, after a dry run on other seeds, nine criteria were changed. In their first form six of the nine do not hold on production. The list
  with the reasons is Section 4 of the record, and the log prints both forms.
* The control has the same local history, the same hot starts and is read at equal time since the cold arrived.
* What was looked at after the exit test was read is in `after_the_fact.py` and decides nothing. The follow-up on 3.1 has new hot starts, new
  random numbers and lines fixed before its runs (record, Section 5).
* Gates by another hand: protocol `gates/protocols/m8.md`, with pass lines committed before these results were read.

## Questions for the reviewers

1. Is the matched uniform cooling the right control, and is reading it at equal time since the cold arrived fair to the front?
2. Is the reading "the excess is fed from the hot side" supported by the count of single mismatches, or is there another cause?
3. Section 6 of the note: is the statement new in this form? Please try to break the proof.
4. Is the reason given for the failure of 3.1 sound, and is the follow-up a fair test of it?

Both reviews answered questions 1 to 3 and the first half of 4 on 25 December (record, Section 4, items 6 and 7).
