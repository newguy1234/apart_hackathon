"""The world map's sea lanes stay at sea. Stdlib only: no Mesa or Solara needed."""

import itertools
import unittest

from northline_ui import sea


class SeaTest(unittest.TestCase):
    def test_no_open_sea_lane_crosses_land(self):
        for a, b in sea.LANES:
            with self.subTest(leg=(a, b)):
                self.assertIsNone(sea.leg_on_land(sea.WAYPOINTS[a], sea.WAYPOINTS[b]))

    def test_no_waypoint_is_on_land(self):
        for name, (lon, lat) in sea.WAYPOINTS.items():
            with self.subTest(waypoint=name):
                self.assertFalse(sea.on_land(lon, lat))

    def test_every_port_reaches_every_other(self):
        for origin, dest in itertools.permutations(sea.PORTS, 2):
            found = sea.route(origin, dest)
            self.assertEqual(found.points[0], sea.PORTS[origin])
            self.assertGreater(found.nm, 0)

    def test_the_arena_lane_is_real_length(self):
        there, back = sea.route("Harborbay", "Capehaven"), sea.route("Capehaven", "Harborbay")
        self.assertAlmostEqual(there.nm, back.nm, places=3)
        self.assertTrue(5500 < there.nm < 7500)

    def test_a_ship_mid_voyage_is_at_sea(self):
        lane = sea.route("Harborbay", "Capehaven")
        for step in range(1, 20):
            lon, lat, _heading = lane.position(step / 20)
            with self.subTest(fraction=step / 20):
                self.assertFalse(sea.on_land(lon, lat))

    def test_land_points_are_found(self):
        self.assertTrue(sea.on_land(20.0, 0.0))  # Central Africa.
        self.assertFalse(sea.on_land(-30.0, 0.0))  # Mid-Atlantic.


if __name__ == "__main__":
    unittest.main()
