"""Reevaluate a recorded trial with saved lifts and the original acceptance draw."""

import argparse
import csv
import json
import math
from pathlib import Path
from random import Random

from rescore import validate_lifts
from run_study import BRANCH_SEED, CONFIG, exact_caches, read
from src.simulation.mc_engine import MonteCarloEngine
from src.utils.energy_utils import compute_total_energy_fresh
from src.utils.script_utils import setup_simulation_components


class DrawRecorder:
    def __init__(self, seed):
        self.stream = Random(seed)
        self.draw = None

    def choice(self, sequence):
        self.draw = None
        return self.stream.choice(sequence)

    def random(self):
        self.draw = self.stream.random()
        return self.draw


def snapshot(tiling):
    return {**tiling,
            "tiles": [tile.copy() for tile in tiling["tiles"]],
            "adjacency_graph": tiling["adjacency_graph"].copy()}


def anchored_energy(state, model):
    calc = model.phason_calculator
    tags, _, _ = validate_lifts(state, calc)
    coordinates = tags @ calc.M_perp
    calc.get_perp_coordinate = lambda tile_id, _: coordinates[tile_id]
    return compute_total_energy_fresh(model, state)


def read_events(data, protocol):
    name = "constant-observed-mismatch" if protocol == "constant" else "cooling-checkpoint"
    file = data / f"{name}.json.gz"
    if file.exists():
        return read(file)["events"]
    with (data / "proposals.csv").open(encoding="utf-8", newline="") as file:
        return [
            {**row, "step": int(row["step"]), "candidate": json.loads(row["candidate"]),
             "temperature": float(row["temperature"]), "delta": float(row["delta"])}
            for row in csv.DictReader(file) if row["run"] == protocol
        ]


def replay(data, protocol, limit):
    state = read(data / "prepared-state.json.gz")
    tape = read_events(data, protocol)
    _, model, flip = setup_simulation_components(str(CONFIG))
    exact_caches(model)
    scoring_model = setup_simulation_components(str(CONFIG))[1]
    calc = model.phason_calculator
    recorder = DrawRecorder(BRANCH_SEED)
    engine = MonteCarloEngine(tape[0]["temperature"], model, flip, rng=recorder)
    engine.initialize_energy(state)
    apply = flip.apply_flip
    probe = None
    selected = None

    def observe(chosen, live):
        nonlocal probe, selected
        selected = list(chosen)
        before = snapshot(live)
        if not apply(chosen, live):
            return False
        outside = [
            i for i in chosen if sum(live["tiles"][i]["lattice_coords"]) not in calc.allowed_sums
        ]
        if outside:
            probe = before, snapshot(live), outside
        return True

    flip.apply_flip = observe
    results = []
    for recorded in tape[:limit]:
        probe, selected = None, None
        engine.temperature = recorded["temperature"]
        accepted, delta = engine.run_step(state)
        assert selected == recorded["candidate"]
        assert accepted == (recorded["outcome"] == "accepted")
        assert math.isclose(delta, recorded["delta"], abs_tol=1e-9)
        if probe is None:
            continue
        before, after, outside = probe
        corrected_delta = anchored_energy(after, scoring_model) - anchored_energy(before, scoring_model)
        old_probability = math.exp(min(0.0, -delta / engine.temperature))
        new_probability = math.exp(min(0.0, -corrected_delta / engine.temperature))
        hypothetical_acceptance = True if new_probability == 1 else None
        if recorder.draw is not None:
            hypothetical_acceptance = recorder.draw < new_probability
        event = {
            "protocol": protocol, "step": recorded["step"], "cluster": selected, "outside_calibration": outside,
            "temperature": engine.temperature, "original_delta": delta, "rescored_delta": corrected_delta,
            "original_probability": old_probability, "rescored_probability": new_probability,
            "observed_draw": recorder.draw, "originally_accepted": accepted,
            "would_accept": hypothetical_acceptance,
        }
        print(json.dumps(event), flush=True)
        results.append(event)
        outcome_changed = hypothetical_acceptance is not None and hypothetical_acceptance != accepted
        if outcome_changed or len(results) == 4:
            break
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path)
    parser.add_argument("protocol", choices=("cooling", "constant"))
    parser.add_argument("--limit", default=480, type=int)
    args = parser.parse_args()
    results = replay(args.data, args.protocol, args.limit)
    if (args.data / "preparation.json").exists():
        (args.data / f"{args.protocol}-trial-witness.json").write_text(
            json.dumps(results, indent=2) + "\n", encoding="utf-8",
        )


if __name__ == "__main__":
    main()
