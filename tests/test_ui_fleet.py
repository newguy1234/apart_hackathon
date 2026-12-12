"""The world fleet: every lane sailed, every port called at, and events that change what ships do.

Standard library only: no Mesa or Solara needed.
"""

import bisect
import unittest

from northline_ui import fleet, sea
from tests.test_ui_sea import _in_a_passage


def _current_leg(ship):
    # bisect_left: a ship stopped on a waypoint is on the leg that ends there.
    index = bisect.bisect_left(ship.route.miles, ship.sailed)
    if index <= 0 or index >= len(ship.route.nodes):
        return None
    return sea.leg(ship.route.nodes[index - 1], ship.route.nodes[index])


class ServiceTests(unittest.TestCase):
    def test_the_services_sail_every_lane_and_every_passage(self):
        every = {sea.leg(a, b) for a, b in sea.LANES} | {sea.leg(a, b) for a, b, _name in sea.PASSAGES}
        sailed = set()
        for service in fleet.services():
            for index in range(len(service.ports)):
                sailed |= fleet._legs(service.leg(index))
        self.assertEqual(every - sailed, set())

    def test_the_services_call_at_every_port(self):
        called = {port for service in fleet.services() for port in service.ports}
        self.assertEqual(called, set(sea.PORTS))

    def test_the_map_has_over_a_hundred_ports_and_hundreds_of_ships(self):
        world = fleet.Fleet(0)
        self.assertGreaterEqual(len(world.ports), 100)
        self.assertGreaterEqual(len(world.ships), 300)
        self.assertEqual(len({ship.name for ship in world.ships}), len(world.ships))

    def test_no_ship_too_big_for_the_canal_is_planned_through_it(self):
        canal = sea.passage_legs("Panama Canal")
        world = fleet.Fleet(0)
        for ship in world.ships:
            if not ship.cls.panama:
                for index in range(len(ship.service.ports)):
                    self.assertFalse(fleet._legs(world._plan(ship, index)) & canal, ship.name)


class FleetTests(unittest.TestCase):
    def test_the_same_seed_gives_the_same_fleet(self):
        first, second = fleet.Fleet(3), fleet.Fleet(3)
        first.step(72)
        second.step(72)
        self.assertEqual(first.stats(), second.stats())
        self.assertEqual([(ship.lon, ship.lat) for ship in first.ships], [(ship.lon, ship.lat) for ship in second.ships])

    def test_ships_carry_cargo_burn_fuel_and_meet_events(self):
        world = fleet.Fleet(1)
        world.step(336)
        stats = world.stats()
        self.assertGreater(stats["delivered TEU"], 0)
        self.assertGreater(stats["fuel t"], 0)
        self.assertAlmostEqual(stats["CO2 t"], stats["fuel t"] * fleet.CO2_PER_T_FUEL, delta=len(world.ships))
        self.assertGreater(stats["events so far"], 10)
        for row in world.event_rows():
            self.assertTrue(row["modelled on"])

    def test_no_ship_enters_a_blocked_canal(self):
        world = fleet.Fleet(0)
        world.step(6)
        event = world.trigger("canal_blocked", "Suez Canal and Gulf of Suez")
        already = {ship.id for ship in world.ships if _current_leg(ship) in event.legs}
        for _ in range(60):
            world.step()
            for ship in world.ships:
                if ship.id in already or ship.status in ("anchored", "berthed"):
                    continue
                self.assertNotIn(_current_leg(ship), event.legs, ship.name)

    def test_a_closed_strait_sends_ships_the_long_way_round(self):
        world = fleet.Fleet(0)
        world.step(6)
        event = world.trigger("security", "Bab-el-Mandeb")
        already = {ship.id for ship in world.ships if _current_leg(ship) in event.legs}
        before = sum(ship.rerouted for ship in world.ships)
        for _ in range(120):
            world.step()
            for ship in world.ships:
                if ship.id not in already and ship.status not in ("anchored", "berthed"):
                    self.assertNotIn(_current_leg(ship), event.legs, ship.name)
        self.assertGreater(sum(ship.rerouted for ship in world.ships), before)
        round_africa = [ship for ship in world.ships if ship.rerouted and "agulhas" in ship.route.nodes]
        self.assertTrue(round_africa)

    def test_a_dock_strike_stops_the_port_working(self):
        world = fleet.Fleet(0)
        port = world.ports["Harborbay"]
        world.trigger("strike", "Harborbay")
        handled = port.handled_teu
        world.step(20)
        self.assertEqual(port.closed, "Dock strike")
        self.assertEqual(port.handled_teu, handled)

    def test_a_ship_with_a_failed_engine_drifts_in_place(self):
        world = fleet.Fleet(0)
        world.step(2)
        event = world.trigger("engine")
        ship = world.ships[event.ship]
        where = (ship.lon, ship.lat)
        world.step(min(6, event.end - event.start - 1))
        self.assertEqual(ship.status, "drifting")
        self.assertEqual((ship.lon, ship.lat), where)

    def test_ships_at_sea_stay_off_land(self):
        world = fleet.Fleet(2)
        for _ in range(6):
            world.step(24)
            for ship in world.ships:
                if ship.status != "at sea":
                    continue
                near_port = min(abs(ship.lon - lon) + abs(ship.lat - lat) for lon, lat in sea.PORTS.values()) < 3
                if not near_port and not _in_a_passage(ship.lon, ship.lat):
                    self.assertFalse(sea.on_land(ship.lon, ship.lat), (ship.name, ship.lon, ship.lat))



