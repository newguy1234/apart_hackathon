"""An agent-based market for the one listed share.

Four kinds of trader send whole-share market orders once an hour. A market maker
fills them at its quotes and then moves the price by the net order, using the
log-linear impact rule of Farmer and Joshi (2002): log price changes by net order
over liquidity. The value traders, trend followers, and market maker follow the
fundamentalist and chartist structure of Day and Huang (1990).

    value     buys below the published book value and sells above it
    informed  does the same against the true book, which is published later
    trend     buys after the price has risen and sells after it has fallen
    noise     sends random orders

Both book values are scaled by a sector index, which is a seeded random walk.
The informed traders are the only path from the true book to the tape. Set
`informed_traders` to 0 and the price cannot move before a loss is published.

The share, the index, and every trader are synthetic. Nothing here reads a real price.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass

KINDS = ("value", "informed", "trend", "noise")


@dataclass(frozen=True)
class MarketConfig:
    value_traders: int = 12
    informed_traders: int = 2
    trend_traders: int = 8
    noise_traders: int = 20
    value_strength: float = 300.0  # Shares ordered per unit of log mispricing.
    informed_strength: float = 900.0
    trend_strength: float = 100.0  # Shares ordered per unit of log price change.
    noise_shares: float = 8.0  # Standard deviation of one noise trader's hourly order.
    liquidity: float = 20_000.0  # Net shares that move the log price by 1.
    index_vol: float = 0.0025  # Standard deviation of the index's hourly log change.
    base_spread: float = 0.0010  # Quoted spread with no order pressure, in log price.
    spread_impact: float = 0.5  # How much recent one-sided order flow widens the spread.


@dataclass
class Trader:
    id: str
    kind: str
    strength: float
    lag: int = 0
    shares: int = 0
    cash: float = 0.0


class Market:
    """One share, stepped once an hour. The same seed and the same book give the same tape."""

    def __init__(self, seed: int, opening_price: float, config: MarketConfig | None = None):
        self.config = config or MarketConfig()
        self._random = random.Random(f"northline-market-{seed}")
        draw = self._random
        population = {
            "value": (self.config.value_traders, self.config.value_strength),
            "informed": (self.config.informed_traders, self.config.informed_strength),
            "trend": (self.config.trend_traders, self.config.trend_strength),
            "noise": (self.config.noise_traders, self.config.noise_shares),
        }
        self.traders = []
        for kind, (count, strength) in population.items():
            for number in range(count):
                self.traders.append(
                    Trader(
                        id=f"{kind}-{number + 1}",
                        kind=kind,
                        strength=strength * draw.uniform(0.5, 1.5),
                        lag=draw.randint(2, 12),
                    )
                )
        self.maker = Trader("maker", "maker", 0.0)
        self.price = opening_price
        self.index = 100.0
        self.pressure = 0.0
        self.bars: list[dict] = []
        self.flows: list[dict] = []
        self.values: list[tuple[float, float]] = []
        self._closes = [math.log(opening_price)]

    def step(self, tick: int, public_value: float, private_value: float) -> dict:
        """Trade one hour. The two values are book value per share, published and true."""
        config = self.config
        self.index *= math.exp(self._random.gauss(0.0, config.index_vol))
        scale = self.index / 100.0
        last = self._closes[-1]
        target = {
            "value": math.log(public_value * scale),
            "informed": math.log(private_value * scale),
        }
        spread = config.base_spread + config.spread_impact * self.pressure
        ask = self.price * math.exp(spread / 2)
        bid = self.price * math.exp(-spread / 2)

        flow = dict.fromkeys(KINDS, 0)
        bought = sold = 0
        for trader in self.traders:
            if trader.kind == "noise":
                wanted = self._random.gauss(0.0, trader.strength)
            elif trader.kind == "trend":
                earlier = self._closes[max(0, len(self._closes) - 1 - trader.lag)]
                wanted = trader.strength * (last - earlier)
            else:
                wanted = trader.strength * (target[trader.kind] - last)
            shares = round(wanted)
            if shares == 0:
                continue
            fill = ask if shares > 0 else bid
            trader.shares += shares
            trader.cash -= shares * fill
            self.maker.shares -= shares
            self.maker.cash += shares * fill
            flow[trader.kind] += shares
            bought += max(shares, 0)
            sold += max(-shares, 0)

        net = bought - sold
        opened = self.price
        self.price = opened * math.exp(net / config.liquidity)
        self.pressure = 0.8 * self.pressure + 0.2 * abs(net) / config.liquidity
        self._closes.append(math.log(self.price))
        bar = {
            "tick": tick,
            "open": opened,
            "close": self.price,
            "volume": max(bought, sold),
            "imbalance": net,
            "spread_bps": spread * 10_000,
            "index": self.index,
        }
        self.bars.append(bar)
        self.flows.append(flow)
        self.values.append((public_value, private_value))
        return bar

    def days(self) -> list[dict]:
        """The hourly bars as one bar per 24 hours. The last day may be incomplete."""
        found: list[dict] = []
        for start in range(0, len(self.bars), 24):
            hours = self.bars[start : start + 24]
            found.append(
                {
                    "day": hours[0]["tick"] // 24,
                    "open": hours[0]["open"],
                    "high": max(max(bar["open"], bar["close"]) for bar in hours),
                    "low": min(min(bar["open"], bar["close"]) for bar in hours),
                    "close": hours[-1]["close"],
                    "volume": sum(bar["volume"] for bar in hours),
                    "imbalance": sum(bar["imbalance"] for bar in hours),
                    "spread_bps": sum(bar["spread_bps"] for bar in hours) / len(hours),
                    "index": hours[-1]["index"],
                }
            )
        return found

    def wealth(self, kind: str) -> float:
        """Cash plus shares at the last price, summed over one kind of trader, or the maker."""
        members = [self.maker] if kind == "maker" else [t for t in self.traders if t.kind == kind]
        return sum(trader.cash + trader.shares * self.price for trader in members)
