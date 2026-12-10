"""Export a teaching run using the project engine and an archived layout."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import random
import subprocess
import sys
import tomllib


REFERENCE = Path("data/sample_example/processed/penrose_tiling_energy_initialized.json")
OBSTACLES = Path("configs/obstacle_healing.toml")
LAYOUTS = {
    "clean": REFERENCE,
    "pores": Path("data/sample_example/obstacles/pores_density_0.1.json"),
    "pins": Path("data/sample_example/obstacles/fixed_defects_density_0.1.json"),
}


def obstacle_regions(data, layout, settings):
    from src.obstacle_healing.regions import select_active_tiles, select_measurement_tiles
    from src.obstacle_healing.experiment import _apply_flippable_mask

    mode = {"pores": "pores", "pins": "fixed_defects"}[layout]
    if data["obstacle_metadata"]["type"] != mode:
        raise ValueError(f"Unexpected input layout for {layout}")
    measurement = select_measurement_tiles(
        data, mode=mode, inner=settings["annulus_inner"], outer=settings["annulus_outer"],
        relative_to_radius=settings["relative_to_obstacle_radius"], fixed_k=settings["fixed_k"],
    )
    active = select_active_tiles(
        data, mode=mode, measurement_ids=measurement, active_buffer=settings["active_buffer"],
        fixed_active_k=settings["fixed_active_k"],
    )
    if not active or not measurement:
        raise ValueError(f"Empty move or measurement region for {layout}")
    _apply_flippable_mask(data, active)
    return {"active": active, "measurement": measurement}


def record(project, steps, seed, temperature, layout, cooling):
    sys.path.insert(0, str(project))
    os.chdir(project)
    from src.simulation.mc_engine import MonteCarloEngine
    from src.utils.script_utils import load_tiling, setup_simulation_components
    from src.utils.energy_utils import compute_total_energy_fresh

    source = LAYOUTS[layout]
    config = "configs/phase2_experiments.toml"
    obstacle_config = tomllib.loads(OBSTACLES.read_text(encoding="utf-8")) if cooling or layout != "clean" else {}
    temperatures = [stage["T"] for stage in obstacle_config["anneal"]["schedule"]] if cooling else [temperature]
    if not temperatures or steps < len(temperatures) or any(t <= 0 or not math.isfinite(t) for t in temperatures):
        raise ValueError("Use finite, positive temperatures and at least one step per stage.")
    count, remainder = divmod(steps, len(temperatures))
    schedule = [{"temperature": t, "steps": count + int(i < remainder)} for i, t in enumerate(temperatures)]
    random.seed(seed)
    data = load_tiling(str(source))
    regions = {}
    if layout != "clean":
        reference = load_tiling(str(REFERENCE))
        if any((a["id"], a["vertices"], a["lattice_coords"]) != (b["id"], b["vertices"], b["lattice_coords"])
               for a, b in zip(data["tiles"], reference["tiles"], strict=True)):
            raise ValueError("Obstacle layout differs from reference geometry")
        regions = obstacle_regions(data, layout, obstacle_config["regions"])
    _, energy, flips = setup_simulation_components(config)
    engine = MonteCarloEngine(temperatures[0], energy, flips, {
        "verbosity": 1, "trace_every": steps + 1, "verify_energy": False,
    })
    engine.initialize_energy(data)
    initial_energy = engine.current_energy
    find, apply, metropolis = flips.find_flippable_hexagons, flips.apply_flip, engine._metropolis_accept
    event = None

    def snapshot(ids):
        return [{"id": int(tid), "vertices": [list(map(float, point)) for point in data["tiles"][tid]["vertices"]]}
                for tid in ids]

    def find_candidates(tiling):
        candidates = find(tiling)
        event["candidates"] = len(candidates)
        return candidates

    def capture_trial(ids, tiling):
        event["ids"] = list(map(int, ids))
        event["before"] = snapshot(ids)
        success = apply(ids, tiling)
        if success:
            event["trial"] = snapshot(ids)
        return success

    def capture_decision(delta):
        # Peek at the next variate with an independent copy. The engine consumes it.
        draw = None
        if delta > 0:
            probe = random.Random()
            probe.setstate(random.getstate())
            draw = probe.random()
        event.update(delta=float(delta), draw=draw,
                     probability=1 if delta <= 0 else math.exp(-delta / engine.temperature))
        return metropolis(delta)

    flips.find_flippable_hexagons = find_candidates
    flips.apply_flip = capture_trial
    engine._metropolis_accept = capture_decision
    events = []
    for stage_index, stage in enumerate(schedule, start=1):
        engine.temperature = stage["temperature"]
        for _ in range(stage["steps"]):
            step = len(events) + 1
            event = {"iteration": step, "ids": [], "stage": stage_index, "temperature": engine.temperature}
            accepted, _ = engine.run_step(data)
            event["outcome"] = ("accepted" if accepted else "rejected") if "delta" in event else (
                "no-candidate" if not event["ids"] else "pre-decision-rejection"
            )
            if event["outcome"] == "pre-decision-rejection":
                event["guard"] = "pore-disk" if layout == "pores" and "trial" in event else "geometry"
            if event["ids"]:
                expected = event["trial"] if accepted else event["before"]
                if snapshot(event["ids"]) != expected:
                    raise RuntimeError(f"Final cluster differs from expected endpoint at step {step}")
            event["trackedEnergy"] = float(engine.current_energy)
            events.append(event)
    _, fresh, _ = setup_simulation_components(config)
    return {
        "seed": seed, "temperature": temperatures[0], "schedule": schedule, "layout": layout,
        "regions": regions, "obstacleMetadata": data.get("obstacle_metadata", {}),
        "sourceInput": source.as_posix(), "inputSha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "initialEnergy": float(initial_energy),
        "referenceSha256": hashlib.sha256(REFERENCE.read_bytes()).hexdigest(),
        "initialConfig": config, "python": sys.version.split()[0],
        "sourceCommit": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "sourceSha256": {name: hashlib.sha256(Path(name).read_bytes()).hexdigest()
                         for name in (config, "configs/phason_calibration.json", "src/simulation/mc_engine.py",
                                      "src/simulation/flip_engine.py", "src/energy/widom_inspired_energy.py",
                                      *([OBSTACLES.as_posix()] if obstacle_config else []),
                                      *(["src/obstacle_healing/regions.py", "src/obstacle_healing/experiment.py"]
                                        if layout != "clean" else []))},
        "freshFinalEnergy": float(compute_total_energy_fresh(fresh, data)), "events": events,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--steps", type=int, default=24)
    parser.add_argument("--seed", type=int, default=123)
    parser.add_argument("--temperature", type=float, default=0.8)
    parser.add_argument("--layout", choices=LAYOUTS, default="clean")
    parser.add_argument("--cooling", action="store_true", help="Use the configured temperatures with an even step budget.")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.steps < 1 or not math.isfinite(args.temperature) or args.temperature <= 0:
        parser.error("Use at least one step and a finite, positive temperature.")
    key = args.layout if args.layout != "clean" else "cooling" if args.cooling else "replay"
    output = (args.output or Path(__file__).resolve().parents[1] / f"data/mc-{key}.js").resolve()
    data = record(args.project.resolve(), args.steps, args.seed, args.temperature, args.layout, args.cooling)
    output.write_text(f"const QC_MC_{key.upper()} = " + json.dumps(data, separators=(",", ":"), allow_nan=False) + ";\n",
                      encoding="utf-8")
    print("Outcomes:", {key: sum(e["outcome"] == key for e in data["events"])
                        for key in sorted({e["outcome"] for e in data["events"]})})


if __name__ == "__main__":
    main()
