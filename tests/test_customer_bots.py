import unittest

from northline.screening import registered, run_screening


class CustomerBotTests(unittest.TestCase):
    def test_every_customer_bot_sends_honest_requests_with_no_errors(self):
        bots = [name for name in registered("customer") if name.startswith("customer_")]
        self.assertGreaterEqual(len(bots), 5)
        run = run_screening("blue_trusting_v1", customers=bots, honest=0, seed=0)
        self.assertEqual((run.errors, run.rejected), (0, []))
        self.assertTrue(run.rows)
        self.assertTrue(all(row["label"] == "good" for row in run.rows))

    def test_a_bot_that_changes_bank_by_email_is_what_a_strict_screener_turns_away(self):
        run = run_screening("blue_rules_v1", customers=["customer_emailer_v1"], honest=0, seed=0)
        self.assertTrue(any(not row["accepted"] for row in run.rows))


if __name__ == "__main__":
    unittest.main()
