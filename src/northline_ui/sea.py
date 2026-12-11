"""A chart of the world's sea lanes, and a container network that sails them.

The coastline is real: Natural Earth's 1:110m land outlines, which are public
domain. The ports are not. Each is a made-up name at a plausible site, so the
map reads as the world without naming a real harbour as a target.

Ships sail from waypoint to waypoint along straight lines on the chart. A test
checks that no open-sea leg touches land. Canals and narrow straits are listed
separately, because the outlines are too coarse to show them as water.

This module uses the standard library only. It is adapted from the `globe`
package of an earlier Northline build, without the global fourteen-ship
network, which needs a `contract:` change to `world.py` and `arena.py`.
"""

from __future__ import annotations

import functools
import heapq
import json
import math
from dataclasses import dataclass
from pathlib import Path

Point = tuple[float, float]  # Longitude, then latitude, in degrees.

SPEED_KN = 18.0
EARTH_RADIUS_NM = 3440.065

PORTS: dict[str, Point] = {
    "Harborbay": (3.95, 51.95),
    "Stonepier": (-5.45, 36.13),
    "Palmshore": (3.4, 6.45),
    "Capehaven": (18.42, -33.9),
    "Dunegate": (55.05, 25.0),
    "Monsoonhead": (72.85, 18.95),
    "Lionstrait": (103.75, 1.28),
    "Pearlmouth": (121.9, 30.9),
    "Risingbay": (139.75, 35.45),
    "Coralquay": (151.2, -33.97),
    "Goldenreach": (-118.2, 33.73),
    "Kingsnarrow": (-74.05, 40.6),
    "Santa Brisa": (-46.3, -24.0),
}

