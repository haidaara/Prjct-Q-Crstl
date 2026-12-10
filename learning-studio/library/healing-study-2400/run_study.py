"""Compare annealing and a constant-temperature run on one pinned Penrose layout."""

import argparse
from collections import Counter, defaultdict
from copy import deepcopy
from functools import lru_cache
import gzip
import hashlib
import json
from pathlib import Path
from random import Random
import sys
from time import perf_counter

import numpy as np

# Run from the Prjct-Q-Crstl checkout with that checkout's Python environment.
CHECKOUT = Path.cwd()
sys.path.insert(0, str(CHECKOUT))
from src.obstacle_healing.damage import count_defects_fast
from src.obstacle_healing.experiment import _apply_flippable_mask
from src.obstacle_healing.regions import select_active_tiles, select_measurement_tiles
from src.simulation import flip_engine as flip_module
from src.simulation.mc_engine import MonteCarloEngine
from src.tilings.penrose_lift import lattice_corners, vertex_key
from src.utils.energy_utils import compute_total_energy_fresh
from src.utils.script_utils import load_tiling, setup_simulation_components


INPUT = Path("data/sample_example/obstacles/fixed_defects_density_0.1.json")
CONFIG = Path("configs/phase2_experiments.toml")
PREPARATION_SEED = 123
BRANCH_SEED = 271828
WARM_TEMPERATURE = 5.0
WARM_STEPS = 180
MAX_UPHILL_ATTEMPTS = 240
UPHILL_MIN_DELTA = 1e-5
TARGET_EXCESS = 4.0
STAGE_STEPS = 600
TEMPERATURES = {
    "cooling": [0.6, 0.3, 0.15, 0.1],
    "constant": [WARM_TEMPERATURE] * 4,
}
MEASURE_EVERY = 120


