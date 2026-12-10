# M0 baseline record (10 December 2026)

Milestone M0 of the master plan: "Secure and baseline". Nothing is fixed here. This folder records the starting
point so that every later number can be compared with it.

## 1. What the baseline is

| Item | Value |
| --- | --- |
| Source of the work | Desktop folder `OneDrive - American University of Beirut\Desktop\aberation master\Prjct-Q-Crstl` on the owner's Windows computer |
| What that folder is | A plain `git clone` of this repository at `main` 358c96a (cloned 23 Nov 2026), no local commits, no other branches, no stash. All November work was uncommitted changes in its working tree. |
| Safety copy | `C:\Users\USER\Prjct-Q-Crstl-M0-backup\2026-12-10\Prjct-Q-Crstl` (outside OneDrive), made with robocopy on 10 Dec 2026 |
| File list of the original | 11,211 files, 1,644,823,646 bytes. SHA-256 of every file, size and modification time in `manifest-original.csv` (next to the copy). SHA-256 of that CSV: `E30CE8B9C36DE5055DE5E5C88CAD329997A24CEBFF698BFEB43B0277C009F6D4`. The copy's list is byte-identical. |
| Check of the copy | 0 missing, 0 extra, 0 size or hash differences; the original re-listed after copying: 0 changed. 0 OneDrive cloud-only files. |
| In this repository | `manifest-original-without-venv.csv`: the 422 rows of that list outside `venv/` (verified against the device extract, SHA-256 of the two extracts `163C4BE2…1CEF` and `7F987E4D…1552`). `venv/` = 10,789 files, 354,525,048 bytes, sorted-rows SHA-256 `52C4824C7978669E6188B464F484C2637B0695F44D6FA830D7E11F8877F5F958`. |
| Desktop commit | `52d3c48edd036182421f5d76f1da130a5db99ce4` on branch `claude/project-thread-474lji`: the Desktop files laid over 358c96a in a fresh clone, every path added explicitly with `git add -f` |
| Baseline commit | the commit that adds this folder (tagged `m0-december-baseline` after the exit test) |
| February state | `358c96a` (tagged `m0-february-main`) |

Neither tag is exactly the code that produced the Zenodo v1 data (record 18537779); that data predates both.

## 2. Branch against the file list, file by file

Of the 422 non-venv rows, 368 are on the branch and 54 are left out on purpose (section 3). All 368 were checked
on a fresh clone of the branch:

