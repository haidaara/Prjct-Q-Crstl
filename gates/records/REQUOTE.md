# Requote of the error bars with the revised error tool

Made by `gates/requote.py` (protocol: gates/protocols/error-tool-revision.md, Sec. 6).

1052 means of M4 and M5; 127 for the gates thread (error changed by more than 10%, or a flag).

## Lines of M4's exit test whose verdict changes

None.

## Lines of M5's exit test: as published, with the revised tool, and with Student's factor

33 of 33 lines of parts 3 to 7 repeat the committed log to the digit with the old tool. Verdict changed: none.

| Line | Published | Revised tool | Revised tool, Student's factor | Detail with Student's factor |
| --- | --- | --- | --- | --- |
| energy per tile agrees with the exact one at all sixteen temperatures: rms z below 1.5, largest below 3.5 | pass | pass | pass | rms 0.90, largest 2.19 |
| specific heat agrees with the exact one: rms z below 1.5, largest below 3.5 | pass | pass | pass | rms 0.67, largest 1.32 |
| the two exact targets of the plan at beta = 1: 0.146506 and 0.11989, each within 3 standard errors | pass | pass | pass | e = 0.146526(0.000059), c = 0.11989(0.00017) |
| every energy of this part comes from chains with a plateau (at least six of eight) | pass | pass | pass | 16 of 16 points |
| entropy difference between infinite and zero temperature from the integral of the measured energy above the lowest level: within 3 standard errors of the same sum over the exact energies | pass | pass | pass | 0.20946(0.00004) against 0.20943 |
| the sum itself (Simpson's rule on the grid of Tang and Jaric, tail from the gap of 2) gives ln(13888/32)/29 = 0.2094 to 0.001 | pass | pass | pass | 0.20943 against 0.20942 |
| 76 tiles: within two combined errors of the figure (their bar 0.001, reading 0.0005, ours) | pass | pass | pass | 0.14642(0.00026) against 0.1462: +0.00022, allowed 0.00229; plateau in 8 of 8 chains, Q = 0.48, lowest energy seen 2 |
| 199 tiles: within two combined errors of the figure (their bar 0.001, reading 0.0005, ours) | pass | pass | pass | 0.15374(0.00019) against 0.1542: -0.00046, allowed 0.00227; plateau in 8 of 8 chains, Q = 0.72, lowest energy seen 10 |
| 304 tiles: within two combined errors of the figure (their bar 0.001, reading 0.0005, ours) | pass | pass | pass | 0.16039(0.00018) against 0.1600: +0.00039, allowed 0.00227; plateau in 8 of 8 chains, Q = 0.24, lowest energy seen 22 |
| 521 tiles: within two combined errors of the figure (their bar 0.001, reading 0.0005, ours) | pass | pass | pass | 0.15760(0.00013) against 0.1574: +0.00020, allowed 0.00225; plateau in 8 of 8 chains, Q = 0.21, lowest energy seen 46 |
| 684 tiles: within two combined errors of the figure (their bar 0.001, reading 0.0005, ours) | pass | pass | pass | 0.16279(0.00011) against 0.1630: -0.00021, allowed 0.00225; plateau in 8 of 8 chains, Q = 0.30, lowest energy seen 72 |
| 796 tiles: within two combined errors of the figure (their bar 0.001, reading 0.0005, ours) | pass | pass | pass | 0.15905(0.00011) against 0.1596: -0.00055, allowed 0.00225; plateau in 8 of 8 chains, Q = 0.14, lowest energy seen 84 |
| 1364 tiles: within two combined errors of the figure (their bar 0.001, reading 0.0005, ours) | pass | pass | pass | 0.15925(0.00005) against 0.1590: +0.00025, allowed 0.00224; plateau in 8 of 8 chains, Q = 0.70, lowest energy seen 152 |
| 3571 tiles: within two combined errors of the figure (their bar 0.001, reading 0.0005, ours) | pass | pass | pass | 0.15974(0.00003) against 0.1597: +0.00004, allowed 0.00224; plateau in 8 of 8 chains, Q = 0.83, lowest energy seen 474 |
| the two lines of equal strain are parallel within 3 standard errors (their p. 4540) | pass | pass | pass | difference +0.010(0.062) |
| the intercept is larger at larger strain (76 family above 199 family) | pass | pass | pass | +0.00407 |
| infinite size and zero strain (quadratic form, fixed beforehand): within 0.001 plus two of our standard errors of 0.1600 (Eqs. 6.11 and 6.12) | pass | pass | pass | 0.16016(0.00002); spread between the three estimates 0.00012 |
| energy per tile at infinite size agrees with Eq. 6.12 (beta < 1) and Eq. 6.11 (beta >= 1) to 0.0015 at each of the twelve temperatures from beta = 0 to 3 | pass | pass | pass | largest difference -0.00062 at beta 3.0 |
| specific heat of the largest cell agrees with every point of Fig. 19 within two combined errors (their bar, reading 0.003, ours) | pass | pass | pass | 0.25: +0.0009 of 0.0117; 0.5: +0.0017 of 0.0117; 0.75: +0.0001 of 0.0117; 1.0: +0.0012 of 0.0119; 1.25: +0.0004 of 0.0172; 1.5: -0.0004 of 0.0210; 1.75: +0.0023 of 0.0252; 2.0: -0.0071 of 0.0327; 2.25: -0.0113 of 0.0405; 2.5: -0.0103 of 0.0248; 3.0: +0.0085 of 0.0267; 3.5: -0.0124 of 0.0249; 4.0: -0.0115 of 0.0117 |
| entropy per tile at infinite temperature, the integral of the energy at infinite size: within two combined errors of 0.393(2) (Eq. 6.14) | pass | pass | pass | 0.3914(0.0000) |
| every energy used here comes from chains with a plateau | pass | pass | pass | 72 of 72 points |
| infinite temperature: slope within two combined errors of 1/(2 pi K), K = 0.740(32) (Table I) | pass | pass | pass | 0.2061(0.0005) against 0.2151(0.0093); K = 0.772 |
| slope times exp(2 beta) agrees with every point of Fig. 22 within two combined errors (their bar, reading 0.01, ours) | FAIL | FAIL | FAIL | 0.0: -0.014 of 0.036; 0.25: -0.017 of 0.036; 0.5: -0.008 of 0.036; 0.75: -0.016 of 0.036; 1.0: -0.019 of 0.036; 1.25: -0.043 of 0.045; 1.5: -0.042 of 0.054; 1.75: -0.092 of 0.073; 2.0: -0.120 of 0.102; 2.25: -0.250 of 0.142; 2.5: -0.215 of 0.181; 3.0: -0.712 of 0.600; 3.5: -1.154 of 0.801 |
| every width used here comes from chains with a plateau | pass | pass | pass | 14 of 14 temperatures |
| energy: chains started from the lowest energy (heating) and from a random tiling (cooling) agree at every point: rms z below 1.3, largest below 4 | pass | pass | pass | 72 points, rms 0.99, largest 2.62 (at (796, 1.0)) |
| width: chains started from the lowest energy (heating) and from a random tiling (cooling) agree at every point: rms z below 1.3, largest below 4 | pass | pass | pass | 72 points, rms 1.06, largest 3.01 (at (796, 1.0)) |
| e: plateau and closed window in at least six of the eight chains at every point | pass | pass | pass | 72 of 72 points |
| e: the eight chains agree within their own errors (Q below 0.01 at no more than 3 points of 72) | pass | pass | pass | 1 points; smallest Q 0.0094 |
| W2: plateau and closed window in at least six of the eight chains at every point | pass | pass | pass | 72 of 72 points |
| W2: the eight chains agree within their own errors (Q below 0.01 at no more than 3 points of 72) | pass | pass | pass | 2 points; smallest Q 0.0079 |
| longest wave: plateau and closed window in at least six of the eight chains at every point | FAIL | FAIL | FAIL | 70 of 72 points; not trusted: [(1364, 3.5), (3571, 3.5)] |
| longest wave: the eight chains agree within their own errors (Q below 0.01 at no more than 3 points of 72) | pass | pass | pass | 0 points; smallest Q 0.0293 |
| independent readings (n / 2 tau_int, summed over the chains) of the energy and of the longest wave: at least 5,000 at every point (2,000 where the run is the reduced one) | pass | pass | pass | smallest relative to the floor: 8950 at (521, 3.5) |

## M5: quality of the fits behind the published numbers

87 of 130 fits have p below 0.05; there the last column is the error times sqrt(chi2 / dof). Lines whose verdict changes with these errors: beta 3.0: six-cell slope within 0.03 plus two combined errors of the five-cell one; beta 3.5: six-cell slope within 0.03 plus two combined errors of the five-cell one (of 36).

| Fit | Parameters (formal errors) | chi2 | dof | p | Factor | Errors times the factor |
| --- | --- | --- | --- | --- | --- | --- |
| energy at beta 1, common slope of the 76 and 199 families | 0.164873 (9.4e-05), 0.160807 (9.1e-05), -1.39991 (0.021) | 0.9 | 2 | 0.64 | 1.00 | as they are |
| energy at beta 1, 76-tile family in 1/N | 0.164868 (9.7e-05), -1.39815 (0.023) | 0.9 | 1 | 0.35 | 1.00 | as they are |
| energy at beta 1 to zero strain, quadratic | 0.160158 (2.3e-05), 1.42516 (0.11) | 5.7 | 3 | 0.13 | 1.00 | as they are |
| energy at beta 1 to zero strain, linear | 0.160037 (2.7e-05), 0.0643005 (0.0054) | 25.1 | 3 | 1.5e-05 | 2.89 | 7.7e-05, 0.016 |
| energy at beta 1 in 1/N, three largest cells | 0.160103 (3.6e-05), -1.25569 (0.061) | 3.0 | 1 | 0.086 | 1.00 | as they are |
| energy at beta 0.0 in 1/N, from 199 tiles on (exit test) | 0.383934 (4e-05), -0.995076 (0.041) | 1.2 | 2 | 0.55 | 1.00 | as they are |
| energy at beta 0.0 in 1/N, with 76 tiles | 0.383925 (3.6e-05), -0.977825 (0.026) | 1.5 | 3 | 0.68 | 1.00 | as they are |
| energy at beta 0.25 in 1/N, from 199 tiles on (exit test) | 0.317481 (4.3e-05), -1.16005 (0.038) | 0.3 | 2 | 0.85 | 1.00 | as they are |
| energy at beta 0.25 in 1/N, with 76 tiles | 0.317474 (3.8e-05), -1.14965 (0.025) | 0.5 | 3 | 0.93 | 1.00 | as they are |
| energy at beta 0.5 in 1/N, from 199 tiles on (exit test) | 0.257437 (3.2e-05), -1.22598 (0.034) | 1.1 | 2 | 0.59 | 1.00 | as they are |
| energy at beta 0.5 in 1/N, with 76 tiles | 0.257424 (2.9e-05), -1.19929 (0.023) | 2.2 | 3 | 0.54 | 1.00 | as they are |
| energy at beta 0.75 in 1/N, from 199 tiles on (exit test) | 0.204742 (3.1e-05), -1.26128 (0.035) | 0.9 | 2 | 0.65 | 1.00 | as they are |
| energy at beta 0.75 in 1/N, with 76 tiles | 0.204708 (2.8e-05), -1.19392 (0.023) | 7.5 | 3 | 0.058 | 1.00 | as they are |
| energy at beta 1.0 in 1/N, from 199 tiles on (exit test) | 0.160106 (2.9e-05), -1.26338 (0.034) | 3.0 | 2 | 0.23 | 1.00 | as they are |
| energy at beta 1.0 in 1/N, with 76 tiles | 0.160022 (2.5e-05), -1.09257 (0.018) | 36.9 | 3 | 4.8e-08 | 3.51 | 8.8e-05, 0.062 |
| energy at beta 1.25 in 1/N, from 199 tiles on (exit test) | 0.123079 (2.7e-05), -1.2887 (0.032) | 1.8 | 2 | 0.4 | 1.00 | as they are |
| energy at beta 1.25 in 1/N, with 76 tiles | 0.122915 (2.4e-05), -0.956197 (0.016) | 145.8 | 3 | 2.1e-31 | 6.97 | 0.00017, 0.11 |
| energy at beta 1.5 in 1/N, from 199 tiles on (exit test) | 0.0928636 (2.6e-05), -1.25381 (0.034) | 9.2 | 2 | 0.01 | 2.14 | 5.6e-05, 0.073 |
| energy at beta 1.5 in 1/N, with 76 tiles | 0.0926529 (2.3e-05), -0.779015 (0.018) | 279.0 | 3 | 3.5e-60 | 9.64 | 0.00022, 0.17 |
| energy at beta 1.75 in 1/N, from 199 tiles on (exit test) | 0.0686705 (2.4e-05), -1.11834 (0.027) | 62.7 | 2 | 2.4e-14 | 5.60 | 0.00013, 0.15 |
| energy at beta 1.75 in 1/N, with 76 tiles | 0.0683464 (2.1e-05), -0.432001 (0.013) | 893.4 | 3 | 2.4e-193 | 17.26 | 0.00036, 0.23 |
| energy at beta 2.0 in 1/N, from 199 tiles on (exit test) | 0.0496966 (2.2e-05), -0.849696 (0.022) | 126.0 | 2 | 4.4e-28 | 7.94 | 0.00018, 0.17 |
| energy at beta 2.0 in 1/N, with 76 tiles | 0.0492869 (2e-05), -0.0280543 (0.0099) | 1959.7 | 3 | 0 | 25.56 | 0.00051, 0.25 |
| energy at beta 2.25 in 1/N, from 199 tiles on (exit test) | 0.0352278 (2e-05), -0.557896 (0.018) | 481.0 | 2 | 3.6e-105 | 15.51 | 0.00031, 0.29 |
| energy at beta 2.25 in 1/N, with 76 tiles | 0.0347156 (1.8e-05), 0.371111 (0.0081) | 3647.6 | 3 | 0 | 34.87 | 0.00063, 0.28 |
| energy at beta 2.5 in 1/N, from 199 tiles on (exit test) | 0.0243312 (1.8e-05), 0.00957299 (0.011) | 1116.6 | 2 | 3.4e-243 | 23.63 | 0.00041, 0.25 |
| energy at beta 2.5 in 1/N, with 76 tiles | 0.0239256 (1.6e-05), 0.52316 (0.0073) | 5459.8 | 3 | 0 | 42.66 | 0.0007, 0.31 |
| energy at beta 3.0 in 1/N, from 199 tiles on (exit test) | 0.0108715 (1.3e-05), 0.855473 (0.011) | 1539.9 | 2 | 0 | 27.75 | 0.00035, 0.29 |
| energy at beta 3.0 in 1/N, with 76 tiles | 0.0105898 (1.1e-05), 1.31324 (0.0056) | 4154.8 | 3 | 0 | 37.21 | 0.00042, 0.21 |
| energy at beta 3.5 in 1/N, from 199 tiles on (exit test) | 0.00437976 (1.5e-05), 1.51089 (0.009) | 473.1 | 2 | 1.8e-103 | 15.38 | 0.00023, 0.14 |
| energy at beta 3.5 in 1/N, with 76 tiles | 0.00417615 (1.3e-05), 1.74774 (0.0037) | 1315.9 | 3 | 5.1e-285 | 20.94 | 0.00027, 0.078 |
| energy at beta 4.0 in 1/N, from 199 tiles on (exit test) | 0.00152747 (1.2e-05), 1.84834 (0.0049) | 32.9 | 1 | 9.7e-09 | 5.74 | 6.7e-05, 0.028 |
| energy at beta 4.0 in 1/N, with 76 tiles | 0.00142775 (9.7e-06), 1.9151 (0.0025) | 280.1 | 2 | 1.5e-61 | 11.83 | 0.00012, 0.029 |
| width at beta 0.0 against ln N, ideal width subtracted (exit test) | -0.477398 (0.0028), 0.206189 (0.00046) | 49.1 | 3 | 1.2e-10 | 4.05 | 0.011, 0.0019 |
| width at beta 0.0 against ln N, nothing subtracted | 0.33458 (0.0028), 0.209395 (0.00046) | 5.0 | 3 | 0.18 | 1.00 | as they are |
| width at beta 0.0 against ln N, three largest of 5 cells, ideal width subtracted | -0.499461 (0.008), 0.20936 (0.0011) | 1.6 | 1 | 0.2 | 1.00 | as they are |
| width at beta 0.25 against ln N, ideal width subtracted (exit test) | -0.384573 (0.0021), 0.15875 (0.00035) | 47.1 | 3 | 3.4e-10 | 3.96 | 0.0083, 0.0014 |
| width at beta 0.25 against ln N, nothing subtracted | 0.426353 (0.0021), 0.162097 (0.00035) | 2.3 | 3 | 0.51 | 1.00 | as they are |
| width at beta 0.25 against ln N, three largest of 5 cells, ideal width subtracted | -0.3922 (0.0068), 0.159922 (0.00095) | 0.0 | 1 | 0.84 | 1.00 | as they are |
| width at beta 0.5 against ln N, ideal width subtracted (exit test) | -0.297409 (0.0018), 0.11847 (0.00029) | 28.7 | 3 | 2.5e-06 | 3.10 | 0.0056, 0.00088 |
| width at beta 0.5 against ln N, nothing subtracted | 0.517451 (0.0018), 0.12122 (0.00029) | 5.8 | 3 | 0.12 | 1.00 | as they are |
| width at beta 0.5 against ln N, three largest of 5 cells, ideal width subtracted | -0.302555 (0.0041), 0.119223 (0.00057) | 0.1 | 1 | 0.75 | 1.00 | as they are |
| width at beta 0.75 against ln N, ideal width subtracted (exit test) | -0.222811 (0.0016), 0.085927 (0.00025) | 44.8 | 3 | 1e-09 | 3.86 | 0.006, 0.00097 |
| width at beta 0.75 against ln N, nothing subtracted | 0.592559 (0.0016), 0.0886693 (0.00025) | 8.0 | 3 | 0.045 | 1.64 | 0.0025, 0.00041 |
| width at beta 0.75 against ln N, three largest of 5 cells, ideal width subtracted | -0.227756 (0.0039), 0.0866784 (0.00055) | 0.0 | 1 | 0.84 | 1.00 | as they are |
| width at beta 1.0 against ln N, ideal width subtracted (exit test) | -0.16511 (0.001), 0.0616472 (0.00015) | 96.4 | 3 | 9.4e-21 | 5.67 | 0.0057, 0.00086 |
| width at beta 1.0 against ln N, nothing subtracted | 0.649932 (0.001), 0.0643251 (0.00015) | 15.4 | 3 | 0.0015 | 2.26 | 0.0023, 0.00034 |
| width at beta 1.0 against ln N, three largest of 5 cells, ideal width subtracted | -0.17132 (0.0023), 0.0625121 (0.00032) | 1.7 | 1 | 0.19 | 1.00 | as they are |
| width at beta 1.25 against ln N, ideal width subtracted (exit test) | -0.114625 (0.00068), 0.0427027 (0.00011) | 186.3 | 3 | 3.9e-40 | 7.88 | 0.0054, 0.00083 |
| width at beta 1.25 against ln N, nothing subtracted | 0.696765 (0.00068), 0.0458565 (0.00011) | 24.5 | 3 | 1.9e-05 | 2.86 | 0.002, 0.0003 |
| width at beta 1.25 against ln N, three largest of 5 cells, ideal width subtracted | -0.121713 (0.0019), 0.043685 (0.00026) | 0.0 | 1 | 0.96 | 1.00 | as they are |
| width at beta 1.5 against ln N, ideal width subtracted (exit test) | -0.0854201 (0.00064), 0.0300756 (9.4e-05) | 344.4 | 3 | 2.5e-74 | 10.71 | 0.0069, 0.001 |
| width at beta 1.5 against ln N, nothing subtracted | 0.731958 (0.00064), 0.0324134 (9.4e-05) | 8.6 | 3 | 0.035 | 1.69 | 0.0011, 0.00016 |
| width at beta 1.5 against ln N, three largest of 5 cells, ideal width subtracted | -0.0912646 (0.0018), 0.0308816 (0.00024) | 0.0 | 1 | 0.88 | 1.00 | as they are |
| width at beta 1.75 against ln N, ideal width subtracted (exit test) | -0.0513115 (0.00042), 0.0193723 (6.2e-05) | 568.3 | 3 | 7.6e-123 | 13.76 | 0.0057, 0.00086 |
| width at beta 1.75 against ln N, nothing subtracted | 0.760386 (0.00042), 0.0224401 (6.2e-05) | 3.5 | 3 | 0.32 | 1.00 | as they are |
| width at beta 1.75 against ln N, three largest of 5 cells, ideal width subtracted | -0.0651899 (0.0011), 0.0212151 (0.00015) | 1.2 | 1 | 0.27 | 1.00 | as they are |
| width at beta 2.0 against ln N, ideal width subtracted (exit test) | -0.0331107 (0.00029), 0.0126051 (4.5e-05) | 1604.2 | 3 | 0 | 23.12 | 0.0068, 0.001 |
| width at beta 2.0 against ln N, nothing subtracted | 0.781024 (0.00029), 0.0153821 (4.5e-05) | 9.9 | 3 | 0.019 | 1.82 | 0.00054, 8.2e-05 |
| width at beta 2.0 against ln N, three largest of 5 cells, ideal width subtracted | -0.0452249 (0.00095), 0.0142422 (0.00013) | 0.0 | 1 | 0.94 | 1.00 | as they are |
| width at beta 2.25 against ln N, ideal width subtracted (exit test) | -0.0181062 (0.00024), 0.00768841 (3.6e-05) | 2399.7 | 3 | 0 | 28.28 | 0.0068, 0.001 |
| width at beta 2.25 against ln N, nothing subtracted | 0.796379 (0.00024), 0.0104179 (3.6e-05) | 5.9 | 3 | 0.11 | 1.00 | as they are |
| width at beta 2.25 against ln N, three largest of 5 cells, ideal width subtracted | -0.0306792 (0.00058), 0.0093849 (7.8e-05) | 3.4 | 1 | 0.066 | 1.00 | as they are |
| width at beta 2.5 against ln N, ideal width subtracted (exit test) | -0.0140528 (0.00019), 0.00521336 (2.8e-05) | 2850.6 | 3 | 0 | 30.83 | 0.0058, 0.00086 |
| width at beta 2.5 against ln N, nothing subtracted | 0.80805 (0.00019), 0.00693278 (2.8e-05) | 80.6 | 3 | 2.3e-17 | 5.18 | 0.00097, 0.00015 |
| width at beta 2.5 against ln N, three largest of 5 cells, ideal width subtracted | -0.018 (0.00035), 0.00576948 (4.8e-05) | 27.0 | 1 | 2e-07 | 5.20 | 0.0018, 0.00025 |
| width at beta 3.0 against ln N, ideal width subtracted (exit test) | 0.00146708 (0.00012), 0.00111536 (1.7e-05) | 5493.3 | 3 | 0 | 42.79 | 0.0051, 0.00071 |
| width at beta 3.0 against ln N, nothing subtracted | 0.821211 (0.00012), 0.00310701 (1.7e-05) | 551.3 | 3 | 3.7e-119 | 13.56 | 0.0016, 0.00022 |
| width at beta 3.0 against ln N, three largest of 5 cells, ideal width subtracted | -0.00444785 (0.00026), 0.00189001 (3.4e-05) | 104.7 | 1 | 1.4e-24 | 10.23 | 0.0027, 0.00035 |
| width at beta 3.5 against ln N, ideal width subtracted (exit test) | 0.00552714 (9.5e-05), -0.000223964 (1.3e-05) | 7220.2 | 3 | 0 | 49.06 | 0.0046, 0.00065 |
| width at beta 3.5 against ln N, nothing subtracted | 0.827029 (9.5e-05), 0.0015503 (1.3e-05) | 1369.7 | 3 | 1.1e-296 | 21.37 | 0.002, 0.00028 |
| width at beta 3.5 against ln N, three largest of 5 cells, ideal width subtracted | 0.00273107 (0.00019), 0.000152687 (2.5e-05) | 117.4 | 1 | 2.4e-27 | 10.83 | 0.0021, 0.00027 |
| width at beta 4.0 against ln N, ideal width subtracted (exit test) | 0.00800204 (8.3e-05), -0.000904 (1.3e-05) | 14116.8 | 2 | 0 | 84.01 | 0.007, 0.0011 |
| width at beta 4.0 against ln N, nothing subtracted | 0.82788 (8.3e-05), 0.00121317 (1.3e-05) | 2092.1 | 2 | 0 | 32.34 | 0.0027, 0.00041 |
| width at beta 4.0 against ln N, three largest of 4 cells, ideal width subtracted | 0.00151565 (0.0001), 4.24323e-05 (1.5e-05) | 1381.0 | 1 | 2.8e-302 | 37.16 | 0.0038, 0.00057 |
| width at beta 0.0 against ln N, ideal width subtracted (zero_temperature.py) | -0.477398 (0.0028), 0.206189 (0.00046) | 49.1 | 3 | 1.2e-10 | 4.05 | 0.011, 0.0019 |
| width at beta 0.0 against ln N, W0 subtracted (zero_temperature.py) | -0.492125 (0.0028), 0.208192 (0.00046) | 13.7 | 3 | 0.0033 | 2.14 | 0.006, 0.00099 |
| width at beta 0.25 against ln N, ideal width subtracted (zero_temperature.py) | -0.384573 (0.0021), 0.15875 (0.00035) | 47.1 | 3 | 3.4e-10 | 3.96 | 0.0083, 0.0014 |
| width at beta 0.25 against ln N, W0 subtracted (zero_temperature.py) | -0.400017 (0.0021), 0.160853 (0.00035) | 6.1 | 3 | 0.11 | 1.00 | as they are |
| width at beta 0.5 against ln N, ideal width subtracted (zero_temperature.py) | -0.297409 (0.0018), 0.11847 (0.00029) | 28.7 | 3 | 2.5e-06 | 3.10 | 0.0056, 0.00088 |
| width at beta 0.5 against ln N, W0 subtracted (zero_temperature.py) | -0.310347 (0.0018), 0.120187 (0.00029) | 0.1 | 3 | 0.99 | 1.00 | as they are |
| width at beta 0.75 against ln N, ideal width subtracted (zero_temperature.py) | -0.222811 (0.0016), 0.085927 (0.00025) | 44.8 | 3 | 1e-09 | 3.86 | 0.006, 0.00097 |
| width at beta 0.75 against ln N, W0 subtracted (zero_temperature.py) | -0.235153 (0.0016), 0.0876002 (0.00025) | 0.4 | 3 | 0.93 | 1.00 | as they are |
| width at beta 1.0 against ln N, ideal width subtracted (zero_temperature.py) | -0.16511 (0.001), 0.0616472 (0.00015) | 96.4 | 3 | 9.4e-21 | 5.67 | 0.0057, 0.00086 |
| width at beta 1.0 against ln N, W0 subtracted (zero_temperature.py) | -0.178011 (0.001), 0.0633323 (0.00015) | 5.8 | 3 | 0.12 | 1.00 | as they are |
| width at beta 1.25 against ln N, ideal width subtracted (zero_temperature.py) | -0.114625 (0.00068), 0.0427027 (0.00011) | 186.3 | 3 | 3.9e-40 | 7.88 | 0.0054, 0.00083 |
| width at beta 1.25 against ln N, W0 subtracted (zero_temperature.py) | -0.129981 (0.00068), 0.0447092 (0.00011) | 10.9 | 3 | 0.012 | 1.91 | 0.0013, 0.0002 |
| width at beta 1.5 against ln N, ideal width subtracted (zero_temperature.py) | -0.0854201 (0.00064), 0.0300756 (9.4e-05) | 344.4 | 3 | 2.5e-74 | 10.71 | 0.0069, 0.001 |
| width at beta 1.5 against ln N, W0 subtracted (zero_temperature.py) | -0.0965764 (0.00064), 0.0315176 (9.5e-05) | 24.5 | 3 | 2e-05 | 2.86 | 0.0018, 0.00027 |
| width at beta 1.75 against ln N, ideal width subtracted (zero_temperature.py) | -0.0513115 (0.00042), 0.0193723 (6.2e-05) | 568.3 | 3 | 7.6e-123 | 13.76 | 0.0057, 0.00086 |
| width at beta 1.75 against ln N, W0 subtracted (zero_temperature.py) | -0.0665681 (0.00042), 0.0213377 (6.2e-05) | 55.5 | 3 | 5.5e-12 | 4.30 | 0.0018, 0.00027 |
| width at beta 2.0 against ln N, ideal width subtracted (zero_temperature.py) | -0.0331107 (0.00029), 0.0126051 (4.5e-05) | 1604.2 | 3 | 0 | 23.12 | 0.0068, 0.001 |
| width at beta 2.0 against ln N, W0 subtracted (zero_temperature.py) | -0.0465169 (0.0003), 0.0143515 (4.5e-05) | 125.8 | 3 | 4.3e-27 | 6.48 | 0.0019, 0.00029 |
| width at beta 2.25 against ln N, ideal width subtracted (zero_temperature.py) | -0.0181062 (0.00024), 0.00768841 (3.6e-05) | 2399.7 | 3 | 0 | 28.28 | 0.0068, 0.001 |
| width at beta 2.25 against ln N, W0 subtracted (zero_temperature.py) | -0.0314438 (0.00024), 0.00941917 (3.6e-05) | 254.1 | 3 | 8.6e-55 | 9.20 | 0.0022, 0.00033 |
| width at beta 2.5 against ln N, ideal width subtracted (zero_temperature.py) | -0.0140528 (0.00019), 0.00521336 (2.8e-05) | 2850.6 | 3 | 0 | 30.83 | 0.0058, 0.00086 |
| width at beta 2.5 against ln N, W0 subtracted (zero_temperature.py) | -0.0222019 (0.00019), 0.00625356 (2.8e-05) | 179.3 | 3 | 1.3e-38 | 7.73 | 0.0015, 0.00022 |
| width at beta 3.0 against ln N, ideal width subtracted (zero_temperature.py) | 0.00146708 (0.00012), 0.00111536 (1.7e-05) | 5493.3 | 3 | 0 | 42.79 | 0.0051, 0.00071 |
| width at beta 3.0 against ln N, W0 subtracted (zero_temperature.py) | -0.00833204 (0.00012), 0.0023558 (1.7e-05) | 122.3 | 3 | 2.5e-26 | 6.38 | 0.00078, 0.00011 |
| width at beta 3.5 against ln N, ideal width subtracted (zero_temperature.py) | 0.00552714 (9.5e-05), -0.000223964 (1.3e-05) | 7220.2 | 3 | 0 | 49.06 | 0.0046, 0.00065 |
| width at beta 3.5 against ln N, W0 subtracted (zero_temperature.py) | -0.00306635 (9.8e-05), 0.000864931 (1.4e-05) | 17.7 | 3 | 0.00052 | 2.43 | 0.00024, 3.3e-05 |
| width at beta 4.0 against ln N, ideal width subtracted (zero_temperature.py) | 0.00800204 (8.3e-05), -0.000904 (1.3e-05) | 14116.8 | 2 | 0 | 84.01 | 0.007, 0.0011 |
| width at beta 4.0 against ln N, W0 subtracted (zero_temperature.py) | -0.000923685 (9e-05), 0.000284623 (1.4e-05) | 8.8 | 2 | 0.012 | 2.10 | 0.00019, 2.9e-05 |
| width at beta 0 against ln N, W0 subtracted, for K (zero_temperature.py) | -0.492125 (0.0028), 0.208192 (0.00046) | 13.7 | 3 | 0.0033 | 2.14 | 0.006, 0.00099 |
| width at beta 2.5 against ln N, five cells, W0 subtracted (addendum.py) | -0.0222051 (0.00019), 0.00625448 (2.8e-05) | 178.3 | 3 | 2.1e-38 | 7.71 | 0.0015, 0.00022 |
| width at beta 2.5 against ln N, six cells, W0 subtracted (addendum.py) | -0.022627 (0.00016), 0.00632496 (2.3e-05) | 198.5 | 4 | 7.8e-42 | 7.05 | 0.0012, 0.00016 |
| width at beta 2.5 against ln N, 1,364 to 9,349 tiles, W0 subtracted (addendum.py) | -0.0255665 (0.00059), 0.0066965 (7.2e-05) | 3.2 | 1 | 0.073 | 1.00 | as they are |
| energy at beta 2.5 in 1/N, from 199 tiles on (addendum.py) | 0.0243312 (1.8e-05), 0.00957299 (0.011) | 1116.6 | 2 | 3.4e-243 | 23.63 | 0.00041, 0.25 |
| width at beta 3.0 against ln N, five cells, W0 subtracted (addendum.py) | -0.00833747 (0.00012), 0.00235721 (1.7e-05) | 119.3 | 3 | 1.1e-25 | 6.31 | 0.00077, 0.00011 |
| width at beta 3.0 against ln N, six cells, W0 subtracted (addendum.py) | -0.00931387 (9.7e-05), 0.00250785 (1.2e-05) | 286.9 | 4 | 7.2e-61 | 8.47 | 0.00082, 0.0001 |
| width at beta 3.0 against ln N, 1,364 to 9,349 tiles, W0 subtracted (addendum.py) | -0.0117907 (0.00019), 0.00280084 (2.3e-05) | 1.7 | 1 | 0.19 | 1.00 | as they are |
| energy at beta 3.0 in 1/N, from 199 tiles on (addendum.py) | 0.0108715 (1.3e-05), 0.855473 (0.011) | 1539.9 | 2 | 0 | 27.75 | 0.00035, 0.29 |
| width at beta 3.5 against ln N, five cells, W0 subtracted (addendum.py) | -0.00306938 (9.8e-05), 0.000865854 (1.4e-05) | 17.0 | 3 | 0.00071 | 2.38 | 0.00023, 3.2e-05 |
| width at beta 3.5 against ln N, six cells, W0 subtracted (addendum.py) | -0.00361012 (6.9e-05), 0.000949796 (8.2e-06) | 77.8 | 4 | 5.1e-16 | 4.41 | 0.0003, 3.6e-05 |
| width at beta 3.5 against ln N, 1,364 to 9,349 tiles, W0 subtracted (addendum.py) | -0.00447174 (0.00013), 0.00104825 (1.5e-05) | 4.0 | 1 | 0.044 | 2.01 | 0.00027, 3.1e-05 |
| energy at beta 3.5 in 1/N, from 199 tiles on (addendum.py) | 0.00437976 (1.5e-05), 1.51089 (0.009) | 473.1 | 2 | 1.8e-103 | 15.38 | 0.00023, 0.14 |
| energy at beta 0.0 in 1/N and 1/N^2, 5 cells from 76 tiles on (added) | 0.383933 (4.6e-05), -0.995412 (0.064), 1.76135 (5.8) | 1.4 | 2 | 0.49 | 1.00 | as they are |
| energy at beta 0.25 in 1/N and 1/N^2, 5 cells from 76 tiles on (added) | 0.317487 (4.8e-05), -1.17243 (0.056), 2.31784 (5.2) | 0.3 | 2 | 0.88 | 1.00 | as they are |
| energy at beta 0.5 in 1/N and 1/N^2, 5 cells from 76 tiles on (added) | 0.257449 (3.5e-05), -1.25603 (0.051), 6.01976 (4.8) | 0.6 | 2 | 0.75 | 1.00 | as they are |
| energy at beta 0.75 in 1/N and 1/N^2, 5 cells from 76 tiles on (added) | 0.204764 (3.4e-05), -1.31945 (0.052), 13.2459 (4.9) | 0.1 | 2 | 0.95 | 1.00 | as they are |
| energy at beta 1.0 in 1/N and 1/N^2, 5 cells from 76 tiles on (added) | 0.160138 (3.3e-05), -1.35586 (0.05), 23.5269 (4.2) | 5.5 | 2 | 0.065 | 1.00 | as they are |
| energy at beta 1.25 in 1/N and 1/N^2, 5 cells from 76 tiles on (added) | 0.123148 (3.1e-05), -1.48356 (0.047), 47.0749 (3.9) | 1.3 | 2 | 0.53 | 1.00 | as they are |
| energy at beta 1.5 in 1/N and 1/N^2, 5 cells from 76 tiles on (added) | 0.0929772 (3e-05), -1.58535 (0.052), 72.5601 (4.3) | 0.5 | 2 | 0.79 | 1.00 | as they are |
| energy at beta 1.75 in 1/N and 1/N^2, 5 cells from 76 tiles on (added) | 0.0688252 (2.6e-05), -1.56826 (0.04), 99.2879 (3.3) | 5.1 | 2 | 0.078 | 1.00 | as they are |
| energy at beta 2.0 in 1/N and 1/N^2, 5 cells from 76 tiles on (added) | 0.049907 (2.4e-05), -1.45568 (0.034), 120.812 (2.7) | 18.7 | 2 | 8.6e-05 | 3.06 | 7.5e-05, 0.1, 8.4 |
| energy at beta 2.25 in 1/N and 1/N^2, 5 cells from 76 tiles on (added) | 0.0354715 (2.2e-05), -1.2163 (0.028), 132.818 (2.2) | 140.8 | 2 | 2.7e-31 | 8.39 | 0.00019, 0.23, 19 |
| energy at beta 2.5 in 1/N and 1/N^2, 5 cells from 76 tiles on (added) | 0.0245833 (1.9e-05), -0.590891 (0.017), 113.845 (1.6) | 442.4 | 2 | 8.7e-97 | 14.87 | 0.00028, 0.26, 24 |
| energy at beta 3.0 in 1/N and 1/N^2, 5 cells from 76 tiles on (added) | 0.011051 (1.4e-05), 0.4304 (0.016), 78.2031 (1.4) | 899.9 | 2 | 3.9e-196 | 21.21 | 0.00029, 0.35, 29 |
| energy at beta 3.5 in 1/N and 1/N^2, 5 cells from 76 tiles on (added) | 0.00448138 (1.6e-05), 1.31309 (0.014), 34.8269 (1.1) | 305.5 | 2 | 4.7e-67 | 12.36 | 0.0002, 0.18, 14 |
| energy at beta 4.0 in 1/N and 1/N^2, 4 cells from 76 tiles on (added) | 0.00157422 (1.3e-05), 1.78758 (0.0082), 10.3161 (0.63) | 15.4 | 1 | 8.7e-05 | 3.92 | 5.2e-05, 0.032, 2.5 |

| Script | Line | Formal errors | Widened errors | Detail with widened errors |
| --- | --- | --- | --- | --- |
| exit_test | 76 tiles: within two combined errors of the figure (their bar 0.001, reading 0.0005, ours) | pass | pass | 0.14642(0.00026) against 0.1462: +0.00022, allowed 0.00229; plateau in 8 of 8 chains, Q = 0.48, lowest energy seen 2 |
| exit_test | 199 tiles: within two combined errors of the figure (their bar 0.001, reading 0.0005, ours) | pass | pass | 0.15374(0.00019) against 0.1542: -0.00046, allowed 0.00227; plateau in 8 of 8 chains, Q = 0.72, lowest energy seen 10 |
| exit_test | 304 tiles: within two combined errors of the figure (their bar 0.001, reading 0.0005, ours) | pass | pass | 0.16039(0.00015) against 0.1600: +0.00039, allowed 0.00226; plateau in 8 of 8 chains, Q = 0.24, lowest energy seen 22 |
| exit_test | 521 tiles: within two combined errors of the figure (their bar 0.001, reading 0.0005, ours) | pass | pass | 0.15760(0.00011) against 0.1574: +0.00020, allowed 0.00225; plateau in 8 of 8 chains, Q = 0.21, lowest energy seen 46 |
| exit_test | 684 tiles: within two combined errors of the figure (their bar 0.001, reading 0.0005, ours) | pass | pass | 0.16279(0.00009) against 0.1630: -0.00021, allowed 0.00224; plateau in 8 of 8 chains, Q = 0.30, lowest energy seen 72 |
| exit_test | 796 tiles: within two combined errors of the figure (their bar 0.001, reading 0.0005, ours) | pass | pass | 0.15905(0.00009) against 0.1596: -0.00055, allowed 0.00224; plateau in 8 of 8 chains, Q = 0.14, lowest energy seen 84 |
| exit_test | 1364 tiles: within two combined errors of the figure (their bar 0.001, reading 0.0005, ours) | pass | pass | 0.15925(0.00005) against 0.1590: +0.00025, allowed 0.00224; plateau in 8 of 8 chains, Q = 0.70, lowest energy seen 152 |
| exit_test | 3571 tiles: within two combined errors of the figure (their bar 0.001, reading 0.0005, ours) | pass | pass | 0.15974(0.00003) against 0.1597: +0.00004, allowed 0.00224; plateau in 8 of 8 chains, Q = 0.83, lowest energy seen 474 |
| exit_test | the two lines of equal strain are parallel within 3 standard errors (their p. 4540) | pass | pass | difference +0.012(0.060) |
| exit_test | the intercept is larger at larger strain (76 family above 199 family) | pass | pass | +0.00407 |
| exit_test | infinite size and zero strain (quadratic form, fixed beforehand): within 0.001 plus two of our standard errors of 0.1600 (Eqs. 6.11 and 6.12) | pass | pass | 0.16016(0.00002); spread between the three estimates 0.00012 |
| exit_test | energy per tile at infinite size agrees with Eq. 6.12 (beta < 1) and Eq. 6.11 (beta >= 1) to 0.0015 at each of the twelve temperatures from beta = 0 to 3 | pass | pass | largest difference -0.00062 at beta 3.0 |
| exit_test | specific heat of the largest cell agrees with every point of Fig. 19 within two combined errors (their bar, reading 0.003, ours) | pass | pass | 0.25: +0.0009 of 0.0117; 0.5: +0.0017 of 0.0117; 0.75: +0.0001 of 0.0117; 1.0: +0.0012 of 0.0118; 1.25: +0.0004 of 0.0172; 1.5: -0.0004 of 0.0210; 1.75: +0.0023 of 0.0250; 2.0: -0.0071 of 0.0327; 2.25: -0.0113 of 0.0405; 2.5: -0.0103 of 0.0248; 3.0: +0.0085 of 0.0267; 3.5: -0.0124 of 0.0248; 4.0: -0.0115 of 0.0117 |
| exit_test | entropy per tile at infinite temperature, the integral of the energy at infinite size: within two combined errors of 0.393(2) (Eq. 6.14) | pass | pass | 0.3914(0.0003) |
| exit_test | every energy used here comes from chains with a plateau | pass | pass | 72 of 72 points |
| exit_test | infinite temperature: slope within two combined errors of 1/(2 pi K), K = 0.740(32) (Table I) | pass | pass | 0.2062(0.0019) against 0.2151(0.0093); K = 0.772 |
| exit_test | slope times exp(2 beta) agrees with every point of Fig. 22 within two combined errors (their bar, reading 0.01, ours) | FAIL | FAIL | 0.0: -0.014 of 0.036; 0.25: -0.017 of 0.036; 0.5: -0.008 of 0.036; 0.75: -0.015 of 0.037; 1.0: -0.020 of 0.038; 1.25: -0.042 of 0.049; 1.5: -0.043 of 0.067; 1.75: -0.095 of 0.092; 2.0: -0.114 of 0.153; 2.25: -0.238 of 0.230; 2.5: -0.228 of 0.314; 3.0: -0.650 of 0.828; 3.5: -1.346 of 1.628 |
| exit_test | every width used here comes from chains with a plateau | pass | pass | 14 of 14 temperatures |
| zero_temperature | every cold chain stayed in the lowest level | pass | pass |  |
| zero_temperature | added 23 December 2026 by the acceptance gates: with the zero-temperature average subtracted, every point of Fig. 22 agrees within two combined errors | pass | pass | 13 of 13 |
| addendum | the cold chains stay at energy 2 | pass | pass |  |
| addendum | beta 2.5: plateau and closed window in at least six of eight chains (energy, width, longest wave) | pass | pass | 8, 8, 8 of 8 |
| addendum | beta 2.5: chains from the lowest energy and from a random tiling agree (z below 4) | pass | pass | energy -0.31, width -2.12 |
| addendum | beta 2.5: every chain is at least 2,000 integrated times of its own longest wave | FAIL | FAIL | shortest 1300; integrated times 150 to 215 sweeps |
| addendum | beta 2.5: six-cell slope within 0.03 plus two combined errors of the five-cell one | pass | pass | +0.010 |
| addendum | beta 2.5: local slope 3,571 to 9,349 within two combined errors of Fig. 22 | pass | pass | -0.036 of 0.185 |
| addendum | beta 3.0: plateau and closed window in at least six of eight chains (energy, width, longest wave) | pass | pass | 8, 8, 7 of 8 |
| addendum | beta 3.0: chains from the lowest energy and from a random tiling agree (z below 4) | pass | pass | energy -0.33, width -0.92 |
| addendum | beta 3.0: every chain is at least 2,000 integrated times of its own longest wave | pass | pass | shortest 2192; integrated times 164 to 237 sweeps |
| addendum | beta 3.0: six-cell slope within 0.03 plus two combined errors of the five-cell one | FAIL | pass | +0.061 |
| addendum | beta 3.0: local slope 3,571 to 9,349 within two combined errors of Fig. 22 | pass | pass | +0.049 of 0.601 |
| addendum | beta 3.5: plateau and closed window in at least six of eight chains (energy, width, longest wave) | pass | pass | 8, 7, 7 of 8 |
| addendum | beta 3.5: chains from the lowest energy and from a random tiling agree (z below 4) | pass | pass | energy +1.14, width +0.02 |
| addendum | beta 3.5: every chain is at least 2,000 integrated times of its own longest wave | FAIL | FAIL | shortest 1474; integrated times 181 to 342 sweeps |
| addendum | beta 3.5: six-cell slope within 0.03 plus two combined errors of the five-cell one | FAIL | pass | +0.092 |
| addendum | beta 3.5: local slope 3,571 to 9,349 within two combined errors of Fig. 22 | pass | pass | +0.106 of 0.803 |

## Rows for the gates thread

| Quantity | Old value (error) | New value (error) | New/old error | dof | Length in slow times | Length in tau_E | Flags |
| --- | --- | --- | --- | --- | --- | --- | --- |
| M4 part 5, patch36, beta 0.5, metropolis, mt19937: energy | 4.74571 (0.00704158) | 4.74571 (0.00509389) | 0.723 |  |  |  | no plateau |
| M4 part 9, (5, 3) 3.0 rejection_free: energy per tile | 0.0158563 (0.000108308) | 0.0158563 (0.000108308) | 1.000 |  |  |  | no plateau |
| M4 part 9, reference 1.0 metropolis: energy per tile | 0.152303 (0.000284344) | 0.152303 (0.000284344) | 1.000 |  |  |  | no plateau |
| M4 part 9, reference 1.0 rejection_free: energy per tile | 0.152192 (0.000268265) | 0.152192 (0.000218854) | 0.816 |  |  |  | no plateau |
| M5 scan, 76 tiles, beta 0.0: specific heat | 0 (3.53553e-13) | 0 (none) |  | 7 | 3686 | 6723 | exact by its factor, no error bar |
| M5 scan, 76 tiles, beta 0.0: mean index | 2.50041 (0.000497984) | 2.50041 (0.000498628) | 1.001 | 7 |  | 6723 | slow time not given |
| M5 scan, 76 tiles, beta 0.25: mean index | 2.50033 (0.000624442) | 2.50033 (0.000624442) | 1.000 | 7 |  | 7535 | slow time not given |
| M5 scan, 76 tiles, beta 0.5: mean index | 2.49998 (0.000347014) | 2.49998 (0.000350097) | 1.009 | 7 |  | 9195 | slow time not given |
| M5 scan, 76 tiles, beta 0.75: mean index | 2.49978 (0.000353015) | 2.49978 (0.000353398) | 1.001 | 7 |  | 4464 | slow time not given |
| M5 scan, 76 tiles, beta 1.0: mean index | 2.50006 (0.000274823) | 2.50006 (0.000274823) | 1.000 | 7 |  | 8952 | slow time not given |
| M5 scan, 76 tiles, beta 1.25: mean index | 2.50037 (0.000205631) | 2.50037 (0.000205771) | 1.001 | 7 |  | 7412 | slow time not given |
| M5 scan, 76 tiles, beta 1.5: mean index | 2.50022 (0.000295178) | 2.50022 (0.000295178) | 1.000 | 7 |  | 4395 | slow time not given |
| M5 scan, 76 tiles, beta 1.75: mean index | 2.50009 (0.000189817) | 2.50009 (0.000190256) | 1.002 | 7 |  | 8874 | slow time not given |
| M5 scan, 76 tiles, beta 2.0: mean index | 2.49997 (0.000212307) | 2.49997 (0.000213851) | 1.007 | 7 |  | 7922 | slow time not given |
| M5 scan, 76 tiles, beta 2.25: mean index | 2.49999 (0.00028876) | 2.49999 (0.00028876) | 1.000 | 7 |  | 8730 | slow time not given |
| M5 scan, 76 tiles, beta 2.5: mean index | 2.50028 (0.000422314) | 2.50028 (0.000425929) | 1.009 | 7 |  | 4186 | slow time not given, no plateau |
| M5 scan, 76 tiles, beta 3.0: mean index | 2.50009 (0.000692288) | 2.50009 (0.000720767) | 1.041 | 7 | 97 | 4290 | short, no plateau |
| M5 scan, 76 tiles, beta 3.5: mean index | 2.50165 (0.000926202) | 2.50165 (0.0010541) | 1.138 | 7 | 39 | 4608 | short, no plateau |
| M5 scan, 76 tiles, beta 4.0: energy per tile | 0.026874 (3.20568e-05) | 0.026874 (3.30777e-05) | 1.032 | 7 | 3175 | 3175 | rare |
| M5 scan, 76 tiles, beta 4.0: specific heat | 0.0178254 (0.000946957) | 0.0178254 (0.000997264) | 1.053 | 7 | 3175 | 3175 | rare, c short |
| M5 scan, 76 tiles, beta 4.0: mean index | 2.50155 (0.00156653) | 2.50155 (0.00156653) | 1.000 | 7 | 15 | 3175 | short, no plateau |
| M5 scan, 199 tiles, beta 0.0: specific heat | 0 (3.53553e-13) | 0 (none) |  | 7 | 3005 | 8412 | exact by its factor, no error bar |
| M5 scan, 199 tiles, beta 0.0: mean index | 2.4995 (0.000248158) | 2.4995 (0.000248506) | 1.001 | 7 |  | 8412 | slow time not given |
| M5 scan, 199 tiles, beta 0.25: mean index | 2.50016 (0.000268631) | 2.50016 (0.000268631) | 1.000 | 7 |  | 8303 | slow time not given |
| M5 scan, 199 tiles, beta 0.5: mean index | 2.5003 (0.00024726) | 2.5003 (0.00024726) | 1.000 | 7 |  | 8216 | slow time not given |
| M5 scan, 199 tiles, beta 0.75: mean index | 2.49969 (0.000166491) | 2.49969 (0.000167283) | 1.005 | 7 |  | 7239 | slow time not given |
| M5 scan, 199 tiles, beta 1.0: mean index | 2.5001 (0.000149048) | 2.5001 (0.000149282) | 1.002 | 7 |  | 5074 | slow time not given |
| M5 scan, 199 tiles, beta 1.25: mean index | 2.50005 (0.00013237) | 2.50005 (0.000133083) | 1.005 | 7 |  | 5268 | slow time not given |
| M5 scan, 199 tiles, beta 1.5: mean index | 2.49985 (0.000104755) | 2.49985 (0.000104826) | 1.001 | 7 |  | 7374 | slow time not given |
| M5 scan, 199 tiles, beta 1.75: mean index | 2.4999 (0.000148826) | 2.4999 (0.000148826) | 1.000 | 7 |  | 5608 | slow time not given |
| M5 scan, 199 tiles, beta 2.0: mean index | 2.49987 (0.000101077) | 2.49987 (0.0001013) | 1.002 | 7 |  | 6489 | slow time not given |
| M5 scan, 199 tiles, beta 2.25: mean index | 2.5001 (0.000143093) | 2.5001 (0.000143093) | 1.000 | 7 |  | 7387 | slow time not given |
| M5 scan, 199 tiles, beta 2.5: mean index | 2.50008 (8.2303e-05) | 2.50008 (8.32709e-05) | 1.012 | 7 |  | 14476 | slow time not given |
| M5 scan, 199 tiles, beta 3.0: width W2 | 0.838321 (5.8876e-05) | 0.838321 (6.79431e-05) | 1.154 | 7 | 3083 | 5910 |  |
| M5 scan, 199 tiles, beta 3.0: mean index | 2.49992 (0.000151516) | 2.49992 (0.000166012) | 1.096 | 7 |  | 5910 | slow time not given |
| M5 scan, 199 tiles, beta 3.5: width W2 | 0.835735 (4.20683e-05) | 0.835735 (4.69601e-05) | 1.116 | 7 | 2732 | 4004 |  |
| M5 scan, 199 tiles, beta 3.5: mean index | 2.49966 (0.000213465) | 2.49966 (0.000213465) | 1.000 | 7 |  | 4004 | slow time not given |
| M5 scan, 199 tiles, beta 3.5: power of wave 2 | 88.2239 (0.372101) | 88.2239 (0.448263) | 1.205 | 7 | 2732 | 4004 |  |
| M5 scan, 199 tiles, beta 4.0: mean index | 2.50008 (0.000214491) | 2.50008 (0.000214491) | 1.000 | 7 |  | 6900 | slow time not given, no plateau |
| M5 scan, 521 tiles, beta 0.0: specific heat | 0 (3.53553e-13) | 0 (none) |  | 7 | 2606 | 9543 | exact by its factor, no error bar |
| M5 scan, 521 tiles, beta 0.0: mean index | 2.50014 (0.000146274) | 2.50014 (0.000146316) | 1.000 | 7 |  | 9543 | slow time not given |
| M5 scan, 521 tiles, beta 0.25: mean index | 2.50007 (0.000131583) | 2.50007 (0.000131672) | 1.001 | 7 |  | 14888 | slow time not given |
| M5 scan, 521 tiles, beta 0.5: mean index | 2.4998 (0.000143352) | 2.4998 (0.000143352) | 1.000 | 7 |  | 14841 | slow time not given |
| M5 scan, 521 tiles, beta 0.75: mean index | 2.49993 (9.50881e-05) | 2.49993 (9.51802e-05) | 1.001 | 7 |  | 10072 | slow time not given |
| M5 scan, 521 tiles, beta 1.0: mean index | 2.50001 (9.1273e-05) | 2.50001 (9.1273e-05) | 1.000 | 7 |  | 9374 | slow time not given |
| M5 scan, 521 tiles, beta 1.25: mean index | 2.5001 (7.22932e-05) | 2.5001 (7.23518e-05) | 1.001 | 7 |  | 7511 | slow time not given |
| M5 scan, 521 tiles, beta 1.5: mean index | 2.49994 (8.56523e-05) | 2.49994 (8.56523e-05) | 1.000 | 7 |  | 7584 | slow time not given |
| M5 scan, 521 tiles, beta 1.75: mean index | 2.49999 (5.69542e-05) | 2.49999 (5.69977e-05) | 1.001 | 7 |  | 8465 | slow time not given |
| M5 scan, 521 tiles, beta 2.0: mean index | 2.50001 (5.53707e-05) | 2.50001 (5.57499e-05) | 1.007 | 7 |  | 7181 | slow time not given |
| M5 scan, 521 tiles, beta 2.25: mean index | 2.50003 (6.01664e-05) | 2.50003 (6.04151e-05) | 1.004 | 7 |  | 5614 | slow time not given |
| M5 scan, 521 tiles, beta 2.5: mean index | 2.49999 (5.54292e-05) | 2.49999 (5.5775e-05) | 1.006 | 7 |  | 13792 | slow time not given |
| M5 scan, 521 tiles, beta 3.0: mean index | 2.49996 (0.000117596) | 2.49996 (0.000117596) | 1.000 | 7 |  | 5713 | slow time not given |
| M5 scan, 521 tiles, beta 3.0: power of wave 2 | 314.288 (3.72608) | 314.288 (3.72608) | 1.000 | 7 | 2995 | 5713 | rare, disagree |
| M5 scan, 521 tiles, beta 3.5: mean index | 2.49961 (0.000158656) | 2.49961 (0.000158656) | 1.000 | 7 |  | 4731 | slow time not given |
| M5 scan, 521 tiles, beta 3.5: power of wave 1 | 257.818 (2.0245) | 257.818 (2.30226) | 1.137 | 7 | 2785 | 4731 |  |
| M5 scan, 521 tiles, beta 3.5: power of wave 2 | 256.671 (1.29883) | 256.671 (1.58422) | 1.220 | 7 | 2785 | 4731 |  |
| M5 scan, 521 tiles, beta 4.0: mean index | 2.50006 (0.000162584) | 2.50006 (0.000165304) | 1.017 | 7 |  | 4967 | slow time not given, no plateau |
| M5 scan, 1364 tiles, beta 0.0: specific heat | 0 (3.53553e-13) | 0 (none) |  | 7 | 2540 | 17299 | exact by its factor, no error bar |
| M5 scan, 1364 tiles, beta 0.0: mean index | 2.49997 (9.08507e-05) | 2.49997 (9.09418e-05) | 1.001 | 7 |  | 17299 | slow time not given |
| M5 scan, 1364 tiles, beta 0.25: mean index | 2.49999 (7.88249e-05) | 2.49999 (7.88567e-05) | 1.000 | 7 |  | 15050 | slow time not given |
| M5 scan, 1364 tiles, beta 0.5: mean index | 2.49994 (6.94886e-05) | 2.49994 (6.97393e-05) | 1.004 | 7 |  | 13761 | slow time not given |
| M5 scan, 1364 tiles, beta 0.75: mean index | 2.50002 (6.91247e-05) | 2.50002 (6.91247e-05) | 1.000 | 7 |  | 14036 | slow time not given |
| M5 scan, 1364 tiles, beta 1.0: mean index | 2.49998 (5.12642e-05) | 2.49998 (5.14971e-05) | 1.005 | 7 |  | 16275 | slow time not given |
| M5 scan, 1364 tiles, beta 1.25: mean index | 2.50003 (4.383e-05) | 2.50003 (4.40023e-05) | 1.004 | 7 |  | 12301 | slow time not given |
| M5 scan, 1364 tiles, beta 1.5: mean index | 2.50005 (3.87466e-05) | 2.50005 (3.87466e-05) | 1.000 | 7 |  | 10602 | slow time not given |
| M5 scan, 1364 tiles, beta 1.75: mean index | 2.50003 (3.33461e-05) | 2.50003 (3.33669e-05) | 1.001 | 7 |  | 9772 | slow time not given |
| M5 scan, 1364 tiles, beta 2.0: mean index | 2.5 (3.31645e-05) | 2.5 (3.31645e-05) | 1.000 | 7 |  | 6356 | slow time not given |
| M5 scan, 1364 tiles, beta 2.25: mean index | 2.50001 (3.10304e-05) | 2.50001 (3.11548e-05) | 1.004 | 7 |  | 7759 | slow time not given |
| M5 scan, 1364 tiles, beta 2.5: mean index | 2.50002 (3.08715e-05) | 2.50002 (3.09168e-05) | 1.001 | 7 |  | 4843 | slow time not given |
| M5 scan, 1364 tiles, beta 3.0: mean index | 2.49996 (4.05732e-05) | 2.49996 (4.05732e-05) | 1.000 | 7 |  | 8504 | slow time not given |
| M5 scan, 1364 tiles, beta 3.5: specific heat | 0.0875262 (0.000928456) | 0.0875262 (0.000951333) | 1.025 | 7 | 1047 | 3649 | c short |
| M5 scan, 1364 tiles, beta 3.5: mean index | 2.49994 (7.35218e-05) | 2.49994 (7.42717e-05) | 1.010 | 7 |  | 3649 | slow time not given |
| M5 scan, 1364 tiles, beta 3.5: power of wave 1 | 842.588 (9.09303) | 842.588 (9.09303) | 1.000 | 7 | 1047 | 3649 | no plateau |
| M5 scan, 1364 tiles, beta 4.0: mean index | 2.49998 (0.000118803) | 2.49998 (0.000118803) | 1.000 | 7 |  | 6923 | slow time not given, no plateau |
| M5 scan, 3571 tiles, beta 0.0: specific heat | 0 (3.53553e-13) | 0 (none) |  | 7 | 2517 | 11303 | exact by its factor, no error bar |
| M5 scan, 3571 tiles, beta 0.0: mean index | 2.49997 (5.4901e-05) | 2.49997 (5.4909e-05) | 1.000 | 7 |  | 11303 | slow time not given |
| M5 scan, 3571 tiles, beta 0.25: mean index | 2.50004 (5.05741e-05) | 2.50004 (5.15805e-05) | 1.020 | 7 |  | 16893 | slow time not given |
| M5 scan, 3571 tiles, beta 0.5: mean index | 2.50011 (4.5466e-05) | 2.50011 (4.5466e-05) | 1.000 | 7 |  | 16207 | slow time not given |
| M5 scan, 3571 tiles, beta 0.75: mean index | 2.50002 (3.95901e-05) | 2.50002 (3.95901e-05) | 1.000 | 7 |  | 17634 | slow time not given |
| M5 scan, 3571 tiles, beta 1.0: mean index | 2.50001 (3.56623e-05) | 2.50001 (3.56623e-05) | 1.000 | 7 |  | 20983 | slow time not given |
| M5 scan, 3571 tiles, beta 1.25: mean index | 2.50001 (2.68966e-05) | 2.50001 (2.69198e-05) | 1.001 | 7 |  | 16208 | slow time not given |
| M5 scan, 3571 tiles, beta 1.5: mean index | 2.5 (4.19547e-05) | 2.5 (4.19547e-05) | 1.000 | 7 |  | 14184 | slow time not given |
| M5 scan, 3571 tiles, beta 1.75: mean index | 2.49997 (2.12406e-05) | 2.49997 (2.12406e-05) | 1.000 | 7 |  | 14154 | slow time not given |
| M5 scan, 3571 tiles, beta 2.0: mean index | 2.5 (1.85425e-05) | 2.5 (1.8607e-05) | 1.003 | 7 |  | 10998 | slow time not given |
| M5 scan, 3571 tiles, beta 2.25: mean index | 2.50001 (2.247e-05) | 2.50001 (2.247e-05) | 1.000 | 7 |  | 8573 | slow time not given |
| M5 scan, 3571 tiles, beta 2.5: mean index | 2.49999 (1.68668e-05) | 2.49999 (1.69174e-05) | 1.003 | 7 |  | 7914 | slow time not given |
| M5 scan, 3571 tiles, beta 3.0: mean index | 2.5 (2.29904e-05) | 2.5 (2.29904e-05) | 1.000 | 7 |  | 9461 | slow time not given |
| M5 scan, 3571 tiles, beta 3.5: specific heat | 0.0996472 (0.000987653) | 0.0996472 (0.000987653) | 1.000 | 7 | 1021 | 2907 | c short |
| M5 scan, 3571 tiles, beta 3.5: mean index | 2.49994 (4.62824e-05) | 2.49994 (4.62824e-05) | 1.000 | 7 |  | 2907 | slow time not given |
| M5 scan, 3571 tiles, beta 3.5: power of wave 1 | 3581.64 (49.3134) | 3581.64 (49.3134) | 1.000 | 7 | 1021 | 2907 | no plateau |
| M5 scan, 3571 tiles, beta 3.5: power of wave 2 | 3560 (42.2866) | 3560 (44.0869) | 1.043 | 7 | 1021 | 2907 | no plateau |
| M5 scan, 3571 tiles, beta 3.5: power of wave 3 | 2760.56 (20.9498) | 2760.56 (21.343) | 1.019 | 7 | 1021 | 2907 | no plateau |
| M5 scan, 3571 tiles, beta 3.5: power of wave 4 | 2946.5 (23.2595) | 2946.5 (23.3743) | 1.005 | 7 | 1021 | 2907 | no plateau |
| M5 scan, 304 tiles, beta 1.0: mean index | 2.49997 (0.000130615) | 2.49997 (0.000130615) | 1.000 | 7 |  | 6495 | slow time not given |
| M5 scan, 684 tiles, beta 1.0: mean index | 2.5 (7.48511e-05) | 2.5 (7.5475e-05) | 1.008 | 7 |  | 9687 | slow time not given |
| M5 scan, 796 tiles, beta 1.0: mean index | 2.5002 (6.73343e-05) | 2.5002 (6.75208e-05) | 1.003 | 7 |  | 10222 | slow time not given |
| M5 grid, 29 tiles, beta 0.0: specific heat | 0 (3.53553e-13) | 0 (none) |  | 7 | 146843 | 333696 | exact by its factor, no error bar |
| M5 longer chains, 1364 tiles, beta 3.5: mean index | 2.50003 (3.66763e-05) | 2.50003 (3.66763e-05) | 1.000 | 7 |  | 14595 | slow time not given |
| M5 longer chains, 3571 tiles, beta 3.5: mean index | 2.50001 (2.54001e-05) | 2.50001 (2.54001e-05) | 1.000 | 7 |  | 11628 | slow time not given |
| M5 addendum, 9349 tiles, beta 2.5: mean index | 2.50001 (1.08928e-05) | 2.50001 (1.09073e-05) | 1.001 | 7 |  | 9135 | slow time not given |
| M5 addendum, 9349 tiles, beta 2.5: power of wave 2 | 108168 (1009.28) | 108168 (1021.81) | 1.012 | 7 | 2004 | 9135 | no plateau |
| M5 addendum, 9349 tiles, beta 3.0: mean index | 2.5 (1.0132e-05) | 2.5 (1.0146e-05) | 1.001 | 7 |  | 7291 | slow time not given |
| M5 addendum, 9349 tiles, beta 3.5: mean index | 2.50002 (1.36055e-05) | 2.50002 (1.36486e-05) | 1.003 | 7 |  | 6059 | slow time not given |
| M5 zero temperature (beta 60.0), 76 tiles: width W2 | 0.830877 (1.78672e-05) | 0.830877 (1.78686e-05) | 1.000 | 3 |  |  | slow time not given |
| M5 zero temperature (beta 60.0), 76 tiles: power of wave 1 | 31.5382 (0.0218888) | 31.5382 (0.0218983) | 1.000 | 3 |  |  | slow time not given |
| M5 zero temperature (beta 60.0), 76 tiles: power of wave 2 | 31.4639 (0.0220747) | 31.4639 (0.0220755) | 1.000 | 3 |  |  | slow time not given |
| M5 zero temperature (beta 60.0), 76 tiles: power of wave 3 | 27.9008 (0.0146279) | 27.9008 (0.0146279) | 1.000 | 3 |  |  | slow time not given |
| M5 zero temperature (beta 60.0), 199 tiles: width W2 | 0.834224 (1.218e-05) | 0.834224 (1.218e-05) | 1.000 | 3 |  |  | slow time not given |
| M5 zero temperature (beta 60.0), 199 tiles: power of wave 1 | 84.2927 (0.0752339) | 84.2927 (0.0754578) | 1.003 | 3 |  |  | slow time not given |
| M5 zero temperature (beta 60.0), 199 tiles: power of wave 2 | 84.1412 (0.0841023) | 84.1412 (0.0841023) | 1.000 | 3 |  |  | slow time not given |
| M5 zero temperature (beta 60.0), 199 tiles: power of wave 3 | 75.867 (0.0646643) | 75.867 (0.0646643) | 1.000 | 3 |  |  | slow time not given |
| M5 zero temperature (beta 60.0), 521 tiles: width W2 | 0.835087 (5.73467e-06) | 0.835087 (5.73617e-06) | 1.000 | 3 |  |  | slow time not given |
| M5 zero temperature (beta 60.0), 521 tiles: power of wave 1 | 224.896 (0.302797) | 224.896 (0.303192) | 1.001 | 3 |  |  | slow time not given |
| M5 zero temperature (beta 60.0), 521 tiles: power of wave 2 | 224.383 (0.30089) | 224.383 (0.301176) | 1.001 | 3 |  |  | slow time not given |
| M5 zero temperature (beta 60.0), 521 tiles: power of wave 3 | 202.211 (0.260105) | 202.211 (0.260626) | 1.002 | 3 |  |  | slow time not given |
| M5 zero temperature (beta 60.0), 1364 tiles: width W2 | 0.835314 (7.38063e-06) | 0.835314 (7.38063e-06) | 1.000 | 3 |  |  | slow time not given |
| M5 zero temperature (beta 60.0), 1364 tiles: power of wave 1 | 588.601 (1.69236) | 588.601 (1.69236) | 1.000 | 3 |  |  | slow time not given |
| M5 zero temperature (beta 60.0), 1364 tiles: power of wave 2 | 589.86 (1.41394) | 589.86 (1.42488) | 1.008 | 3 |  |  | slow time not given |
| M5 zero temperature (beta 60.0), 1364 tiles: power of wave 3 | 531.119 (1.42809) | 531.119 (1.42809) | 1.000 | 3 |  |  | slow time not given |
| M5 zero temperature (beta 60.0), 3571 tiles: width W2 | 0.835383 (4.75813e-06) | 0.835383 (4.75813e-06) | 1.000 | 3 |  |  | slow time not given |
| M5 zero temperature (beta 60.0), 3571 tiles: power of wave 1 | 1546.84 (9.97759) | 1546.84 (9.97759) | 1.000 | 3 |  |  | slow time not given |
| M5 zero temperature (beta 60.0), 3571 tiles: power of wave 2 | 1547.51 (9.99518) | 1547.51 (9.99518) | 1.000 | 3 |  |  | slow time not given |
| M5 zero temperature (beta 60.0), 3571 tiles: power of wave 3 | 1394.86 (8.79248) | 1394.86 (8.79248) | 1.000 | 3 |  |  | slow time not given |
| M5 zero temperature (beta 40.0), 9349 tiles: width W2 | 0.835398 (2.27371e-06) | 0.835398 (2.32014e-06) | 1.020 | 3 |  |  | slow time not given, no plateau |
| M5 zero temperature (beta 40.0), 9349 tiles: power of wave 1 | 4032.12 (41.2101) | 4032.12 (41.2101) | 1.000 | 3 |  |  | slow time not given, no plateau |
| M5 zero temperature (beta 40.0), 9349 tiles: power of wave 2 | 4009.49 (35.0772) | 4009.49 (35.0772) | 1.000 | 3 |  |  | slow time not given, no plateau |
| M5 zero temperature (beta 40.0), 9349 tiles: power of wave 3 | 3684 (25.1677) | 3684 (25.8684) | 1.028 | 3 |  |  | slow time not given, no plateau |

## Mean index of the 76-tile cell on longer chains (exact value 2.5)

| Condition | Value (error) | dof | Length in slow times | Q | Distance from 2.5 in errors | Flags |
| --- | --- | --- | --- | --- | --- | --- |
| mean index, 76 tiles, beta 3.0 | 2.49972 (0.00021) | 7 | 1000 | 0.565414 | -1.35 |  |
| mean index, 76 tiles, beta 3.5 | 2.49997 (0.00024) | 7 | 1000 | 0.81033 | -0.14 |  |
| mean index, 76 tiles, beta 4.0 | 2.49950 (0.00026) | 7 | 1000 | 0.190949 | -1.91 |  |

## M6 and M7: means over independent runs, unchanged

| Record | Runs | dof | Groups of runs | Half-width of a 68.27% / 95.45% interval in errors |
| --- | --- | --- | --- | --- |
| M6 | 24 | 23 | 1 | 1.022 / 2.115 |
| M6 | 100 | 99 | 16 | 1.005 / 2.026 |
| M6 | 200 | 199 | 77 | 1.003 / 2.013 |
| M6 | 400 | 399 | 20 | 1.001 / 2.006 |
| M7 | 100 | 99 | 32 | 1.005 / 2.026 |
| M7 | 7472 | 7471 | 1 | 1.000 / 2.000 |

## All rows

| Quantity | Old value (error) | New value (error) | New/old error | dof | Length in slow times | Length in tau_E | Flags |
| --- | --- | --- | --- | --- | --- | --- | --- |
| M4 part 5, cell11, beta 0.5, metropolis, mt19937: energy | 2.70573 (0.00181556) | 2.70573 (0.00181556) | 1.000 |  |  |  |  |
| M4 part 5, cell11, beta 0.5, metropolis, mt19937: specific_heat | 0.0248171 (6.11693e-05) | 0.0248171 (6.11693e-05) | 1.000 |  |  |  |  |
| M4 part 5, cell11, beta 0.5, metropolis, mt19937: flippable | 3.8225 (0.00629282) | 3.8225 (0.00629282) | 1.000 |  |  |  |  |
| M4 part 5, cell11, beta 0.5, metropolis, mt19937: width | 0.776771 (0.000164119) | 0.776771 (0.000164119) | 1.000 |  |  |  |  |
| M4 part 5, cell11, beta 0.5, metropolis, mt19937: index | 2.49842 (0.00105828) | 2.49842 (0.00105828) | 1.000 |  |  |  |  |
| M4 part 5, cell11, beta 0.5, rejection_free, mt19937: energy | 2.70597 (0.00179387) | 2.70597 (0.00179389) | 1.000 |  |  |  |  |
| M4 part 5, cell11, beta 0.5, rejection_free, mt19937: specific_heat | 0.0248323 (5.98583e-05) | 0.0248323 (5.98583e-05) | 1.000 |  |  |  |  |
| M4 part 5, cell11, beta 0.5, rejection_free, mt19937: flippable | 3.81625 (0.00631204) | 3.81625 (0.00631204) | 1.000 |  |  |  |  |
| M4 part 5, cell11, beta 0.5, rejection_free, mt19937: width | 0.776809 (0.000164508) | 0.776809 (0.000164508) | 1.000 |  |  |  |  |
| M4 part 5, cell11, beta 0.5, rejection_free, mt19937: index | 2.50099 (0.00106132) | 2.50099 (0.00106132) | 1.000 |  |  |  |  |
| M4 part 5, cell11, beta 1.0, metropolis, mt19937: energy | 2.30539 (0.000949181) | 2.30539 (0.000949181) | 1.000 |  |  |  |  |
| M4 part 5, cell11, beta 1.0, metropolis, mt19937: specific_heat | 0.0499963 (0.000134886) | 0.0499963 (0.000134886) | 1.000 |  |  |  |  |
| M4 part 5, cell11, beta 1.0, metropolis, mt19937: flippable | 4.06548 (0.00589284) | 4.06548 (0.00589284) | 1.000 |  |  |  |  |
| M4 part 5, cell11, beta 1.0, metropolis, mt19937: width | 0.767278 (0.000119356) | 0.767278 (0.000119356) | 1.000 |  |  |  |  |
| M4 part 5, cell11, beta 1.0, metropolis, mt19937: index | 2.50088 (0.000886801) | 2.50088 (0.000886801) | 1.000 |  |  |  |  |
| M4 part 5, cell11, beta 1.0, rejection_free, mt19937: energy | 2.30399 (0.000961154) | 2.30399 (0.000961154) | 1.000 |  |  |  |  |
| M4 part 5, cell11, beta 1.0, rejection_free, mt19937: specific_heat | 0.0497264 (0.000150626) | 0.0497264 (0.000150626) | 1.000 |  |  |  |  |
| M4 part 5, cell11, beta 1.0, rejection_free, mt19937: flippable | 4.06668 (0.0058327) | 4.06668 (0.0058327) | 1.000 |  |  |  |  |
| M4 part 5, cell11, beta 1.0, rejection_free, mt19937: width | 0.767129 (0.000116626) | 0.767129 (0.000116626) | 1.000 |  |  |  |  |
| M4 part 5, cell11, beta 1.0, rejection_free, mt19937: index | 2.50002 (0.000880358) | 2.50002 (0.000880358) | 1.000 |  |  |  |  |
| M4 part 5, cell11, beta 2.0, metropolis, mt19937: energy | 2.04504 (0.000149416) | 2.04504 (0.000149416) | 1.000 |  |  |  |  |
| M4 part 5, cell11, beta 2.0, metropolis, mt19937: specific_heat | 0.0322617 (0.000127178) | 0.0322617 (0.000127178) | 1.000 |  |  |  |  |
| M4 part 5, cell11, beta 2.0, metropolis, mt19937: flippable | 4.21202 (0.00551577) | 4.21202 (0.00551577) | 1.000 |  |  |  |  |
| M4 part 5, cell11, beta 2.0, metropolis, mt19937: width | 0.761292 (7.14319e-05) | 0.761292 (7.14319e-05) | 1.000 |  |  |  |  |
| M4 part 5, cell11, beta 2.0, metropolis, mt19937: index | 2.49905 (0.000777912) | 2.49905 (0.000777912) | 1.000 |  |  |  |  |
| M4 part 5, cell11, beta 2.0, rejection_free, mt19937: energy | 2.04501 (0.000150567) | 2.04501 (0.000150567) | 1.000 |  |  |  |  |
| M4 part 5, cell11, beta 2.0, rejection_free, mt19937: specific_heat | 0.0322448 (0.000113896) | 0.0322448 (0.000113896) | 1.000 |  |  |  |  |
| M4 part 5, cell11, beta 2.0, rejection_free, mt19937: flippable | 4.22315 (0.00553293) | 4.22315 (0.00553293) | 1.000 |  |  |  |  |
| M4 part 5, cell11, beta 2.0, rejection_free, mt19937: width | 0.761145 (7.0597e-05) | 0.761145 (7.0597e-05) | 1.000 |  |  |  |  |
| M4 part 5, cell11, beta 2.0, rejection_free, mt19937: index | 2.50095 (0.000773604) | 2.50095 (0.000773604) | 1.000 |  |  |  |  |
| M4 part 5, cell29, beta 0.5, metropolis, mt19937: energy | 6.55527 (0.00830055) | 6.55527 (0.00830055) | 1.000 |  |  |  |  |
| M4 part 5, cell29, beta 0.5, metropolis, mt19937: specific_heat | 0.0504358 (0.000210705) | 0.0504358 (0.000210705) | 1.000 |  |  |  |  |
| M4 part 5, cell29, beta 0.5, metropolis, mt19937: flippable | 10.3954 (0.012914) | 10.3954 (0.012914) | 1.000 |  |  |  |  |
| M4 part 5, cell29, beta 0.5, metropolis, mt19937: width | 0.917883 (0.00053908) | 0.917883 (0.00053908) | 1.000 |  |  |  |  |
| M4 part 5, cell29, beta 0.5, metropolis, mt19937: index | 2.5 (0.00089423) | 2.5 (0.00089423) | 1.000 |  |  |  |  |
| M4 part 5, cell29, beta 0.5, rejection_free, mt19937: energy | 6.55206 (0.00776354) | 6.55206 (0.00776397) | 1.000 |  |  |  |  |
| M4 part 5, cell29, beta 0.5, rejection_free, mt19937: specific_heat | 0.0504634 (0.00022845) | 0.0504634 (0.00022845) | 1.000 |  |  |  |  |
| M4 part 5, cell29, beta 0.5, rejection_free, mt19937: flippable | 10.377 (0.012819) | 10.377 (0.012819) | 1.000 |  |  |  |  |
| M4 part 5, cell29, beta 0.5, rejection_free, mt19937: width | 0.918448 (0.000538331) | 0.918448 (0.000538331) | 1.000 |  |  |  |  |
| M4 part 5, cell29, beta 0.5, rejection_free, mt19937: index | 2.50017 (0.000889927) | 2.50017 (0.000889927) | 1.000 |  |  |  |  |
| M4 part 5, cell29, beta 1.0, metropolis, mt19937: energy | 4.24887 (0.00536656) | 4.24887 (0.00536656) | 1.000 |  |  |  |  |
| M4 part 5, cell29, beta 1.0, metropolis, mt19937: specific_heat | 0.120167 (0.000421705) | 0.120167 (0.000421705) | 1.000 |  |  |  |  |
| M4 part 5, cell29, beta 1.0, metropolis, mt19937: flippable | 11.8355 (0.0113802) | 11.8355 (0.0113802) | 1.000 |  |  |  |  |
| M4 part 5, cell29, beta 1.0, metropolis, mt19937: width | 0.861762 (0.000356549) | 0.861762 (0.000356549) | 1.000 |  |  |  |  |
| M4 part 5, cell29, beta 1.0, metropolis, mt19937: index | 2.49911 (0.000661759) | 2.49911 (0.000661759) | 1.000 |  |  |  |  |
| M4 part 5, cell29, beta 1.0, rejection_free, mt19937: energy | 4.25562 (0.00524284) | 4.25562 (0.00524306) | 1.000 |  |  |  |  |
| M4 part 5, cell29, beta 1.0, rejection_free, mt19937: specific_heat | 0.120159 (0.000433007) | 0.120159 (0.000433007) | 1.000 |  |  |  |  |
| M4 part 5, cell29, beta 1.0, rejection_free, mt19937: flippable | 11.8379 (0.0114029) | 11.8379 (0.0114029) | 1.000 |  |  |  |  |
| M4 part 5, cell29, beta 1.0, rejection_free, mt19937: width | 0.862407 (0.000359101) | 0.862407 (0.000359101) | 1.000 |  |  |  |  |
| M4 part 5, cell29, beta 1.0, rejection_free, mt19937: index | 2.49993 (0.000663005) | 2.49993 (0.000663005) | 1.000 |  |  |  |  |
| M4 part 5, cell29, beta 2.0, metropolis, mt19937: energy | 2.38696 (0.00150313) | 2.38696 (0.00150316) | 1.000 |  |  |  |  |
| M4 part 5, cell29, beta 2.0, metropolis, mt19937: specific_heat | 0.101571 (0.000387939) | 0.101571 (0.000387939) | 1.000 |  |  |  |  |
| M4 part 5, cell29, beta 2.0, metropolis, mt19937: flippable | 13.0846 (0.0106844) | 13.0846 (0.0106844) | 1.000 |  |  |  |  |
| M4 part 5, cell29, beta 2.0, metropolis, mt19937: width | 0.823296 (0.000242249) | 0.823296 (0.000242249) | 1.000 |  |  |  |  |
| M4 part 5, cell29, beta 2.0, metropolis, mt19937: index | 2.50026 (0.000648926) | 2.50026 (0.000648926) | 1.000 |  |  |  |  |
| M4 part 5, cell29, beta 2.0, rejection_free, mt19937: energy | 2.38689 (0.00107556) | 2.38689 (0.00107556) | 1.000 |  |  |  |  |
| M4 part 5, cell29, beta 2.0, rejection_free, mt19937: specific_heat | 0.101801 (0.000240459) | 0.101801 (0.000240459) | 1.000 |  |  |  |  |
| M4 part 5, cell29, beta 2.0, rejection_free, mt19937: flippable | 13.0963 (0.00757702) | 13.0963 (0.00757702) | 1.000 |  |  |  |  |
| M4 part 5, cell29, beta 2.0, rejection_free, mt19937: width | 0.823138 (0.000169686) | 0.823138 (0.000169686) | 1.000 |  |  |  |  |
| M4 part 5, cell29, beta 2.0, rejection_free, mt19937: index | 2.50066 (0.00045606) | 2.50066 (0.00045606) | 1.000 |  |  |  |  |
| M4 part 5, patch36, beta 0.5, metropolis, mt19937: energy | 4.74571 (0.00704158) | 4.74571 (0.00509389) | 0.723 |  |  |  | no plateau |
| M4 part 5, patch36, beta 0.5, metropolis, mt19937: specific_heat | 0.0249791 (5.50955e-05) | 0.0249791 (5.50955e-05) | 1.000 |  |  |  |  |
| M4 part 5, patch36, beta 0.5, metropolis, mt19937: flippable | 9.5104 (0.0112368) | 9.5104 (0.0112368) | 1.000 |  |  |  |  |
| M4 part 5, patch36, beta 0.5, metropolis, mt19937: index | 2.49966 (0.000415425) | 2.49966 (0.000415425) | 1.000 |  |  |  |  |
| M4 part 5, patch36, beta 0.5, rejection_free, mt19937: energy | 4.73985 (0.00439946) | 4.73985 (0.00449171) | 1.021 |  |  |  |  |
| M4 part 5, patch36, beta 0.5, rejection_free, mt19937: specific_heat | 0.0250067 (6.10993e-05) | 0.0250067 (6.10993e-05) | 1.000 |  |  |  |  |
| M4 part 5, patch36, beta 0.5, rejection_free, mt19937: flippable | 9.51975 (0.0111764) | 9.51975 (0.0111764) | 1.000 |  |  |  |  |
| M4 part 5, patch36, beta 0.5, rejection_free, mt19937: index | 2.49976 (0.000410557) | 2.49976 (0.000410557) | 1.000 |  |  |  |  |
| M4 part 5, patch36, beta 1.0, metropolis, mt19937: energy | 3.18118 (0.00397077) | 3.18118 (0.00397077) | 1.000 |  |  |  |  |
| M4 part 5, patch36, beta 1.0, metropolis, mt19937: specific_heat | 0.0739216 (0.000202063) | 0.0739216 (0.000202063) | 1.000 |  |  |  |  |
| M4 part 5, patch36, beta 1.0, metropolis, mt19937: flippable | 10.6226 (0.0104546) | 10.6226 (0.0104546) | 1.000 |  |  |  |  |
| M4 part 5, patch36, beta 1.0, metropolis, mt19937: index | 2.49967 (0.000318168) | 2.49967 (0.000318168) | 1.000 |  |  |  |  |
| M4 part 5, patch36, beta 1.0, rejection_free, mt19937: energy | 3.18305 (0.00369505) | 3.18305 (0.00376221) | 1.018 |  |  |  |  |
| M4 part 5, patch36, beta 1.0, rejection_free, mt19937: specific_heat | 0.0737848 (0.000195239) | 0.0737848 (0.000195239) | 1.000 |  |  |  |  |
| M4 part 5, patch36, beta 1.0, rejection_free, mt19937: flippable | 10.6376 (0.0104031) | 10.6376 (0.0104031) | 1.000 |  |  |  |  |
| M4 part 5, patch36, beta 1.0, rejection_free, mt19937: index | 2.49925 (0.000313449) | 2.49925 (0.000313449) | 1.000 |  |  |  |  |
| M4 part 5, patch36, beta 2.0, metropolis, mt19937: energy | 1.30165 (0.00291642) | 1.30165 (0.00294193) | 1.009 |  |  |  |  |
| M4 part 5, patch36, beta 2.0, metropolis, mt19937: specific_heat | 0.136618 (0.000506507) | 0.136618 (0.000506507) | 1.000 |  |  |  |  |
| M4 part 5, patch36, beta 2.0, metropolis, mt19937: flippable | 12.0826 (0.0071761) | 12.0826 (0.0071761) | 1.000 |  |  |  |  |
| M4 part 5, patch36, beta 2.0, metropolis, mt19937: index | 2.49235 (0.000192058) | 2.49235 (0.000192058) | 1.000 |  |  |  |  |
| M4 part 5, patch36, beta 2.0, rejection_free, mt19937: energy | 1.29975 (0.00297758) | 1.29975 (0.00297758) | 1.000 |  |  |  |  |
| M4 part 5, patch36, beta 2.0, rejection_free, mt19937: specific_heat | 0.136503 (0.000431816) | 0.136503 (0.000431816) | 1.000 |  |  |  |  |
| M4 part 5, patch36, beta 2.0, rejection_free, mt19937: flippable | 12.0994 (0.00715126) | 12.0994 (0.00715126) | 1.000 |  |  |  |  |
| M4 part 5, patch36, beta 2.0, rejection_free, mt19937: index | 2.49204 (0.000193002) | 2.49204 (0.000193002) | 1.000 |  |  |  |  |
| M4 part 5, cell29, beta 1.0, metropolis, pcg64: energy | 4.25307 (0.00528441) | 4.25307 (0.00528441) | 1.000 |  |  |  |  |
| M4 part 5, cell29, beta 1.0, metropolis, pcg64: specific_heat | 0.120611 (0.000487484) | 0.120611 (0.000487484) | 1.000 |  |  |  |  |
| M4 part 5, cell29, beta 1.0, metropolis, pcg64: flippable | 11.8298 (0.0112403) | 11.8298 (0.0112403) | 1.000 |  |  |  |  |
| M4 part 5, cell29, beta 1.0, metropolis, pcg64: width | 0.861353 (0.000349234) | 0.861353 (0.000349234) | 1.000 |  |  |  |  |
| M4 part 5, cell29, beta 1.0, metropolis, pcg64: index | 2.50081 (0.000659501) | 2.50081 (0.000659501) | 1.000 |  |  |  |  |
| M4 part 5, cell29, beta 1.0, rejection_free, pcg64: energy | 4.24747 (0.00528657) | 4.24747 (0.00528679) | 1.000 |  |  |  |  |
| M4 part 5, cell29, beta 1.0, rejection_free, pcg64: specific_heat | 0.120035 (0.000425487) | 0.120035 (0.000425487) | 1.000 |  |  |  |  |
| M4 part 5, cell29, beta 1.0, rejection_free, pcg64: flippable | 11.8486 (0.0113072) | 11.8486 (0.0113072) | 1.000 |  |  |  |  |
| M4 part 5, cell29, beta 1.0, rejection_free, pcg64: width | 0.861028 (0.000348954) | 0.861028 (0.000348954) | 1.000 |  |  |  |  |
| M4 part 5, cell29, beta 1.0, rejection_free, pcg64: index | 2.50086 (0.000656045) | 2.50086 (0.000656045) | 1.000 |  |  |  |  |
| M4 part 6, cell11, beta 0.5: energy | 2.70504 (0.00346925) | 2.70504 (0.00346925) | 1.000 |  |  |  |  |
| M4 part 6, cell11, beta 0.5: flippable | 3.81023 (0.00378052) | 3.81023 (0.00378052) | 1.000 |  |  |  |  |
| M4 part 6, cell11, beta 0.5: width | 0.776929 (9.53125e-05) | 0.776929 (9.53125e-05) | 1.000 |  |  |  |  |
| M4 part 6, cell11, beta 0.5: index | 2.50132 (0.00134537) | 2.50132 (0.00134537) | 1.000 |  |  |  |  |
| M4 part 6, cell11, beta 1.0: energy | 2.30539 (0.00194895) | 2.30539 (0.00194895) | 1.000 |  |  |  |  |
| M4 part 6, cell11, beta 1.0: flippable | 4.06167 (0.00260804) | 4.06167 (0.00260804) | 1.000 |  |  |  |  |
| M4 part 6, cell11, beta 1.0: width | 0.767222 (5.26685e-05) | 0.767222 (5.26685e-05) | 1.000 |  |  |  |  |
| M4 part 6, cell11, beta 1.0: index | 2.49913 (0.00111756) | 2.49913 (0.00111756) | 1.000 |  |  |  |  |
| M4 part 6, cell11, beta 2.0: energy | 2.04481 (0.000781478) | 2.04481 (0.000781478) | 1.000 |  |  |  |  |
| M4 part 6, cell11, beta 2.0: flippable | 4.22235 (0.00278395) | 4.22235 (0.00278395) | 1.000 |  |  |  |  |
| M4 part 6, cell11, beta 2.0: width | 0.761167 (3.11461e-05) | 0.761167 (3.11461e-05) | 1.000 |  |  |  |  |
| M4 part 6, cell11, beta 2.0: index | 2.49958 (0.00350534) | 2.49958 (0.00350534) | 1.000 |  |  |  |  |
| M4 part 6, cell29, beta 0.5: energy | 6.5371 (0.0220592) | 6.5371 (0.0220592) | 1.000 |  |  |  |  |
| M4 part 6, cell29, beta 0.5: flippable | 10.3869 (0.0126651) | 10.3869 (0.0126651) | 1.000 |  |  |  |  |
| M4 part 6, cell29, beta 0.5: width | 0.917939 (0.000808423) | 0.917939 (0.000808423) | 1.000 |  |  |  |  |
| M4 part 6, cell29, beta 0.5: index | 2.50181 (0.000869384) | 2.50181 (0.000869384) | 1.000 |  |  |  |  |
| M4 part 6, cell29, beta 1.0: energy | 4.25064 (0.0163711) | 4.25064 (0.0163711) | 1.000 |  |  |  |  |
| M4 part 6, cell29, beta 1.0: flippable | 11.8387 (0.0115671) | 11.8387 (0.0115671) | 1.000 |  |  |  |  |
| M4 part 6, cell29, beta 1.0: width | 0.861491 (0.000476805) | 0.861491 (0.000476805) | 1.000 |  |  |  |  |
| M4 part 6, cell29, beta 1.0: index | 2.49937 (0.000582406) | 2.49937 (0.000582406) | 1.000 |  |  |  |  |
| M4 part 6, cell29, beta 2.0: energy | 2.38776 (0.00565266) | 2.38776 (0.00565266) | 1.000 |  |  |  |  |
| M4 part 6, cell29, beta 2.0: flippable | 13.1042 (0.00569504) | 13.1042 (0.00569504) | 1.000 |  |  |  |  |
| M4 part 6, cell29, beta 2.0: width | 0.82341 (0.000143043) | 0.82341 (0.000143043) | 1.000 |  |  |  |  |
| M4 part 6, cell29, beta 2.0: index | 2.49858 (0.000450106) | 2.49858 (0.000450106) | 1.000 |  |  |  |  |
| M4 part 6, patch36, beta 0.5: energy | 4.77639 (0.0294602) | 4.77639 (0.0294602) | 1.000 |  |  |  |  |
| M4 part 6, patch36, beta 0.5: flippable | 9.51984 (0.0163329) | 9.51984 (0.0163329) | 1.000 |  |  |  |  |
| M4 part 6, patch36, beta 0.5: index | 2.49915 (0.00052296) | 2.49915 (0.00052296) | 1.000 |  |  |  |  |
| M4 part 6, patch36, beta 1.0: energy | 3.19899 (0.0153555) | 3.19899 (0.0153555) | 1.000 |  |  |  |  |
| M4 part 6, patch36, beta 1.0: flippable | 10.63 (0.012671) | 10.63 (0.012671) | 1.000 |  |  |  |  |
| M4 part 6, patch36, beta 1.0: index | 2.49921 (0.000327208) | 2.49921 (0.000327208) | 1.000 |  |  |  |  |
| M4 part 6, patch36, beta 2.0: energy | 1.29689 (0.00736867) | 1.29689 (0.00736867) | 1.000 |  |  |  |  |
| M4 part 6, patch36, beta 2.0: flippable | 12.0939 (0.00563152) | 12.0939 (0.00563152) | 1.000 |  |  |  |  |
| M4 part 6, patch36, beta 2.0: index | 2.49216 (0.000131868) | 2.49216 (0.000131868) | 1.000 |  |  |  |  |
| M4 part 8, patch36, none: energy | 2.98956 (0.00893404) | 2.98956 (0.00893404) | 1.000 |  |  |  |  |
| M4 part 8, patch36, hastings: energy | 3.17334 (0.00856771) | 3.17334 (0.00856771) | 1.000 |  |  |  |  |
| M4 part 8, patch36, weight: energy | 3.17258 (0.00646018) | 3.17258 (0.00646018) | 1.000 |  |  |  |  |
| M4 part 8, cell29, none: energy | 4.04867 (0.00776843) | 4.04867 (0.00776843) | 1.000 |  |  |  |  |
| M4 part 8, cell29, hastings: energy | 4.23837 (0.00727808) | 4.23837 (0.00727808) | 1.000 |  |  |  |  |
| M4 part 8, cell29, weight: energy | 4.24716 (0.00890636) | 4.24716 (0.00890636) | 1.000 |  |  |  |  |
| M4 part 9, (3, 2) 1.0 metropolis: energy per tile | 0.146096 (0.00031046) | 0.146096 (0.00031046) | 1.000 |  |  |  |  |
| M4 part 9, (3, 2) 1.0 metropolis: specific heat | 0.154776 (0.00104862) | 0.154776 (0.00104862) | 1.000 |  |  |  |  |
| M4 part 9, (3, 2) 1.0 rejection_free: energy per tile | 0.146296 (0.000275632) | 0.146296 (0.000275632) | 1.000 |  |  |  |  |
| M4 part 9, (3, 2) 1.0 rejection_free: specific heat | 0.153738 (0.00127554) | 0.153738 (0.00127554) | 1.000 |  |  |  |  |
| M4 part 9, (5, 3) 1.0 metropolis: energy per tile | 0.15354 (0.000213424) | 0.15354 (0.000213424) | 1.000 |  |  |  |  |
| M4 part 9, (5, 3) 1.0 metropolis: specific heat | 0.162443 (0.00112129) | 0.162443 (0.00112129) | 1.000 |  |  |  |  |
| M4 part 9, (5, 3) 1.0 rejection_free: energy per tile | 0.153546 (0.000206021) | 0.153546 (0.000213224) | 1.035 |  |  |  |  |
| M4 part 9, (5, 3) 1.0 rejection_free: specific heat | 0.163761 (0.00106268) | 0.163761 (0.00106268) | 1.000 |  |  |  |  |
| M4 part 9, (5, 3) 3.0 metropolis: energy per tile | 0.0157922 (9.48631e-05) | 0.0157922 (9.49695e-05) | 1.001 |  |  |  |  |
| M4 part 9, (5, 3) 3.0 metropolis: specific heat | 0.101007 (0.00170195) | 0.101007 (0.00170195) | 1.000 |  |  |  |  |
| M4 part 9, (5, 3) 3.0 rejection_free: energy per tile | 0.0158563 (0.000108308) | 0.0158563 (0.000108308) | 1.000 |  |  |  | no plateau |
| M4 part 9, (5, 3) 3.0 rejection_free: specific heat | 0.101457 (0.00193642) | 0.101457 (0.00193642) | 1.000 |  |  |  |  |
| M4 part 9, reference 1.0 metropolis: energy per tile | 0.152303 (0.000284344) | 0.152303 (0.000284344) | 1.000 |  |  |  | no plateau |
| M4 part 9, reference 1.0 metropolis: specific heat | 0.155416 (0.00489742) | 0.155416 (0.00489742) | 1.000 |  |  |  |  |
| M4 part 9, reference 1.0 rejection_free: energy per tile | 0.152192 (0.000268265) | 0.152192 (0.000218854) | 0.816 |  |  |  | no plateau |
| M4 part 9, reference 1.0 rejection_free: specific heat | 0.159872 (0.00567314) | 0.159872 (0.00567314) | 1.000 |  |  |  |  |
| M5 scan, 76 tiles, beta 0.0: energy per tile | 0.371211 (0.000432605) | 0.371211 (0.000432605) | 1.000 | 7 | 3686 | 6723 |  |
| M5 scan, 76 tiles, beta 0.0: specific heat | 0 (3.53553e-13) | 0 (none) |  | 7 | 3686 | 6723 | exact by its factor, no error bar |
| M5 scan, 76 tiles, beta 0.0: width W2 | 1.24272 (0.00115685) | 1.24272 (0.00115685) | 1.000 | 7 | 3686 | 6723 |  |
| M5 scan, 76 tiles, beta 0.0: flippable places per tile | 0.283129 (0.00020881) | 0.283129 (0.00020881) | 1.000 | 7 | 3686 | 6723 |  |
| M5 scan, 76 tiles, beta 0.0: mean index | 2.50041 (0.000497984) | 2.50041 (0.000498628) | 1.001 | 7 |  | 6723 | slow time not given |
| M5 scan, 76 tiles, beta 0.0: power of wave 1 | 251.184 (1.44022) | 251.184 (1.45365) | 1.009 | 7 | 3686 | 6723 |  |
| M5 scan, 76 tiles, beta 0.0: power of wave 2 | 252.557 (1.4092) | 252.557 (1.41614) | 1.005 | 7 | 3686 | 6723 |  |
| M5 scan, 76 tiles, beta 0.0: power of wave 3 | 191.245 (1.21427) | 191.245 (1.21427) | 1.000 | 7 | 3686 | 6723 |  |
| M5 scan, 76 tiles, beta 0.0: power of wave 4 | 89.6768 (0.423185) | 89.6768 (0.426317) | 1.007 | 7 | 3686 | 6723 |  |
| M5 scan, 76 tiles, beta 0.0: power of wave 5 | 65.8505 (0.256489) | 65.8505 (0.259104) | 1.010 | 7 | 3686 | 6723 |  |
| M5 scan, 76 tiles, beta 0.0: power of wave 6 | 65.4381 (0.24527) | 65.4381 (0.246271) | 1.004 | 7 | 3686 | 6723 |  |
| M5 scan, 76 tiles, beta 0.25: energy per tile | 0.302442 (0.000401938) | 0.302442 (0.000401938) | 1.000 | 7 | 4382 | 7535 |  |
| M5 scan, 76 tiles, beta 0.25: specific heat | 0.0160769 (8.99798e-05) | 0.0160769 (9.3487e-05) | 1.039 | 7 | 4382 | 7535 |  |
| M5 scan, 76 tiles, beta 0.25: width W2 | 1.12844 (0.000830692) | 1.12844 (0.000832686) | 1.002 | 7 | 4382 | 7535 |  |
| M5 scan, 76 tiles, beta 0.25: flippable places per tile | 0.318004 (0.000228945) | 0.318004 (0.000228945) | 1.000 | 7 | 4382 | 7535 |  |
| M5 scan, 76 tiles, beta 0.25: mean index | 2.50033 (0.000624442) | 2.50033 (0.000624442) | 1.000 | 7 |  | 7535 | slow time not given |
| M5 scan, 76 tiles, beta 0.25: power of wave 1 | 189.626 (1.00282) | 189.626 (1.01469) | 1.012 | 7 | 4382 | 7535 |  |
| M5 scan, 76 tiles, beta 0.25: power of wave 2 | 189.78 (0.99243) | 189.78 (1.00587) | 1.014 | 7 | 4382 | 7535 |  |
| M5 scan, 76 tiles, beta 0.25: power of wave 3 | 144.987 (0.781311) | 144.987 (0.781311) | 1.000 | 7 | 4382 | 7535 |  |
| M5 scan, 76 tiles, beta 0.25: power of wave 4 | 72.7525 (0.309999) | 72.7525 (0.313001) | 1.010 | 7 | 4382 | 7535 |  |
| M5 scan, 76 tiles, beta 0.25: power of wave 5 | 54.5325 (0.179949) | 54.5325 (0.18154) | 1.009 | 7 | 4382 | 7535 |  |
| M5 scan, 76 tiles, beta 0.25: power of wave 6 | 54.5791 (0.191384) | 54.5791 (0.191384) | 1.000 | 7 | 4382 | 7535 |  |
| M5 scan, 76 tiles, beta 0.5: energy per tile | 0.241919 (0.000389628) | 0.241919 (0.000389628) | 1.000 | 7 | 4968 | 9195 |  |
| M5 scan, 76 tiles, beta 0.5: specific heat | 0.0566904 (0.000321878) | 0.0566904 (0.000330209) | 1.026 | 7 | 4968 | 9195 |  |
| M5 scan, 76 tiles, beta 0.5: width W2 | 1.04113 (0.000859428) | 1.04113 (0.000859428) | 1.000 | 7 | 4968 | 9195 |  |
| M5 scan, 76 tiles, beta 0.5: flippable places per tile | 0.351873 (0.000206487) | 0.351873 (0.000206487) | 1.000 | 7 | 4968 | 9195 |  |
| M5 scan, 76 tiles, beta 0.5: mean index | 2.49998 (0.000347014) | 2.49998 (0.000350097) | 1.009 | 7 |  | 9195 | slow time not given |
| M5 scan, 76 tiles, beta 0.5: power of wave 1 | 143.992 (1.13345) | 143.992 (1.13345) | 1.000 | 7 | 4968 | 9195 |  |
| M5 scan, 76 tiles, beta 0.5: power of wave 2 | 143.493 (0.754197) | 143.493 (0.76092) | 1.009 | 7 | 4968 | 9195 |  |
| M5 scan, 76 tiles, beta 0.5: power of wave 3 | 106.906 (0.475988) | 106.906 (0.479919) | 1.008 | 7 | 4968 | 9195 |  |
| M5 scan, 76 tiles, beta 0.5: power of wave 4 | 61.3951 (0.256801) | 61.3951 (0.256801) | 1.000 | 7 | 4968 | 9195 |  |
| M5 scan, 76 tiles, beta 0.5: power of wave 5 | 46.0291 (0.143651) | 46.0291 (0.144544) | 1.006 | 7 | 4968 | 9195 |  |
| M5 scan, 76 tiles, beta 0.5: power of wave 6 | 46.1167 (0.147199) | 46.1167 (0.147659) | 1.003 | 7 | 4968 | 9195 |  |
| M5 scan, 76 tiles, beta 0.75: energy per tile | 0.189678 (0.000396391) | 0.189678 (0.000399155) | 1.007 | 7 | 2757 | 4464 |  |
| M5 scan, 76 tiles, beta 0.75: specific heat | 0.107856 (0.000856305) | 0.107856 (0.000894387) | 1.044 | 7 | 2757 | 4464 |  |
| M5 scan, 76 tiles, beta 0.75: width W2 | 0.975209 (0.000738929) | 0.975209 (0.00075029) | 1.015 | 7 | 2757 | 4464 |  |
| M5 scan, 76 tiles, beta 0.75: flippable places per tile | 0.383804 (0.000236483) | 0.383804 (0.0002381) | 1.007 | 7 | 2757 | 4464 |  |
| M5 scan, 76 tiles, beta 0.75: mean index | 2.49978 (0.000353015) | 2.49978 (0.000353398) | 1.001 | 7 |  | 4464 | slow time not given |
| M5 scan, 76 tiles, beta 0.75: power of wave 1 | 106.823 (0.79301) | 106.823 (0.808965) | 1.020 | 7 | 2757 | 4464 |  |
| M5 scan, 76 tiles, beta 0.75: power of wave 2 | 108.193 (0.81027) | 108.193 (0.823745) | 1.017 | 7 | 2757 | 4464 |  |
| M5 scan, 76 tiles, beta 0.75: power of wave 3 | 80.0661 (0.472983) | 80.0661 (0.479437) | 1.014 | 7 | 2757 | 4464 |  |
| M5 scan, 76 tiles, beta 0.75: power of wave 4 | 54.4669 (0.280288) | 54.4669 (0.281927) | 1.006 | 7 | 2757 | 4464 |  |
| M5 scan, 76 tiles, beta 0.75: power of wave 5 | 40.3896 (0.248794) | 40.3896 (0.248794) | 1.000 | 7 | 2757 | 4464 |  |
| M5 scan, 76 tiles, beta 0.75: power of wave 6 | 40.4665 (0.162034) | 40.4665 (0.16511) | 1.019 | 7 | 2757 | 4464 |  |
| M5 scan, 76 tiles, beta 1.0: energy per tile | 0.146416 (0.000257943) | 0.146416 (0.000258475) | 1.002 | 7 | 4830 | 8952 |  |
| M5 scan, 76 tiles, beta 1.0: specific heat | 0.156639 (0.000925749) | 0.156639 (0.000955846) | 1.033 | 7 | 4830 | 8952 |  |
| M5 scan, 76 tiles, beta 1.0: width W2 | 0.927537 (0.000507355) | 0.927537 (0.000507355) | 1.000 | 7 | 4830 | 8952 |  |
| M5 scan, 76 tiles, beta 1.0: flippable places per tile | 0.412298 (0.000176285) | 0.412298 (0.000177135) | 1.005 | 7 | 4830 | 8952 |  |
| M5 scan, 76 tiles, beta 1.0: mean index | 2.50006 (0.000274823) | 2.50006 (0.000274823) | 1.000 | 7 |  | 8952 | slow time not given |
| M5 scan, 76 tiles, beta 1.0: power of wave 1 | 81.5421 (0.525922) | 81.5421 (0.525922) | 1.000 | 7 | 4830 | 8952 |  |
| M5 scan, 76 tiles, beta 1.0: power of wave 2 | 81.057 (0.44436) | 81.057 (0.450307) | 1.013 | 7 | 4830 | 8952 |  |
| M5 scan, 76 tiles, beta 1.0: power of wave 3 | 61.5065 (0.233967) | 61.5065 (0.234887) | 1.004 | 7 | 4830 | 8952 |  |
| M5 scan, 76 tiles, beta 1.0: power of wave 4 | 50.362 (0.189281) | 50.362 (0.191192) | 1.010 | 7 | 4830 | 8952 |  |
| M5 scan, 76 tiles, beta 1.0: power of wave 5 | 36.5639 (0.09973) | 36.5639 (0.100557) | 1.008 | 7 | 4830 | 8952 |  |
| M5 scan, 76 tiles, beta 1.0: power of wave 6 | 36.4417 (0.11301) | 36.4417 (0.11301) | 1.000 | 7 | 4830 | 8952 |  |
| M5 scan, 76 tiles, beta 1.25: energy per tile | 0.111805 (0.000240964) | 0.111805 (0.000240964) | 1.000 | 7 | 4908 | 7412 |  |
| M5 scan, 76 tiles, beta 1.25: specific heat | 0.192557 (0.00126899) | 0.192557 (0.00131866) | 1.039 | 7 | 4908 | 7412 |  |
| M5 scan, 76 tiles, beta 1.25: width W2 | 0.894839 (0.000300443) | 0.894839 (0.000302185) | 1.006 | 7 | 4908 | 7412 |  |
| M5 scan, 76 tiles, beta 1.25: flippable places per tile | 0.437205 (0.00019195) | 0.437205 (0.00019195) | 1.000 | 7 | 4908 | 7412 |  |
| M5 scan, 76 tiles, beta 1.25: mean index | 2.50037 (0.000205631) | 2.50037 (0.000205771) | 1.001 | 7 |  | 7412 | slow time not given |
| M5 scan, 76 tiles, beta 1.25: power of wave 1 | 63.715 (0.408902) | 63.715 (0.408902) | 1.000 | 7 | 4908 | 7412 |  |
| M5 scan, 76 tiles, beta 1.25: power of wave 2 | 63.5758 (0.319949) | 63.5758 (0.32426) | 1.013 | 7 | 4908 | 7412 |  |
| M5 scan, 76 tiles, beta 1.25: power of wave 3 | 49.5393 (0.164888) | 49.5393 (0.167204) | 1.014 | 7 | 4908 | 7412 |  |
| M5 scan, 76 tiles, beta 1.25: power of wave 4 | 48.9834 (0.269339) | 48.9834 (0.269339) | 1.000 | 7 | 4908 | 7412 |  |
| M5 scan, 76 tiles, beta 1.25: power of wave 5 | 33.4432 (0.115165) | 33.4432 (0.115165) | 1.000 | 7 | 4908 | 7412 |  |
| M5 scan, 76 tiles, beta 1.25: power of wave 6 | 33.3736 (0.080884) | 33.3736 (0.0810162) | 1.002 | 7 | 4908 | 7412 |  |
| M5 scan, 76 tiles, beta 1.5: energy per tile | 0.0846891 (0.000265553) | 0.0846891 (0.000268202) | 1.010 | 7 | 2710 | 4395 |  |
| M5 scan, 76 tiles, beta 1.5: specific heat | 0.207833 (0.00172156) | 0.207833 (0.00178993) | 1.040 | 7 | 2710 | 4395 |  |
| M5 scan, 76 tiles, beta 1.5: width W2 | 0.871985 (0.00035733) | 0.871985 (0.00035733) | 1.000 | 7 | 2710 | 4395 |  |
| M5 scan, 76 tiles, beta 1.5: flippable places per tile | 0.457795 (0.000203952) | 0.457795 (0.000204501) | 1.003 | 7 | 2710 | 4395 |  |
| M5 scan, 76 tiles, beta 1.5: mean index | 2.50022 (0.000295178) | 2.50022 (0.000295178) | 1.000 | 7 |  | 4395 | slow time not given |
| M5 scan, 76 tiles, beta 1.5: power of wave 1 | 51.563 (0.346686) | 51.563 (0.376599) | 1.086 | 7 | 2710 | 4395 |  |
| M5 scan, 76 tiles, beta 1.5: power of wave 2 | 51.8069 (0.710872) | 51.8069 (0.710872) | 1.000 | 7 | 2710 | 4395 |  |
| M5 scan, 76 tiles, beta 1.5: power of wave 3 | 41.3536 (0.163809) | 41.3536 (0.166459) | 1.016 | 7 | 2710 | 4395 |  |
| M5 scan, 76 tiles, beta 1.5: power of wave 4 | 48.5366 (0.222833) | 48.5366 (0.224604) | 1.008 | 7 | 2710 | 4395 |  |
| M5 scan, 76 tiles, beta 1.5: power of wave 5 | 31.0867 (0.0836412) | 31.0867 (0.0839148) | 1.003 | 7 | 2710 | 4395 |  |
| M5 scan, 76 tiles, beta 1.5: power of wave 6 | 31.2173 (0.0978022) | 31.2173 (0.0978022) | 1.000 | 7 | 2710 | 4395 |  |
| M5 scan, 76 tiles, beta 1.75: energy per tile | 0.0653398 (0.000191561) | 0.0653398 (0.000191561) | 1.000 | 7 | 4142 | 8874 |  |
| M5 scan, 76 tiles, beta 1.75: specific heat | 0.20165 (0.00155432) | 0.20165 (0.00156039) | 1.004 | 7 | 4142 | 8874 |  |
| M5 scan, 76 tiles, beta 1.75: width W2 | 0.857429 (0.000191514) | 0.857429 (0.00019229) | 1.004 | 7 | 4142 | 8874 |  |
| M5 scan, 76 tiles, beta 1.75: flippable places per tile | 0.473373 (0.000148905) | 0.473373 (0.000148905) | 1.000 | 7 | 4142 | 8874 |  |
| M5 scan, 76 tiles, beta 1.75: mean index | 2.50009 (0.000189817) | 2.50009 (0.000190256) | 1.002 | 7 |  | 8874 | slow time not given |
| M5 scan, 76 tiles, beta 1.75: power of wave 1 | 44.2655 (0.235272) | 44.2655 (0.235272) | 1.000 | 7 | 4142 | 8874 |  |
| M5 scan, 76 tiles, beta 1.75: power of wave 2 | 44.4175 (0.218637) | 44.4175 (0.231407) | 1.058 | 7 | 4142 | 8874 |  |
| M5 scan, 76 tiles, beta 1.75: power of wave 3 | 36.5292 (0.111649) | 36.5292 (0.111649) | 1.000 | 7 | 4142 | 8874 |  |
| M5 scan, 76 tiles, beta 1.75: power of wave 4 | 48.4944 (0.228304) | 48.4944 (0.228304) | 1.000 | 7 | 4142 | 8874 |  |
| M5 scan, 76 tiles, beta 1.75: power of wave 5 | 29.4935 (0.0522109) | 29.4935 (0.0524993) | 1.006 | 7 | 4142 | 8874 |  |
| M5 scan, 76 tiles, beta 1.75: power of wave 6 | 29.608 (0.0522779) | 29.608 (0.052351) | 1.001 | 7 | 4142 | 8874 |  |
| M5 scan, 76 tiles, beta 2.0: energy per tile | 0.0516266 (0.000139159) | 0.0516266 (0.000139919) | 1.005 | 7 | 2556 | 7922 |  |
| M5 scan, 76 tiles, beta 2.0: specific heat | 0.181878 (0.00127089) | 0.181878 (0.00131728) | 1.037 | 7 | 2556 | 7922 |  |
| M5 scan, 76 tiles, beta 2.0: width W2 | 0.847452 (0.000141687) | 0.847452 (0.00014714) | 1.038 | 7 | 2556 | 7922 |  |
| M5 scan, 76 tiles, beta 2.0: flippable places per tile | 0.484719 (0.000126948) | 0.484719 (0.000127883) | 1.007 | 7 | 2556 | 7922 |  |
| M5 scan, 76 tiles, beta 2.0: mean index | 2.49997 (0.000212307) | 2.49997 (0.000213851) | 1.007 | 7 |  | 7922 | slow time not given |
| M5 scan, 76 tiles, beta 2.0: power of wave 1 | 39.3705 (0.140669) | 39.3705 (0.148024) | 1.052 | 7 | 2556 | 7922 |  |
| M5 scan, 76 tiles, beta 2.0: power of wave 2 | 39.5598 (0.162816) | 39.5598 (0.173934) | 1.068 | 7 | 2556 | 7922 |  |
| M5 scan, 76 tiles, beta 2.0: power of wave 3 | 33.0797 (0.0717619) | 33.0797 (0.0718333) | 1.001 | 7 | 2556 | 7922 |  |
| M5 scan, 76 tiles, beta 2.0: power of wave 4 | 48.6412 (0.173168) | 48.6412 (0.173168) | 1.000 | 7 | 2556 | 7922 |  |
| M5 scan, 76 tiles, beta 2.0: power of wave 5 | 28.2611 (0.0417441) | 28.2611 (0.0418196) | 1.002 | 7 | 2556 | 7922 |  |
| M5 scan, 76 tiles, beta 2.0: power of wave 6 | 28.3035 (0.0414802) | 28.3035 (0.0415742) | 1.002 | 7 | 2556 | 7922 |  |
| M5 scan, 76 tiles, beta 2.25: energy per tile | 0.0423615 (0.000112371) | 0.0423615 (0.00011249) | 1.001 | 7 | 4553 | 8730 |  |
| M5 scan, 76 tiles, beta 2.25: specific heat | 0.150554 (0.00117108) | 0.150554 (0.00121655) | 1.039 | 7 | 4553 | 8730 |  |
| M5 scan, 76 tiles, beta 2.25: width W2 | 0.841371 (0.000119067) | 0.841371 (0.000126488) | 1.062 | 7 | 4553 | 8730 |  |
| M5 scan, 76 tiles, beta 2.25: flippable places per tile | 0.492444 (0.000109837) | 0.492444 (0.000110005) | 1.002 | 7 | 4553 | 8730 |  |
| M5 scan, 76 tiles, beta 2.25: mean index | 2.49999 (0.00028876) | 2.49999 (0.00028876) | 1.000 | 7 |  | 8730 | slow time not given |
| M5 scan, 76 tiles, beta 2.25: power of wave 1 | 36.5089 (0.129865) | 36.5089 (0.14095) | 1.085 | 7 | 4553 | 8730 |  |
| M5 scan, 76 tiles, beta 2.25: power of wave 2 | 36.6242 (0.159337) | 36.6242 (0.159337) | 1.000 | 7 | 4553 | 8730 |  |
| M5 scan, 76 tiles, beta 2.25: power of wave 3 | 31.1001 (0.0797023) | 31.1001 (0.0797023) | 1.000 | 7 | 4553 | 8730 |  |
| M5 scan, 76 tiles, beta 2.25: power of wave 4 | 49.1185 (0.111346) | 49.1185 (0.111346) | 1.000 | 7 | 4553 | 8730 |  |
| M5 scan, 76 tiles, beta 2.25: power of wave 5 | 27.5243 (0.0334629) | 27.5243 (0.0335075) | 1.001 | 7 | 4553 | 8730 |  |
| M5 scan, 76 tiles, beta 2.25: power of wave 6 | 27.4742 (0.0343061) | 27.4742 (0.0343829) | 1.002 | 7 | 4553 | 8730 |  |
| M5 scan, 76 tiles, beta 2.5: energy per tile | 0.0362112 (0.000120893) | 0.0362112 (0.000121855) | 1.008 | 7 | 3647 | 4186 |  |
| M5 scan, 76 tiles, beta 2.5: specific heat | 0.117319 (0.00148917) | 0.117319 (0.00158451) | 1.064 | 7 | 3647 | 4186 |  |
| M5 scan, 76 tiles, beta 2.5: width W2 | 0.837069 (0.000134046) | 0.837069 (0.000134046) | 1.000 | 7 | 3647 | 4186 |  |
| M5 scan, 76 tiles, beta 2.5: flippable places per tile | 0.497727 (0.000124396) | 0.497727 (0.000124925) | 1.004 | 7 | 3647 | 4186 |  |
| M5 scan, 76 tiles, beta 2.5: mean index | 2.50028 (0.000422314) | 2.50028 (0.000425929) | 1.009 | 7 |  | 4186 | slow time not given, no plateau |
| M5 scan, 76 tiles, beta 2.5: power of wave 1 | 34.2876 (0.120918) | 34.2876 (0.122341) | 1.012 | 7 | 3647 | 4186 |  |
| M5 scan, 76 tiles, beta 2.5: power of wave 2 | 34.3201 (0.182009) | 34.3201 (0.182009) | 1.000 | 7 | 3647 | 4186 |  |
| M5 scan, 76 tiles, beta 2.5: power of wave 3 | 29.9963 (0.0819354) | 29.9963 (0.0819354) | 1.000 | 7 | 3647 | 4186 |  |
| M5 scan, 76 tiles, beta 2.5: power of wave 4 | 49.3274 (0.114677) | 49.3274 (0.115731) | 1.009 | 7 | 3647 | 4186 |  |
| M5 scan, 76 tiles, beta 2.5: power of wave 5 | 26.9372 (0.0346716) | 26.9372 (0.0349942) | 1.009 | 7 | 3647 | 4186 |  |
| M5 scan, 76 tiles, beta 2.5: power of wave 6 | 26.9082 (0.0325071) | 26.9082 (0.0326778) | 1.005 | 7 | 3647 | 4186 |  |
| M5 scan, 76 tiles, beta 3.0: energy per tile | 0.0300408 (8.1059e-05) | 0.0300408 (8.45607e-05) | 1.043 | 7 | 3682 | 4290 |  |
| M5 scan, 76 tiles, beta 3.0: specific heat | 0.0660321 (0.0014069) | 0.0660321 (0.00147797) | 1.051 | 7 | 3682 | 4290 |  |
| M5 scan, 76 tiles, beta 3.0: width W2 | 0.833267 (7.86548e-05) | 0.833267 (8.03981e-05) | 1.022 | 7 | 3682 | 4290 |  |
| M5 scan, 76 tiles, beta 3.0: flippable places per tile | 0.502912 (9.3778e-05) | 0.502912 (9.413e-05) | 1.004 | 7 | 3682 | 4290 |  |
| M5 scan, 76 tiles, beta 3.0: mean index | 2.50009 (0.000692288) | 2.50009 (0.000720767) | 1.041 | 7 | 97 | 4290 | short, no plateau |
| M5 scan, 76 tiles, beta 3.0: power of wave 1 | 32.5531 (0.0879714) | 32.5531 (0.0891556) | 1.013 | 7 | 3682 | 4290 |  |
| M5 scan, 76 tiles, beta 3.0: power of wave 2 | 32.7178 (0.0946462) | 32.7178 (0.097262) | 1.028 | 7 | 3682 | 4290 |  |
| M5 scan, 76 tiles, beta 3.0: power of wave 3 | 28.6438 (0.0558399) | 28.6438 (0.0560623) | 1.004 | 7 | 3682 | 4290 |  |
| M5 scan, 76 tiles, beta 3.0: power of wave 4 | 49.6544 (0.0888566) | 49.6544 (0.0897883) | 1.010 | 7 | 3682 | 4290 |  |
| M5 scan, 76 tiles, beta 3.0: power of wave 5 | 26.3825 (0.021147) | 26.3825 (0.0213155) | 1.008 | 7 | 3682 | 4290 |  |
| M5 scan, 76 tiles, beta 3.0: power of wave 6 | 26.3784 (0.0212084) | 26.3784 (0.021322) | 1.005 | 7 | 3682 | 4290 |  |
| M5 scan, 76 tiles, beta 3.5: energy per tile | 0.0277414 (4.84605e-05) | 0.0277414 (4.91945e-05) | 1.015 | 7 | 3219 | 4608 |  |
| M5 scan, 76 tiles, beta 3.5: specific heat | 0.0348676 (0.00115013) | 0.0348676 (0.00121518) | 1.057 | 7 | 3219 | 4608 |  |
| M5 scan, 76 tiles, beta 3.5: width W2 | 0.831739 (6.81997e-05) | 0.831739 (6.81997e-05) | 1.000 | 7 | 3219 | 4608 |  |
| M5 scan, 76 tiles, beta 3.5: flippable places per tile | 0.504989 (8.85295e-05) | 0.504989 (8.85295e-05) | 1.000 | 7 | 3219 | 4608 |  |
| M5 scan, 76 tiles, beta 3.5: mean index | 2.50165 (0.000926202) | 2.50165 (0.0010541) | 1.138 | 7 | 39 | 4608 | short, no plateau |
| M5 scan, 76 tiles, beta 3.5: power of wave 1 | 31.8921 (0.0859373) | 31.8921 (0.0859373) | 1.000 | 7 | 3219 | 4608 |  |
| M5 scan, 76 tiles, beta 3.5: power of wave 2 | 31.8985 (0.100405) | 31.8985 (0.100405) | 1.000 | 7 | 3219 | 4608 |  |
| M5 scan, 76 tiles, beta 3.5: power of wave 3 | 28.1851 (0.0510445) | 28.1851 (0.0514649) | 1.008 | 7 | 3219 | 4608 |  |
| M5 scan, 76 tiles, beta 3.5: power of wave 4 | 49.7876 (0.098147) | 49.7876 (0.098147) | 1.000 | 7 | 3219 | 4608 |  |
| M5 scan, 76 tiles, beta 3.5: power of wave 5 | 26.1369 (0.0207943) | 26.1369 (0.0207943) | 1.000 | 7 | 3219 | 4608 |  |
| M5 scan, 76 tiles, beta 3.5: power of wave 6 | 26.1438 (0.0236186) | 26.1438 (0.0236186) | 1.000 | 7 | 3219 | 4608 |  |
| M5 scan, 76 tiles, beta 4.0: energy per tile | 0.026874 (3.20568e-05) | 0.026874 (3.30777e-05) | 1.032 | 7 | 3175 | 3175 | rare |
| M5 scan, 76 tiles, beta 4.0: specific heat | 0.0178254 (0.000946957) | 0.0178254 (0.000997264) | 1.053 | 7 | 3175 | 3175 | rare, c short |
| M5 scan, 76 tiles, beta 4.0: width W2 | 0.831313 (5.05734e-05) | 0.831313 (5.09289e-05) | 1.007 | 7 | 3175 | 3175 |  |
| M5 scan, 76 tiles, beta 4.0: flippable places per tile | 0.505679 (7.63079e-05) | 0.505679 (7.63079e-05) | 1.000 | 7 | 3175 | 3175 |  |
| M5 scan, 76 tiles, beta 4.0: mean index | 2.50155 (0.00156653) | 2.50155 (0.00156653) | 1.000 | 7 | 15 | 3175 | short, no plateau |
| M5 scan, 76 tiles, beta 4.0: power of wave 1 | 31.7707 (0.067066) | 31.7707 (0.0681372) | 1.016 | 7 | 3175 | 3175 |  |
| M5 scan, 76 tiles, beta 4.0: power of wave 2 | 31.7774 (0.0663873) | 31.7774 (0.0673789) | 1.015 | 7 | 3175 | 3175 |  |
| M5 scan, 76 tiles, beta 4.0: power of wave 3 | 27.9369 (0.0479608) | 27.9369 (0.0481092) | 1.003 | 7 | 3175 | 3175 |  |
| M5 scan, 76 tiles, beta 4.0: power of wave 4 | 49.8787 (0.0736387) | 49.8787 (0.0736387) | 1.000 | 7 | 3175 | 3175 |  |
| M5 scan, 76 tiles, beta 4.0: power of wave 5 | 26.0719 (0.0117461) | 26.0719 (0.0117903) | 1.004 | 7 | 3175 | 3175 |  |
| M5 scan, 76 tiles, beta 4.0: power of wave 6 | 26.0677 (0.0187984) | 26.0677 (0.0187984) | 1.000 | 7 | 3175 | 3175 |  |
| M5 scan, 199 tiles, beta 0.0: energy per tile | 0.378829 (0.000207679) | 0.378829 (0.000207679) | 1.000 | 7 | 3005 | 8412 |  |
| M5 scan, 199 tiles, beta 0.0: specific heat | 0 (3.53553e-13) | 0 (none) |  | 7 | 3005 | 8412 | exact by its factor, no error bar |
| M5 scan, 199 tiles, beta 0.0: width W2 | 1.44134 (0.001258) | 1.44134 (0.001258) | 1.000 | 7 | 3005 | 8412 |  |
| M5 scan, 199 tiles, beta 0.0: flippable places per tile | 0.279468 (0.000105739) | 0.279468 (0.000106458) | 1.007 | 7 | 3005 | 8412 |  |
| M5 scan, 199 tiles, beta 0.0: mean index | 2.4995 (0.000248158) | 2.4995 (0.000248506) | 1.001 | 7 |  | 8412 | slow time not given |
| M5 scan, 199 tiles, beta 0.0: power of wave 1 | 1731.51 (9.9943) | 1731.51 (10.0631) | 1.007 | 7 | 3005 | 8412 |  |
| M5 scan, 199 tiles, beta 0.0: power of wave 2 | 1698.21 (10.3697) | 1698.21 (10.3697) | 1.000 | 7 | 3005 | 8412 |  |
| M5 scan, 199 tiles, beta 0.0: power of wave 3 | 1206.72 (6.04681) | 1206.72 (6.10493) | 1.010 | 7 | 3005 | 8412 |  |
| M5 scan, 199 tiles, beta 0.0: power of wave 4 | 664.136 (3.6519) | 664.136 (3.6519) | 1.000 | 7 | 3005 | 8412 |  |
| M5 scan, 199 tiles, beta 0.0: power of wave 5 | 450.307 (1.63378) | 450.307 (1.6395) | 1.004 | 7 | 3005 | 8412 |  |
| M5 scan, 199 tiles, beta 0.0: power of wave 6 | 449.576 (2.25821) | 449.576 (2.25821) | 1.000 | 7 | 3005 | 8412 |  |
| M5 scan, 199 tiles, beta 0.25: energy per tile | 0.311705 (0.000199529) | 0.311705 (0.000200106) | 1.003 | 7 | 2666 | 8303 |  |
| M5 scan, 199 tiles, beta 0.25: specific heat | 0.0160683 (0.000134931) | 0.0160683 (0.000134931) | 1.000 | 7 | 2666 | 8303 |  |
| M5 scan, 199 tiles, beta 0.25: width W2 | 1.28356 (0.000990431) | 1.28356 (0.000993113) | 1.003 | 7 | 2666 | 8303 |  |
| M5 scan, 199 tiles, beta 0.25: flippable places per tile | 0.313849 (0.000113669) | 0.313849 (0.000114117) | 1.004 | 7 | 2666 | 8303 |  |
| M5 scan, 199 tiles, beta 0.25: mean index | 2.50016 (0.000268631) | 2.50016 (0.000268631) | 1.000 | 7 |  | 8303 | slow time not given |
| M5 scan, 199 tiles, beta 0.25: power of wave 1 | 1299.34 (8.71204) | 1299.34 (8.77436) | 1.007 | 7 | 2666 | 8303 |  |
| M5 scan, 199 tiles, beta 0.25: power of wave 2 | 1285.28 (8.39311) | 1285.28 (8.45279) | 1.007 | 7 | 2666 | 8303 |  |
| M5 scan, 199 tiles, beta 0.25: power of wave 3 | 926.168 (5.16544) | 926.168 (5.21423) | 1.009 | 7 | 2666 | 8303 |  |
| M5 scan, 199 tiles, beta 0.25: power of wave 4 | 503.037 (2.27183) | 503.037 (2.29228) | 1.009 | 7 | 2666 | 8303 |  |
| M5 scan, 199 tiles, beta 0.25: power of wave 5 | 348.154 (1.36051) | 348.154 (1.36313) | 1.002 | 7 | 2666 | 8303 |  |
| M5 scan, 199 tiles, beta 0.25: power of wave 6 | 350.592 (1.3622) | 350.592 (1.36768) | 1.004 | 7 | 2666 | 8303 |  |
| M5 scan, 199 tiles, beta 0.5: energy per tile | 0.251391 (0.000191623) | 0.251391 (0.000192352) | 1.004 | 7 | 3303 | 8216 |  |
| M5 scan, 199 tiles, beta 0.5: specific heat | 0.0572339 (0.000325298) | 0.0572339 (0.000331036) | 1.018 | 7 | 3303 | 8216 |  |
| M5 scan, 199 tiles, beta 0.5: width W2 | 1.15985 (0.000831202) | 1.15985 (0.000831202) | 1.000 | 7 | 3303 | 8216 |  |
| M5 scan, 199 tiles, beta 0.5: flippable places per tile | 0.347332 (0.000112526) | 0.347332 (0.000112875) | 1.003 | 7 | 3303 | 8216 |  |
| M5 scan, 199 tiles, beta 0.5: mean index | 2.5003 (0.00024726) | 2.5003 (0.00024726) | 1.000 | 7 |  | 8216 | slow time not given |
| M5 scan, 199 tiles, beta 0.5: power of wave 1 | 965.953 (5.85484) | 965.953 (5.89516) | 1.007 | 7 | 3303 | 8216 |  |
| M5 scan, 199 tiles, beta 0.5: power of wave 2 | 962.161 (5.94666) | 962.161 (6.01965) | 1.012 | 7 | 3303 | 8216 |  |
| M5 scan, 199 tiles, beta 0.5: power of wave 3 | 695.045 (4.44203) | 695.045 (4.44203) | 1.000 | 7 | 3303 | 8216 |  |
| M5 scan, 199 tiles, beta 0.5: power of wave 4 | 385.196 (1.74714) | 385.196 (1.76893) | 1.012 | 7 | 3303 | 8216 |  |
| M5 scan, 199 tiles, beta 0.5: power of wave 5 | 270.191 (0.986799) | 270.191 (0.991087) | 1.004 | 7 | 3303 | 8216 |  |
| M5 scan, 199 tiles, beta 0.5: power of wave 6 | 270.895 (1.01099) | 270.895 (1.01782) | 1.007 | 7 | 3303 | 8216 |  |
| M5 scan, 199 tiles, beta 0.75: energy per tile | 0.198507 (0.000197099) | 0.198507 (0.000197099) | 1.000 | 7 | 3513 | 7239 |  |
| M5 scan, 199 tiles, beta 0.75: specific heat | 0.109802 (0.000669881) | 0.109802 (0.000669881) | 1.000 | 7 | 3513 | 7239 |  |
| M5 scan, 199 tiles, beta 0.75: width W2 | 1.06268 (0.000588005) | 1.06268 (0.000588005) | 1.000 | 7 | 3513 | 7239 |  |
| M5 scan, 199 tiles, beta 0.75: flippable places per tile | 0.378908 (0.000111712) | 0.378908 (0.000112554) | 1.008 | 7 | 3513 | 7239 |  |
| M5 scan, 199 tiles, beta 0.75: mean index | 2.49969 (0.000166491) | 2.49969 (0.000167283) | 1.005 | 7 |  | 7239 | slow time not given |
| M5 scan, 199 tiles, beta 0.75: power of wave 1 | 702.123 (4.06419) | 702.123 (4.08216) | 1.004 | 7 | 3513 | 7239 |  |
| M5 scan, 199 tiles, beta 0.75: power of wave 2 | 704.744 (4.71261) | 704.744 (4.71261) | 1.000 | 7 | 3513 | 7239 |  |
| M5 scan, 199 tiles, beta 0.75: power of wave 3 | 509.443 (2.60801) | 509.443 (2.62706) | 1.007 | 7 | 3513 | 7239 |  |
| M5 scan, 199 tiles, beta 0.75: power of wave 4 | 291.66 (1.22816) | 291.66 (1.23436) | 1.005 | 7 | 3513 | 7239 |  |
| M5 scan, 199 tiles, beta 0.75: power of wave 5 | 208.86 (0.756879) | 208.86 (0.758911) | 1.003 | 7 | 3513 | 7239 |  |
| M5 scan, 199 tiles, beta 0.75: power of wave 6 | 208.921 (1.12472) | 208.921 (1.12472) | 1.000 | 7 | 3513 | 7239 |  |
| M5 scan, 199 tiles, beta 1.0: energy per tile | 0.153741 (0.000187216) | 0.153741 (0.000188896) | 1.009 | 7 | 2638 | 5074 |  |
| M5 scan, 199 tiles, beta 1.0: specific heat | 0.162193 (0.00101737) | 0.162193 (0.00104531) | 1.027 | 7 | 2638 | 5074 |  |
| M5 scan, 199 tiles, beta 1.0: width W2 | 0.99091 (0.000525065) | 0.99091 (0.000527817) | 1.005 | 7 | 2638 | 5074 |  |
| M5 scan, 199 tiles, beta 1.0: flippable places per tile | 0.40796 (0.000125353) | 0.40796 (0.000125931) | 1.005 | 7 | 2638 | 5074 |  |
| M5 scan, 199 tiles, beta 1.0: mean index | 2.5001 (0.000149048) | 2.5001 (0.000149282) | 1.002 | 7 |  | 5074 | slow time not given |
| M5 scan, 199 tiles, beta 1.0: power of wave 1 | 512.543 (3.68084) | 512.543 (3.73667) | 1.015 | 7 | 2638 | 5074 |  |
| M5 scan, 199 tiles, beta 1.0: power of wave 2 | 509.689 (3.91007) | 509.689 (3.91007) | 1.000 | 7 | 2638 | 5074 |  |
| M5 scan, 199 tiles, beta 1.0: power of wave 3 | 373.919 (2.3494) | 373.919 (2.3494) | 1.000 | 7 | 2638 | 5074 |  |
| M5 scan, 199 tiles, beta 1.0: power of wave 4 | 221.38 (1.06466) | 221.38 (1.09037) | 1.024 | 7 | 2638 | 5074 |  |
| M5 scan, 199 tiles, beta 1.0: power of wave 5 | 164.242 (0.701604) | 164.242 (0.701604) | 1.000 | 7 | 2638 | 5074 |  |
| M5 scan, 199 tiles, beta 1.0: power of wave 6 | 165.229 (0.744824) | 165.229 (0.744824) | 1.000 | 7 | 2638 | 5074 |  |
| M5 scan, 199 tiles, beta 1.25: energy per tile | 0.116738 (0.000180093) | 0.116738 (0.00018437) | 1.024 | 7 | 2960 | 5268 |  |
| M5 scan, 199 tiles, beta 1.25: specific heat | 0.20879 (0.00132939) | 0.20879 (0.00136126) | 1.024 | 7 | 2960 | 5268 |  |
| M5 scan, 199 tiles, beta 1.25: width W2 | 0.939564 (0.000462459) | 0.939564 (0.000462459) | 1.000 | 7 | 2960 | 5268 |  |
| M5 scan, 199 tiles, beta 1.25: flippable places per tile | 0.433951 (0.000131801) | 0.433951 (0.000134342) | 1.019 | 7 | 2960 | 5268 |  |
| M5 scan, 199 tiles, beta 1.25: mean index | 2.50005 (0.00013237) | 2.50005 (0.000133083) | 1.005 | 7 |  | 5268 | slow time not given |
| M5 scan, 199 tiles, beta 1.25: power of wave 1 | 369 (2.86181) | 369 (2.86181) | 1.000 | 7 | 2960 | 5268 |  |
| M5 scan, 199 tiles, beta 1.25: power of wave 2 | 373.588 (3.01737) | 373.588 (3.01737) | 1.000 | 7 | 2960 | 5268 |  |
| M5 scan, 199 tiles, beta 1.25: power of wave 3 | 272.218 (1.7059) | 272.218 (1.7059) | 1.000 | 7 | 2960 | 5268 |  |
| M5 scan, 199 tiles, beta 1.25: power of wave 4 | 182.297 (0.900566) | 182.297 (0.909836) | 1.010 | 7 | 2960 | 5268 |  |
| M5 scan, 199 tiles, beta 1.25: power of wave 5 | 136.82 (0.560359) | 136.82 (0.560359) | 1.000 | 7 | 2960 | 5268 |  |
| M5 scan, 199 tiles, beta 1.25: power of wave 6 | 135.999 (0.518521) | 135.999 (0.520906) | 1.005 | 7 | 2960 | 5268 |  |
| M5 scan, 199 tiles, beta 1.5: energy per tile | 0.086816 (0.000176979) | 0.086816 (0.000176979) | 1.000 | 7 | 2792 | 7374 |  |
| M5 scan, 199 tiles, beta 1.5: specific heat | 0.240289 (0.00153798) | 0.240289 (0.00153798) | 1.000 | 7 | 2792 | 7374 |  |
| M5 scan, 199 tiles, beta 1.5: width W2 | 0.903478 (0.000287839) | 0.903478 (0.000287839) | 1.000 | 7 | 2792 | 7374 |  |
| M5 scan, 199 tiles, beta 1.5: flippable places per tile | 0.456587 (0.00014644) | 0.456587 (0.00014644) | 1.000 | 7 | 2792 | 7374 |  |
| M5 scan, 199 tiles, beta 1.5: mean index | 2.49985 (0.000104755) | 2.49985 (0.000104826) | 1.001 | 7 |  | 7374 | slow time not given |
| M5 scan, 199 tiles, beta 1.5: power of wave 1 | 272.071 (1.72306) | 272.071 (1.73648) | 1.008 | 7 | 2792 | 7374 |  |
| M5 scan, 199 tiles, beta 1.5: power of wave 2 | 272.807 (1.64768) | 272.807 (1.65499) | 1.004 | 7 | 2792 | 7374 |  |
| M5 scan, 199 tiles, beta 1.5: power of wave 3 | 201.378 (1.22144) | 201.378 (1.22144) | 1.000 | 7 | 2792 | 7374 |  |
| M5 scan, 199 tiles, beta 1.5: power of wave 4 | 160.615 (0.674696) | 160.615 (0.674696) | 1.000 | 7 | 2792 | 7374 |  |
| M5 scan, 199 tiles, beta 1.5: power of wave 5 | 118.57 (0.373092) | 118.57 (0.373092) | 1.000 | 7 | 2792 | 7374 |  |
| M5 scan, 199 tiles, beta 1.5: power of wave 6 | 118.372 (0.457087) | 118.372 (0.457087) | 1.000 | 7 | 2792 | 7374 |  |
| M5 scan, 199 tiles, beta 1.75: energy per tile | 0.0636698 (0.000147793) | 0.0636698 (0.00015013) | 1.016 | 7 | 3410 | 5608 |  |
| M5 scan, 199 tiles, beta 1.75: specific heat | 0.246842 (0.00171342) | 0.246842 (0.00172441) | 1.006 | 7 | 3410 | 5608 |  |
| M5 scan, 199 tiles, beta 1.75: width W2 | 0.879244 (0.000326749) | 0.879244 (0.000326749) | 1.000 | 7 | 3410 | 5608 |  |
| M5 scan, 199 tiles, beta 1.75: flippable places per tile | 0.474792 (0.000119604) | 0.474792 (0.000120673) | 1.009 | 7 | 3410 | 5608 |  |
| M5 scan, 199 tiles, beta 1.75: mean index | 2.4999 (0.000148826) | 2.4999 (0.000148826) | 1.000 | 7 |  | 5608 | slow time not given |
| M5 scan, 199 tiles, beta 1.75: power of wave 1 | 204.709 (1.56858) | 204.709 (1.62005) | 1.033 | 7 | 3410 | 5608 |  |
| M5 scan, 199 tiles, beta 1.75: power of wave 2 | 208.148 (2.64926) | 208.148 (2.64926) | 1.000 | 7 | 3410 | 5608 |  |
| M5 scan, 199 tiles, beta 1.75: power of wave 3 | 155.602 (0.797621) | 155.602 (0.801136) | 1.004 | 7 | 3410 | 5608 |  |
| M5 scan, 199 tiles, beta 1.75: power of wave 4 | 150.279 (0.804377) | 150.279 (0.813692) | 1.012 | 7 | 3410 | 5608 |  |
| M5 scan, 199 tiles, beta 1.75: power of wave 5 | 108.126 (0.353785) | 108.126 (0.355395) | 1.005 | 7 | 3410 | 5608 |  |
| M5 scan, 199 tiles, beta 1.75: power of wave 6 | 107.658 (0.362877) | 107.658 (0.369124) | 1.017 | 7 | 3410 | 5608 |  |
| M5 scan, 199 tiles, beta 2.0: energy per tile | 0.045872 (0.000106017) | 0.045872 (0.000106271) | 1.002 | 7 | 2610 | 6489 |  |
| M5 scan, 199 tiles, beta 2.0: specific heat | 0.237299 (0.00141918) | 0.237299 (0.00146545) | 1.033 | 7 | 2610 | 6489 |  |
| M5 scan, 199 tiles, beta 2.0: width W2 | 0.862633 (0.000150277) | 0.862633 (0.000150708) | 1.003 | 7 | 2610 | 6489 |  |
| M5 scan, 199 tiles, beta 2.0: flippable places per tile | 0.489279 (9.2912e-05) | 0.489279 (9.2912e-05) | 1.000 | 7 | 2610 | 6489 |  |
| M5 scan, 199 tiles, beta 2.0: mean index | 2.49987 (0.000101077) | 2.49987 (0.0001013) | 1.002 | 7 |  | 6489 | slow time not given |
| M5 scan, 199 tiles, beta 2.0: power of wave 1 | 161.105 (0.996746) | 161.105 (1.01244) | 1.016 | 7 | 2610 | 6489 |  |
| M5 scan, 199 tiles, beta 2.0: power of wave 2 | 160.558 (0.980857) | 160.558 (0.990615) | 1.010 | 7 | 2610 | 6489 |  |
| M5 scan, 199 tiles, beta 2.0: power of wave 3 | 124.47 (0.473597) | 124.47 (0.476305) | 1.006 | 7 | 2610 | 6489 |  |
| M5 scan, 199 tiles, beta 2.0: power of wave 4 | 148.81 (0.764124) | 148.81 (0.764124) | 1.000 | 7 | 2610 | 6489 |  |
| M5 scan, 199 tiles, beta 2.0: power of wave 5 | 101.398 (0.245602) | 101.398 (0.246217) | 1.003 | 7 | 2610 | 6489 |  |
| M5 scan, 199 tiles, beta 2.0: power of wave 6 | 102.057 (0.266164) | 102.057 (0.266164) | 1.000 | 7 | 2610 | 6489 |  |
| M5 scan, 199 tiles, beta 2.25: energy per tile | 0.0333683 (9.35318e-05) | 0.0333683 (9.35318e-05) | 1.000 | 7 | 2967 | 7387 |  |
| M5 scan, 199 tiles, beta 2.25: specific heat | 0.205243 (0.00264097) | 0.205243 (0.00264097) | 1.000 | 7 | 2967 | 7387 |  |
| M5 scan, 199 tiles, beta 2.25: width W2 | 0.851735 (0.000134796) | 0.851735 (0.000134796) | 1.000 | 7 | 2967 | 7387 |  |
| M5 scan, 199 tiles, beta 2.25: flippable places per tile | 0.49968 (9.66163e-05) | 0.49968 (9.66163e-05) | 1.000 | 7 | 2967 | 7387 |  |
| M5 scan, 199 tiles, beta 2.25: mean index | 2.5001 (0.000143093) | 2.5001 (0.000143093) | 1.000 | 7 |  | 7387 | slow time not given |
| M5 scan, 199 tiles, beta 2.25: power of wave 1 | 130.228 (1.09459) | 130.228 (1.09459) | 1.000 | 7 | 2967 | 7387 |  |
| M5 scan, 199 tiles, beta 2.25: power of wave 2 | 130.772 (0.854644) | 130.772 (0.854644) | 1.000 | 7 | 2967 | 7387 |  |
| M5 scan, 199 tiles, beta 2.25: power of wave 3 | 104.847 (0.341925) | 104.847 (0.343209) | 1.004 | 7 | 2967 | 7387 |  |
| M5 scan, 199 tiles, beta 2.25: power of wave 4 | 150.929 (0.566488) | 150.929 (0.579469) | 1.023 | 7 | 2967 | 7387 |  |
| M5 scan, 199 tiles, beta 2.25: power of wave 5 | 97.3327 (0.198903) | 97.3327 (0.198903) | 1.000 | 7 | 2967 | 7387 |  |
| M5 scan, 199 tiles, beta 2.25: power of wave 6 | 97.7715 (0.195702) | 97.7715 (0.196394) | 1.004 | 7 | 2967 | 7387 |  |
| M5 scan, 199 tiles, beta 2.5: energy per tile | 0.0249707 (4.93773e-05) | 0.0249707 (4.9489e-05) | 1.002 | 7 | 2608 | 14476 |  |
| M5 scan, 199 tiles, beta 2.5: specific heat | 0.169822 (0.00105727) | 0.169822 (0.00107898) | 1.021 | 7 | 2608 | 14476 |  |
| M5 scan, 199 tiles, beta 2.5: width W2 | 0.845051 (7.19292e-05) | 0.845051 (7.19292e-05) | 1.000 | 7 | 2608 | 14476 |  |
| M5 scan, 199 tiles, beta 2.5: flippable places per tile | 0.506767 (4.7655e-05) | 0.506767 (4.7655e-05) | 1.000 | 7 | 2608 | 14476 |  |
| M5 scan, 199 tiles, beta 2.5: mean index | 2.50008 (8.2303e-05) | 2.50008 (8.32709e-05) | 1.012 | 7 |  | 14476 | slow time not given |
| M5 scan, 199 tiles, beta 2.5: power of wave 1 | 112.827 (0.603276) | 112.827 (0.603276) | 1.000 | 7 | 2608 | 14476 |  |
| M5 scan, 199 tiles, beta 2.5: power of wave 2 | 112.432 (0.396974) | 112.432 (0.407937) | 1.028 | 7 | 2608 | 14476 |  |
| M5 scan, 199 tiles, beta 2.5: power of wave 3 | 93.403 (0.197949) | 93.403 (0.197949) | 1.000 | 7 | 2608 | 14476 |  |
| M5 scan, 199 tiles, beta 2.5: power of wave 4 | 153.832 (0.307919) | 153.832 (0.308738) | 1.003 | 7 | 2608 | 14476 |  |
| M5 scan, 199 tiles, beta 2.5: power of wave 5 | 94.9628 (0.129125) | 94.9628 (0.129125) | 1.000 | 7 | 2608 | 14476 |  |
| M5 scan, 199 tiles, beta 2.5: power of wave 6 | 94.9084 (0.114696) | 94.9084 (0.114964) | 1.002 | 7 | 2608 | 14476 |  |
| M5 scan, 199 tiles, beta 3.0: energy per tile | 0.0159401 (5.15588e-05) | 0.0159401 (5.28e-05) | 1.024 | 7 | 3083 | 5910 |  |
| M5 scan, 199 tiles, beta 3.0: specific heat | 0.103195 (0.00103414) | 0.103195 (0.00104) | 1.006 | 7 | 3083 | 5910 |  |
| M5 scan, 199 tiles, beta 3.0: width W2 | 0.838321 (5.8876e-05) | 0.838321 (6.79431e-05) | 1.154 | 7 | 3083 | 5910 |  |
| M5 scan, 199 tiles, beta 3.0: flippable places per tile | 0.514379 (4.61e-05) | 0.514379 (4.6852e-05) | 1.016 | 7 | 3083 | 5910 |  |
| M5 scan, 199 tiles, beta 3.0: mean index | 2.49992 (0.000151516) | 2.49992 (0.000166012) | 1.096 | 7 |  | 5910 | slow time not given |
| M5 scan, 199 tiles, beta 3.0: power of wave 1 | 95.5808 (0.607723) | 95.5808 (0.62749) | 1.033 | 7 | 3083 | 5910 |  |
| M5 scan, 199 tiles, beta 3.0: power of wave 2 | 94.5495 (0.459066) | 94.5495 (0.459066) | 1.000 | 7 | 3083 | 5910 |  |
| M5 scan, 199 tiles, beta 3.0: power of wave 3 | 82.2612 (0.185964) | 82.2612 (0.188604) | 1.014 | 7 | 3083 | 5910 |  |
| M5 scan, 199 tiles, beta 3.0: power of wave 4 | 157.866 (0.363984) | 157.866 (0.370115) | 1.017 | 7 | 3083 | 5910 |  |
| M5 scan, 199 tiles, beta 3.0: power of wave 5 | 92.0513 (0.0949771) | 92.0513 (0.0957613) | 1.008 | 7 | 3083 | 5910 |  |
| M5 scan, 199 tiles, beta 3.0: power of wave 6 | 91.8546 (0.0981654) | 91.8546 (0.0986361) | 1.005 | 7 | 3083 | 5910 |  |
| M5 scan, 199 tiles, beta 3.5: energy per tile | 0.0122536 (4.06509e-05) | 0.0122536 (4.33805e-05) | 1.067 | 7 | 2732 | 4004 |  |
| M5 scan, 199 tiles, beta 3.5: specific heat | 0.0530533 (0.00097001) | 0.0530533 (0.00104918) | 1.082 | 7 | 2732 | 4004 |  |
| M5 scan, 199 tiles, beta 3.5: width W2 | 0.835735 (4.20683e-05) | 0.835735 (4.69601e-05) | 1.116 | 7 | 2732 | 4004 |  |
| M5 scan, 199 tiles, beta 3.5: flippable places per tile | 0.517513 (3.60461e-05) | 0.517513 (3.63591e-05) | 1.009 | 7 | 2732 | 4004 |  |
| M5 scan, 199 tiles, beta 3.5: mean index | 2.49966 (0.000213465) | 2.49966 (0.000213465) | 1.000 | 7 |  | 4004 | slow time not given |
| M5 scan, 199 tiles, beta 3.5: power of wave 1 | 88.2975 (0.295997) | 88.2975 (0.302911) | 1.023 | 7 | 2732 | 4004 |  |
| M5 scan, 199 tiles, beta 3.5: power of wave 2 | 88.2239 (0.372101) | 88.2239 (0.448263) | 1.205 | 7 | 2732 | 4004 |  |
| M5 scan, 199 tiles, beta 3.5: power of wave 3 | 78.2298 (0.213408) | 78.2298 (0.213408) | 1.000 | 7 | 2732 | 4004 |  |
| M5 scan, 199 tiles, beta 3.5: power of wave 4 | 160.316 (0.397385) | 160.316 (0.397385) | 1.000 | 7 | 2732 | 4004 |  |
| M5 scan, 199 tiles, beta 3.5: power of wave 5 | 90.7734 (0.0802439) | 90.7734 (0.0802439) | 1.000 | 7 | 2732 | 4004 |  |
| M5 scan, 199 tiles, beta 3.5: power of wave 6 | 90.6593 (0.111131) | 90.6593 (0.111131) | 1.000 | 7 | 2732 | 4004 |  |
| M5 scan, 199 tiles, beta 4.0: energy per tile | 0.0108423 (1.8689e-05) | 0.0108423 (1.90227e-05) | 1.018 | 7 | 2869 | 6900 |  |
| M5 scan, 199 tiles, beta 4.0: specific heat | 0.0252843 (0.000619279) | 0.0252843 (0.000619279) | 1.000 | 7 | 2869 | 6900 |  |
| M5 scan, 199 tiles, beta 4.0: width W2 | 0.834758 (2.54494e-05) | 0.834758 (2.58178e-05) | 1.014 | 7 | 2869 | 6900 |  |
| M5 scan, 199 tiles, beta 4.0: flippable places per tile | 0.518652 (2.6982e-05) | 0.518652 (2.6982e-05) | 1.000 | 7 | 2869 | 6900 |  |
| M5 scan, 199 tiles, beta 4.0: mean index | 2.50008 (0.000214491) | 2.50008 (0.000214491) | 1.000 | 7 |  | 6900 | slow time not given, no plateau |
| M5 scan, 199 tiles, beta 4.0: power of wave 1 | 85.6732 (0.194404) | 85.6732 (0.200198) | 1.030 | 7 | 2869 | 6900 |  |
| M5 scan, 199 tiles, beta 4.0: power of wave 2 | 85.3608 (0.18939) | 85.3608 (0.191282) | 1.010 | 7 | 2869 | 6900 |  |
| M5 scan, 199 tiles, beta 4.0: power of wave 3 | 76.9381 (0.145041) | 76.9381 (0.145041) | 1.000 | 7 | 2869 | 6900 |  |
| M5 scan, 199 tiles, beta 4.0: power of wave 4 | 161.544 (0.164811) | 161.544 (0.171101) | 1.038 | 7 | 2869 | 6900 |  |
| M5 scan, 199 tiles, beta 4.0: power of wave 5 | 90.2699 (0.0418157) | 90.2699 (0.0420029) | 1.004 | 7 | 2869 | 6900 |  |
| M5 scan, 199 tiles, beta 4.0: power of wave 6 | 90.2763 (0.0504684) | 90.2763 (0.0504684) | 1.000 | 7 | 2869 | 6900 |  |
| M5 scan, 521 tiles, beta 0.0: energy per tile | 0.382145 (0.00015789) | 0.382145 (0.00015789) | 1.000 | 7 | 2606 | 9543 |  |
| M5 scan, 521 tiles, beta 0.0: specific heat | 0 (3.53553e-13) | 0 (none) |  | 7 | 2606 | 9543 | exact by its factor, no error bar |
| M5 scan, 521 tiles, beta 0.0: width W2 | 1.6442 (0.00134319) | 1.6442 (0.00134652) | 1.002 | 7 | 2606 | 9543 |  |
| M5 scan, 521 tiles, beta 0.0: flippable places per tile | 0.277873 (8.53067e-05) | 0.277873 (8.53067e-05) | 1.000 | 7 | 2606 | 9543 |  |
| M5 scan, 521 tiles, beta 0.0: mean index | 2.50014 (0.000146274) | 2.50014 (0.000146316) | 1.000 | 7 |  | 9543 | slow time not given |
| M5 scan, 521 tiles, beta 0.0: power of wave 1 | 11578.1 (78.5938) | 11578.1 (79.4752) | 1.011 | 7 | 2606 | 9543 |  |
| M5 scan, 521 tiles, beta 0.0: power of wave 2 | 11686.8 (77.9698) | 11686.8 (80.4594) | 1.032 | 7 | 2606 | 9543 |  |
| M5 scan, 521 tiles, beta 0.0: power of wave 3 | 8491.43 (50.3877) | 8491.43 (50.6892) | 1.006 | 7 | 2606 | 9543 |  |
| M5 scan, 521 tiles, beta 0.0: power of wave 4 | 4391.85 (22.0374) | 4391.85 (22.0374) | 1.000 | 7 | 2606 | 9543 |  |
| M5 scan, 521 tiles, beta 0.0: power of wave 5 | 3107.39 (13.2065) | 3107.39 (13.2065) | 1.000 | 7 | 2606 | 9543 |  |
| M5 scan, 521 tiles, beta 0.0: power of wave 6 | 3077.34 (13.0316) | 3077.34 (13.0316) | 1.000 | 7 | 2606 | 9543 |  |
| M5 scan, 521 tiles, beta 0.25: energy per tile | 0.315207 (0.000100061) | 0.315207 (0.000100404) | 1.003 | 7 | 2550 | 14888 |  |
| M5 scan, 521 tiles, beta 0.25: specific heat | 0.0159988 (8.38495e-05) | 0.0159988 (8.50341e-05) | 1.014 | 7 | 2550 | 14888 |  |
| M5 scan, 521 tiles, beta 0.25: width W2 | 1.44168 (0.00121364) | 1.44168 (0.00121364) | 1.000 | 7 | 2550 | 14888 |  |
| M5 scan, 521 tiles, beta 0.25: flippable places per tile | 0.312228 (5.98262e-05) | 0.312228 (5.98592e-05) | 1.001 | 7 | 2550 | 14888 |  |
| M5 scan, 521 tiles, beta 0.25: mean index | 2.50007 (0.000131583) | 2.50007 (0.000131672) | 1.001 | 7 |  | 14888 | slow time not given |
| M5 scan, 521 tiles, beta 0.25: power of wave 1 | 8932.99 (56.4708) | 8932.99 (57.0892) | 1.011 | 7 | 2550 | 14888 |  |
| M5 scan, 521 tiles, beta 0.25: power of wave 2 | 8834.24 (80.5611) | 8834.24 (80.5611) | 1.000 | 7 | 2550 | 14888 |  |
| M5 scan, 521 tiles, beta 0.25: power of wave 3 | 6381.7 (54.8941) | 6381.7 (54.8941) | 1.000 | 7 | 2550 | 14888 |  |
| M5 scan, 521 tiles, beta 0.25: power of wave 4 | 3388.47 (18.4638) | 3388.47 (18.4638) | 1.000 | 7 | 2550 | 14888 |  |
| M5 scan, 521 tiles, beta 0.25: power of wave 5 | 2359.5 (8.52616) | 2359.5 (8.58571) | 1.007 | 7 | 2550 | 14888 |  |
| M5 scan, 521 tiles, beta 0.25: power of wave 6 | 2385.25 (8.59213) | 2385.25 (8.63368) | 1.005 | 7 | 2550 | 14888 |  |
| M5 scan, 521 tiles, beta 0.5: energy per tile | 0.255021 (9.24603e-05) | 0.255021 (9.26743e-05) | 1.002 | 7 | 2719 | 14841 |  |
| M5 scan, 521 tiles, beta 0.5: specific heat | 0.05637 (0.000302477) | 0.05637 (0.000306617) | 1.014 | 7 | 2719 | 14841 |  |
| M5 scan, 521 tiles, beta 0.5: width W2 | 1.27669 (0.000702084) | 1.27669 (0.000704835) | 1.004 | 7 | 2719 | 14841 |  |
| M5 scan, 521 tiles, beta 0.5: flippable places per tile | 0.34547 (6.09194e-05) | 0.34547 (6.14599e-05) | 1.009 | 7 | 2719 | 14841 |  |
| M5 scan, 521 tiles, beta 0.5: mean index | 2.4998 (0.000143352) | 2.4998 (0.000143352) | 1.000 | 7 |  | 14841 | slow time not given |
| M5 scan, 521 tiles, beta 0.5: power of wave 1 | 6560.24 (41.0423) | 6560.24 (41.0423) | 1.000 | 7 | 2719 | 14841 |  |
| M5 scan, 521 tiles, beta 0.5: power of wave 2 | 6495.48 (36.1163) | 6495.48 (36.212) | 1.003 | 7 | 2719 | 14841 |  |
| M5 scan, 521 tiles, beta 0.5: power of wave 3 | 4739.12 (23.273) | 4739.12 (23.4128) | 1.006 | 7 | 2719 | 14841 |  |
| M5 scan, 521 tiles, beta 0.5: power of wave 4 | 2521.25 (9.95632) | 2521.25 (9.95632) | 1.000 | 7 | 2719 | 14841 |  |
| M5 scan, 521 tiles, beta 0.5: power of wave 5 | 1787.76 (7.91613) | 1787.76 (7.91613) | 1.000 | 7 | 2719 | 14841 |  |
| M5 scan, 521 tiles, beta 0.5: power of wave 6 | 1782.82 (6.00086) | 1782.82 (6.01516) | 1.002 | 7 | 2719 | 14841 |  |
| M5 scan, 521 tiles, beta 0.75: energy per tile | 0.202271 (9.91081e-05) | 0.202271 (9.93858e-05) | 1.003 | 7 | 2693 | 10072 |  |
| M5 scan, 521 tiles, beta 0.75: specific heat | 0.108902 (0.000667851) | 0.108902 (0.000667851) | 1.000 | 7 | 2693 | 10072 |  |
| M5 scan, 521 tiles, beta 0.75: width W2 | 1.14778 (0.000618292) | 1.14778 (0.000624283) | 1.010 | 7 | 2693 | 10072 |  |
| M5 scan, 521 tiles, beta 0.75: flippable places per tile | 0.376903 (6.38666e-05) | 0.376903 (6.39114e-05) | 1.001 | 7 | 2693 | 10072 |  |
| M5 scan, 521 tiles, beta 0.75: mean index | 2.49993 (9.50881e-05) | 2.49993 (9.51802e-05) | 1.001 | 7 |  | 10072 | slow time not given |
| M5 scan, 521 tiles, beta 0.75: power of wave 1 | 4677.05 (31.1041) | 4677.05 (31.4737) | 1.012 | 7 | 2693 | 10072 |  |
| M5 scan, 521 tiles, beta 0.75: power of wave 2 | 4719.82 (31.1337) | 4719.82 (31.9641) | 1.027 | 7 | 2693 | 10072 |  |
| M5 scan, 521 tiles, beta 0.75: power of wave 3 | 3441.46 (20.2271) | 3441.46 (20.4526) | 1.011 | 7 | 2693 | 10072 |  |
| M5 scan, 521 tiles, beta 0.75: power of wave 4 | 1848.17 (9.75025) | 1848.17 (9.75025) | 1.000 | 7 | 2693 | 10072 |  |
| M5 scan, 521 tiles, beta 0.75: power of wave 5 | 1317.11 (4.91518) | 1317.11 (4.93158) | 1.003 | 7 | 2693 | 10072 |  |
| M5 scan, 521 tiles, beta 0.75: power of wave 6 | 1315.93 (4.90079) | 1315.93 (4.90629) | 1.001 | 7 | 2693 | 10072 |  |
| M5 scan, 521 tiles, beta 1.0: energy per tile | 0.157602 (0.000105498) | 0.157602 (0.000105498) | 1.000 | 7 | 2526 | 9374 |  |
| M5 scan, 521 tiles, beta 1.0: specific heat | 0.162959 (0.000823028) | 0.162959 (0.000834636) | 1.014 | 7 | 2526 | 9374 |  |
| M5 scan, 521 tiles, beta 1.0: width W2 | 1.05281 (0.000459367) | 1.05281 (0.000459367) | 1.000 | 7 | 2526 | 9374 |  |
| M5 scan, 521 tiles, beta 1.0: flippable places per tile | 0.405622 (7.27259e-05) | 0.405622 (7.27259e-05) | 1.000 | 7 | 2526 | 9374 |  |
| M5 scan, 521 tiles, beta 1.0: mean index | 2.50001 (9.1273e-05) | 2.50001 (9.1273e-05) | 1.000 | 7 |  | 9374 | slow time not given |
| M5 scan, 521 tiles, beta 1.0: power of wave 1 | 3371.09 (21.1392) | 3371.09 (21.3507) | 1.010 | 7 | 2526 | 9374 |  |
| M5 scan, 521 tiles, beta 1.0: power of wave 2 | 3350.57 (21.3419) | 3350.57 (21.7119) | 1.017 | 7 | 2526 | 9374 |  |
| M5 scan, 521 tiles, beta 1.0: power of wave 3 | 2486.45 (15.0924) | 2486.45 (15.0924) | 1.000 | 7 | 2526 | 9374 |  |
| M5 scan, 521 tiles, beta 1.0: power of wave 4 | 1350.23 (6.16639) | 1350.23 (6.16639) | 1.000 | 7 | 2526 | 9374 |  |
| M5 scan, 521 tiles, beta 1.0: power of wave 5 | 976.16 (3.59809) | 976.16 (3.61061) | 1.003 | 7 | 2526 | 9374 |  |
| M5 scan, 521 tiles, beta 1.0: power of wave 6 | 982.097 (3.59563) | 982.097 (3.61931) | 1.007 | 7 | 2526 | 9374 |  |
| M5 scan, 521 tiles, beta 1.25: energy per tile | 0.120535 (9.28527e-05) | 0.120535 (9.31872e-05) | 1.004 | 7 | 2638 | 7511 |  |
| M5 scan, 521 tiles, beta 1.25: specific heat | 0.210406 (0.00117163) | 0.210406 (0.00119285) | 1.018 | 7 | 2638 | 7511 |  |
| M5 scan, 521 tiles, beta 1.25: width W2 | 0.984907 (0.000395569) | 0.984907 (0.000398804) | 1.008 | 7 | 2638 | 7511 |  |
| M5 scan, 521 tiles, beta 1.25: flippable places per tile | 0.431434 (6.79873e-05) | 0.431434 (6.8109e-05) | 1.002 | 7 | 2638 | 7511 |  |
| M5 scan, 521 tiles, beta 1.25: mean index | 2.5001 (7.22932e-05) | 2.5001 (7.23518e-05) | 1.001 | 7 |  | 7511 | slow time not given |
| M5 scan, 521 tiles, beta 1.25: power of wave 1 | 2436.1 (17.3719) | 2436.1 (17.3719) | 1.000 | 7 | 2638 | 7511 |  |
| M5 scan, 521 tiles, beta 1.25: power of wave 2 | 2417.75 (16.5716) | 2417.75 (17.0025) | 1.026 | 7 | 2638 | 7511 |  |
| M5 scan, 521 tiles, beta 1.25: power of wave 3 | 1791.48 (17.0132) | 1791.48 (17.0132) | 1.000 | 7 | 2638 | 7511 |  |
| M5 scan, 521 tiles, beta 1.25: power of wave 4 | 987.445 (5.11569) | 987.445 (5.11569) | 1.000 | 7 | 2638 | 7511 |  |
| M5 scan, 521 tiles, beta 1.25: power of wave 5 | 730.963 (2.91209) | 730.963 (2.93686) | 1.009 | 7 | 2638 | 7511 |  |
| M5 scan, 521 tiles, beta 1.25: power of wave 6 | 730.677 (2.97718) | 730.677 (3.03335) | 1.019 | 7 | 2638 | 7511 |  |
| M5 scan, 521 tiles, beta 1.5: energy per tile | 0.0901632 (0.000140297) | 0.0901632 (0.000140297) | 1.000 | 7 | 2793 | 7584 |  |
| M5 scan, 521 tiles, beta 1.5: specific heat | 0.242574 (0.0013066) | 0.242574 (0.00133354) | 1.021 | 7 | 2793 | 7584 |  |
| M5 scan, 521 tiles, beta 1.5: width W2 | 0.935311 (0.000456307) | 0.935311 (0.000456307) | 1.000 | 7 | 2793 | 7584 |  |
| M5 scan, 521 tiles, beta 1.5: flippable places per tile | 0.454108 (0.000104449) | 0.454108 (0.000104449) | 1.000 | 7 | 2793 | 7584 |  |
| M5 scan, 521 tiles, beta 1.5: mean index | 2.49994 (8.56523e-05) | 2.49994 (8.56523e-05) | 1.000 | 7 |  | 7584 | slow time not given |
| M5 scan, 521 tiles, beta 1.5: power of wave 1 | 1702.52 (13.6719) | 1702.52 (13.6719) | 1.000 | 7 | 2793 | 7584 |  |
| M5 scan, 521 tiles, beta 1.5: power of wave 2 | 1710.45 (18.313) | 1710.45 (18.313) | 1.000 | 7 | 2793 | 7584 |  |
| M5 scan, 521 tiles, beta 1.5: power of wave 3 | 1276.6 (7.54998) | 1276.6 (7.5981) | 1.006 | 7 | 2793 | 7584 |  |
| M5 scan, 521 tiles, beta 1.5: power of wave 4 | 737.678 (5.00771) | 737.678 (5.00771) | 1.000 | 7 | 2793 | 7584 |  |
| M5 scan, 521 tiles, beta 1.5: power of wave 5 | 551.211 (2.18082) | 551.211 (2.20324) | 1.010 | 7 | 2793 | 7584 |  |
| M5 scan, 521 tiles, beta 1.5: power of wave 6 | 550.09 (2.20685) | 550.09 (2.22584) | 1.009 | 7 | 2793 | 7584 |  |
| M5 scan, 521 tiles, beta 1.75: energy per tile | 0.0660758 (8.44323e-05) | 0.0660758 (8.44323e-05) | 1.000 | 7 | 3092 | 8465 |  |
| M5 scan, 521 tiles, beta 1.75: specific heat | 0.262447 (0.00160252) | 0.262447 (0.00160252) | 1.000 | 7 | 3092 | 8465 |  |
| M5 scan, 521 tiles, beta 1.75: width W2 | 0.901005 (0.000243284) | 0.901005 (0.000243284) | 1.000 | 7 | 3092 | 8465 |  |
| M5 scan, 521 tiles, beta 1.75: flippable places per tile | 0.473171 (6.51746e-05) | 0.473171 (6.51746e-05) | 1.000 | 7 | 3092 | 8465 |  |
| M5 scan, 521 tiles, beta 1.75: mean index | 2.49999 (5.69542e-05) | 2.49999 (5.69977e-05) | 1.001 | 7 |  | 8465 | slow time not given |
| M5 scan, 521 tiles, beta 1.75: power of wave 1 | 1203.99 (9.6494) | 1203.99 (9.6494) | 1.000 | 7 | 3092 | 8465 |  |
| M5 scan, 521 tiles, beta 1.75: power of wave 2 | 1220.06 (8.64208) | 1220.06 (8.64208) | 1.000 | 7 | 3092 | 8465 |  |
| M5 scan, 521 tiles, beta 1.75: power of wave 3 | 905.318 (4.86202) | 905.318 (4.9032) | 1.008 | 7 | 3092 | 8465 |  |
| M5 scan, 521 tiles, beta 1.75: power of wave 4 | 567.22 (2.63692) | 567.22 (2.65388) | 1.006 | 7 | 3092 | 8465 |  |
| M5 scan, 521 tiles, beta 1.75: power of wave 5 | 436.183 (1.58523) | 436.183 (1.58775) | 1.002 | 7 | 3092 | 8465 |  |
| M5 scan, 521 tiles, beta 1.75: power of wave 6 | 433.359 (1.98768) | 433.359 (1.98768) | 1.000 | 7 | 3092 | 8465 |  |
| M5 scan, 521 tiles, beta 2.0: energy per tile | 0.0472348 (0.000100855) | 0.0472348 (0.000100855) | 1.000 | 7 | 2787 | 7181 |  |
| M5 scan, 521 tiles, beta 2.0: specific heat | 0.260212 (0.00160871) | 0.260212 (0.00161687) | 1.005 | 7 | 2787 | 7181 |  |
| M5 scan, 521 tiles, beta 2.0: width W2 | 0.877226 (0.00022197) | 0.877226 (0.00022197) | 1.000 | 7 | 2787 | 7181 |  |
| M5 scan, 521 tiles, beta 2.0: flippable places per tile | 0.488445 (8.56971e-05) | 0.488445 (8.56971e-05) | 1.000 | 7 | 2787 | 7181 |  |
| M5 scan, 521 tiles, beta 2.0: mean index | 2.50001 (5.53707e-05) | 2.50001 (5.57499e-05) | 1.007 | 7 |  | 7181 | slow time not given |
| M5 scan, 521 tiles, beta 2.0: power of wave 1 | 862.109 (6.42115) | 862.109 (6.5211) | 1.016 | 7 | 2787 | 7181 |  |
| M5 scan, 521 tiles, beta 2.0: power of wave 2 | 855.052 (9.1839) | 855.052 (9.1839) | 1.000 | 7 | 2787 | 7181 |  |
| M5 scan, 521 tiles, beta 2.0: power of wave 3 | 644.417 (3.62135) | 644.417 (3.65546) | 1.009 | 7 | 2787 | 7181 |  |
| M5 scan, 521 tiles, beta 2.0: power of wave 4 | 466.182 (2.40082) | 466.182 (2.40082) | 1.000 | 7 | 2787 | 7181 |  |
| M5 scan, 521 tiles, beta 2.0: power of wave 5 | 360.616 (1.42795) | 360.616 (1.42795) | 1.000 | 7 | 2787 | 7181 |  |
| M5 scan, 521 tiles, beta 2.0: power of wave 6 | 359.943 (1.24853) | 359.943 (1.25608) | 1.006 | 7 | 2787 | 7181 |  |
| M5 scan, 521 tiles, beta 2.25: energy per tile | 0.0331159 (6.3257e-05) | 0.0331159 (6.34779e-05) | 1.003 | 7 | 2514 | 5614 |  |
| M5 scan, 521 tiles, beta 2.25: specific heat | 0.242121 (0.00157205) | 0.242121 (0.00157205) | 1.000 | 7 | 2514 | 5614 |  |
| M5 scan, 521 tiles, beta 2.25: width W2 | 0.861477 (0.000119027) | 0.861477 (0.000122969) | 1.033 | 7 | 2514 | 5614 |  |
| M5 scan, 521 tiles, beta 2.25: flippable places per tile | 0.500156 (5.4461e-05) | 0.500156 (5.517e-05) | 1.013 | 7 | 2514 | 5614 |  |
| M5 scan, 521 tiles, beta 2.25: mean index | 2.50003 (6.01664e-05) | 2.50003 (6.04151e-05) | 1.004 | 7 |  | 5614 | slow time not given |
| M5 scan, 521 tiles, beta 2.25: power of wave 1 | 618.989 (4.75384) | 618.989 (4.91402) | 1.034 | 7 | 2514 | 5614 |  |
| M5 scan, 521 tiles, beta 2.25: power of wave 2 | 626.767 (5.04919) | 626.767 (5.16542) | 1.023 | 7 | 2514 | 5614 |  |
| M5 scan, 521 tiles, beta 2.25: power of wave 3 | 472.787 (3.3303) | 472.787 (3.3303) | 1.000 | 7 | 2514 | 5614 |  |
| M5 scan, 521 tiles, beta 2.25: power of wave 4 | 418.597 (2.45633) | 418.597 (2.45633) | 1.000 | 7 | 2514 | 5614 |  |
| M5 scan, 521 tiles, beta 2.25: power of wave 5 | 316.296 (1.03331) | 316.296 (1.0357) | 1.002 | 7 | 2514 | 5614 |  |
| M5 scan, 521 tiles, beta 2.25: power of wave 6 | 314.739 (1.28097) | 314.739 (1.28097) | 1.000 | 7 | 2514 | 5614 |  |
| M5 scan, 521 tiles, beta 2.5: energy per tile | 0.0232636 (4.21703e-05) | 0.0232636 (4.22813e-05) | 1.003 | 7 | 2536 | 13792 |  |
| M5 scan, 521 tiles, beta 2.5: specific heat | 0.207646 (0.00130997) | 0.207646 (0.00130997) | 1.000 | 7 | 2536 | 13792 |  |
| M5 scan, 521 tiles, beta 2.5: width W2 | 0.851543 (6.50381e-05) | 0.851543 (6.52243e-05) | 1.003 | 7 | 2536 | 13792 |  |
| M5 scan, 521 tiles, beta 2.5: flippable places per tile | 0.508415 (3.65161e-05) | 0.508415 (3.6569e-05) | 1.001 | 7 | 2536 | 13792 |  |
| M5 scan, 521 tiles, beta 2.5: mean index | 2.49999 (5.54292e-05) | 2.49999 (5.5775e-05) | 1.006 | 7 |  | 13792 | slow time not given |
| M5 scan, 521 tiles, beta 2.5: power of wave 1 | 468.363 (2.72039) | 468.363 (2.74416) | 1.009 | 7 | 2536 | 13792 |  |
| M5 scan, 521 tiles, beta 2.5: power of wave 2 | 470.682 (2.88438) | 470.682 (2.95474) | 1.024 | 7 | 2536 | 13792 |  |
| M5 scan, 521 tiles, beta 2.5: power of wave 3 | 366.306 (1.51081) | 366.306 (1.51081) | 1.000 | 7 | 2536 | 13792 |  |
| M5 scan, 521 tiles, beta 2.5: power of wave 4 | 404.498 (1.59336) | 404.498 (1.60567) | 1.008 | 7 | 2536 | 13792 |  |
| M5 scan, 521 tiles, beta 2.5: power of wave 5 | 292.483 (0.696888) | 292.483 (0.697736) | 1.001 | 7 | 2536 | 13792 |  |
| M5 scan, 521 tiles, beta 2.5: power of wave 6 | 292.041 (0.687325) | 292.041 (0.689998) | 1.004 | 7 | 2536 | 13792 |  |
| M5 scan, 521 tiles, beta 3.0: energy per tile | 0.0116739 (4.06945e-05) | 0.0116739 (4.06945e-05) | 1.000 | 7 | 2995 | 5713 |  |
| M5 scan, 521 tiles, beta 3.0: specific heat | 0.131991 (0.00112988) | 0.131991 (0.00112988) | 1.000 | 7 | 2995 | 5713 |  |
| M5 scan, 521 tiles, beta 3.0: width W2 | 0.841237 (7.22565e-05) | 0.841237 (7.22565e-05) | 1.000 | 7 | 2995 | 5713 |  |
| M5 scan, 521 tiles, beta 3.0: flippable places per tile | 0.518204 (4.23463e-05) | 0.518204 (4.23463e-05) | 1.000 | 7 | 2995 | 5713 |  |
| M5 scan, 521 tiles, beta 3.0: mean index | 2.49996 (0.000117596) | 2.49996 (0.000117596) | 1.000 | 7 |  | 5713 | slow time not given |
| M5 scan, 521 tiles, beta 3.0: power of wave 1 | 314.04 (2.64089) | 314.04 (2.64089) | 1.000 | 7 | 2995 | 5713 |  |
| M5 scan, 521 tiles, beta 3.0: power of wave 2 | 314.288 (3.72608) | 314.288 (3.72608) | 1.000 | 7 | 2995 | 5713 | rare, disagree |
| M5 scan, 521 tiles, beta 3.0: power of wave 3 | 260.316 (0.915742) | 260.316 (0.915742) | 1.000 | 7 | 2995 | 5713 |  |
| M5 scan, 521 tiles, beta 3.0: power of wave 4 | 411.213 (1.79338) | 411.213 (1.79338) | 1.000 | 7 | 2995 | 5713 |  |
| M5 scan, 521 tiles, beta 3.0: power of wave 5 | 265.942 (0.50238) | 265.942 (0.50548) | 1.006 | 7 | 2995 | 5713 |  |
| M5 scan, 521 tiles, beta 3.0: power of wave 6 | 266.914 (0.531242) | 266.914 (0.531242) | 1.000 | 7 | 2995 | 5713 |  |
| M5 scan, 521 tiles, beta 3.5: energy per tile | 0.00684928 (3.58013e-05) | 0.00684928 (3.58013e-05) | 1.000 | 7 | 2785 | 4731 |  |
| M5 scan, 521 tiles, beta 3.5: specific heat | 0.0717348 (0.00100427) | 0.0717348 (0.00100427) | 1.000 | 7 | 2785 | 4731 |  |
| M5 scan, 521 tiles, beta 3.5: width W2 | 0.83736 (4.74797e-05) | 0.83736 (4.74797e-05) | 1.000 | 7 | 2785 | 4731 |  |
| M5 scan, 521 tiles, beta 3.5: flippable places per tile | 0.522294 (2.83917e-05) | 0.522294 (2.83917e-05) | 1.000 | 7 | 2785 | 4731 |  |
| M5 scan, 521 tiles, beta 3.5: mean index | 2.49961 (0.000158656) | 2.49961 (0.000158656) | 1.000 | 7 |  | 4731 | slow time not given |
| M5 scan, 521 tiles, beta 3.5: power of wave 1 | 257.818 (2.0245) | 257.818 (2.30226) | 1.137 | 7 | 2785 | 4731 |  |
| M5 scan, 521 tiles, beta 3.5: power of wave 2 | 256.671 (1.29883) | 256.671 (1.58422) | 1.220 | 7 | 2785 | 4731 |  |
| M5 scan, 521 tiles, beta 3.5: power of wave 3 | 223.399 (0.805235) | 223.399 (0.805235) | 1.000 | 7 | 2785 | 4731 |  |
| M5 scan, 521 tiles, beta 3.5: power of wave 4 | 423.65 (1.33405) | 423.65 (1.38155) | 1.036 | 7 | 2785 | 4731 |  |
| M5 scan, 521 tiles, beta 3.5: power of wave 5 | 255.788 (0.411916) | 255.788 (0.411916) | 1.000 | 7 | 2785 | 4731 |  |
| M5 scan, 521 tiles, beta 3.5: power of wave 6 | 256.003 (0.581065) | 256.003 (0.581065) | 1.000 | 7 | 2785 | 4731 |  |
| M5 scan, 521 tiles, beta 4.0: energy per tile | 0.00497807 (1.87211e-05) | 0.00497807 (1.87211e-05) | 1.000 | 7 | 2614 | 4967 |  |
| M5 scan, 521 tiles, beta 4.0: specific heat | 0.035853 (0.000546612) | 0.035853 (0.000546612) | 1.000 | 7 | 2614 | 4967 |  |
| M5 scan, 521 tiles, beta 4.0: width W2 | 0.835938 (2.53649e-05) | 0.835938 (2.53649e-05) | 1.000 | 7 | 2614 | 4967 |  |
| M5 scan, 521 tiles, beta 4.0: flippable places per tile | 0.523868 (1.55471e-05) | 0.523868 (1.55471e-05) | 1.000 | 7 | 2614 | 4967 |  |
| M5 scan, 521 tiles, beta 4.0: mean index | 2.50006 (0.000162584) | 2.50006 (0.000165304) | 1.017 | 7 |  | 4967 | slow time not given, no plateau |
| M5 scan, 521 tiles, beta 4.0: power of wave 1 | 235.699 (1.04638) | 235.699 (1.04638) | 1.000 | 7 | 2614 | 4967 |  |
| M5 scan, 521 tiles, beta 4.0: power of wave 2 | 236.244 (1.26798) | 236.244 (1.26798) | 1.000 | 7 | 2614 | 4967 |  |
| M5 scan, 521 tiles, beta 4.0: power of wave 3 | 209.855 (0.498782) | 209.855 (0.501492) | 1.005 | 7 | 2614 | 4967 |  |
| M5 scan, 521 tiles, beta 4.0: power of wave 4 | 430.089 (0.769358) | 430.089 (0.785485) | 1.021 | 7 | 2614 | 4967 |  |
| M5 scan, 521 tiles, beta 4.0: power of wave 5 | 252.491 (0.239967) | 252.491 (0.239967) | 1.000 | 7 | 2614 | 4967 |  |
| M5 scan, 521 tiles, beta 4.0: power of wave 6 | 252.168 (0.215263) | 252.168 (0.217062) | 1.008 | 7 | 2614 | 4967 |  |
| M5 scan, 1364 tiles, beta 0.0: energy per tile | 0.383229 (5.50242e-05) | 0.383229 (5.51037e-05) | 1.001 | 7 | 2540 | 17299 |  |
| M5 scan, 1364 tiles, beta 0.0: specific heat | 0 (3.53553e-13) | 0 (none) |  | 7 | 2540 | 17299 | exact by its factor, no error bar |
| M5 scan, 1364 tiles, beta 0.0: width W2 | 1.84494 (0.0015255) | 1.84494 (0.00154626) | 1.014 | 7 | 2540 | 17299 |  |
| M5 scan, 1364 tiles, beta 0.0: flippable places per tile | 0.277367 (4.25825e-05) | 0.277367 (4.25825e-05) | 1.000 | 7 | 2540 | 17299 |  |
| M5 scan, 1364 tiles, beta 0.0: mean index | 2.49997 (9.08507e-05) | 2.49997 (9.09418e-05) | 1.001 | 7 |  | 17299 | slow time not given |
| M5 scan, 1364 tiles, beta 0.0: power of wave 1 | 79062.7 (563.202) | 79062.7 (574.443) | 1.020 | 7 | 2540 | 17299 |  |
| M5 scan, 1364 tiles, beta 0.0: power of wave 2 | 78986.5 (598.359) | 78986.5 (609.554) | 1.019 | 7 | 2540 | 17299 |  |
| M5 scan, 1364 tiles, beta 0.0: power of wave 3 | 57179.7 (358.47) | 57179.7 (360.576) | 1.006 | 7 | 2540 | 17299 |  |
| M5 scan, 1364 tiles, beta 0.0: power of wave 4 | 30339.3 (159.293) | 30339.3 (159.293) | 1.000 | 7 | 2540 | 17299 |  |
| M5 scan, 1364 tiles, beta 0.0: power of wave 5 | 21032.9 (80.4871) | 21032.9 (80.6415) | 1.002 | 7 | 2540 | 17299 |  |
| M5 scan, 1364 tiles, beta 0.0: power of wave 6 | 21130.7 (103.449) | 21130.7 (103.449) | 1.000 | 7 | 2540 | 17299 |  |
| M5 scan, 1364 tiles, beta 0.25: energy per tile | 0.31664 (5.62202e-05) | 0.31664 (5.6425e-05) | 1.004 | 7 | 2540 | 15050 |  |
| M5 scan, 1364 tiles, beta 0.25: specific heat | 0.0160069 (7.74397e-05) | 0.0160069 (7.96622e-05) | 1.029 | 7 | 2540 | 15050 |  |
| M5 scan, 1364 tiles, beta 0.25: width W2 | 1.59676 (0.00111891) | 1.59676 (0.00112359) | 1.004 | 7 | 2540 | 15050 |  |
| M5 scan, 1364 tiles, beta 0.25: flippable places per tile | 0.311537 (3.51294e-05) | 0.311537 (3.52486e-05) | 1.003 | 7 | 2540 | 15050 |  |
| M5 scan, 1364 tiles, beta 0.25: mean index | 2.49999 (7.88249e-05) | 2.49999 (7.88567e-05) | 1.000 | 7 |  | 15050 | slow time not given |
| M5 scan, 1364 tiles, beta 0.25: power of wave 1 | 60426.2 (462.896) | 60426.2 (462.896) | 1.000 | 7 | 2540 | 15050 |  |
| M5 scan, 1364 tiles, beta 0.25: power of wave 2 | 60798.1 (563.152) | 60798.1 (563.152) | 1.000 | 7 | 2540 | 15050 |  |
| M5 scan, 1364 tiles, beta 0.25: power of wave 3 | 43368.5 (270.918) | 43368.5 (275.374) | 1.016 | 7 | 2540 | 15050 |  |
| M5 scan, 1364 tiles, beta 0.25: power of wave 4 | 23069.8 (106.805) | 23069.8 (107.123) | 1.003 | 7 | 2540 | 15050 |  |
| M5 scan, 1364 tiles, beta 0.25: power of wave 5 | 16102.8 (62.9093) | 16102.8 (63.069) | 1.003 | 7 | 2540 | 15050 |  |
| M5 scan, 1364 tiles, beta 0.25: power of wave 6 | 16032 (62.0366) | 16032 (62.4074) | 1.006 | 7 | 2540 | 15050 |  |
| M5 scan, 1364 tiles, beta 0.5: energy per tile | 0.256515 (6.42409e-05) | 0.256515 (6.42409e-05) | 1.000 | 7 | 2593 | 13761 |  |
| M5 scan, 1364 tiles, beta 0.5: specific heat | 0.0565429 (0.00029526) | 0.0565429 (0.000307597) | 1.042 | 7 | 2593 | 13761 |  |
| M5 scan, 1364 tiles, beta 0.5: width W2 | 1.39249 (0.00110165) | 1.39249 (0.00110165) | 1.000 | 7 | 2593 | 13761 |  |
| M5 scan, 1364 tiles, beta 0.5: flippable places per tile | 0.344784 (4.4738e-05) | 0.344784 (4.4738e-05) | 1.000 | 7 | 2593 | 13761 |  |
| M5 scan, 1364 tiles, beta 0.5: mean index | 2.49994 (6.94886e-05) | 2.49994 (6.97393e-05) | 1.004 | 7 |  | 13761 | slow time not given |
| M5 scan, 1364 tiles, beta 0.5: power of wave 1 | 44216 (319.255) | 44216 (322.425) | 1.010 | 7 | 2593 | 13761 |  |
| M5 scan, 1364 tiles, beta 0.5: power of wave 2 | 44802.7 (502.737) | 44802.7 (502.737) | 1.000 | 7 | 2593 | 13761 |  |
| M5 scan, 1364 tiles, beta 0.5: power of wave 3 | 32313.6 (207.857) | 32313.6 (209.223) | 1.007 | 7 | 2593 | 13761 |  |
| M5 scan, 1364 tiles, beta 0.5: power of wave 4 | 17075.3 (80.7498) | 17075.3 (80.9292) | 1.002 | 7 | 2593 | 13761 |  |
| M5 scan, 1364 tiles, beta 0.5: power of wave 5 | 11957.7 (47.5296) | 11957.7 (47.7164) | 1.004 | 7 | 2593 | 13761 |  |
| M5 scan, 1364 tiles, beta 0.5: power of wave 6 | 12051.1 (57.799) | 12051.1 (57.799) | 1.000 | 7 | 2593 | 13761 |  |
| M5 scan, 1364 tiles, beta 0.75: energy per tile | 0.203793 (5.14298e-05) | 0.203793 (5.14298e-05) | 1.000 | 7 | 2711 | 14036 |  |
| M5 scan, 1364 tiles, beta 0.75: specific heat | 0.109719 (0.000488473) | 0.109719 (0.000511846) | 1.048 | 7 | 2711 | 14036 |  |
| M5 scan, 1364 tiles, beta 0.75: width W2 | 1.2328 (0.00064558) | 1.2328 (0.00065644) | 1.017 | 7 | 2711 | 14036 |  |
| M5 scan, 1364 tiles, beta 0.75: flippable places per tile | 0.376049 (3.72365e-05) | 0.376049 (3.72365e-05) | 1.000 | 7 | 2711 | 14036 |  |
| M5 scan, 1364 tiles, beta 0.75: mean index | 2.50002 (6.91247e-05) | 2.50002 (6.91247e-05) | 1.000 | 7 |  | 14036 | slow time not given |
| M5 scan, 1364 tiles, beta 0.75: power of wave 1 | 32482.3 (229.851) | 32482.3 (232.949) | 1.013 | 7 | 2711 | 14036 |  |
| M5 scan, 1364 tiles, beta 0.75: power of wave 2 | 31888.6 (223.011) | 31888.6 (230.007) | 1.031 | 7 | 2711 | 14036 |  |
| M5 scan, 1364 tiles, beta 0.75: power of wave 3 | 23209.8 (139.943) | 23209.8 (145.316) | 1.038 | 7 | 2711 | 14036 |  |
| M5 scan, 1364 tiles, beta 0.75: power of wave 4 | 12563.2 (55.7916) | 12563.2 (56.1876) | 1.007 | 7 | 2711 | 14036 |  |
| M5 scan, 1364 tiles, beta 0.75: power of wave 5 | 8710.53 (33.5479) | 8710.53 (33.7113) | 1.005 | 7 | 2711 | 14036 |  |
| M5 scan, 1364 tiles, beta 0.75: power of wave 6 | 8658.44 (33.8439) | 8658.44 (33.8439) | 1.000 | 7 | 2711 | 14036 |  |
| M5 scan, 1364 tiles, beta 1.0: energy per tile | 0.159247 (4.68893e-05) | 0.159247 (4.70177e-05) | 1.003 | 7 | 2562 | 16275 |  |
| M5 scan, 1364 tiles, beta 1.0: specific heat | 0.162504 (0.000930127) | 0.162504 (0.000930127) | 1.000 | 7 | 2562 | 16275 |  |
| M5 scan, 1364 tiles, beta 1.0: width W2 | 1.11513 (0.000412684) | 1.11513 (0.000413495) | 1.002 | 7 | 2562 | 16275 |  |
| M5 scan, 1364 tiles, beta 1.0: flippable places per tile | 0.404587 (4.30738e-05) | 0.404587 (4.30738e-05) | 1.000 | 7 | 2562 | 16275 |  |
| M5 scan, 1364 tiles, beta 1.0: mean index | 2.49998 (5.12642e-05) | 2.49998 (5.14971e-05) | 1.005 | 7 |  | 16275 | slow time not given |
| M5 scan, 1364 tiles, beta 1.0: power of wave 1 | 23006.5 (154.982) | 23006.5 (154.982) | 1.000 | 7 | 2562 | 16275 |  |
| M5 scan, 1364 tiles, beta 1.0: power of wave 2 | 23219 (148.226) | 23219 (148.653) | 1.003 | 7 | 2562 | 16275 |  |
| M5 scan, 1364 tiles, beta 1.0: power of wave 3 | 16738.6 (92.1259) | 16738.6 (92.5285) | 1.004 | 7 | 2562 | 16275 |  |
| M5 scan, 1364 tiles, beta 1.0: power of wave 4 | 8955.03 (36.0835) | 8955.03 (36.1993) | 1.003 | 7 | 2562 | 16275 |  |
| M5 scan, 1364 tiles, beta 1.0: power of wave 5 | 6338.35 (22.3501) | 6338.35 (22.3754) | 1.001 | 7 | 2562 | 16275 |  |
| M5 scan, 1364 tiles, beta 1.0: power of wave 6 | 6317.46 (22.2307) | 6317.46 (22.4265) | 1.009 | 7 | 2562 | 16275 |  |
| M5 scan, 1364 tiles, beta 1.25: energy per tile | 0.122101 (4.7883e-05) | 0.122101 (4.8284e-05) | 1.008 | 7 | 2634 | 12301 |  |
| M5 scan, 1364 tiles, beta 1.25: specific heat | 0.211494 (0.00106634) | 0.211494 (0.00106634) | 1.000 | 7 | 2634 | 12301 |  |
| M5 scan, 1364 tiles, beta 1.25: width W2 | 1.02842 (0.000336182) | 1.02842 (0.000340866) | 1.014 | 7 | 2634 | 12301 |  |
| M5 scan, 1364 tiles, beta 1.25: flippable places per tile | 0.430389 (4.06504e-05) | 0.430389 (4.06504e-05) | 1.000 | 7 | 2634 | 12301 |  |
| M5 scan, 1364 tiles, beta 1.25: mean index | 2.50003 (4.383e-05) | 2.50003 (4.40023e-05) | 1.004 | 7 |  | 12301 | slow time not given |
| M5 scan, 1364 tiles, beta 1.25: power of wave 1 | 16410.7 (118.036) | 16410.7 (118.974) | 1.008 | 7 | 2634 | 12301 |  |
| M5 scan, 1364 tiles, beta 1.25: power of wave 2 | 16205.3 (104.794) | 16205.3 (106.113) | 1.013 | 7 | 2634 | 12301 |  |
| M5 scan, 1364 tiles, beta 1.25: power of wave 3 | 11754.7 (71.0697) | 11754.7 (71.6347) | 1.008 | 7 | 2634 | 12301 |  |
| M5 scan, 1364 tiles, beta 1.25: power of wave 4 | 6423.33 (28.093) | 6423.33 (28.3916) | 1.011 | 7 | 2634 | 12301 |  |
| M5 scan, 1364 tiles, beta 1.25: power of wave 5 | 4552.52 (17.4217) | 4552.52 (17.5386) | 1.007 | 7 | 2634 | 12301 |  |
| M5 scan, 1364 tiles, beta 1.25: power of wave 6 | 4543.89 (17.4587) | 4543.89 (17.5265) | 1.004 | 7 | 2634 | 12301 |  |
| M5 scan, 1364 tiles, beta 1.5: energy per tile | 0.0918799 (4.59214e-05) | 0.0918799 (4.63295e-05) | 1.009 | 7 | 2704 | 10602 |  |
| M5 scan, 1364 tiles, beta 1.5: specific heat | 0.244219 (0.00126446) | 0.244219 (0.00130651) | 1.033 | 7 | 2704 | 10602 |  |
| M5 scan, 1364 tiles, beta 1.5: width W2 | 0.96641 (0.000259215) | 0.96641 (0.000263048) | 1.015 | 7 | 2704 | 10602 |  |
| M5 scan, 1364 tiles, beta 1.5: flippable places per tile | 0.452885 (3.65062e-05) | 0.452885 (3.67729e-05) | 1.007 | 7 | 2704 | 10602 |  |
| M5 scan, 1364 tiles, beta 1.5: mean index | 2.50005 (3.87466e-05) | 2.50005 (3.87466e-05) | 1.000 | 7 |  | 10602 | slow time not given |
| M5 scan, 1364 tiles, beta 1.5: power of wave 1 | 11303.9 (77.5112) | 11303.9 (78.7652) | 1.016 | 7 | 2704 | 10602 |  |
| M5 scan, 1364 tiles, beta 1.5: power of wave 2 | 11372.7 (79.832) | 11372.7 (80.8675) | 1.013 | 7 | 2704 | 10602 |  |
| M5 scan, 1364 tiles, beta 1.5: power of wave 3 | 8353.75 (57.7443) | 8353.75 (57.7443) | 1.000 | 7 | 2704 | 10602 |  |
| M5 scan, 1364 tiles, beta 1.5: power of wave 4 | 4577.7 (20.1778) | 4577.7 (20.2328) | 1.003 | 7 | 2704 | 10602 |  |
| M5 scan, 1364 tiles, beta 1.5: power of wave 5 | 3292.8 (13.0457) | 3292.8 (13.1754) | 1.010 | 7 | 2704 | 10602 |  |
| M5 scan, 1364 tiles, beta 1.5: power of wave 6 | 3291.45 (12.8334) | 3291.45 (12.86) | 1.002 | 7 | 2704 | 10602 |  |
| M5 scan, 1364 tiles, beta 1.75: energy per tile | 0.0676785 (4.98461e-05) | 0.0676785 (4.98461e-05) | 1.000 | 7 | 2778 | 9772 |  |
| M5 scan, 1364 tiles, beta 1.75: specific heat | 0.259939 (0.00132899) | 0.259939 (0.00134954) | 1.015 | 7 | 2778 | 9772 |  |
| M5 scan, 1364 tiles, beta 1.75: width W2 | 0.922558 (0.000199397) | 0.922558 (0.000199397) | 1.000 | 7 | 2778 | 9772 |  |
| M5 scan, 1364 tiles, beta 1.75: flippable places per tile | 0.471903 (3.95698e-05) | 0.471903 (3.95698e-05) | 1.000 | 7 | 2778 | 9772 |  |
| M5 scan, 1364 tiles, beta 1.75: mean index | 2.50003 (3.33461e-05) | 2.50003 (3.33669e-05) | 1.001 | 7 |  | 9772 | slow time not given |
| M5 scan, 1364 tiles, beta 1.75: power of wave 1 | 7755.3 (52.1915) | 7755.3 (52.4076) | 1.004 | 7 | 2778 | 9772 |  |
| M5 scan, 1364 tiles, beta 1.75: power of wave 2 | 7939.37 (60.375) | 7939.37 (60.375) | 1.000 | 7 | 2778 | 9772 |  |
| M5 scan, 1364 tiles, beta 1.75: power of wave 3 | 5757.52 (33.8066) | 5757.52 (33.9786) | 1.005 | 7 | 2778 | 9772 |  |
| M5 scan, 1364 tiles, beta 1.75: power of wave 4 | 3281.57 (14.8552) | 3281.57 (14.9103) | 1.004 | 7 | 2778 | 9772 |  |
| M5 scan, 1364 tiles, beta 1.75: power of wave 5 | 2403.38 (11.2927) | 2403.38 (11.2927) | 1.000 | 7 | 2778 | 9772 |  |
| M5 scan, 1364 tiles, beta 1.75: power of wave 6 | 2382.57 (11.5429) | 2382.57 (11.5429) | 1.000 | 7 | 2778 | 9772 |  |
| M5 scan, 1364 tiles, beta 2.0: energy per tile | 0.0488321 (4.50017e-05) | 0.0488321 (4.50017e-05) | 1.000 | 7 | 2550 | 6356 |  |
| M5 scan, 1364 tiles, beta 2.0: specific heat | 0.263367 (0.00150963) | 0.263367 (0.00152179) | 1.008 | 7 | 2550 | 6356 |  |
| M5 scan, 1364 tiles, beta 2.0: width W2 | 0.892362 (0.000150024) | 0.892362 (0.000153405) | 1.023 | 7 | 2550 | 6356 |  |
| M5 scan, 1364 tiles, beta 2.0: flippable places per tile | 0.487198 (4.04405e-05) | 0.487198 (4.04405e-05) | 1.000 | 7 | 2550 | 6356 |  |
| M5 scan, 1364 tiles, beta 2.0: mean index | 2.5 (3.31645e-05) | 2.5 (3.31645e-05) | 1.000 | 7 |  | 6356 | slow time not given |
| M5 scan, 1364 tiles, beta 2.0: power of wave 1 | 5396.1 (40.683) | 5396.1 (41.061) | 1.009 | 7 | 2550 | 6356 |  |
| M5 scan, 1364 tiles, beta 2.0: power of wave 2 | 5419.73 (41.3487) | 5419.73 (41.7155) | 1.009 | 7 | 2550 | 6356 |  |
| M5 scan, 1364 tiles, beta 2.0: power of wave 3 | 4033.11 (25.3751) | 4033.11 (25.7421) | 1.014 | 7 | 2550 | 6356 |  |
| M5 scan, 1364 tiles, beta 2.0: power of wave 4 | 2345.18 (12.3677) | 2345.18 (12.3677) | 1.000 | 7 | 2550 | 6356 |  |
| M5 scan, 1364 tiles, beta 2.0: power of wave 5 | 1739.52 (7.45471) | 1739.52 (7.45471) | 1.000 | 7 | 2550 | 6356 |  |
| M5 scan, 1364 tiles, beta 2.0: power of wave 6 | 1755.7 (7.37041) | 1755.7 (7.3822) | 1.002 | 7 | 2550 | 6356 |  |
| M5 scan, 1364 tiles, beta 2.25: energy per tile | 0.0344783 (4.24469e-05) | 0.0344783 (4.24469e-05) | 1.000 | 7 | 2721 | 7759 |  |
| M5 scan, 1364 tiles, beta 2.25: specific heat | 0.250087 (0.0015093) | 0.250087 (0.0015093) | 1.000 | 7 | 2721 | 7759 |  |
| M5 scan, 1364 tiles, beta 2.25: width W2 | 0.871699 (0.000104688) | 0.871699 (0.00010632) | 1.016 | 7 | 2721 | 7759 |  |
| M5 scan, 1364 tiles, beta 2.25: flippable places per tile | 0.499095 (3.71446e-05) | 0.499095 (3.71446e-05) | 1.000 | 7 | 2721 | 7759 |  |
| M5 scan, 1364 tiles, beta 2.25: mean index | 2.50001 (3.10304e-05) | 2.50001 (3.11548e-05) | 1.004 | 7 |  | 7759 | slow time not given |
| M5 scan, 1364 tiles, beta 2.25: power of wave 1 | 3700.58 (25.7766) | 3700.58 (25.8823) | 1.004 | 7 | 2721 | 7759 |  |
| M5 scan, 1364 tiles, beta 2.25: power of wave 2 | 3737.65 (28.7623) | 3737.65 (28.7623) | 1.000 | 7 | 2721 | 7759 |  |
| M5 scan, 1364 tiles, beta 2.25: power of wave 3 | 2787.06 (16.603) | 2787.06 (16.7415) | 1.008 | 7 | 2721 | 7759 |  |
| M5 scan, 1364 tiles, beta 2.25: power of wave 4 | 1717.22 (8.2943) | 1717.22 (8.3896) | 1.011 | 7 | 2721 | 7759 |  |
| M5 scan, 1364 tiles, beta 2.25: power of wave 5 | 1315.53 (5.14294) | 1315.53 (5.1648) | 1.004 | 7 | 2721 | 7759 |  |
| M5 scan, 1364 tiles, beta 2.25: power of wave 6 | 1308.43 (5.5958) | 1308.43 (5.5958) | 1.000 | 7 | 2721 | 7759 |  |
| M5 scan, 1364 tiles, beta 2.5: energy per tile | 0.0238677 (3.77111e-05) | 0.0238677 (3.77111e-05) | 1.000 | 7 | 2577 | 4843 |  |
| M5 scan, 1364 tiles, beta 2.5: specific heat | 0.224393 (0.00178654) | 0.224393 (0.00178654) | 1.000 | 7 | 2577 | 4843 |  |
| M5 scan, 1364 tiles, beta 2.5: width W2 | 0.857995 (9.46344e-05) | 0.857995 (9.46344e-05) | 1.000 | 7 | 2577 | 4843 |  |
| M5 scan, 1364 tiles, beta 2.5: flippable places per tile | 0.507944 (3.15293e-05) | 0.507944 (3.15293e-05) | 1.000 | 7 | 2577 | 4843 |  |
| M5 scan, 1364 tiles, beta 2.5: mean index | 2.50002 (3.08715e-05) | 2.50002 (3.09168e-05) | 1.001 | 7 |  | 4843 | slow time not given |
| M5 scan, 1364 tiles, beta 2.5: power of wave 1 | 2553.75 (17.4621) | 2553.75 (17.4621) | 1.000 | 7 | 2577 | 4843 |  |
| M5 scan, 1364 tiles, beta 2.5: power of wave 2 | 2555.96 (22.8928) | 2555.96 (22.8928) | 1.000 | 7 | 2577 | 4843 |  |
| M5 scan, 1364 tiles, beta 2.5: power of wave 3 | 1913.96 (10.3613) | 1913.96 (10.4782) | 1.011 | 7 | 2577 | 4843 |  |
| M5 scan, 1364 tiles, beta 2.5: power of wave 4 | 1357.87 (5.9137) | 1357.87 (5.92784) | 1.002 | 7 | 2577 | 4843 |  |
| M5 scan, 1364 tiles, beta 2.5: power of wave 5 | 1038.04 (3.75046) | 1038.04 (3.78114) | 1.008 | 7 | 2577 | 4843 |  |
| M5 scan, 1364 tiles, beta 2.5: power of wave 6 | 1042.66 (3.78947) | 1042.66 (3.83359) | 1.012 | 7 | 2577 | 4843 |  |
| M5 scan, 1364 tiles, beta 3.0: energy per tile | 0.011031 (1.97642e-05) | 0.011031 (1.98497e-05) | 1.004 | 7 | 2627 | 8504 |  |
| M5 scan, 1364 tiles, beta 3.0: specific heat | 0.153317 (0.000866707) | 0.153317 (0.000871724) | 1.006 | 7 | 2627 | 8504 |  |
| M5 scan, 1364 tiles, beta 3.0: width W2 | 0.843758 (3.40059e-05) | 0.843758 (3.40059e-05) | 1.000 | 7 | 2627 | 8504 |  |
| M5 scan, 1364 tiles, beta 3.0: flippable places per tile | 0.518697 (1.67568e-05) | 0.518697 (1.68165e-05) | 1.004 | 7 | 2627 | 8504 |  |
| M5 scan, 1364 tiles, beta 3.0: mean index | 2.49996 (4.05732e-05) | 2.49996 (4.05732e-05) | 1.000 | 7 |  | 8504 | slow time not given |
| M5 scan, 1364 tiles, beta 3.0: power of wave 1 | 1315.23 (12.6092) | 1315.23 (12.6092) | 1.000 | 7 | 2627 | 8504 |  |
| M5 scan, 1364 tiles, beta 3.0: power of wave 2 | 1304.16 (8.75295) | 1304.16 (8.90756) | 1.018 | 7 | 2627 | 8504 |  |
| M5 scan, 1364 tiles, beta 3.0: power of wave 3 | 1016.28 (4.73673) | 1016.28 (4.73673) | 1.000 | 7 | 2627 | 8504 |  |
| M5 scan, 1364 tiles, beta 3.0: power of wave 4 | 1101.63 (5.04314) | 1101.63 (5.04314) | 1.000 | 7 | 2627 | 8504 |  |
| M5 scan, 1364 tiles, beta 3.0: power of wave 5 | 794.866 (2.08581) | 794.866 (2.09288) | 1.003 | 7 | 2627 | 8504 |  |
| M5 scan, 1364 tiles, beta 3.0: power of wave 6 | 804.283 (2.15368) | 804.283 (2.1629) | 1.004 | 7 | 2627 | 8504 |  |
| M5 scan, 1364 tiles, beta 3.5: energy per tile | 0.00526833 (1.96407e-05) | 0.00526833 (1.97495e-05) | 1.006 | 7 | 1047 | 3649 |  |
| M5 scan, 1364 tiles, beta 3.5: specific heat | 0.0875262 (0.000928456) | 0.0875262 (0.000951333) | 1.025 | 7 | 1047 | 3649 | c short |
| M5 scan, 1364 tiles, beta 3.5: width W2 | 0.838431 (2.58439e-05) | 0.838431 (2.58439e-05) | 1.000 | 7 | 1047 | 3649 |  |
| M5 scan, 1364 tiles, beta 3.5: flippable places per tile | 0.52351 (1.67149e-05) | 0.52351 (1.6788e-05) | 1.004 | 7 | 1047 | 3649 |  |
| M5 scan, 1364 tiles, beta 3.5: mean index | 2.49994 (7.35218e-05) | 2.49994 (7.42717e-05) | 1.010 | 7 |  | 3649 | slow time not given |
| M5 scan, 1364 tiles, beta 3.5: power of wave 1 | 842.588 (9.09303) | 842.588 (9.09303) | 1.000 | 7 | 1047 | 3649 | no plateau |
| M5 scan, 1364 tiles, beta 3.5: power of wave 2 | 851.822 (7.85115) | 851.822 (7.85115) | 1.000 | 7 | 1047 | 3649 |  |
| M5 scan, 1364 tiles, beta 3.5: power of wave 3 | 702.86 (3.25369) | 702.86 (3.37467) | 1.037 | 7 | 1047 | 3649 |  |
| M5 scan, 1364 tiles, beta 3.5: power of wave 4 | 1104.83 (5.91984) | 1104.83 (5.91984) | 1.000 | 7 | 1047 | 3649 |  |
| M5 scan, 1364 tiles, beta 3.5: power of wave 5 | 723.164 (1.93511) | 723.164 (1.94196) | 1.004 | 7 | 1047 | 3649 |  |
| M5 scan, 1364 tiles, beta 3.5: power of wave 6 | 720.199 (2.39376) | 720.199 (2.39376) | 1.000 | 7 | 1047 | 3649 |  |
| M5 scan, 1364 tiles, beta 4.0: energy per tile | 0.00290231 (9.92762e-06) | 0.00290231 (9.93854e-06) | 1.001 | 7 | 1009 | 6923 |  |
| M5 scan, 1364 tiles, beta 4.0: specific heat | 0.0455461 (0.000461455) | 0.0455461 (0.000476098) | 1.032 | 7 | 1009 | 6923 |  |
| M5 scan, 1364 tiles, beta 4.0: width W2 | 0.836453 (1.60114e-05) | 0.836453 (1.60114e-05) | 1.000 | 7 | 1009 | 6923 |  |
| M5 scan, 1364 tiles, beta 4.0: flippable places per tile | 0.525496 (9.21941e-06) | 0.525496 (9.264e-06) | 1.005 | 7 | 1009 | 6923 |  |
| M5 scan, 1364 tiles, beta 4.0: mean index | 2.49998 (0.000118803) | 2.49998 (0.000118803) | 1.000 | 7 |  | 6923 | slow time not given, no plateau |
| M5 scan, 1364 tiles, beta 4.0: power of wave 1 | 681.579 (3.85027) | 681.579 (3.89948) | 1.013 | 7 | 1009 | 6923 |  |
| M5 scan, 1364 tiles, beta 4.0: power of wave 2 | 682.299 (4.77415) | 682.299 (4.77415) | 1.000 | 7 | 1009 | 6923 |  |
| M5 scan, 1364 tiles, beta 4.0: power of wave 3 | 592.973 (2.02674) | 592.973 (2.02674) | 1.000 | 7 | 1009 | 6923 |  |
| M5 scan, 1364 tiles, beta 4.0: power of wave 4 | 1132.83 (2.99363) | 1132.83 (3.02504) | 1.010 | 7 | 1009 | 6923 |  |
| M5 scan, 1364 tiles, beta 4.0: power of wave 5 | 692.623 (1.00508) | 692.623 (1.00803) | 1.003 | 7 | 1009 | 6923 |  |
| M5 scan, 1364 tiles, beta 4.0: power of wave 6 | 692.67 (1.21196) | 692.67 (1.21196) | 1.000 | 7 | 1009 | 6923 |  |
| M5 scan, 3571 tiles, beta 0.0: energy per tile | 0.383639 (4.03957e-05) | 0.383639 (4.03957e-05) | 1.000 | 7 | 2517 | 11303 |  |
| M5 scan, 3571 tiles, beta 0.0: specific heat | 0 (3.53553e-13) | 0 (none) |  | 7 | 2517 | 11303 | exact by its factor, no error bar |
| M5 scan, 3571 tiles, beta 0.0: width W2 | 2.0496 (0.00171554) | 2.0496 (0.00171554) | 1.000 | 7 | 2517 | 11303 |  |
| M5 scan, 3571 tiles, beta 0.0: flippable places per tile | 0.277149 (2.07827e-05) | 0.277149 (2.07827e-05) | 1.000 | 7 | 2517 | 11303 |  |
| M5 scan, 3571 tiles, beta 0.0: mean index | 2.49997 (5.4901e-05) | 2.49997 (5.4909e-05) | 1.000 | 7 |  | 11303 | slow time not given |
| M5 scan, 3571 tiles, beta 0.0: power of wave 1 | 548377 (3601.07) | 548377 (3652.57) | 1.014 | 7 | 2517 | 11303 |  |
| M5 scan, 3571 tiles, beta 0.0: power of wave 2 | 538023 (3672.51) | 538023 (3943.8) | 1.074 | 7 | 2517 | 11303 |  |
| M5 scan, 3571 tiles, beta 0.0: power of wave 3 | 391882 (2996) | 391882 (2996) | 1.000 | 7 | 2517 | 11303 |  |
| M5 scan, 3571 tiles, beta 0.0: power of wave 4 | 209145 (938.197) | 209145 (938.197) | 1.000 | 7 | 2517 | 11303 |  |
| M5 scan, 3571 tiles, beta 0.0: power of wave 5 | 143986 (503.633) | 143986 (504.402) | 1.002 | 7 | 2517 | 11303 |  |
| M5 scan, 3571 tiles, beta 0.0: power of wave 6 | 144042 (508.719) | 144042 (509.956) | 1.002 | 7 | 2517 | 11303 |  |
| M5 scan, 3571 tiles, beta 0.25: energy per tile | 0.317156 (4.45383e-05) | 0.317156 (4.45383e-05) | 1.000 | 7 | 2541 | 16893 |  |
| M5 scan, 3571 tiles, beta 0.25: specific heat | 0.0158805 (8.42542e-05) | 0.0158805 (8.42542e-05) | 1.000 | 7 | 2541 | 16893 |  |
| M5 scan, 3571 tiles, beta 0.25: width W2 | 1.75156 (0.00137576) | 1.75156 (0.00137576) | 1.000 | 7 | 2541 | 16893 |  |
| M5 scan, 3571 tiles, beta 0.25: flippable places per tile | 0.311292 (2.12855e-05) | 0.311292 (2.12855e-05) | 1.000 | 7 | 2541 | 16893 |  |
| M5 scan, 3571 tiles, beta 0.25: mean index | 2.50004 (5.05741e-05) | 2.50004 (5.15805e-05) | 1.020 | 7 |  | 16893 | slow time not given |
| M5 scan, 3571 tiles, beta 0.25: power of wave 1 | 414297 (3072.37) | 414297 (3083.54) | 1.004 | 7 | 2541 | 16893 |  |
| M5 scan, 3571 tiles, beta 0.25: power of wave 2 | 413925 (3535.27) | 413925 (3535.27) | 1.000 | 7 | 2541 | 16893 |  |
| M5 scan, 3571 tiles, beta 0.25: power of wave 3 | 294672 (2494.09) | 294672 (2494.09) | 1.000 | 7 | 2541 | 16893 |  |
| M5 scan, 3571 tiles, beta 0.25: power of wave 4 | 157260 (728.102) | 157260 (729.885) | 1.002 | 7 | 2541 | 16893 |  |
| M5 scan, 3571 tiles, beta 0.25: power of wave 5 | 109774 (492.02) | 109774 (492.02) | 1.000 | 7 | 2541 | 16893 |  |
| M5 scan, 3571 tiles, beta 0.25: power of wave 6 | 110335 (446.788) | 110335 (447.941) | 1.003 | 7 | 2541 | 16893 |  |
| M5 scan, 3571 tiles, beta 0.5: energy per tile | 0.257103 (2.94786e-05) | 0.257103 (2.95048e-05) | 1.001 | 7 | 2546 | 16207 |  |
| M5 scan, 3571 tiles, beta 0.5: specific heat | 0.0566549 (0.000284335) | 0.0566549 (0.000299963) | 1.055 | 7 | 2546 | 16207 |  |
| M5 scan, 3571 tiles, beta 0.5: width W2 | 1.50823 (0.000842819) | 1.50823 (0.000844945) | 1.003 | 7 | 2546 | 16207 |  |
| M5 scan, 3571 tiles, beta 0.5: flippable places per tile | 0.344478 (2.07185e-05) | 0.344478 (2.07289e-05) | 1.001 | 7 | 2546 | 16207 |  |
| M5 scan, 3571 tiles, beta 0.5: mean index | 2.50011 (4.5466e-05) | 2.50011 (4.5466e-05) | 1.000 | 7 |  | 16207 | slow time not given |
| M5 scan, 3571 tiles, beta 0.5: power of wave 1 | 302934 (2256.57) | 302934 (2303.65) | 1.021 | 7 | 2546 | 16207 |  |
| M5 scan, 3571 tiles, beta 0.5: power of wave 2 | 306441 (2149.79) | 306441 (2158.26) | 1.004 | 7 | 2546 | 16207 |  |
| M5 scan, 3571 tiles, beta 0.5: power of wave 3 | 221089 (1398.12) | 221089 (1434.5) | 1.026 | 7 | 2546 | 16207 |  |
| M5 scan, 3571 tiles, beta 0.5: power of wave 4 | 116902 (508.083) | 116902 (509.276) | 1.002 | 7 | 2546 | 16207 |  |
| M5 scan, 3571 tiles, beta 0.5: power of wave 5 | 81128.4 (305.527) | 81128.4 (307.414) | 1.006 | 7 | 2546 | 16207 |  |
| M5 scan, 3571 tiles, beta 0.5: power of wave 6 | 81706.9 (372.557) | 81706.9 (372.557) | 1.000 | 7 | 2546 | 16207 |  |
| M5 scan, 3571 tiles, beta 0.75: energy per tile | 0.204399 (2.84731e-05) | 0.204399 (2.85332e-05) | 1.002 | 7 | 2515 | 17634 |  |
| M5 scan, 3571 tiles, beta 0.75: specific heat | 0.109146 (0.000587001) | 0.109146 (0.000587001) | 1.000 | 7 | 2515 | 17634 |  |
| M5 scan, 3571 tiles, beta 0.75: width W2 | 1.3166 (0.00090585) | 1.3166 (0.00090585) | 1.000 | 7 | 2515 | 17634 |  |
| M5 scan, 3571 tiles, beta 0.75: flippable places per tile | 0.375745 (2.08391e-05) | 0.375745 (2.09025e-05) | 1.003 | 7 | 2515 | 17634 |  |
| M5 scan, 3571 tiles, beta 0.75: mean index | 2.50002 (3.95901e-05) | 2.50002 (3.95901e-05) | 1.000 | 7 |  | 17634 | slow time not given |
| M5 scan, 3571 tiles, beta 0.75: power of wave 1 | 220777 (2157.21) | 220777 (2157.21) | 1.000 | 7 | 2515 | 17634 |  |
| M5 scan, 3571 tiles, beta 0.75: power of wave 2 | 218916 (1720.5) | 218916 (1720.5) | 1.000 | 7 | 2515 | 17634 |  |
| M5 scan, 3571 tiles, beta 0.75: power of wave 3 | 160120 (1035.52) | 160120 (1035.52) | 1.000 | 7 | 2515 | 17634 |  |
| M5 scan, 3571 tiles, beta 0.75: power of wave 4 | 84245.6 (426.3) | 84245.6 (426.3) | 1.000 | 7 | 2515 | 17634 |  |
| M5 scan, 3571 tiles, beta 0.75: power of wave 5 | 58867.8 (380.405) | 58867.8 (380.405) | 1.000 | 7 | 2515 | 17634 |  |
| M5 scan, 3571 tiles, beta 0.75: power of wave 6 | 58789.5 (309.977) | 58789.5 (309.977) | 1.000 | 7 | 2515 | 17634 |  |
| M5 scan, 3571 tiles, beta 1.0: energy per tile | 0.159736 (2.67865e-05) | 0.159736 (2.69341e-05) | 1.006 | 7 | 2565 | 20983 |  |
| M5 scan, 3571 tiles, beta 1.0: specific heat | 0.163154 (0.000992964) | 0.163154 (0.000992964) | 1.000 | 7 | 2565 | 20983 |  |
| M5 scan, 3571 tiles, beta 1.0: width W2 | 1.17522 (0.000410612) | 1.17522 (0.000412181) | 1.004 | 7 | 2565 | 20983 |  |
| M5 scan, 3571 tiles, beta 1.0: flippable places per tile | 0.40432 (2.0866e-05) | 0.40432 (2.10967e-05) | 1.011 | 7 | 2565 | 20983 |  |
| M5 scan, 3571 tiles, beta 1.0: mean index | 2.50001 (3.56623e-05) | 2.50001 (3.56623e-05) | 1.000 | 7 |  | 20983 | slow time not given |
| M5 scan, 3571 tiles, beta 1.0: power of wave 1 | 158723 (1077.16) | 158723 (1087.35) | 1.009 | 7 | 2565 | 20983 |  |
| M5 scan, 3571 tiles, beta 1.0: power of wave 2 | 158155 (1009.35) | 158155 (1040.98) | 1.031 | 7 | 2565 | 20983 |  |
| M5 scan, 3571 tiles, beta 1.0: power of wave 3 | 114534 (621.646) | 114534 (623.531) | 1.003 | 7 | 2565 | 20983 |  |
| M5 scan, 3571 tiles, beta 1.0: power of wave 4 | 60193.1 (237.47) | 60193.1 (238.202) | 1.003 | 7 | 2565 | 20983 |  |
| M5 scan, 3571 tiles, beta 1.0: power of wave 5 | 42291 (149.037) | 42291 (150.056) | 1.007 | 7 | 2565 | 20983 |  |
| M5 scan, 3571 tiles, beta 1.0: power of wave 6 | 42110.8 (158.449) | 42110.8 (158.449) | 1.000 | 7 | 2565 | 20983 |  |
| M5 scan, 3571 tiles, beta 1.25: energy per tile | 0.12273 (2.52622e-05) | 0.12273 (2.54771e-05) | 1.009 | 7 | 2515 | 16208 |  |
| M5 scan, 3571 tiles, beta 1.25: specific heat | 0.210447 (0.0010201) | 0.210447 (0.00102811) | 1.008 | 7 | 2515 | 16208 |  |
| M5 scan, 3571 tiles, beta 1.25: width W2 | 1.07102 (0.000321503) | 1.07102 (0.000323614) | 1.007 | 7 | 2515 | 16208 |  |
| M5 scan, 3571 tiles, beta 1.25: flippable places per tile | 0.429944 (2.05095e-05) | 0.429944 (2.06212e-05) | 1.005 | 7 | 2515 | 16208 |  |
| M5 scan, 3571 tiles, beta 1.25: mean index | 2.50001 (2.68966e-05) | 2.50001 (2.69198e-05) | 1.001 | 7 |  | 16208 | slow time not given |
| M5 scan, 3571 tiles, beta 1.25: power of wave 1 | 111908 (772.795) | 111908 (785.911) | 1.017 | 7 | 2515 | 16208 |  |
| M5 scan, 3571 tiles, beta 1.25: power of wave 2 | 109551 (766.824) | 109551 (770.747) | 1.005 | 7 | 2515 | 16208 |  |
| M5 scan, 3571 tiles, beta 1.25: power of wave 3 | 80545.5 (478.577) | 80545.5 (482.916) | 1.009 | 7 | 2515 | 16208 |  |
| M5 scan, 3571 tiles, beta 1.25: power of wave 4 | 42687.5 (261.337) | 42687.5 (261.337) | 1.000 | 7 | 2515 | 16208 |  |
| M5 scan, 3571 tiles, beta 1.25: power of wave 5 | 29895.1 (113.707) | 29895.1 (114.053) | 1.003 | 7 | 2515 | 16208 |  |
| M5 scan, 3571 tiles, beta 1.25: power of wave 6 | 29990.5 (130.9) | 29990.5 (130.9) | 1.000 | 7 | 2515 | 16208 |  |
| M5 scan, 3571 tiles, beta 1.5: energy per tile | 0.0925335 (2.37456e-05) | 0.0925335 (2.38192e-05) | 1.003 | 7 | 2611 | 14184 |  |
| M5 scan, 3571 tiles, beta 1.5: specific heat | 0.243622 (0.00112864) | 0.243622 (0.00114756) | 1.017 | 7 | 2611 | 14184 |  |
| M5 scan, 3571 tiles, beta 1.5: width W2 | 0.996749 (0.00023566) | 0.996749 (0.000237841) | 1.009 | 7 | 2611 | 14184 |  |
| M5 scan, 3571 tiles, beta 1.5: flippable places per tile | 0.452423 (2.01291e-05) | 0.452423 (2.01866e-05) | 1.003 | 7 | 2611 | 14184 |  |
| M5 scan, 3571 tiles, beta 1.5: mean index | 2.5 (4.19547e-05) | 2.5 (4.19547e-05) | 1.000 | 7 |  | 14184 | slow time not given |
| M5 scan, 3571 tiles, beta 1.5: power of wave 1 | 77270.3 (565.872) | 77270.3 (577.803) | 1.021 | 7 | 2611 | 14184 |  |
| M5 scan, 3571 tiles, beta 1.5: power of wave 2 | 77096.3 (555.413) | 77096.3 (556.537) | 1.002 | 7 | 2611 | 14184 |  |
| M5 scan, 3571 tiles, beta 1.5: power of wave 3 | 56065.9 (428.451) | 56065.9 (428.451) | 1.000 | 7 | 2611 | 14184 |  |
| M5 scan, 3571 tiles, beta 1.5: power of wave 4 | 30160.3 (141.745) | 30160.3 (141.745) | 1.000 | 7 | 2611 | 14184 |  |
| M5 scan, 3571 tiles, beta 1.5: power of wave 5 | 21324.1 (91.7804) | 21324.1 (91.7804) | 1.000 | 7 | 2611 | 14184 |  |
| M5 scan, 3571 tiles, beta 1.5: power of wave 6 | 21265 (82.9665) | 21265 (83.0546) | 1.001 | 7 | 2611 | 14184 |  |
| M5 scan, 3571 tiles, beta 1.75: energy per tile | 0.068406 (2.16501e-05) | 0.068406 (2.17117e-05) | 1.003 | 7 | 2591 | 14154 |  |
| M5 scan, 3571 tiles, beta 1.75: specific heat | 0.262342 (0.00189558) | 0.262342 (0.00189558) | 1.000 | 7 | 2591 | 14154 |  |
| M5 scan, 3571 tiles, beta 1.75: width W2 | 0.943797 (0.00016598) | 0.943797 (0.000168381) | 1.014 | 7 | 2591 | 14154 |  |
| M5 scan, 3571 tiles, beta 1.75: flippable places per tile | 0.471349 (1.88788e-05) | 0.471349 (1.89803e-05) | 1.005 | 7 | 2591 | 14154 |  |
| M5 scan, 3571 tiles, beta 1.75: mean index | 2.49997 (2.12406e-05) | 2.49997 (2.12406e-05) | 1.000 | 7 |  | 14154 | slow time not given |
| M5 scan, 3571 tiles, beta 1.75: power of wave 1 | 52950.7 (367.458) | 52950.7 (372.847) | 1.015 | 7 | 2591 | 14154 |  |
| M5 scan, 3571 tiles, beta 1.75: power of wave 2 | 52722.9 (369.121) | 52722.9 (370.239) | 1.003 | 7 | 2591 | 14154 |  |
| M5 scan, 3571 tiles, beta 1.75: power of wave 3 | 38957.8 (231.259) | 38957.8 (232.397) | 1.005 | 7 | 2591 | 14154 |  |
| M5 scan, 3571 tiles, beta 1.75: power of wave 4 | 21042.1 (94.3667) | 21042.1 (96.992) | 1.028 | 7 | 2591 | 14154 |  |
| M5 scan, 3571 tiles, beta 1.75: power of wave 5 | 14902.6 (56.0571) | 14902.6 (56.2575) | 1.004 | 7 | 2591 | 14154 |  |
| M5 scan, 3571 tiles, beta 1.75: power of wave 6 | 14853.9 (64.7968) | 14853.9 (64.7968) | 1.000 | 7 | 2591 | 14154 |  |
| M5 scan, 3571 tiles, beta 2.0: energy per tile | 0.0495309 (2.11679e-05) | 0.0495309 (2.14656e-05) | 1.014 | 7 | 2563 | 10998 |  |
| M5 scan, 3571 tiles, beta 2.0: specific heat | 0.264854 (0.00129695) | 0.264854 (0.00129695) | 1.000 | 7 | 2563 | 10998 |  |
| M5 scan, 3571 tiles, beta 2.0: width W2 | 0.90666 (0.000128262) | 0.90666 (0.000128262) | 1.000 | 7 | 2563 | 10998 |  |
| M5 scan, 3571 tiles, beta 2.0: flippable places per tile | 0.486678 (1.84341e-05) | 0.486678 (1.84341e-05) | 1.000 | 7 | 2563 | 10998 |  |
| M5 scan, 3571 tiles, beta 2.0: mean index | 2.5 (1.85425e-05) | 2.5 (1.8607e-05) | 1.003 | 7 |  | 10998 | slow time not given |
| M5 scan, 3571 tiles, beta 2.0: power of wave 1 | 35675.4 (364.729) | 35675.4 (364.729) | 1.000 | 7 | 2563 | 10998 |  |
| M5 scan, 3571 tiles, beta 2.0: power of wave 2 | 35566.1 (262.396) | 35566.1 (265.173) | 1.011 | 7 | 2563 | 10998 |  |
| M5 scan, 3571 tiles, beta 2.0: power of wave 3 | 26554.6 (160.038) | 26554.6 (163.551) | 1.022 | 7 | 2563 | 10998 |  |
| M5 scan, 3571 tiles, beta 2.0: power of wave 4 | 14443.2 (88.3211) | 14443.2 (88.3211) | 1.000 | 7 | 2563 | 10998 |  |
| M5 scan, 3571 tiles, beta 2.0: power of wave 5 | 10477.7 (42.1537) | 10477.7 (42.1537) | 1.000 | 7 | 2563 | 10998 |  |
| M5 scan, 3571 tiles, beta 2.0: power of wave 6 | 10414.1 (50.8637) | 10414.1 (50.8637) | 1.000 | 7 | 2563 | 10998 |  |
| M5 scan, 3571 tiles, beta 2.25: energy per tile | 0.0352004 (1.94328e-05) | 0.0352004 (1.97704e-05) | 1.017 | 7 | 2637 | 8573 |  |
| M5 scan, 3571 tiles, beta 2.25: specific heat | 0.251719 (0.00132196) | 0.251719 (0.00134994) | 1.021 | 7 | 2637 | 8573 |  |
| M5 scan, 3571 tiles, beta 2.25: width W2 | 0.881529 (9.31188e-05) | 0.881529 (9.41769e-05) | 1.011 | 7 | 2637 | 8573 |  |
| M5 scan, 3571 tiles, beta 2.25: flippable places per tile | 0.498519 (1.67036e-05) | 0.498519 (1.69154e-05) | 1.013 | 7 | 2637 | 8573 |  |
| M5 scan, 3571 tiles, beta 2.25: mean index | 2.50001 (2.247e-05) | 2.50001 (2.247e-05) | 1.000 | 7 |  | 8573 | slow time not given |
| M5 scan, 3571 tiles, beta 2.25: power of wave 1 | 24074.2 (175.76) | 24074.2 (177.068) | 1.007 | 7 | 2637 | 8573 |  |
| M5 scan, 3571 tiles, beta 2.25: power of wave 2 | 24081 (181.789) | 24081 (181.789) | 1.000 | 7 | 2637 | 8573 |  |
| M5 scan, 3571 tiles, beta 2.25: power of wave 3 | 17843.4 (110.807) | 17843.4 (111.635) | 1.007 | 7 | 2637 | 8573 |  |
| M5 scan, 3571 tiles, beta 2.25: power of wave 4 | 10028.6 (54.0809) | 10028.6 (54.0809) | 1.000 | 7 | 2637 | 8573 |  |
| M5 scan, 3571 tiles, beta 2.25: power of wave 5 | 7309.36 (29.7362) | 7309.36 (29.8795) | 1.005 | 7 | 2637 | 8573 |  |
| M5 scan, 3571 tiles, beta 2.25: power of wave 6 | 7361.26 (33.3567) | 7361.26 (33.3567) | 1.000 | 7 | 2637 | 8573 |  |
| M5 scan, 3571 tiles, beta 2.5: energy per tile | 0.0245548 (1.77793e-05) | 0.0245548 (1.78684e-05) | 1.005 | 7 | 2567 | 7914 |  |
| M5 scan, 3571 tiles, beta 2.5: specific heat | 0.223704 (0.00112331) | 0.223704 (0.0012014) | 1.070 | 7 | 2567 | 7914 |  |
| M5 scan, 3571 tiles, beta 2.5: width W2 | 0.864675 (6.50132e-05) | 0.864675 (6.5941e-05) | 1.014 | 7 | 2567 | 7914 |  |
| M5 scan, 3571 tiles, beta 2.5: flippable places per tile | 0.5074 (1.5078e-05) | 0.5074 (1.51153e-05) | 1.002 | 7 | 2567 | 7914 |  |
| M5 scan, 3571 tiles, beta 2.5: mean index | 2.49999 (1.68668e-05) | 2.49999 (1.69174e-05) | 1.003 | 7 |  | 7914 | slow time not given |
| M5 scan, 3571 tiles, beta 2.5: power of wave 1 | 16088.4 (115.965) | 16088.4 (117.098) | 1.010 | 7 | 2567 | 7914 |  |
| M5 scan, 3571 tiles, beta 2.5: power of wave 2 | 16161.9 (114.816) | 16161.9 (115.061) | 1.002 | 7 | 2567 | 7914 |  |
| M5 scan, 3571 tiles, beta 2.5: power of wave 3 | 12057.8 (75.7978) | 12057.8 (77.4032) | 1.021 | 7 | 2567 | 7914 |  |
| M5 scan, 3571 tiles, beta 2.5: power of wave 4 | 6951.46 (33.205) | 6951.46 (33.2825) | 1.002 | 7 | 2567 | 7914 |  |
| M5 scan, 3571 tiles, beta 2.5: power of wave 5 | 5184.66 (21.0769) | 5184.66 (21.1131) | 1.002 | 7 | 2567 | 7914 |  |
| M5 scan, 3571 tiles, beta 2.5: power of wave 6 | 5205.78 (21.7139) | 5205.78 (21.7944) | 1.004 | 7 | 2567 | 7914 |  |
| M5 scan, 3571 tiles, beta 3.0: energy per tile | 0.0113455 (1.28715e-05) | 0.0113455 (1.31045e-05) | 1.018 | 7 | 2575 | 9461 |  |
| M5 scan, 3571 tiles, beta 3.0: specific heat | 0.16547 (0.000929439) | 0.16547 (0.00094545) | 1.017 | 7 | 2575 | 9461 |  |
| M5 scan, 3571 tiles, beta 3.0: width W2 | 0.846471 (2.9325e-05) | 0.846471 (2.95664e-05) | 1.008 | 7 | 2575 | 9461 |  |
| M5 scan, 3571 tiles, beta 3.0: flippable places per tile | 0.518457 (1.08078e-05) | 0.518457 (1.10159e-05) | 1.019 | 7 | 2575 | 9461 |  |
| M5 scan, 3571 tiles, beta 3.0: mean index | 2.5 (2.29904e-05) | 2.5 (2.29904e-05) | 1.000 | 7 |  | 9461 | slow time not given |
| M5 scan, 3571 tiles, beta 3.0: power of wave 1 | 7170.04 (46.6721) | 7170.04 (46.9839) | 1.007 | 7 | 2575 | 9461 |  |
| M5 scan, 3571 tiles, beta 3.0: power of wave 2 | 7185.02 (47.8863) | 7185.02 (48.5199) | 1.013 | 7 | 2575 | 9461 |  |
| M5 scan, 3571 tiles, beta 3.0: power of wave 3 | 5389.76 (28.6275) | 5389.76 (29.109) | 1.017 | 7 | 2575 | 9461 |  |
| M5 scan, 3571 tiles, beta 3.0: power of wave 4 | 3734.73 (19.6804) | 3734.73 (19.6804) | 1.000 | 7 | 2575 | 9461 |  |
| M5 scan, 3571 tiles, beta 3.0: power of wave 5 | 2907.66 (14.3218) | 2907.66 (14.3218) | 1.000 | 7 | 2575 | 9461 |  |
| M5 scan, 3571 tiles, beta 3.0: power of wave 6 | 2894.17 (13.8247) | 2894.17 (13.8247) | 1.000 | 7 | 2575 | 9461 |  |
| M5 scan, 3571 tiles, beta 3.5: energy per tile | 0.00501582 (1.70399e-05) | 0.00501582 (1.70399e-05) | 1.000 | 7 | 1021 | 2907 |  |
| M5 scan, 3571 tiles, beta 3.5: specific heat | 0.0996472 (0.000987653) | 0.0996472 (0.000987653) | 1.000 | 7 | 1021 | 2907 | c short |
| M5 scan, 3571 tiles, beta 3.5: width W2 | 0.839441 (2.45798e-05) | 0.839441 (2.5035e-05) | 1.019 | 7 | 1021 | 2907 |  |
| M5 scan, 3571 tiles, beta 3.5: flippable places per tile | 0.523733 (1.41142e-05) | 0.523733 (1.41142e-05) | 1.000 | 7 | 1021 | 2907 |  |
| M5 scan, 3571 tiles, beta 3.5: mean index | 2.49994 (4.62824e-05) | 2.49994 (4.62824e-05) | 1.000 | 7 |  | 2907 | slow time not given |
| M5 scan, 3571 tiles, beta 3.5: power of wave 1 | 3581.64 (49.3134) | 3581.64 (49.3134) | 1.000 | 7 | 1021 | 2907 | no plateau |
| M5 scan, 3571 tiles, beta 3.5: power of wave 2 | 3560 (42.2866) | 3560 (44.0869) | 1.043 | 7 | 1021 | 2907 | no plateau |
| M5 scan, 3571 tiles, beta 3.5: power of wave 3 | 2760.56 (20.9498) | 2760.56 (21.343) | 1.019 | 7 | 1021 | 2907 | no plateau |
| M5 scan, 3571 tiles, beta 3.5: power of wave 4 | 2946.5 (23.2595) | 2946.5 (23.3743) | 1.005 | 7 | 1021 | 2907 | no plateau |
| M5 scan, 3571 tiles, beta 3.5: power of wave 5 | 2156.12 (11.7554) | 2156.12 (11.7554) | 1.000 | 7 | 1021 | 2907 |  |
| M5 scan, 3571 tiles, beta 3.5: power of wave 6 | 2171.51 (10.4493) | 2171.51 (10.4493) | 1.000 | 7 | 1021 | 2907 |  |
| M5 scan, 304 tiles, beta 1.0: energy per tile | 0.160393 (0.000151905) | 0.160393 (0.000151905) | 1.000 | 7 | 2789 | 6495 |  |
| M5 scan, 304 tiles, beta 1.0: specific heat | 0.157365 (0.000895222) | 0.157365 (0.00092992) | 1.039 | 7 | 2789 | 6495 |  |
| M5 scan, 304 tiles, beta 1.0: width W2 | 1.0229 (0.000483663) | 1.0229 (0.000485912) | 1.005 | 7 | 2789 | 6495 |  |
| M5 scan, 304 tiles, beta 1.0: flippable places per tile | 0.403686 (0.000105013) | 0.403686 (0.000105013) | 1.000 | 7 | 2789 | 6495 |  |
| M5 scan, 304 tiles, beta 1.0: mean index | 2.49997 (0.000130615) | 2.49997 (0.000130615) | 1.000 | 7 |  | 6495 | slow time not given |
| M5 scan, 304 tiles, beta 1.0: power of wave 1 | 1200.51 (8.55523) | 1200.51 (8.55523) | 1.000 | 7 | 2789 | 6495 |  |
| M5 scan, 304 tiles, beta 1.0: power of wave 2 | 1205.38 (7.89012) | 1205.38 (7.90615) | 1.002 | 7 | 2789 | 6495 |  |
| M5 scan, 304 tiles, beta 1.0: power of wave 3 | 870.894 (5.77834) | 870.894 (5.77834) | 1.000 | 7 | 2789 | 6495 |  |
| M5 scan, 304 tiles, beta 1.0: power of wave 4 | 498.205 (2.46208) | 498.205 (2.47846) | 1.007 | 7 | 2789 | 6495 |  |
| M5 scan, 304 tiles, beta 1.0: power of wave 5 | 355.859 (1.43108) | 355.859 (1.43342) | 1.002 | 7 | 2789 | 6495 |  |
| M5 scan, 304 tiles, beta 1.0: power of wave 6 | 353.295 (1.44043) | 353.295 (1.44454) | 1.003 | 7 | 2789 | 6495 |  |
| M5 scan, 684 tiles, beta 1.0: energy per tile | 0.16279 (8.65877e-05) | 0.16279 (8.65877e-05) | 1.000 | 7 | 2647 | 9687 |  |
| M5 scan, 684 tiles, beta 1.0: specific heat | 0.154986 (0.000846071) | 0.154986 (0.00087299) | 1.032 | 7 | 2647 | 9687 |  |
| M5 scan, 684 tiles, beta 1.0: width W2 | 1.0765 (0.000537291) | 1.0765 (0.000537291) | 1.000 | 7 | 2647 | 9687 |  |
| M5 scan, 684 tiles, beta 1.0: flippable places per tile | 0.40212 (6.99965e-05) | 0.40212 (6.99965e-05) | 1.000 | 7 | 2647 | 9687 |  |
| M5 scan, 684 tiles, beta 1.0: mean index | 2.5 (7.48511e-05) | 2.5 (7.5475e-05) | 1.008 | 7 |  | 9687 | slow time not given |
| M5 scan, 684 tiles, beta 1.0: power of wave 1 | 5985.79 (44.25) | 5985.79 (45.1377) | 1.020 | 7 | 2647 | 9687 |  |
| M5 scan, 684 tiles, beta 1.0: power of wave 2 | 6027.56 (49.6793) | 6027.56 (49.6793) | 1.000 | 7 | 2647 | 9687 |  |
| M5 scan, 684 tiles, beta 1.0: power of wave 3 | 4306.36 (26.4501) | 4306.36 (26.8979) | 1.017 | 7 | 2647 | 9687 |  |
| M5 scan, 684 tiles, beta 1.0: power of wave 4 | 2377.36 (11.0782) | 2377.36 (11.117) | 1.004 | 7 | 2647 | 9687 |  |
| M5 scan, 684 tiles, beta 1.0: power of wave 5 | 1679.98 (6.67839) | 1679.98 (6.68779) | 1.001 | 7 | 2647 | 9687 |  |
| M5 scan, 684 tiles, beta 1.0: power of wave 6 | 1677.01 (6.64099) | 1677.01 (6.66155) | 1.003 | 7 | 2647 | 9687 |  |
| M5 scan, 796 tiles, beta 1.0: energy per tile | 0.159055 (8.95905e-05) | 0.159055 (8.95905e-05) | 1.000 | 7 | 2510 | 10222 |  |
| M5 scan, 796 tiles, beta 1.0: specific heat | 0.163711 (0.000920498) | 0.163711 (0.000928538) | 1.009 | 7 | 2510 | 10222 |  |
| M5 scan, 796 tiles, beta 1.0: width W2 | 1.08108 (0.000736627) | 1.08108 (0.000736627) | 1.000 | 7 | 2510 | 10222 |  |
| M5 scan, 796 tiles, beta 1.0: flippable places per tile | 0.404753 (5.5469e-05) | 0.404753 (5.5469e-05) | 1.000 | 7 | 2510 | 10222 |  |
| M5 scan, 796 tiles, beta 1.0: mean index | 2.5002 (6.73343e-05) | 2.5002 (6.75208e-05) | 1.003 | 7 |  | 10222 | slow time not given |
| M5 scan, 796 tiles, beta 1.0: power of wave 1 | 7784.84 (55.0413) | 7784.84 (55.0413) | 1.000 | 7 | 2510 | 10222 |  |
| M5 scan, 796 tiles, beta 1.0: power of wave 2 | 8024.12 (80.3297) | 8024.12 (80.3297) | 1.000 | 7 | 2510 | 10222 |  |
| M5 scan, 796 tiles, beta 1.0: power of wave 3 | 5718.34 (33.7201) | 5718.34 (33.7583) | 1.001 | 7 | 2510 | 10222 |  |
| M5 scan, 796 tiles, beta 1.0: power of wave 4 | 3113.88 (15.5616) | 3113.88 (15.5616) | 1.000 | 7 | 2510 | 10222 |  |
| M5 scan, 796 tiles, beta 1.0: power of wave 5 | 2196.26 (9.13402) | 2196.26 (9.13402) | 1.000 | 7 | 2510 | 10222 |  |
| M5 scan, 796 tiles, beta 1.0: power of wave 6 | 2216.6 (10.0461) | 2216.6 (10.0461) | 1.000 | 7 | 2510 | 10222 |  |
| M5 grid, 29 tiles, beta 0.0: energy per tile | 0.35114 (9.26078e-05) | 0.35114 (9.27221e-05) | 1.001 | 7 | 146843 | 333696 |  |
| M5 grid, 29 tiles, beta 0.0: specific heat | 0 (3.53553e-13) | 0 (none) |  | 7 | 146843 | 333696 | exact by its factor, no error bar |
| M5 grid, 29 tiles, beta 0.25: energy per tile | 0.282886 (7.57502e-05) | 0.282886 (7.59921e-05) | 1.003 | 7 | 211852 | 453051 |  |
| M5 grid, 29 tiles, beta 0.25: specific heat | 0.0157176 (1.69952e-05) | 0.0157176 (1.69952e-05) | 1.000 | 7 | 211852 | 453051 |  |
| M5 grid, 29 tiles, beta 0.5: energy per tile | 0.226315 (6.09935e-05) | 0.226315 (6.10091e-05) | 1.000 | 7 | 287558 | 553920 |  |
| M5 grid, 29 tiles, beta 0.5: specific heat | 0.0507208 (5.1924e-05) | 0.0507208 (5.1924e-05) | 1.000 | 7 | 287558 | 553920 |  |
| M5 grid, 29 tiles, beta 0.75: energy per tile | 0.181287 (5.1934e-05) | 0.181287 (5.19529e-05) | 1.000 | 7 | 313223 | 610276 |  |
| M5 grid, 29 tiles, beta 0.75: specific heat | 0.0892174 (7.9744e-05) | 0.0892174 (8.14821e-05) | 1.022 | 7 | 313223 | 610276 |  |
| M5 grid, 29 tiles, beta 1.0: energy per tile | 0.146526 (4.82999e-05) | 0.146526 (4.82999e-05) | 1.000 | 7 | 319172 | 628138 |  |
| M5 grid, 29 tiles, beta 1.0: specific heat | 0.119885 (0.000141829) | 0.119885 (0.000141829) | 1.000 | 7 | 319172 | 628138 |  |
| M5 grid, 29 tiles, beta 1.25: energy per tile | 0.120825 (5.20917e-05) | 0.120825 (5.20917e-05) | 1.000 | 7 | 320581 | 624794 |  |
| M5 grid, 29 tiles, beta 1.25: specific heat | 0.135316 (0.000143213) | 0.135316 (0.000143213) | 1.000 | 7 | 320581 | 624794 |  |
| M5 grid, 29 tiles, beta 1.5: energy per tile | 0.102664 (3.17539e-05) | 0.102664 (3.1768e-05) | 1.000 | 7 | 322019 | 614364 |  |
| M5 grid, 29 tiles, beta 1.5: specific heat | 0.134553 (0.000154585) | 0.134553 (0.000160032) | 1.035 | 7 | 322019 | 614364 |  |
| M5 grid, 29 tiles, beta 1.75: energy per tile | 0.0903824 (2.57291e-05) | 0.0903824 (2.57311e-05) | 1.000 | 7 | 324738 | 604020 |  |
| M5 grid, 29 tiles, beta 1.75: specific heat | 0.121472 (0.000175733) | 0.121472 (0.000175733) | 1.000 | 7 | 324738 | 604020 |  |
| M5 grid, 29 tiles, beta 2.0: energy per tile | 0.0823523 (2.08508e-05) | 0.0823523 (2.08519e-05) | 1.000 | 7 | 328550 | 596042 |  |
| M5 grid, 29 tiles, beta 2.0: specific heat | 0.10209 (0.000154465) | 0.10209 (0.000157501) | 1.020 | 7 | 328550 | 596042 |  |
| M5 grid, 29 tiles, beta 2.25: energy per tile | 0.0772419 (1.66228e-05) | 0.0772419 (1.66284e-05) | 1.000 | 7 | 332754 | 590525 |  |
| M5 grid, 29 tiles, beta 2.25: specific heat | 0.0812315 (0.000155609) | 0.0812315 (0.000159477) | 1.025 | 7 | 332754 | 590525 |  |
| M5 grid, 29 tiles, beta 2.5: energy per tile | 0.0740478 (1.31445e-05) | 0.0740478 (1.31521e-05) | 1.001 | 7 | 336649 | 586919 |  |
| M5 grid, 29 tiles, beta 2.5: specific heat | 0.0623802 (0.000167487) | 0.0623802 (0.000173636) | 1.037 | 7 | 336649 | 586919 |  |
| M5 grid, 29 tiles, beta 3.0: energy per tile | 0.0708483 (8.56174e-06) | 0.0708483 (8.56174e-06) | 1.000 | 7 | 342145 | 583210 |  |
| M5 grid, 29 tiles, beta 3.0: specific heat | 0.0336845 (0.000151243) | 0.0336845 (0.000151243) | 1.000 | 7 | 342145 | 583210 |  |
| M5 grid, 29 tiles, beta 3.5: energy per tile | 0.069662 (5.05583e-06) | 0.069662 (5.11373e-06) | 1.011 | 7 | 344766 | 581797 |  |
| M5 grid, 29 tiles, beta 3.5: specific heat | 0.0170189 (0.000129371) | 0.0170189 (0.000133441) | 1.031 | 7 | 344766 | 581797 |  |
| M5 grid, 29 tiles, beta 4.0: energy per tile | 0.0692269 (3.15743e-06) | 0.0692269 (3.21345e-06) | 1.018 | 7 | 345815 | 581271 |  |
| M5 grid, 29 tiles, beta 4.0: specific heat | 0.00835315 (0.000100527) | 0.00835315 (0.000105627) | 1.051 | 7 | 345815 | 581271 |  |
| M5 grid, 29 tiles, beta 5.0: energy per tile | 0.0690007 (5.40112e-07) | 0.0690007 (5.40112e-07) | 1.000 | 7 | 1731778 | 2905021 |  |
| M5 grid, 29 tiles, beta 5.0: specific heat | 0.00175966 (2.67546e-05) | 0.00175966 (2.67546e-05) | 1.000 | 7 | 1731778 | 2905021 |  |
| M5 grid, 29 tiles, beta 6.0: energy per tile | 0.0689702 (2.40034e-07) | 0.0689702 (2.40034e-07) | 1.000 | 7 | 1732146 | 2904840 |  |
| M5 grid, 29 tiles, beta 6.0: specific heat | 0.000340735 (1.72801e-05) | 0.000340735 (1.72801e-05) | 1.000 | 7 | 1732146 | 2904840 |  |
| M5 longer chains, 1364 tiles, beta 3.5: energy per tile | 0.00526085 (9.8355e-06) | 0.00526085 (9.88354e-06) | 1.005 | 7 | 4189 | 14595 |  |
| M5 longer chains, 1364 tiles, beta 3.5: specific heat | 0.0877727 (0.000452639) | 0.0877727 (0.000452639) | 1.000 | 7 | 4189 | 14595 |  |
| M5 longer chains, 1364 tiles, beta 3.5: width W2 | 0.83843 (1.47843e-05) | 0.83843 (1.47843e-05) | 1.000 | 7 | 4189 | 14595 |  |
| M5 longer chains, 1364 tiles, beta 3.5: flippable places per tile | 0.523529 (8.60701e-06) | 0.523529 (8.69585e-06) | 1.010 | 7 | 4189 | 14595 |  |
| M5 longer chains, 1364 tiles, beta 3.5: mean index | 2.50003 (3.66763e-05) | 2.50003 (3.66763e-05) | 1.000 | 7 |  | 14595 | slow time not given |
| M5 longer chains, 1364 tiles, beta 3.5: power of wave 1 | 855.558 (5.47846) | 855.558 (5.47846) | 1.000 | 7 | 4189 | 14595 |  |
| M5 longer chains, 1364 tiles, beta 3.5: power of wave 2 | 848.177 (3.89869) | 848.177 (4.18345) | 1.073 | 7 | 4189 | 14595 |  |
| M5 longer chains, 1364 tiles, beta 3.5: power of wave 3 | 699.038 (2.17128) | 699.038 (2.17128) | 1.000 | 7 | 4189 | 14595 |  |
| M5 longer chains, 1364 tiles, beta 3.5: power of wave 4 | 1107.1 (3.32408) | 1107.1 (3.32408) | 1.000 | 7 | 4189 | 14595 |  |
| M5 longer chains, 1364 tiles, beta 3.5: power of wave 5 | 722.887 (0.985723) | 722.887 (0.993747) | 1.008 | 7 | 4189 | 14595 |  |
| M5 longer chains, 1364 tiles, beta 3.5: power of wave 6 | 722.174 (0.975833) | 722.174 (0.977374) | 1.002 | 7 | 4189 | 14595 |  |
| M5 longer chains, 3571 tiles, beta 3.5: energy per tile | 0.00502672 (7.33733e-06) | 0.00502672 (7.40947e-06) | 1.010 | 7 | 4086 | 11628 |  |
| M5 longer chains, 3571 tiles, beta 3.5: specific heat | 0.101109 (0.00046092) | 0.101109 (0.000470799) | 1.021 | 7 | 4086 | 11628 |  |
| M5 longer chains, 3571 tiles, beta 3.5: width W2 | 0.839433 (1.26363e-05) | 0.839433 (1.28038e-05) | 1.013 | 7 | 4086 | 11628 |  |
| M5 longer chains, 3571 tiles, beta 3.5: flippable places per tile | 0.523724 (6.15642e-06) | 0.523724 (6.18173e-06) | 1.004 | 7 | 4086 | 11628 |  |
| M5 longer chains, 3571 tiles, beta 3.5: mean index | 2.50001 (2.54001e-05) | 2.50001 (2.54001e-05) | 1.000 | 7 |  | 11628 | slow time not given |
| M5 longer chains, 3571 tiles, beta 3.5: power of wave 1 | 3558 (22.1746) | 3558 (22.67) | 1.022 | 7 | 4086 | 11628 |  |
| M5 longer chains, 3571 tiles, beta 3.5: power of wave 2 | 3588.79 (23.1407) | 3588.79 (23.7373) | 1.026 | 7 | 4086 | 11628 |  |
| M5 longer chains, 3571 tiles, beta 3.5: power of wave 3 | 2769.79 (10.8721) | 2769.79 (10.9335) | 1.006 | 7 | 4086 | 11628 |  |
| M5 longer chains, 3571 tiles, beta 3.5: power of wave 4 | 2927.15 (11.3631) | 2927.15 (11.3923) | 1.003 | 7 | 4086 | 11628 |  |
| M5 longer chains, 3571 tiles, beta 3.5: power of wave 5 | 2155.03 (5.34109) | 2155.03 (5.50288) | 1.030 | 7 | 4086 | 11628 |  |
| M5 longer chains, 3571 tiles, beta 3.5: power of wave 6 | 2154.31 (5.01966) | 2154.31 (5.02895) | 1.002 | 7 | 4086 | 11628 |  |
| M5 addendum, 9349 tiles, beta 2.5: energy per tile | 0.0248424 (1.10164e-05) | 0.0248424 (1.10781e-05) | 1.006 | 7 | 2004 | 9135 |  |
| M5 addendum, 9349 tiles, beta 2.5: specific heat | 0.226099 (0.00123118) | 0.226099 (0.00129003) | 1.048 | 7 | 2004 | 9135 |  |
| M5 addendum, 9349 tiles, beta 2.5: width W2 | 0.870961 (0.000101741) | 0.870961 (0.000101741) | 1.000 | 7 | 2004 | 9135 |  |
| M5 addendum, 9349 tiles, beta 2.5: flippable places per tile | 0.507178 (9.55234e-06) | 0.507178 (9.60759e-06) | 1.006 | 7 | 2004 | 9135 |  |
| M5 addendum, 9349 tiles, beta 2.5: mean index | 2.50001 (1.08928e-05) | 2.50001 (1.09073e-05) | 1.001 | 7 |  | 9135 | slow time not given |
| M5 addendum, 9349 tiles, beta 2.5: power of wave 1 | 106800 (1133.2) | 106800 (1133.2) | 1.000 | 7 | 2004 | 9135 |  |
| M5 addendum, 9349 tiles, beta 2.5: power of wave 2 | 108168 (1009.28) | 108168 (1021.81) | 1.012 | 7 | 2004 | 9135 | no plateau |
| M5 addendum, 9349 tiles, beta 2.5: power of wave 3 | 78713.8 (653.885) | 78713.8 (653.885) | 1.000 | 7 | 2004 | 9135 |  |
| M5 addendum, 9349 tiles, beta 2.5: power of wave 4 | 42788.7 (240.29) | 42788.7 (241.806) | 1.006 | 7 | 2004 | 9135 |  |
| M5 addendum, 9349 tiles, beta 2.5: power of wave 5 | 31034.8 (191.492) | 31034.8 (191.492) | 1.000 | 7 | 2004 | 9135 |  |
| M5 addendum, 9349 tiles, beta 2.5: power of wave 6 | 31114.3 (155.042) | 31114.3 (155.685) | 1.004 | 7 | 2004 | 9135 |  |
| M5 addendum, 9349 tiles, beta 3.0: energy per tile | 0.0116181 (8.77552e-06) | 0.0116181 (8.77552e-06) | 1.000 | 7 | 2009 | 7291 |  |
| M5 addendum, 9349 tiles, beta 3.0: specific heat | 0.164734 (0.00115574) | 0.164734 (0.00115574) | 1.000 | 7 | 2009 | 7291 |  |
| M5 addendum, 9349 tiles, beta 3.0: width W2 | 0.84923 (2.80922e-05) | 0.84923 (2.80922e-05) | 1.000 | 7 | 2009 | 7291 |  |
| M5 addendum, 9349 tiles, beta 3.0: flippable places per tile | 0.518241 (6.54168e-06) | 0.518241 (6.56061e-06) | 1.003 | 7 | 2009 | 7291 |  |
| M5 addendum, 9349 tiles, beta 3.0: mean index | 2.5 (1.0132e-05) | 2.5 (1.0146e-05) | 1.001 | 7 |  | 7291 | slow time not given |
| M5 addendum, 9349 tiles, beta 3.0: power of wave 1 | 45090.6 (361.207) | 45090.6 (361.207) | 1.000 | 7 | 2009 | 7291 |  |
| M5 addendum, 9349 tiles, beta 3.0: power of wave 2 | 45348.1 (315.483) | 45348.1 (324.029) | 1.027 | 7 | 2009 | 7291 |  |
| M5 addendum, 9349 tiles, beta 3.0: power of wave 3 | 33605.8 (200.669) | 33605.8 (204.707) | 1.020 | 7 | 2009 | 7291 |  |
| M5 addendum, 9349 tiles, beta 3.0: power of wave 4 | 19658.5 (93.25) | 19658.5 (93.5185) | 1.003 | 7 | 2009 | 7291 |  |
| M5 addendum, 9349 tiles, beta 3.0: power of wave 5 | 14628.9 (59.2418) | 14628.9 (59.3502) | 1.002 | 7 | 2009 | 7291 |  |
| M5 addendum, 9349 tiles, beta 3.0: power of wave 6 | 14586.3 (94.4603) | 14586.3 (94.4603) | 1.000 | 7 | 2009 | 7291 |  |
| M5 addendum, 9349 tiles, beta 3.5: energy per tile | 0.00515891 (5.90099e-06) | 0.00515891 (5.93763e-06) | 1.006 | 7 | 2006 | 6059 |  |
| M5 addendum, 9349 tiles, beta 3.5: specific heat | 0.10522 (0.000934259) | 0.10522 (0.000934259) | 1.000 | 7 | 2006 | 6059 |  |
| M5 addendum, 9349 tiles, beta 3.5: width W2 | 0.840518 (1.40834e-05) | 0.840518 (1.42501e-05) | 1.012 | 7 | 2006 | 6059 |  |
| M5 addendum, 9349 tiles, beta 3.5: flippable places per tile | 0.523623 (4.9193e-06) | 0.523623 (4.94221e-06) | 1.005 | 7 | 2006 | 6059 |  |
| M5 addendum, 9349 tiles, beta 3.5: mean index | 2.50002 (1.36055e-05) | 2.50002 (1.36486e-05) | 1.003 | 7 |  | 6059 | slow time not given |
| M5 addendum, 9349 tiles, beta 3.5: power of wave 1 | 19704.8 (161.317) | 19704.8 (165.34) | 1.025 | 7 | 2006 | 6059 |  |
| M5 addendum, 9349 tiles, beta 3.5: power of wave 2 | 19378.3 (158.117) | 19378.3 (159.269) | 1.007 | 7 | 2006 | 6059 |  |
| M5 addendum, 9349 tiles, beta 3.5: power of wave 3 | 14614.9 (94.0401) | 14614.9 (95.9606) | 1.020 | 7 | 2006 | 6059 |  |
| M5 addendum, 9349 tiles, beta 3.5: power of wave 4 | 10141.6 (57.437) | 10141.6 (58.1883) | 1.013 | 7 | 2006 | 6059 |  |
| M5 addendum, 9349 tiles, beta 3.5: power of wave 5 | 7906.77 (33.7735) | 7906.77 (34.1802) | 1.012 | 7 | 2006 | 6059 |  |
| M5 addendum, 9349 tiles, beta 3.5: power of wave 6 | 7891.22 (35.0921) | 7891.22 (35.0921) | 1.000 | 7 | 2006 | 6059 |  |
| M5 zero temperature (beta 60.0), 76 tiles: width W2 | 0.830877 (1.78672e-05) | 0.830877 (1.78686e-05) | 1.000 | 3 |  |  | slow time not given |
| M5 zero temperature (beta 60.0), 76 tiles: power of wave 1 | 31.5382 (0.0218888) | 31.5382 (0.0218983) | 1.000 | 3 |  |  | slow time not given |
| M5 zero temperature (beta 60.0), 76 tiles: power of wave 2 | 31.4639 (0.0220747) | 31.4639 (0.0220755) | 1.000 | 3 |  |  | slow time not given |
| M5 zero temperature (beta 60.0), 76 tiles: power of wave 3 | 27.9008 (0.0146279) | 27.9008 (0.0146279) | 1.000 | 3 |  |  | slow time not given |
| M5 zero temperature (beta 60.0), 199 tiles: width W2 | 0.834224 (1.218e-05) | 0.834224 (1.218e-05) | 1.000 | 3 |  |  | slow time not given |
| M5 zero temperature (beta 60.0), 199 tiles: power of wave 1 | 84.2927 (0.0752339) | 84.2927 (0.0754578) | 1.003 | 3 |  |  | slow time not given |
| M5 zero temperature (beta 60.0), 199 tiles: power of wave 2 | 84.1412 (0.0841023) | 84.1412 (0.0841023) | 1.000 | 3 |  |  | slow time not given |
| M5 zero temperature (beta 60.0), 199 tiles: power of wave 3 | 75.867 (0.0646643) | 75.867 (0.0646643) | 1.000 | 3 |  |  | slow time not given |
| M5 zero temperature (beta 60.0), 521 tiles: width W2 | 0.835087 (5.73467e-06) | 0.835087 (5.73617e-06) | 1.000 | 3 |  |  | slow time not given |
| M5 zero temperature (beta 60.0), 521 tiles: power of wave 1 | 224.896 (0.302797) | 224.896 (0.303192) | 1.001 | 3 |  |  | slow time not given |
| M5 zero temperature (beta 60.0), 521 tiles: power of wave 2 | 224.383 (0.30089) | 224.383 (0.301176) | 1.001 | 3 |  |  | slow time not given |
| M5 zero temperature (beta 60.0), 521 tiles: power of wave 3 | 202.211 (0.260105) | 202.211 (0.260626) | 1.002 | 3 |  |  | slow time not given |
| M5 zero temperature (beta 60.0), 1364 tiles: width W2 | 0.835314 (7.38063e-06) | 0.835314 (7.38063e-06) | 1.000 | 3 |  |  | slow time not given |
| M5 zero temperature (beta 60.0), 1364 tiles: power of wave 1 | 588.601 (1.69236) | 588.601 (1.69236) | 1.000 | 3 |  |  | slow time not given |
| M5 zero temperature (beta 60.0), 1364 tiles: power of wave 2 | 589.86 (1.41394) | 589.86 (1.42488) | 1.008 | 3 |  |  | slow time not given |
| M5 zero temperature (beta 60.0), 1364 tiles: power of wave 3 | 531.119 (1.42809) | 531.119 (1.42809) | 1.000 | 3 |  |  | slow time not given |
| M5 zero temperature (beta 60.0), 3571 tiles: width W2 | 0.835383 (4.75813e-06) | 0.835383 (4.75813e-06) | 1.000 | 3 |  |  | slow time not given |
| M5 zero temperature (beta 60.0), 3571 tiles: power of wave 1 | 1546.84 (9.97759) | 1546.84 (9.97759) | 1.000 | 3 |  |  | slow time not given |
| M5 zero temperature (beta 60.0), 3571 tiles: power of wave 2 | 1547.51 (9.99518) | 1547.51 (9.99518) | 1.000 | 3 |  |  | slow time not given |
| M5 zero temperature (beta 60.0), 3571 tiles: power of wave 3 | 1394.86 (8.79248) | 1394.86 (8.79248) | 1.000 | 3 |  |  | slow time not given |
| M5 zero temperature (beta 40.0), 9349 tiles: width W2 | 0.835398 (2.27371e-06) | 0.835398 (2.32014e-06) | 1.020 | 3 |  |  | slow time not given, no plateau |
| M5 zero temperature (beta 40.0), 9349 tiles: power of wave 1 | 4032.12 (41.2101) | 4032.12 (41.2101) | 1.000 | 3 |  |  | slow time not given, no plateau |
| M5 zero temperature (beta 40.0), 9349 tiles: power of wave 2 | 4009.49 (35.0772) | 4009.49 (35.0772) | 1.000 | 3 |  |  | slow time not given, no plateau |
| M5 zero temperature (beta 40.0), 9349 tiles: power of wave 3 | 3684 (25.1677) | 3684 (25.8684) | 1.028 | 3 |  |  | slow time not given, no plateau |
