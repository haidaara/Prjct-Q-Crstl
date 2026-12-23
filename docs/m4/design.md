# M4 design: the samplers and their tools (11 December 2026)

Code: `src/sampler/` (new), `src/lattice/shift.py` (new, added to the geometry core as the plan asks). Nothing
else in `src/lattice`, `src/energy` or `src/measures` was changed. Reasons and sources: `research-note.md`.

## Parts

| file | what it is |
|---|---|
| `src/lattice/shift.py` | `shift_class_key`, `state_key`: the name of a state that ignores a shift of the whole tiling; `half_turn`, `mean_index`: the 180-degree turn and the quantity that changes sign under it |
| `src/sampler/streams.py` | `Stream`: one random stream per job, with mark/rewind and exact save/restore; generators "mt19937" and "pcg64" |
| `src/sampler/metropolis.py` | `MetropolisSampler`: uniform pick over all vertices, the move of Tang and Jaric |
| `src/sampler/classes.py` | `FlipClasses`: the lists of possible flips by energy change, repaired round every flip |
| `src/sampler/rejection_free.py` | `RejectionFreeSampler`: the same chain without the picks that change nothing; clocks "geometric" and "mean" |
| `src/sampler/variants.py` | `FlippablePickSampler`: the old engine's rule and its two cures (for measuring the bias only) |
| `src/sampler/exact.py` | `list_states`, the exact transition tables, checks by arithmetic, exact correlation time |
| `src/sampler/errors.py` | blocking with a two-sided plateau rule, windowed autocorrelation time, jackknife, agreement of runs, chi-square helpers |
| `scripts/m4/census.py` | every tiling of a cell or of a region, listed without flips |

## What a sampler is, for the rest of the project

```
MetropolisSampler(state, energy, beta, seed=0, generator="mt19937")
    step() -> outcome name          one attempt; details in .last = (vertex, outcome, dE, number drawn, new centre)
    sweep(), run(sweeps, measure=None, every=1) -> series
    set_beta(beta), verify(), checkpoint() -> dict, MetropolisSampler.restore(dict, energy)
    .attempts, .counts (by outcome), .accepted_by_delta, .energy (running total), .sweeps

RejectionFreeSampler(state, energy, beta, seed=0, generator="mt19937", clock="geometric" | "mean")
    step() -> (dE, weight) or None  one flip; weight = attempts the state just left was held for
    advance(attempts)               geometric clock: stop at an exact attempt number
    run(sweeps, measure, every)     same time grid as the plain sampler
    run_moves(n, measure) -> (values, weights)     time average = sum(v w) / sum(w)
    set_beta, verify, checkpoint, restore, move_probability(), .time, .moves, .moves_by_delta, .classes
```

`energy` is any object with the M3 interface (`total`, `flip_delta`, `name`, `convention`). With index-derived
arrows the samplers call `four_level_delta` (two edges); with any other energy they call `flip_delta` (twelve
edges). Outcomes of an attempt: ACCEPTED, THERMAL (refused by temperature), NOT_THREEFOLD and OPEN (no hexagon),
PINNED, FORBIDDEN (index rule, rule hook, or infinite cost).

## Choices

1. **No trial flips.** The cost of a flip is computed on paper (M3), so a refused move never touches the state.
   The pilot flipped and undid; here `state.flip_count` equals the number of accepted moves.
2. **A move is one transaction.** Pick, plan, cost, draw, flip, and only then the counters. The flip itself is
   done by `state.flip`, which decides afresh. If anything raises, the random streams go back to the start of
   the attempt and no counter has moved.
3. **Separate streams.** "pick" and "accept" for the plain sampler; "choice" and "clock" for the rejection-free
   one. The two clocks of the rejection-free sampler therefore visit the same states from the same seed.
4. **A random number is drawn only when the energy would rise.** This is what the lab's decision panel shows.
5. **The clock is the sampler's own count of attempts.** One sweep is N attempts, N the number of vertices.
6. **Rejection-free clock.** Geometric count of attempts (exact, integer time, comparable with a plain run
   attempt for attempt) wherever a time is measured; mean wait 1/Q as the weight in equilibrium averages. A
   change of temperature cuts the wait and a new one is drawn, which is exact for a geometric count.
7. **Class lists are repaired locally**, at the corners of the three moved tiles and of the tiles next to them,
   and `check()` compares them with a full rescan. A state with a rule hook is refused (the hook could depend
   on anything). After pinning tiles by hand, call `classes.rebuild()`.
8. **Checkpoints** hold the state in the core's own format, the rule in force (name, weights, arrow source,
   convention), beta, the clock, all counters, both streams, and for the rejection-free sampler the class
   lists in their order (the order decides which member a number selects). `restore` refuses an energy that is
   not the stored rule.
9. **Zero and infinite temperature are allowed** (beta = 0 and beta = inf); negative or undefined values are
   refused. A state with no possible move is reported (`step()` returns None), not looped on.
10. **The old rule is kept as a measuring instrument**, not as an option of the production samplers.
11. **Error bars come with a verdict.** `mean_with_error` returns the larger of the blocking and the windowed
    estimate and `trusted`, which is true only when blocking found a plateau. In a calibration on series of
    known correlation time the plateau is found when the run is longer than about a thousand correlation
    times and practically never when it is shorter than a hundred; the windowed sum by itself reports success
    even on runs of five correlation times, so it is never the one that decides.

## For the lab (L3)

- `MetropolisSampler.step()` leaves everything the microscope shows in `.last`; the decision can be redrawn
  from it with `energy.flip_cost(state, vertex)` called before the step.
- The movie mode can run either sampler; `RejectionFreeSampler.step()` gives the flip and the number of
  attempts it stands for, which is the "short row per accepted flip with its trial number" of the lab plan.
- The histogram panel must use independent samples or the kernel counts (research note, Section 6).

## For M5 to M9

- M5: any of the samplers; error bars from `mean_with_error`, `specific_heat`, `combine_runs`. The quantity to
  watch besides the energy is one that changes sign under the half turn. The mean vertex index is the one at
  hand (exact average 2.5), but it shows only part of the slowest mode (correlation 0.30 on the 29-tile cell,
  0.90 on the 11-tile cell). The mode itself is "which of the two sets of lowest states" (exit test, part 4;
  `scripts/m4/slow_mode.py`). Even quantities are not affected by it (symmetry). No simple count of vertices
  follows the two sets on both small cells (References cross-check, note 18).
- M6: with the rejection-free sampler, change the temperature at attempt numbers fixed in advance, through
  `advance()`, never right after a `step()`.
- M6 to M9: time axes in attempts from the plain sampler or the geometric clock, never from the mean clock.
- Pores and pins are supported by both samplers (odd energy steps at open edges are separate classes).
