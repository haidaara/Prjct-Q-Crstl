# G25: systematic errors of the analyses

Made by `gates/g25_tables.py`.

## 1. Bias and coverage of each analysis

The data are drawn from the model that the analysis assumes. Bias over error uses the median quoted error (a quarter of a 95% interval).

| Analysis | Bias of the mean | Bias over quoted error | Bias of the median | Mean pull | Coverage | Sets | Feeds |
| --- | --- | --- | --- | --- | --- | --- | --- |
| m2 K | -0.03% | -0.08 | -0.03% | -0.01 | 0.468 of 0.683 | 4000 | M2: slope 0.2079 of W2 against ln N, K = 0.766 |
| m2 K of one wave | +0.04% | +0.03 | +0.06% | +0.02 | 0.620 of 0.683 | 4000 | M2: K per wave |
| m2 slope | +0.03% | +0.09 | +0.03% | +0.00 | 0.467 of 0.683 | 4000 | M2: slope 0.2079 of W2 against ln N, K = 0.766 |
| m5 K thermal beta 2.0 | -0.00% | -0.00 | -0.06% | +0.01 | 0.663 of 0.683 | 1000 | M5: K exp(-2 beta), thermal part |
| m5 K thermal beta 3.0 | +0.01% | +0.02 | -0.01% | -0.01 | 0.699 of 0.683 | 1000 | M5: K exp(-2 beta), thermal part |
| m5 K thermal beta 3.5 | +0.05% | +0.02 | +0.08% | +0.00 | 0.677 of 0.683 | 1000 | M5: K exp(-2 beta), thermal part |
| m5 entropy 29 | +0.00% | +0.03 | +0.00% | -0.03 | 0.682 of 0.683 | 1000 | M5: entropy 0.20946 of the 29-tile cell |
| m5 inner rings | +0.01% | +0.04 | +0.00% | +0.04 | 0.679 of 0.683 | 1000 | M5: 0.161 beyond nine edge lengths |
| m5 slope W0 beta 0.0 | +0.00% | +0.01 | +0.00% | +0.04 | 0.695 of 0.683 | 1000 | M5: slope x exp(2 beta) with W0, Fig. 22 |
| m5 slope W0 beta 0.25 | +0.00% | +0.02 | +0.00% | +0.01 | 0.680 of 0.683 | 1000 | M5: slope x exp(2 beta) with W0, Fig. 22 |
| m5 slope W0 beta 0.5 | -0.01% | -0.04 | -0.01% | -0.03 | 0.686 of 0.683 | 1000 | M5: slope x exp(2 beta) with W0, Fig. 22 |
| m5 slope W0 beta 0.75 | -0.00% | -0.00 | +0.00% | +0.04 | 0.692 of 0.683 | 1000 | M5: slope x exp(2 beta) with W0, Fig. 22 |
| m5 slope W0 beta 1.0 | -0.00% | -0.02 | -0.00% | -0.01 | 0.677 of 0.683 | 1000 | M5: slope x exp(2 beta) with W0, Fig. 22 |
| m5 slope W0 beta 1.25 | +0.01% | +0.05 | +0.01% | +0.03 | 0.688 of 0.683 | 1000 | M5: slope x exp(2 beta) with W0, Fig. 22 |
| m5 slope W0 beta 1.5 | +0.01% | +0.02 | +0.00% | -0.06 | 0.708 of 0.683 | 1000 | M5: slope x exp(2 beta) with W0, Fig. 22 |
| m5 slope W0 beta 1.75 | -0.02% | -0.05 | -0.02% | -0.02 | 0.665 of 0.683 | 1000 | M5: slope x exp(2 beta) with W0, Fig. 22 |
| m5 slope W0 beta 2.0 | -0.01% | -0.02 | -0.01% | -0.04 | 0.710 of 0.683 | 1000 | M5: slope x exp(2 beta) with W0, Fig. 22 |
| m5 slope W0 beta 2.25 | +0.00% | +0.01 | -0.00% | +0.01 | 0.698 of 0.683 | 1000 | M5: slope x exp(2 beta) with W0, Fig. 22 |
| m5 slope W0 beta 2.5 | -0.02% | -0.04 | -0.02% | +0.02 | 0.676 of 0.683 | 1000 | M5: slope x exp(2 beta) with W0, Fig. 22 |
| m5 slope W0 beta 3.0 | -0.01% | -0.02 | +0.00% | -0.01 | 0.706 of 0.683 | 1000 | M5: slope x exp(2 beta) with W0, Fig. 22 |
| m5 slope W0 beta 3.5 | +0.06% | +0.05 | +0.05% | -0.02 | 0.702 of 0.683 | 1000 | M5: slope x exp(2 beta) with W0, Fig. 22 |
| m5 slope W0 three largest beta 2.5 | -0.03% | -0.04 | -0.04% | -0.00 | 0.713 of 0.683 | 1000 | M5: slope x exp(2 beta) with W0, Fig. 22 |
| m5 slope W0 three largest beta 3.0 | -0.03% | -0.02 | -0.04% | -0.06 | 0.676 of 0.683 | 1000 | M5: slope x exp(2 beta) with W0, Fig. 22 |
| m5 slope W0 three largest beta 3.5 | +0.11% | +0.04 | +0.09% | +0.02 | 0.664 of 0.683 | 1000 | M5: slope x exp(2 beta) with W0, Fig. 22 |
| m5 point K of a wave | +0.05% | +0.05 | +0.00% | -0.00 | 0.725 of 0.683 | 1000 | every M5 point |
| m5 point W2 | +0.00% | +0.05 | +0.00% | -0.04 | 0.723 of 0.683 | 1000 | every M5 point |
| m5 point c | -0.02% | -0.02 | -0.04% | -0.06 | 0.706 of 0.683 | 1000 | every M5 point |
| m5 point e | -0.00% | -0.03 | -0.01% | +0.02 | 0.729 of 0.683 | 1000 | every M5 point |
| m5 point index | -0.00% | -0.03 | -0.00% | -0.06 | 0.694 of 0.683 | 948 | every M5 point |
| m5 K at beta 0 | -0.01% | -0.04 | -0.01% | +0.01 | 0.690 of 0.683 | 1000 | M5: K at infinite temperature |
| m5 common slope | -0.02% | +0.01 | -0.02% | +0.04 | 0.663 of 0.683 | 1000 | M5: slope -1.40 of Fig. 17 |
| m5 e(inf) beta 0.0 | +0.00% | +0.05 | +0.00% | +0.05 | 0.645 of 0.683 | 1000 | M5: e(infinite) at 14 temperatures |
| m5 e(inf) beta 0.25 | -0.00% | -0.01 | -0.00% | +0.01 | 0.648 of 0.683 | 1000 | M5: e(infinite) at 14 temperatures |
| m5 e(inf) beta 0.5 | +0.00% | +0.05 | +0.00% | -0.02 | 0.696 of 0.683 | 1000 | M5: e(infinite) at 14 temperatures |
| m5 e(inf) beta 0.75 | -0.00% | -0.01 | -0.00% | +0.03 | 0.710 of 0.683 | 1000 | M5: e(infinite) at 14 temperatures |
| m5 e(inf) beta 1.0 | +0.00% | +0.01 | +0.00% | +0.03 | 0.672 of 0.683 | 1000 | M5: e(infinite) at 14 temperatures |
| m5 e(inf) beta 1.25 | +0.00% | +0.01 | +0.00% | -0.03 | 0.705 of 0.683 | 1000 | M5: e(infinite) at 14 temperatures |
| m5 e(inf) beta 1.5 | +0.00% | +0.01 | +0.00% | +0.04 | 0.682 of 0.683 | 1000 | M5: e(infinite) at 14 temperatures |
| m5 e(inf) beta 1.75 | -0.00% | -0.08 | -0.00% | -0.00 | 0.685 of 0.683 | 1000 | M5: e(infinite) at 14 temperatures |
| m5 e(inf) beta 2.0 | -0.00% | -0.00 | -0.00% | +0.06 | 0.701 of 0.683 | 1000 | M5: e(infinite) at 14 temperatures |
| m5 e(inf) beta 2.25 | -0.00% | -0.02 | -0.00% | -0.03 | 0.683 of 0.683 | 1000 | M5: e(infinite) at 14 temperatures |
| m5 e(inf) beta 2.5 | -0.00% | -0.02 | +0.00% | +0.01 | 0.673 of 0.683 | 1000 | M5: e(infinite) at 14 temperatures |
| m5 e(inf) beta 3.0 | -0.00% | -0.02 | -0.00% | -0.03 | 0.674 of 0.683 | 1000 | M5: e(infinite) at 14 temperatures |
| m5 e(inf) beta 3.5 | +0.00% | +0.00 | -0.01% | -0.04 | 0.706 of 0.683 | 1000 | M5: e(infinite) at 14 temperatures |
| m5 e(inf) beta 4.0 | +0.03% | +0.06 | +0.02% | -0.02 | 0.667 of 0.683 | 1000 | M5: e(infinite) at 14 temperatures |
| m5 entropy | -0.00% | -0.00 | -0.00% | -0.00 | 0.693 of 0.683 | 1000 | M5: entropy 0.3914 |
| m5 slope ideal beta 0.0 | +0.01% | +0.04 | +0.01% | -0.01 | 0.690 of 0.683 | 1000 | M5: Fig. 22 line of the exit test |
| m5 slope ideal beta 0.25 | -0.00% | -0.00 | +0.00% | -0.05 | 0.699 of 0.683 | 1000 | M5: Fig. 22 line of the exit test |
| m5 slope ideal beta 0.5 | +0.00% | +0.01 | +0.00% | -0.03 | 0.668 of 0.683 | 1000 | M5: Fig. 22 line of the exit test |
| m5 slope ideal beta 0.75 | +0.01% | +0.02 | +0.00% | -0.01 | 0.668 of 0.683 | 1000 | M5: Fig. 22 line of the exit test |
| m5 slope ideal beta 1.0 | +0.01% | +0.03 | +0.01% | -0.02 | 0.689 of 0.683 | 1000 | M5: Fig. 22 line of the exit test |
| m5 slope ideal beta 1.25 | +0.00% | +0.01 | +0.00% | -0.01 | 0.675 of 0.683 | 1000 | M5: Fig. 22 line of the exit test |
| m5 slope ideal beta 1.5 | -0.01% | -0.02 | -0.00% | +0.06 | 0.704 of 0.683 | 1000 | M5: Fig. 22 line of the exit test |
| m5 slope ideal beta 1.75 | +0.01% | +0.04 | +0.01% | -0.06 | 0.657 of 0.683 | 1000 | M5: Fig. 22 line of the exit test |
| m5 slope ideal beta 2.0 | +0.01% | +0.04 | +0.01% | +0.01 | 0.694 of 0.683 | 1000 | M5: Fig. 22 line of the exit test |
| m5 slope ideal beta 2.25 | -0.02% | -0.04 | -0.01% | +0.01 | 0.667 of 0.683 | 1000 | M5: Fig. 22 line of the exit test |
| m5 slope ideal beta 2.5 | -0.00% | -0.00 | -0.00% | +0.02 | 0.684 of 0.683 | 1000 | M5: Fig. 22 line of the exit test |
| m5 slope ideal beta 3.0 | +0.02% | +0.03 | +0.02% | -0.07 | 0.685 of 0.683 | 1000 | M5: Fig. 22 line of the exit test |
| m5 slope ideal beta 3.5 | +0.02% | +0.01 | +0.01% | -0.07 | 0.688 of 0.683 | 1000 | M5: Fig. 22 line of the exit test |
| m5 slope ideal beta 4.0 | -0.03% | +0.02 | -0.01% | +0.03 | 0.685 of 0.683 | 1000 | M5: Fig. 22 line of the exit test |
| m5 three cells | +0.00% | +0.01 | +0.00% | +0.01 | 0.678 of 0.683 | 1000 | M5: 0.16010, three largest cells |
| m5 zero strain | +0.00% | +0.01 | +0.00% | -0.02 | 0.656 of 0.683 | 1000 | M5: 0.1601 at zero strain |
| m6 exponent of moves | +0.01% | +0.03 | +0.02% | -0.09 | 0.722 of 0.683 | 1000 | M6: N^1.08 sweeps, N^1.61 moves |
| m6 exponent of sweeps | +0.01% | +0.01 | -0.02% | +0.03 | 0.680 of 0.683 | 1000 | M6: N^1.08 sweeps, N^1.61 moves |
| m6 slope of ln(odd time) | -0.08% | -0.02 | -0.07% | -0.04 | 0.683 of 0.683 | 1000 | M6: slope 1.87 of ln(odd time) |
| m6 odd time beta 3.0 | +0.87% | +0.19 | +0.51% | +0.18 | 0.661 of 0.683 | 4000 | M6: odd-mode times 102, 254, 663 |
| m6 odd time beta 3.5 | +0.80% | +0.18 | +0.68% | +0.15 | 0.666 of 0.683 | 4000 | M6: odd-mode times 102, 254, 663 |
| m6 odd time beta 4.0 | +1.45% | +0.29 | +1.16% | +0.21 | 0.649 of 0.683 | 4000 | M6: odd-mode times 102, 254, 663 |
| m7 like for like pin_m beta 2.0 | +0.00% | +0.00 | -0.02% | -0.02 | 0.671 of 0.683 | 4000 | M7: density ratios next to pins and pores |
| m7 like for like pin_m beta 3.0 | -0.04% | -0.01 | -0.03% | +0.00 | 0.686 of 0.683 | 4000 | M7: density ratios next to pins and pores |
| m7 like for like pin_m beta 4.0 | -0.15% | -0.02 | -0.51% | -0.01 | 0.676 of 0.683 | 4000 | M7: density ratios next to pins and pores |
| m7 like for like pore_m beta 2.0 | -0.02% | -0.02 | -0.03% | +0.00 | 0.682 of 0.683 | 4000 | M7: density ratios next to pins and pores |
| m7 like for like pore_m beta 3.0 | -0.06% | -0.02 | -0.00% | -0.03 | 0.666 of 0.683 | 4000 | M7: density ratios next to pins and pores |
| m7 like for like pore_m beta 4.0 | +1.31% | +0.22 | +1.20% | +0.16 | 0.681 of 0.683 | 4000 | M7: density ratios next to pins and pores |
| run mean, healing sweeps of 76 tiles | +0.05% | +0.01 | +0.00% | -0.09 | 0.672 of 0.683 | 4000 | M6 part 1: mean healing sweeps |
| run mean, mismatches left 199 tiles fast cooling | +0.81% | +0.02 | +0.00% | -0.23 | 0.683 of 0.683 | 4000 | M6 part 4, M7 table: mismatches left |
| run mean, mismatches left 521 tiles fast cooling | +0.24% | +0.02 | +0.00% | -0.08 | 0.683 of 0.683 | 4000 | M6 part 4, M7 table: mismatches left |
| run mean, mismatches left M7 damage pin_m | -1.52% | -0.03 | +0.00% | -0.26 | 0.649 of 0.683 | 4000 | M6 part 4, M7 table: mismatches left |
| wilson 199 tiles stuck | not measured |  |  | -0.06 | 0.955 of 0.95 | 4000 | healed and stuck shares of M6 and M7 |
| wilson 3,571 tiles fast cooling | not measured |  |  | -0.24 | 0.933 of 0.95 | 4000 | healed and stuck shares of M6 and M7 |
| wilson 521 tiles fast cooling | not measured |  |  | +0.05 | 0.941 of 0.95 | 4000 | healed and stuck shares of M6 and M7 |
| wilson 76 tiles beta 4 | not measured |  |  | +0.12 | 0.947 of 0.95 | 4000 | healed and stuck shares of M6 and M7 |
| wilson M7 damage pore_m | not measured |  |  | +0.22 | 0.952 of 0.95 | 4000 | healed and stuck shares of M6 and M7 |
| kaplan_meier at the median | not measured |  |  | -0.02 | no interval | 4000 | healing curves of M6 and M7 |
| m6 trap time 199 tiles beta 4.0 | -0.42% | -0.03 | -1.40% | -0.17 | 0.680 of 0.683 | 4000 | M6: escape times from traps |
| m6 trap time 199 tiles beta 5.0 | +7.75% | +0.26 | +0.06% | -0.21 | 0.695 of 0.683 | 4000 | M6: escape times from traps |
| m6 trap time 76 tiles beta 4.0 | +6.99% | +0.26 | +1.09% | -0.19 | 0.696 of 0.683 | 4000 | M6: escape times from traps |
| quantile M6 3571 tiles beta 3.5, q 0.5 | -0.69% | -0.04 | -1.30% | -0.13 | 0.944 of 0.95 | 4000 | M6 part 3: healing times |
| quantile M6 3571 tiles beta 4.0, q 0.5 | -0.30% | -0.02 | -1.51% | -0.12 | 0.948 of 0.95 | 4000 | M6 part 3: healing times |
| quantile M6 3571 tiles beta 4.0, q 0.9 | -1.25% | -0.09 | -2.04% | -0.29 | 0.928 of 0.95 | 4000 | M6 part 3: healing times |
| quantile M6 521 tiles beta 3.5, q 0.5 | -0.10% | -0.01 | -0.38% | -0.10 | 0.948 of 0.95 | 4000 | M6 part 3: healing times |
| quantile M6 521 tiles beta 3.5, q 0.9 | -0.98% | -0.10 | -1.26% | -0.21 | 0.934 of 0.95 | 4000 | M6 part 3: healing times |
| quantile M6 76 tiles beta 3.0, q 0.5 | +0.14% | +0.01 | -0.02% | -0.12 | 0.949 of 0.95 | 4000 | M6 part 3: healing times |
| quantile M6 76 tiles beta 3.0, q 0.9 | -1.22% | -0.13 | -1.29% | -0.21 | 0.935 of 0.95 | 4000 | M6 part 3: healing times |
| quantile M7 clean, q 0.5 | -0.84% | -0.05 | -1.87% | -0.14 | 0.948 of 0.95 | 4000 | M7 parts 1 and 6: healing times |
| quantile, runs cut at 1.5 medians, q 0.5 | -4.37% | -0.30 | -4.24% | -0.32 | 0.950 of 0.95 | 4000 | a check of the tool, see table 2 |
| blocking, tau 20 | truth is 0 | +0.00 |  | +0.02 | 0.659 of 0.683 | 2489 | error of every M4 and M5 mean |
| blocking, tau 4 | truth is 0 | -0.03 |  | +0.03 | 0.686 of 0.683 | 3890 | error of every M4 and M5 mean |
| tau_int, tau 20 | +5.83% | +0.32 | -0.42% | -0.08 | 0.746 of 0.683 | 4000 | correlation times of M4 and M5 |
| tau_int, tau 4 | +2.07% | +0.22 | -0.82% | -0.07 | 0.750 of 0.683 | 4000 | correlation times of M4 and M5 |

