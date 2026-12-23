# M5 design: what was built and why this way

## Parts

| Part | File | What it is |
|---|---|---|
| Compiled sampler | `src/sampler/fast/kernel.c`, `src/sampler/fast/__init__.py` | Second implementation of the four-level model on periodic cells; built by `cc` on first use into `_build/` |
| Error tools | `src/sampler/errors.py` | `tau_int` with the tail step and the bias term; `blocking` with the fallback over levels of 32 blocks or more |
| Published targets | `scripts/m5/targets.py` | Every number of Tang and Jarić used, with its error and how it was read |
| Chains | `scripts/m5/common.py` | One chain = one run at one temperature, stored under a name made from all its settings |
| Runs | `scripts/m5/production.py` | `times` (pilot), `scan` (eight cells), `small` (29-tile cell) |
| Analysis | `scripts/m5/analysis.py` | Chains to numbers: eight chains per point, plateau rule, fits |
| Exit test | `scripts/m5/exit_test.py` | Seven parts, criteria fixed beforehand |
| Calibration | `scripts/m5/error_tools.py` | The error tools on chains with exact answers |
| Diagnostics | `scripts/m5/odd_quantity.py`, `scripts/m5/ring_profile.py` | Not pass/fail |
| After the exit test | `scripts/m5/rerun_untrusted.py`, `scripts/m5/low_temperature.py`, `scripts/m5/zero_temperature.py` | Longer chains for points without a plateau (protocol 2.4); the longest waves with the ideal cell's power taken out (first attempt); zero-temperature averages over all lowest states and the fits redone with them (after the Independent review) |
| Tests | `tests/m5/test_fast.py` | 14 unit tests |

## Choices

1. **A second implementation instead of a faster first one.** The M4 sampler is general (pins,
   pores, any energy, checkpoints) and makes 1e5 attempts a second. M5 needs 1e11 attempts on
   plain periodic cells. A translation of the M4 code into C would have carried its ideas, and
   its possible mistakes, with it. The compiled code was written from the definition of the
   model (vertices, ten directions, angles), so that the comparison move by move is a real
   test of both. It refuses pins, pores, open outlines and other energies. M6 to M9, which
   need those and need the dynamics itself, keep the M4 samplers.
2. **Refused moves are carried out and undone.** The energy change is counted on the twelve
   edges of the hexagon before and after the flip, with the same small function that counts
   the total. One function to trust instead of a table of cases. It costs a factor of about
   two in speed, which was not needed.
3. **Random numbers.** xoshiro256** with one stream for the picks and one for the acceptance,
   seeded by a hash of the run's seed and the stream's name, as M4 does. A pick is an integer
   below N without modulo bias. An acceptance number is drawn only for a move that costs
   energy.
4. **One chain per temperature, not a sweep through temperatures.** Tang and Jarić heated one
   system step by step. Here every temperature has its own eight chains: four from the lowest
   energy (two from the ideal cell, two from its half-turn image) and four from a random
   tiling. "Heating and cooling agree" becomes "chains that approach from below and from above
   agree", which is a sharper form of the same test (Landau and Binder, Katzgraber's test) and
   lets all chains run side by side.
5. **Errors from eight chains.** The plan forbade errors from four chain means. A point's
   error is the larger of the scatter of eight means and of the chains' own blocking errors;
   the chains' agreement within their own errors (Q) is checked at every point.
6. **Run lengths from a pilot.** The reading interval is a quarter of the slowest even
   correlation time of the point, measured by a pilot chain; 10,000 readings make 2,500
   slowest times, where the calibration finds the plateau in more than nine runs of ten.
7. **Width and waves from the arrays.** The width and the power of the six longest waves are
   computed from the integer labels kept by the compiled code, with M2's formulas
   (`surface_power` itself is called); unit tests compare them with the M2 functions on
   states converted back to the M1 core.

## Interfaces added

```python
from src.sampler.fast import FastSampler, available
s = FastSampler(state, beta, seed)      # periodic four-level TilingState
s.run(sweeps); s.run_attempts(n); s.set_beta(beta)
s.energy; s.attempts; s.counts; s.accepted_by_delta; s.verify()
s.width(); s.mean_index(); s.flippable(); s.surface_powers(qs); s.wavevectors(2)
s.flip_cost(slot); s.flip(slot)         # one chosen vertex, for tests
s.to_state(); s.snapshot(); s.restore(snap)
```

`tau_int(series, s=1.5, max_lag=None, tail=True)` now also returns `wolff_window` and
`tail_time`. `blocking` is unchanged in what it returns.

## Limits

* The compiled sampler has no file format for checkpoints; a chain is short enough to be run
  again (the longest takes four minutes).
* It needs a C compiler. Without one `available()` is False and its tests are skipped.
* Energy changes beyond 12 in size would be counted in the last bin of the table; on a
  periodic four-level cell they are -2, 0 or 2.
