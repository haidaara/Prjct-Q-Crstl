# Open items from the studio's own audits (M0 research step, 10 December 2026; corrected at M0 closure)

Read in full: `learning-studio/library/simulation-audit.html` (24 Nov), `learning-studio/library/healing-study-2400/index.html`
(28 Nov), `learning-studio/library/lesson-audit.html` (23 Nov), and under `learning-studio/library/evidence/reports/`:
`Qcrystal Project Analysis.md.html`, `Qcrystal Verification Results.md.html`,
`Qcrystal Scientific Audit and Completion Plan.md.html`, `desktop-simulation-audit.json`.

Status words: **fixed on Desktop** = the 24 Nov repair says so and a test in the 8/8 suite covers it;
**open** = nothing in the code addresses it yet; **plan** = the master plan replaces the part concerned
(milestone named). M0 changes nothing; this list only makes sure no item is dropped.

## A. Engine and Monte Carlo

| # | Item (source) | Status |
| --- | --- | --- |
| A1 | T = 0 raised ZeroDivisionError after mutating three polygons; negative T accepted uphill; NaN silently rejected (simulation-audit 2, completion plan 3.2) | Fixed on Desktop: temperature must be finite and nonnegative; `validate_mc_transactions.py` tests zero-T rejection without mutation |
| A2 | Rejected or failed trials must restore tiles, adjacency and tracked energy, including exceptions after mutation | Fixed on Desktop (transaction tests inject failures after rebuild and during verification) |
| A3 | Energy verification consumed draws from the dynamics random stream, changing the trajectory (seed 123: proposal 4 or 2 changed) | Fixed on Desktop (separate stream; test compares decisions with checks on and off) |
| A4 | Candidate search admitted a tile with `immobile=true, flippable=true` | Fixed on Desktop (search and apply exclude pinned and removed tiles) |
| A5 | Accepted flips left stale `lattice_coords`/`strips` (residuals 0.309 to 0.588) | Fixed on Desktop (`penrose_lift.py`, flip updates lift; `validate_flip_lattice.py`) |
| A6 | Proposals are not symmetric: candidate pool changes (2,142 to 2,140; 2,141 to 2,139; 1,185 to 1,184), energy-only Metropolis rule is not Metropolis-Hastings; 1,299 acceptance probabilities in the 2,400-step study would change (max 0.308 points) | Open; plan M4 (sampler with exact transition-matrix test) |
| A7 | Run summaries need explicit pass/fail fields for drift and geometry; distinct counters for empty pool, invalid geometry, boundary rejection, thermal rejection | Open; plan M4 |
| A8 | Monte Carlo iteration counts are computational effort, not time | Plan M4/M6 (time axis rule) |
| A9 | `src/simulation/mc_engine.py` line 30 creates the energy-verification stream as `random.Random()` with no seed: with proposals seeded (e.g. 123 in `validate_energy.py`) the trajectory repeats, but which steps get verified differs from run to run (found by the ChatGPT M0 review, checked 10 Dec) | Open; plan M4 (every random stream seeded). Not repaired in M0 |

## B. Energy and phason term

| # | Item | Status |
| --- | --- | --- |
| B1 | `src/energy/phason_strain.py` rebuilds lifts searching only label sums [-3, -2]; verified lifts with sum -1 or -4 get the wrong lift (tile 262; 84 disagreements in the final constant-T state; rescoring changes energy by up to -42.9 and flags 90 to 11; one cooling decision changed) | Open; plan M3 replaces the energy |
| B2 | Phason cache keyed on tile id and center: a +1 shift of all five coordinates is invisible to it (warm cache returns the old value) | Open; plan M1 (lift is the state) |
| B3 | A center fit can accept a wrong lift (null shift keeps the projection) | Open; plan M1 |
| B4 | The energy has no matching rules; all 4,183 interior tiles are LOW_ENERGY; a verified move lowers the energy of the perfect tiling (-0.02427051); classifier branches for 5 or 7 neighbours never fire | Plan M3 (matching-rule Hamiltonian) and M5 |
| B5 | The raw phason score is nonzero on the ideal tiling (0.041 to 0.120 per tile); stiffness 0.3 and weight 0.5 act only through their product 0.15; pores and fronts change the bond coefficients | Plan M2/M3 |
| B6 | Stored vs fresh reference energy differ by 2.4e-9 | Recorded in the baseline; not chased |

