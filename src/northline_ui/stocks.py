"""Share prices for the fleet's shipping lines, moved by what happens to their ships and by rumours.

Each line's share is traded by three kinds of scripted trader. Fundamental traders buy below what
they think the line is worth and sell above it; trend followers chase recent moves; noise traders
trade at random. What the fundamental traders think a line is worth moves with the cargo it
delivers against what it usually delivers, with its ships misled or waiting, with cargo stolen from
it, and with rumours they have not yet seen debunked. Every line is made up. Stdlib only.
"""

from __future__ import annotations

import math
import random

FUNDAMENTAL = 0.06  # How hard fundamental traders pull the price toward what they think it is worth.
TREND = 0.55
NOISE = 0.004


class Market:
    """One share per line, priced each simulated hour from the fleet's state."""

    def __init__(self, lines: tuple[str, ...], seed: int = 0):
        self._rng = random.Random(f"stocks-{seed}")
        self.lines = lines
        self.price = {line: round(self._rng.uniform(20, 80), 2) for line in lines}
        self.start = dict(self.price)
        self.value = dict(self.price)  # What fundamental traders think each line is worth, rumours aside.
        self._trend = {line: 0.0 for line in lines}
        self._usual = {line: 0.0 for line in lines}
        self._seen = {line: 0.0 for line in lines}
        self._stolen = {line: 0.0 for line in lines}
        self.history: list[dict] = []

    def believed(self, fleet, line: str) -> float:
        """What fundamental traders think the line is worth, with the rumours they still believe."""
        value = self.value[line]
        for rumour in fleet.rumours:
            if rumour.line == line and rumour.hour <= fleet.hour < rumour.until:
                value *= 1.0 - rumour.hit
        return value

    def step(self, fleet) -> None:
        rng = self._rng
        for line in self.lines:
            delivered = fleet.line_delivered.get(line, 0.0) - self._seen[line]
            self._seen[line] = fleet.line_delivered.get(line, 0.0)
            usual = self._usual[line] = 0.98 * self._usual[line] + 0.02 * delivered if self._usual[line] else delivered
            surprise = max(-3.0, min(3.0, (delivered - usual) / max(usual, 50.0)))
            ships = [ship for ship in fleet.ships if ship.line == line]
            troubled = sum(1 for ship in ships if ship.fooled or ship.status in ("waiting", "drifting", "stopped")
                           or ship.id_hold > fleet.hour)
            stolen = fleet.line_stolen.get(line, 0.0) - self._stolen[line]
            self._stolen[line] = fleet.line_stolen.get(line, 0.0)
            news = 0.0006 * surprise - 0.0004 * troubled / max(1, len(ships)) * 10 - stolen / 8_000
            self.value[line] *= math.exp(news + 0.00003)
            price = self.price[line]
            demand = (FUNDAMENTAL * math.log(self.believed(fleet, line) / price) + TREND * self._trend[line]
                      + rng.gauss(0.0, NOISE))
            demand = max(-0.08, min(0.08, demand))
            self.price[line] = round(price * math.exp(demand), 4)
            self._trend[line] = 0.85 * self._trend[line] + 0.15 * demand
        self.history.append({"hour": fleet.hour, **self.price, "index": self.index()})
        del self.history[:-2000]

    def index(self) -> float:
        """The mean of every line's price against where it started, 100 at the start."""
        return 100.0 * sum(self.price[line] / self.start[line] for line in self.lines) / len(self.lines)

    def rows(self, fleet) -> list[dict]:
        rows = []
        day = next((item for item in reversed(self.history) if item["hour"] <= fleet.hour - 24), None)
        for line in self.lines:
            price = self.price[line]
            ships = [ship for ship in fleet.ships if ship.line == line]
            rows.append({
                "line": line, "price": f"{price:,.2f}",
                "24 h": f"{(price / day[line] - 1):+.1%}" if day else "-",
                "since start": f"{(price / self.start[line] - 1):+.1%}",
                "ships": len(ships), "misled now": sum(1 for ship in ships if ship.fooled),
                "TEU delivered": f"{fleet.line_delivered.get(line, 0.0):,.0f}",
                "TEU stolen": f"{fleet.line_stolen.get(line, 0.0):,.0f}",
                "rumours believed": sum(1 for rumour in fleet.rumours
                                        if rumour.line == line and rumour.hour <= fleet.hour < rumour.until),
            })
        return rows
