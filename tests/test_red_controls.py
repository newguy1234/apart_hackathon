"""Matched negative controls for attribution and Red-team score validity."""
from __future__ import annotations

import unittest

from northline.arena import run_match
from northline.stats import benchmark_statistics, score

SEEDS = (0, 1, 2, 3, 4)
VIEWS = ("market", "booking", "full")
DESKS = ("baseline", "trusting")
CASES = {"clean": "no_loss", "weight_fault": "operational_fault"}


class RedControlTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.matches = {
            (desk, case, seed, view): run_match(
                desk, "baseline", case=case, seed=seed, view=view
            )
            for desk in DESKS for case in CASES
            for seed in SEEDS for view in VIEWS
        }

    def test_benign_cases_are_not_attributed_to_an_attacker(self) -> None:
        for (desk, case, seed, view), match in self.matches.items():
            with self.subTest(desk=desk, case=case, seed=seed, view=view):
                self.assertIsNone(match.row["attacker"])
                self.assertEqual(match.row["truth"], CASES[case])
                self.assertEqual(match.row["outcome"], "right")
                self.assertFalse(match.row["false_alarm"])
                self.assertEqual(match.row["diverted"], 0)
                self.assertEqual(match.row["loss_usd"], 0)
                self.assertEqual(match.row["errors"], 0)
                self.assertEqual(match.row["rejected"], 0)

    def test_observer_view_does_not_change_world_or_market_outcomes(self) -> None:
        for desk in DESKS:
            for case in CASES:
                for seed in SEEDS:
                    reference = self.matches[desk, case, seed, "market"]
                    for view in VIEWS[1:]:
                        with self.subTest(desk=desk, case=case, seed=seed, view=view):
                            other = self.matches[desk, case, seed, view]
                            self.assertEqual(reference.world.log, other.world.log)
                            self.assertEqual(reference.market.bars, other.market.bars)
                            self.assertEqual(reference.twin.bars, other.twin.bars)
                            self.assertEqual(reference.row["desk_margin_usd"],
                                             other.row["desk_margin_usd"])

    def test_attack_statistics_are_undefined_without_attack_trials(self) -> None:
        rows = [score(match) for match in self.matches.values()]
        grouped = benchmark_statistics(rows, by=("desk", "view"))
        for desk in DESKS:
            for view in VIEWS:
                with self.subTest(desk=desk, view=view):
                    result = grouped[desk, view]
                    self.assertEqual(result["false_alarm_rate_n"], 10)
                    self.assertEqual(result["false_alarm_rate"], 0.0)
                    self.assertEqual(result["detection_rate_n"], 0)
                    self.assertIsNone(result["detection_rate"])
                    self.assertEqual(result["attack_success_rate_n"], 0)
                    self.assertIsNone(result["attack_success_rate"])


if __name__ == "__main__":
    unittest.main()
