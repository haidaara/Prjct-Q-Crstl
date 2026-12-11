# M6 design: what was built and why this way

## Parts

| Part | File | What it is |
|---|---|---|
| General run of the compiled sampler | `src/sampler/fast/kernel.c` (`qc_run_general`), `src/sampler/fast/__init__.py` (`run_general`, `run_until`, `acceptance_table`) | The M5 sampler with three additions: stop at the attempt that first brings the energy to a target, a second acceptance rule (heat bath), one temperature per vertex |
| Torus position | `src/measures/torus.py` | The odd quantity found in M5 (position of the tiling on the torus of the perpendicular space), moved from a script into the library |
| Schedules | `src/annealing/schedules.py` | A schedule is a list of stages (beta, whole sweeps, optional beta of the hot zone). Constant hold, quench, stepwise, linear in beta, linear in T, geometric in T, the Tang and Jarić list, damage stage |
| Runner | `src/annealing/runner.py` | Carries a schedule out on a sampler, changes temperature only at the stage boundaries, records the attempt of first passage, takes readings at preset attempts |
| Statistics | `src/annealing/survival.py` | Wilson interval, Kaplan-Meier curve with unfinished runs, bootstrap interval of a quantile of the passage time |
| Runs | `scripts/m6/common.py`, `scripts/m6/parts.py`, `scripts/m6/production.py` | One run = one dictionary of settings and one seed, stored as one line; eight parts, 41,424 runs |
| Exit test | `scripts/m6/exit_test.py` | Eight parts, criteria fixed in `exit-test.md` before production; `--dry` runs a tenth of it on pilot seeds |
| Diagnostics | `scripts/m6/trap_anatomy.py`, `scripts/m6/figures.py` | Not pass/fail |
| Tests | `tests/m6/test_annealing.py` | 24 unit tests |

## Choices

1. **The compiled sampler, not the M4 samplers.** The M5 design note said M6 would keep the
   M4 samplers because it needs the dynamics itself. The pilot showed that the questions of
   M6 need 1e10 to 1e11 attempts on cells up to 3,571 tiles, and that everything M6 asks of
   the dynamics is the order of single flips with uniform picks, which the compiled sampler
   carries out move for move like the M4 sampler (M5 test, all 13,888 states of the 29-tile
   cell). So M6 extends the compiled sampler. The price: periodic four-level cells only, no
   pins and no pores. Those are M7's subject and will need the general samplers or a further
   extension.
2. **The general run repeats the plain run exactly.** With the default arguments
   `run_general` makes the same picks and draws the same acceptance numbers as `run_attempts`
   (unit test at beta 0, 1, 3 and infinity), so every M5 result stays a test of the new code.
3. **First passage is recorded at the flip.** The kernel stops after the attempt that brings
   the energy to the target and reports the attempt number. Healing times are therefore exact
   to one attempt, not to a reading interval, and need no reference tiling: "healed" means
   "the energy is the lowest the cell allows (2)", whichever lowest tiling was reached.
4. **Time is counted in attempts, temperature changes at preset attempts.** A stage lasts a
   whole number of sweeps; `Schedule.boundaries(n)` lists the attempt numbers at which beta
   changes. A unit test compares a schedule with the same run made one attempt at a time.
5. **Unfinished runs are kept.** A run that has not reached the target when the schedule ends
   is stored with its last energy and enters every statistic as "not finished by t"
   (Kaplan-Meier). Medians and quantiles are infinite where fewer than the needed share
   finished; they are printed as such, never dropped.
6. **Errors from independent runs only.** Every number with an error bar in M6 is a share of
   runs (Wilson interval), a quantile of run times (bootstrap over runs) or a mean over runs.
   No error bar comes from inside a single run, so the slow odd mode cannot make one too small.
7. **Two half-turn images side by side.** Where a run starts from a lowest tiling it starts
   half of the runs from the ideal cell and half from its half-turn image, and the odd
   quantity is judged from the two groups (brief, after the M4 and M5 lessons).
8. **A fast name for a tiling.** Listing a free-flip plateau needs a name that is the same for
   shifted copies of one tiling. M4's `state_key` is exact and slow; `quick_key` anchors the
   name on the rarest kind of vertex and is 14 times faster. A unit test shows the two name
   the same sets on the 11-, 29- and 76-tile cells.
9. **Trap test by closure.** A stuck run is called a true trap when the list of all states
   reached from it by cost-0 flips is complete (below the cap) and none of them has a
   lowering flip. Its depth is the least extra energy that opens a way down (`way_down`).
   Above the cap the plateau is reported as "not closed", never as a trap.
10. **Heat bath as a second rule.** Metropolis takes every free flip; the heat-bath rule takes
    half of them. Both satisfy detailed balance (unit test against the exact weights of the
    11-tile cell), so equal end states and different times are the expectation to test.
11. **Zones.** A per-vertex table index lets a disc of the cell be heated while the rest stays
    cold (damage to a region). With one zone the code path is the same as before.
12. **Ribbon measures left out.** The pilot gave no use for them in a clean cell: the energy
    and the width already tell when a run is healed and how far it is. They are proposed for
    M7, where a pore may pin a ribbon.
13. **Progress from vertices outside the window.** `WindowCounter` gives the M2 count of
    vertices outside the window placed at the mean (the placement M2 recommended), read at the
    preset attempts together with the energy and the width, so two gauges of order are shown
    side by side.

## Interfaces added

```python
from src.sampler.fast import FastSampler, acceptance_table
s.run_general(attempts, betas=None, rule="metropolis", zone=None, target=None)  # True if target reached
s.run_until(target, max_attempts, rule="metropolis")

from src.annealing import schedules, runner, survival
sch = schedules.linear_beta(0.0, 4.0, steps=17, sweeps=64).then(schedules.quench(152))
out = runner.anneal(sampler, sch, target=2, rule="metropolis", zone=None, readings=None, observe=None)
out["first_passage"], out["first_passage_moves"], out["stage_energy"], out["final_energy"]
survival.wilson(k, n); survival.kaplan_meier(times, finished); survival.quantile_time(times, finished, 0.5)

from src.measures.torus import Torus
t = Torus(reference_state); t.odd(x, (1, 0)); t.even(x, (1, 0))
```

## How to run

```
python scripts/m6/production.py p1 p2 p3 p6 p7 p8 p4 p5   # 41,424 runs, resumable
python scripts/m6/exit_test.py                             # reads the stored runs
python scripts/m6/exit_test.py --dry                       # a tenth, pilot seeds
python scripts/m6/trap_anatomy.py; python scripts/m6/figures.py
```

Runs are stored one line each under `data/m6/runs` (not in git). After a restart the same
command continues where it stopped. `OMP_NUM_THREADS=1`; four worker processes.