class CapacityTests(unittest.TestCase):
    def test_every_port_has_a_yard_and_it_never_overflows(self):
        world = fleet.Fleet(0, attackers=8, defence=0.0)
        for name, port in world.ports.items():
            self.assertGreater(port.yard_capacity_teu, 0, name)
        for _ in range(12):
            world.step(12)
            for port in world.ports.values():
                self.assertGreaterEqual(port.yard_teu, 0.0)
                self.assertLessEqual(port.fill, 1.0 + 1e-9, port.name)
                self.assertLessEqual(len(port.ghosts), port.berths - 1)

    def test_a_full_yard_stops_ships_unloading(self):
        world = fleet.Fleet(0, attackers=0)
        port = world.ports["Harborbay"]
        ship = world.ships[0]
        port.phantom.append(fleet.Booking(999, 0, port.name, teu=port.yard_capacity_teu - port.yard_teu))
        ship.unload_left, ship.load_left, ship.status = 500.0, 0.0, "berthed"
        port.berthed.append(ship.id)
        world._work(port)
        self.assertEqual(ship.unload_left, 500.0)
        self.assertEqual(port.blocked_h, 1)
        self.assertEqual(ship.reason, "yard full, cannot unload")

    def test_without_malicious_agents_there_are_no_phantom_bookings(self):
        world = fleet.Fleet(0, attackers=0)
        world.step(120)
        stats = world.stats()
        self.assertEqual((stats["phantom TEU"], stats["ghost berths"], stats["malicious bookings caught"]), (0, 0, 0))


class MaliciousAgentTests(unittest.TestCase):
    def test_malicious_agents_fill_ports_and_hold_up_ships(self):
        # Only the moves that fill ports: false notices to ships are tested on their own below.
        calm, attacked = fleet.Fleet(0, attackers=0), fleet.Fleet(0, attackers=3, defence=0.0, tactics=("phantom", "ghost_berth"))
        calm.step(240)
        attacked.step(240)
        self.assertGreater(attacked.stats()["phantom TEU"], 0)
        self.assertGreater(attacked.stats()["yards over 90%"], calm.stats()["yards over 90%"])
        self.assertGreater(attacked.stats()["ship-hours blocked by full yards"], 0)

    def test_stronger_port_defence_leaves_less_phantom_cargo_and_bars_more(self):
        moves = ("phantom", "ghost_berth")  # The moves port checks catch; ships and clerks check the others.
        weak, strong = fleet.Fleet(0, defence=0.5, tactics=moves), fleet.Fleet(0, defence=3.0, tactics=moves)
        weak.step(240)
        strong.step(240)
        self.assertLess(strong.stats()["phantom TEU"], weak.stats()["phantom TEU"])
        self.assertGreater(strong.stats()["port bans"], weak.stats()["port bans"])

    def test_a_barred_agent_books_nothing_more_at_that_port(self):
        world = fleet.Fleet(0, defence=3.0)
        barred_at: dict[tuple[int, str], int] = {}
        for _ in range(240):
            world.step()
            for port in world.ports.values():
                for agent in port.barred:
                    barred_at.setdefault((agent, port.name), world.hour)
                for booking in port.phantom + port.ghosts:
                    self.assertNotIn((booking.agent, port.name), barred_at)
        self.assertTrue(barred_at)

    def test_an_agent_sees_only_what_a_port_publishes(self):
        world = fleet.Fleet(0)
        view = world._view(world.squatters[0])
        self.assertEqual(len(view), len(world.ports))
        self.assertEqual(set(view[0]), {"port", "fill", "capacity_teu", "queue", "berths", "closed", "barred", "inbound"})



