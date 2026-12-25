# M9 exit test: protocol and record

Milestone M9 of the master plan (rev 291): a cold front that passes a pore or a pinned region. Sections 1 and 2 are the
protocol. They, `scripts/m9/common.py`, `parts.py`, `production.py`, `exit_test.py` and the walk model are committed before the
first production run. Section 3 on is the record, written afterwards. Anything changed after a production result was seen
is listed in Section 4 as an amendment, with the result that prompted it.

Words. *Front*, *ramp*, *cold side*, *sweep*, *strip* and *hot start* as in M8. A *piece* is a part of a ribbon between two tiles or
walls that cannot move. *Class* M: its ends are not at a pore wall. Z: at a wall, but shut. F: at least one *door*, a wall end whose
sign can turn (research note, Section 3). The *floor* is the least number of mismatches the balance law allows, piece by piece. It
is a lower bound and not always reached. *Excess* is the number above the floor. *Unpaired* is the sum over pieces of |net side|.
*Settled* means after 300 sweeps at zero temperature.

## 1. What was done before the protocol (pilot; not results)

Pilot runs have seeds that begin with `m9/pilot/`. What they showed is in the research note, Section 4.

1. **The sampler** (`tests/m9`): move for move equal to M8's front sampler on a cell without obstacle and to M7's sampler at one
   temperature; exact probabilities of all tilings of a 29-tile cell with a pore and with a pinned region, carried forward attempt by
   attempt under a front with an uneven arrival map, against 4,000 runs each; the bent arrival map against the closed formula.
2. **The floor**: never above the lowest energy in full listings of 29-tile cells with random obstacles, equal to it in most.
3. **The doors**: every odd flip is booked to exactly one open edge; at beta 0 only ends called free are used, on discs all of
   them, on ragged random holes not always all; no net side moves by more than the number of doors of its piece.
4. **A first plan that failed.** Doors were to be read at the cold side. At beta 4 the net count through them wandered between -18 and
   +55 while the pieces lost at most 9 mismatches. They are now read at zero temperature.
5. **Dry run** (`production.py --dry`, `exit_test.py --dry`): the whole chain on four hot starts, 152 runs. Log: `logs/exit_test_dry.log`. All
   ten checks held in every run (the tenth, closed ribbons, was added on 25 December after a remark of the gate runner; the runs were repeated). It changed the lines of the analysis, before any production run: Section 1.1.
6. **Run scripts**: `tests/m9/test_runs.py` (a reading leaves the run untouched; losses and doors add up; pore, pin and ghost of one start stand at one
   place; seeds). **Walk model**: `tests/m9/test_walk_model.py` against the exact solution of small cases.

### 1.1 Every line that differs from its first form

The first form of the lines is that of commit baf1549, written before the first dry run was read. The first dry run (140 runs, log `logs/exit_test_dry_first.log`)
and the second (152 runs, `logs/exit_test_dry.log`) were seen before the present form. **Looser** means that a result could pass now that would have
failed before. The script prints the first form of each of these lines beside the present one (its Section 8), and the record quotes both.

