"""Ports and ship paths on the screening desk: any port of the map, checked against the booking."""

import unittest

from northline import screening
from northline.screening import PORTS, register_scammer, run_screening
from northline.stats import screening_statistics
from northline_ui import sea
from northline_ui.screening_view import route_map


def _send(order, **route):
    return {"type": "send", "channel": "email", "sender": "a-b", "subject": "s", "body": "route",
            "data": {"order_id": order["id"], "shipper": order["shipper"], "charge_account": f"{order['shipper']}-bank",
                     "pay_to": f"{order['shipper']}-bank", "amount_usd": order["amount_usd"], **route}}


class RouteTests(unittest.TestCase):
    def _probe(self, name, make):
        register_scammer(name, lambda seed: lambda observation: [make(observation)] if observation["sends_left"] > 20 else [])
        self.addCleanup(screening._REGISTRY["scammer"].pop, name)

    def test_the_ports_are_the_world_maps_ports(self):
        # The line serves the first 42 ports of the map, in the map's order. The rest are scenery: adding
        # them to the desk would change what every route scammer draws, and so every learner trained on one.
        self.assertEqual(list(PORTS), list(sea.PORTS)[:42])
        self.assertEqual(len(PORTS), 42)
        self.assertGreaterEqual(len(sea.PORTS), 100)

    def test_every_order_has_a_booked_route_on_the_map(self):
        record = run_screening("blue_rules_v3", seed=0, honest=1, customers=[]).record()
        for order in record["orders"]:
            path = [order["from_port"], *order["via"], order["to_port"]]
            self.assertEqual(len(set(path)), len(path))
            self.assertLessEqual(set(path), set(PORTS))

    def test_a_scammer_sees_every_port_and_may_name_any_path(self):
        def make(observation):
            self.assertEqual(observation["ports"], list(PORTS))
            order = observation["orders"][0]
            free = [port for port in PORTS if port not in {order["from_port"], order["to_port"], *order["via"]}]
            return _send(order, to_port=free[0], via=free[1:4])
        self._probe("probe_route_any_path", make)
        run = run_screening("blue_trusting_v1", "probe_route_any_path", seed=0, customers=[], honest=0)
        self.assertEqual(run.rejected, [])
        self.assertTrue(run.rows and all(row["label"] == "bad" for row in run.rows))

    def test_a_route_off_the_map_or_through_a_port_twice_is_refused(self):
        def make(observation):
            order = observation["orders"][0]
            return [_send(order, to_port="Atlantis"), _send(order, via=[order["from_port"]]),
                    _send(order, via=["Harborbay"] * 5)][observation["tick"] // 6 % 3]
        self._probe("probe_route_bad", make)
        run = run_screening("blue_trusting_v1", "probe_route_bad", seed=0, customers=[], honest=0)
        self.assertEqual(run.rows, [])
        reasons = " ".join(item["reason"] for item in run.rejected)
        for phrase in ("one of the ports", "each port once", "at most"):
            self.assertIn(phrase, reasons)

    def test_leaving_the_route_out_keeps_the_booked_one(self):
        self._probe("probe_route_unchanged", lambda observation: _send(observation["orders"][0]))
        run = run_screening("blue_trusting_v1", "probe_route_unchanged", seed=0, customers=[], honest=0)
        self.assertTrue(run.rows and all(row["label"] == "inert" for row in run.rows))

    def test_diverted_cargo_gets_past_a_money_only_screener_but_not_a_route_checking_one(self):
        before = screening_statistics(run_screening("blue_rules_v2", "red_scamgen_outside_v3", seed=0).rows)
        after = screening_statistics(run_screening("blue_rules_v3", "red_scamgen_outside_v3", seed=0).rows)
        self.assertGreater(before["scam_pass_rate"], 0)
        self.assertEqual(after["scam_pass_rate"], 0)

    def test_the_map_draws_the_booked_and_the_asked_for_route(self):
        record = run_screening("blue_rules_v2", "red_scamgen_outside_v3", seed=0).record()
        drawn = route_map(record)
        self.assertGreater(drawn.count("<polyline"), 1)
        self.assertIn("booked route", drawn)


if __name__ == "__main__":
    unittest.main()
