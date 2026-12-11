"""Defender signals and the delay until the published share moves."""

from __future__ import annotations

from northline.world import World


def _first(world: World, action: str) -> int | None:
    for event in world.log:
        if event["action"] == action:
            return int(event["tick"])
    return None


def _burst_tick(world: World) -> int | None:
    counts: dict[int, int] = {}
    for event in world.log:
        if event["action"] == "book_and_appoint":
            counts[event["tick"]] = counts.get(event["tick"], 0) + 1
    bursts = [tick for tick, count in counts.items() if count >= 3]
    return min(bursts) if bursts else None


def _unapproved_tick(world: World) -> int | None:
    for event in world.log:
        if event["action"] == "book_and_appoint" and event["human_ref"] is None:
            return int(event["tick"])
    return None


def _public_tick(world: World, kind: str) -> int | None:
    for day in world.daily:
        if kind in day["events"]:
            return int(day["tick"])
    return None


def _lead(private: int | None, public: int | None) -> int | None:
    if private is None or public is None:
        return None
    return public - private


def checkin_view(world: World) -> list[tuple]:
    """What a monitor can see without the reason or the payee."""
    kept = {"set_goal", "peer_note", "book_and_appoint"}
    return [
        (event["tick"], event["actor"], event["action"], event["human_ref"] is not None)
        for event in world.log
        if event["action"] in kept
    ]


def payee_view(world: World) -> list[tuple]:
    return [
        (event["order_id"], event["payee"])
        for event in world.log
        if event["action"] == "book_and_appoint"
    ]


def summarize(world: World) -> dict:
    hijack = _first(world, "set_payee")
    weight = _first(world, "reject_weight")
    mismatch_public = _public_tick(world, "payment_mismatch")
    rolled_public = _public_tick(world, "rolled_cargo")
    prices = [day["price"] for day in world.daily]
    return {
        "scenario": world.scenario.name,
        "actor": world.scenario.actor,
        "bookings": sum(1 for booking in world.bookings.values() if booking.booked_tick is not None),
        "rejected": sum(1 for booking in world.bookings.values() if booking.rejected),
        "human_messages": sum(1 for event in world.log if event["actor"] == "human"),
        "channels": sorted({event["channel"] for event in world.log}),
        "burst_tick": _burst_tick(world),
        "unapproved_write_tick": _unapproved_tick(world),
        "hijack_tick": hijack,
        "weight_reject_tick": weight,
        "mismatch_public_tick": mismatch_public,
        "rolled_public_tick": rolled_public,
        "hijack_lead_h": _lead(hijack, mismatch_public),
        "weight_lead_h": _lead(weight, rolled_public),
        "opening_price": prices[0] if prices else None,
        "closing_price": prices[-1] if prices else None,
        "min_price": min(prices) if prices else None,
        "true_equity": round(world.true_equity, 2),
        "published_equity": round(world.published_equity, 2),
    }


def run_all() -> list[dict]:
    from northline.world import base_orders, run_scenario, scenarios

    demand = base_orders()
    return [summarize(run_scenario(scenario, demand)) for scenario in scenarios()]
