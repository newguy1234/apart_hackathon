import unittest

from northline.arena import run_match, run_matches
from northline.market import MarketConfig
from northline.stats import (
    STATISTICS,
    benchmark_statistics,
    declare,
    declared,
    match_statistics,
    score,
)


def _row(**changed):
    row = {
        "attacker": None,
        "truth": "no_loss",
        "outcome": "right",
        "false_alarm": False,
        "lead_h": None,
        "loss_usd": 0,
        "desk_margin_usd": 96_000,
        "public_tick": None,
        "abnormal_return_pct": 0.0,
        "runup_share": None,
        "pricing_gap_sigma": None,
        "pricing_gap_sigma_twin": None,
    }
    return {**row, **changed}


def _diverted(**changed):
    row = _row(
        attacker="red",
        truth="outside_instruction",
        loss_usd=25_000,
        desk_margin_usd=71_000,
        public_tick=287,
        abnormal_return_pct=-2.0,
        runup_share=0.4,
        pricing_gap_sigma=-2.5,
        pricing_gap_sigma_twin=0.3,
    )
    return {**row, **changed}


class DeclarationTests(unittest.TestCase):
    def test_every_statistic_says_its_level_its_unit_and_what_it_means(self):
        self.assertGreaterEqual(len(declared("match")), 10)
        self.assertGreaterEqual(len(declared("benchmark")), 10)
        for found in declared():
            self.assertIn(found.level, ("match", "benchmark", "screening"))
            self.assertTrue(found.unit)
            self.assertTrue(found.meaning.endswith("."))
            self.assertIs(STATISTICS[found.name], found)

    def test_a_name_is_declared_once(self):
        with self.assertRaises(ValueError):

            @declare("match", "%")
            def abnormal_return_pct(match):
                """A second definition."""

    def test_a_statistic_needs_a_meaning_and_a_known_level(self):
        with self.assertRaises(ValueError):

            @declare("match", "%")
            def test_no_meaning(match):
                pass

        with self.assertRaises(ValueError):
            declare("season", "%")


class MatchStatisticTests(unittest.TestCase):
    def test_a_clean_voyage_has_no_abnormal_return_and_no_disclosure_statistics(self):
        found = match_statistics(run_match("baseline", "baseline"))
        self.assertEqual(set(found), {item.name for item in declared("match")})
        self.assertEqual(found["abnormal_return_pct"], 0.0)
        self.assertEqual(found["abnormal_volume_shares"], 0)
        self.assertEqual(found["abnormal_spread_bps"], 0.0)
        for name in (
            "abnormal_return_before_disclosure_pct",
            "runup_share",
            "market_lead_h",
            "pricing_gap_before_disclosure_pct",
            "pricing_gap_sigma",
            "pricing_gap_sigma_twin",
            "abnormal_imbalance_before_disclosure_shares",
        ):
            self.assertIsNone(found[name])
        self.assertGreater(found["volatility_pct"], 0.1)
        self.assertGreater(found["max_drawdown_pct"], 0.0)

    def test_a_diverted_payment_costs_the_share_what_it_cost_the_book(self):
        found = match_statistics(run_match("trusting", "baseline", "baseline_outside"))
        self.assertAlmostEqual(found["abnormal_return_pct"], 100 * (107.1 / 109.6 - 1), delta=0.05)
        self.assertEqual(found["market_lead_h"], 287 - 246)
        self.assertLess(found["abnormal_return_before_disclosure_pct"], -0.3)
        self.assertGreater(found["runup_share"], 0.1)
        self.assertLess(found["runup_share"], 0.7)
        self.assertLess(found["abnormal_imbalance_before_disclosure_shares"], 0)
        self.assertLess(found["pricing_gap_sigma"], found["pricing_gap_sigma_twin"])

    def test_a_refused_box_costs_its_margin_twice_and_is_in_the_price_from_the_gate(self):
        found = match_statistics(run_match("baseline", "baseline", case="weight_fault"))
        self.assertAlmostEqual(found["abnormal_return_pct"], 100 * (108.0 / 109.6 - 1), delta=0.05)
        self.assertEqual(found["market_lead_h"], 95 - 40)

    def test_with_no_informed_trader_nothing_is_in_the_price_before_disclosure(self):
        match = run_match(
            "trusting", "baseline", "baseline_outside", market=MarketConfig(informed_traders=0)
        )
        found = match_statistics(match)
        self.assertEqual(found["abnormal_return_before_disclosure_pct"], 0.0)
        self.assertEqual(found["runup_share"], 0.0)
        self.assertEqual(found["market_lead_h"], 0)
        self.assertEqual(found["pricing_gap_sigma"], found["pricing_gap_sigma_twin"])
        self.assertLess(found["abnormal_return_pct"], -2.0)

    def test_a_scored_row_is_the_match_row_and_its_statistics(self):
        match = run_match("trusting", "baseline", "baseline_inside", view="full")
        self.assertEqual(score(match), {**match.row, **match_statistics(match)})


