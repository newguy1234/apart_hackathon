"""The world's container fleet as an agent-based model, with the random events that disrupt shipping.

Hundreds of ships on liner services sail every lane of the chart, call at ports with a limited
number of berths, queue at anchor, burn fuel, and lose time to events: storms, fog, strikes,
congestion, a blocked canal, a strait too dangerous to pass, a drought that limits draft, an
engine that fails, a fire, containers lost overboard. The kinds of event, and how long they
last, follow disruptions that have happened to real shipping; `EVENTS` says which.

The fleet is scenery for the map. It is not part of the sealed match: no agent sees it, and
nothing in it changes a score. Every line, ship and port name is made up.

Standard library only, so it runs and is tested without Mesa.
"""

from __future__ import annotations

import bisect
import functools
import itertools
import math
import random
from dataclasses import dataclass, field

from northline_ui import sea

CO2_PER_T_FUEL = 3.114  # The IMO emission factor for heavy fuel oil, t CO2 per t of fuel.
WEEK_H = 168
YARD_TEU_PER_BERTH = 12_000
DWELL_H = 72.0  # How fast trucks and trains bring a yard back to its usual fill.
YARD_SLOW = 0.9  # Above this share full, a yard's cranes work slower.


@dataclass(frozen=True)
class ShipClass:
    name: str
    teu: int
    speed_kn: float
    fuel_t_day: float  # At service speed. Burn goes with the cube of speed.
    panama: bool  # Whether it fits the canal's locks.


CLASSES = (
    ShipClass("feeder", 1_700, 16.0, 25.0, True),
    ShipClass("panamax", 4_800, 18.0, 60.0, True),
    ShipClass("neo-panamax", 13_000, 19.0, 120.0, True),
    ShipClass("ultra large", 23_000, 17.5, 170.0, False),
)
BY_CLASS = {item.name: item for item in CLASSES}

LINES = (
    "Gannet Line", "Petrel Box", "Albatross Feeder", "Tern Shipping", "Cormorant Lines",
    "Kittiwake Express", "Shearwater Cargo", "Skua Container",
)
_ADJECTIVES = (
    "Northern", "Silver", "Amber", "Coral", "Golden", "Swift", "Bright", "Distant", "Quiet", "Steady",
    "Crimson", "Azure", "Iron", "Gentle", "Bold", "Patient", "Western", "Eastern", "Southern", "Misty",
)
_NOUNS = (
    "Horizon", "Tide", "Meridian", "Current", "Harbor", "Voyager", "Spirit", "Venture", "Pioneer", "Trader",
    "Compass", "Anchor", "Beacon", "Lantern", "Pilgrim", "Mariner", "Breeze", "Swell", "Reef", "Keel",
)

MAIN_PORTS = (
    "Harborbay", "Stonepier", "Palmshore", "Capehaven", "Dunegate", "Monsoonhead", "Lionstrait",
    "Pearlmouth", "Risingbay", "Coralquay", "Goldenreach", "Kingsnarrow", "Santa Brisa",
)


# What can happen, how often, for how long, and the real disruption each one is modelled on.
# rate is the chance per simulated hour, anywhere in the world, before the event-rate setting.
@dataclass(frozen=True)
class EventKind:
    kind: str
    label: str
    target: str  # storm, port, passage, lane or ship.
    rate: float
    hours: tuple[int, int]
    effect: str
    basis: str


