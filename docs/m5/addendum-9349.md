# M5 addendum: the 9,349-tile cell at low temperature

Asked by the Master plan thread on 11 December 2026 after the cross-checks of M5 (plan rev
261). Section 1 is the protocol; it and `scripts/m5/addendum.py` are committed before any chain
of this cell is run at these temperatures. Section 2 is the record.

## 1. Protocol

**Question.** With the zero-temperature width W0 subtracted, the slope of the width against
ln N over the five cells, times exp(2 beta), is 0.928(4), 0.951(7), 0.950(15) at beta = 2.5,
3, 3.5 (exit-test.md, 3.8): it appears to level off, which would be the law K proportional to
exp(2 beta) of Tang and Jarić's Eq. 5.18 where their own Fig. 22 still rises (1.00, 1.10,
1.10). Does one more cell bear this out?

**What is already known from the five cells and is stated here before the run.** The line in
ln N is rejected by chi-square over five cells. Fits to the larger cells alone give larger
values, closer to the figure, and no clear levelling:

| beta | five cells | 521, 1,364, 3,571 | 1,364 and 3,571 |
|---:|---:|---:|---:|
| 2.5 | 0.928(4) | 0.990(7) | 1.019(18) |
| 3 | 0.951(7) | 1.065(14) | 1.108(19) |
| 3.5 | 0.950(15) | 1.035(28) | 1.071(42) |

So the five-cell "plateau near 0.94" may be made by the small cells. The new cell tests that.

**Runs** (compiled sampler, as in the scan).

* Cell (34, 21), 9,349 tiles, at beta = 2.5, 3, 3.5.
* Pilot: one chain per temperature, 3,000 readings 93 sweeps apart (0.01 sweeps per tile),
  2,000 sweeps discarded; read again more closely if the slowest time is below two spacings.
  Slowest of the integrated times of the energy, the width and the six longest waves.
  Written to `docs/m5/logs/times_9349.json`. Not used in any result.
* Production: eight chains per temperature, kinds of start as in the scan (two ideal, two
  half-turn image, four from a random tiling after 7,480 sweeps at beta = 0). Each discards 30
  slowest times, then takes 8,000 readings a quarter of a slowest time apart: 2,000 slowest
  times.
* Zero-temperature width: four chains at beta = 40 (two from each half-turn start), 20,000
  sweeps discarded, 3,000 readings 40 sweeps apart.

**Numbers.** Chains to numbers as in exit-test.md 2.2. W0 of the five smaller cells from
`zero_temperature.log`. Slopes by weighted least squares of W2 - W0 against ln N, times
exp(2 beta).

**Lines.**

1. Quality: energy, width and longest wave of each new point have a plateau and a closed
   window in at least six of eight chains; chains from the lowest energy and from a random
   tiling agree (z below 4 for energy and width); each chain is at least 2,000 times the
   integrated time of its own longest wave, as measured in production (the pilot can
   understate it).
2. The cold chains stay at energy 2.
3. Asked by the Master plan thread: the slope over six cells is within 0.03 (the systematic
   error quoted for the five-cell value) plus two combined statistical errors of the
   five-cell value, at each temperature.
4. The local slope between 3,571 and 9,349 tiles, times exp(2 beta), is within two combined
   errors (their bar, reading 0.01, ours) of the point of Fig. 22, at each temperature.

**The question itself has a decision rule, not a pass/fail line.** From the three largest
cells (1,364, 3,571, 9,349), slope times exp(2 beta) at beta = 3 and 3.5 against the value at
2.5: if both are within 0.06 plus two combined errors of it, the record says "levels off
from 2.5"; if either is higher by more, "still rising, as in Fig. 22"; otherwise "not
decided". The six-cell and local values are reported beside it, and the chi-square of each
fit. Whatever the answer, the claim for the paper is worded from the larger cells.

Reported without criterion: K exp(-2 beta) of the three longest waves of the new cell with
the zero-temperature power taken out; the number of thermal mismatches; the energy per tile
beside the 1/N line of the scan.

A failed line stays failed. A point that is not trusted is rerun longer with new seeds and
both outcomes are recorded.

## 2. Record

Log: `docs/m5/logs/addendum_9349.log`; pilot `times_9349.json`. 28 chains, about two hours on
four cores. **12 of 16 lines pass; four failed and stay failed.**

**Answer by the rule of the protocol: still rising, as in Fig. 22.** The levelling near 0.94
seen over five cells was made by the small cells.

| beta | five cells | six cells | 1,364 to 9,349 | local 3,571 to 9,349 | Fig. 22 |
|---:|---:|---:|---:|---:|---:|
| 2.5 | 0.928(4) | 0.939(3) | 0.994(11) | 0.966(19) | 1.002(90) |
| 3 | 0.951(7) | 1.012(5) | 1.130(9) | 1.149(17) | 1.10(30) |
| 3.5 | 0.950(15) | 1.042(9) | 1.150(17) | 1.206(33) | 1.10(40) |