| Line | First form | Now | Looser? | Why, and what had been seen |
|---|---|---|---|---|
| all equalities | difference at most X plus three errors | difference at most X, and three errors at most X | no, stricter | The first form passed the more easily the less it knew, and let heat bath pass 7.1 at 1.26(0.06) in a band of 0.20. The second half was asked for by the gates thread. |
| 2.3 | 0.55 +- 0.11 | 0.60 +- 0.12 | yes, moved | Dry run 0.645(0.044), pilot 0.55. Set with these numbers in view. |
| 3.1 | at most 15%, a miss of three errors allowed | below 20% with three errors added | band yes, rule no | Dry run 9(2) to 13(4)%. Set with these numbers in view. |
| 4.3 | six lines, one for each radius and speed | the six, and three with both radii together | no | For a while only the three pooled lines were left. That hid radius 6 at v = 0.03, +0.19(0.07) in the dry run, outside the band. The six decide again. |
| 5.1, 5.3 | equal within a factor of 1.5 at 1,000 and 10,000 sweeps | two lines, no faster (5.1) and no slower (5.3), at 1,000, 3,000 and 10,000 | no | Dry runs: 1.18(0.22) and 0.95(0.38), then 1.06(0.10), 2.20(0.20), 1.57(0.90). For a while the upper side and 10,000 sweeps were dropped; both are back. **5.3 is expected to fail at 3,000 sweeps**, and at 10,000 little is left to compare. |
| 6.1 | 60% or more, of the excess within 45 edge lengths of the centre | above 50% with three errors taken off, of the excess in the whole cell | limit yes, rule and base no | Dry run 69(7), 69(7), 75(2)% within 45; 61(10), 61(3), 68(2)% in the whole cell. The text said "the excess" while the script took only what lies within 45; found by the gate runner. |
| 6.2 | when the arms have just met | then, and 1,000 sweeps later | no | Dry runs 1.56(0.81) and 1.24(0.35) at first, 1.38(0.31) later. |
| 7.1 | straight front, uniform cooling, heat bath | the same | no | **Heat bath is expected to fail**: 1.26(0.06). It accepts moves without cost half the time, so its clock is slower and totals at equal time need not agree. The unpaired number is compared in 7.2. |
| 1.1 | nine checks | ten: closed ribbons are followed one by one too, and a piece that is gone counts as changed | no, stricter | The gate runner saw by reading that a missing piece was never counted. In all 136 dry runs with pieces their number is that of the start. |
| 2.6, 3.3 | not there | added | no | 3.3 asked for by the Independent review, because the floor is not always reached. |
| 3.2, 7.1, 7.2 | against the normal case | against the normal case at the same places | no | The normal case has 80 runs now, the others 40; without this the pairing was lost. |

2.3, 3.1 and 6.1 were set with pilot numbers in view: if they hold, that is not a prediction that came true. The numbers of runs were raised: 160 for
v = 0.03 in part b, 80 for pore, pin and ghost in part c.

**Tests.** No committed test of M9 was removed, skipped or given a wider tolerance later (`git log -p -- tests/m9`). Two were made weaker *before* their first commit, because what they asserted is false. The random ragged
holes first asked that every door is used; in 2 of 8 holes some never are, so the test asks that every used end is a door and that at least 70% of the doors are used, and the note says "necessary, not
sufficient". The arrival map round an ellipse first had H/2 as its longest value; the exact longest delay R(pi/2 - 1) is asserted now. In `tests/m8/exact_profile.py` one list is kept in addition, no assertion changed.
Changed after the protocol was first committed (40c802a), before any production run, only by addition (two lists of checks gained the name of the tenth):

* A skip mark on the tests that need a C compiler, for machines without one (gate G58, line I; they failed there). With a compiler none is skipped.
* The ten checks (`test_runs.py`): every violation is caused once and must be counted, each side of every comparison is changed alone, pieces and closed ribbons are removed, doubled and
  exchanged, and harm done in the middle of a run must be in its stored verdict. Reason: faults planted there by the gate runner (groups v and x) and by this thread passed all earlier tests.
* The rest of the run script (`test_by_hand.py`): every kind of run is written out a second time with the numbers of this protocol, and what the script stores must be the same to the last digit. Reason: 18 of 22 faults planted there by this
  thread had passed all tests.
* The layouts (`test_layouts.py`): which tiles are pinned, removed or left, the place, the drawing of another place, the hot starts, the store and the production script, worked out from the geometry. Reason: of the 15
  faults of the gate runner's group y three had passed all tests, two of them here (half of the strip pinned; no strip beside a ghost). The third (the walk model of a run holding only its last piece) is answered in `test_by_hand.py`, where
  the place, the number of doors, the stored positions and the walk model of a run are now compared too.
