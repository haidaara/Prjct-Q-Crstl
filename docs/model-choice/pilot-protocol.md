# Model choice pilot: protocol and tolerance, written before the production runs

10 December 2026. This page is committed before `scripts/model_choice/run_pilot.py` is run, so that
the rule for "agreement" cannot be bent to the result (plan, section "Model choice": "The tolerance
for calling it agreement is written down before the result is seen").

## What is run

Four-level model of Tang and Jaric (PRB 41, 4524 (1990)): energy = number of reversed single-arrow
pairs (Sec. VI D, p. 4539: eps_SS = 1, eps_SD = eps_DD = infinity). Move of Sec. VI A (p. 4536-4537,
Eq. 6.1): one vertex picked uniformly among all vertices; if it is the centre of a hexagon the flip is
made with probability min(1, exp(-beta dE)); a flip that would leave the four index values is
refused. One sweep = N picks (p. 4538: "one basic Monte Carlo move per vertex").

| Item | Choice | Source |
| --- | --- | --- |
| Cells | (P,Q) = (3,2), 76 tiles, and (5,3), 199 tiles, default shifts of `approximant.py` | Eqs. 6.3, 6.7, 6.9 |
| Temperature | beta = 1 | Fig. 17 |
| Independent runs per cell | 8: seeds 1-4 start from the generated cell (energy 2), seeds 5-8 from a cell scrambled by 500 sweeps at beta = 0 | plan |
| Discarded | first 2,000 sweeps of each run | p. 4539: "equilibrated for a period of 2000 MC sweeps" |
| Measured | 65,536 sweeps per run, energy recorded after every sweep (rejected picks count) | p. 4538: runs of 20,000 to 50,000 sweeps, data every 10 to 50 |
| Error bar of one run | blocking method of Flyvbjerg and Petersen (1989), Sec. IV; a run without a plateau is reported as such | brain-map/05 |
| Combined value | mean of the eight run means; error = sqrt(sum of squared run errors)/8, compared with the scatter of the eight means | |
| Second cell shifts | one extra pair of runs on the 76-tile cell built with different grid shifts | Tang and Jaric do not give their shifts |

## Targets

Read off Fig. 17 (p. 4540) by two independent readings: e(76) = 0.1462, e(199) = 0.1542. The paper
prints neither number. Reading uncertainty about 0.001; the paper's own error bars are about the size
of the plotting symbols, about 0.001.

## Tolerance (fixed now)

Agreement for a cell means

    |e_ours - e_target| <= 0.003

which is two standard deviations of the target (0.001 reading and 0.001 published error added in
quadrature, 0.0014, doubled and rounded up). Our own statistical error must be below 0.0005 for the
comparison to count; if it is not, the runs are lengthened before anything is concluded.

Equilibration test: the mean of the four low starts and the mean of the four scrambled starts must
agree within three of their combined standard errors.

If a cell falls outside the tolerance, the difference is to be explained (plan, exit test), not tuned
away. Nothing in the model has a free parameter to tune.

## Disclosure

Before this page was written, a 2,000-sweep smoke test of the sampler on the 76-tile cell had been
run (one seed, last 1,500 sweeps, no error bar): 0.144. The tolerance above was chosen from the
uncertainty of the target alone.

## Checks before any measurement (plan list)

1. Cells: tile count, 47 thick + 29 thin for 76, vertices = tiles, edges = 2 x tiles, four index
   values, exactly two reversed single arrows (tests of M1, repeated in `tests/model_choice`).
2. Every allowed flip and its reverse on both cells, seam included: state restored exactly.
3. A refused flip: a short hexagon whose centre has index 2 or 3, met on a scrambled cell.
4. Energy change of each flip against a full recount of the cell, along a random walk.
5. Exact test of the sampler: on the 11- and 29-tile cells every tiling reachable by flips is listed
   and the exact mean energy at beta = 1 is compared with the sampler's.

## Separate test, no published number

The fixed-outline 4,406-tile reference patch at beta = 1 with the same energy (edges on the outline
carry no energy): two runs from the perfect tiling and two from a scrambled one, 500 sweeps discarded,
2,048 measured.
