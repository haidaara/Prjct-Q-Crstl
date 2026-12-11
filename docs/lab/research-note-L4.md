# Lab stage L4: research note (11 December 2026)

Stage L4 brings the annealing of M5 and M6 into the lab: a schedule editor, a damage brush,
heating and cooling curves that build up while the run goes on, and two runs side by side. As in
L3 the research step worked from the project's own tested code and records (M5 and M6 with
their exit tests and reviews, M2's measures, the plan's L4 rows and lab leftovers) and from the
reference notes of the brain map, as haidar asked on 10 December ("do whatever is efficient").
No physics was decided here (haidar's rule this week); section 4 lists what was met and left for
the plan maker.

## 1. Which engine can make "the same run as a script"? M6's runner.

The acceptance test compares a scripted run with the same run driven from the lab. Two engines
were candidates: the M4 Python sampler the microscope uses (L3), and M6's runner on M5's
compiled sampler. The scripted annealing runs of the project, the 41,424 runs of M6's exit test,
were all made with the second. The two do not draw the same random numbers (M4 uses
Mersenne Twister streams in Python, the compiled sampler xoshiro256** streams in C), so a lab run
on the M4 sampler could only ever equal a script on the M4 sampler, which is not how the project
anneals. The console therefore runs `runner.anneal`.

What makes a lab run equal to a script, as read in M6's code and tests:

- `anneal` changes the temperature only at stage boundaries known in advance, and reads only at
  attempt numbers given in advance (M4 exit test part 11: the law of the sampler holds across a
  temperature change at preset attempt numbers);
- a schedule run in pieces makes the same moves as the uncut schedule (`tests/m6`,
  `test_anneal_is_the_uncut_run_and_reads_at_the_set_attempts`), and the stop at the first
  passage to the target energy is followed by the same moves (`test_run_until_stops_at_the_flip_that_reaches_the_target`);
- a zone of vertex slots with its own β is M6's damage mechanism (`disc_zone`, `damage`,
  `test_zone_decides_the_temperature_of_each_move`).

So the console asks for whole sweeps, records each change with its attempt number, and runs each
piece as a one-stage M6 schedule. Checked three ways: the unit test runs the console in random
pieces against an M6-only script for three cells, both rules and all three starts
(`tests/lab/test_l4.py`); a run with damage at the start equals one uncut `anneal` call; and the
browser check drives the page by hand against a stand-alone script that never imports the
console (`check-l4.cjs` part 1: 821 readings, healing time, nine stage energies and the final
hash identical).

## 2. Sizes and speeds (cloud container, one core)

| Cell | engine, per sweep with a reading | frame (tiles, red edges, perpendicular points, phason field) | frame size | peaks (first time, then cached) |
|---|---|---|---|---|
| 76 | 0.14 ms | 2 ms | 5 KB | 0.5 s |
| 199 | 0.17 ms | 6 ms | 13 KB | 1.1 s |
| 521 | 0.30 ms | 9 ms | 34 KB | 1.3 s |
| 1,364 | 0.59 ms | 35 ms | 92 KB | 1.4 s |

A saved run of 521 tiles with 30 sweeps is 17 KB; the acceptance run (199 tiles, 820 sweeps,
reading every sweep, 9 stage-end frames) about 0.2 MB. The page asks for the next piece only after
drawing the last, so at "as fast as the engine" the chunk grows until a frame takes about 0.1 s.
In the headless browser here a 199-tile frame took 7 to 30 ms in all.

Zone drift: a vertex keeps its slot when it flips (M6). Measured on 521 tiles, 20 sweeps at
infinite temperature in a disc of 20 % of the vertices: the zone's vertices moved on average 0.17
edge lengths and at most 1.2. The zone stays where it was drawn.

## 3. The plan's L4 leftovers: what each display shows and on what it rests

**Heating and cooling curves.** The energy per tile is drawn against T at every reading, and the
mean of each finished stage's second half as a larger mark, shaped by whether the stage followed
a cooling or a heating step. Tang and Jarić's fitted equilibrium curve (Eqs. 6.11, 6.12, as
checked in M5, `scripts/m5/targets.py`) is drawn dashed for orientation. On a finite cell with
stages of finite length the marks are not equilibrium values (M5 needed thousands of correlation
times; M6 shows how long a cell takes to heal), so the plot shows hysteresis and lag, not a
measurement. Said on the page.

