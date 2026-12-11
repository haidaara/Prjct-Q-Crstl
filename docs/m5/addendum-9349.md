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

(to be written after the runs)
