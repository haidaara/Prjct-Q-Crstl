# Sandbox checks, 9 December 2026

These scripts were run in a cloud sandbox on a copy of the project (GitHub commit 358c96a plus the changed Desktop files).
Nothing here is part of the project code and nothing in the project was modified.

- `verify1.py`, `verify2.py`, `verify3.py`: independent checks of the existing simulator (reference energy and its breakdown,
  energy change of single flips, 400-proposal runs at T = 5 and T = 0.05). Logs: `run_T5.log`, `run_T005.log`.
- `arrows.py`: derives Penrose arrow decorations from the saved 5D labels and counts mismatched edges for every direction convention.
- `proto.py`: feasibility prototype of an integer-lattice flip model with matching-rule energy (arrows carried by the tiles).
- `proto_run.py`: scramble at infinite temperature, then anneal. Logs: `anneal_fast.log` (20 sweeps per stage),
  `anneal_slow_s11.log`, `anneal_slow_s12.log` (100 sweeps per stage, seeds 11 and 12).
- `proto_heat.py`: stability of the perfect tiling at fixed temperatures. Log: `heat.log`.

The scripts expect the project at `/tmp/qc/desktop`; change the paths to rerun elsewhere.

## Added 9 December, evening (after the ChatGPT cross-check)

- `speed_check.py`: prototype time per real flip proposal (a pick that lands on a vertex that can flip).
  Result: 160 to 290 microseconds per real proposal, 0.23 to 0.65 s per sweep depending on temperature and state.
  The old engine needs 0.54 to 0.64 s per proposal, so the speed-up is about 2,000 to 4,000 times, not 10,000.
- Correction: the slow anneals first record zero mismatches after 1,020 sweeps (seed 11) and 1,120 sweeps (seed 12),
  counting the 20 hot sweeps. Earlier notes said 1,320 and 1,420.
- Correction: in `proto.py` the labels 's' and 'd' are swapped relative to the literature. Edges ending at an
  index 1 or 4 vertex (labelled 's') are the double-arrow edges. Mismatch counts are unaffected.

## Added 9 December, late evening (second reading of de Bruijn 1981)

- `debruijn_rule.py`: tests de Bruijn's rule for the single arrows (part I, Fig. 1 and Sec. 5) on the 4,406-tile reference:
  two tiles sharing an edge between an index-2 and an index-3 vertex must have, at the same end, angles that are both acute
  or both obtuse. Result: 8,637 shared edges = 4,331 single-arrow + 2,165 (index 1-2) + 2,141 (index 3-4); violations: 0.

## Added 9 Dec, late evening (Master plan thread): cost of a moving mismatch in the four-level model
- `worm_walk2.py` (log: `worm_walk2.log`): on the 4,406-tile reference, with the Tang-Jaric energy in de Bruijn's arrow-free form (count the index 2-3 edges whose two rhombi disagree, acute against obtuse, at the same end; vertex index kept in 1..4). Flips one hexagon, then a neighbouring hexagon that shares an outline edge with it, then a third.
- Result: 2,258 hexagons (1,634 long with centre index 2 or 3, 624 short with centre index 1 or 4). Hexagons overlap: 2,445 tiles belong to two hexagons, 1,884 to one, 77 (at the rim) to none. A "neighbour" below is a hexagon that shares an outline edge and no tile with the first. One flip costs 2 (2,205 cases) or 1 at the rim (53). A second flip across a shared double-arrow edge (index 1-2 or 3-4) always adds 2 (4,270 interior cases). Across a shared single-arrow edge (index 2-3): long-long keeps the energy at 2 in all 458 interior cases; long-short keeps it at 2 in 1,172 cases and raises it to 4 in 730; short-short always raises it to 4 (886). Chains of up to 38 flipped hexagons were followed at constant energy 2.
- Meaning: in the four-level model the two mismatches made by one flip can move apart along a chain of hexagons at no cost. `worm_walk.py` is the first attempt, which looked at the wrong neighbours (vertices that the first flip makes flippable; flipping those costs 4); kept for the record.

## Periodic-cell census (added late on 9 December)

- `cell_census.py`, `cell_census.log`: counts the tiles and the unavoidable mismatches of the Tang-Jaric periodic cells from their two integer period vectors, without building a tiling. Formula from the ChatGPT review of the papers, recomputed here and by the References thread (brain-map file 09).
- Result: cells of 11, 29, 76, 199, 521, 1364 and 3571 tiles, each with exactly 2 unavoidable mismatches. The published sizes start at 76. The 76-tile cell has about 10^13 states by the entropy estimate, so listing all its states is not feasible; the 29-tile cell (about 10^5) and the 11-tile cell (about 10^2) are the candidates for an exhaustive test. Not yet checked: whether these two small cells are sound (no tile or hexagon meeting its own periodic image).
