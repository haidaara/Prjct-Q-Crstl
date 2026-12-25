# G28 ledger of constants and formulas (step 1, extraction)

Made by `gates/g28_ledger.py`; do not edit by hand. "Agrees" is the result of the independent
expression or of the comparison with the other places named; "-" means that there is nothing to
recompute (a choice, a measured value or a formula to be read against its source). Whether a row
is right is judged in step 2 by the gates thread and by ChatGPT.

## Geometry

| Line | What | As coded | Source named | Independent value, other places | Agrees |
| --- | --- | --- | --- | --- | --- |
| `src/lattice/state.py:38` | edge vectors in the plane | (cos 2 pi a/5, -sin 2 pi a/5) | Tang and Jaric 1990 Eqs. 2.3, 2.8 (mirrored in y) | cos 72 = (tau - 1)/2, cos 144 = -tau/2 and powers: largest difference 1.1e-16 | yes |
| `src/lattice/state.py:41` | edge vectors in perpendicular space | (cos 4 pi a/5, -sin 4 pi a/5) | Tang and Jaric 1990 Eqs. 2.9, 2.10 (mirrored in y) | cos 72 = (tau - 1)/2, cos 144 = -tau/2 and powers: largest difference 3.3e-16 | yes |
| `src/measures/ribbons.py:50` | the same edge vectors, second copy on purpose | (cos 2 pi a/5, -sin 2 pi a/5) | as state.E_PAR (Tang and Jaric 1990 Eq. 2.3) | cos 72 = (tau - 1)/2, cos 144 = -tau/2 and powers: largest difference 1.1e-16 | yes |
| `scripts/m4/census.py:186` | the same edge vectors, third copy on purpose | (cos 2 pi a/5, -sin 2 pi a/5) | as state.E_PAR (Tang and Jaric 1990 Eq. 2.3) | same formula as state.py | yes |
| `learning-studio/app/generation-geometry.js:4` | the same edge vectors in the learning page | [cos(2 pi i/5), -sin(2 pi i/5)] | as state.E_PAR (Tang and Jaric 1990 Eq. 2.3) | same formula and same mirror as E_PAR | yes |
| `src/lattice/state.py:72` | thick tile: neighbouring families (72 degrees) | (j - i) mod 5 in {1, 4} | Tang and Jaric 1990 Fig. 1a; de Bruijn 1981 Fig. 1 | area sin 72 = 0.951 against sin 36 = 0.588, from the vectors | yes |
| `src/lattice/approximant.py:36` | period vectors of the (P, Q) cell | u = (P, 0, -P, -Q, Q), v = (0, P, Q, -Q, -P) | Tang and Jaric 1990 Eq. 6.3 | components add up to 0, as de Bruijn's index rule needs; tile counts below | - |
| `scripts/m5/common.py:32` | tile counts of the cells | 11, 29, 76, 199, 521, 1364, 3571, 9349, 304, 684, 796 | Tang and Jaric 1990 Fig. 17 and Eq. 6.7 | sum of abs(u_a v_b - u_b v_a); the Fibonacci cells hold L_(2k+1) tiles (Lucas numbers: 11, 29, 76, ...) | yes |
| `scripts/m5/common.py:35` | cells of equal phason strain | {76, 304, 684}, {199, 796} | Tang and Jaric 1990 p. 4540, Eq. 6.6 | strain computed from the periods is equal inside each family | yes |
| `src/lattice/approximant.py:28` | grid shifts of the generator | 3/37, 7/41, -11/43, 13/47, minus their sum | this project: any regular choice (de Bruijn 1981 Sec. 5) | exact fractions, sum 0, fifth shift -835736/3065857 | yes |
| `src/lattice/checks.py:15` | golden ratio | (1 + 5^0.5)/2 | definition | 2 cos 36 = 1.61803398874989 | yes |
| `src/measures/perp.py:34` | golden ratio, second place | (1 + 5^0.5)/2 | definition | 2 cos 36 = 1.61803398874989 | yes |
| `src/measures/clusters.py:22` | golden ratio, third place | (1 + 5^0.5)/2 | definition | 2 cos 36 = 1.61803398874989 | yes |
| `src/lattice/checks.py:16` | frequencies of the eight vertex stars | tau^-2, tau^-3, tau^-4, tau^-5, tau^-5/sqrt 5, tau^-6, tau^-7, tau^-7/sqrt 5 | Steurer and Deloudi Fig. 1.7; de Bruijn 1981 Fig. 7 | frequencies add up to 1; mean number of edges 4 (4 by Euler) | yes |
| `src/measures/stars.py:76` | atlas of the eight stars as rings | eight rings | de Bruijn 1981 Fig. 7; read off the reference tiling (scripts/m2/exit_test.py) | every ring closes (angles add up to 10 x 36 degrees); edge counts equal those of VERTEX_TYPES | yes |
| `src/lattice/state.py:178` | four index levels | 1 <= index <= 4 | de Bruijn 1981 Sec. 5; Tang and Jaric 1990 Sec. III A | both kernels refuse target < 1 or > 4 | yes |
| `src/lattice/json_io.py:19` | tolerance for the February files | 2e-6 | this project: the files round corners to six decimals | 4,406 tiles, corners stored with 6 decimals; worst stored corner 5.87e-07 from the exact one (rounding allows 7.1e-07), below 2e-6 | yes |

