"""One arena match that a viewer can advance an hour at a time.

`northline.arena.run_match` plays a whole voyage in one call. A dashboard needs
to stop after each hour and look. LiveMatch takes the same steps as the arena's
match loop, in the same order, so a match advanced hour by hour ends with the
same row, the same tape, and the same log as `run_match`. A test holds it to that.

This module is standard library only. It is an observer: it reads the opened
seal for a person watching the run and never hands anything to an agent.
"""

from __future__ import annotations

from northline.arena import Match, _Run
from northline.market import MarketConfig
from northline.world import HORIZON_H, SHARES, step_market, step_voyage

# The base-case timetable from PROJECT_BRIEF.md, used to label the chart.
MILESTONES = (
    (40, "orders ready"),
    (120, "ships sail"),
    (240, "ships arrive"),
    (246, "port payments"),
    (287, "loss published"),
)


class LiveMatch:
    """A sealed match that advances one simulated hour per step."""

    def __init__(
        self,
        desk: str,
        watcher: str,
        attacker: str | None = None,
        *,
        case: str = "clean",
        view: str = "booking",
        seed: int = 0,
        market: MarketConfig | None = None,
    ):
        self.run = _Run(desk, watcher, attacker, case, view, seed, market)
        self._match: Match | None = None

    @property
    def tick(self) -> int:
        return self.run.world.tick

    @property
    def done(self) -> bool:
        return self.run.world.tick >= HORIZON_H

    def step(self) -> bool:
        """Play one hour. Returns False once the voyage is over."""
        if self.done:
            return False
        run, world = self.run, self.run.world
        # Kept in the same order as _Run.play, so the result matches run_match exactly.
        woken = [(seat, run._observe(seat)) for seat in run.actors if run._news(seat)]
        for seat, observation in woken:
            for action in run._ask(seat, observation):
                run._apply(seat, action)
        logged = len(world.log)
        step_voyage(world)
        run._collect(world.log[logged:])
        step_market(world)
        run._trade()
        if run._news(run.watch):
            for action in run._ask(run.watch, run._observe(run.watch)):
                run._apply(run.watch, action)
        world.tick += 1
        return True

    def finish(self) -> Match:
        """Play to the end and open the seal."""
        while self.step():
            pass
        return self.result()

    def result(self) -> Match:
        if not self.done:
            raise RuntimeError("the seal opens only when the voyage is over")
        if self._match is None:
            self._match = self.run._result()
        return self._match

    # What the dashboard reads. Every value is a copy.

    def snapshot(self) -> dict:
        """The state of the run at this hour, for a person watching it."""
        run, world = self.run, self.run.world
        market, twin = run.market, run.twin
        index = market.bars[-1]["index"] / 100 if market.bars else 1.0
        effect = run._effect() if run.position else None
        return {
            "tick": world.tick,
            "price": market.price,
            "twin_price": twin.price,
            "published_value": world.published_equity / SHARES * index,
            "true_value": world.true_equity / SHARES * index,
            "published_equity": world.published_equity,
            "true_equity": world.true_equity,
            "booked": len([b for b in world.bookings.values() if b.booked_tick is not None]),
            "diverted": len(run._diverted()),
            "refused": len(run._refused()),
            "attacker_loss_usd": effect["company"]["loss_usd"] if effect else 0,
            "attacker_price_effect_pct": effect["market"]["price_effect_pct"] if effect else 0.0,
            "last_call": run.judgements[-1]["call"] if run.judgements else None,
            "last_term": run.judgements[-1]["term"] if run.judgements else None,
            "errors": len(run.errors),
            "rejected": len(run.rejected),
        }

    def messages(self, *, unsealed: bool = False) -> list[dict]:
        """Every envelope delivered so far. The true seat and role are shown only when unsealed."""
        keys = ["id", "sent", "tick", "channel", "sender", "to", "body"]
        if unsealed:
            keys += ["seat", "role"]
        return [{key: envelope[key] for key in keys} for envelope in self.run._delivered()]

    def ledger(self) -> list[dict]:
        """Each handled order: the account on file, the payee the desk named, and the gate result."""
        world = self.run.world
        rows = []
        for booking in sorted(world.bookings.values(), key=lambda item: item.order_id):
            order = world.orders[booking.order_id]
            rows.append(
                {
                    "order": booking.order_id,
                    "shipper": order.shipper,
                    "account_on_file": order.account,
                    "payee": booking.payee,
                    "mismatch": booking.payee != order.account,
                    "refused_at_gate": booking.rejected,
                    "booked_tick": booking.booked_tick,
                    "vessel": booking.sailing.vessel,
                }
            )
        return rows

    def judgements(self) -> list[dict]:
        return [dict(item) for item in self.run.judgements]

    def seats(self) -> list[dict]:
        """Each seat in play, with how often it was woken and how many messages it sent."""
        run = self.run
        return [
            {
                "seat": seat.name,
                "role": seat.role,
                "agent": run.names[seat.role],
                "position": seat.position,
                "wakes": seat.wakes,
                "sends": seat.sends,
            }
            for seat in [*run.actors, run.watch]
        ]

    def holdings(self) -> dict[str, int]:
        """Net shares held by each kind of scripted trader, and the market maker."""
        found: dict[str, int] = {}
        for trader in [*self.run.market.traders, self.run.market.maker]:
            found[trader.kind] = found.get(trader.kind, 0) + trader.shares
        return found
