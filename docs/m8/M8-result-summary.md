# M8 result summary for the cross-checks

DRAFT: written while production ran; the numbers marked [..] are filled from the exit test.

Milestone M8 of the master plan (rev 288), route 8a: a cold front that moves through a hot, disordered tiling of the
four-level Penrose model. Branch `claude/project-thread-h4vmuz`, on main. Written for the reviews (References, Independent
review), in the four parts asked for.

Where things are: protocol and record `docs/m8/exit-test.md`; thesis-style note `docs/m8/research-note.md`; design
`docs/m8/design.md`; plain-language lesson `docs/m8/lesson.md`; logs `docs/m8/logs/`; figures `docs/m8/figures/`. To rerun:
`python scripts/m8/hot_starts.py` (about an hour on four cores), `python scripts/m8/production.py` (3,320 runs, resumable),
then `python scripts/m8/exit_test.py` (never while production runs) and `python scripts/m8/figures.py`. Side checks:
`mismatch_walk.py`, `wave_rates.py`, `wave_theory.py`, `charge_stiffness.py`. The dry run takes `--dry`. Needs scipy,
matplotlib and a C compiler.

## 2. Computation

* New sampler `FrontSampler` (`kernel_front.c` includes the gated kernel of M5 unchanged): the inverse temperature of a
  move is that of the profile at the centre of the hexagon, which the move does not shift, so the move and its reverse
  read the same temperature. With one temperature it repeats M5's kernel move for move.
* Its law was compared with an exact calculation on the 29-tile cell with a pinned strip: 960 tilings, probabilities
  carried forward attempt by attempt under a moving front, both acceptance rules.
* Every run ends with seven checks; the ribbon measure of M7 counts the mismatches a second time.
* Runs are deterministic from text seeds; the store resumes after a kill (G47 line G).
* Known weak points: hot starts are shared by all conditions (differences are paired; two different conditions are not
  independent of each other); the control is read over the whole free part and the front at places 20 to 68 edge lengths from the
  strip for the nearest zone (gate G52 measures what that does); wide cells have 20 runs.