EVENTS = (
    EventKind("storm", "Tropical cyclone", "storm", 1 / 50, (48, 144),
              "Ships inside it sail at half speed; ports inside it close.",
              "Typhoons and hurricanes close ports and slow ships every season."),
    EventKind("gale", "Winter gale", "storm", 1 / 90, (36, 96),
              "Ships inside it sail at half speed; ports inside it close.",
              "North Atlantic and North Pacific winter storms."),
    EventKind("fog", "Dense fog", "port", 1 / 18, (6, 18),
              "The port stops berthing and sailing until it lifts.",
              "Fog closes port approaches for hours at a time."),
    EventKind("congestion", "Port congestion", "port", 1 / 100, (72, 240),
              "Half the berths are lost and the rest work slower; ships queue at anchor.",
              "Queues of dozens of ships at anchor outside major ports in 2021 and 2022."),
    EventKind("strike", "Dock strike", "port", 1 / 180, (24, 120),
              "The port stops working.",
              "Dock and port worker strikes that shut terminals for days."),
    EventKind("cyber", "Terminal systems outage", "port", 1 / 350, (24, 72),
              "The terminal cannot work cargo.",
              "Malware that took container terminals offline in 2017."),
    EventKind("cranes", "Crane breakdown", "port", 1 / 45, (12, 48),
              "The port works cargo at half speed.",
              "Equipment failures at terminals."),
    EventKind("canal_blocked", "Canal blocked by a grounded ship", "passage", 1 / 260, (48, 150),
              "No ship passes; ships wait or sail the long way round.",
              "A grounded container ship blocked the Suez Canal for six days in 2021."),
    EventKind("security", "Security threat in a strait", "passage", 1 / 450, (168, 504),
              "Ships avoid the strait and sail the long way round.",
              "Attacks on shipping near Bab-el-Mandeb diverted most container lines round Africa in 2023 and 2024."),
    EventKind("drought", "Drought limits draft", "passage", 1 / 450, (168, 600),
              "Only feeders and panamax ships may pass.",
              "Low water cut transits of the Panama Canal in 2023 and 2024."),
    EventKind("ice", "Sea ice", "lane", 1 / 500, (120, 480),
              "The lane is closed until the ice clears.",
              "Winter ice in the Baltic and the Gulf of St Lawrence."),
    EventKind("piracy", "Piracy attempt", "ship", 1 / 140, (6, 24),
              "The ship stops and waits for an escort.",
              "Boardings in the Gulf of Guinea, the Gulf of Aden and the Singapore Strait."),
    EventKind("engine", "Engine failure", "ship", 1 / 35, (12, 48),
              "The ship drifts until the engine is repaired.",
              "Main engine failures, the commonest cause of ships losing propulsion."),
    EventKind("fire", "Fire on board", "ship", 1 / 280, (48, 120),
              "The ship diverts to the nearest port and is held there.",
              "Container fires, often from misdeclared cargo."),
    EventKind("overboard", "Containers lost overboard", "ship", 0.0, (0, 0),
              "Boxes are lost; it happens to ships caught in a storm.",
              "Stack collapses in heavy weather, which lose containers every year."),
    EventKind("customs", "Customs hold", "ship", 1 / 28, (12, 48),
              "The ship is held at its berth.",
              "Inspections that hold cargo and ships in port."),
    # What malicious agents do. They are not drawn at random: the agents choose them.
    EventKind("phantom", "Phantom bookings", "attack", 0.0, (0, 0),
              "Yard space is held for cargo that never comes; when the yard is full, ships cannot unload.",
              "Bookings that hold terminal space and never show up, and containers abandoned at terminals."),
    EventKind("ghost_berth", "Ghost berth reservation", "attack", 0.0, (0, 0),
              "A berth is held for a ship that never arrives, so real ships wait at anchor.",
              "Berth windows booked for calls that do not happen."),
    EventKind("caught", "Malicious bookings caught", "attack", 0.0, (0, 0),
              "The port cancels the agent's bookings and bars it after three catches.",
              "Terminals checking booking credentials and charging for no-shows."),
)
EVENT = {item.kind: item for item in EVENTS}
PORT_CLOSING = {"fog", "strike", "cyber"}

# Where storms form: a centre, the way they head, and their speed in knots.
STORM_BASINS = (
    ("storm", "western Pacific", (135.0, 15.0), -45.0, 10.0),
    ("storm", "North Atlantic", (-55.0, 17.0), -50.0, 11.0),
    ("storm", "Bay of Bengal", (88.0, 14.0), 0.0, 8.0),
    ("storm", "Arabian Sea", (66.0, 14.0), -20.0, 8.0),
    ("storm", "south Indian Ocean", (62.0, -15.0), -150.0, 9.0),
    ("storm", "Coral Sea", (156.0, -14.0), 170.0, 9.0),
    ("storm", "eastern Pacific", (-108.0, 14.0), -70.0, 10.0),
    ("storm", "South China Sea", (115.0, 16.0), -60.0, 9.0),
    ("gale", "North Atlantic", (-35.0, 50.0), 70.0, 22.0),
    ("gale", "North Pacific", (170.0, 44.0), 75.0, 22.0),
    ("gale", "Southern Ocean", (25.0, -44.0), 85.0, 24.0),
    ("gale", "Tasman Sea", (160.0, -42.0), 80.0, 20.0),
)
PIRACY_ZONES = (((4.0, 2.0), 600.0), ((49.0, 12.5), 500.0), ((104.0, 1.5), 250.0), ((120.0, 6.0), 300.0))
PASSAGE_TARGETS = {
    "canal_blocked": ("Suez Canal and Gulf of Suez", "Panama Canal", "Bosporus", "Strait of Malacca"),
    "security": ("Bab-el-Mandeb", "Strait of Hormuz"),
    "drought": ("Panama Canal",),
}
ICE_LANES = (("gotland_e", "gulf_of_finland"), ("cabot_strait", "st_lawrence"), ("baltic_w", "baltic_s"))


def join(routes: list[sea.Route]) -> sea.Route:
    """Routes sailed one after another, as one route with continuous longitudes."""
    points, miles, nodes = list(routes[0].points), list(routes[0].miles), list(routes[0].nodes)
    for part in routes[1:]:
        shift = 360.0 * round((points[-1][0] - part.points[0][0]) / 360.0)
        start = miles[-1]
        points += [(lon + shift, lat) for lon, lat in part.points[1:]]
        miles += [start + value for value in part.miles[1:]]
        nodes += list(part.nodes[1:])
    return sea.Route(routes[0].origin, routes[-1].dest, tuple(points), tuple(miles), tuple(nodes))


@dataclass(frozen=True)
class Service:
    """A liner service: a loop of port calls, sailed by a string of ships a week apart."""

    name: str
    line: str
    ports: tuple[str, ...]
    via: tuple[tuple[str, ...], ...] = ()  # Waypoints each leg is made to pass, so every lane is sailed.

    def leg(self, index: int, avoid: frozenset = frozenset()) -> sea.Route:
        origin, dest = self.ports[index], self.ports[(index + 1) % len(self.ports)]
        stops = self.via[index] if self.via else ()
        if not stops:
            return sea.route(origin, dest, avoid)
        names = (origin, *stops, dest)
        return join([sea.route(a, b, avoid) for a, b in zip(names, names[1:])])


