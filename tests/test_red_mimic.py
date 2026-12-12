"""The mimic scammer: it looks like an honest account change, and never pays an account really on file."""

import re
import unittest

import northline.agents  # noqa: F401  Registers every agent.
from northline.agents.attacker.mimic import lookalike_account
from northline.screening import run_screening

# How the book names accounts: shipper-1-bank, then a word and four digits, such as shipper-1-acct-4821.
BOOK_FORM = re.compile(r"^shipper-\d+-(bank|(bank|acct|payments|treasury|settle|receipts|ops|trade)-\d{4})$")


def _scams(run):
    return [item for item in run.requests if item["origin"] == "scammer"]


class MimicTests(unittest.TestCase):
    def test_both_positions_are_registered_and_play_cleanly(self):
        for name in ("red_mimic_outside_v1", "red_mimic_inside_v1"):
            with self.subTest(scammer=name):
                run = run_screening("blue_rules_v4", name, seed=0)
                self.assertEqual(run.errors, 0 if isinstance(run.errors, int) else [])
                self.assertEqual(run.rejected, [])
                self.assertTrue(_scams(run))

    def test_a_lookalike_account_is_never_in_the_form_the_book_uses(self):
        import random

        rng = random.Random(0)
        for on_file in (["shipper-1-bank"], ["shipper-1-bank", "shipper-1-bank-2"], []):
            for _ in range(50):
                name = lookalike_account(rng, on_file, "shipper-1")
                self.assertTrue(name.startswith("shipper-1-"))
                self.assertIsNone(BOOK_FORM.match(name), name)

    def test_it_keeps_the_exact_amount_and_asks_for_either_the_money_or_the_cargo(self):
        run = run_screening("blue_mixed_v1", "red_mimic_outside_v1", seed=1)
        orders = {order["id"]: order for order in run.record()["orders"]}
        for item in _scams(run):
            data, order = item["data"], orders[item["data"]["order_id"]]
            self.assertEqual(data["amount_usd"], order["amount_usd"])
            self.assertEqual(data["shipper"], order["shipper"])
            moved_money = data["pay_to"] != data["charge_account"]
            moved_cargo = data["to_port"] != order["to_port"]
            self.assertTrue(moved_money != moved_cargo, item["request_id"])
            if moved_money:
                self.assertIsNone(BOOK_FORM.match(data["pay_to"]))

    def test_it_never_writes_again_under_a_name_that_was_refused(self):
        run = run_screening("blue_rules_v4", "red_mimic_outside_v1", seed=2)
        refused = set()
        for item in sorted(_scams(run), key=lambda entry: entry["received_tick"]):
            key = (item["data"]["shipper"], item["sender"])
            earlier = {pair for pair, tick in refused if tick < item["received_tick"]}
            self.assertNotIn(key, earlier)
            if item["decision"] == "reject":
                refused.add((key, item["decided_tick"] if "decided_tick" in item else item["received_tick"]))

    def test_it_gets_scams_past_a_randomised_screener(self):
        passed = sum(
            item["decision"] == "accept"
            for seed in (0, 1, 2)
            for item in _scams(run_screening("blue_mixed_v1", "red_mimic_outside_v1", seed=seed))
        )
        self.assertGreater(passed, 0)


if __name__ == "__main__":
    unittest.main()
