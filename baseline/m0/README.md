# M0 baseline record (10 December 2026)

Milestone M0 of the master plan: "Secure and baseline". Nothing is fixed here. This folder records the starting
point so that every later number can be compared with it.

Note of 25 December 2026: the engine described here was removed from `main`. The commands below, `reference_energy.py`
included, run on the tag `m0-december-baseline`, as section 5 says.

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
| Record commits | `dc9a07ffeb268955d3242c13077e107c1611bed5` (adds this folder, the prototype, the replay note, `.gitignore` lines) and `2a05dd71fb8925e7e3b77e4f6d125cc793fcf2ec` (single-flip reruns, References notes) |
| **Tagged December baseline** | **`2a05dd71fb8925e7e3b77e4f6d125cc793fcf2ec`**, tag `m0-december-baseline` (annotated, pushed 10 Dec 2026 after the exit test passed on a fresh clone of exactly this commit) |
| February state | `358c96a3790fdf58f7a9fcd49e5281c4872402cd`, tag `m0-february-main` |
| Later commits | The closure commit after 2a05dd7 changes only `baseline/m0/` (section 9); it is not tagged. |

Neither tag is exactly the code that produced the Zenodo v1 data (record 18537779); that data predates both.

## 2. Branch against the file list, file by file

The comparison is made in two steps.

**Step 1: Desktop file list (422 rows outside `venv/`) to commit 52d3c48 (368 paths).** 368 rows are in 52d3c48 and 54
are left out on purpose (section 3). All 368 were checked on a fresh clone:

- 196 files are byte-identical to the Desktop file.
- 171 files differ only in line endings: the Desktop checkout has Windows line endings (CRLF, Git for Windows
  default `core.autocrlf=true`); the repository stores LF. Converting the Desktop bytes to LF gives the committed
  blob. On the owner's computer every one of the 368 files was compared with its committed blob: for 349 files the
  blob equals the Desktop bytes after CRLF to LF conversion (this counts files that were already LF as well); the
  other 19 are stored in git with CRLF (as on `main`), and for them the blob equals the Desktop bytes unchanged.
  349 + 19 = 368. The "349" of the first version of this record was that count, not a count of converted files.