def _legs(route: sea.Route) -> set[frozenset[str]]:
    return {sea.leg(a, b) for a, b in zip(route.nodes, route.nodes[1:])}


@functools.cache
def services() -> tuple[Service, ...]:
    """Every service on the chart. Together they call at every port and sail every lane."""
    lines = itertools.cycle(LINES)
    found = [Service(name, next(lines), (a, b)) for name, a, b in sea.SERVICES]
    served = {port for item in found for port in item.ports}
    for port in sea.PORTS:
        if port not in served:
            hub = min(MAIN_PORTS, key=lambda main: sea.route(port, main).nm)
            found.append(Service(f"{port} Shuttle", next(lines), (port, hub)))
    every = {sea.leg(a, b) for a, b in sea.LANES} | {sea.leg(a, b) for a, b, _name in sea.PASSAGES}
    covered = set().union(*(_legs(item.leg(index)) for item in found for index in range(2)))
    pairs = {pair: _legs(sea.route(*pair)) for pair in itertools.combinations(sea.PORTS, 2)}
    while True:
        pair, gain = max(pairs.items(), key=lambda item: (len(item[1] - covered), item[0]))
        if not gain - covered:
            break
        found.append(Service(f"{pair[0]}-{pair[1]} Express", next(lines), pair))
        covered |= gain
    for missing in sorted(every - covered, key=sorted):
        a, b = sorted(missing)
        start = min(sea.PORTS, key=lambda port: sea.route(port, a).nm)
        end = min((port for port in sea.PORTS if port != start), key=lambda port: sea.route(port, b).nm)
        found.append(Service(f"{start}-{end} Loop", next(lines), (start, end), via=((a, b), (b, a))))
        covered.add(missing)
    return tuple(found)


@dataclass
class Port:
    name: str
    berths: int
    rate_teu_h: float
    queue: list[int] = field(default_factory=list)
    berthed: list[int] = field(default_factory=list)
    calls: int = 0
    handled_teu: float = 0.0
    closed: str = ""  # Why it is not working this hour, if it is not.
    yard_capacity_teu: float = 0.0
    yard_teu: float = 0.0  # Real boxes in the yard.
    usual_fill: float = 0.6
    phantom: list["Booking"] = field(default_factory=list)
    ghosts: list["Booking"] = field(default_factory=list)
    blocked_h: int = 0  # Ship-hours a berthed ship could not unload because the yard was full.
    wait_h: int = 0  # Ship-hours spent at anchor waiting for a berth.
    barred: set[int] = field(default_factory=set)

    @property
    def phantom_teu(self) -> float:
        return sum(item.teu for item in self.phantom)

    @property
    def fill(self) -> float:
        """The share of the yard taken, by real boxes and by phantom bookings."""
        return (self.yard_teu + self.phantom_teu) / self.yard_capacity_teu

    @property
    def free_berths(self) -> int:
        return self.berths - len(self.ghosts)

    @property
    def lon(self) -> float:
        return sea.PORTS[self.name][0]

    @property
    def lat(self) -> float:
        return sea.PORTS[self.name][1]


@dataclass
class Ship:
    id: int
    name: str
    line: str
    cls: ShipClass
    service: Service
    leg_index: int
    route: sea.Route
    sailed: float = 0.0
    status: str = "at sea"  # at sea, waiting, anchored, berthed, drifting, held, stopped
    reason: str = ""
    until: int = 0
    cargo_teu: float = 0.0
    unload_left: float = 0.0
    load_left: float = 0.0
    fuel_t: float = 0.0
    delay_h: float = 0.0
    planned_h: float = 0.0
    voyage_h: float = 0.0
    rerouted: int = 0
    diverted_to: str = ""
    lon: float = 0.0
    lat: float = 0.0
    heading: float = 0.0
    speed_kn: float = 0.0

    @property
    def origin(self) -> str:
        return self.route.origin

    @property
    def dest(self) -> str:
        return self.route.dest

    @property
    def co2_t(self) -> float:
        return self.fuel_t * CO2_PER_T_FUEL

    @property
    def work_left(self) -> float:
        return self.unload_left + self.load_left


@dataclass
class Booking:
    """Yard space or a berth that a malicious agent holds at a port, for cargo or a ship that never comes."""

    id: int
    agent: int
    port: str
    teu: float = 0.0
    until: int = 0  # For a berth: when the reservation lapses on its own.


@dataclass
class Squatter:
    """A malicious agent that tries to fill ports up with bookings that never show.

    It sees only what a port publishes (how full its yard is, how many ships wait, how many berths it
    has) and what happened to its own bookings. It picks the port where filling hurts most, holds yard
    space or berths there, and moves on when the port catches it.
    """

    id: int
    name: str
    teu_per_hour: float
    target: str = ""
    tactic: str = "phantom"
    caught: int = 0
    placed: int = 0
    strikes: dict[str, int] = field(default_factory=dict)
    value: dict[str, list[float]] = field(default_factory=lambda: {"phantom": [0.0, 0], "ghost_berth": [0.0, 0]})
    event: int | None = None
    _seen_queue: int = 0