**Phason field.** h̃ = T n is the perpendicular coordinate with the cell's uniform strain taken
out (Tang and Jarić Eq. 2.21, M2's `perp_map`); "with the drift removed" is read as subtracting
the mean, the run placement fixed in L3 and used by M6's `WindowCounter`. Each tile gets the mean
of |h̃ − ⟨h̃⟩| over its four corners. Even the ideal cell is not uniform under this map, because
the vertices of a perfect tiling fill their windows: the map shows where points sit far from the
mean, and a phason flip shows as a jump.

**Peak height against |Q⊥|².** Peaks are the reciprocal vectors of the cell with indices m from
−3 to 3 (m₄ = 0), |Q| up to 10, one per ±Q, kept when the ideal height I₀ is at least 0.01. I is
M2's `structure_factor` on the M1 state, I₀ M2's `ideal_peak_height` (vertices filling their
windows evenly), |Q⊥| the vector a that M2's ideal height solves for (zero strain: Q⊥ of Tang
and Jarić Eq. 2.20). Janot p. 313 (brain map note 07) says the intensity falls with Q⊥ under
phason disorder; the plot shows that fall: on a 521-tile cell after 3 sweeps at β = 0 (seed 1) the mean
ratio is 0.87, 0.61 and 0.22 at |Q⊥|² = 0.9, 3.3 and 11.1. Within these index ranges a periodic
cell gives only three values of |Q⊥|².

**Phase of a chosen spot.** For the spot Q, each tile gets the local amplitude
A_t = Σ_v w(d) exp(i Q·r_v) with a Gaussian weight of the distance from the tile's centre (radius
2.5 edge lengths by default, all periodic images within three radii), and its phase relative to
the whole sample's amplitude. This is the idea of geometric phase analysis in electron
microscopy (Hÿtch, Snoeck and Kilaas, Ultramicroscopy 74 (1998) 131, cited from the
bibliographic record; the paper was not read here). On the ideal cell the phase is nearly one
value (circular mean length above 0.95 for the strongest spot, unit test); disorder spreads it,
but not fully for strong spots: the Independent review found the strongest spot still at
|⟨e^{iφ}⟩| = 0.965 after 200 sweeps at infinite temperature. The map shows slips, it does not
promise that a hot tiling loses the phase.
The radius sets how local the phase is and is a choice of display.

**Two runs compared.** A shift of the whole tiling by a zero-sum integer vector keeps every
vertex index, the arrows and the energy (M4, `src/lattice/shift.py`). `compare` tries every shift
that takes a vertex of A of the lowest index present onto a vertex of B of the same index and
keeps the one under which most tiles agree; the layer shows the tiles left over. Two runs with
the same settings and seed differ in 0 tiles; the same run shifted by (1, −1, 0, 0, 0) also 0
(unit test).

## 4. Met and noted, not decided (for the plan maker)

1. **I/I₀ of the ideal cell is not 1 for the weak peaks.** On 521 tiles the strong peaks
   (|Q⊥|² < 4) are within 5 % of 1, but peaks at |Q⊥|² ≈ 11 range from 0.90 to 1.15 on the ideal
   cell: I₀ is computed for windows filled evenly, and a finite cell does not fill them evenly.
   Any use of the fall-off as a second measure of the phason width (the plan's "cross-check to
   be tested in M5") has to divide by the ideal cell's own heights or use large cells. Nothing is
   fitted on the page.
2. **Which relation the fall-off should follow** (a Debye–Waller form exp(−c|Q⊥|² W²), with which
   c and whether W² or W² − W₀ of M5) is not drawn. It belongs to M5's cross-check.
3. **Healing time after a brush** is counted from the end of the damage stage to the first flip
   that brings the energy to 2, as M6 times healing after damage. With a zone, the rest of the
   cell may hold mismatches of its own; the time is then the time for the whole cell. It is a
   repair time only if the run stood at E = 2 when the damage began, so the engine records that
   energy with each passage (`energy_before_damage`) and the page says it (Independent review).
4. **Stage means on the e(T) plot** are second-half means of one run (of the stage's own
   attempts and own readings, also when a brush cuts it; fixed after the Independent review, F1), not equilibrium averages
   with errors. If the lab is ever quoted for hysteresis, a protocol like M5's is needed.
5. **Colour for the phase** is the HSL hue circle, which is cyclic but not perceptually even.
   Crameri et al. (2020), named in the plan, recommend perceptually even cyclic maps; one could
   replace the hue circle later. The phason field uses viridis (five anchors, linear between).
6. **No fixed outline in the console.** The compiled sampler knows periodic cells only, so
   annealing a patch with a frame, and pins and pores, wait for M7's engine (L5).

## 5. Sources

- Master plan: lab stages table (L4 row), "In the live lab" lines of M5 and M6, the lab
  leftovers for L4 (rev 281).
- M6: `src/annealing/{runner,schedules}.py`, `tests/m6`, docs/m6 (design, exit test, lesson).
- M5: `src/sampler/fast`, `scripts/m5/targets.py` (Eqs. 6.11, 6.12 as checked on the page).
- M4: `src/lattice/shift.py` (zero-sum shifts, half turn).
- M2: `src/measures/{perp,fourier}.py` (h̃, windows, `structure_factor`, `ideal_peak_height`).
- Brain map note 07 (Janot p. 313: intensity falls with Q⊥ under phason strain), note 01 (the
  Debye–Waller-like quantity of Tang and Jarić), note 15 (wording of that claim on the L2 panel).
- Hÿtch, Snoeck and Kilaas (1998), Ultramicroscopy 74, 131–146: geometric phase analysis
  (bibliographic record only).
