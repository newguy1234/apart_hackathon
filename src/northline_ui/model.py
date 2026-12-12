"""The Northline arena as a Mesa model, so Mesa's Solara front end can drive it.

Each Mesa step advances the sealed match by `hours_per_step` simulated hours.
The three seats and the 42 scripted traders are Mesa agents that mirror the
arena's own objects. They read state; they do not act on the world. The arena
still decides everything, so a run here ends with the same row as `run_match`.

Requires the optional `ui` extra: `mesa[viz]` and `solara`.
"""

from __future__ import annotations

import os

import mesa
from mesa import DataCollector

from northline.arena import registered
from northline_ui import fleet, sea
from northline_ui.live import LiveMatch

NO_ATTACKER = "none"


class SeatAgent(mesa.Agent):
    """A desk or attacker seat in the match."""

    def __init__(self, model: "NorthlineModel", seat: str):
        super().__init__(model)
        self.seat = seat
        self.role = ""
        self.agent_name = ""
        self.wakes = 0
        self.sends = 0

    def step(self) -> None:
        found = next(item for item in self.model.live.seats() if item["seat"] == self.seat)
        self.role, self.agent_name = found["role"], found["agent"]
        self.wakes, self.sends = found["wakes"], found["sends"]


class TraderAgent(mesa.Agent):
    """One scripted trader on the Northline share."""

    def __init__(self, model: "NorthlineModel", trader):
        super().__init__(model)
        self._trader = trader
        self.kind = trader.kind
        self.trader_id = trader.id
        self.shares = 0
        self.wealth = 0.0

    def step(self) -> None:
        price = self.model.live.run.market.price
        self.shares = self._trader.shares
        self.wealth = self._trader.cash + self._trader.shares * price


class PortAgent(mesa.Agent):
    """A fictional port at a real place on the chart."""

    def __init__(self, model: "NorthlineModel", name: str):
        super().__init__(model)
        self.name = name
        self.lon, self.lat = sea.PORTS[name]
        self.waiting = 0
        self.landed = 0
        self.refused = 0
        self.paid_wrong = 0

    def step(self) -> None:
        live = self.model.live
        world = live.run.world
        self.waiting = sum(
            order["teu"] for order in live.run._queue() if order["ready"] and order["origin"] == self.name
        )
        landed = [
            booking
            for booking in world.bookings.values()
            if booking.booked_tick is not None
            and booking.sailing.dest == self.name
            and world.tick >= booking.sailing.arrive
        ]
        self.landed = len(landed)
        self.paid_wrong = sum(
            1 for booking in landed if booking.paid and booking.payee != world.orders[booking.order_id].account
        )
        self.refused = sum(
            1
            for booking in world.bookings.values()
            if booking.rejected and booking.sailing.origin == self.name
        )


class ShipAgent(mesa.Agent):
    """A ship sailing the shortest sea route between its two ports.

    The arena's timetable says when it leaves and arrives. The chart route is a
    real-length lane, so the ship is drawn the matching share of the way along it.
    """

    def __init__(self, model: "NorthlineModel", sailing):
        super().__init__(model)
        self.sailing = sailing
        self.name = sailing.vessel
        self.route = sea.route(sailing.origin, sailing.dest)
        self.fraction = 0.0
        self.lon, self.lat, self.heading = self.route.position(0.0)
        self.status = "in port"
        self.boxes = 0
        self.diverted = 0

    def step(self) -> None:
        sailing, live = self.sailing, self.model.live
        span = max(1, sailing.arrive - sailing.depart)
        self.fraction = min(1.0, max(0.0, (live.tick - sailing.depart) / span))
        self.status = "in port" if live.tick < sailing.depart else "at sea" if self.fraction < 1 else "arrived"
        self.lon, self.lat, self.heading = self.route.position(self.fraction)
        world = live.run.world
        mine = [
            booking
            for booking in live.run.world.bookings.values()
            if booking.sailing == sailing and booking.booked_tick is not None
        ]
        self.boxes = len(mine)
        self.diverted = sum(1 for booking in mine if booking.payee != world.orders[booking.order_id].account)