## Energy

| Line | What | As coded | Source named | Independent value, other places | Agrees |
| --- | --- | --- | --- | --- | --- |
| `src/energy/matching_rules.py:56` | kinds of bad edges and their weights | E = e_s n_s + e_d n_d + e_m n_m | Tang and Jaric 1990 Eqs. 2.1, 2.2 | the four-level model has e_s = 1 only | - |
| `src/sampler/fast/kernel.c:70` | single-arrow edge is bad when the two tiles show an acute and an obtuse corner | corner of 3 or 4 x 36 degrees = obtuse | de Bruijn 1981, lemma before Theorem 5.1; Tang and Jaric 1990 Sec. III A | same rule in kernel_open.c and in checks.single_arrow_violations (2.5 separates 2 from 3) | yes |
| `src/sampler/fast/__init__.py:47` | largest energy change of a flip in the tables | 12 | edges of a hexagon: 6 outline + 6 inner (3 before, 3 after) | 12 edges in the energy of a hexagon and its outline: abs(dE) <= 12; 25 = 2 x 12 + 1; Python and C agree | yes |
| `baseline/m0/reference_energy.py:20` | energy of the reference in the February engine | 705.187278569786 | M0 baseline record (docs/m0) | found in docs/ | yes |

## Perpendicular space, spectrum, order

| Line | What | As coded | Source named | Independent value, other places | Agrees |
| --- | --- | --- | --- | --- | --- |
| `src/measures/perp.py:78` | tile areas | sin 72, sin 36 | geometry, edge length 1 | ratio = tau | yes |
| `src/measures/perp.py:323` | width of an ideal infinite tiling | 0.8354 | this project: windows of de Bruijn 1981 Theorem 8.1 | (2 + cos 72)/6 (1 + tau^4)/(1 + tau^2) = 0.835410196624969 | yes |
| `scripts/m2/infinite_temperature_width.py:130` | stiffness from the slope of W2 against ln N | K = 1/(2 pi slope) | Tang and Jaric 1990 Eq. 2.30 | same expression in scripts/m5/exit_test.py and zero_temperature.py | - |
| `src/measures/fourier.py:178` | stiffness from one wave | K = 2 A/(q^2 <abs(h(q))^2>) | Tang and Jaric 1990 Eqs. 2.26-2.30; Jeong and Steinhardt 1993 | equipartition: K q^2 <abs(h_j(q))^2>/(2A) = 1/2 for each of two components | - |
| `src/measures/fourier.py:76` | smearing radius | 2 | Jeong and Steinhardt 1993 Eq. 15 | used only by scripts/m2/spectrum_methods.py: a choice, nothing to recompute | - |
| `src/measures/clusters.py:23` | density of C clusters in a Penrose tiling | 1/(3 tau + 1) | Jeong and Steinhardt 1997, their proposition | tau^-3 / ((tau^2 + 1)/(tau + 1)) = 0.170820393249937 | yes |
| `src/measures/clusters.py:106` | tiles of a C cluster | 13 | Jeong and Steinhardt 1997 Sec. III | 7 central + 2 hexagons of 3 | yes |
| `src/measures/summary.py:14` | four peaks that are followed | (1,1,0,-1,0), (1,1,-1,-1,0), (2,1,-1,-2,0), (3,2,-2,-3,0) | Tang and Jaric 1990 Eq. 2.16; chosen in M2 as the brightest | a choice of M2: a choice, nothing to recompute | - |
| `src/measures/perp.py:33` | tolerance of the window tests | 1e-9 | this project | same in annealing/runner.py | yes |
| `src/measures/perp.py:197` | share of a disc that must be covered for a local strain | 0.5 | this project: local_strain's docstring | 0.5: a choice, nothing to recompute | - |