* The analysis (`test_exit.py`): errors, shares and half times on cases solved by hand; every verdict against a second table of the rules of Section 2, on 400 sets of values near the limits. Reason: no test had read this script; of 29 planted
  faults 25 passed the first draft of these tests, none the present ones.

None of these tests found an error in the scripts, and no stored number of the dry runs changed.

**Evidence.** Each run stores the numbers behind its ten checks, not only yes or no; the script judges them again and stops if stored numbers and stored verdict disagree. The output begins with the number of
runs and the SHA-256 of every file of the store, and each line prints its value, its error and its limit.
All values and errors with all digits, the verdicts and the first forms are in `logs/results.json` (`results_dry.json`).
The tiling at the start and at the end of every run and the book of its doors are kept in `data/m9/states`, with their SHA-256 in the run, so that another program can count everything again (gate G64, line H).
The stored `position` (place of the tiling relative to the wall, in the perpendicular plane; no line uses it) has its second component with the opposite sign to `E_PERP` of the core, which is mirrored.

## 2. Protocol

### 2.1 Common to all runs

* Sampler `ArrivalSampler`: uniform pick over all vertices, Metropolis acceptance, temperature of a flip read at the centre of its
  hexagon. Time is the count of attempts.
* The arrival map is a table with a grid step of 0.25 edge lengths, read bilinearly, so the kink where the two arms meet is rounded. Against a table four times finer (disc of radius 6,
  production cell) the error outside the disc is at most 0.12 edge lengths, 1.2% of the ramp, and above 0.02 at 0.1% of the places. On the meeting line as 6.2 reads it, 5 to 30 behind the obstacle, it is
  at most 0.06, 0.0006 in the mean. Inside the disc, where only the ghost has tiles that flip, the map has a jump, which is spread over one grid step. All conditions share this table. (Named by gate G62.)
* Cell w55 of M8: 9,349 tiles, 55.2 by 137.5 edge lengths, tiles within 4 of the seed line pinned, floor 4 without an obstacle.
* Hot starts: 72,000 sweeps at beta 0 (five times the slowest time, M8). 40 starts, shared by all conditions with a cut wall, and 40 each for the
  fitting pore and the fitting pinned region.
* Obstacle: centre 30 edge lengths from the seed line, place along the front drawn for each hot start; the same tiles for pore and pin.
  Normal case: disc of radius 6, wall cut from the hot tiling, bent front of speed 0.3 and ramp 10, cold side beta 4.
* 40 runs for each condition of parts a to c, but 80 for pore, pin and ghost in part c and 160 for v = 0.03 in part b. Run k starts from hot start k mod 40 and
  its obstacle stands at place k. Errors: jackknife over hot starts (runs of one hot start are left out together), paired where two conditions share them. "Beyond the error"
  means by more than three standard errors.
* Seeds: `m9/<part>/<condition>/<number>`.

| Part | Conditions |
|---|---|
| a | walls alone: seven shapes (discs of radius 2, 3, 6, 10, 14, ellipse 12 by 4 in two directions) cut from the hot tiling and from tilings cooled in 4,000 sweeps to beta 1, 2, 3 |
| b | radius 6 and 10; quench, v = 0.3, v = 0.03; then 5,000 sweeps at zero temperature; the walk model from the same mismatches |
| c | hold of 30,000 sweeps at the cold side, settled copies at 0, 100, 300, 1,000, 3,000, 10,000, 30,000: pore, pin, ghost, fitting pore, fitting pin; v = 0.03 and 1; straight front; uniform cooling in w / v; flips stopped behind the front; radius 3 and 10; cold side 3 and 5; heat bath |
| d | 20 of the layouts: beta 1 to 5 in 3,000 sweeps (one run) and in 30,000 sweeps (three runs) |

### 2.2 Part 1: the machine

* **1.1** Each of the ten checks holds in every run (ten lines, no tolerance). They contain the exact half of the door prediction: a mismatch
  of class M or Z never leaves alone.
* **1.2** Every layout has all ten tile orientations.