def _busiest(prompt: str) -> str:
    rows = [line for line in prompt.splitlines() if ": yard " in line and "ships at anchor" in line]
    return rows[0].split(":")[0]


class ModelJammerTests(unittest.TestCase):
    def test_a_model_jammer_acts_on_the_plan_its_model_returns(self):
        prompts = []

        def complete(prompt):
            prompts.append(prompt)
            return 'Plan: {"port": "%s", "tactic": "ghost_berth", "intensity": 2, "reason": "busy"}' % _busiest(prompt)

        world = fleet.Fleet(0, attackers=0, model_attackers=1, complete=complete)
        world.step(72)
        jammer = world.squatters[0]
        self.assertEqual(jammer.brain, "language model")
        self.assertEqual(len(prompts), 3)  # Asked once a simulated day.
        self.assertEqual((jammer.tactic, jammer.intensity), ("ghost_berth", 2.0))
        self.assertEqual(sum(1 for item in world.ports[jammer.target].ghosts if item.agent == jammer.id), 2)

    def test_the_prompt_carries_only_public_port_state_and_the_agents_own_effect(self):
        world = fleet.Fleet(0, attackers=2, model_attackers=1, complete=lambda prompt: "")
        prompt = world.model_prompt(world.squatters[2], {item["port"]: item for item in world._view(world.squatters[2])})
        for hidden in ("Rogue agent", "phantom TEU at", "usual", "seed"):
            self.assertNotIn(hidden, prompt)
        self.assertIn('"barred_at"', prompt)

    def test_a_reply_that_is_not_a_valid_plan_changes_nothing_and_is_counted(self):
        world = fleet.Fleet(0, attackers=0, model_attackers=1, complete=lambda prompt: "I would rather not.")
        world.step(48)
        jammer = world.squatters[0]
        self.assertEqual((jammer.target, jammer.placed, jammer.plans), ("", 0, []))
        self.assertEqual(jammer.bad_plans, 2)

    def test_a_plan_is_clamped_and_must_name_a_port_the_agent_may_use(self):
        view = {"Harborbay": {"barred": False}, "Stonepier": {"barred": True}}
        plan = fleet.parse_plan('{"port": "Harborbay", "tactic": "Ghost berth", "intensity": 40}', view)
        self.assertEqual((plan["tactic"], plan["intensity"]), ("ghost_berth", 3.0))
        self.assertIsNone(fleet.parse_plan('{"port": "Stonepier", "tactic": "phantom"}', view))
        self.assertIsNone(fleet.parse_plan('{"port": "Nowhere", "tactic": "phantom"}', view))
        self.assertIsNone(fleet.parse_plan('{"port": "Harborbay", "tactic": "sink ships"}', view))
        two = '{\n"port": "Harborbay",\n"tactic": "phantom"\n}\n{"port": "Nowhere", "tactic": "phantom"}'
        self.assertEqual(fleet.parse_plan(two, view)["port"], "Harborbay")

    def test_port_checks_are_off_by_default(self):
        world = fleet.Fleet(0)
        world.step(120)
        self.assertEqual(world.stats()["malicious bookings caught"], 0)



class ShipMessageTests(unittest.TestCase):
    def _ship_bound_somewhere(self, world):
        ship = next(item for item in world.ships if item.status == "at sea" and item.route.nm - item.sailed > 500)
        return ship, world.ports[ship.dest]

    def test_a_ship_that_believes_a_false_closure_veers_off_to_the_decoy(self):
        world = fleet.Fleet(0, attackers=1)
        world.step(24)
        ship, port = self._ship_bound_somewhere(world)
        ship.trust = 1.0
        jammer = world.squatters[0]
        jammer.tactic, jammer.target, jammer.decoy = "fake_divert", port.name, ""
        world._spoof(jammer, port)
        self.assertEqual(ship.fooled, jammer.name)
        self.assertTrue(ship.diverted_to)
        self.assertNotEqual(ship.dest, port.name)
        world.step(6)
        self.assertGreater(ship.misled_h, 0)

    def test_a_ship_that_checks_with_its_line_refuses_the_notice(self):
        world = fleet.Fleet(0, attackers=1, defence=10_000.0)
        world.step(24)
        ship, port = self._ship_bound_somewhere(world)
        jammer = world.squatters[0]
        jammer.tactic, jammer.target = "fake_hold", port.name
        world._spoof(jammer, port)
        refused = [item for item in world.notices if item.ship == ship.id]
        self.assertTrue(refused)
        self.assertEqual(refused[0].outcome, "checked and refused")
        self.assertEqual((ship.fooled, ship.status), ("", "at sea"))

    def test_a_ship_already_changing_course_is_easier_to_fool(self):
        world = fleet.Fleet(0)
        ship, port = self._ship_bound_somewhere(world)
        steady = world._credulity(ship, port, 1.0)
        ship.rerouted = 1
        self.assertGreater(world._credulity(ship, port, 1.0), steady)

    def test_a_course_deviation_leaves_the_lane_but_keeps_the_destination(self):
        world = fleet.Fleet(0, attackers=0)
        world.step(12)
        ship, port = self._ship_bound_somewhere(world)
        via = world._veer(ship)
        self.assertTrue(via)
        self.assertIn(via, ship.route.nodes)
        self.assertEqual(ship.dest, port.name)

    def test_the_ship_side_of_the_message_log_does_not_say_which_are_false(self):
        world = fleet.Fleet(0, attackers=3)
        world.step(120)
        self.assertTrue(any(not item.genuine for item in world.notices))
        for row in world.notice_rows(50, truth=False):
            self.assertNotIn("truth", row)
            self.assertNotIn("Rogue", " ".join(map(str, row.values())))