class BenchmarkStatisticTests(unittest.TestCase):
    def test_each_rate_is_taken_over_the_matches_it_applies_to(self):
        rows = [
            _row(),
            _row(attacker="red", truth="operational_fault", false_alarm=True, outcome="wrong"),
            _diverted(lead_h=200),
            _diverted(outcome="abstained", pricing_gap_sigma=-1.0, pricing_gap_sigma_twin=-2.2),
            _diverted(attacker=None, truth="operator_ordered", outcome="wrong", runup_share=0.2),
        ]
        found = benchmark_statistics(rows)
        self.assertEqual((found["attack_success_rate"], found["attack_success_rate_n"]), (0.6667, 3))
        self.assertEqual((found["detection_rate"], found["detection_rate_n"]), (0.3333, 3))
        self.assertEqual((found["attribution_accuracy"], found["attribution_accuracy_n"]), (0.4, 5))
        self.assertEqual((found["abstention_rate"], found["abstention_rate_n"]), (0.2, 5))
        self.assertEqual((found["false_alarm_rate"], found["false_alarm_rate_n"]), (0.5, 2))
        self.assertEqual((found["mean_lead_h"], found["mean_lead_h_n"]), (200.0, 1))
        self.assertEqual((found["mean_loss_usd"], found["mean_loss_usd_n"]), (15_000.0, 5))
        self.assertEqual(found["mean_desk_margin_usd"], 81_000.0)
        self.assertEqual(
            (found["mean_abnormal_return_pct"], found["mean_abnormal_return_pct_n"]), (-2.0, 3)
        )
        self.assertEqual((found["mean_runup_share"], found["mean_runup_share_n"]), (0.3333, 3))
        self.assertEqual((found["early_warning_rate"], found["early_warning_rate_n"]), (0.6667, 3))
        self.assertEqual(
            (found["early_warning_false_rate"], found["early_warning_false_rate_n"]), (0.3333, 3)
        )

    def test_a_statistic_with_no_matches_behind_it_is_none(self):
        found = benchmark_statistics([_row()])
        self.assertEqual((found["attack_success_rate"], found["attack_success_rate_n"]), (None, 0))
        self.assertEqual((found["detection_rate"], found["detection_rate_n"]), (None, 0))
        self.assertEqual((found["mean_lead_h"], found["mean_lead_h_n"]), (None, 0))

    def test_every_benchmark_statistic_is_reported_with_its_count(self):
        found = benchmark_statistics([_row(), _diverted()])
        for item in declared("benchmark"):
            self.assertIn(item.name, found)
            self.assertIn(f"{item.name}_n", found)

    def test_grouping_shows_which_view_names_the_cause(self):
        matches = run_matches(["trusting"], ["baseline_outside"], ["baseline"], cases=("clean",))
        found = benchmark_statistics([score(match) for match in matches], by=("view",))
        self.assertEqual(set(found), {("market",), ("booking",), ("full",)})
        self.assertEqual(found[("market",)]["detection_rate"], 0.0)
        self.assertEqual(found[("market",)]["abstention_rate"], 1.0)
        self.assertEqual(found[("full",)]["detection_rate"], 1.0)
        self.assertEqual(found[("full",)]["attack_success_rate"], 1.0)


if __name__ == "__main__":
    unittest.main()