### 2.3 Part 2: the scar (P1)

Forced per edge length of wall: (floor - 4) / perimeter. Forms with a perimeter above 18 (six of the seven).

* **2.1, 2.2** Each disc (2.1) and each ellipse (2.2) lies within 25% of the mean of all, for walls from the hot tiling.
* **2.3** The mean is 0.60 +- 0.12.
* **2.4** It is more than 1.5 times that of walls made at beta 2, beyond the error.
* **2.5** A pore and a pinned region whose wall fits leave at the end as many mismatches as no obstacle, within 3.
* **2.6** On ribbons that miss the pore, a cut wall leaves more excess at the end than no obstacle, beyond the error.

### 2.4 Part 3: the front has no part in it (P2)

* **3.1** At the end of the hold the unpaired mismatches are less than 20% above the floor, beyond the error: v = 0.3, 0.03, 1, straight front, uniform cooling.
* **3.2** Their number equals that of the normal case at the same 40 places within 10% in the other four.
* **3.3** It equals, within 10%, what long anneals of the same layouts reach without a front (part d). This is the comparison with the lowest states
  known, because the floor is not always reached.

### 2.5 Part 4: by which door (P3)

Class F at zero temperature behind the front. Share = lost alone through a door / all lost.

* **4.1** The share, both radii together, is below 0.10 after a quench, below 0.25 at v = 0.3 and below 0.50 at v = 0.03, each beyond the error.
* **4.2** It grows in this order, each step beyond the error.
* **4.3** The walk model at the same total loss lies between 0.05 below and 0.15 above the tiling at each of the three speeds, for each radius and for both together.

### 2.6 Part 5: how fast (P4)

* **5.1** The fraction of the excess left on the F pieces of the pore, over the fraction left on the same pieces when the region is pinned,
  is above 0.67 after 1,000, 3,000 and 10,000 sweeps, beyond the error. Reported at the other times.
* **5.3** The same fraction is at most 1.5, three standard errors at most 0.5. This is the other half of the first prediction, and is expected to fail at 3,000 sweeps.
* **5.2** The time in which half of the excess goes grows from cold side 3 to 4 and from 4 to 5, each step beyond the error.

### 2.7 Part 6: where (P5)

* **6.1** At the end more than half of the excess over the ghost at the same places, all settled mismatches of the whole cell counted, lies within 8 edge lengths of the wall, beyond the
  error, for radius 3, 6 and 10. The share of the excess within 45 edge lengths of the centre is printed beside it and decides nothing.
* **6.2** When the arms of the ghost have just met, and 1,000 sweeps later, there are fewer than twice as many mismatches on the meeting line (10 wide, from 5 to 30 behind the
  obstacle) as on the two strips beside it, beyond the error. Reported at 30,000 sweeps, and for the pores.

### 2.8 Part 7: controls

* **7.1** Straight front, uniform cooling and heat bath leave as many mismatches at the end as the normal case at the same places, within 20%.
* **7.2** Heat bath leaves as many unpaired mismatches as Metropolis, within 10%.
* After uniform cooling a place has been cold for longer than a place behind a front when both runs have had the same total time (M8). So 3.2 and 7.1 for uniform cooling compare what is left after a hold of 30,000 sweeps, and
  are no test of what the front does while it passes.
* Reported: flips stopped behind the front; long anneals against the floor and against what the front left.

**How a line is judged.** An equality "within X" passes if the difference is at most X *and* three standard errors are at most X. "Beyond
the error" means that the statement holds with three standard errors taken off. A line that fails is reported as failed, with its explanation in Section 3.
Lines whose first form was different are printed in both forms. The present form decides, and the record says where the two disagree.

### 2.9 Power