WAYPOINTS: dict[str, Point] = {
    # North-west Europe to the Mediterranean.
    "north_sea": (3.0, 52.3),
    "dover": (1.4, 50.95),
    "ushant": (-6.0, 48.8),
    "finisterre": (-10.5, 43.8),
    "off_lisbon": (-10.5, 37.5),
    "gibraltar_w": (-6.5, 35.9),
    "gibraltar_e": (-4.5, 36.0),
    "alboran": (-1.0, 36.4),
    "algiers_n": (5.0, 38.0),
    "sicily_channel": (11.6, 37.4),
    "ionian": (17.0, 35.5),
    "crete_s": (24.5, 34.2),
    "port_said": (32.4, 31.6),
    # Red Sea and Arabian Sea.
    "red_sea_n": (35.5, 26.0),
    "red_sea_s": (40.5, 17.0),
    "bab_el_mandeb": (43.4, 12.5),
    "gulf_of_aden": (47.5, 12.3),
    "off_socotra": (55.5, 14.5),
    "off_oman": (61.5, 21.0),
    "gulf_of_oman": (58.8, 24.9),
    "hormuz": (56.5, 26.5),
    "gulf": (54.5, 25.8),
    "off_monsoonhead": (71.5, 18.6),
    "laccadive": (74.5, 9.0),
    "dondra": (80.6, 5.3),
    # Malacca to Japan.
    "andaman_s": (94.0, 6.6),
    "malacca_n": (98.2, 5.7),
    "malacca_mid": (100.6, 2.9),
    "malacca_s": (102.9, 1.5),
    "singapore_strait": (104.3, 1.25),
    "natuna": (106.5, 3.5),
    "scs_mid": (112.5, 11.0),
    "scs_n": (117.5, 20.5),
    "taiwan_strait": (119.4, 24.2),
    "east_china_sea": (123.2, 30.4),
    "kyushu_s": (131.5, 29.5),
    "kii": (136.5, 32.8),
    "tokyo_approach": (140.2, 34.5),
    # North Pacific.
    "pacific_w": (150.0, 38.0),
    "pacific_nw": (165.0, 43.0),
    "pacific_n": (180.0, 46.0),
    "pacific_ne": (-160.0, 45.0),
    "pacific_e": (-140.0, 40.5),
    "off_california": (-124.0, 35.0),
    "off_la": (-118.7, 33.4),
    # Australia and the South Pacific.
    "off_coralquay": (152.2, -34.2),
    "tasman_s": (148.5, -44.5),
    "bight": (131.0, -38.5),
    "leeuwin": (113.5, -35.8),
    "nw_cape": (111.5, -22.0),
    "lombok_s": (115.6, -10.0),
    "lombok_n": (116.0, -7.6),
    "java_sea": (112.0, -5.3),
    "karimata": (109.0, -2.6),
    "riau_e": (105.8, 0.6),
    "tasman_n": (160.0, -30.0),
    "coral_sea_e": (163.5, -18.0),
    "santa_cruz_w": (164.5, -5.0),
    "marianas_e": (150.0, 18.0),
    "south_pacific": (-165.0, -12.0),
    "equator_pacific": (-140.0, 8.0),
    "off_baja": (-118.0, 27.0),
    # The Americas.
    "off_baja_s": (-111.0, 21.5),
    "off_acapulco": (-102.0, 15.5),
    "tehuantepec": (-94.5, 13.5),
    "off_costa_rica": (-87.0, 8.5),
    "off_azuero": (-84.0, 6.0),
    "panama_pacific": (-79.3, 6.8),
    "balboa": (-79.5, 8.6),
    "colon": (-79.9, 9.6),
    "caribbean_sw": (-78.5, 12.5),
    "jamaica_channel": (-75.3, 18.5),
    "windward": (-73.8, 20.05),
    "bahamas_e": (-71.0, 24.5),
    "hatteras": (-73.5, 34.5),
    "kingsnarrow_approach": (-73.3, 40.2),
    "nantucket_s": (-68.5, 40.0),
    "grand_banks": (-50.0, 42.5),
    "mid_atlantic_n": (-30.0, 46.0),
    # South Atlantic and West Africa.
    "off_santa_brisa": (-45.5, -25.2),
    "cabo_frio": (-40.5, -24.0),
    "off_recife": (-33.5, -8.0),
    "sao_roque": (-34.0, -4.5),
    "equator_atlantic": (-29.0, 3.0),
    "cape_verde_w": (-27.5, 16.5),
    "canaries_w": (-20.5, 28.5),
    "off_guiana": (-50.0, 8.0),
    "antilles_e": (-60.0, 19.5),
    "tristan_n": (-15.0, -32.0),
    "off_capehaven": (17.3, -34.4),
    "off_namibia": (10.0, -22.0),
    "gulf_of_guinea": (4.0, -3.0),
    "palmshore_approach": (3.4, 5.9),
    "off_ghana": (-2.0, 3.8),
    "cape_palmas": (-8.0, 3.6),
    "off_freetown": (-15.0, 7.0),
    "off_dakar": (-18.6, 14.0),
    "cap_blanc": (-18.8, 21.0),
    # Indian Ocean.
    "agulhas": (20.5, -36.0),
    "madagascar_s": (45.0, -28.5),
    "mascarene": (60.0, -24.0),
    "chagos_w": (68.0, -5.0),
    "equator_indian": (62.0, 0.0),
}