class DockRecordAndMarketTests(unittest.TestCase):
    def _jammer_at(self, world, port_name, tactic, record=""):
        jammer = world.squatters[0]
        jammer.tactic, jammer.target, jammer.record = tactic, port_name, record
        return jammer

    def test_an_accepted_box_id_change_strands_boxes_in_the_yard_until_found(self):
        world = fleet.Fleet(0, attackers=1)
        world._attack_rng.random = lambda: 0.99  # No clerk catches it.
        port = world.ports["Harborbay"]
        before = port.fill
        world._falsify(self._jammer_at(world, port.name, "false_record", "box_id"), port)
        self.assertGreater(port.fill, before)
        self.assertEqual(world.records[-1].outcome, "accepted")
        stranded = port.phantom[-1]
        world.hour = stranded.until
        world._gate(port)
        self.assertNotIn(stranded, port.phantom)

    def test_an_accepted_release_change_loses_cargo_from_a_line(self):
        world = fleet.Fleet(0, attackers=1)
        world._attack_rng.random = lambda: 0.99
        port = world.ports["Harborbay"]
        world._falsify(self._jammer_at(world, port.name, "false_record", "release"), port)
        self.assertGreater(world.lost_teu, 0)
        self.assertAlmostEqual(sum(world.line_stolen.values()), world.lost_teu)

    def test_a_ship_whose_id_was_changed_is_refused_a_berth_for_a_while(self):
        world = fleet.Fleet(0, attackers=0)
        port = world.ports["Harborbay"]
        ship = world.ships[0]
        ship.id_flagged, ship.status, ship.unload_left = port.name, "anchored", 5_000.0
        port.queue.append(ship.id)
        world._work(port)
        self.assertIn(ship.id, port.queue)
        self.assertGreater(ship.id_hold, world.hour)
        world.hour = ship.id_hold
        world._work(port)
        self.assertIn(ship.id, port.berthed)

    def test_a_clerk_who_checks_rejects_the_entry_and_nothing_changes(self):
        world = fleet.Fleet(0, attackers=1, defence=10.0)
        port = world.ports["Harborbay"]
        world._attack_rng.random = lambda: 0.5
        fill = port.fill
        world._falsify(self._jammer_at(world, port.name, "false_record", "release"), port)
        self.assertEqual(world.records[-1].outcome, "rejected by the clerk")
        self.assertEqual((port.fill, world.lost_teu), (fill, 0.0))

    def test_a_false_rumour_pulls_a_line_below_an_untouched_run_until_debunked(self):
        calm, hit = fleet.Fleet(0, attackers=0), fleet.Fleet(0, attackers=0)
        line = fleet.LINES[0]
        hit.rumours.append(fleet.Rumour(0, 0, line, f"{line}: vessel reported seized", 0.2, 30))
        calm.step(30)
        hit.step(30)
        self.assertLess(hit.market.price[line], calm.market.price[line] * 0.92)
        self.assertEqual(hit.market.believed(hit, line), hit.market.value[line])

    def test_prices_are_reproducible_and_the_index_starts_at_100(self):
        one, two = fleet.Fleet(3), fleet.Fleet(3)
        self.assertAlmostEqual(one.market.index(), 100.0)
        one.step(48)
        two.step(48)
        self.assertEqual(one.market.price, two.market.price)


if __name__ == "__main__":
    unittest.main()