- 196 files are byte-identical to the Desktop file.
- 171 files differ only in line endings: the Desktop checkout has Windows line endings (CRLF, Git for Windows
  default `core.autocrlf=true`); the repository stores LF. Converting the Desktop bytes to LF gives the committed
  blob (checked on the owner's computer for all 349 converted files).
- 1 file, `learning-studio/app/studio.css`, had mixed line endings on the Desktop (some CRLF, some LF); git stored
  it with LF throughout. Content otherwise identical (checked on the owner's computer).
- 0 files on the branch are absent from the list; 0 files of the list are missing without a reason.

What really changed against 358c96a (whitespace-sensitive `git diff 358c96a 52d3c48 --stat`, code only):
11 modified (`README.md`, `configs/obstacle_healing.toml`, `scripts/experiments/01_prepare_processed_tiling.py`,
`scripts/validation/{run_all,validate_energy,validate_obstacles,validate_phason_strain,validate_tiling}.py`,
`src/obstacle_healing/experiment.py`, `src/simulation/{flip_engine,mc_engine}.py`) and 4 new
(`requirements.txt`, `scripts/validation/validate_flip_lattice.py`, `scripts/validation/validate_mc_transactions.py`,
`src/tilings/penrose_lift.py`), plus the whole `learning-studio/` (147 files). All 134 files under `data/` are
unchanged in content.

`FlipEngine.restore_state` (`src/simulation/flip_engine.py`, lines 206 to 221) was read on the committed file:
the `else: tile.pop(key, None)` sits under `if key in topology:`, which is correct. The fault reported in an earlier
review came from a diff that ignored whitespace.

## 3. Left out of the repository, with reasons

| Path | Files | Bytes | Reason |
| --- | ---: | ---: | --- |
| `papers/` | 18 | 23,689,476 | Copyrighted PDFs. Now in `.gitignore`. |
| `for-chatgpt/` | 3 | 139,120 | Text bundles made for the ChatGPT review; copies of code already in the repository. Now in `.gitignore`. |
| `learning-studio/library/evidence/cosmic-juniors/` | 5 | 130,732 | HTML reading copies of another project's source ("Cosmic Juniors", used for camera/interaction ideas). Held back until the owner decides. |
| `venv/` | 10,789 | 354,525,048 | Python environment; already ignored. Environment recorded in section 5. |
| `.git/` | 28 | 604,828,583 | The Desktop clone's own git data (one pack of 358c96a). Not content. |

Sizes and SHA-256 of every left-out file except `venv/` are in `manifest-original-without-venv.csv`.
Public-repository check (all 368 committed files, text and the unzipped `.json.gz`): no credentials, keys,
personal e-mail addresses or phone numbers. Hits were variable names (`density_token`), `os.environ` reads,
and five random "AKIA" strings inside base64 image data of `field-guide.html`.
Largest new files: `learning-studio/library/field-guide.html` 4.9 MB, `learning-studio/data/reference.js` 3.1 MB;
`learning-studio/data/reference.json` (6.1 MB) has the same content as the processed sample tiling already in git.

## 4. Reference numbers

Command, from the repository root: `python -B baseline/m0/reference_energy.py` (log: `reference_energy.log`).
It clears the stored energy fields (`wipe_all_energy_fields`, asserted) before computing.

| Quantity | Value |
| --- | --- |
| Input | `data/sample_example/processed/penrose_tiling_energy_initialized.json`, 4,406 tiles (2,718 thick, 1,688 thin) |
| Input SHA-256, as stored in git (LF) | `149327ef97f5cb1d05114293869c34a7adda325073fe0ac2012893737e460256` |
| Input SHA-256, Desktop file (CRLF) | `8CFFC9536030D8514D67DC837C808ACB4C6C14752BB53FFF2075D0E33CDBF180` |
| Fresh total energy | **705.187278569786** (difference from the reference: 0) |
| Sum of the stored `local_energy` values | 705.1872785674103 (differs by 2.4e-9; unexplained, recorded and not chased) |
| Breakdown | surface 350.000000, class penalty 116.000000, phason (weighted) 143.259779, neighbour and angle (weighted) 95.927500 |

Single-flip statistics of 9 December (sandbox prototype, `prototypes/2026-12-09-sandbox/`, same input):
2,258 vertices can flip with a fixed outline (the old engine offers 2,142 three-tile clusters).
Cost with arrows carried by the tiles: 8 mismatches for 2,142 flips, 7 for 51, 6 for 43, 5 for 22.
Cost with arrows read from the vertex index (four-level model): 2 for 2,205 flips, 1 for 53 (rim).
Old energy: 45 of 60 random flips from the perfect tiling lower it.

These three statistics were rerun on a fresh clone of the baseline commit (10 Dec, after the exit test), with the
`/tmp/qc` links of `prototypes/2026-12-09-sandbox/HOW-TO-RUN.md`: `proto.py` gives {5: 22, 6: 43, 7: 51, 8: 2142}
on 2,258 flippable vertices (4,582 vertices, 4,406 tiles); `worm_walk2.py` reproduces its 9 December log line for line
(E after one flip: 2 for 479 + 621 + 1,105 = 2,205, 1 for 24 + 29 = 53); `verify2.py 60` (seed 7) gives 45 negative,
0 zero, 15 positive energy changes of the old model, 0 failed flips. Logs: `singleflip_worm_walk2.log`,
`singleflip_verify2_60.log`.

Notes from the References cross-check (brain map file 10): 0.528 flippable vertices per vertex holds for an infinite
tiling (Steurer-Deloudi Fig. 1.7; Henley Table 3); the patch has 1,634 long (D) and 624 short (Q) hexagons against
1,683 and 643 expected, both 97.1 % (rim deficit). The cost 2 of one flip in the four-level model is stated by
Tang-Jaric, Strandburg-Dressel and Ingersent; the 53 flips of cost 1 come from the open outline (rim), not from the model.

## 5. Validation and environment

| Check | Result | Log |
| --- | --- | --- |
| `python -B scripts/validation/run_all.py` | **8 of 8 passed**, 2 min 54 s | `run_all.log` |
| `node learning-studio/tools/check-models.cjs` (run from `learning-studio/`) | **passed** (exit 0): geometry, footprints, 4 replays x 24 iterations with matching decisions, 20 lesson presets | `check-models.log` |
| `python -B baseline/m0/reference_energy.py` | **PASS**, 705.187278569786 exactly | `reference_energy.log` |

Environments:

- Clean Linux container (this record): Python 3.13.18, Node v22.23.5, packages from `requirements.txt`
  (unpinned) as resolved on 10 Dec 2026: `pip-freeze-linux.txt` (numpy 2.5.5, scipy 1.18.1, pynrose 1.0.0, ...).
- Owner's Windows computer (`env-windows.txt`): Windows 11 build 26300, Python 3.14.7, Node v24.19.0,
  git 2.56.1, venv with numpy 2.5.5, scipy 1.18.1, pandas 3.1.1, matplotlib 3.11.2, pynrose 1.0.0.
  The venv's `pyvenv.cfg` names an older path (`C:\Users\USER\OneDrive\Desktop\...`); it still runs.

Config hashes (SHA-256 of the files as stored in git, LF):
`configs/obstacle_healing.toml` 4597cb5a…92ff, `configs/phase2_experiments.toml` 52e4ed44…e127,
`configs/phason_calibration.json` ecc08a20…bb6d, `configs/publication_plots.toml` 3a031c57…c66c.
Seeds of the checks: `validate_energy.py` seed 123, T = 0.8, 12 steps; the Monte Carlo transaction tests use
their own fixed seeds (see the script).

## 6. Known discrepancies (recorded, not repaired)

1. `configs/obstacle_healing.toml` on `main` (358c96a) is labelled 3,150 steps; its four stages
   (900 + 950 + 1,100 + 1,200) sum to 4,150. The Desktop copy says 4,150.
2. The same file on `main` has `seed = 123` under `[notes]`. The program reads `[run].seed`
   (`src/obstacle_healing/experiment.py`, line 112), so runs made from the `main` file were not seeded.
   The Desktop copy has the seed under `[run]`. Both files checked on 10 Dec 2026.
3. Zenodo run 001 (record 18537779): no damage steps, 3,400 steps in all, reported defects 67, 67, 57, as the
   ChatGPT review read in the archive. That makes it a relaxation run, not a repair. **Not checked against the
   archive in M0**: zenodo.org is not reachable from the environment used for this record. Still open.

Trap kept in mind: `ObstacleHealingExperiment.run` clears the snapshots and metrics of an existing run folder
by default (`run.overwrite`, default true, `experiment.py` lines 202 to 204). No experiment was rerun in M0.
Any rerun must use a new `run_name`.

## 7. Open items from the studio's own audits

See `audit-open-items.md` (read in full on 10 Dec 2026: `simulation-audit.html`, `healing-study-2400/index.html`,
`lesson-audit.html` and the three reports under `library/evidence/reports/`).

## 8. Other notes

- The prototype of 9 December is in `prototypes/2026-12-09-sandbox/` with `HOW-TO-RUN.md`.
- The studio's four Monte Carlo replays are labelled as recordings of the old model in
  `learning-studio/data/REPLAYS-NOTE.md`.
- `.gitignore`: `papers/` and `for-chatgpt/` added. Several older lines are broken by stray spaces and match
  nothing (`*. egg-info/`, `. idea/`, `. git/index. lock`, `output*. md`, `discussion*. md`, `tree*. md`);
  left as they are (M0 changes no behaviour).
