# G25 inventory: every fit, extrapolation, subtraction and quoted interval, and what it feeds

Step 1 of G25 (`gates/protocols/stage3.md`), committed before step 2 runs. Made by reading
`scripts/m2` to `scripts/m7`, `src/annealing/survival.py` and `src/measures`. The last column names
the closure entry of `gates/g25_closure.py`, or says why there is none.

"Called" means the closure runs the project's own function. "Copied" means the estimator stands
inline in a long script, so its formula is copied into the gate with its file and line named.

## A. Fits and extrapolations

| Where | What it does | Published number it feeds | Closure |
| --- | --- | --- | --- |
| `scripts/m2/infinite_temperature_width.py` `main` | weighted line of W2 against ln N, K = 1/(2 pi slope); weights from the scatter of 4 chains | M2: slope 0.2079, K from the slope | `m2 slope`, `m2 K` (called, whole `main`) |
| the same, `K_by_mode`; `scripts/m2/spectrum_methods.py` | K of one wave: mean of 4 chain values, error from their scatter | M2: K per wave, choice of the method | `m2 K of one wave` (called; the second script uses the same estimator) |
| `scripts/m5/exit_test.py` `extrapolate`, `part5` | line in 1/N through four cells, value at infinite size | M5: e(infinite) at 14 temperatures (Eqs. 6.11, 6.12) | `m5 e(inf)` (called) |
| `part5`, `entropy_integral` (tail "fit") | Simpson sum over beta with a fitted tail | M5: entropy 0.3914 (Eq. 6.14) | `m5 entropy` (called) |
| `part3`, `entropy_integral` (tail "gap") | the same on the 29-tile cell | M5: 0.20946(4) | `m5 entropy 29` (called) |
| `part4` | common slope in 1/N of the two strain families | M5: slope -1.40 (Fig. 17) | `m5 common slope` (called) |
| `part4` | quadratic in the strain, value at zero strain | M5: 0.1601(1) (0.1600) | `m5 zero strain` (called) |
| `part4` | line in 1/N through the three largest cells | M5: 0.16010, a check | `m5 three cells` (called, truth without strain term, as that fit assumes) |
| `part6` | line of W2 minus the ideal width against ln N | M5: Fig. 22 line (failed as committed), K at beta 0 | `m5 slope ideal` (called; the truth is a line after the subtraction, as assumed) |
| `scripts/m5/zero_temperature.py`, `scripts/m5/addendum.py` `slope` | line of W2 - W0 against ln N, W0 with its own error | M5: slope x exp(2 beta) at 13 temperatures; 0.994, 1.130, 1.150 with 9,349 tiles | `m5 slope W0`, `m5 slope W0 three largest` (called) |
| `scripts/m5/low_temperature.py`, `zero_temperature.py`, `addendum.py` | K from one wave with the zero-temperature power taken out | M5: K exp(-2 beta), thermal part | `m5 K thermal` (copied, addendum.py `vals`) |
| `scripts/m5/analysis.py` `point` | mean and error of a point from 8 chains; c; K of a wave | every M5 number with an error | `m5 point ...` (called, on synthetic chains) |
| `scripts/m5/ring_profile.py` | weighted mean of the three inner rings | M5: 0.161 beyond nine edge lengths | `m5 inner rings` (copied) |
| `scripts/m6/exit_test.py` `decay_time`, `part2` | weighted line through ln(signal), error by leaving out 1/20 of the chains | M6: odd-mode times 102(6), 254(10), 663(35) | `m6 odd time` (`decay_time` called, jackknife loop copied) |
| `scripts/m6/exit_test.py` `power_law` | straight line in logarithms | M6: N^1.08 sweeps, N^1.61 moves; slope 1.87 of ln(odd time) against beta | `m6 exponent ...` (called) |
| `scripts/m6/after_the_fact.py` | time constant = exposure / events, error 1/sqrt(events) | M6: escape times from traps | `m6 trap time` (copied) |
| `src/measures/perp.py` `fitted_strain`, `local_strain` | least-squares plane, no interval quoted | M2: strain_fit_norm of the reference | none: no error is quoted; tested on known tilings in `tests/m2/test_measures.py` |
| `src/measures/fourier.py` `peak_profile`, `ideal_peak_height` | width at half height by interpolation; plane through the peak phase | M2: 0.091 | none: no error is quoted, one fixed tiling |

## B. Error bars and intervals

| Where | What it quotes | Published number it feeds | Closure |
| --- | --- | --- | --- |
| `src/sampler/errors.py` `tau_int` | correlation time, one sigma | M4, M5 tables of times | `tau_int` (called) |
| `errors.blocking` | error of a mean | all M4, M5 means | `blocking` (called); on exact chains: G24 |
| `errors.mean_with_error`, `combine_runs`, `specific_heat`, `weighted_mean` | the same, over runs | M4, M5 | G24 and G27 on exact chains; `m5 point` here |
| `src/annealing/survival.py` `kaplan_meier` | share not yet healed | M6, M7 figures and medians | `kaplan_meier` (called; no interval is quoted, line A only) |
| `survival.quantile_time` | median and 90% time, 95% interval | M6 part 3, M7 parts 1 and 6 | `quantile ...` (called, 1,000 resamples as in production) |
| `survival.wilson` (and the copy in `scripts/m7/figures.py`) | rate, 95% interval | every healed or stuck share of M6, M7 | `wilson ...` (called) |
| `survival.mean_with_error` | mean over runs, one sigma | mismatches left (M6 part 4, M7 table) | `run mean ...` (called) |
| `scripts/m7/exit_test.py` `part4` | (wall / bulk) with the obstacle over the same for the clean cell | M7: 0.530(6) next to pins; 0.892(7), 1.05(3), 1.10(6) next to pores | `m7 like for like` (copied) |
| `scripts/m7/figures.py` `fig_density` | the same ratio per distance bin | M7 figure | none of its own: same formula, bins with fewer counts |
| `scripts/m5/analysis.py` `groups` | weighted means by kind of start | z of heating against cooling (M5 part 7) | none: only feeds a test, not a number |
| `two_shares`, `rank_p`, `stats.binomtest` (M6, M7) | probabilities of tests | pass lines only | none: no estimate and no interval |

## C. Subtractions of a constant

The ideal width (`part6`), the zero-temperature width W0 (`zero_temperature.py`), the
zero-temperature power (`low_temperature.py`, `addendum.py`), the lowest energy 2 (M6, "left") and
E_ref, the lowest energy seen (M7 part 3; an upper bound, no error quoted). The first four are inside
the entries above. The last is an extreme value and has no model to draw from.

M3 and M4 have no fit of their own: M3 counts exactly, and M4 uses the tools of table B.