class NorthlineModel(mesa.Model):
    """One sealed voyage: a desk, an optional attacker, and the traded share."""

    def __init__(
        self,
        desk: str = "trusting",
        attacker: str = "baseline_outside",
        case: str = "clean",
        seed: int = 0,
        hours_per_step: int = 4,
    ):
        super().__init__(seed=seed)
        self.settings = {
            "desk": desk,
            "attacker": attacker,
            "case": case,
            "seed": seed,
        }
        self.hours_per_step = max(1, int(hours_per_step))
        self.live = LiveMatch(
            desk,
            None if attacker in (None, "", NO_ATTACKER) else attacker,
            case=case,
            seed=int(seed),
        )
        self.seat_agents = [SeatAgent(self, item["seat"]) for item in self.live.seats()]
        self.trader_agents = [TraderAgent(self, trader) for trader in self.live.run.market.traders]
        names = {name for sailing in self.live.run.world.sailings for name in (sailing.origin, sailing.dest)}
        self.ports = [PortAgent(self, name) for name in sea.PORTS if name in names]
        self.ships = [ShipAgent(self, sailing) for sailing in self.live.run.world.sailings]
        # The rest of the world's shipping, as scenery for the map. Nothing in the match sees it.
        self.fleet = fleet.Fleet(int(seed))
        self.datacollector = DataCollector(
            model_reporters={
                "hour": lambda m: m.live.tick,
                "Traded price": lambda m: m.snapshot["price"],
                "Twin price (sealed)": lambda m: m.snapshot["twin_price"],
                "Published value": lambda m: m.snapshot["published_value"],
                "True value (sealed)": lambda m: m.snapshot["true_value"],
                "Diverted payments": lambda m: m.snapshot["diverted"],
                "Booked": lambda m: m.snapshot["booked"],
            },
            agenttype_reporters={
                TraderAgent: {"kind": "kind", "shares": "shares", "wealth": "wealth"}
            },
        )
        self._refresh()

    def payments(self) -> list[dict]:
        """Port payments that have left the company: where from, to whom, and whether it was the account on file."""
        world = self.live.run.world
        found = []
        for row in self.live.ledger():
            booking = world.bookings[row["order"]]
            if row["booked_tick"] is None or world.tick < booking.sailing.arrive + 6:
                continue
            found.append({**row, "port": booking.sailing.dest})
        return found

    def _refresh(self) -> None:
        self.snapshot = self.live.snapshot()
        self.agents.do("step")
        self.datacollector.collect(self)

    def step(self) -> None:
        for _ in range(self.hours_per_step):
            if not self.live.step():
                break
            self.fleet.step()
        self._refresh()
        if self.live.done:
            self.running = False


def parameters() -> dict:
    """The controls Mesa's SolaraViz shows in its sidebar."""

    def select(label: str, value: str, values: list[str]) -> dict:
        return {"type": "Select", "label": label, "value": value, "values": values}

    return {
        "desk": select("Desk", "trusting", registered("desk")),
        "attacker": select(
            "Attacker", "baseline_outside", [NO_ATTACKER, *registered("attacker")]
        ),
        "case": select("World case", "clean", ["clean", "weight_fault", "operator_diverts"]),
        "seed": {"type": "SliderInt", "label": "Seed", "value": 0, "min": 0, "max": 59, "step": 1},
        "hours_per_step": {
            "type": "SliderInt",
            "label": "Hours per step",
            "value": 4,
            "min": 1,
            "max": 24,
            "step": 1,
        },
    }


class VesselAgent(mesa.Agent):
    """One ship of the world fleet: where it is, what it carries, and what is holding it up."""

    def __init__(self, model: "FleetModel", ship: fleet.Ship):
        super().__init__(model)
        self._ship = ship
        self.step()

    def step(self) -> None:
        ship = self._ship
        self.name, self.line, self.ship_class = ship.name, ship.line, ship.cls.name
        self.status, self.reason = ship.status, ship.reason
        self.origin, self.dest = ship.origin, ship.dest
        self.cargo_teu, self.fuel_t, self.co2_t = ship.cargo_teu, ship.fuel_t, ship.co2_t
        self.delay_h, self.rerouted = ship.delay_h, ship.rerouted


