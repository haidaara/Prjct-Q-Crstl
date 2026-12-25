# M8 design

What is built, where, and why in this form. The physics behind it is in `research-note.md`;
the runs and the criteria are in `exit-test.md`.

## Parts

| Part | File | What it is |
|---|---|---|
| Long cells | `src/lattice/long_cells.py` | Periodic cells of the Penrose tiling with a separate pair of Fibonacci numbers for each period, so that a front has room to travel. With equal pairs, the cells of M1. |
| Front sampler | `src/sampler/fast/kernel_front.c`, `front.py` | The compiled sampler of M5 with a temperature that depends on place and time, a pinned strip as the seed, and the places of the mismatches. |
| Exact small cell | `tests/m8/exact_profile.py` | Every tiling of the 29-tile cell with a pinned strip, and the probability of each, carried forward attempt by attempt under a moving front. Written from M1, M3 and the formula of the profile, not from the kernel. |
| Runs | `scripts/m8/common.py`, `parts.py`, `hot_starts.py`, `production.py` | Cells, hot starts, one run from a plain description, resumable store. |
| Analysis | `scripts/m8/exit_test.py`, `figures.py` | Criteria and figures. |

## Decisions

1. **A new kernel file.** The gates checked `kernel.c` and `kernel_open.c` byte for byte, so they
   stay as they are. `kernel_front.c` includes `kernel.c` and adds only the temperature, the
   frozen vertices and the list of mismatches. With one temperature and no strip it repeats
   the older kernel move for move (unit test).
2. **The temperature of a flip is read at the centre of its hexagon.** The flip moves the
   vertex but not the hexagon, so the flip and its reverse read the same temperature. Reading
   it at the vertex would favour moves towards one side in a temperature that varies in
   space, and an artificial drift would look like an effect of the front.
3. **The front moves with the clock, not with the tiling.** The temperature profile is imposed.
   There is no latent heat and no surface that chooses its own speed. The front cannot stall;
   what can fall behind is the order. This is what makes it an ordering front.
4. **Two mirror fronts from one pinned strip.** The cell is periodic, so a front needs a place to
   start and a place to end. Starting both at a pinned strip of ideal tiling gives the seed its
   meaning: it says where the tiling should stand, and the drift from it can be measured. The
   fronts meet at half the height; everything is read before they meet.
5. **The matched control has the same local history.** A place passed by a ramp of width w at speed
   v cools linearly in beta during w / v sweeps. The control cools the whole cell in that way.
   Both begin from the same hot start, so differences are taken pair by pair.
6. **Same place in the comparison.** At distance D behind the front the ramp ended D / v sweeps ago.
   The control is read at that time after its own ramp. "Equal distance" compares fronts of
   different speed, "equal time" compares a front with its control.
7. **A short quench at the end of every run** (300 sweeps at zero temperature) removes the thermal
   mismatches and the free pairs, so that cold sides of different temperature are compared by what
   they left frozen.
8. **Hot starts are shared and long.** The slowest motion of the hot tiling is its sliding away from the
   pinned strip, about 14,400 sweeps. Each hot start runs five times as long.

## Limits

* The four-level model only, on periodic cells. The number of tiles is fixed.
* The liquid is a tiling at infinite temperature, not a liquid.
* The temperature profile is linear in beta, not in temperature.
* Time is the count of Metropolis attempts. At one speed the heat-bath rule is run beside it.