## Samplers and generators

| Line | What | As coded | Source named | Independent value, other places | Agrees |
| --- | --- | --- | --- | --- | --- |
| `src/sampler/metropolis.py:57` | Metropolis acceptance | min(1, exp(-beta dE)) | Tang and Jaric 1990 Eq. 6.1; Newman and Barkema Eq. 3.7 | one time unit (sweep) = N attempts, N vertices (their p. 4538) | - |
| `src/sampler/fast/__init__.py:189` | heat-bath acceptance | 1/(1 + exp(beta dE)) | this project (M6 part 7); two-state heat bath, Newman and Barkema Sec. 4.2 | obeys detailed balance: a(d)/a(-d) = exp(-beta d) | - |
| `src/sampler/rejection_free.py:110` | waiting time of the rejection-free form | 1 + floor(ln u / ln(1 - q)) | Bortz, Kalos, Lebowitz 1975 Eq. 5, App. B; Newman and Barkema Sec. 2.4 | same formula in kernel_open.c | yes |
| `src/sampler/variants.py:70` | cure of the old selection rule | min(1, F_old/F_new exp(-beta dE)) | Newman and Barkema Eq. 2.17; Hastings 1970 |  | - |
| `src/sampler/fast/kernel.c:43` | increment of splitmix64 | 0x9e3779b97f4a7c15 | Blackman and Vigna 2018 (reference code); Steele, Lea, Flood 2014 | 2^64 / tau made odd = 0x9e3779b97f4a7c15; the same in both kernels | yes |
| `src/sampler/fast/kernel.c:44` | multipliers and shifts of splitmix64; shifts of xoshiro256** (5, 7, 9, 17, 45) | 0xbf58476d1ce4e5b9, 0x94d049bb133111eb; 30, 27, 31 | Blackman and Vigna 2018 (reference code) | both kernels hold the same numbers | yes |
| `src/sampler/streams.py:28` | numbers drawn in advance | 2048 | this project | no effect on the stream (G26): a choice, nothing to recompute | - |

## Error bars and tests

