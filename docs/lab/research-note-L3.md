# Lab stage L3: research note (11 December 2026)

Stage L3 shows the Monte Carlo itself: one attempt at a time (the microscope) and thousands
per second (the movie), with a histogram that must grow toward the exact Boltzmann weights on
a small cell. The research step worked from the project's own tested code and records (M3
matching energy, M4 sampler and its exit test, the L1/L2 lab, the Claude lab review and the
plan's lab leftovers), as haidar asked on 10 December ("do whatever is efficient"). No new
physics was needed and none was decided (haidar's rule for this week); section 4 lists what
was met and left for the plan maker.

## 1. Can the M4 sampler's own record be the lab's stream? Yes.

The plan's leftover A11 asked to "check whether the M4 sampler's trace can be the stream".
`MetropolisSampler.step()` leaves `sampler.last = (vertex, outcome, dE, number drawn, new
centre)`, which is everything a decision needs. What it does not hold is the picture of *why*
(the twelve edges), and that must be computed before the flip. The sampler's pick stream can be
read ahead without being disturbed (`Stream.mark`, `below`, `rewind`), so the lab peeks at the
vertex, lists the edges, then lets the sampler make the attempt and asserts that it picked the
same vertex and found the same dE. A unit test (`tests/lab/test_l3.py`) runs the lab and a bare
M4 sampler side by side from the same seed: same picks, same outcomes, same energies.

Consequence: a saved run needs only the seed and the settings to be made again. `replay_run`
does exactly that and compares every field, so a recorded run is a check of the engine and
the engine is a check of the recorded run.

## 2. Sizes (measured on the demo run, cell of 199 tiles)

| Piece | Size | Note |
|---|---|---|
| microscope trial event, with the twelve edges | about 2.6 KB | the strip is 1.7 KB of it |
| microscope trial event, without the strip | about 0.9 KB | when watching faster than 50/s |
| movie row (one accepted flip) | 242 bytes on average (3,897 rows) | rejected attempts are not stored |
| keyframe (snapshot of 199 tiles) | about 13 KB | written when rows since the last reach that size |
| demo run: 2 hand flips, 600 microscope trials, 2 movie stretches of 12,000 attempts, 30 panel keyframes | 4.3 MB | panels 3.0 MB, movie 0.95 MB, trials 0.64 MB |

The first L3 draft stored the strip on every event: a saved movie-speed run on the 199-tile
cell reached 51 MB and crashed the browser. Hence the `detail` switch (strip only at 50
attempts/s or slower) and the movie format (rows for kept flips only).

Engine speed (pure Python, one core of the cloud container): the 4,406-tile reference patch
at T = 1.5 makes about 25,000 attempts/s including the rows; a panel (window and diffraction)
on that patch costs 0.26 s, so in the movie the panels are asked for at most every few
stretches.

## 3. The histogram test with correlated samples

The plan asks the histogram test to allow for correlated samples "as in M4". The lab counts
the state once per sweep, so successive counts are correlated (on the 11-tile cell at T = 1
the inefficiency is about 2.7). The lab uses M4's own tools rather than new ones: Pearson's
`pooled_chi2` (one multinomial; small remainders merged into the smallest cell, the M4 trap
"pooled cell of expectation 0.4"), and M4's blocking (`mean_with_error`) on each bar's
indicator series to get s = (blocking error / naive error)². The chi-square is divided by the
largest s among bars with at least 5 expected counts; this is the conservative choice (one
correction for all bars). Measured: 20,000 sweeps at T = 1 on the 11-tile cell give a
corrected chi-square of 9.8 for 19 degrees of freedom (p = 0.96); the same counts judged at a
wrong temperature fail (unit test). On the 29-tile cell (13,888 tilings) the bars are energy
levels.

## 4. Met and noted, not decided (for the plan maker)

1. **One correction for all bars.** Dividing by the largest inefficiency is safe but may hide
   a real misfit on a bar with small s if another bar has large s (on the periodic cells the
   slow mode is odd under the half turn and touches some tilings more than others, M4 memory).
   A per-bar or a full covariance test would be sharper. Not needed for the lab's purpose
   (seeing the histogram approach the weights); noted in case the lab test is ever quoted.
   **Power, measured by the Independent review** (11 Dec, `independent-review/lab-l3/review.md`):
   no false alarm in 20 correct runs; at 20,000 sweeps on the 11-tile cell a 10 % error in T is
   caught 10 times in 10, a 5 % error in none of 5. Dividing by the largest s costs about a factor
   1.8 in chi-square. So the lab histogram shows equilibrium is reached and catches a clearly wrong
   T, but it is not a test of the sampler at the few-percent level (M4's exit test is).
2. **Mismatch names are a display convention.** By the two-edge rule at most two outline
   edges change, so a flip either moves one mismatch (1 healed + 1 created: the same name
   walks), removes a pair, creates a pair, or (next to an open edge) adds or removes one. No
   case is ambiguous. But which mismatch "walks" is not physics: two pairs that meet and
   exchange partners cannot be told apart. The trails should not be read as particle paths.
3. **Hand flips and the histogram.** A hand flip restarts the count (the chain is no longer
   the Metropolis chain from its start). A change of T also restarts it. Whether to discard a
   burn-in after a restart is left to the user (button "restart").
4. Rejection-free sampling stays out of the lab (plain sampler only), as the plan says.

## 5. Sources

- Tang and Jaric 1990, Eq. 6.1 (uniform pick over all vertices), as checked in M4 (brain map
  notes 18).
- M3: two-edge rule (`toggled_edges`), proven in M3 and checked here on every microscope
  event.
- M4: `MetropolisSampler`, `Stream`, `list_states`, `pooled_chi2`, `mean_with_error`; M4
  exit test 92/92 and References note 18.
- Claude lab review (`/mnt/project-files/lab/claude-lab-review.md`), top idea: the decision
  bar; the plan's lab leftovers (rev 243).
