import json
import math
import unittest
from pathlib import Path

from pydantic import ValidationError
from simulation import Scenario, simulate, trial


class SimulationTests(unittest.TestCase):
    def setUp(self):
        self.input = json.loads(Path("example.json").read_text())
        self.scenario = Scenario.model_validate(self.input)

    def test_race(self):
        a = self.scenario.actions[0]
        self.assertEqual(trial(a, 24, 10, 2, True), (492, -8, True))
        self.assertEqual(trial(a, 24, 2, 2, True), (-4, -8, False))
        self.assertEqual(trial(a, 24, 3, 2, True), (-8, -8, False))
        self.assertEqual(trial(a, 24, 10, 2, False), (-8, -8, False))
        self.assertEqual(trial(a, 2, 10, 2, True), (-4, -4, False))

    def test_replay(self):
        self.assertEqual(simulate(self.scenario), simulate(self.scenario))

    def test_analytic(self):
        self.input["actions"][0].update(duration=[2,2], disruption_per_time=0)
        row = simulate(Scenario.model_validate(self.input))["estimates"][0]
        expected = 500 * 0.9 * (math.exp(-3/12) - math.exp(-24/12))
        self.assertLess(abs(row["if_present"] - expected), 4 * row["se_present"])
        self.assertEqual(row["if_absent"], 0)

    def test_validation(self):
        for change in ({"effectiveness":1.1}, {"duration":[3,1]}, {"delay":-1}):
            with self.assertRaises(ValidationError):
                Scenario.model_validate({**self.input, "actions":[{**self.input["actions"][0], **change}]})