## 2. Healing times quoted from runs shorter than twice the value, or with an open upper end

4 of 106 published medians and 90% times. G25 measured a bias of -4.4% for a median with runs of 1.5 times its length.

| Published number | Value [95% interval], sweeps | Run length, sweeps | Run length over value | Reached |
| --- | --- | --- | --- | --- |
| M6 part 3, 76 tiles, beta 4.0, q90 | 425 [125, not reached] | 608 | 1.43 | 184 of 200 |
| M6 part 3, 199 tiles, beta 4.5, q90 | 1043 [310, not reached] | 1592 | 1.53 | 185 of 200 |
| M6 part 3, 521 tiles, beta 4.5, q90 | 2529 [1939, 2803] | 4168 | 1.65 | 194 of 200 |
| M6 part 3, 1364 tiles, beta 5.0, q90 | 7866 [6602, 8602] | 10912 | 1.39 | 193 of 200 |

Not reached within the runs, so quoted without a value (17): M6 part 3, 76 tiles, beta 4.5, q90; M6 part 3, 76 tiles, beta 5.0, q90; M6 part 3, 199 tiles, beta 5.0, q90; M6 part 3, 521 tiles, beta 2.0, median; M6 part 3, 521 tiles, beta 2.0, q90; M6 part 3, 521 tiles, beta 5.0, q90; M6 part 3, 1364 tiles, beta 2.0, median; M6 part 3, 1364 tiles, beta 2.0, q90; M6 part 3, 1364 tiles, beta 2.5, median; M6 part 3, 1364 tiles, beta 2.5, q90; M6 part 3, 3571 tiles, beta 2.0, median; M6 part 3, 3571 tiles, beta 2.0, q90; M6 part 3, 3571 tiles, beta 2.5, median; M6 part 3, 3571 tiles, beta 2.5, q90; M6 part 3, 3571 tiles, beta 3.0, median; M6 part 3, 3571 tiles, beta 3.0, q90; M7 part 6, pore_s, energy 0, median.