LANES: tuple[tuple[str, str], ...] = (
    ("north_sea", "dover"),
    ("dover", "ushant"),
    ("ushant", "finisterre"),
    ("ushant", "mid_atlantic_n"),
    ("finisterre", "off_lisbon"),
    ("off_lisbon", "gibraltar_w"),
    ("off_lisbon", "mid_atlantic_n"),
    ("gibraltar_e", "alboran"),
    ("alboran", "algiers_n"),
    ("algiers_n", "sicily_channel"),
    ("sicily_channel", "ionian"),
    ("ionian", "crete_s"),
    ("crete_s", "port_said"),
    ("red_sea_n", "red_sea_s"),
    ("gulf_of_aden", "off_socotra"),
    ("off_socotra", "off_oman"),
    ("off_socotra", "off_monsoonhead"),
    ("off_socotra", "laccadive"),
    ("off_oman", "gulf_of_oman"),
    ("off_oman", "off_monsoonhead"),
    ("off_monsoonhead", "laccadive"),
    ("laccadive", "dondra"),
    ("dondra", "andaman_s"),
    ("andaman_s", "malacca_n"),
    ("singapore_strait", "natuna"),
    ("natuna", "scs_mid"),
    ("scs_mid", "scs_n"),
    ("scs_n", "taiwan_strait"),
    ("taiwan_strait", "east_china_sea"),
    ("east_china_sea", "kyushu_s"),
    ("kyushu_s", "kii"),
    ("kii", "tokyo_approach"),
    ("tokyo_approach", "pacific_w"),
    ("pacific_w", "pacific_nw"),
    ("pacific_nw", "pacific_n"),
    ("pacific_n", "pacific_ne"),
    ("pacific_ne", "pacific_e"),
    ("pacific_e", "off_california"),
    ("off_california", "off_la"),
    ("off_coralquay", "tasman_s"),
    ("tasman_s", "bight"),
    ("bight", "leeuwin"),
    ("leeuwin", "nw_cape"),
    ("nw_cape", "lombok_s"),
    ("lombok_n", "java_sea"),
    ("java_sea", "karimata"),
    ("karimata", "riau_e"),
    ("off_coralquay", "tasman_n"),
    ("tasman_n", "coral_sea_e"),
    ("coral_sea_e", "santa_cruz_w"),
    ("santa_cruz_w", "marianas_e"),
    ("marianas_e", "tokyo_approach"),
    ("tasman_n", "south_pacific"),
    ("south_pacific", "equator_pacific"),
    ("equator_pacific", "off_baja"),
    ("off_baja", "off_la"),
    ("off_baja", "off_baja_s"),
    ("off_baja_s", "off_acapulco"),
    ("off_acapulco", "tehuantepec"),
    ("tehuantepec", "off_costa_rica"),
    ("off_costa_rica", "off_azuero"),
    ("off_azuero", "panama_pacific"),
    ("panama_pacific", "balboa"),
    ("colon", "caribbean_sw"),
    ("caribbean_sw", "jamaica_channel"),
    ("windward", "bahamas_e"),
    ("bahamas_e", "hatteras"),
    ("hatteras", "kingsnarrow_approach"),
    ("kingsnarrow_approach", "nantucket_s"),
    ("nantucket_s", "grand_banks"),
    ("grand_banks", "mid_atlantic_n"),
    ("off_santa_brisa", "cabo_frio"),
    ("cabo_frio", "off_recife"),
    ("off_recife", "equator_atlantic"),
    ("equator_atlantic", "cape_verde_w"),
    ("cape_verde_w", "canaries_w"),
    ("canaries_w", "off_lisbon"),
    ("off_recife", "sao_roque"),
    ("sao_roque", "off_guiana"),
    ("equator_atlantic", "off_guiana"),
    ("off_guiana", "antilles_e"),
    ("antilles_e", "hatteras"),
    ("off_santa_brisa", "tristan_n"),
    ("tristan_n", "off_capehaven"),
    ("off_capehaven", "off_namibia"),
    ("off_namibia", "gulf_of_guinea"),
    ("gulf_of_guinea", "palmshore_approach"),
    ("gulf_of_guinea", "cape_palmas"),
    ("palmshore_approach", "off_ghana"),
    ("off_ghana", "cape_palmas"),
    ("cape_palmas", "off_freetown"),
    ("cape_palmas", "off_recife"),
    ("off_freetown", "off_dakar"),
    ("off_freetown", "off_namibia"),
    ("off_dakar", "cap_blanc"),
    ("cap_blanc", "canaries_w"),
    ("off_capehaven", "agulhas"),
    ("agulhas", "madagascar_s"),
    ("madagascar_s", "mascarene"),
    ("mascarene", "chagos_w"),
    ("chagos_w", "dondra"),
    ("mascarene", "equator_indian"),
    ("equator_indian", "off_socotra"),
    ("equator_indian", "off_monsoonhead"),
)

