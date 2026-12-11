# M7 design

What is built, where, and why in this form. The physics behind it is in
`research-note.md`; the runs and criteria are in `exit-test.md`.

## Parts

| Part | File | What it is |
|---|---|---|
| Ribbon measure | `src/measures/ribbons.py` | Ribbons from the tile list alone; per ribbon its end rungs, crossings, lean sum D, mismatches with their sides. Asserts the balance 2 net + exit - entry = D. Shares no code with M3, the kernels or the References scripts. |
| Sampler with obstacles | `src/sampler/fast/kernel_open.c`, `open.py` | The four-level model on any set of tiles: open edges, pores, pinned tiles. Rejection-free (Bortz, Kalos and Lebowitz) with a geometric clock, so that time is M4's count of attempts. Per-vertex temperature zones, stop at a target energy, attempt-by-attempt form for tests. |
| Layouts | `src/lattice/obstacles.py` | Shapes, tiles inside a shape, walls, rim, round patch, and `check_layout`, which every layout must pass when built or loaded. |
| Local order map | `src/measures/local_order.py` | Mean height of the ten strongest Bragg peaks of the ideal tiling inside a Gaussian window (Wang et al. 2025, supplement 2.6). |
| Listings | `scripts/m7/rings.py`, `exact_small.py` | Every tiling of small rings without flips; every state of the 29-tile cell with obstacles and its slow modes. |
| Runs | `scripts/m7/common.py`, `parts.py`, `production.py`, `exit_test.py`, `figures.py` | Layout table, one run from a plain description, resumable store, the analysis. |

## Decisions

1. **Own kernel instead of extending M6's.** M6's kernel assumes six-fold bookkeeping of a
   closed cell (every vertex full). With open edges a vertex can lack tiles in some sectors.
   The new kernel keeps, per vertex, its ten possible neighbours and a bit per sector that
   holds a tile. A flip is allowed only where three tiles close round the vertex. M6's
   kernel is untouched, and on a clean cell the two give the same run draw for draw, which is
   the first unit test.
2. **Rejection-free.** Near zero temperature with a pinned region almost nothing moves; the
   plain sampler would spend its time on refusals. Vertices are kept in lists by zone and
   energy change; the wait to the next move is drawn from the geometric law, so the state at
   any attempt number has the law of the plain sampler (M4, checked again here against the
   exact listing of a small cell with a pore).
3. **Pinned means the tile, not the vertex.** A vertex is frozen when it is a corner of a
   pinned tile. Pinned tiles still count in the energy: they keep demanding matching arrows.
4. **Obstacles are cut from the ideal tiling**, by tile centres inside a shape, then tidied
   so that no tile hangs by one edge. The pore then has height 0 and no dislocation
   (research note Section 2), and the ideal tiling of the rest stays reachable.
5. **A virtual wall in the clean layouts.** The clean cell carries the outline of the
   radius-6 obstacle without the obstacle, so that "near the wall" means the same edges with
   and without it.
6. **Zero-temperature reference.** With a pore the lowest energy is not known beforehand.
   The table uses E_ref, the lowest energy any run reached, and prints the ribbon bound
   beside it.

## Limits

* The model is the four-level model only (index window 1 to 4).
* Damage is made by flips with the obstacle present.
* Distances are to the midpoints of wall edges; the zones are defined on the start state.