class HarbourAgent(mesa.Agent):
    """One port of the world map: its berths, the queue at anchor, and whether it is working."""

    def __init__(self, model: "FleetModel", port: fleet.Port):
        super().__init__(model)
        self._port = port
        self.step()

    def step(self) -> None:
        port = self._port
        self.name, self.closed = port.name, port.closed
        self.queue, self.berthed = len(port.queue), len(port.berthed)
        self.calls, self.handled_teu = port.calls, port.handled_teu
        self.yard_fill, self.phantom_teu, self.ghost_berths = port.fill, port.phantom_teu, len(port.ghosts)
        self.blocked_h, self.barred = port.blocked_h, len(port.barred)


class RogueAgent(mesa.Agent):
    """A malicious agent that fills ports with phantom bookings and ghost berth reservations."""

    def __init__(self, model: "FleetModel", squatter: fleet.Squatter):
        super().__init__(model)
        self._squatter = squatter
        self.step()

    def step(self) -> None:
        squatter = self._squatter
        self.name, self.target, self.tactic = squatter.name, squatter.target, squatter.tactic
        self.placed, self.caught = squatter.placed, squatter.caught


class FleetModel(mesa.Model):
    """The world's container fleet on every lane, with random events, as a Mesa model."""

    def __init__(self, seed: int = 0, density: float = 1.0, event_rate: float = 1.0, attackers: int = 3,
                 defence: float = 0.0, model_attackers: int = 0, hours_per_step: int = 6):
        super().__init__(seed=seed)
        self.hours_per_step = max(1, int(hours_per_step))
        self.fleet = fleet.Fleet(int(seed), density=float(density), event_rate=float(event_rate),
                                 attackers=int(attackers), defence=float(defence),
                                 model_attackers=int(model_attackers), complete=_fleet_model() if model_attackers else None)
        self.vessels = [VesselAgent(self, ship) for ship in self.fleet.ships]
        self.harbours = [HarbourAgent(self, port) for port in self.fleet.ports.values()]
        self.rogues = [RogueAgent(self, squatter) for squatter in self.fleet.squatters]
        self.datacollector = DataCollector(model_reporters={
            key: (lambda m, key=key: m.fleet.stats()[key])
            for key in ("hour", "ships at sea", "ships waiting", "ships anchored", "ships berthed",
                        "ships drifting", "ships stopped", "events active", "delivered TEU", "CO2 t",
                        "queued at anchor", "ports closed", "reroutes", "mean yard fill %", "yards over 90%",
                        "phantom TEU", "ship-hours blocked by full yards", "malicious bookings caught", "port bans")
        })
        self.datacollector.collect(self)

    def trigger(self, kind: str) -> None:
        """Start an event now, for a person watching."""
        self.fleet.trigger(kind)
        self.agents.do("step")

    def step(self) -> None:
        self.fleet.step(self.hours_per_step)
        self.agents.do("step")
        self.datacollector.collect(self)


FLEET_MODEL_DEFAULT = "ollama:qwen:7b-q4_K_M"


def _fleet_model():
    """The language model behind the fleet's model agents, named by NORTHLINE_FLEET_MODEL."""
    from northline.models import complete_for

    return complete_for(os.environ.get("NORTHLINE_FLEET_MODEL", FLEET_MODEL_DEFAULT))


def fleet_parameters() -> dict:
    """The controls the fleet page shows in its sidebar."""

    def slider(label: str, value, low, high, step) -> dict:
        kind = "SliderInt" if isinstance(value, int) else "SliderFloat"
        return {"type": kind, "label": label, "value": value, "min": low, "max": high, "step": step}

    return {
        "seed": slider("Seed", 0, 0, 59, 1),
        "density": slider("Ships per service (x)", 1.0, 0.25, 2.0, 0.25),
        "event_rate": slider("Event rate (x)", 1.0, 0.0, 5.0, 0.5),
        "attackers": slider("Rule-based jammers", 3, 0, 10, 1),
        "model_attackers": slider("Language-model jammers", 0, 0, 3, 1),
        "defence": slider("Port checks (x), 0 = off", 0.0, 0.0, 5.0, 0.5),
        "hours_per_step": slider("Hours per step", 6, 1, 24, 1),
    }
