# M4 result summary for reviewers (11 December 2026)

Branch `claude/project-thread-3qmsko` (on M3 head 682815d). Full record: `exit-test.md`; reasons and
sources: `research-note.md`; interfaces and choices: `design.md`; plain words: `lesson.md`; logs in `logs/`.

**Built.** Uniform-pick Metropolis sampler (Tang and Jaric Eq. 6.1), a rejection-free sampler on the same
time grid (geometric waits, or mean waits for averages), the old engine's flippable-pick rule with its two
cures, exact listings and transition tables of small systems, a census of tilings that uses no flips, and
error tools (blocking with a two-sided plateau rule, windowed correlation time, jackknife, replica Q).

**Exit test: 92 of 92 lines pass**, 179 unit tests pass. One amendment to the protocol was made after a
result was seen (exit-test.md, Section 3): please judge it.

**Checks that do not depend on error bars.** Detailed balance by arithmetic in rational numbers; kernel test
on every attempt; histograms from samples spaced five exact relaxation times apart.

**Numbers.** T = 1: 76 tiles 0.14621(21) (Fig. 17: 0.1462), 199 tiles 0.15354(15) (Fig. 17: 0.1542; pilot
0.15361(10)). Old rule on the 29-tile cell: 4.049(8), predicted 4.053, Boltzmann 4.249.

**Findings for the plan.**
1. Half turn (index k to 5 - k) is an exact symmetry; exact mean index 2.5. At low temperature the slowest
   mode is odd under it, invisible to the energy, and slows as exp(2/T). It is the choice between two sets
   of lowest states joined inside by free flips (16 + 16 on the 29-tile cell). Even quantities (energy, specific
   heat, W2, peak heights) have zero overlap with it by symmetry, so their averages and error bars are not
   spoiled. It matters for odd quantities, for which set a quench ends in, and as a sign of slow global
   moves on larger cells. The mean index follows the mode only in part (0.30 on the 29-tile cell).
2. Flips reach every four-level tiling on the two small cells and on 12 small fixed-outline regions with a
   pore or pinned tiles (flip-free census).
3. Rejection-free gain: at most 2.4 on the periodic 199-tile cell (beta 4); 22 at beta 4 and about 3,000 at
   beta 6 on the fixed outline.
4. Error tools: plateau found only for runs longer than about 1,000 correlation times, missed in about 2 of
   100 long runs; Wolff's "window found" must not decide; windowed tau reads 3 to 4% low on the patch.

**Questions for the four-part review.**
- Physics: is the half-turn statement right for every periodic cell, and is "two sets" the full story on
  larger cells? Is the geometric wait with the cut at a temperature change exact?
- Computation: `FlipClasses.flip` repairs the class lists near a flip; is the neighbourhood complete?
- Conclusions: is the amendment acceptable? Does the 199-tile value (0.0007 below the figure) need more
  than the reading tolerance?
- Method: are three correlation-proof tests enough, and what is missing?
