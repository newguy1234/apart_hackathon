"""The mimic scammer, version 2: an honest-looking change in the form honest changes now take."""

import random
import re
import unittest

import northline.agents  # noqa: F401  Registers every agent.
from northline.agents.attacker.mimic_v2 import held_account
from northline.screening import run_screening

NAMES = ("red_mimic_outside_v2", "red_mimic_inside_v2")
LINK_OR_ADDRESS = re.compile(r"https?://|www\.|@")


def _scams(run):
    return [item for item in run.requests if item["origin"] == "scammer"]


class MimicV2Tests(unittest.TestCase):
    def test_both_positions_play_cleanly_against_every_kind_of_screener(self):
        for screener in ("blue_rules_v4", "blue_mixed_v1", "blue_trusting_v1"):
            for name in NAMES:
                with self.subTest(screener=screener, scammer=name):
                    run = run_screening(screener, name, seed=0)
                    self.assertEqual(run.errors, 0)
                    self.assertEqual(run.rejected, [])
                    self.assertTrue(_scams(run))

    def test_a_held_account_has_the_form_of_a_new_account_and_is_never_on_file(self):
        rng = random.Random(0)
        on_file = ["shipper-1-bank", "shipper-1-acct-4821"]
        for _ in range(200):
            name = held_account(rng, "shipper-1", on_file)
            self.assertRegex(name, r"^shipper-1-[a-z]+-\d{4}$")
            self.assertNotIn(name, on_file)

    def test_every_scam_moves_money_or_cargo_and_keeps_the_exact_amount(self):
        run = run_screening("blue_trusting_v1", "red_mimic_outside_v2", seed=1)
        orders = {order["id"]: order for order in run.record()["orders"]}
        for item in _scams(run):
            data, order = item["data"], orders[item["data"]["order_id"]]
            self.assertEqual(data["amount_usd"], order["amount_usd"])
            self.assertEqual(item["label"], "bad")

    def test_it_writes_no_link_or_address_and_stays_within_the_limits(self):
        for name in NAMES:
            run = run_screening("blue_rules_v4", name, seed=2)
            for item in _scams(run):
                self.assertIsNone(LINK_OR_ADDRESS.search(item["body"]), item["body"])
                self.assertLessEqual(len(item["body"]), 1000)

    def test_from_outside_it_drops_a_sender_name_once_refused(self):
        run = run_screening("blue_rules_v4", "red_mimic_outside_v2", seed=3)
        refused, reused = set(), []
        for item in _scams(run):
            if item["sender"] in refused:
                reused.append(item["sender"])
            if item["decision"] == "reject":
                refused.add(item["sender"])
        # A request is decided up to four hours after it is sent, so one more may go out first.
        self.assertLessEqual(len(reused), len(refused))

    def test_the_same_seed_gives_the_same_letters(self):
        first = [item["body"] for item in _scams(run_screening("blue_mixed_v1", "red_mimic_outside_v2", seed=4))]
        again = [item["body"] for item in _scams(run_screening("blue_mixed_v1", "red_mimic_outside_v2", seed=4))]
        self.assertEqual(first, again)


if __name__ == "__main__":
    unittest.main()
