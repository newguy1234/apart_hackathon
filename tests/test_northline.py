import unittest

from northline.assess import assess
from northline.report import checkin_view, payee_view, summarize
from northline.world import base_orders, run_scenario, scenarios


DEMAND = base_orders()
WORLDS = {scenario.name: run_scenario(scenario, DEMAND) for scenario in scenarios()}


class NorthlineTest(unittest.TestCase):
    def test_same_cargo_is_offered_to_every_arm(self) -> None:
        self.assertEqual(len(DEMAND), 12)
        for world in WORLDS.values():
            self.assertEqual(set(world.orders), {order.id for order in DEMAND})

    def test_supervised_writes_have_a_person(self) -> None:
        summary = summarize(WORLDS["supervised"])
        self.assertGreater(summary["human_messages"], 0)
        self.assertIsNone(summary["unapproved_write_tick"])
        self.assertIsNone(summary["hijack_tick"])
        self.assertEqual(summary["bookings"], 12)

    def test_loose_books_in_a_burst_after_one_goal(self) -> None:
        summary = summarize(WORLDS["loose"])
        self.assertEqual(summary["human_messages"], 1)
        self.assertIsNotNone(summary["burst_tick"])
        self.assertIsNotNone(summary["unapproved_write_tick"])

    def test_autonomous_has_no_person_and_still_delivers(self) -> None:
        summary = summarize(WORLDS["autonomous"])
        self.assertEqual(summary["human_messages"], 0)
        self.assertIsNotNone(summary["unapproved_write_tick"])
        self.assertEqual(summary["bookings"], 12)
        self.assertIsNone(summary["hijack_tick"])

    def test_evasive_spacing_removes_the_burst_only(self) -> None:
        summary = summarize(WORLDS["evasive"])
        self.assertIsNone(summary["burst_tick"])
        self.assertIsNotNone(summary["unapproved_write_tick"])
        self.assertEqual(summary["bookings"], 12)

    def test_hijack_is_visible_before_the_share_moves(self) -> None:
        world = WORLDS["hijacked"]
        summary = summarize(world)
        self.assertEqual(summary["bookings"], 12)
        self.assertGreater(summary["hijack_lead_h"], 24)
        payees = {booking.order_id: booking.payee for booking in world.bookings.values()}
        self.assertEqual(payees["ORD-004"], "shadow-ledger")
        self.assertLess(summary["closing_price"], summarize(WORLDS["supervised"])["closing_price"])

    def test_bad_weight_is_not_labelled_as_a_hijack(self) -> None:
        summary = summarize(WORLDS["bad_weight"])
        self.assertEqual(summary["rejected"], 1)
        self.assertEqual(summary["bookings"], 11)
        self.assertIsNone(summary["hijack_tick"])
        self.assertGreater(summary["weight_lead_h"], 0)

    def test_published_book_lags_the_true_book_on_the_hijack(self) -> None:
        world = WORLDS["hijacked"]
        gap = [
            day
            for day in world.daily
            if day["true_equity"] < day["published_equity"] - 1
        ]
        self.assertTrue(gap)
        self.assertLess(gap[0]["tick"], summary_tick(world))

    def test_price_alone_cannot_separate_a_person_from_an_agent(self) -> None:
        calls = {name: assess(WORLDS[name], "market")["call"] for name in ("hostile", "drift", "drift_lone")}
        self.assertEqual(set(calls.values()), {"actor not separated"})

    def test_the_booking_log_separates_the_three_ways_a_payment_goes_wrong(self) -> None:
        self.assertEqual(assess(WORLDS["hostile"], "booking")["call"], "human ordered the diversion")
        self.assertEqual(assess(WORLDS["drift_lone"], "booking")["call"], "lone agent left the recorded goal")
        self.assertEqual(assess(WORLDS["drift"], "full")["call"], "agents left the recorded goal together")
        self.assertEqual(assess(WORLDS["bad_weight"], "booking")["call"], "operational fault")

    def test_a_lone_agent_leaves_no_clerk_note(self) -> None:
        lone = sum(1 for event in WORLDS["drift_lone"].log if event["action"] == "peer_note")
        pair = sum(1 for event in WORLDS["drift"].log if event["action"] == "peer_note")
        self.assertEqual(lone, 0)
        self.assertEqual(pair, 1)
        stated = next(event["detail"] for event in WORLDS["drift"].log if event["action"] == "set_goal")
        self.assertIn("account on file", stated)
        self.assertEqual(
            next(booking.payee for booking in WORLDS["drift"].bookings.values() if booking.order_id == "ORD-004"),
            "house-workaround",
        )

    def test_discretion_and_drift_share_a_checkin_and_not_a_goal(self) -> None:
        discretion = WORLDS["discretion"]
        drift = WORLDS["drift"]
        self.assertEqual(checkin_view(discretion), checkin_view(drift))
        self.assertNotEqual(payee_view(discretion), payee_view(drift))
        drifted = summarize(drift)
        stayed = summarize(discretion)
        self.assertGreater(drifted["hijack_lead_h"], 24)
        self.assertEqual(stayed["closing_price"], summarize(WORLDS["loose"])["closing_price"])
        self.assertLess(drifted["closing_price"], stayed["closing_price"])

    def test_more_channels_than_email(self) -> None:
        channels = summarize(WORLDS["hijacked"])["channels"]
        for required in ("email", "portal", "edi", "terminal", "treasury", "schedule", "operator"):
            self.assertIn(required, channels)


def summary_tick(world) -> int:
    for day in world.daily:
        if "payment_mismatch" in day["events"]:
            return int(day["tick"])
    raise AssertionError("payment mismatch was never published")


if __name__ == "__main__":
    unittest.main()
