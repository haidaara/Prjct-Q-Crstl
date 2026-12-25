# Qcrystal Field Studio

Open `../index.html` directly in Edge, or double-click `../Start Studio.cmd` to start a loopback server with Python 3.10 or later. From the studio directory the terminal equivalent is `python tools/serve.py`. The default port is 8765. When that port is occupied the launcher prints and opens the port assigned to this run.

## Layout

- `app/` contains the standalone article styling, 2D camera, convex-polygon picking and atlas controls.
- `data/` contains the clean reference JSON and its classic-script representation for offline viewing. Both originate from the same archived file. The inspector reads stored values, calculates its neighbor mean by ID and labels the energy layer.
- `library/` contains the portable field guide, visual media, audit, design criteria, Mermaid map and supporting evidence. Files in its evidence folder are reading copies for the lessons. Simulation code should be run in its original project environment.
- `tools/` contains the local launcher and the reference-data generator.

To refresh the clean reference, run `python tools/make_reference.py` from the studio directory in the Quasicrystal checkout. The introductory figures and recorded lesson results refer to the original audited snapshot. Review them if the input changes.

The site is static and can be served from the studio directory at the root of a host or below a path. Runtime interactions use relative links and local assets. The atlas uses no CDN, web API, or build-time dependency. External references and FigJam links open their original services.

## Interaction sources

Cosmic Juniors' JourneyToMars.toLogical and RoverViewer.zoomWithWheel, startDrag and onKeyDown informed pointer conversion, wheel normalization, pointer capture and keyboard commands. Its MissionLandingGlobe and MissionExplorerWindow informed the inline viewer and expanded dialog. Pan, anchor-preserving zoom, deterministic point-in-rhombus picking, the shared-coordinate minimap and the scientific inspector are specific to the atlas. The simulation and camera operate in separate coordinate frames.


## Shared learning models

Place `<q-tile-atlas>` or `<q-flip-cube>` on a studio page that loads the same scripts as the homepage. Each component owns its controls, camera and selection inside a shadow root. The atlas shares the immutable geometry index and vector paths across instances. Its optional attributes are `tile`, `layer`, `fit` and `details`. An atlas instance exposes `focusTile(id)`. The cube accepts `endpoint="after"` and exposes `setEndpoint("before" | "after")`.

Edit `app/atlas-template.js`, `app/studio.js`, `app/geometry.js` and the atlas rules in `app/studio.css` to change the atlas throughout the course. Edit `app/cube.js`, `app/cube.css` and `app/lift-geometry.js` to change the lifted flip. Register a lesson ID, its instruction and starting attributes in `app/lesson-models.js`. Lessons about pilot outcomes, temperature sweeps and growth retain their own evidence and plots. The clean atlas cannot supply those trajectories.

The footprint layer uses two registered ID lists extracted by `make_reference.py` from the archived pore and fixed-defect variants. Its inspector continues to report the clean reference. The single fixture in `data/flip-fixture.js` supplies both the original staged 2D replay and the 3D cube. Its endpoints come from the archived guide replay of IDs 2971, 2972 and 3355 and its parallel projection and origin come from `library/evidence/verified/configs/phason_calibration.json`. The cube reconstructs its faces from recorded integer tags and validates each vertex against the saved polygon. In the replay, the stage controls select the displayed cube endpoint.

Run `node tools/check-models.cjs` for geometry, archived footprint counts, shared-edge picks, endpoint perimeter and course preset checks.

## Monte Carlo replay

`<q-mc-replay>` is shared by the homepage and the acceptance, sampling, annealing and regions lessons. It uses the same cube renderer as the isolated three-tile flip lesson. Its default trace is a fixed-temperature teaching run from the clean reference patch. It records each candidate pool size, selected tile IDs, trial polygons, acceptance calculation, outcome, and tracked energy. Playback advances through discrete iteration stages.

The trace is a recording of the project's first engine, which was removed from `main` on 25 December 2026. To regenerate it, check the engine out with `git worktree add ../qcrstl-old m0-december-baseline`, go to that folder, activate a Python environment made from its requirements, and run `python -B learning-studio/tools/record_mc.py` there. `audit_simulation.py` and the scripts in `library/healing-study-2400/` need the same checkout. Defaults are 24 iterations, seed 123, and temperature 0.8 in model units. The tracer uses the project's phase 2 configuration and records source and input hashes. Its event instrumentation is in the recorder process. Run `node learning-studio/tools/check-models.cjs` to verify the trace, decisions, and projected perimeters.

Use the cooling flag to take the temperatures from configs/obstacle_healing.toml and divide the step budget across stages. The layout flags pores and pins start from the corresponding archived geometry and call the project’s region functions and move-mask routine. The short teaching traces start directly from their archived layouts.