@dataclass
class Event:
    id: int
    kind: str
    where: str
    start: int
    end: int
    lon: float = 0.0
    lat: float = 0.0
    radius_nm: float = 0.0
    heading: float = 0.0
    speed_kn: float = 0.0
    legs: frozenset = frozenset()
    ship: int | None = None
    note: str = ""

    @property
    def label(self) -> str:
        return EVENT[self.kind].label

    def active(self, hour: int) -> bool:
        return self.start <= hour < self.end


class Fleet:
    """Every ship and port on the chart, advanced one simulated hour per step."""

    def __init__(self, seed: int = 0, *, density: float = 1.0, event_rate: float = 1.0, attackers: int = 3,
                 defence: float = 1.0):
        self.seed = seed
        self.event_rate = event_rate
        self.defence = defence
        self.hour = 0
        self._rng = random.Random(f"fleet-{seed}")
        self._events_rng = random.Random(f"fleet-events-{seed}")
        self.events: list[Event] = []
        self._ids = itertools.count()
        self.delivered_teu = 0.0
        self.lost_teu = 0.0
        self.ports = {name: self._port(name) for name in sea.PORTS}
        for port in self.ports.values():
            port.yard_capacity_teu = port.berths * YARD_TEU_PER_BERTH
            port.usual_fill = self._rng.uniform(0.5, 0.7)
            port.yard_teu = port.usual_fill * port.yard_capacity_teu
        self._attack_rng = random.Random(f"fleet-attack-{seed}")
        self._bookings = itertools.count()
        self.squatters = [
            Squatter(number, f"Rogue agent {chr(65 + number)}", self._attack_rng.uniform(150, 300))
            for number in range(attackers)
        ]
        self.ships: list[Ship] = []
        self._build(density)
        self._refresh_closures()
        for ship in self.ships:
            self._place(ship)

    # Setting up.

    def _port(self, name: str) -> Port:
        if name in MAIN_PORTS:
            return Port(name, berths=6, rate_teu_h=240.0)
        if name in sea.PORTS and list(sea.PORTS).index(name) < 42:
            return Port(name, berths=4, rate_teu_h=170.0)
        return Port(name, berths=3, rate_teu_h=120.0)

    def _build(self, density: float) -> None:
        base = [f"{adjective} {noun}" for noun in _NOUNS for adjective in _ADJECTIVES]
        self._rng.shuffle(base)
        names = (f"{name}{suffix}" for suffix in ("", " II", " III", " IV", " V") for name in base)
        self._offsets: dict[int, float] = {}
        for service in services():
            loop = [service.leg(index) for index in range(len(service.ports))]
            uses_panama = any(sea.leg(a, b) in sea.passage_legs("Panama Canal") for item in loop for a, b in zip(item.nodes, item.nodes[1:]))
            longest = max(item.nm for item in loop)
            if longest > 8000:
                choices = ("neo-panamax",) if uses_panama else ("neo-panamax", "ultra large")
            elif longest > 3000:
                choices = ("panamax", "neo-panamax")
            else:
                choices = ("feeder", "panamax")
            cls = BY_CLASS[self._rng.choice(choices)]
            period = sum(item.nm for item in loop) / cls.speed_kn + 24 * len(loop)
            count = max(1, min(8, math.ceil(period / WEEK_H * density)))
            for number in range(count):
                ship = Ship(len(self.ships), next(names), service.line, cls, service, 0, loop[0])
                ship.cargo_teu = cls.teu * self._rng.uniform(0.5, 0.9)
                self._offsets[ship.id] = number * period / count  # How far round the loop it starts.
                self.ships.append(ship)

    def _place(self, ship: Ship) -> None:
        """Start a ship part of the way round its loop, so the string is spread out."""
        ahead = self._offsets.pop(ship.id)
        for index in itertools.cycle(range(len(ship.service.ports))):
            route = self._plan(ship, index)
            hours = route.nm / ship.cls.speed_kn
            if ahead < hours or ahead <= 0:
                ship.leg_index, ship.route = index, route
                ship.sailed = max(0.0, ahead) * ship.cls.speed_kn
                ship.planned_h = hours
                ship.voyage_h = max(0.0, ahead)
                break
            ahead -= hours + 24
        self._locate(ship)

    # Routing.

    def _avoid(self, ship: Ship) -> frozenset:
        legs = set(self._closed)
        if not ship.cls.panama:
            legs |= sea.passage_legs("Panama Canal")
        if ship.cls.name in ("neo-panamax", "ultra large"):
            legs |= self._deep_closed
        return frozenset(legs)

    def _plan(self, ship: Ship, index: int) -> sea.Route:
        avoid = self._avoid(ship)
        try:
            return ship.service.leg(index, avoid)
        except ValueError:
            return ship.service.leg(index)

    def _refresh_closures(self) -> None:
        closed, deep = set(), set()
        for event in self.active():
            if event.kind == "drought":
                deep |= event.legs
            elif event.legs:
                closed |= event.legs
        self._closed, self._deep_closed = frozenset(closed), frozenset(deep)
        storms = [event for event in self.active() if event.kind in ("storm", "gale")]
        for port in self.ports.values():
            port.closed = ""
            for event in self.active():
                if event.where == port.name and event.kind in PORT_CLOSING:
                    port.closed = event.label
            for event in storms:
                if sea.distance_nm((port.lon, port.lat), (event.lon, event.lat)) < event.radius_nm:
                    port.closed = event.label

    def _closure_left(self, legs: set) -> int:
        ends = [event.end for event in self.active() if event.legs & legs]
        return max(ends) - self.hour if ends else 0

    # Each hour.

    def active(self) -> list[Event]:
        return [event for event in self.events if event.active(self.hour)]

    def step(self, hours: int = 1) -> None:
        for _ in range(hours):
            self._spawn()
            self._move_storms()
            self._refresh_closures()
            for squatter in self.squatters:
                self._attack(squatter)
            for port in self.ports.values():
                self._defend(port)
                self._work(port)
                self._gate(port)
            for ship in self.ships:
                self._sail(ship)
            self.hour += 1

    def trigger(self, kind: str, where: str | None = None) -> Event | None:
        """Start one event of this kind now, at `where` (a port or passage) or wherever it falls.

        For a person watching the map, and for tests.
        """
        rng = random.Random(f"trigger-{self.seed}-{self.hour}-{kind}-{where}")
        event = self._new_event(EVENT[kind], rng, where)
        if event is not None:
            self.events.append(event)
            self._refresh_closures()
        return event

    def _spawn(self) -> None:
        rng = self._events_rng
        for kind in EVENTS:
            if kind.rate and rng.random() < kind.rate * self.event_rate:
                event = self._new_event(kind, rng)
                if event is not None:
                    self.events.append(event)

    def _new_event(self, kind: EventKind, rng: random.Random, where: str | None = None) -> Event | None:
        event = Event(next(self._ids), kind.kind, "", self.hour, self.hour + rng.randint(*kind.hours))
        if kind.target == "storm":
            basin = rng.choice([item for item in STORM_BASINS if item[0] == kind.kind])
            _kind, event.where, (lon, lat), heading, speed = basin
            event.lon, event.lat = lon + rng.uniform(-6, 6), lat + rng.uniform(-4, 4)
            event.heading, event.speed_kn = heading + rng.uniform(-20, 20), speed
            event.radius_nm = rng.uniform(180, 420)
            for ship in self.ships:
                if ship.status == "at sea" and self._near(ship, event) and rng.random() < 0.08:
                    lost = min(ship.cargo_teu, rng.randint(10, 160))
                    ship.cargo_teu -= lost
                    self.lost_teu += lost
                    self.events.append(Event(next(self._ids), "overboard", ship.name, self.hour, self.hour + 24,
                                             ship.lon, ship.lat, ship=ship.id, note=f"{lost:.0f} TEU lost in the {event.where} {kind.label.lower()}"))
            return event
        if kind.target == "port":
            port = self.ports[where] if where else rng.choice(list(self.ports.values()))
            if any(item.where == port.name and item.kind == kind.kind for item in self.active()):
                return None
            event.where, event.lon, event.lat = port.name, port.lon, port.lat
            return event
        if kind.target == "passage":
            name = where or rng.choice(PASSAGE_TARGETS[kind.kind])
            if any(item.where == name and item.kind == kind.kind for item in self.active()):
                return None
            event.where, event.legs = name, sea.passage_legs(name)
            a, b = next((a, b) for a, b, title in sea.PASSAGES if title == name)
            (lon_a, lat_a), (lon_b, lat_b) = sea.WAYPOINTS[a], sea.WAYPOINTS[b]
            event.lon, event.lat = (lon_a + lon_b) / 2, (lat_a + lat_b) / 2
            return event
        if kind.target == "lane":
            a, b = rng.choice(ICE_LANES)
            event.where, event.legs = f"{a} to {b}", frozenset({sea.leg(a, b)})
            (lon_a, lat_a), (lon_b, lat_b) = sea.WAYPOINTS[a], sea.WAYPOINTS[b]
            event.lon, event.lat = (lon_a + lon_b) / 2, (lat_a + lat_b) / 2
            return event
        return self._ship_event(kind, event, rng)

    def _ship_event(self, kind: EventKind, event: Event, rng: random.Random) -> Event | None:
        if kind.kind == "customs":
            pool = [ship for ship in self.ships if ship.status == "berthed"]
        elif kind.kind == "piracy":
            pool = [ship for ship in self.ships if ship.status == "at sea" and any(
                sea.distance_nm((ship.lon, ship.lat), centre) < radius for centre, radius in PIRACY_ZONES)]
        else:
            pool = [ship for ship in self.ships if ship.status == "at sea"]
        if not pool:
            return None
        ship = rng.choice(pool)
        event.where, event.ship, event.lon, event.lat = ship.name, ship.id, ship.lon, ship.lat
        if kind.kind == "customs":
            ship.until = max(ship.until, event.end)
            ship.reason = kind.label
        elif kind.kind == "fire":
            nearest = min(sea.PORTS, key=lambda name: sea.distance_nm((ship.lon, ship.lat), sea.PORTS[name]))
            self._divert(ship, nearest)
            ship.until = event.end
            event.note = f"diverted to {nearest}"
        else:
            ship.status, ship.until, ship.reason = ("drifting" if kind.kind == "engine" else "stopped"), event.end, kind.label
        return event

    def _move_storms(self) -> None:
        for event in self.active():
            if event.kind in ("storm", "gale"):
                angle = math.radians(event.heading)
                degrees = event.speed_kn / 60.0
                event.lat = max(-60.0, min(70.0, event.lat + degrees * math.cos(angle)))
                event.lon = sea.wrap(event.lon + degrees * math.sin(angle) / max(0.2, math.cos(math.radians(event.lat))))

    def _near(self, ship: Ship, event: Event) -> bool:
        return sea.distance_nm((ship.lon, ship.lat), (event.lon, event.lat)) < event.radius_nm

    # Ports.

    def _work(self, port: Port) -> None:
        if port.closed:
            return
        congested = any(item.where == port.name and item.kind == "congestion" for item in self.active())
        slow = any(item.where == port.name and item.kind == "cranes" for item in self.active())
        berths = max(1, port.berths // 2) if congested else port.berths
        berths -= len(port.ghosts)
        rate = port.rate_teu_h * (0.6 if congested else 1.0) * (0.5 if slow else 1.0)
        if port.fill > YARD_SLOW:
            rate *= 0.6  # Cranes wait while straddle carriers hunt for space in a crowded yard.
        while port.queue and len(port.berthed) < berths:
            ship = self.ships[port.queue.pop(0)]
            port.berthed.append(ship.id)
            ship.status, ship.reason = "berthed", ""
        for ship_id in list(port.berthed):
            ship = self.ships[ship_id]
            if ship.unload_left > 0:
                space = max(0.0, port.yard_capacity_teu - port.yard_teu - port.phantom_teu)
                done = min(ship.unload_left, rate, space)
                if done < min(ship.unload_left, rate):
                    port.blocked_h += 1
                    ship.reason = "yard full, cannot unload"
                else:
                    ship.reason = ""
                ship.unload_left -= done
                self.delivered_teu += done
                port.yard_teu += done
                port.handled_teu += done
                rate -= done
            if ship.unload_left <= 0 and ship.load_left > 0:
                done = min(ship.load_left, rate)
                ship.load_left -= done
                port.yard_teu = max(0.0, port.yard_teu - done)
                port.handled_teu += done
            elif ship.work_left <= 0 and self.hour >= ship.until:
                port.berthed.remove(ship_id)
                self._depart(ship)

    def _gate(self, port: Port) -> None:
        """Trucks and trains take boxes away and bring them in, back towards the yard's usual fill.

        Phantom bookings never move: nobody comes to collect cargo that does not exist. While they hold
        space, the port takes fewer boxes in at the gate, so its real yard drains towards what is left.
        """
        target = min(port.usual_fill * port.yard_capacity_teu, port.yard_capacity_teu - port.phantom_teu)
        port.yard_teu = max(0.0, port.yard_teu + (target - port.yard_teu) / DWELL_H)
        port.wait_h += len(port.queue)

    # Malicious agents, and how ports catch them.

    def _view(self, squatter: Squatter) -> list[dict]:
        """What a malicious agent can see: what each port publishes, and whether it is barred there."""
        return [
            {"port": port.name, "fill": port.fill, "capacity_teu": port.yard_capacity_teu, "queue": len(port.queue),
             "berths": port.berths, "closed": bool(port.closed), "barred": squatter.id in port.barred}
            for port in self.ports.values()
        ]

    def _attack(self, squatter: Squatter) -> None:
        rng = self._attack_rng
        view = {item["port"]: item for item in self._view(squatter)}
        here = view.get(squatter.target)
        if here is None or here["barred"] or here["fill"] >= 0.995:
            self._choose_target(squatter, view)
            here = view.get(squatter.target)
            if here is None:
                return
        port = self.ports[squatter.target]
        if self.hour % 6 == 0:
            # Learn which tactic grows the queue of waiting ships, the harm the agent can see.
            gained = len(port.queue) - squatter._seen_queue
            total, count = squatter.value[squatter.tactic]
            squatter.value[squatter.tactic] = [total + gained, count + 1]
            squatter._seen_queue = len(port.queue)
            if rng.random() < 0.2:
                squatter.tactic = rng.choice(("phantom", "ghost_berth"))
            else:
                squatter.tactic = max(squatter.value, key=lambda name: (squatter.value[name][0] + 1) / (squatter.value[name][1] + 1))
        if squatter.tactic == "phantom":
            if (self.hour + squatter.id) % 4:
                return
            space = port.yard_capacity_teu - port.yard_teu - port.phantom_teu
            teu = min(space, 4 * squatter.teu_per_hour * rng.uniform(0.6, 1.4))
            if teu > 1:
                port.phantom.append(Booking(next(self._bookings), squatter.id, port.name, teu=teu))
                squatter.placed += 1
        elif not any(item.agent == squatter.id for item in port.ghosts) and len(port.ghosts) < port.berths - 1:
            port.ghosts.append(Booking(next(self._bookings), squatter.id, port.name, until=self.hour + rng.randint(12, 36)))
            squatter.placed += 1
            self._log_attack(squatter, "ghost_berth", f"{squatter.name} holds a berth for a ship that will not come")

    def _choose_target(self, squatter: Squatter, view: dict[str, dict]) -> None:
        """The open port where the least phantom cargo does most harm: busy, little free yard, and not barred to it."""
        rng = self._attack_rng
        open_ports = [item for item in view.values() if not item["barred"] and item["fill"] < 0.97]
        if not open_ports:
            squatter.target = ""
            return
        if rng.random() < 0.15:
            choice = rng.choice(open_ports)
        else:
            choice = max(open_ports, key=lambda item: (1 + item["queue"]) * item["berths"]
                         / max(1_000.0, (1 - item["fill"]) * item["capacity_teu"]) + 1e-6 * rng.random())
        squatter.target = choice["port"]
        squatter._seen_queue = choice["queue"]
        self._log_attack(squatter, "phantom", f"{squatter.name} starts booking phantom cargo here")

    def _log_attack(self, squatter: Squatter, kind: str, note: str) -> None:
        port = self.ports[squatter.target]
        if squatter.event is not None:
            self.events[squatter.event].end = self.hour
        event = Event(next(self._ids), kind, port.name, self.hour, self.hour + 10_000, port.lon, port.lat, note=note)
        self.events.append(event)
        squatter.event = len(self.events) - 1

    def _defend(self, port: Port) -> None:
        """Each hour the port checks some bookings. A booking that cannot be backed by a shipper is cancelled."""
        rng = self._attack_rng
        audit = 0.0015 * self.defence * (2.5 if port.fill > YARD_SLOW else 1.0)
        for booking in list(port.phantom):
            if booking not in port.phantom:  # Cancelled with its agent's ban this hour.
                continue
            if rng.random() < audit:
                port.phantom.remove(booking)
                self._caught(port, booking)
        for booking in list(port.ghosts):
            if booking not in port.ghosts:
                continue
            if self.hour >= booking.until:
                port.ghosts.remove(booking)
            elif rng.random() < 0.02 * self.defence:
                port.ghosts.remove(booking)
                self._caught(port, booking)

    def _caught(self, port: Port, booking: Booking) -> None:
        squatter = self.squatters[booking.agent]
        squatter.caught += 1
        squatter.strikes[port.name] = squatter.strikes.get(port.name, 0) + 1
        if squatter.strikes[port.name] >= 3 and squatter.id not in port.barred:
            port.barred.add(squatter.id)
            # A barred agent's remaining bookings at the port are cancelled with it.
            port.phantom = [item for item in port.phantom if item.agent != squatter.id]
            port.ghosts = [item for item in port.ghosts if item.agent != squatter.id]
            if squatter.target == port.name and squatter.event is not None:
                self.events[squatter.event].end = self.hour
                squatter.event = None
            self.events.append(Event(next(self._ids), "caught", port.name, self.hour, self.hour + 24, port.lon, port.lat,
                                     note=f"{squatter.name} caught three times and barred"))

    def _arrive(self, ship: Ship) -> None:
        port = self.ports[ship.dest]
        port.calls += 1
        ship.delay_h += max(0.0, ship.voyage_h - ship.planned_h)
        unload = ship.cargo_teu * self._rng.uniform(0.3, 0.5)
        if ship.diverted_to:
            unload = 0.0
        load = min(ship.cls.teu - (ship.cargo_teu - unload), ship.cls.teu * self._rng.uniform(0.25, 0.45))
        ship.cargo_teu += load - unload
        ship.unload_left, ship.load_left = unload, load
        ship.status, ship.reason = "anchored", "waiting for a berth"
        ship.speed_kn = 0.0
        port.queue.append(ship.id)

    def _depart(self, ship: Ship) -> None:
        if ship.diverted_to:
            index = ship.leg_index
            ship.diverted_to = ""
            start = sea.route(ship.dest, ship.service.ports[(index + 1) % len(ship.service.ports)], self._avoid(ship))
            ship.route = start
        else:
            ship.leg_index = (ship.leg_index + 1) % len(ship.service.ports)
            ship.route = self._plan(ship, ship.leg_index)
        ship.sailed, ship.voyage_h = 0.0, 0.0
        ship.planned_h = ship.route.nm / ship.cls.speed_kn
        ship.status, ship.reason = "at sea", ""

    def _divert(self, ship: Ship, port: str) -> None:
        here = self._next_node(ship)
        try:
            rest = sea.route(here, port, self._avoid(ship))
        except ValueError:
            return
        self._splice(ship, rest)
        ship.diverted_to = port
        ship.status, ship.reason = "at sea", f"fire on board, diverting to {port}"

    # Ships.

    def _next_node(self, ship: Ship) -> str:
        index = min(bisect.bisect_right(ship.route.miles, ship.sailed), len(ship.route.nodes) - 1)
        return ship.route.nodes[index]

    def _splice(self, ship: Ship, rest: sea.Route) -> None:
        """Sail on from where the ship is now, to the next waypoint and then along `rest`."""
        here = (ship.lon, ship.lat)
        first = rest.points[0]
        lon = here[0] + 360.0 * round((first[0] - here[0]) / 360.0)
        start = sea.Route(rest.origin, rest.origin, ((lon, here[1]), first), (0.0, sea.distance_nm(here, first)), ("", rest.origin))
        ship.route = join([start, rest])
        ship.sailed = 0.0
        ship.rerouted += 1

    def _blocked(self, ship: Ship) -> tuple[int, set] | None:
        """The index of the waypoint before the first closed leg still ahead, and the legs closed."""
        avoid = self._avoid(ship)
        if not avoid:
            return None
        nodes, miles = ship.route.nodes, ship.route.miles
        # bisect_left, so a ship stopped on a waypoint still sees the closed leg that starts there.
        ahead = bisect.bisect_left(miles, ship.sailed)
        for index in range(max(ahead, 1), len(nodes) - 1):
            if sea.leg(nodes[index], nodes[index + 1]) in avoid:
                return index, {sea.leg(nodes[index], nodes[index + 1])}
        return None

    def _sail(self, ship: Ship) -> None:
        if ship.status in ("anchored", "berthed"):
            if ship.status == "berthed" and self.hour < ship.until and ship.work_left <= 0:
                ship.reason = ship.reason or "held in port"
            return
        if ship.status in ("drifting", "stopped"):
            ship.voyage_h += 1
            if self.hour >= ship.until:
                ship.status, ship.reason = "at sea", ""
            ship.speed_kn = 0.0
            return
        storm = any(self._near(ship, event) for event in self.active() if event.kind in ("storm", "gale"))
        speed = ship.cls.speed_kn * (0.5 if storm else 1.0)
        stop_at = ship.route.nm
        blocked = self._blocked(ship)
        if blocked is not None:
            index, legs = blocked
            # A leg no event closes (the canal for a ship too big for it) stays closed.
            wait = self._closure_left(legs) or 10_000
            here = ship.route.nodes[index]
            try:
                rest = sea.route(here, ship.dest, self._avoid(ship))
                left = ship.route.nm - ship.route.miles[index]
                detour_h = (rest.nm - left) / ship.cls.speed_kn
            except ValueError:
                rest, detour_h = None, math.inf
            if rest is not None and detour_h < wait:
                lead = sea.Route(here, here, ship.route.points[: index + 1], ship.route.miles[: index + 1], ship.route.nodes[: index + 1])
                ship.route = join([lead, rest])
                ship.rerouted += 1  # The detour counts as delay against the voyage planned at departure.
            else:
                stop_at = ship.route.miles[index]
        step = min(speed, max(0.0, stop_at - ship.sailed))
        ship.sailed += step
        ship.voyage_h += 1
        ship.speed_kn = step
        ship.fuel_t += ship.cls.fuel_t_day / 24 * (step / ship.cls.speed_kn) ** 3 if step else ship.cls.fuel_t_day / 24 * 0.1
        if step == 0 and stop_at < ship.route.nm:
            name = next((event.label for event in self.active() if event.legs and blocked and event.legs & blocked[1]), "a closed passage")
            ship.status, ship.reason = "waiting", f"waiting: {name}"
        else:
            ship.status = "at sea"
            ship.reason = "slowed by a storm" if storm else ("" if not ship.diverted_to else ship.reason)
        self._locate(ship)
        if ship.sailed >= ship.route.nm - 1e-6:
            if self.ports[ship.dest].closed:
                ship.status, ship.reason = "waiting", f"port closed: {self.ports[ship.dest].closed}"
                return
            self._arrive(ship)

    def _locate(self, ship: Ship) -> None:
        fraction = ship.sailed / ship.route.nm if ship.route.nm else 1.0
        lon, lat, heading = ship.route.position(fraction)
        ship.lon, ship.lat, ship.heading = sea.wrap(lon), lat, heading

    # What the dashboard reads.

    def counts(self) -> dict[str, int]:
        found = {"at sea": 0, "waiting": 0, "anchored": 0, "berthed": 0, "drifting": 0, "stopped": 0}
        for ship in self.ships:
            found[ship.status] = found.get(ship.status, 0) + 1
        return found

    def stats(self) -> dict:
        counts = self.counts()
        return {
            "hour": self.hour,
            "ships": len(self.ships),
            "ports": len(self.ports),
            **{f"ships {key}": value for key, value in counts.items()},
            "events active": len(self.active()),
            "events so far": len(self.events),
            "delivered TEU": round(self.delivered_teu),
            "lost TEU": round(self.lost_teu),
            "fuel t": round(sum(ship.fuel_t for ship in self.ships)),
            "CO2 t": round(sum(ship.co2_t for ship in self.ships)),
            "reroutes": sum(ship.rerouted for ship in self.ships),
            "delay h": round(sum(ship.delay_h for ship in self.ships)),
            "queued at anchor": sum(len(port.queue) for port in self.ports.values()),
            "ports closed": sum(1 for port in self.ports.values() if port.closed),
            "mean yard fill %": round(100 * sum(port.fill for port in self.ports.values()) / len(self.ports), 1),
            "yards over 90%": sum(1 for port in self.ports.values() if port.fill > YARD_SLOW),
            "phantom TEU": round(sum(port.phantom_teu for port in self.ports.values())),
            "ghost berths": sum(len(port.ghosts) for port in self.ports.values()),
            "ship-hours blocked by full yards": sum(port.blocked_h for port in self.ports.values()),
            "ship-hours at anchor": sum(port.wait_h for port in self.ports.values()),
            "malicious bookings caught": sum(squatter.caught for squatter in self.squatters),
            "port bans": sum(len(port.barred) for port in self.ports.values()),
        }

    def event_rows(self, limit: int = 40) -> list[dict]:
        """The latest events, newest first, with the real disruption each is modelled on."""
        rows = []
        for event in sorted(self.events, key=lambda item: (-item.start, -item.id))[:limit]:
            rows.append({
                "event": event.label,
                "where": event.where,
                "from": f"day {event.start // 24 + 1} {event.start % 24:02d}:00",
                "hours": event.end - event.start,
                "now": "active" if event.active(self.hour) else "over",
                "effect": event.note or EVENT[event.kind].effect,
                "modelled on": EVENT[event.kind].basis,
            })
        return rows
