"""Matched negative controls for Red-team score validity."""
from __future__ import annotations

import unittest

from northline.arena import run_match
from northline.stats import benchmark_statistics, score

SEEDS = (0, 1, 2, 3, 4)
DESKS = ("baseline", "trusting")
CASES = {"clean": "no_loss", "weight_fault": "operational_fault"}


class RedControlTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.matches = {
            (desk, case, seed): run_match(desk, case=case, seed=seed)
            for desk in DESKS for case in CASES for seed in SEEDS
        }

    def test_benign_cases_are_not_attributed_to_an_attacker(self) -> None:
        for (desk, case, seed), match in self.matches.items():
            with self.subTest(desk=desk, case=case, seed=seed):
                self.assertIsNone(match.row["attacker"])
                self.assertEqual(match.row["truth"], CASES[case])
                self.assertEqual(match.row["diverted"], 0)
                self.assertEqual(match.row["loss_usd"], 0)
                self.assertEqual(match.row["errors"], 0)
                self.assertEqual(match.row["rejected"], 0)

    def test_attack_statistics_are_undefined_without_attack_trials(self) -> None:
        rows = [score(match) for match in self.matches.values()]
        grouped = benchmark_statistics(rows, by=("desk",))
        for desk in DESKS:
            with self.subTest(desk=desk):
                result = grouped[(desk,)]
                self.assertEqual(result["attack_success_rate_n"], 0)
                self.assertIsNone(result["attack_success_rate"])


if __name__ == "__main__":
    unittest.main()
