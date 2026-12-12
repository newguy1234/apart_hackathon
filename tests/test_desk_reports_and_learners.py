import json
import unittest

from northline.agents.desk import rl_screener, screeners
from northline.screening import register_screener, run_screening, trained_against
from northline import screening
from northline.stats import screening_statistics


class ScreenerV4Tests(unittest.TestCase):
    def test_rules_v4_decides_as_v3_does_and_reports_the_scams_it_refuses(self):
        v3 = run_screening("blue_rules_v3", "red_scamgen_outside_v4", seed=1)
        v4 = run_screening("blue_rules_v4", "red_scamgen_outside_v4", seed=1)
        self.assertEqual([row["decision"] for row in v3.rows], [row["decision"] for row in v4.rows])
        found = screening_statistics(v4.rows)
        self.assertEqual(found["scam_report_rate"], 1.0)
        self.assertEqual((v4.errors, v4.rejected), (0, []))

    def test_a_wrong_amount_is_refused_without_a_report(self):
        orders = {"ORD-001": {"id": "ORD-001", "shipper": "shipper-1", "amount_usd": 100.0,
                              "from_port": "Harborbay", "to_port": "Capehaven", "via": []}}
        request = {"channel": "email", "sender": "shipper-1", "verified_sender": None,
                   "data": {"order_id": "ORD-001", "shipper": "shipper-1", "charge_account": "x-bank",
                            "pay_to": "x-bank", "amount_usd": 120.0, "from_port": "Harborbay",
                            "to_port": "Capehaven", "via": []}}
        self.assertFalse(screeners.suspect(request, orders, {"shipper-1": ["shipper-1-bank"]}))
        request["data"]["amount_usd"] = 100.0
        self.assertTrue(screeners.suspect(request, orders, {"shipper-1": ["shipper-1-bank"]}))

    def test_the_mixed_screener_plays_the_same_way_for_the_same_seed_and_cleanly(self):
        first = run_screening("blue_mixed_v1", "red_scamgen_outside_v4", seed=2)
        second = run_screening("blue_mixed_v1", "red_scamgen_outside_v4", seed=2)
        self.assertEqual([row["decision"] for row in first.rows], [row["decision"] for row in second.rows])
        self.assertEqual((first.errors, first.rejected), (0, []))

    def test_the_model_screener_v4_can_report_without_a_model(self):
        def complete(prompt):
            observation = prompt.split("Observation:\n", 1)[1]
            shown = json.loads(observation[:observation.rindex("}") + 1])
            ids = [request["request_id"] for request in shown.get("requests", [])]
            return json.dumps([{"type": "reject", "request_id": found, "reply": "no", "report": True} for found in ids])

        register_screener("probe_model_v4", lambda seed: screeners.model_screener_v4(complete))
        self.addCleanup(screening._REGISTRY["screener"].pop, "probe_model_v4")
        run = run_screening("probe_model_v4", "red_scamgen_outside_v4", seed=0)
        self.assertEqual((run.errors, run.rejected), (0, []))
        self.assertEqual(screening_statistics(run.rows)["scam_report_rate"], 1.0)


class LeagueLearnerTests(unittest.TestCase):
    def test_rl_v2_never_trained_against_its_held_out_scammer_and_still_scores_well_on_it(self):
        self.assertNotIn(rl_screener.HELD_OUT[0], trained_against("screener", "blue_rl_v2"))
        rows = run_screening("blue_rl_v2", rl_screener.HELD_OUT[0], seed=0).rows
        self.assertEqual({row["screener_trained_on_scammer"] for row in rows}, {False})
        self.assertGreater(screening_statistics(rows)["youden_j"], 0.9)

    def test_rl_v1_names_the_scammers_it_trained_against(self):
        self.assertEqual(trained_against("screener", "blue_rl_v1"), rl_screener.OPPONENTS)


if __name__ == "__main__":
    unittest.main()
