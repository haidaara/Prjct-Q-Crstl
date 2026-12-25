# Penrose tilings: matching rules, flips and healing

Monte Carlo study of Penrose P3 tilings with a matching-rule energy (the four-level model of Tang and Jaric, 1990):
equilibrium, annealing, and healing next to pores and pinned regions. The tiling is held as integer lattice faces, so
no geometry is rounded.

## Setup

Python 3.11 or later. The compiled samplers need a C compiler on first use; on Windows `requirements.txt` installs one.

```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
.\venv\Scripts\python.exe -m pytest -q
```

On Linux and macOS use `venv/bin/python` instead of `.\venv\Scripts\python.exe`.

## What is where

| Folder | Content |
| --- | --- |
| `src/lattice` | tilings, periodic cells, flips, pores and pins, checks, file formats (M1, M7) |
| `src/measures` | order measures: perpendicular space, spectrum, vertex stars, ribbons (M2, M7) |
| `src/energy` | matching-rule energy (M3) |
| `src/sampler` | Metropolis, rejection-free and compiled samplers, error bars, exact small cells (M4, M5) |
| `src/annealing` | cooling schedules, runs, healing times (M6) |
| `src/lab` | engine of the live lab |
| `scripts/m1` to `scripts/m7` | exit test and production runs of each milestone |
| `docs/m1` to `docs/m7` | design, research note, lesson, exit-test record and logs of each milestone |
| `gates` | acceptance gates: checks of the code and of every published number |
| `lab-studio` | live lab in the browser: `python lab-studio/tools/serve_lab.py` (see its README) |
| `learning-studio` | static lessons; its Monte Carlo replays are recordings of the first engine |
| `data/sample_example` | the 4,406-tile reference tiling, its pore and pin layouts, and one example run of the first engine |
| `baseline/m0`, `prototypes` | dated records of December 2026 |

## The first engine (February 2026)

The first simulation engine (Widom-inspired energy, obstacle healing, layer growth, plots) and its scripts were removed
from `main` on 25 December 2026. No current result depends on
them; two comparisons with the old engine (in M1 and M3) are kept as logs. They remain in the history:

- tag `m0-december-baseline`: the engine in its last state, with its scripts, configurations and instructions;
- tag `m0-february-main`: the state of `main` in February 2026;
- commit `181eaa0`: the last commit that holds the old and the current engine together.

To run it: `git worktree add ../qcrstl-old m0-december-baseline`, then follow the README there.

## Published datasets

Example outputs of the first engine are on Zenodo: https://zenodo.org/records/18537779. They were not made with the
current code.