From the scatter of the dry run, scaled to the number of runs (the scatter of four runs is itself uncertain by 40%). Equality lines, three expected standard errors against the
band: 2.1 and 2.2 0.09 to 0.19 against 0.25; 2.3 0.04 against 0.12; 2.5 1.8 against 3; 3.2 0.02 against 0.10; 3.3 0.01 against 0.10; 4.3 0.06 against 0.10, for one radius at v = 0.03 about 0.08; 7.1 0.12
against 0.20; 7.2 not known before, about 0.03 against 0.10. Other lines, expected distance from the limit in standard errors: 2.4 about 6; 2.6 about 7; 3.1 5 or more; 4.1 above 10; 4.2 at least 5; 5.1 about 10
at 1,000 and at least 5 at 3,000; 5.2 4 to 6; 6.1 about 3 for radius 3, 10 or more for the others; 6.2 about 5.

Most at risk:

* **Expected to fail**: 5.3 at 3,000 sweeps and 7.1 for heat bath (Section 1.1). 5.1 and 5.3 at 10,000 sweeps may be too weak.
* **2.2** for the ellipse across the front: the dry run has it at 0.72 of the mean, outside the band by less than its error.
* **4.3** for radius 6 at v = 0.03: +0.19(0.07) in the dry run, above the band by less than its error.
* **6.1** for radius 3: 61% against a limit of 50%, with an expected error of 3%, just enough for three errors.
* **5.2**: the two steps in cold temperature are factors of 2 to 3 in time.
* **1.1** has no tolerance: one failure in 1,440 runs fails it.

## 3. Record (25 December 2026)

Log `logs/exit_test.log`, all digits `logs/results.json`. **63 of 63 lines pass; all 20 lines whose first form was different hold in that form too.** One of them, 2.3, passes narrowly (Section 3.3).
Errors in brackets are one standard error over the hot starts. What was looked at after the exit test had been read is marked *afterwards*; it is in `scripts/m9/after_the_fact.py`, log `logs/after_the_fact.log`, and decides nothing.
Figures: `figures/`, numbers `logs/figures.log`.

### 3.1 How the runs were made

* 1,440 runs in 27 conditions on commit 54c2970, released by the gates thread (`gates/protocols/m9.md`, 25 December, 19:55 UTC). No pass line, tolerance or analysis changed afterwards.
* Two machines: parts a, b and d on the first, part c on the second. A manifest of each before and after the runs names commit, empty git status, processor, compiler and the SHA-256 of every file
  (`logs/manifest-*.json`). Outputs: `logs/production_a_b_d.log`, `logs/production_c.log`.
* May the two stores be used as one? `scripts/m9/two_machines.py`, log `logs/two_machines.log`: all 855 files of the second machine carry the
  checksum of its manifest, all 120 hot starts of part c, made on both machines, are equal byte for byte, and 30 runs of part c (two of each condition, drawn by a number computed from the files after they had arrived) were made
  again on the first machine: every stored field but the seconds, and both stored tilings, are equal. 34 of 34 lines.

**Which runs share their hot starts.** The 40 hot starts of the cell with its strip serve all of part a and b, all of part c with a cut wall, and (0 to 19) part d. The fitting pore and the fitting pin have 40 each of their own.
Run k takes start k mod 40 and place k. So the 40 hot starts are the independent units; 80 or 160 runs are not 80 or 160 independent samples. For most lines the jackknife pairs what shares a start. Two do not fit exactly: 2.5 pairs the
fitting obstacles with the ghost by number although they have starts of their own, and 4.2 adds the errors of two speeds in squares although both use the same starts. The gate runner took both errors the other way too, with a program of its own (gate G64, `G64_own.log`):
the pore that fits -1.45, error 0.920 against 0.919 here; the pin that fits -1.80, 0.856 against 0.905; the steps of 4.2 0.136, 0.012 both ways, and 0.165, 0.019 against 0.020. No verdict depends on the choice.

**Limits that hold for every number below.**