| Line | What | As coded | Source named | Independent value, other places | Agrees |
| --- | --- | --- | --- | --- | --- |
| `src/sampler/errors.py:136` | Wolff's window parameter | S = 1.5 | Wolff 2004 Sec. 3.3 (his default) | 1.5: a choice, nothing to recompute | - |
| `src/sampler/errors.py:195` | automatic window | exp(-W/tau) - tau/sqrt(W n) < 0 | Wolff 2004 Eqs. 51, 52 |  | - |
| `src/sampler/errors.py:239` | error of tau_int | sqrt(4/n (W + 1/2 - tau)) tau | Wolff 2004 Eq. 42 |  | - |
| `src/sampler/errors.py:237` | bias correction of the subtracted mean | C (1 + (2W + 1)/n) | Wolff 2004 Eq. 49 (docstring: to be confirmed on the page) |  | - |
| `src/sampler/errors.py:211` | tail step: a tail counts above two noise widths | 2 sqrt(2 tau h/n), windows in thirds, six rounds, factor 10 | this project: scripts/m5/error_tools.py | calibrated in M5: a choice, nothing to recompute | - |
| `src/sampler/errors.py:241` | error of a mean | sqrt(2 tau_int Gamma(0)/n), Gamma(0) = variance + C/n (corrected for the subtracted mean) | Wolff Eq. 23, bias of Gamma Eq. 49; Newman and Barkema Eq. 3.40; Landau and Binder Eq. 4.48; this project: gates/protocols/error-tool-revision.md, E1 |  | - |
| `src/sampler/errors.py:63` | relative error of a blocking estimate | 1/sqrt(2(n' - 1)) | Flyvbjerg and Petersen 1989 Eq. 28 |  | - |
| `src/sampler/errors.py:70` | plateau rule | at least 32 blocks, three equal levels | this project: scripts/m4/plateau_calibration.py | same default in mean_with_error | yes |
| `src/sampler/errors.py:316` | jackknife error | sqrt((g - 1)/g sum (p - mean)^2) | Landau and Binder Eqs. 5.78, 5.79; Flyvbjerg and Petersen Sec. IX |  | - |
| `src/sampler/errors.py:350` | specific heat per tile | beta^2 (<E^2> - <E>^2)/N | Newman and Barkema Eq. 1.37; Tang and Jaric 1990 Eq. 6.13 | against the exact tables: G18, G27 | - |
| `src/sampler/errors.py:329` | number of jackknife blocks | 32 | this project: specific_heat's docstring (error uncertain by 13%) | same default in weighted_mean; M4 part 6 calls it with 40 | yes |
| `src/sampler/errors.py:598` | smallest expectation of a chi-square cell | 5 | Cochran 1954; Numerical Recipes Sec. 14.3 | same in grouped_chi2 | yes |
| `src/annealing/survival.py:26` | 95% point of the normal law | 1.959963984540054 | definition | inverse of the normal law at 0.975 = 1.95996398454005 | yes |
| `src/annealing/survival.py:37` | Wilson interval | (p + z^2/2n +- z sqrt(p(1-p)/n + z^2/4n^2))/(1 + z^2/n) | Wilson 1927 (docstring: Wilson's score interval) | two more copies, scripts/m6/figures.py and scripts/m7/figures.py, same z | yes |
| `src/annealing/survival.py:76` | survival curve | product of (1 - d/n at risk) | Kaplan and Meier 1958 |  | - |
| `src/annealing/survival.py:89` | resamplings of the bootstrap | 2000; M6 and M7 call it with 1000 | this project | 1000 in both exit tests | yes |

## Published targets

| Line | What | As coded | Source named | Independent value, other places | Agrees |
| --- | --- | --- | --- | --- | --- |
| `scripts/m5/targets.py:9` | temperatures of their runs | 14 values, 0 to 4 | Tang and Jaric 1990 Sec. VI D, p. 4539 | 0 to 2.5 in steps of 0.25, then 3, 3.5, 4; equal to targets.BETAS | yes |
| `scripts/m5/targets.py:13` | energy per tile at beta 1 | eight cells | Tang and Jaric 1990 Fig. 17 | slopes of the values read: -1.42 (76 family), -1.43 (199 family) | yes |
| `scripts/m5/targets.py:21` | energy per tile, 1 < beta < 4 | (2b - 1.3838) e^-2b + (2b + 2.1820) e^-4b | Tang and Jaric 1990 Eq. 6.11 | Eq. 6.11 at beta 1 = 0.15999, Eq. 6.12 = 0.16000 | yes |
| `scripts/m5/targets.py:26` | energy per tile, beta < 1 | 0.3841 - 0.279b + 0.0436b^2 + 0.0164b^3 - 0.0051b^4 | Tang and Jaric 1990 Eq. 6.12 | Eq. 6.11 at beta 1 = 0.15999, Eq. 6.12 = 0.16000 | yes |
| `scripts/m5/targets.py:36` | specific heat from the fits | -b^2 de/db | Tang and Jaric 1990 Eq. 6.13, Fig. 19 | -beta^2 de/dbeta by finite differences: largest difference 7e-12 | yes |
| `scripts/m5/targets.py:47` | specific heat read off the figure | 13 points | Tang and Jaric 1990 Fig. 19 | against their own fit's derivative: largest distance 0.8 bars (beta 1.0) | yes |
| `scripts/m5/targets.py:55` | slope of the width times exp(2 beta) | 13 points | Tang and Jaric 1990 Fig. 22 | at beta 0 it should be 1/(2 pi K) = 0.2151 | yes |
| `scripts/m5/targets.py:61` | stiffness at infinite temperature | 0.740(32) | Tang and Jaric 1990 Table I | same number quoted in scripts/m2 and fourier.py | yes |
| `scripts/m5/targets.py:62` | entropy per tile | 0.393(2) | Tang and Jaric 1990 Eq. 6.14 | integral of Eqs. 6.12 and 6.11 from 0 to infinity = 0.3930 | yes |
| `scripts/m5/exit_test.py:277` | tail of the entropy integral | 1.3838 of Eq. 6.11 | Tang and Jaric 1990 Eq. 6.11 | integral of (2b - 1.3838) exp(-2b) from 4, over its value there = 0.575572081 | yes |
| `scripts/m4/exit_test.py:798` | energies of 76 and 199 tiles at beta 1 (figure; pilot) | 0.1462, 0.1542; 0.14645(13), 0.15361(10) | Tang and Jaric 1990 Fig. 17; docs of the pilot | equal to targets.FIG17 | yes |

## Our own exact and measured fixtures

| Line | What | As coded | Source named | Independent value, other places | Agrees |
| --- | --- | --- | --- | --- | --- |
| `scripts/m4/exit_test.py:159` | level counts of the 11- and 29-tile cells | 20 and 13,888 states | listing of 10 December; census without flips (scripts/m4/census.py) | counts add up; same table in scripts/m3/exit_test.py; ChatGPT and G18 count them again | yes |
| `scripts/m4/exit_test.py:156` | mean energies of the two cells | 2.706330 ... 2.387839 | exact listing | from the level counts: largest difference 5.0e-07 | yes |
| `scripts/m5/targets.py:65` | 29 tiles at beta 1 | 0.146506, 0.11989 | exact listing | from the ten level counts: 0.1465060, 0.119890 | yes |
| `scripts/m5/exit_test.py:42` | slowest relaxation times | 2.18 ... 202.05 sweeps | M4 exit test, part 4 (exact table) | recomputed by G19 and by gates/stage3_chains.py: 124.6 at beta 3 on 29 tiles | - |
| `scripts/m6/parts.py:29` | width at zero temperature | 0.83088 ... 0.83538 | docs/m5/logs/zero_temperature.log | widths equal to docs/m5/logs/zero_temperature.log: True. W0_ERROR is not M5's error but M6's allowance, set before production for the scatter between independent measurements (docs/m6/exit-test.md, line 409); it is M5's error times {76: 2.0, 199: 6.0, 521: 6.0, 1364: 8.0, 3571: 16.0}. M6 line 8.1 with M5's error 0.00001: hold -0.94 (judged), cool -0.17, quench -2.51 | yes |
| `scripts/m6/exit_test.py:28` | odd-mode times of the References thread | 95, 241, 744 sweeps | brain-map note 19 | a measured comparison value: a choice, nothing to recompute | - |
| `scripts/m6/exit_test.py:29` | stuck quenches of M5 | 3 of 20 | docs/m5 exit test part 2 | a count: a choice, nothing to recompute | - |
| `scripts/m5/ring_profile.py:105` | energy per tile of the patch | 0.1469(4) | model-choice pilot | a measured value: a choice, nothing to recompute | - |
| `scripts/m5/production.py:38` | first guess of correlation times | 0.035 to 0.95 sweeps per tile | docs/m5/research-note.md Sec. 4 | used for the pilot chains only: a choice, nothing to recompute | - |

## Thresholds and lengths of the exit tests

| Line | What | As coded | Source named | Independent value, other places | Agrees |
| --- | --- | --- | --- | --- | --- |
| `scripts/m4/exit_test.py:86` | pass limits of M4 | p > 0.001, abs(z) < 3.5 | docstring of the exit test, fixed before the run | two-sided 3.29 sigma; abs(z) < 3.5 is p > 0.00047 = 0.00099999999999989 | yes |
| `scripts/m7/exit_test.py:32` | pass limits of M7 | abs(z) < 3; p > 0.0027 | docstring of the exit test, fixed before the run | two-sided 3 sigma = 0.0026998 | yes |
| `scripts/m5/analysis.py:22` | chains that must have a plateau | 6 of 8 | docs/m5 design, fixed before production | a choice: a choice, nothing to recompute | - |
| `scripts/m5/production.py:33` | readings per chain | 10,000 (4,000), four per slowest time, 8 chains | docs/m5 design, fixed before production | a choice: a choice, nothing to recompute | - |
| `scripts/m5/addendum.py:32` | systematic allowance of the 9,349-tile addendum | 0.03 | addendum protocol | a choice: a choice, nothing to recompute | - |
| `scripts/m6/parts.py:21` | holding temperatures | 2.5 to 4 | M6 pilot (docs/m6/exit-test.md Sec. 1) | M7's HOLD_BETA = 3.5 is the same | yes |
| `scripts/m6/parts.py:24` | lengths in units of N sweeps | quench 8, settle 2, cap 8 | M6 pilot | same three numbers in scripts/m7/parts.py | yes |
| `scripts/m6/parts.py:27` | range of the odd-mode readings | 300, 750, 2400 sweeps | M6 pilot, about three decay times | ratio to the measured times 102, 254, 663: 2.9, 3.0, 3.6: a choice, nothing to recompute | - |
| `src/annealing/schedules.py:145` | their waiting time | 2,000 sweeps | Tang and Jaric 1990 p. 4539 | quoted: a choice, nothing to recompute | - |
| `scripts/m7/parts.py:23` | temperatures of the equilibrium runs | 2, 3, 4 | M7 design | same in scripts/m7/exact_small.py | yes |
