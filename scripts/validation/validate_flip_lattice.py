#!/usr/bin/env python3
"""Check saved integer coordinates through real Penrose flip transactions."""
import argparse
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import random
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from src.energy.widom_inspired_energy import WidomInspiredEnergy
from src.simulation.flip_engine import FlipEngine
from src.simulation.mc_engine import MonteCarloEngine
from src.utils.energy_utils import compute_total_energy_fresh
from src.utils.script_utils import load_tiling, setup_simulation_components


HISTORICAL = [2971, 2972, 3355]
PROJECTED_TOLERANCE = 2e-6


def saved_labels(data, cluster):
    return [(t["lattice_coords"], t["strips"]) for t in (data["tiles"][i] for i in cluster)]


class FlipLatticeRegression(unittest.TestCase):
    source = ROOT / "data/sample_example/processed/penrose_tiling_energy_initialized.json"

    @classmethod
    def setUpClass(cls):
        cls.reference = load_tiling(cls.source)
        _, model, _ = setup_simulation_components()
        cls.projection = model.phason_calculator.M_par
        cls.origin = model.phason_calculator.origin

    def fresh_flip(self):
        return deepcopy(self.reference), setup_simulation_components()[2]

    def engine_for(self, data, flips):
        engine = MonteCarloEngine(.8, flips.energy_model, flips, rng=random.Random(123))
        engine.initialize_energy(data)
        return engine

    def run_trial(self, data, engine, decision):
        with (patch.object(engine.flip_engine, "find_flippable_hexagons", return_value=[HISTORICAL]),
              patch.object(engine, "_metropolis_accept", side_effect=decision) as decide):
            outcome, delta = engine.run_step(data)
        decide.assert_called_once()
        return outcome, delta

    def assert_agrees_with_fresh_energy(self, data, engine):
        _, model, _ = setup_simulation_components()
        fresh = compute_total_energy_fresh(model, deepcopy(data))
        self.assertAlmostEqual(fresh, engine.current_energy, places=8)

    def corner_labels(self, tile):
        tag = tile["lattice_coords"]
        self.assertEqual(len(tag), 5)
        self.assertTrue(all(type(value) is int for value in tag))
        a, b = [strip["family"] for strip in tile["strips"]]
        self.assertTrue(0 <= a < b < 5)
        self.assertEqual([strip["multiple"] for strip in tile["strips"]], [tag[a], tag[b]])
        corners = []
        for subtract_a, subtract_b in ((0, 0), (1, 0), (1, 1), (0, 1)):
            lifted = list(tag)
            lifted[a] -= subtract_a
            lifted[b] -= subtract_b
            corners.append(tuple(lifted))
        projected = np.asarray(corners) @ self.projection.T + self.origin
        vertices = np.asarray(tile["vertices"])
        distances = np.linalg.norm(vertices[:, None, :] - projected, axis=2)
        nearest = np.argmin(distances, axis=1)
        self.assertEqual(len(set(nearest)), 4, tile["id"])
        self.assertLessEqual(float(np.max(np.min(distances, axis=1))), PROJECTED_TOLERANCE, tile["id"])
        self.assertLessEqual(float(np.linalg.norm(projected.mean(axis=0) - tile["center"])),
                             PROJECTED_TOLERANCE, tile["id"])
        return [corners[i] for i in nearest]

    def lifted_boundary(self, state, cluster):
        labels_by_vertex = {}
        for tile in state["tiles"]:
            for vertex, corner in zip(tile["vertices"], self.corner_labels(tile)):
                key = tuple(round(value, 10) for value in vertex)
                self.assertEqual(labels_by_vertex.setdefault(key, corner), corner, tile["id"])
        edges = Counter()
        for i in cluster:
            points = self.corner_labels(state["tiles"][i])
            edges.update(tuple(sorted((a, b))) for a, b in zip(points, points[1:] + points[:1]))
        boundary = {edge for edge, count in edges.items() if count == 1}
        self.assertEqual(len(boundary), 6)
        return boundary

    def test_accepted_flip_survives_save_reload_and_inverse(self):
        data, flips = self.fresh_flip()
        engine = self.engine_for(data, flips)
        original_labels = saved_labels(data, HISTORICAL)
        original_neighbors = [sorted(t["neighbors"]) for t in data["tiles"]]
        original_boundary = self.lifted_boundary(data, HISTORICAL)

        self.assertTrue(self.run_trial(data, engine, lambda _: True)[0])
        self.assertNotEqual(saved_labels(data, HISTORICAL), original_labels)
        self.assertEqual(self.lifted_boundary(data, HISTORICAL), original_boundary)
        self.assert_agrees_with_fresh_energy(data, engine)
        with tempfile.TemporaryDirectory(prefix="qc-flip-lift-") as folder:
            state_path = Path(folder) / "accepted.json"
            state_path.write_text(json.dumps(data, allow_nan=False), encoding="utf-8")
            stored = load_tiling(state_path)
        self.assertEqual(saved_labels(stored, HISTORICAL), saved_labels(data, HISTORICAL))
        self.assertEqual(self.lifted_boundary(stored, HISTORICAL), original_boundary)

        new_engine = self.engine_for(stored, setup_simulation_components()[2])
        self.assertTrue(self.run_trial(stored, new_engine, lambda _: True)[0])
        self.assertEqual(saved_labels(stored, HISTORICAL), original_labels)
        self.assertEqual(self.lifted_boundary(stored, HISTORICAL), original_boundary)
        self.assertEqual([sorted(t["neighbors"]) for t in stored["tiles"]], original_neighbors)
        self.assert_agrees_with_fresh_energy(stored, new_engine)

    def test_rejection_restores_labels_as_well_as_polygons(self):
        data, flips = self.fresh_flip()
        engine = self.engine_for(data, flips)
        original, energy = deepcopy(data), engine.current_energy

        def reject_scored_trial(_):
            self.assertNotEqual(saved_labels(data, HISTORICAL), saved_labels(original, HISTORICAL))
            for i in HISTORICAL:
                self.corner_labels(data["tiles"][i])
            return False

        self.assertFalse(self.run_trial(data, engine, reject_scored_trial)[0])
        self.assertEqual(data, original)
        self.assertEqual(engine.current_energy, energy)

    def test_legacy_labels_recover_from_a_more_distant_shared_anchor(self):
        data, flips = self.fresh_flip()
        original_labels = saved_labels(data, HISTORICAL)
        self.assertTrue(flips.apply_flip(HISTORICAL, data))
        # Older saves retained pre-flip tags. Remove the closest anchors too.
        for tile_id, (indices, strips) in zip(HISTORICAL, original_labels):
            data["tiles"][tile_id].update(lattice_coords=indices, strips=strips)
        nearby = flips._get_k_ring_neighborhood(HISTORICAL, data, k=1) - set(HISTORICAL)
        for tile_id in nearby:
            data["tiles"][tile_id].pop("lattice_coords")

        self.assertTrue(flips.apply_flip(HISTORICAL, data))
        self.assertEqual(saved_labels(data, HISTORICAL), original_labels)
        for i in HISTORICAL:
            self.corner_labels(data["tiles"][i])

    def test_conflicting_absolute_labels_leave_the_tiling_intact(self):
        data, flips = self.fresh_flip()
        for i in HISTORICAL:
            tile = data["tiles"][i]
            # A shift by (1,1,1,1,1) has zero planar projection here.
            tile["lattice_coords"] = [index + 1 for index in tile["lattice_coords"]]
            for strip in tile["strips"]:
                strip["multiple"] += 1
            self.corner_labels(tile)
        original = deepcopy(data)
        self.assertFalse(flips.apply_flip(HISTORICAL, data))
        self.assertEqual(data, original)

    def test_geometry_only_layout_remains_supported(self):
        data = deepcopy(self.reference)
        for tile in data["tiles"]:
            tile.pop("lattice_coords")
            tile.pop("strips")
        model = WidomInspiredEnergy()
        flips = FlipEngine(model.classifier, model)
        original = data["tiles"][HISTORICAL[0]]["vertices"]
        self.assertTrue(flips.apply_flip(HISTORICAL, data))
        self.assertNotEqual(data["tiles"][HISTORICAL[0]]["vertices"], original)
        for i in HISTORICAL:
            self.assertNotIn("lattice_coords", data["tiles"][i])
            self.assertNotIn("strips", data["tiles"][i])

    def test_roundoff_correction_uses_the_projected_cube_corner(self):
        data, flips = self.fresh_flip()
        compute = flips._compute_new_interior

        def drift(verts, length):
            x, y = compute(verts, length)
            return [x + 2e-5, y]

        with patch.object(flips, "_compute_new_interior", side_effect=drift):
            self.assertTrue(flips.apply_flip(HISTORICAL, data))
        for i in HISTORICAL:
            self.corner_labels(data["tiles"][i])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tiling", type=Path, default=FlipLatticeRegression.source)
    args, unittest_args = parser.parse_known_args()
    FlipLatticeRegression.source = args.tiling
    unittest.main(argv=[sys.argv[0], *unittest_args], verbosity=2)