- 1 file, `learning-studio/app/studio.css`, had mixed line endings on the Desktop (some CRLF, some LF); git stored
  it with LF throughout. Content otherwise identical (checked on the owner's computer).
- 0 files in 52d3c48 are absent from the list; 0 files of the list are missing without a reason.

**Step 2: 52d3c48 to the tagged 2a05dd7 (403 paths).** 35 paths added and `.gitignore` changed (two ignore lines),
nothing else: 11 under `baseline/m0/`, 23 under `prototypes/2026-12-09-sandbox/`, and
`learning-studio/data/REPLAYS-NOTE.md`. Print them with `git diff --name-status 52d3c48 2a05dd7`.
(dc9a07f has 401 paths; 2a05dd7 adds the two `singleflip_*.log` files and edits this README.)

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
1,683 and 643 expected, both 97.1 % (rim deficit). These expected numbers use the 4,406 tiles as the number of
vertices of a bulk patch; with the patch's own 4,582 vertices the comparison is 2,258 / (0.528 x 4,582) = 93.3 %.
Note on `singleflip_worm_walk2.log` line 3, "tile-sharing hexagons per hexagon: [(0, 2258)]": it counts only pairs of
hexagons that already share an outline edge. Hexagons do share tiles: 2,445 tiles belong to two hexagons
(`prototypes/2026-12-09-sandbox/overlap_count.py`). The cost 2 of one flip in the four-level model is stated by
Tang-Jaric, Strandburg-Dressel and Ingersent; the 53 flips of cost 1 come from the open outline (rim), not from the model.

## 5. Validation and environment

| Check | Result | Log |
| --- | --- | --- |
| `python -B scripts/validation/run_all.py` | **8 of 8 passed**, 2 min 54 s | `run_all.log` |
| `node learning-studio/tools/check-models.cjs` (run from `learning-studio/`) | **passed** (exit 0): geometry, footprints, 4 replays x 24 iterations with matching decisions, 20 lesson presets | `check-models.log` |
| `python -B baseline/m0/reference_energy.py` | **PASS**, 705.187278569786 exactly | `reference_energy.log` |

Which commit each log comes from: `run_all.log`, `check-models.log` and `reference_energy.log` were produced on a fresh
clone of 52d3c48 (the reference script added in dc9a07f, same code) before the record was committed. The same three
checks were then run as the exit test on fresh clones of dc9a07f and of 2a05dd7 in new environments: 8 of 8, check
passed, energy exact both times (results reported in the thread; logs not kept separately, identical summaries).
`singleflip_worm_walk2.log` and `singleflip_verify2_60.log`: fresh clone of dc9a07f. `reference_energy_hashcheck_pass.log`
and `reference_energy_hashcheck_fail.log`: closure commit (section 9), on the code of 2a05dd7 plus the input-hash gate.

Environments:

- Clean Linux container (this record): Python 3.13.18, Node v22.23.5, packages from `requirements.txt`
  (unpinned) as resolved on 10 Dec 2026: `pip-freeze-linux.txt` (numpy 2.5.5, scipy 1.18.1, pynrose 1.0.0, ...).
  `pip-freeze-linux.txt` is the pin; `requirements.txt` is not pinned.
- Owner's Windows computer (`env-windows.txt`): Windows 11 build 26300, Python 3.14.7, Node v24.19.0,
  git 2.56.1, venv with numpy 2.5.5, scipy 1.18.1, pandas 3.1.1, matplotlib 3.11.2, pynrose 1.0.0.
  The venv's `pyvenv.cfg` names an older path (`C:\Users\USER\OneDrive\Desktop\...`); it still runs.

Canonical setup and order (Linux or macOS, Python 3.13, Node 22 or later; all commands from the repository root
unless stated):

```bash
git clone https://github.com/haidaara/Prjct-Q-Crstl.git && cd Prjct-Q-Crstl
git checkout m0-december-baseline
python3.13 -m venv .venv && . .venv/bin/activate
pip install -r baseline/m0/pip-freeze-linux.txt
python -B scripts/validation/run_all.py              # 8 of 8, about 3 min
python -B baseline/m0/reference_energy.py            # input hash + energy, exit 0
(cd learning-studio && node tools/check-models.cjs)  # exit 0
```

Hashes of fixtures and configs at 2a05dd7. "Raw" = SHA-256 of the bytes in a checkout without line-ending conversion
(= the stored blob content); "LF" = SHA-256 after CRLF to LF; "blob" = git object id. Two configs are stored with
CRLF on every line, so their raw and LF hashes differ; all other files below are stored with LF (raw = LF).

| File | Stored | SHA-256 raw | SHA-256 LF | git blob |
| --- | --- | --- | --- | --- |
| `data/sample_example/processed/penrose_tiling_energy_initialized.json` | LF | `149327ef97f5cb1d05114293869c34a7adda325073fe0ac2012893737e460256` | same | `b20c9f9a5c3557d4cb58eef169f81f1d0286f9d3` |
| `data/sample_example/obstacles/pores_density_0.1.json` | LF | `4e4d2e780d00f3112d398c0b7cce9091d976c7b7249270c85b7743f59eb83d9d` | same | `68f820849d79535ca2af3591ba5683d012bd76a1` |
| `data/sample_example/obstacles/fixed_defects_density_0.1.json` | LF | `d900535ead23b5945a81ebe437183fb2c7e4e42894a670a2e6cb5e0a6079870e` | same | `18f7d74f557c5450108fad0f1ce43e8f5dd6eb08` |
| `configs/obstacle_healing.toml` | LF | `4597cb5ae8e550ce3eac4dde962b4b544057b008712374e5773196f5f24b92ff` | same | `3a6bdf8edf678c842c34c18f7b1ff1e1924b6e3d` |
| `configs/phase2_experiments.toml` | CRLF | `52e4ed44e8232e0b44be8dfd7e6879bb8d4ee8d6f3bdb8026b1a440fc8e4e127` | `21f7d9589c04efaa9ad4d8cc055ba150996bc3752490461962b324de90ff5639` | `8588272b1434f3e242e534a74af0331208e816f6` |
| `configs/phason_calibration.json` | LF | `ecc08a2099eabc891ce5289177af91a5993ea98f08081a1f1bab26895ae4bb6d` | same | `38797916a5969ec88d93bad69f66faf9f5694e2b` |
| `configs/publication_plots.toml` | CRLF | `3a031c5728a39120df748b0f9f517a0bf33639f9a65c89f63859dfcee0ead66c` | `e0f373ecafc02ccf8a9a6e530499ba77350b42c1de95c3c83e5540dca88cab22` | `10cfab0b4b6bb683a5c2b885ba6addacc760c314` |
| `requirements.txt` | LF | `c076d256350323f4c9e579f21af6e674c5d9a8ffab9de1046dff0d38608d3018` | same | `6e33e338620b386742f9d5a5ee61ad1d638b5567` |

The Desktop (CRLF) hash of the reference tiling is `8CFFC9536030D8514D67DC837C808ACB4C6C14752BB53FFF2075D0E33CDBF180`
(section 4); the Desktop hashes of every file are in `manifest-original-without-venv.csv`.

Seeds of the checks: `validate_energy.py` seed 123, T = 0.8, 12 steps; the Monte Carlo transaction tests use
their own fixed seeds (see the script). Not seeded: `src/simulation/mc_engine.py` line 30 creates the
energy-verification stream as `random.Random()` with no seed, so with seed 123 the trajectory repeats but the steps
chosen for verification differ from run to run. Recorded, not repaired (open item A9, plan M4).

## 6. Known discrepancies (recorded, not repaired)

1. `configs/obstacle_healing.toml` on `main` (358c96a) is labelled 3,150 steps; its four stages
   (900 + 950 + 1,100 + 1,200) sum to 4,150. The Desktop copy says 4,150.
2. The same file on `main` has `seed = 123` under `[notes]`. The program reads `[run].seed`
   (`src/obstacle_healing/experiment.py`, line 112), so runs made from the `main` file were not seeded.
   The Desktop copy has the seed under `[run]`. Both files checked on 10 Dec 2026.
3. Zenodo run 001 (record 18537779): ChatGPT opened `data.zip` of the record (plan review and again in its M0
   review) and reports `damage_steps = 0`, `total_mc_steps = 3400` in seven stages (4 x 400 + 500 + 600 + 700),
   defects 67, 67, 57 (a drop of 14.9 % in the old measure), and SHA-256
   `21dfdaf1937aa4b0f1b09c740543e01df2987bc6a5e6fa065de7dc7d0c497522` for the file it read (path inside the archive
   not given). That makes it a relaxation run, not a repair. Status: confirmed by an outside reading with a
   checkable hash; our own check is still owed. zenodo.org is not reachable from the cloud workspaces. Item E2
   closes when that hash is recomputed once on a machine that reaches Zenodo (the owner's computer, with his OK for
   the download) and the path inside the archive is added.

Trap kept in mind: `ObstacleHealingExperiment.run` clears the snapshots and metrics of an existing run folder
by default (`run.overwrite`, default true, `experiment.py` lines 202 to 204). No experiment was rerun in M0.
A rerun must write into a run folder that did not exist before: setting `run.overwrite = false` only skips the
clean-up at the start, and `src/obstacle_healing/snapshotter.py` (lines 50 and 64) still opens the snapshot files and
`snapshot_index.json` for writing under fixed names.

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

## 9. Closure fixes (after the ChatGPT review of M0, 10 December 2026)

One commit after the tag, touching only `baseline/m0/`, as weighed by the Master plan thread
(`chatgpt-review/6_m0_review.md`): tagged commit named with full ids (section 1); comparison given in two steps
(section 2); the "349" explained; the reference command now also checks its input (LF-normalised SHA-256; a
non-default `--tiling` needs `--expected-sha256`), shown by `reference_energy_hashcheck_pass.log` (exit 0) and
`reference_energy_hashcheck_fail.log` (the reference with one newline appended: exit 2); canonical setup, full
hashes with labels (section 5); unseeded verification stream recorded (A9); audit list corrected (C5 checked on the
committed validator, C10 added; 39 rows, the first version had 37); vertex-based percentage added (section 4);
Zenodo reading and hash recorded (section 6); rerun trap sharpened (section 6). No project code changed, no
experiment rerun.

## 10. Every check that differs from its first form (25 December 2026)

Asked for by the audit of past checks of 25 December 2026. **Looser** means that a result could pass now that would have failed before.

| Check | First form | Present form | Looser? | Why |
| --- | --- | --- | --- | --- |
| Reference energy (`reference_energy.py`) | energy 705.187278569786 reproduced | the same, and the input file must have the recorded SHA-256 | no, stricter | ChatGPT review of M0 (closure commit) |
| `run_all.py`, 8 of 8; `check-models.cjs` | as listed in section 5 | the same | no | |
| Where the checks run | on `main` | on the tag `m0-december-baseline` | no check changed, but none of them guards `main` any more | The February engine was removed from `main` on 25 December (0594098) |
