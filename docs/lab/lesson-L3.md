# Lesson L3: watching the Monte Carlo decide

*For the live lab or the preview replay. About fifteen minutes.*

Stages L1 and L2 showed one tiling and how ordered it is. Stage L3 shows how the computer
explores tilings: one attempt at a time under a microscope, then thousands per second as a
movie, and finally a histogram that proves the exploration visits each tiling as often as
statistical physics says it should.

## 1. One attempt, under the microscope

Set the speed to "3 picks/s (stages)" and press **Next step** a few times. Each attempt has
three stages: *Selected* (a vertex is picked, uniformly among all vertices: Tang and Jaric
1990, Eq. 6.1), *Trial flip* (if three tiles close up a hexagon round it, they are shown at
their new places) and *Result*.

Most picks are not hexagon centres: nothing can move, and the panel says why (four or more
tiles meet there, or the hexagon touches the fixed outline, or the four-level rule forbids
it). These attempts still count as time: a sweep is one attempt per vertex.

## 2. The twelve edges: where ΔE comes from

When a hexagon flips, its three tiles swap places inside it. Look at the strip under the
decision panel. It lists the hexagon's **six outline edges** (top row, before and after) and its
**three inner edges before and three after** (bottom row). Red is a mismatch: two single
arrows pointing against each other, costing 1 each.

Three facts you can check on every move:

- the inner edges are never red (a hexagon's own tiles always match inside it);
- only **two** outline edges can change (the boxed ones): this is the "two-edge rule" proven in
  M3;
- so ΔE is −2, 0 or +2 (or ±1 next to an open edge). ΔE = 0 means a mismatch has simply
  moved: under the strip you read "walk #12".

## 3. The gamble

If ΔE ≤ 0 the move is always kept and no random number is drawn. If ΔE > 0 the bar appears:
it is filled up to p = exp(−ΔE/T), and the random number r drawn by the sampler is dropped on
it as a yellow marker. **Kept exactly when r lands in the filled part.** The small curve beside
it is exp(−ΔE/T) for all ΔE, with this move's ΔE marked.

*Try:* at T = 1.2, a +2 move is kept with p = exp(−2/1.2) = 0.189: about one in five. Count
the ✓ and ✗ of twenty +2 moves. Then set T = 0.4: p = exp(−5) = 0.0067, almost never.

Every number here is the engine's (the M4 sampler of the project). The lab's checks redo 20
moves by hand from what is drawn on the screen (`docs/lab/logs/hand-check-L3.md`); you can do
the same with a calculator.

## 4. The movie

Choose "Movie · 10,000 attempts/s". Now only the kept flips are shown, each at its own
moment. Watch the red mismatches: at high T they are born in pairs and spread; at low T they
wander (the trails show where each named mismatch has been) and meet and vanish in pairs.
The curves below plot, against time in sweeps, the energy, T, the share of attempts kept, the
width W² of the points in the hidden dimensions, and the height of a diffraction peak.

*Try:* on the reference patch (4,406 tiles) heat to T = 2.5, then cool to 0.4 with the slider.
The energy falls quickly at first and then very slowly: the last mismatches must find each
other by wandering. This is the slow healing that M6 measured.

## 5. The histogram: equilibrium you can see

Open the 11-tile cell. It has only 20 different tilings (up to a shift), and for each the
exact Boltzmann probability exp(−E/T)/Z is known from the project's complete list (M4). The
histogram card counts which tiling the chain is in once per sweep; white ticks mark the exact
probabilities. Run the movie for a minute: the bars grow to the ticks.

The card also gives a chi-square test. Successive sweeps are not independent (the chain
remembers where it was), so the test divides by the "statistical inefficiency" s, how many
sweeps one independent sample is worth, measured from the counts themselves by blocking as in
M4. If you change T, the count starts again: the ticks have moved.

## Questions

1. Why is ΔE always even on a periodic cell? (Hint: two outline edges.)
2. At T = 1, a +2 move is kept with p = 0.135. If 30 % of picks are hexagons and half of those
   cost +2, about what share of all attempts are kept +2 moves?
3. Why would a histogram counted every attempt (rather than every sweep) not give a better
   test, even though it has more counts?
