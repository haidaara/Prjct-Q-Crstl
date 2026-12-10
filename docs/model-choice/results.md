# Model choice pilot: results (10 December 2026)

Protocol and tolerance: `pilot-protocol.md` (commit c70d5cd, made before the runs).
Code: `scripts/model_choice/` on the M1 core. Logs: `logs/`. Figure: `pilot_vs_fig17.png`.

## Result

The four-level model of Tang and Jaric, run with their move on their cells at beta = 1, reproduces
both published numbers.

| Cell | Published (read off Fig. 17, about +-0.001) | This pilot | Difference | Tolerance fixed beforehand | Verdict |
| --- | --- | --- | --- | --- | --- |
| 76 tiles | 0.1462 | 0.14645 +- 0.00013 | +0.0002 | 0.003 | agrees |
| 199 tiles | 0.1542 | 0.15361 +- 0.00010 | -0.0006 | 0.003 | agrees |

Each value is the mean of 8 independent runs of 65,536 sweeps after 2,000 discarded sweeps. The error
is from the blocking method; every run reached a plateau. The scatter of the eight run means gives
0.00017 (76) and 0.00007 (199), the same size.

![Pilot against Fig. 17](pilot_vs_fig17.png)

## The checks behind it

| Check | Outcome |
| --- | --- |
| Cells: tiles, vertices = tiles, edges = 2 x tiles, four index values, 47 thick + 29 thin (76) | pass, cells of 11, 29, 76, 199 |
| Two unavoidable mismatches in the generated cell | 2 in each cell; never fewer in any run (lowest energy seen: 2 on 76 tiles) |
| Every allowed flip and its reverse, seam included, on scrambled 76 and 199 cells | state restored exactly |
| Energy change of a flip against a full recount | equal for every flip tested; running energy = recount at the end of all 22 production runs |
| Refused flip | exactly the short hexagons with centre index 2 or 3; they would create index 0 or 5 |
| Exact test, 11-tile cell (20 tilings listed) | exact 0.20944, sampler 0.20939 +- 0.00015 |
| Exact test, 29-tile cell (13,888 tilings listed) | exact 0.146506, sampler 0.14671 +- 0.00020 (1.0 standard error) |
| Same listing made independently by the Master plan thread | same counts and same exact values |
| Low start against scrambled start | 76: 0.14639 and 0.14650; 199: 0.15359 and 0.15362; within 0.5 standard errors |
| First half against second half of each run | no drift (table in `logs/pilot_cells.json`) |
| Other grid shifts, 76 tiles | 0.14655 +- 0.00027, same value |
| Replay after merging the later M1 fixes | seed 1 of both cells reproduces the stored series exactly |

Tests: `python -m pytest tests/model_choice -q`, 13 pass.

## Other numbers from the same runs

| Quantity | 76 tiles | 199 tiles | Published |
| --- | --- | --- | --- |
| Specific heat per tile, beta^2 var(E)/N | 0.155 | 0.163 | 0.166 for the infinite system, from the derivative of Eq. 6.11 (my arithmetic) |
| Picks that are not a hexagon centre | 58.1% | 58.5% | |
| Picks accepted | 18.9% | 19.4% | |
| Picks refused by temperature | 22.3% | 21.4% | |
| Picks refused by the index rule | 0.66% | 0.73% | |
| Correlation time of the energy | about 2 sweeps | about 3 sweeps | |
| Speed | about 20 microseconds per pick in pure Python | | |

The equilibration of 2,000 sweeps that Tang and Jaric used is far longer than needed at beta = 1:
the energy forgets its past in 2 to 3 sweeps, and for the scrambled starts the mean over the first
100 sweeps is already within 0.035 of the equilibrium value on 76 tiles and 0.015 on 199 tiles.

## Separate test: the fixed-outline patch (no published number)

The 4,406-tile reference, outline fixed, rim tiles pinned as in the file, edges on the outline
without energy, beta = 1: 0.1469 +- 0.0004 per tile (4 runs of 2,048 sweeps after 500 discarded; the
error is the scatter of the four runs, which is larger than the blocking estimate). The two starts
differ by 1.8 standard errors (0.1472 from perfect, 0.1466 from scrambled), so these short runs are
enough for a first number and not for a third decimal. The value lies below the periodic cells of
comparable size (0.160 for an infinite cell). A fixed outline holds the tiling in place and its rim
carries no energy; both lower the count. This is a different ensemble from the paper's and is not a
test of it.

## What the pilot does not show

- One temperature, two sizes. The low-temperature region, where the two 1990 papers disagree, is M5.
- The published values are read off a figure. The agreement is within 0.0006, below the reading
  uncertainty of 0.001, so the pilot cannot say more than "agrees".
- Flip connectivity is shown only inside one flip-connected group on the 11- and 29-tile cells.
- The pilot code is throwaway. The energy model is M3 and the sampler is M4.