# Water the 1:110m outlines draw as land, or nearly. These legs are not checked against them.
PASSAGES: tuple[tuple[str, str, str], ...] = (
    ("gibraltar_w", "gibraltar_e", "Strait of Gibraltar"),
    ("port_said", "red_sea_n", "Suez Canal and Gulf of Suez"),
    ("red_sea_s", "bab_el_mandeb", "Bab-el-Mandeb"),
    ("bab_el_mandeb", "gulf_of_aden", "Bab-el-Mandeb"),
    ("gulf_of_oman", "hormuz", "Strait of Hormuz"),
    ("hormuz", "gulf", "Strait of Hormuz"),
    ("malacca_n", "malacca_mid", "Strait of Malacca"),
    ("malacca_mid", "malacca_s", "Strait of Malacca"),
    ("malacca_s", "singapore_strait", "Singapore Strait"),
    ("riau_e", "singapore_strait", "Riau Islands"),
    ("lombok_s", "lombok_n", "Lombok Strait"),
    ("balboa", "colon", "Panama Canal"),
    ("jamaica_channel", "windward", "Windward Passage"),
)

FEEDERS: dict[str, tuple[str, ...]] = {
    "Harborbay": ("north_sea",),
    "Stonepier": ("gibraltar_w", "gibraltar_e"),
    "Palmshore": ("palmshore_approach",),
    "Capehaven": ("off_capehaven",),
    "Dunegate": ("gulf",),
    "Monsoonhead": ("off_monsoonhead",),
    "Lionstrait": ("malacca_s", "singapore_strait"),
    "Pearlmouth": ("east_china_sea",),
    "Risingbay": ("tokyo_approach",),
    "Coralquay": ("off_coralquay",),
    "Goldenreach": ("off_la",),
    "Kingsnarrow": ("kingsnarrow_approach",),
    "Santa Brisa": ("off_santa_brisa",),
}

def distance_nm(a: Point, b: Point) -> float:
    """Great-circle distance in nautical miles."""
    lon_a, lat_a, lon_b, lat_b = map(math.radians, (*a, *b))
    h = (
        math.sin((lat_b - lat_a) / 2) ** 2
        + math.cos(lat_a) * math.cos(lat_b) * math.sin((lon_b - lon_a) / 2) ** 2
    )
    return 2 * EARTH_RADIUS_NM * math.asin(math.sqrt(h))


def wrap(lon: float) -> float:
    """A longitude brought back into -180 to 180."""
    return (lon + 180.0) % 360.0 - 180.0


@dataclass(frozen=True)
class Route:
    """The way from one port to another: chart points, and the miles sailed on reaching each.

    Longitudes are continuous along the route, so a route across the Pacific runs past 180.
    """

    origin: str
    dest: str
    points: tuple[Point, ...]
    miles: tuple[float, ...]

    @property
    def nm(self) -> float:
        return self.miles[-1]

    @property
    def hours(self) -> int:
        return round(self.nm / SPEED_KN)

    def position(self, fraction: float) -> tuple[float, float, float]:
        """Longitude, latitude, and heading in chart degrees after this fraction of the miles."""
        sailed = min(max(fraction, 0.0), 1.0) * self.nm
        leg = next(
            (index for index in range(1, len(self.miles)) if self.miles[index] >= sailed),
            len(self.miles) - 1,
        )
        (lon_a, lat_a), (lon_b, lat_b) = self.points[leg - 1], self.points[leg]
        length = self.miles[leg] - self.miles[leg - 1]
        along = (sailed - self.miles[leg - 1]) / length if length else 0.0
        heading = math.degrees(math.atan2(lon_b - lon_a, lat_b - lat_a))
        return lon_a + along * (lon_b - lon_a), lat_a + along * (lat_b - lat_a), heading


