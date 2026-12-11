# Lesson L4: annealing, damage and healing, watched (11 December 2026)

A plain-language lesson for stage L4 of the lab studio: what the annealing console shows, what
to try, and what to read from it. It goes with milestones M5 (equilibrium) and M6 (annealing and
healing). Start the lab with `Start Lab.cmd` and press "Annealing console (L4)" at the top.

## 1. What annealing is here

A tiling at temperature T is moved by the Monte Carlo of M4: pick a vertex, try its flip, keep
it if the energy falls, and if it rises by ΔE keep it with probability e^(−ΔE/T). The energy is
the number of red edges (mismatched arrows). At high T almost every flip is kept and the tiling
fills with red edges; at T = 0 only flips that do not raise the energy are kept. **Annealing** is
cooling step by step: a *plan* (schedule) says which temperature to hold and for how many
sweeps (one sweep = as many attempts as there are vertices). That is what Kirkpatrick, Gelatt
and Vecchi called an annealing schedule, and what M6 ran 41,424 times.

A periodic cell can never be perfect: its lowest energy is 2, two red edges that the cell's
shape forces (M5). "Healed" means energy 2 again.

## 2. Try this

1. **Cool slowly and quickly.** Run A: the default plan (β = 0, then T = 1, 0.5, 0.33, 0.25,
   then 0). Copy to B, change B's plan to a quench (preset "quench") after the hot stage, start B.
   Press Play. Watch the curve against sweeps: A comes down in steps; B drops fast and then
   often stops above 2 (a *trap*: M6 found that a zero-temperature quench gets stuck on 12 % of
   76-tile cells and on 54 % of 1,364-tile cells).
2. **Damage and heal.** On a healed run turn the brush on, click the middle of the tiling (a disc
   of 30 % of the vertices), keep "Hot T" 1000 (infinite temperature) and press "Heat this
   zone". The ringed region fills with red edges while the rest stays cold. Then the plan goes
   on and the red edges walk, meet in pairs and vanish. The page writes "E = 2 reached … sweeps
   after the damage": M6's healing time, from the end of the damage to the first flip that brings
   the energy to 2. It also says the energy just before the damage: only if that was 2 is the
   time a repair of a healed tiling.
3. **Paint.** Choose "paint strokes" and draw a line across the tiling: only the vertices near
   the stroke are heated.
4. **Look at the hidden dimensions.** The small inset beside each tiling is perpendicular space:
   every vertex at its hidden position h̃. In an ordered tiling they sit inside their four
   pentagon windows; disorder pushes some out (×). Choose the colour "phason field" to see the
   same thing on the tiling: tiles whose corners sit far from the mean glow yellow.
5. **Diffraction.** The peak plot shows each diffraction spot's height divided by its height in
   a perfect tiling, against |Q⊥|², how strongly that spot "feels" the hidden dimensions. Hot
   tilings lose the spots on the right first. Click a spot: the tiling is coloured by that
   spot's local phase. One colour everywhere means the waves of that spot stay in step; a change
   of colour is a slip of the hidden coordinate (a phason defect) as that spot sees it. Strong
   spots stay mostly in step even after long heating; weak spots (far right) lose step first.
6. **Compare.** Start A and B with the same settings: the colour "A vs B" shows no difference,
   even when the two tilings have moved as a whole. Change B's seed: the tiles that differ
   appear in yellow.

## 3. What to read from it, and what not

- The energy–temperature plot builds up as the run goes. Its big marks are averages of the second
  half of each stage. When the stages are short they can lie above the dashed equilibrium curve
  of Tang and Jarić on cooling and below it on heating: the run has not had time to follow the
  temperature. That is hysteresis
  made visible, **not** a measurement; M5 measured the equilibrium curve with long runs and error
  bars.
- The mean vertex index is 2.5 on average (exactly, by the half-turn symmetry of M4). At low T it
  wanders slowly away and back: that is the slow mode that the energy cannot see (M4, M5).
- One run is one sample. M6's conclusions come from thousands of runs.

## 4. Why you can trust what you see

Every move is made by M6's own annealing code on M5's compiled sampler. The page only draws. A run
can be saved and is then a script: "Check replay" makes it again in the engine and compares every
reading. The stage's acceptance test drove a whole run by hand on the page and compared it with a
script that uses only M6's functions: every one of 821 readings, the healing time and the final
state were identical (`exit-test-L4.md`).