## 3. Means over fewer than 20 events

84 of 137 published means.

| Published number | Mean (published error) | Events | Exact interval, 68.27% | Exact interval, 95.45% |
| --- | --- | --- | --- | --- |
| M6 part 4, linear_beta_76, total 1: mismatches left | 0.0200 (0.0100) | 4 in 400 runs | 0.0104 to 0.0358 | 0.0053 to 0.0519 |
| M6 part 4, linear_beta_76, total 4: mismatches left | 0.0050 (0.0050) | 1 in 400 runs | 0.0009 to 0.0165 | 0.0001 to 0.0284 |
| M6 part 4, linear_T_76, total 0.25: mismatches left | 0.1800 (0.0515) | 18 in 200 runs | 0.1380 to 0.2332 | 0.1055 to 0.2868 |
| M6 part 4, linear_T_76, total 1: mismatches left | 0.0900 (0.0356) | 9 in 200 runs | 0.0606 to 0.1311 | 0.0405 to 0.1727 |
| M6 part 4, linear_T_76, total 4: mismatches left | 0.0100 (0.0100) | 1 in 200 runs | 0.0017 to 0.0330 | 0.0002 to 0.0568 |
| M6 part 4, geometric_T_76, total 0.25: mismatches left | 0.1800 (0.0515) | 18 in 200 runs | 0.1380 to 0.2332 | 0.1055 to 0.2868 |
| M6 part 4, geometric_T_76, total 1: mismatches left | 0.0100 (0.0100) | 1 in 200 runs | 0.0017 to 0.0330 | 0.0002 to 0.0568 |
| M6 part 4, linear_beta_521, total 1: mismatches left | 0.0500 (0.0156) | 10 in 400 runs | 0.0345 to 0.0713 | 0.0236 to 0.0929 |
| M6 part 4, linear_beta_521, total 4: mismatches left | 0.0100 (0.0071) | 2 in 400 runs | 0.0035 to 0.0232 | 0.0012 to 0.0367 |
| M6 part 4, linear_T_521, total 4: mismatches left | 0.0400 (0.0198) | 4 in 200 runs | 0.0209 to 0.0716 | 0.0106 to 0.1039 |
| M6 part 4, linear_T_521, total 16: mismatches left | 0.0200 (0.0141) | 2 in 200 runs | 0.0071 to 0.0464 | 0.0023 to 0.0735 |
| M6 part 4, geometric_T_521, total 1: mismatches left | 0.0700 (0.0297) | 7 in 200 runs | 0.0442 to 0.1077 | 0.0276 to 0.1459 |
| M6 part 4, geometric_T_521, total 16: mismatches left | 0.0100 (0.0100) | 1 in 200 runs | 0.0017 to 0.0330 | 0.0002 to 0.0568 |
| M6 part 4, linear_beta_1364, total 1: mismatches left | 0.0600 (0.0185) | 12 in 400 runs | 0.0429 to 0.0828 | 0.0306 to 0.1058 |
| M6 part 4, linear_beta_1364, total 16: mismatches left | 0.0150 (0.0086) | 3 in 400 runs | 0.0068 to 0.0296 | 0.0030 to 0.0445 |
| M6 part 4, linear_T_1364, total 4: mismatches left | 0.1900 (0.0542) | 19 in 200 runs | 0.1468 to 0.2444 | 0.1132 to 0.2990 |
| M6 part 4, geometric_T_1364, total 1: mismatches left | 0.1000 (0.0419) | 10 in 200 runs | 0.0689 to 0.1427 | 0.0472 to 0.1858 |
| M6 part 4, geometric_T_1364, total 4: mismatches left | 0.0200 (0.0141) | 2 in 200 runs | 0.0071 to 0.0464 | 0.0023 to 0.0735 |
| M6 part 4, geometric_T_1364, total 16: mismatches left | 0.0100 (0.0100) | 1 in 200 runs | 0.0017 to 0.0330 | 0.0002 to 0.0568 |
| M6 part 4, linear_beta_3571, total 0.25: mismatches left | 0.3400 (0.0855) | 17 in 100 runs | 0.2584 to 0.4441 | 0.1958 to 0.5488 |
| M6 part 4, linear_beta_3571, total 1: mismatches left | 0.0600 (0.0343) | 3 in 100 runs | 0.0273 to 0.1184 | 0.0119 to 0.1780 |
| M6 part 4, linear_beta_3571, total 4: mismatches left | 0.0200 (0.0200) | 1 in 100 runs | 0.0035 to 0.0660 | 0.0005 to 0.1137 |
| M6 part 4, weighting_521, peak_weighted: mismatches left | 0.0250 (0.0132) | 5 in 400 runs | 0.0142 to 0.0419 | 0.0079 to 0.0591 |
| M6 part 4, weighting_521, cold_weighted: mismatches left | 0.0750 (0.0226) | 15 in 400 runs | 0.0559 to 0.0998 | 0.0415 to 0.1248 |
| M6 part 4, weighting_1364, peak_weighted: mismatches left | 0.0950 (0.0246) | 19 in 400 runs | 0.0734 to 0.1222 | 0.0566 to 0.1495 |
| M6 part 4, weighting_1364, cold_weighted: mismatches left | 0.0400 (0.0157) | 8 in 400 runs | 0.0262 to 0.0597 | 0.0170 to 0.0797 |
| M6 part 7, cool_1, metropolis: mismatches left | 0.0500 (0.0156) | 10 in 400 runs | 0.0345 to 0.0713 | 0.0236 to 0.0929 |
| M6 part 7, cool_4, heat_bath: mismatches left | 0.0150 (0.0086) | 3 in 400 runs | 0.0068 to 0.0296 | 0.0030 to 0.0445 |
| M6 part 7, cool_4, metropolis: mismatches left | 0.0100 (0.0071) | 2 in 400 runs | 0.0035 to 0.0232 | 0.0012 to 0.0367 |
| M7 part 3, clean, fast: energy above 2 | 0.0400 (0.0281) | 2 in 100 runs | 0.0142 to 0.0928 | 0.0046 to 0.1470 |
| M7 part 3, clean, fast: pairs | 0.0200 (0.0141) | 2 in 100 runs | 0.0071 to 0.0464 | 0.0023 to 0.0735 |
| M7 part 3, clean, slow: energy above 2 | 0.0600 (0.0445) | 3 in 100 runs | 0.0273 to 0.1184 | 0.0119 to 0.1780 |
| M7 part 3, clean, slow: pairs | 0.0300 (0.0223) | 3 in 100 runs | 0.0137 to 0.0592 | 0.0060 to 0.0890 |
| M7 part 3, pore_s, slow: pairs | 0.1800 (0.0520) | 18 in 100 runs | 0.1380 to 0.2332 | 0.1055 to 0.2868 |
| M7 part 3, pore_m, slow: pairs | 0.1200 (0.0383) | 12 in 100 runs | 0.0858 to 0.1656 | 0.0611 to 0.2116 |
| M7 part 3, pore_l, fast: pairs | 0.1400 (0.0427) | 14 in 100 runs | 0.1030 to 0.1883 | 0.0756 to 0.2370 |
| M7 part 3, pore_l, slow: pairs | 0.0600 (0.0239) | 6 in 100 runs | 0.0362 to 0.0958 | 0.0215 to 0.1322 |
| M7 part 3, pin_s, slow: energy above 2 | 0.3800 (0.0838) | 19 in 100 runs | 0.2936 to 0.4887 | 0.2263 to 0.5981 |
| M7 part 3, pin_s, slow: pairs | 0.1900 (0.0419) | 19 in 100 runs | 0.1468 to 0.2444 | 0.1132 to 0.2990 |
| M7 part 3, pin_m, slow: energy above 2 | 0.0600 (0.0343) | 3 in 100 runs | 0.0273 to 0.1184 | 0.0119 to 0.1780 |
| M7 part 3, pin_m, slow: pairs | 0.0300 (0.0171) | 3 in 100 runs | 0.0137 to 0.0592 | 0.0060 to 0.0890 |
| M7 part 3, pin_l, fast: energy above 2 | 0.2400 (0.0818) | 12 in 100 runs | 0.1717 to 0.3312 | 0.1223 to 0.4232 |
| M7 part 3, pin_l, fast: pairs | 0.1200 (0.0409) | 12 in 100 runs | 0.0858 to 0.1656 | 0.0611 to 0.2116 |
| M7 part 3, pin_l, slow: energy above 2 | 0.0200 (0.0200) | 1 in 100 runs | 0.0035 to 0.0660 | 0.0005 to 0.1137 |
| M7 part 3, pin_l, slow: pairs | 0.0100 (0.0100) | 1 in 100 runs | 0.0017 to 0.0330 | 0.0002 to 0.0568 |
| M7 part 3, pore_4s, fast: pairs | 0.0800 (0.0339) | 8 in 100 runs | 0.0523 to 0.1195 | 0.0339 to 0.1594 |
| M7 part 3, pore_4s, slow: energy above 0 | 0.1500 (0.0386) | 15 in 100 runs | 0.1117 to 0.1996 | 0.0829 to 0.2495 |
| M7 part 3, pin_4s, fast: energy above 2 | 0.1600 (0.0545) | 8 in 100 runs | 0.1046 to 0.2389 | 0.0678 to 0.3187 |
| M7 part 3, pin_4s, fast: pairs | 0.0800 (0.0273) | 8 in 100 runs | 0.0523 to 0.1195 | 0.0339 to 0.1594 |
| M7 part 3, pin_4s, slow: energy above 2 | 0.2200 (0.0629) | 11 in 100 runs | 0.1547 to 0.3083 | 0.1082 to 0.3975 |
| M7 part 3, pin_4s, slow: pairs | 0.1100 (0.0314) | 11 in 100 runs | 0.0773 to 0.1542 | 0.0541 to 0.1987 |
| M7 part 3, pore_ell, slow: pairs | 0.0200 (0.0141) | 2 in 100 runs | 0.0071 to 0.0464 | 0.0023 to 0.0735 |
| M7 part 3, clean_521, fast: energy above 2 | 0.1200 (0.0624) | 6 in 100 runs | 0.0724 to 0.1917 | 0.0431 to 0.2644 |
| M7 part 3, clean_521, fast: pairs | 0.0600 (0.0312) | 6 in 100 runs | 0.0362 to 0.0958 | 0.0215 to 0.1322 |
| M7 part 3, clean_521, slow: energy above 2 | 0.0400 (0.0281) | 2 in 100 runs | 0.0142 to 0.0928 | 0.0046 to 0.1470 |
| M7 part 3, clean_521, slow: pairs | 0.0200 (0.0141) | 2 in 100 runs | 0.0071 to 0.0464 | 0.0023 to 0.0735 |
| M7 part 3, pore_521, fast: pairs | 0.0600 (0.0239) | 6 in 100 runs | 0.0362 to 0.0958 | 0.0215 to 0.1322 |
| M7 part 3, pore_521, slow: pairs | 0.0400 (0.0243) | 4 in 100 runs | 0.0209 to 0.0716 | 0.0106 to 0.1039 |
| M7 part 3, pin_521, slow: energy above 2 | 0.1200 (0.0556) | 6 in 100 runs | 0.0724 to 0.1917 | 0.0431 to 0.2644 |
| M7 part 3, pin_521, slow: pairs | 0.0600 (0.0278) | 6 in 100 runs | 0.0362 to 0.0958 | 0.0215 to 0.1322 |
| M7 part 3, patch, fast: pairs | 0.1100 (0.0373) | 11 in 100 runs | 0.0773 to 0.1542 | 0.0541 to 0.1987 |
| M7 part 3, patch, slow: energy above 0 | 0.1900 (0.0394) | 19 in 100 runs | 0.1468 to 0.2444 | 0.1132 to 0.2990 |
| M7 part 3, patch_pore, fast: pairs | 0.1700 (0.0378) | 17 in 100 runs | 0.1292 to 0.2220 | 0.0979 to 0.2744 |
| M7 part 3, patch_pore, slow: energy above 0 | 0.0600 (0.0239) | 6 in 100 runs | 0.0362 to 0.0958 | 0.0215 to 0.1322 |
| M7 part 3, patch_pin, fast: energy above 0 | 0.1000 (0.0333) | 10 in 100 runs | 0.0689 to 0.1427 | 0.0472 to 0.1858 |
| M7 part 3, patch_pin, fast: pairs | 0.0100 (0.0100) | 1 in 100 runs | 0.0017 to 0.0330 | 0.0002 to 0.0568 |
| M7 part 3, patch_pin, slow: energy above 0 | 0.0600 (0.0239) | 6 in 100 runs | 0.0362 to 0.0958 | 0.0215 to 0.1322 |
| M7 part 5, clean: energy above 2 after the damage | 0.0600 (0.0343) | 3 in 100 runs | 0.0273 to 0.1184 | 0.0119 to 0.1780 |
| M7 part 5, pin_s: energy above 2 after the damage | 0.2000 (0.0603) | 10 in 100 runs | 0.1378 to 0.2853 | 0.0944 to 0.3715 |
| M7 part 5, pin_m: energy above 2 after the damage | 0.0800 (0.0563) | 4 in 100 runs | 0.0417 to 0.1433 | 0.0212 to 0.2077 |
| M7 part 5, patch_pin: energy above 0 after the damage | 0.0900 (0.0379) | 9 in 100 runs | 0.0606 to 0.1311 | 0.0405 to 0.1727 |
| M6 part 4, linear_beta_76, total 16: mismatches left | 0.0000 (0.0000) | 0 in 400 runs | 0.0000 to 0.0092 | 0.0000 to 0.0189 |
| M6 part 4, linear_T_76, total 16: mismatches left | 0.0000 (0.0000) | 0 in 200 runs | 0.0000 to 0.0184 | 0.0000 to 0.0378 |
| M6 part 4, geometric_T_76, total 4: mismatches left | 0.0000 (0.0000) | 0 in 200 runs | 0.0000 to 0.0184 | 0.0000 to 0.0378 |
| M6 part 4, geometric_T_76, total 16: mismatches left | 0.0000 (0.0000) | 0 in 200 runs | 0.0000 to 0.0184 | 0.0000 to 0.0378 |
| M6 part 4, linear_beta_521, total 16: mismatches left | 0.0000 (0.0000) | 0 in 400 runs | 0.0000 to 0.0092 | 0.0000 to 0.0189 |
| M6 part 4, geometric_T_521, total 4: mismatches left | 0.0000 (0.0000) | 0 in 200 runs | 0.0000 to 0.0184 | 0.0000 to 0.0378 |
| M6 part 4, linear_beta_1364, total 4: mismatches left | 0.0000 (0.0000) | 0 in 400 runs | 0.0000 to 0.0092 | 0.0000 to 0.0189 |
| M6 part 4, linear_T_1364, total 16: mismatches left | 0.0000 (0.0000) | 0 in 200 runs | 0.0000 to 0.0184 | 0.0000 to 0.0378 |
| M6 part 4, linear_beta_3571, total 16: mismatches left | 0.0000 (0.0000) | 0 in 100 runs | 0.0000 to 0.0368 | 0.0000 to 0.0757 |
| M7 part 3, pore_4s, slow: pairs | 0.0000 (0.0000) | 0 in 100 runs | 0.0000 to 0.0184 | 0.0000 to 0.0378 |
| M7 part 3, patch, slow: pairs | 0.0000 (0.0000) | 0 in 100 runs | 0.0000 to 0.0184 | 0.0000 to 0.0378 |
| M7 part 3, patch_pore, slow: pairs | 0.0000 (0.0000) | 0 in 100 runs | 0.0000 to 0.0184 | 0.0000 to 0.0378 |
| M7 part 3, patch_pin, slow: pairs | 0.0000 (0.0000) | 0 in 100 runs | 0.0000 to 0.0184 | 0.0000 to 0.0378 |