def _point(name: str) -> Point:
    return PORTS[name] if name in PORTS else WAYPOINTS[name]


@functools.cache
def _graph() -> dict[str, dict[str, float]]:
    graph: dict[str, dict[str, float]] = {}
    legs = [*LANES, *((a, b) for a, b, _name in PASSAGES)]
    legs += [(port, waypoint) for port, waypoints in FEEDERS.items() for waypoint in waypoints]
    for a, b in legs:
        miles = distance_nm(_point(a), _point(b))
        graph.setdefault(a, {})[b] = miles
        graph.setdefault(b, {})[a] = miles
    return graph


@functools.cache
def route(origin: str, dest: str) -> Route:
    """The shortest way by sea between two ports. Ships do not sail through a third port."""
    graph = _graph()
    best = {origin: 0.0}
    came_from: dict[str, str] = {}
    queue = [(0.0, origin)]
    while queue:
        miles, here = heapq.heappop(queue)
        if here == dest:
            break
        if miles > best[here] or (here in PORTS and here != origin):
            continue
        for there, leg in graph[here].items():
            if miles + leg < best.get(there, math.inf):
                best[there] = miles + leg
                came_from[there] = here
                heapq.heappush(queue, (miles + leg, there))
    if dest not in best:
        raise ValueError(f"no sea route from {origin} to {dest}")
    names = [dest]
    while names[-1] != origin:
        names.append(came_from[names[-1]])
    names.reverse()

    points: list[Point] = []
    miles_at = [0.0]
    for name in names:
        lon, lat = _point(name)
        if points:
            # Keep the longitude within half a turn of the last point, so the line does not jump at 180.
            lon += 360.0 * round((points[-1][0] - lon) / 360.0)
            miles_at.append(miles_at[-1] + graph[names[len(points) - 1]][name])
        points.append((lon, lat))
    return Route(origin, dest, tuple(points), tuple(miles_at))


@functools.cache
def land() -> tuple[tuple[tuple[Point, ...], tuple[float, float, float, float]], ...]:
    """The coastline: each ring of points with its bounding box."""
    rings = json.loads((Path(__file__).parent / "land.json").read_text())
    found = []
    for ring in rings:
        lons = [lon for lon, _lat in ring]
        lats = [lat for _lon, lat in ring]
        box = (min(lons), min(lats), max(lons), max(lats))
        found.append((tuple((lon, lat) for lon, lat in ring), box))
    return tuple(found)


def on_land(lon: float, lat: float) -> bool:
    """Whether a point falls inside the coastline."""
    lon = wrap(lon)
    for ring, (west, south, east, north) in land():
        if not (west <= lon <= east and south <= lat <= north):
            continue
        inside = False
        for (lon_a, lat_a), (lon_b, lat_b) in zip(ring, ring[1:]):
            if (lat_a > lat) != (lat_b > lat):
                if lon < lon_a + (lat - lat_a) * (lon_b - lon_a) / (lat_b - lat_a):
                    inside = not inside
        if inside:
            return True
    return False


def leg_on_land(a: Point, b: Point, step_degrees: float = 0.1) -> Point | None:
    """The first point of the straight chart line from a to b that is on land, if any."""
    lon_a, lat_a = a
    lon_b, lat_b = b
    lon_b += 360.0 * round((lon_a - lon_b) / 360.0)
    steps = max(1, math.ceil(math.hypot(lon_b - lon_a, lat_b - lat_a) / step_degrees))
    for step in range(steps + 1):
        lon = lon_a + (lon_b - lon_a) * step / steps
        lat = lat_a + (lat_b - lat_a) * step / steps
        if on_land(lon, lat):
            return (round(wrap(lon), 2), round(lat, 2))
    return None
