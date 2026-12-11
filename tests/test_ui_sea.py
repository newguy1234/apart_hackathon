"""The world map's sea lanes stay at sea. Stdlib only: no Mesa or Solara needed."""

import itertools
import unittest

from northline_ui import sea


def _in_a_passage(lon: float, lat: float) -> bool:
    """Whether a point lies on a canal or strait, which the coarse coastline draws as land."""
    for a, b, _name in sea.PASSAGES:
        (lon_a, lat_a), (lon_b, lat_b) = sea.WAYPOINTS[a], sea.WAYPOINTS[b]
        span = (lon_b - lon_a) ** 2 + (lat_b - lat_a) ** 2
        t = 0.0 if not span else max(0.0, min(1.0, ((lon - lon_a) * (lon_b - lon_a) + (lat - lat_a) * (lat_b - lat_a)) / span))
        if (lon - lon_a - t * (lon_b - lon_a)) ** 2 + (lat - lat_a - t * (lat_b - lat_a)) ** 2 < 0.25:
            return True
    return False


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

    def test_the_chart_has_at_least_thirty_ports_and_every_one_has_an_approach(self):
        self.assertGreaterEqual(len(sea.PORTS), 30)
        self.assertEqual(set(sea.FEEDERS), set(sea.PORTS))

    def test_background_traffic_stays_at_sea_and_uses_real_ports(self):
        for hour in range(0, 336, 12):
            for ship in sea.traffic(hour):
                with self.subTest(hour=hour, vessel=ship["vessel"]):
                    self.assertIn(ship["origin"], sea.PORTS)
                    self.assertIn(ship["dest"], sea.PORTS)
                    near_port = min(
                        abs(ship["lon"] - lon) + abs(ship["lat"] - lat) for lon, lat in sea.PORTS.values()
                    ) < 3
                    if not near_port and not _in_a_passage(ship["lon"], ship["lat"]):
                        self.assertFalse(sea.on_land(ship["lon"], ship["lat"]))

    def test_land_points_are_found(self):
        self.assertTrue(sea.on_land(20.0, 0.0))  # Central Africa.
        self.assertFalse(sea.on_land(-30.0, 0.0))  # Mid-Atlantic.


if __name__ == "__main__":
    unittest.main()