(slope of W2 - W0 against ln N, times exp(2 beta)). Three largest cells: beta = 3 minus
beta = 2.5 is +0.136 against a band of 0.089, beta = 3.5 minus 2.5 is +0.156 against 0.100.
The line through the three largest cells is acceptable at each temperature (chi-square 3.2,
1.7, 4.0 on 1), where the line through all six is rejected (199, 287, 78 on 4).

Lines:

* Zero-temperature width of the new cell 0.83540(0), four chains, all at energy 2. Passed.
* Plateau in at least six of eight chains for energy, width and longest wave at all three
  temperatures (8/8/8, 8/8/7, 8/7/7). Passed.
* Chains from the lowest energy against chains from a random tiling: largest z 2.1 (width at
  beta = 2.5). Passed.
* **Failed (2 of 3): chain length of 2,000 integrated times of the longest wave.** Shortest
  chain 1,300 at beta = 2.5 and 1,474 at beta = 3.5 (2,192 at beta = 3). The pilot understated
  the time: 140 against 150 to 215 sweeps in production at 2.5, 251 against 181 to 342 at 3.5.
  The plateau lines pass and the calibration finds error bars right from 1,000 correlation
  times, so the points were not rerun; the Master plan thread's condition of 2,000 is not met
  at two temperatures and that is stated.
* **Failed (2 of 3): six-cell slope within 0.03 of the five-cell value.** +0.010 at beta =
  2.5, +0.061 at 3, +0.092 at 3.5. This is the finding, not a fault of the runs: adding one
  large cell moves the fit by more than the systematic error quoted for the five-cell value,
  so that value and its "0.03" do not stand. The systematic error of a fit over all cells is
  at least 0.1 at beta of 3 and more.
* Local slope between 3,571 and 9,349 tiles against Fig. 22: -0.036, +0.049, +0.106, inside
  the allowed 0.19, 0.60, 0.80. Passed.

Without criterion:

* Thermal stiffness of the three longest waves of the new cell, K exp(-2 beta): 0.181(2) at
  beta = 2.5, 0.167(1) at 3, 0.165(2) at 3.5 (the three waves agree within 0.006). On 3,571
  tiles: 0.187, 0.180, 0.187. So the value still falls with size, and now also with
  temperature; Fig. 22's plateau corresponds to 0.145. The cell holds 230, 107 and 46 thermal
  mismatches.
* **Energy.** The new cell has e = 0.024842(11), 0.011618(9), 0.005159(6) at beta = 2.5, 3,
  3.5. The line in 1/N of the exit test predicted 0.02433, 0.01096, 0.00454 for it: wrong by
  45 standard errors and more. The energy is not monotonic in the size at low temperature (at
  beta = 3: 0.01594, 0.01167, 0.01103, 0.01135, 0.01162 from 199 to 9,349 tiles), and the
  infinite-size values of the exit test at beta of 2.5 and more were too low. The new cell
  lies 0.00015, 0.00012 and 0.00003 above Eq. 6.11 of Tang and Jarić, inside their error of
  0.0005. The statement "5% and 15% below the published fit" in the M5 record was an artefact
  of our extrapolation and is withdrawn; their fit is right within its error.

**What may be claimed.** In the four-level model the width grows with the size down to
beta = 3.5 on cells up to 9,349 tiles, at a rate that agrees with Fig. 22 of Tang and Jarić,
including its rise between beta = 2.5 and 3. There is no new result beyond their figure: the
apparent levelling is withdrawn. Whether the product levels off between 3 and 3.5 (1.130(9)
against 1.150(17) from the three largest cells) is not decided.

## 3. How small a difference the "equal" lines could see (25 December 2026)

Asked for by the audit of past checks of 25 December 2026. No line, limit or verdict changes. A line that says "these agree" fails only when
the difference is above its limit; the table gives the true difference that would have failed it in four runs out of five (in
brackets: in one run out of two). Script `scripts/visible_difference.py`, log `logs/visible_difference.log`.

| Line | beta 2.5 | beta 3 | beta 3.5 |
|---|---:|---:|---:|
| ideal and random starts, energy | 0.4% (0.4%) | 0.8% (0.6%) | 1.1% (0.9%) |
| ideal and random starts, width above W0 | 2.7% (2.2%) | 2.1% (1.7%) | 1.9% (1.6%) |
| six-cell against five-cell slope | 5% (4%) | 5% (5%), failed | 8% (7%), failed |
| local slope against Fig. 22 | 26% (18%) | **78% (55%)** | **104% (73%)** |

The first two rows use errors that the log gives to one or two digits. **The numbers of the third row are lower bounds:** they use the formal errors of
the slopes, and the five-cell fits behind them are rejected by chi-square (178, 119 and 17 on 3), so the true errors are larger. **The comparison with Fig. 22 at beta 3 and 3.5 could hardly fail:** the
published error bars are 0.30 and 0.40 on 1.10. The sentence of Section 2 that the width grows "at a rate that agrees with Fig. 22 of
Tang and Jarić" is to be read as consistent with their figure at these two temperatures, not as a confirmation of its values. Only beta 2.5
is a real comparison, to about a quarter.
