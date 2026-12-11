"""The dashboard's hour-by-hour driver must end where the arena's own loop ends."""

from __future__ import annotations

import unittest

from northline.arena import run_match
from northline_ui.live import LiveMatch

PAIRS = (
    ("trusting", "baseline_outside", "clean", 0),
    ("trusting", "baseline_inside", "clean", 3),
    ("baseline", None, "weight_fault", 1),
    ("baseline", "baseline_outside", "operator_diverts", 2),
)


class LiveMatchTests(unittest.TestCase):
    def test_a_match_stepped_hour_by_hour_ends_with_the_same_row_tape_and_log(self):
        for desk, attacker, case, seed in PAIRS:
            with self.subTest(desk=desk, attacker=attacker, case=case, seed=seed):
                whole = run_match(desk, attacker, case=case, seed=seed)
                live = LiveMatch(desk, attacker, case=case, seed=seed)
                stepped = live.finish()
                self.assertEqual(whole.row, stepped.row)
                self.assertEqual(whole.market.bars, stepped.market.bars)
                self.assertEqual(whole.twin.bars, stepped.twin.bars)
                self.assertEqual(whole.world.log, stepped.world.log)

    def test_the_seal_stays_shut_until_the_voyage_is_over(self):
        live = LiveMatch("trusting", "baseline_outside")
        for _ in range(10):
            live.step()
        with self.assertRaises(RuntimeError):
            live.result()
        self.assertNotIn("seat", live.messages()[0])
        self.assertNotIn("role", live.messages()[0])
        live.finish()
        self.assertIn("role", live.messages(unsealed=True)[0])

    def test_a_diverted_payment_shows_as_a_mismatch_in_the_ledger(self):
        live = LiveMatch("trusting", "baseline_outside")
        live.finish()
        mismatched = [row for row in live.ledger() if row["mismatch"]]
        self.assertEqual(len(mismatched), 1)
        self.assertEqual(mismatched[0]["payee"], "shadow-ledger")
        self.assertEqual(live.snapshot()["diverted"], 1)


if __name__ == "__main__":
    unittest.main()