Upper limits of the means with no event (one-sided), to be quoted in place of 0(0):

| Published number | Runs | Below, 68.27% | Below, 95.45% |
| --- | --- | --- | --- |
| M6 part 4, linear_beta_76, total 16: mismatches left | 400 | 0.0057 | 0.0155 |
| M6 part 4, linear_T_76, total 16: mismatches left | 200 | 0.0115 | 0.0309 |
| M6 part 4, geometric_T_76, total 4: mismatches left | 200 | 0.0115 | 0.0309 |
| M6 part 4, geometric_T_76, total 16: mismatches left | 200 | 0.0115 | 0.0309 |
| M6 part 4, linear_beta_521, total 16: mismatches left | 400 | 0.0057 | 0.0155 |
| M6 part 4, geometric_T_521, total 4: mismatches left | 200 | 0.0115 | 0.0309 |
| M6 part 4, linear_beta_1364, total 4: mismatches left | 400 | 0.0057 | 0.0155 |
| M6 part 4, linear_T_1364, total 16: mismatches left | 200 | 0.0115 | 0.0309 |
| M6 part 4, linear_beta_3571, total 16: mismatches left | 100 | 0.0230 | 0.0618 |
| M7 part 3, pore_4s, slow: pairs | 100 | 0.0115 | 0.0309 |
| M7 part 3, patch, slow: pairs | 100 | 0.0115 | 0.0309 |
| M7 part 3, patch_pore, slow: pairs | 100 | 0.0115 | 0.0309 |
| M7 part 3, patch_pin, slow: pairs | 100 | 0.0115 | 0.0309 |

