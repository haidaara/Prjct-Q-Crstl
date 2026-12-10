"""Compare phason scorers on an unchanged saved trajectory checkpoint."""

import argparse
from collections import Counter
from functools import lru_cache
import json
from math import isclose
from pathlib import Path

import numpy as np

from run_study import CHECKOUT, CONFIG, INPUT, read
from src.tilings.penrose_lift import vertex_key
from src.utils.energy_utils import compute_total_energy_fresh
from src.utils.script_utils import load_tiling, setup_simulation_components


def validate_lifts(state, calculator):
    tags = np.asarray([tile["lattice_coords"] for tile in state["tiles"]], dtype=int)
    families = np.asarray([[s["family"] for s in tile["strips"]] for tile in state["tiles"]])
    expected_multiples = np.asarray([[s["multiple"] for s in t["strips"]] for t in state["tiles"]])
    assert np.array_equal(np.take_along_axis(tags, families, axis=1), expected_multiples)
    n = len(tags)
    corners = np.repeat(tags[:, None, :], 4, axis=1)
    corners[np.arange(n), 1, families[:, 0]] -= 1
    corners[np.arange(n), 2, families[:, 1]] -= 1
    corners[np.arange(n), 3, families[:, 0]] -= 1
    corners[np.arange(n), 3, families[:, 1]] -= 1
    plane = corners @ calculator.M_par.T + calculator.origin
    actual = np.asarray([tile["vertices"] for tile in state["tiles"]])
    distances = np.linalg.norm(plane[:, None, :, :] - actual[:, :, None, :], axis=3)
    nearest = distances.argmin(axis=2)
    max_residual = float(distances.min(axis=2).max())
    assert max_residual <= 2e-6 and (np.sort(nearest, axis=1) == np.arange(4)).all()
    shared = {}
    for row, polygon in enumerate(actual):
        for v, index in zip(polygon, nearest[row]):
            key = vertex_key(v)
            corner = tuple(corners[row, index])
            assert shared.setdefault(key, corner) == corner, key
    return tags, families, max_residual


def run_one(label, step, state, prep, standard, anchored):
    calculator = standard.phason_calculator
    tags, families, residual = validate_lifts(state, calculator)
    measured = prep["measured_ids"]
    cutoff = prep["cutoff"]
    regular_state = {**state, "tiles": [tile.copy() for tile in state["tiles"]]}
    anchored_state = {**state, "tiles": [tile.copy() for tile in state["tiles"]]}
    coordinates = tags @ anchored.phason_calculator.M_perp
    anchored.phason_calculator.get_perp_coordinate = lambda i, _: coordinates[i]
    regular_total = compute_total_energy_fresh(standard, regular_state)
    anchored_total = compute_total_energy_fresh(anchored, anchored_state)
    regular_tiles = regular_state["tiles"]
    anchored_tiles = anchored_state["tiles"]
    regular_flags = {i for i in measured if regular_tiles[i]["local_energy"] > cutoff}
    anchored_flags = {i for i in measured if anchored_tiles[i]["local_energy"] > cutoff}
    disparities = []
    for tile in state["tiles"]:
        i = tile["id"]
        if tile.get("removed"):
            continue
        result = calculator.diagnostics_for_tile(i, state)
        if list(tags[i]) == result["indices"]:
            continue
        difference = tags[i] - np.asarray(result["indices"])
        pair = ",".join(map(str, sorted(families[i])))
        expected_offset = np.asarray(calculator.pair_offsets[pair])
        dx = calculator.M_par @ tags[i] + calculator.origin + expected_offset - tile["center"]
        disparities.append({
            "tile": i, "stored": tags[i].tolist(), "scored": result["indices"],
            "stored_layer": int(tags[i].sum()), "scored_layer": result["gauge_sum"],
            "stored_pair": pair, "scored_pair": result["best_pair_key"],
            "stored_center_residual": float(np.linalg.norm(dx)),
            "score_reconstruction_residual": result["reconstruction_error"],
            "internal_shift": float(np.linalg.norm(calculator.M_perp.T @ difference)),
            "regular_local_energy": regular_tiles[i]["local_energy"],
            "anchored_local_energy": anchored_tiles[i]["local_energy"],
        })
    weighted_difference = standard.params.phason_weight * sum(
        anchored_tile["phason_energy"] - regular_tile["phason_energy"]
        for regular_tile, anchored_tile in zip(regular_tiles, anchored_tiles)
    )
    assert isclose(anchored_total - regular_total, weighted_difference, abs_tol=1e-8)
    result = {
        "state": label, "step": step, "cutoff": cutoff, "max_lattice_corner_residual": residual,
        "regular_total": regular_total, "anchored_total": anchored_total,
        "anchored_minus_regular": anchored_total - regular_total,
        "regular_flags": len(regular_flags), "anchored_flags": len(anchored_flags),
        "removed_flags": len(regular_flags - anchored_flags),
        "added_flags": len(anchored_flags - regular_flags),
        "regular_largest_measurement_energy": max(regular_tiles[i]["local_energy"] for i in measured),
        "anchored_largest_measurement_energy": max(anchored_tiles[i]["local_energy"] for i in measured),
        "allowed_layers": calculator.allowed_sums,
        "scorer_lift_disagreements": len(disparities),
        "disagreement_layers": dict(Counter(str(case["stored_layer"]) for case in disparities)),
        "raw_center_fallbacks": sum(case["scored_pair"] is None for case in disparities),
        "example": next(iter(disparities), None),
    }
    print(json.dumps(result), flush=True)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path)
    parser.add_argument("--include-finish", action="store_true")
    args = parser.parse_args()
    data = args.data
    assert (CHECKOUT / INPUT).is_file()
    preparation = data / "preparation.json"
    published = not preparation.exists()
    report = read(data / "summary.json") if published else None
    prep = report["setup"] if published else read(preparation)
    standard = setup_simulation_components(str(CONFIG))[1]
    anchored = setup_simulation_components(str(CONFIG))[1]
    calc = standard.phason_calculator
    calc._best_state_for_center = lru_cache(maxsize=65536)(calc._best_state_for_center)
    path = data / "matched-rescore.json"
    if args.include_finish and not published:
        results = [record for record in read(path) if record["state"] not in ("cooling", "constant")]
        for name in ("cooling", "constant"):
            checkpoint = read(data / f"{name}-checkpoint.json.gz")
            assert checkpoint["events"][-1]["step"] == 2400
            results.append(run_one(name, 2400, checkpoint["state"], prep, standard, anchored))
    else:
        if published:
            observed_state = read(data / "audited-constant.json.gz")
            observed_step = next(row["step"] for row in report["rescoring"]
                                 if row["state"] == "constant checkpoint")
        else:
            observed = read(data / "constant-observed-mismatch.json.gz")
            observed_state, observed_step = observed["state"], observed["events"][-1]["step"]
        results = [
            run_one("baseline", 0, load_tiling(INPUT), prep, standard, anchored),
            run_one("heated", prep["heating_steps"], read(data / "heated-state.json.gz"), prep, standard, anchored),
            run_one("prepared", 0, read(data / "prepared-state.json.gz"), prep, standard, anchored),
            run_one("constant checkpoint", observed_step, observed_state, prep, standard, anchored),
        ]
        if published:
            for name, snapshot in (("cooling", "cooled-final"), ("constant", "constant-final")):
                results.append(run_one(name, 2400, read(data / f"{snapshot}.json.gz"), prep, standard, anchored))
    if not published:
        path.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