def dump(path, payload):
    partial = path.with_name(path.name + ".tmp")
    if path.suffix == ".gz":
        with gzip.open(partial, "wt", compresslevel=3, encoding="utf-8") as file:
            json.dump(payload, file, separators=(",", ":"), allow_nan=False)
    else:
        partial.write_text(json.dumps(payload, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    partial.replace(path)


def read(path):
    if path.suffix == ".gz":
        with gzip.open(path, "rt", encoding="utf-8") as file:
            return json.load(file)
    return json.loads(path.read_text(encoding="utf-8"))


def face(tile):
    return (tuple(tile["lattice_coords"]), tuple(sorted(strip["family"] for strip in tile["strips"])))


def tile_geometry(tile):
    return (tuple(map(tuple, tile["vertices"])), tuple(tile["center"]), tile["type"], face(tile))


def faces(tiling):
    return {face(tile) for tile in tiling["tiles"] if not tile.get("removed")}


def identify_regions(tiling):
    measured = select_measurement_tiles(tiling, mode="fixed_defects", inner=2, outer=16, fixed_k=2)
    active = select_active_tiles(tiling, mode="fixed_defects", measurement_ids=measured, fixed_active_k=3)
    return measured, active


def fresh_cutoff(tiling, measured):
    energies = sorted(tiling["tiles"][i]["local_energy"] for i in measured)
    percentile = energies[int(0.999 * (len(energies) - 1))]
    return max(1.5 * percentile, 2.5 * sum(energies) / len(energies))


def exact_caches(model):
    # Cache pure functions by their full input. No proposal, score or draw is changed.
    project_key = lru_cache(maxsize=65536)(vertex_key)
    flip_module.vertex_key = lambda xy: project_key(tuple(xy))
    calc = model.phason_calculator
    calc._best_state_for_center = lru_cache(maxsize=65536)(calc._best_state_for_center)


class Observe:
    def __init__(self, engine, active):
        self.engine = engine
        self.active = set(active)
        self.find = engine.flip_engine.find_flippable_hexagons
        self.apply = engine.flip_engine.apply_flip
        self.accept = engine._metropolis_accept
        self.candidates = ()
        self.chosen = ()
        self.last_geometry = None
        self.applied = False
        self.scored = False
        self.preparation = False
        self.previous = None
        self.inverse_example = None
        engine.flip_engine.find_flippable_hexagons = self.find_candidates
        engine.flip_engine.apply_flip = self.apply_and_check
        engine._metropolis_accept = self.decide

    def complete_previous(self, candidates, tiling):
        if self.previous is None:
            return
        previous, old_geometry = self.previous
        previous["next_candidates"] = len(candidates)
        if previous["outcome"] == "accepted":
            inverse_found = previous["candidate"] in candidates
            previous["inverse_listed"] = inverse_found
            if (self.inverse_example is None and inverse_found
                    and previous["candidates"] != len(candidates)):
                _, _, independent_flip = setup_simulation_components(str(CONFIG))
                inverse_state = deepcopy(tiling)
                inverse_succeeded = independent_flip.apply_flip(list(previous["candidate"]), inverse_state)
                inverse_faces = {face(inverse_state["tiles"][i]) for i in previous["candidate"]}
                restored_by_id = all(face(inverse_state["tiles"][i]) == g[3] for i, g in old_geometry.items())
                self.inverse_example = {
                    "step": previous["step"],
                    "phase": previous["phase"],
                    "cluster": previous["candidate"],
                    "forward_candidates": previous["candidates"],
                    "reverse_candidates": len(candidates),
                    "reverse_applied": inverse_succeeded,
                    "original_faces_restored": inverse_faces == {g[3] for g in old_geometry.values()},
                    "faces_restored_by_tile_id": restored_by_id,
                }
        self.previous = None

    def find_candidates(self, tiling):
        candidates = self.find(tiling)
        self.candidates = {tuple(cluster) for cluster in candidates}
        assert len(self.candidates) == len(candidates)
        self.complete_previous(self.candidates, tiling)
        return candidates

    def apply_and_check(self, chosen, tiling):
        self.chosen = tuple(chosen)
        assert all(tile_id in self.active for tile_id in chosen)
        self.last_geometry = {tile_id: tile_geometry(tiling["tiles"][tile_id]) for tile_id in chosen}
        self.applied = self.apply(chosen, tiling)
        return self.applied

    def decide(self, delta):
        self.scored = True
        return delta > UPHILL_MIN_DELTA if self.preparation else self.accept(delta)

    def step(self, tiling, step, phase, events):
        self.chosen = ()
        self.last_geometry = None
        self.applied = self.scored = False
        accepted, delta = self.engine.run_step(tiling)
        if accepted:
            outcome = "accepted"
        elif self.scored:
            outcome = "uphill_preparation_rejected" if self.preparation else "metropolis_rejected"
        elif self.applied:
            outcome = "constraint_rejected"
        else:
            outcome = "geometry_rejected" if self.chosen else "no_candidate"
        if self.chosen and not accepted:
            assert self.last_geometry == {i: tile_geometry(tiling["tiles"][i]) for i in self.chosen}
        record = {
            "step": step,
            "phase": phase,
            "temperature": self.engine.temperature,
            "candidate": self.chosen,
            "outcome": outcome,
            "delta": delta,
            "tracked_energy": self.engine.current_energy,
            "candidates": len(self.candidates),
        }
        self.previous = record, self.last_geometry
        events.append(record)


def geometry_audit(state, reference, calculator):
    tiles = state["tiles"]
    projected_labels = {}
    edges = defaultdict(list)
    reference_tiles = reference["tiles"]
    discrepant_lifts = []
    max_residual = 0.0
    bad_label = split_vertex = moved_fixed = 0
    projection = calculator.M_par
    origin = calculator.origin
    for i, tile in enumerate(tiles):
        original = reference_tiles[i]
        if (tile.get("immobile") or tile.get("removed")) and tile_geometry(tile) != tile_geometry(original):
            moved_fixed += 1
        tag, families = face(tile)
        strips = {s["family"]: s["multiple"] for s in tile["strips"]}
        bad_label += int(strips != {axis: tag[axis] for axis in families})
        corners = lattice_corners(tag, families)
        verts = [vertex_key(xy) for xy in tile["vertices"]]
        points = corners @ projection.T + origin
        distances = np.linalg.norm(np.asarray(tile["vertices"])[:, None, :] - points, axis=2)
        nearest = distances.argmin(axis=1)
        bad_label += int(len(set(nearest)) != 4)
        max_residual = max(max_residual, float(distances.min(axis=1).max()))
        for xy, corner_index in zip(verts, nearest):
            corner = tuple(corners[corner_index])
            split_vertex += int(projected_labels.setdefault(xy, corner) != corner)
        if not tile.get("removed"):
            for left, right in zip(verts, verts[1:] + verts[:1]):
                edges[tuple(sorted((left, right)))].append(i)
            computed = calculator.diagnostics_for_tile(i, state)
            if tuple(computed["indices"]) != tag:
                discrepant_lifts.append({
                    "tile": i, "stored": tag, "scored": computed["indices"],
                    "scorer_residual": computed["reconstruction_error"],
                    "pair": computed["best_pair_key"],
                })

    neighbors = defaultdict(set)
    nonmanifold = 0
    for owners in edges.values():
        nonmanifold += len(owners) > 2
        for owner in owners:
            neighbors[owner].update(owners)
            neighbors[owner].discard(owner)
    graph = state["adjacency_graph"]
    adjacency_errors = sum(
        neighbors[i] != set(tile["neighbors"]) or neighbors[i] != set(graph[str(i)]) or tile["id"] != i
        for i, tile in enumerate(tiles)
    )
    return {
        "bad_labels": bad_label,
        "split_vertices": split_vertex,
        "moved_fixed": moved_fixed,
        "nonmanifold_edges": nonmanifold,
        "adjacency_errors": adjacency_errors,
        "max_projected_corner_residual": max_residual,
        "scorer_lift_disagreement_count": len(discrepant_lifts),
        "scorer_lift_examples": discrepant_lifts[:5],
    }


def measure(reference, reference_faces, start_faces, state, measured, cutoff, fresh_model, engine, step, phase):
    sample = {**state, "tiles": [tile.copy() for tile in state["tiles"]]}
    total = compute_total_energy_fresh(fresh_model, sample)
    live_faces = faces(sample)
    return {
        "step": step,
        "phase": phase,
        "temperature": engine.temperature,
        "fresh_energy": total,
        "tracked_energy": engine.current_energy,
        "energy_drift": abs(total - engine.current_energy),
        "measurement_energy": sum(sample["tiles"][i]["local_energy"] for i in measured) / len(measured),
        "flags": count_defects_fast(sample, measured, defect_threshold=cutoff),
        "missing_reference_faces": len(reference_faces - live_faces),
        "recovered_preparation_faces": len((reference_faces - start_faces) & live_faces),
        "newly_missing_faces": len((reference_faces & start_faces) - live_faces),
        **geometry_audit(sample, reference, fresh_model.phason_calculator),
    }


def print_checkpoint(name, current, elapsed):
    print(json.dumps({
        "run": name, "step": current["step"], "phase": current["phase"],
        "fresh_energy": current["fresh_energy"], "flags": current["flags"],
        "missing_reference_faces": current["missing_reference_faces"],
        "drift": current["energy_drift"], "scorer_mismatches": current["scorer_lift_disagreement_count"],
        "elapsed_seconds": round(elapsed, 1),
    }), flush=True)


def fresh_scorer():
    model = setup_simulation_components(str(CONFIG))[1]
    calc = model.phason_calculator
    calc._best_state_for_center = lru_cache(maxsize=65536)(calc._best_state_for_center)
    return model


def prepare(output, reference, measured, active):
    state = deepcopy(reference)
    _apply_flippable_mask(state, active)
    _, model, flip = setup_simulation_components(str(CONFIG))
    exact_caches(model)
    engine = MonteCarloEngine(WARM_TEMPERATURE, model, flip, rng=Random(PREPARATION_SEED))
    engine.initialize_energy(state)
    observer = Observe(engine, active)
    cutoff = fresh_cutoff(state, measured)
    verifier = fresh_scorer()
    baseline_faces = faces(reference)
    baseline = measure(reference, baseline_faces, baseline_faces, state, measured,
                       cutoff, verifier, engine, 0, "baseline")
    t0 = perf_counter()
    print_checkpoint("preparation", baseline, perf_counter() - t0)
    events, checks = [], [baseline]
    for step in range(1, WARM_STEPS + 1):
        observer.step(state, step, "heating", events)
        if step % 60 == 0:
            current = measure(reference, baseline_faces, baseline_faces, state, measured,
                              cutoff, verifier, engine, step, "heating")
            checks.append(current)
            print_checkpoint("preparation", current, perf_counter() - t0)
    dump(output / "heated-state.json.gz", state)
    heated = checks[-1]
    if heated["fresh_energy"] < baseline["fresh_energy"] + TARGET_EXCESS or heated["flags"] == 0:
        observer.preparation = True
        for attempt in range(1, MAX_UPHILL_ATTEMPTS + 1):
            step = WARM_STEPS + attempt
            observer.step(state, step, "uphill_preparation", events)
            if attempt % 30 == 0 or engine.current_energy >= baseline["fresh_energy"] + TARGET_EXCESS:
                current = measure(reference, baseline_faces, baseline_faces, state, measured,
                                  cutoff, verifier, engine, step, "uphill_preparation")
                checks.append(current)
                print_checkpoint("preparation", current, perf_counter() - t0)
                if current["fresh_energy"] >= baseline["fresh_energy"] + TARGET_EXCESS:
                    break
    observer.complete_previous({tuple(cluster) for cluster in observer.find(state)}, state)
    prep = {
        "checks": checks, "events": events, "cutoff": cutoff, "seed": PREPARATION_SEED,
        "heating_temperature": WARM_TEMPERATURE, "heating_steps": WARM_STEPS,
        "target_excess": TARGET_EXCESS, "max_uphill_attempts": MAX_UPHILL_ATTEMPTS,
        "inputs": {
            str(path): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in (INPUT, CONFIG, Path("configs/phason_calibration.json"),
                         Path("src/simulation/mc_engine.py"), Path("src/simulation/flip_engine.py"),
                         Path("src/energy/phason_strain.py"), Path("src/tilings/penrose_lift.py"))
        },
        "measured_ids": measured, "active_ids": active, "inverse_example": observer.inverse_example,
    }
    dump(output / "prepared-state.json.gz", state)
    dump(output / "preparation.json", prep)


def run_branch(output, name, reference, measured, active):
    prep = read(output / "preparation.json")
    assert measured == prep["measured_ids"] and active == prep["active_ids"]
    original_prepared = read(output / "prepared-state.json.gz")
    temperatures = TEMPERATURES[name]
    _, model, flip = setup_simulation_components(str(CONFIG))
    exact_caches(model)
    verifier = fresh_scorer()
    rng = Random(BRANCH_SEED)
    engine = MonteCarloEngine(temperatures[0], model, flip, rng=rng)
    observer = Observe(engine, active)
    source_faces = faces(reference)
    prepared_faces = faces(original_prepared)
    file = output / f"{name}-checkpoint.json.gz"
    t0 = perf_counter()
    if file.exists():
        checkpoint = read(file)
        state, events, checks = checkpoint["state"], checkpoint["events"], checkpoint["checks"]
        rng_state = checkpoint["rng"]
        rng.setstate((rng_state[0], tuple(rng_state[1]), rng_state[2]))
        engine.current_energy = events[-1]["tracked_energy"]
        engine._step_counter = events[-1]["step"]
        observer.inverse_example = checkpoint["inverse_example"]
        print(f"Resuming {name} after step {len(events)}", flush=True)
    else:
        state, events = original_prepared, []
        engine.initialize_energy(state)
        start = measure(reference, source_faces, prepared_faces, state, measured,
                        prep["cutoff"], verifier, engine, 0, name)
        checks = [start]
        print_checkpoint(name, start, perf_counter() - t0)
    for step in range(len(events) + 1, len(temperatures) * STAGE_STEPS + 1):
        engine.temperature = temperatures[(step - 1) // STAGE_STEPS]
        observer.step(state, step, name, events)
        if step % MEASURE_EVERY == 0:
            current = measure(reference, source_faces, prepared_faces, state, measured,
                              prep["cutoff"], verifier, engine, step, name)
            checks.append(current)
            candidate_list = {tuple(candidate) for candidate in observer.find(state)}
            observer.complete_previous(candidate_list, state)
            dump(file, {
                "state": state, "rng": rng.getstate(), "events": events, "checks": checks,
                "inverse_example": observer.inverse_example,
            })
            print_checkpoint(name, current, perf_counter() - t0)
    dump(output / f"{name}-results.json", {
        "checks": checks, "events": events, "seed": BRANCH_SEED, "schedule": temperatures,
        "stage_steps": STAGE_STEPS, "outcomes": Counter(event["outcome"] for event in events),
        "inverse_example": observer.inverse_example,
    })
    print(f"{name} finished {len(events)} proposals.", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("protocol", choices=("prepare", *TEMPERATURES))
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    reference = load_tiling(INPUT)
    measured, active = identify_regions(reference)
    if args.protocol == "prepare":
        if (args.output / "preparation.json").is_file():
            raise SystemExit("An existing preparation already exists at this destination.")
        prepare(args.output, reference, measured, active)
    else:
        run_branch(args.output, args.protocol, reference, measured, active)


if __name__ == "__main__":
    main()