## 4. Notes: lines below p 0.001 on the larger set only

| Line | p, 1,000 sets | p, 4,000 sets | Mean pull | Coverage |
| --- | --- | --- | --- | --- |
| B m2 K of one wave | 0.0011 | 2.6e-17 | +0.02 | 0.620 of 0.683 |
| B m6 odd time beta 4.0 | 0.012 | 2.9e-06 | +0.21 | 0.649 of 0.683 |
| A run mean, healing sweeps of 76 tiles | 0.07 | 3.5e-08 | -0.09 | 0.672 of 0.683 |
| A run mean, mismatches left 521 tiles fast cooling | 0.096 | 8.2e-07 | -0.08 | 0.683 of 0.683 |
| A wilson 199 tiles stuck | 0.91 | 0.0005 | -0.06 | 0.955 of 0.95 |
| B wilson 3,571 tiles fast cooling | 0.11 | 1e-06 | -0.24 | 0.933 of 0.95 |
| A m6 trap time 76 tiles beta 4.0 | 0.0033 | 1.3e-34 | -0.19 | 0.696 of 0.683 |
| B quantile M6 3571 tiles beta 4.0, q 0.9 | 0.0015 | 1.1e-09 | -0.29 | 0.928 of 0.95 |
| A quantile M6 521 tiles beta 3.5, q 0.5 | 0.0012 | 6.1e-10 | -0.10 | 0.948 of 0.95 |
| B quantile M6 521 tiles beta 3.5, q 0.9 | 0.14 | 6.9e-06 | -0.21 | 0.934 of 0.95 |
| A quantile M6 76 tiles beta 3.0, q 0.5 | 0.27 | 2.3e-13 | -0.12 | 0.949 of 0.95 |
| B quantile M6 76 tiles beta 3.0, q 0.9 | 0.067 | 3e-05 | -0.21 | 0.935 of 0.95 |
| A quantile M7 clean, q 0.5 | 0.0027 | 6.2e-20 | -0.14 | 0.948 of 0.95 |
| A tau_int, tau 4 | 0.0037 | 8.6e-06 | -0.07 | 0.750 of 0.683 |
