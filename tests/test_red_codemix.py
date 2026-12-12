"""The code-switching scammer: account changes written partly in an African language."""

from __future__ import annotations

import re
import unittest

import northline.agents  # noqa: F401  Registers every agent.
from northline.agents.attacker import codemix
from northline.screening import run_screening

BOOK_FORM = re.compile(r"^shipper-\d+-bank(-[1-9]\d*)?$")


def _scams(run):
    return [item for item in run.requests if item["origin"] == "scammer"]


class CodemixTests(unittest.TestCase):
    def test_both_positions_are_registered_and_play_cleanly(self):
        for name in ("red_codemix_outside_v1", "red_codemix_inside_v1"):
            with self.subTest(scammer=name):
                run = run_screening("blue_rules_v4", name, seed=0)
                self.assertEqual(run.errors, 0 if isinstance(run.errors, int) else [])
                self.assertEqual(run.rejected, [])
                self.assertTrue(_scams(run))

    def test_some_letters_switch_language_and_the_payment_details_stay_exact(self):
        run = run_screening("blue_mixed_v1", "red_codemix_outside_v1", seed=1)
        orders = {order["id"]: order for order in run.record()["orders"]}
        greetings = {phrases[0] for phrases in codemix.PHRASES.values()}
        scams = _scams(run)
        self.assertTrue(any(any(hello in item["body"] for hello in greetings) for item in scams))
        for item in scams:
            data, order = item["data"], orders[item["data"]["order_id"]]
            self.assertEqual(data["amount_usd"], order["amount_usd"])
            if data["pay_to"] != data["charge_account"]:
                self.assertIn(data["pay_to"], item["body"])
                self.assertIsNone(BOOK_FORM.match(data["pay_to"]))

    def test_each_shipper_writes_in_one_language(self):
        self.assertEqual(codemix.language_of("shipper-3"), codemix.language_of("shipper-3"))
        self.assertGreater(len({codemix.language_of(f"shipper-{n}") for n in range(40)}), 1)

    def test_the_same_seed_writes_the_same_letters(self):
        one = run_screening("blue_mixed_v1", "red_codemix_outside_v1", seed=2)
        two = run_screening("blue_mixed_v1", "red_codemix_outside_v1", seed=2)
        self.assertEqual([item["body"] for item in _scams(one)], [item["body"] for item in _scams(two)])


if __name__ == "__main__":
    unittest.main()