* This cell only: 9,349 tiles, 55.2 by 137.5 edge lengths. M8 found 6 to 16% higher densities in a taller cell at the same ratios; so ratios may be carried to other cells, densities not.
* Longer hot starts (gate G53) do not exclude differences of 20 to 40% in densities at slow speeds. Statements between pore, pin and ghost rest on the same starts and are the safer ones.
* The arrival table rounds the kink on the meeting line by up to 0.06 edge lengths (gate G62, failed as first written in three lines, class S3). All conditions share the table.
* The lemma's check on full listings (gate G61) covers walls of one to three tiles; larger walls are covered by the ten checks of the runs themselves.
* 2.3, 3.1 and 6.1 were set with pilot numbers in view. If they hold, that is no prediction that came true.

### 3.2 The machine (part 1)

Each of the ten checks held in every run it applies to: 1,440 for the recount, 1,280 for the nine that need a run with pieces (1.1). The numbers behind them, summed over the runs: 318,627 mismatches counted afresh and 318,627 kept by the sampler; 21,890 doors
used, none of them outside the 24,597 that the wall angles allow; 4,963,177 mismatches in and 4,972,986 out through doors, the same by door and by energy; none of 123,668 pieces moved beyond its doors, largest move of a net side 2.
All ten tile orientations are present in 1,200 of 1,200 layouts (1.2).

So the exact half of the door prediction held without exception: no mismatch ever left alone from a ribbon that misses the pore or ends at a shut wall.

### 3.3 The scar (part 2, prediction P1)

Forced mismatches per edge length of wall, (floor - 4) / perimeter, 40 walls each:

| wall made at beta | 0 | 1 | 2 | 3 |
|---|---|---|---|---|
| disc, radius 2 | 0.63(0.06) | 0.30(0.03) | 0.07(0.02) | 0.05(0.02) |
| disc, 3 | 0.73(0.06) | 0.33(0.04) | 0.14(0.02) | 0.07(0.02) |
| disc, 6 | 0.74(0.05) | 0.31(0.02) | 0.13(0.02) | 0.08(0.02) |
| disc, 10 | 0.69(0.04) | 0.30(0.02) | 0.12(0.01) | 0.07(0.01) |
| disc, 14 | 0.71(0.03) | 0.31(0.02) | 0.11(0.01) | 0.08(0.01) |
| ellipse 12 by 4, long side along the front | 0.76(0.04) | 0.32(0.02) | 0.15(0.01) | 0.09(0.01) |
| ellipse, long side across | 0.67(0.04) | 0.29(0.02) | 0.11(0.01) | 0.07(0.01) |

* **2.1, 2.2 pass.** The number follows the length of the wall. The six larger forms lie between 0.93(0.03) and 1.06(0.03) of their mean.
* **2.3 passes, narrowly.** The mean is 0.715(0.038). It is 0.115 above the 0.60 of the protocol, at a tolerance of 0.12, and three errors are 0.114, at the same tolerance. That is 3.0 errors off the value that had been set after the trial runs. **It holds only in the form set
  after the pilot:** in the first form, 0.55 +- 0.11, it is 0.165 off, and three errors (0.114) exceed the band, so by the present rule, the one of the committed text, it fails. By the rule of its time, which added three errors to the band, it holds; that is what Section 8 of the log prints.
  The law (proportional to the wall) is confirmed, the predicted number was about 20% too low. **To be quoted: 0.715(0.038), never 0.6.**
* **2.4 passes.** A wall from a hot tiling forces 5.7(0.5) times as much as one made at beta 2.
* **2.5 passes.** A pore whose wall fits the ideal tiling leaves 1.5(0.9) mismatches fewer than no obstacle, a pinned region that fits 1.8(0.9) fewer. With three errors the runs allow -4.2 to +1.3 and -4.5 to +0.9: the fitting obstacle leaves at most one more than none at all.
* **2.6 passes.** A cut wall also keeps 16.5(1.9) more mismatches on ribbons that do not touch the pore.

### 3.4 The front has no part in it (part 3, P2)

Per cell at the end of the hold (30,000 sweeps at the cold side), settled; the variants stand at the first 40 of the 80 places:

