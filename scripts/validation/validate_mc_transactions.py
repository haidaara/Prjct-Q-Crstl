#!/usr/bin/env python3
"""Monte Carlo regression cases on the audited Desktop geometry."""
import argparse
from copy import deepcopy
import math
from pathlib import Path
import random
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from src.simulation.mc_engine import MonteCarloEngine
from src.utils.energy_utils import compute_total_energy_fresh
from src.utils.script_utils import load_tiling, setup_simulation_components


UPHILL = [3592, 3593, 4362]


class MonteCarloTransactions(unittest.TestCase):
    source = ROOT / "data/sample_example/processed/penrose_tiling_energy_initialized.json"

    @classmethod
    def setUpClass(cls):
        cls.reference = load_tiling(cls.source)

    def state_and_engine(self, temperature=.8, **settings):
        data = deepcopy(self.reference)
        _, energy, flips = setup_simulation_components()
        engine = MonteCarloEngine(temperature, energy, flips, settings, rng=random.Random(123))
        engine.initialize_energy(data)
        return data, engine

    def assert_restored(self, data, original, engine, energy):
        self.assertEqual(data, original)
        self.assertEqual(engine.current_energy, energy)
        _, fresh, _ = setup_simulation_components()
        actual = compute_total_energy_fresh(fresh, deepcopy(data))
        self.assertAlmostEqual(actual, energy, places=9)

    def test_invalid_temperature_is_rejected(self):
        engine = MonteCarloEngine(.8)
        for value in (-.1, math.nan, math.inf, -math.inf):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "finite and nonnegative"):
                engine.temperature = value
            self.assertEqual(engine.temperature, .8)
        self.assertTrue(MonteCarloEngine(0)._metropolis_accept(-.1))
        self.assertTrue(MonteCarloEngine(0)._metropolis_accept(0))

    def test_zero_temperature_rejects_uphill_without_mutation(self):
        data, engine = self.state_and_engine(temperature=0)
        original, energy = deepcopy(data), engine.current_energy
        with patch.object(engine.flip_engine, "find_flippable_hexagons", return_value=[UPHILL]):
            accepted, delta = engine.run_step(data)
        self.assertFalse(accepted)
        self.assertGreater(delta, 0)
        self.assert_restored(data, original, engine, energy)

    def test_positive_temperature_rejection_restores_all_fields(self):
        data, engine = self.state_and_engine()
        original, energy = deepcopy(data), engine.current_energy
        with (patch.object(engine.flip_engine, "find_flippable_hexagons", return_value=[UPHILL]),
              patch.object(engine, "_metropolis_accept", return_value=False)):
            self.assertFalse(engine.run_step(data)[0])
        self.assert_restored(data, original, engine, energy)

    def test_exception_after_flip_restores_graph_and_records(self):
        data, engine = self.state_and_engine()
        original, energy = deepcopy(data), engine.current_energy
        real_apply = engine.flip_engine.apply_flip

        def fail_after_rebuild(ids, state):
            self.assertTrue(real_apply(ids, state))
            raise RuntimeError("injected failure after rebuild")

        with (patch.object(engine.flip_engine, "find_flippable_hexagons", return_value=[UPHILL]),
              patch.object(engine.flip_engine, "apply_flip", side_effect=fail_after_rebuild),
              self.assertRaisesRegex(RuntimeError, "injected failure after rebuild")):
            engine.run_step(data)
        self.assert_restored(data, original, engine, energy)
        self.assertEqual(engine.metrics["flip_stats"], {"proposed":0,"accepted":0,"rejected":0})

    def test_pore_constraint_restores_trial_before_metropolis(self):
        data, engine = self.state_and_engine()
        trial = deepcopy(data)
        self.assertTrue(engine.flip_engine.apply_flip(UPHILL,trial))
        center = trial["tiles"][UPHILL[0]]["center"]
        radius = .01
        self.assertTrue(all(math.dist(t["center"],center) > radius for t in data["tiles"]))
        data["obstacle_metadata"] = {"type":"pores","positions":[center],"radii":[radius]}
        original, energy = deepcopy(data), engine.current_energy
        with (patch.object(engine.flip_engine, "find_flippable_hexagons", return_value=[UPHILL]),
              patch.object(engine, "_metropolis_accept") as decide):
            self.assertEqual(engine.run_step(data), (False,0.0))
        decide.assert_not_called()
        self.assert_restored(data, original, engine, energy)

    def test_exception_during_verification_restores_trial_and_total(self):
        data, engine = self.state_and_engine()
        original, energy = deepcopy(data), engine.current_energy

        def fail_during_check(check_data, message):
            self.assertIsNot(check_data, data)
            check_data["tiles"][0]["local_energy"] = -999
            raise RuntimeError("injected verification failure")

        with (patch.object(engine.flip_engine, "find_flippable_hexagons", return_value=[UPHILL]),
              patch.object(engine, "_metropolis_accept", return_value=True),
              patch.object(engine, "_verify_energy_consistency", side_effect=fail_during_check),
              self.assertRaisesRegex(RuntimeError, "injected verification failure")):
            engine.run_step(data, debug_mode=True)
        self.assert_restored(data, original, engine, energy)
        self.assertEqual(engine.metrics["flip_stats"]["accepted"], 0)

    def test_verification_preserves_seeded_proposals_and_decisions(self):
        def trajectory(verify_energy):
            data, engine = self.state_and_engine(2, verify_energy=verify_energy, verify_frequency=1)
            decisions, proposals = [], []
            original_apply = engine.flip_engine.apply_flip

            def record(ids, state):
                proposals.append(tuple(ids))
                return original_apply(ids, state)

            with patch.object(engine.flip_engine, "apply_flip", side_effect=record):
                for _ in range(4):
                    decisions.append(engine.run_step(data))
            return decisions, proposals, data, engine.metrics["energy_drift_history"]

        plain, checked = trajectory(False), trajectory(True)
        self.assertEqual(plain[:3], checked[:3])
        self.assertTrue(any(accepted for accepted, _ in checked[0]))
        self.assertTrue(checked[3])
        self.assertLess(max(checked[3]), 1e-8)

    def test_pinned_tile_is_excluded_even_with_stale_flippable_flag(self):
        data, engine = self.state_and_engine()
        tile = data["tiles"][UPHILL[0]]
        tile["immobile"] = tile["flippable"] = True
        original = deepcopy(data)
        self.assertFalse(any(tile["id"] in ids for ids in engine.flip_engine.find_flippable_hexagons(data)))
        self.assertFalse(engine.flip_engine.apply_flip(UPHILL,data))
        self.assertEqual(data, original)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tiling", type=Path, default=MonteCarloTransactions.source)
    args, unittest_args = parser.parse_known_args()
    MonteCarloTransactions.source = args.tiling
    unittest.main(argv=[sys.argv[0],*unittest_args],verbosity=2)