## C. Healing measurement and obstacles

| # | Item | Status |
| --- | --- | --- |
| C1 | Healing threshold is estimated from the input's cached `local_energy` before recomputation (scaled cache: 0 vs 2,856 flags on identical geometry) | Open; plan M6/M7 (defects = matching-rule violations) |
| C2 | Three different "defect" counts in the code (absolute local energy, bulk excess over baseline, HIGH_ENERGY class) | Open; plan M2 (order measures) |
| C3 | Recovery fraction `(D_pre - D_end)/max(D_pre, 1)` even when there was no damage | Open |
| C4 | Fixed-defect selection on a clean input falls back to the pinned rim (422 measured sites with zero pins); generator adds one pin at density zero and divides by zero on an empty pool | Open; plan M7 |
| C5 | Pore validator succeeded when its directory was missing and counted pore centers as removed tiles (Nov audits) | Fixed on Desktop: checked on the committed `scripts/validation/validate_obstacles.py` (10 Dec, closure): it counts tiles flagged `removed`, checks them against the metadata, and a missing file gives FAIL and exit 1. Geometric validation of pores is item C10 |
| C6 | Pores remove tiles by center (faceted rim; 128 retained polygons reach into a disk); pins are one deterministic every-k-th arrangement | Plan M7 |
| C7 | Default obstacle config disables damage, so the production run is a stability run (consistent with Zenodo run 001) | Recorded (baseline section 6) |
| C8 | Run folder overwrite by default | Recorded; reruns use a new `run_name` |
| C9 | Pilots: every arm ended with more flags than before cooling; no evidence of recovery; one layout, three seeds | Plan M6/M7 (controls, independent layouts) |
| C10 | No geometric validation of pores (polygon overlap with the nominal disks, exposed edge length, connected components) | Open; plan M7 |

## D. Growth

| # | Item | Status |
| --- | --- | --- |
| D1 | Growth test imports missing `src.growth.context` and `src.growth.core` | Open (`scripts/test_growth_gateway.py` cannot run); plan M8 replaces growth |
| D2 | Attachment changes occupancy without refreshing the tracked total (8,967.40 saved vs 8,898.02 fresh; 14.92 vs 19.38) | Open; plan M8 |
| D3 | Legacy runner builds a partial energy config (phason off, ungrown-as-vacuum off) | Open; plan M8 |
| D4 | Default seed falls inside a pore (0 occupied); seed initialisation resets 418 pins to flippable | Open; plan M8/M9 |
| D5 | Growth "healed" = difference of HIGH_ENERGY counts over a changing population | Open; plan M8 |
| D6 | Batch runner injects paths into unused keys; density request 0.07 silently loads 0.10; analyzers read root-level `growth_steps` while files store `series.growth_steps` | Open |
| D7 | Growth only reveals a precomputed scaffold (no tile choice, no detachment) | Plan M8 |

## E. Outputs, provenance, studio

| # | Item | Status |
| --- | --- | --- |
| E1 | Record revision, configs, input hashes, seeds, cohorts, doses, schema version with every run | Open; this record does it for the baseline only |
| E2 | Zenodo link could not be verified by the studio audits either | Open (baseline section 6, item 3) |
| E3 | `plot_energy_landscape.py` defaults to a missing Phase 1 config; publication jobs point to inputs a fresh checkout lacks; MP4 needs an encoder | Open |
| E4 | FFT panel is a geometric diagnostic (unit-weight centers), not a structure factor | Plan M2 |
| E5 | Studio replays record the engine before the lift repair; first decisions change after it | Labelled (`learning-studio/data/REPLAYS-NOTE.md`) |
| E6 | Studio evidence links resolve to a local verification tree; hosting needs portable links | Open (studio track L1) |
| E7 | Release needs pinned environment, licence and citation files | Open; plan M10 |

Count: 39 rows (A 9, B 6, C 10, D 7, E 7). The first version of this list had 37 rows (it was wrongly announced as 39); A9 and C10 were added at closure and C5 was corrected.