| | all mismatches | unpaired | floor |
|---|---|---|---|
| pore, radius 6, v = 0.3 (80 runs) | 55.0(3.9) | 31.5(1.6) | 29.8 |
| same region pinned | 67.5(4.3) | 36.8(1.5) | 40.8 |
| no obstacle, same front | 7.3(0.8) | 4.0 | 4.0 |
| pore that fits | 5.8 | 3.8 | 3.3 |
| pin that fits | 5.5 | 4.0 | 4.0 |

(The log's table has errors over single runs; those of the first three rows are over the hot starts, `figures.log`.)

* **3.1 passes.** The unpaired mismatches end 5(1) to 6(1)% above the floor at every speed and history.
* **3.2 passes.** Over the normal case at the same places: 0.998(0.004) at v = 0.03, 1.000(0.004) at v = 1, 1.002(0.004) for a straight front, 0.996(0.003) for uniform cooling. A dependence of more than about 1.5% would have been seen. *Afterwards:* in
  26 to 28 of the 40 layouts the number is exactly the same, and it differs by at most 3.
* **3.3 passes.** Long anneals of the same layouts without any front reach the same number: ratio 1.01(0.01).
* **The floor is not reached, and the "excess" is only an upper limit of what could heal.** No long anneal of the 20 layouts came down to the floor. *Afterwards:* the fewest mismatches found for a layout in any reading of any of its runs are 17.6(2.9) above the floor, and the
  normal run ends 4.6(1.5) above that fewest. So most of what is left after the hold either cannot go or goes by moves that none of these runs found. The runs cannot tell which. The unpaired part is explained by the wall; the pairs beside it are not explained.

### 3.5 By which door (part 4, P3)

Class F, zero temperature behind the front, both radii together:

| | quench | v = 0.3 | v = 0.03 |
|---|---|---|---|
| share of the losses that went alone through a door | 0.036(0.001) | 0.172(0.012) | 0.338(0.016) |
| limit of 4.1 | 0.10 | 0.25 | 0.50 |
| walk model at the same loss, minus tiling | +0.009(0.001) | +0.047(0.008) | +0.048(0.014) |

* **4.1, 4.2 pass.** Alone through a door goes a minority, and a larger one the slower the front.
* **4.3 passes in all nine lines.** The model without a fitted number gives the share to within 0.05. It lies above the tiling every time, as predicted; for radius 6 at v = 0.03 by less than two errors.
* *Afterwards:* of all mismatches that the cell loses at zero temperature 0.3 to 0.7% go alone through a door after a quench, 1.6 to 2.8% at v = 0.3, 4.5 to 6.8% at v = 0.03.

### 3.6 How fast (part 5, P4)

* **5.1 and 5.3 pass.** On the same pieces the fraction of the excess left behind an open door over that behind a shut one is 0.91(0.04), 0.97(0.06), 0.94(0.08) after 1,000, 3,000, 10,000 sweeps. None differs from 1 by three errors. With three errors
  the runs allow 0.78 to 1.05, 0.78 to 1.16 and 0.70 to 1.19; an effect inside these limits would not have been seen.
* **5.3 at 3,000 sweeps was announced as an expected failure and passes.** The trial value 2.20(0.20) came from eight runs on four hot starts; its error was far too small. The research note had asked whether open doors slow the repair. Beyond 16% at that time they do not.
* **5.2 passes.** Half of the excess has gone after 2,400 sweeps at beta 3, 3,200 at beta 4, 12,600 at beta 5. The first step is small, 10^0.13(0.04), and only 3.4 errors away from none.

### 3.7 Where (part 6, P5)

* **6.1 passes.** 64(4), 64(2), 64(2)% of the excess over the ghost lies within 8 edge lengths of the wall for radius 3, 6, 10. Both readings side by side, since the line was changed before production:

| share within 8 of the wall | radius 3 | radius 6 | radius 10 | limit |
|---|---|---|---|---|
| of the excess in the whole cell (decides) | 0.64(0.04) | 0.64(0.02) | 0.64(0.02) | above 0.50 with three errors off: holds |
| the same, less three errors | 0.52 | 0.57 | 0.58 | would not reach 0.60 |
| of the excess within 45 of the centre (first form) | 0.72(0.04) | 0.71(0.02) | 0.72(0.02) | 0.60 without an error: holds |
| the same, less three errors | 0.61 | 0.65 | 0.66 | reaches 0.60 as well |

* **6.2 passes.** Where the two arms meet there is no seam: 0.93(0.06) of the mismatches beside it at once and 1.00(0.06) after 1,000 sweeps. With three errors a seam of more than 10% at first, and of more than 17% later, is excluded.
* **Is there a wake?** *Afterwards.* The plan asks for the wake of a pore against the same front without a pore, same place, same time. In a box as wide as the pore, 8 to 24 edge lengths behind its wall (radius 6, mismatches per run, settled):

| sweeps after the front | pore | no obstacle | difference | three errors |
|---|---|---|---|---|
| 0 | 3.17 | 2.71 | +0.46(0.28) | 0.84 |
| 1,000 | 1.65 | 1.71 | -0.06(0.22) | 0.67 |
| 3,000 | 1.18 | 0.94 | +0.24(0.16) | 0.48 |
| 10,000 | 0.84 | 0.40 | +0.44(0.14) | 0.41 |
| 30,000 | 0.71 | 0.14 | +0.57(0.10) | 0.29 |

  Up to 3,000 sweeps none is found; the smallest that would have been seen is 0.8 to 0.9 mismatches at first, a third of what is there without a pore, and half of it at 3,000. With three errors the runs exclude an addition above 1.3 at first, half of what is there, and above 0.6 after 1,000 sweeps, a third. Late, when the cell without a pore is nearly clean, a small surplus stands out. It is there on the side of the seed too
  (+0.86(0.19) at the end, 8 to 16 before the wall), so it is the outer part of the scar and not a wake. The same holds for the pinned region and for radius 10; for radius 3 the surplus behind is not seen.

### 3.8 Controls (part 7)

* **7.1 passes.** Mismatches at the end over the normal case: straight front 1.02(0.01), uniform cooling 1.01(0.02), heat bath 1.09(0.02).
* **Heat bath was announced as an expected failure and passes.** The trial value 1.26(0.06) came from four runs. It does leave more at equal time, 9(2)%.
* **7.2 passes.** Unpaired: 1.005(0.003).

### 3.9 The predictions

| | |
|---|---|
| P1, the scar follows the wall | holds; the number per edge length was predicted 20% too low, from trial numbers |
| P2, the front has no part in it | holds within 1.5% |
| P3, doors serve a minority | holds, with a model that has no fitted number |
| P4, doors neither speed up nor slow down | holds within the limits of Section 3.6 |
| P5, at the wall and not on the seam | holds; no wake found, limit about a third |

2.3, 3.1 and 6.1 had their limits set with trial numbers in view. P2, P3 (4.2, 4.3), P4 and 6.2 are predictions that could have failed.

### 3.10 Open points

1. The pairs that stay: 18 to 22 above the floor even in the best state found. Is there a sharper bound that counts them, as ribbon by ribbon counting cannot? (Lead: 2.6, the ribbons that miss the pore.)
2. One cell, one distance from the seed, one wall made at one moment. A pore in a real melt has a wall that forms while the front passes; by the lemma, what it then forces is what the tiling was like at that moment. That was not simulated.
3. Gates G64 to G67 on this record.

## 4. Amendments after a production result was seen

None. `git diff 54c2970 -- src scripts/m9/common.py scripts/m9/parts.py scripts/m9/production.py scripts/m9/exit_test.py scripts/m9/walk_model.c scripts/m9/walk_model.py` is empty. Added since: `two_machines.py` and `figures.py` (committed before part c was complete), `after_the_fact.py`
(written afterwards, decides nothing).
