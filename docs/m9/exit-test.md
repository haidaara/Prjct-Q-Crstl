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
   nine checks held in every run. It changed the plan of the analysis, before any production run:
   * Lines that state an equality now also need three standard errors to be no larger than the band (asked for by the gates thread). Before, such a line
     passed the more easily the less it knew. The numbers of runs were raised where this needs it: 160 for the slow front in part b, 80 for pore, pin and ghost
     in part c.
   * 2.3: the prediction moved from 0.55 to 0.60, the mean of pilot and dry run. 3.1: the band went from 15% to 20%, because the pilot
     value is 12%. 6.1: from 60% to "most" (50%), with its error; the dry run gave 69 to 75%. These three bands were set with the pilot numbers in view: if
     they hold, that is not a prediction that came true.
   * 5.1 was an equality. What is claimed is that an open door is no faster, so it is one-sided now. Its later reading went from 10,000 to 3,000 sweeps: by
     10,000 about one mismatch per run is left on the pinned side, and the ratio says nothing.
   * 3.3 was added: the comparison with long anneals (asked for by the Independent review, because the floor is not always reached).
   * 6.2 is read 1,000 sweeps after the arms have met, not at once.
   * 7.1 no longer contains heat bath. That rule accepts moves without cost only half the time, so its clock is slower, and totals at equal time cannot
     agree. The unpaired mismatches can (7.2).
   * 2.6 was added: a cut wall keeps pairs on ribbons that miss the pore.
6. **Run scripts**: `tests/m9/test_runs.py` (a reading leaves the run untouched; losses and doors add up; pore, pin and ghost of one start stand at one
   place; seeds). **Walk model**: `tests/m9/test_walk_model.py` against the exact solution of small cases.

## 2. Protocol

### 2.1 Common to all runs

* Sampler `ArrivalSampler`: uniform pick over all vertices, Metropolis acceptance, temperature of a flip read at the centre of its
  hexagon. Time is the count of attempts.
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

* **1.1** Each of the nine checks holds in every run (nine lines, no tolerance). They contain the exact half of the door prediction: a mismatch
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
* **4.3** The walk model at the same total loss lies between 0.05 below and 0.15 above the tiling at each of the three speeds, both radii together.

### 2.6 Part 5: how fast (P4)

* **5.1** The fraction of the excess left on the F pieces of the pore, over the fraction left on the same pieces when the region is pinned,
  is above 0.67 after 1,000 and after 3,000 sweeps, beyond the error. Reported at the other times.
* **5.2** The time in which half of the excess goes grows from cold side 3 to 4 and from 4 to 5, each step beyond the error.

### 2.7 Part 6: where (P5)

* **6.1** At the end more than half of the excess over the ghost lies within 8 edge lengths of the wall, beyond the error, for radius 3, 6 and 10.
* **6.2** 1,000 sweeps after the arms of the ghost have met there are fewer than twice as many mismatches on the meeting line (10 wide, from 5 to 30 behind the
  obstacle) as on the two strips beside it, beyond the error. Reported at 0 and 30,000 sweeps, and for the pores.

### 2.8 Part 7: controls

* **7.1** Straight front and uniform cooling leave as many mismatches at the end as the normal case at the same places, within 20%.
* **7.2** Heat bath leaves as many unpaired mismatches as Metropolis, within 10%.
* Reported: flips stopped behind the front; long anneals against the floor and against what the front left.

**How a line is judged.** An equality "within X" passes if the difference is at most X plus three standard errors, *and* three standard errors are at most X. "Beyond
the error" means that the statement holds with three standard errors taken off. A line that fails is reported as failed, with its explanation in Section 3.

### 2.9 Power

From the scatter of the dry run, scaled to the number of runs (the scatter of four runs is itself uncertain by 40%). Equality lines, three expected standard errors against the
band: 2.1 and 2.2 0.09 to 0.19 against 0.25; 2.3 0.04 against 0.12; 2.5 1.8 against 3; 3.2 0.02 against 0.10; 3.3 0.01 against 0.10; 4.3 0.06 against 0.10; 7.1 0.12
against 0.20; 7.2 not known before, about 0.03 against 0.10. Other lines, expected distance from the limit in standard errors: 2.4 about 6; 2.6 about 7; 3.1 5 or more; 4.1 above 10; 4.2 at least 5; 5.1 about 10
at 1,000 and at least 5 at 3,000; 5.2 4 to 6; 6.1 at least 7; 6.2 about 5.

Most at risk:

* **2.2** for the ellipse across the front: the dry run has it at 0.72 of the mean, outside the band by less than its error.
* **5.2**: the two steps in cold temperature are factors of 2 to 3 in time.
* **1.1** has no tolerance: one failure in 1,440 runs fails it.
