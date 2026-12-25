# M9 design

What is built, where, and why in this form. The physics and the predictions are in `research-note.md`,
the runs and pass lines in `exit-test.md`.

## Parts

| Part | File | What it is |
|---|---|---|
| Way of the front | `src/lattice/arrival.py` | For each place, how far a front has to go to reach it: straight, or by the shortest way round a disc or an ellipse, so that two arms meet behind it. |
| Sampler | `src/sampler/fast/kernel_arrival.c`, `arrival.py` | The sampler of M7 (pores, pins) with the moving temperature of M8. Books every flip that lets a mismatch through a wall to its open edge. |
| Floor and classes | `src/measures/forced.py` | The pieces of all ribbons between tiles that cannot move, their least number of mismatches, their doors, the row of sides along each. |
| Walk model | `scripts/m9/walk_model.c`, `walk_model.py` | Independent ribbons: the prediction for the doors without a fitted number. |
| Runs | `scripts/m9/common.py`, `parts.py`, `production.py` | Hot starts, layouts, one run from a plain description, resumable store. |
| Analysis | `scripts/m9/exit_test.py` | Criteria and tables. |
| Tests | `tests/m9/` | Against the samplers of M7 and M8 move for move; against exact probabilities on 29 tiles with a pore and with a pin; the floor against full listings; the doors. |

## Decisions

1. **The checked kernels stay as they are.** `kernel_arrival.c` includes `kernel_open.c` and adds the temperature and
   the booking of doors. The rejection-free loop is written out again for the booking and is tested move for move.
2. **The front goes round the obstacle by the shortest way.** This is what an isotropic front of constant speed does,
   and it gives the two arms and the meeting line of the experiment. The straight front, which ignores the obstacle, is a control.
3. **Two kinds of wall.** *Cut* from the hot tiling: as disordered as the liquid stand-in, the nearest thing to the frozen particles
   of Wang et al. *Fit*: cut from the ideal tiling and in place during the hot start, so that the perfect tiling outside would fit
   it. The difference between them is the effect of the wall.
4. **Pore, pin and ghost from one hot start.** The same tiles at the same place are taken away, pinned, or left alone while the front bends
   as if they were there. Pore against pin on the same pieces of ribbon tests the open door. Pore against ghost
   separates the obstacle from the bent front.
5. **Doors are read at zero temperature.** At beta 4 they swing all the time and the net count through them drowns in
   the traffic. So part b lets the tiling behind the front relax at zero temperature, where each loss is final.
6. **Speed is read at the cold side.** Part c holds beta 4 for 30,000 sweeps. At each reading a copy settles 300 sweeps at zero temperature,
   which removes thermal pairs, and the run goes on from where it was.
7. **"Healed"** is the lowest energy found in long anneals of the same layout without a front (part d). The floor is printed
   beside it as a floor.
8. **The front ends when it has passed every place.** Behind the obstacle the arms arrive late, so the last place is reached
   after the other front has crossed the middle of the cell.

## What each run records

Place of the obstacle, number of doors, number of tile orientations present (must be 10), the position of the tiling relative to the wall
before and after, per class (M, Z, F) the number of pieces, mismatches, floor and sum of |net|, all mismatches within 45 edge lengths of the obstacle,
the losses through doors, and ten checks: energy recounted; tiles; walls, pins and strip where they were; every door used is a
door by the wall angles; door count equals the count of odd flips; mismatches counted ribbon by ribbon; floor, lean and length of every piece as
at the start, none gone, closed ribbons too; net side of every piece within its number of doors; shut pieces not below their floor.

## Limits

The arrival table has a grid step of 0.25: up to 0.12 edge lengths of error at the line where the arms meet (`exit-test.md`, Section 2.1).
See `research-note.md`, Section 7.
