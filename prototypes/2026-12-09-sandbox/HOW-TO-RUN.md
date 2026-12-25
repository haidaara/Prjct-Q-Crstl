# 9 December 2026 sandbox prototype: how to run it from a clone

**Status: feasibility test, not project code.** Copied unchanged from the project's shared analysis folder
(`analysis-2026-12-09/`) during M0 on 10 December 2026. See `README.md` in this folder for what each script
does and the corrections made the same day. Nothing in `src/` uses these files.

## Paths

Twelve scripts hard-code the sandbox paths they ran in:

- `/tmp/qc/desktop` = a checkout of this repository (the Desktop state, now commit 52d3c48 or later; `verify1.py` to `verify3.py`
  use the first engine, which left `main` on 25 December 2026: use the tag `m0-december-baseline`),
- `/tmp/qc/scratch` = this folder (so that `from proto import Model` works), also used by `verify3.py` for output.

The scripts are kept byte-for-byte as they ran. To rerun them on Linux or macOS without editing:

```bash
# from the repository root
mkdir -p /tmp/qc
ln -sfn "$PWD" /tmp/qc/desktop
ln -sfn "$PWD/prototypes/2026-12-09-sandbox" /tmp/qc/scratch
cd /tmp/qc/desktop            # verify1-3 load data/... relative to the current folder
python -B prototypes/2026-12-09-sandbox/proto.py
python -B prototypes/2026-12-09-sandbox/proto_run.py      # anneal (minutes)
```

On Windows, either use WSL, or replace the two prefixes in a private copy (the logic needs no change).
Scripts with the paths: arrows.py, debruijn_rule.py, overlap_count.py, proto.py, proto_heat.py, proto_run.py,
speed_check.py, verify1.py, verify2.py, verify3.py, worm_walk.py, worm_walk2.py. `cell_census.py` needs no input file.

## The fixed outline (exact definition used by `proto.py`)

- State: each tile is its lower integer corner `lo` in Z^5 plus its two edge families `(f0, f1)`; its four corners
  are `lo`, `lo+e_f0`, `lo+e_f1`, `lo+e_f0+e_f1`. Read from `lattice_coords` and `strips` of the stored tiling.
- A flip is allowed at a lattice vertex `v` only if exactly three tiles meet at `v` and the six unit steps from `v`
  to their neighbouring corners are three directions each used exactly twice (`Model.hexagon`). The flip moves
  each of the three tiles by the step along its third family, which moves `v` across the hexagon to `v + sum(steps)`.
- The six outline vertices of the hexagon never move, so the outline of the whole 4,406-tile patch can never
  change: there are no tiles outside it, and a vertex on the patch rim has fewer than three tiles or an incomplete
  hexagon. This is the "fixed outline" (fixed boundary) of the counts below. No tile is pinned in addition.
- With this rule 2,258 vertices of the reference can flip (the old engine offers 2,142 three-tile clusters).

## Known naming slip

In `proto.py` the arrow kinds 's' and 'd' are swapped relative to the literature: edges ending at an index 1 or 4
vertex (labelled 's' here) are the double-arrow edges. The mismatch counts are unaffected.
