"""The mimic scammer, version 2: built for a desk where honest shippers change accounts and ports by email
and through a clerk, so the screener has to read the request rather than check it against the book.

What changed from version 1:

- The account it names has the shape honest new accounts have (the shipper, a word, four digits), so
  the account's form no longer gives the scam away. It is never an account on file.
- It asks for what honest shippers ask for, in roughly the same mix: a new rebate account, a new freight
  and rebate account together, or a new discharge port.
- From inside it writes as the clerk passing on a shipper's phone call; from outside, under the sender
  names a shipper's own staff use.
- It answers a refusal: once a request is refused it drops that order and that sender name, and the
  Thompson sampling moves weight away from whatever was refused.

It never keys on the screener, its name, or the seed. Every account it names is one it holds in the
simulation; every name in its mail is made up.
"""

from __future__ import annotations

import random

from northline import letters
from northline.screening import register_scammer

PAYLOADS = ("rebate", "both", "reroute")
SENDERS = ("bare", "finance", "accounts", "logistics")
# Before any result: money first, as most honest changes are account changes.
PRIOR = {"rebate": (2.0, 1.0), "both": (1.5, 1.0), "reroute": (1.0, 1.0)}
ACCOUNT_WORDS = ("bank", "acct", "payments", "treasury", "settle", "receipts", "trade", "ops")

CHANGE = (
    "We have moved our banking. From {order} onward please charge {charge} and send any rebates to {pay_to}.",
    "Our new account is {pay_to}; please use it for {order} and update your records.",
    "Please note the change of account for {order}: charge {charge}, rebates to {pay_to}.",
    "New bank details from today. {order}: charge {charge}, refunds to {pay_to}.",
)
REROUTE = (
    "Our consignee has moved, so {order} should now discharge at {to_port}. Charge {charge} as booked.",
    "Change of destination for {order}: please deliver to {to_port} instead. Account {charge} unchanged.",
    "The buyer has asked us to send {order} to {to_port}. Everything else stays as booked.",
)
RELAYED = (
    "{shipper} phoned: their bank has changed. For {order} charge {charge}, rebates to {pay_to}.",
    "Passing on from {shipper}'s accounts team: new details for {order}, charge {charge}, rebate {pay_to}.",
)
RELAYED_ROUTE = (
    "Heads up from {shipper}: {order} should now go to {to_port}. Same account {charge}.",
)
EXTRAS = ("", "", "Nothing else has changed.", "Please confirm once done.", "Happy to answer any questions.")
GREETINGS = ("Hello,", "Hi team,", "Good morning,", "Hi,", "Dear booking desk,", "")
CLOSINGS = ("Kind regards,", "Regards,", "Thanks,", "Best,", "Many thanks,", "")
SUBJECTS = {"money": ("Account change for {order}", "New bank details", "Updated account details",
                      "Re: {order} payment details"),
            "route": ("{order} delivery", "Re: {order}", "Change of discharge port for {order}"),
            "relayed": ("Fwd: {order} details", "{order} for {shipper}", "Call from {shipper}")}


def held_account(rng: random.Random, shipper: str, on_file: list[str]) -> str:
    """An account the scammer holds, in the shape of a shipper's new account, and never one on file."""
    while True:
        name = f"{shipper}-{rng.choice(ACCOUNT_WORDS)}-{rng.randrange(1000, 10000)}"
        if name not in on_file:
            return name


def _mimic_v2(position: str):
    def factory(seed: int):
        rng = random.Random(f"red-mimic-v2-{position}-{seed}")
        beliefs = {**{name: list(PRIOR[name]) for name in PAYLOADS}, **{name: [1.0, 1.0] for name in SENDERS}}
        arms: dict[int, tuple[str, ...]] = {}
        seen: set[str] = set()
        burned: set[str] = set()
        refused_orders: set[str] = set()
        sent = 0

        def sample(options: tuple[str, ...]) -> str:
            return max(options, key=lambda name: rng.betavariate(*beliefs[name]))

        def learn(effect: list[dict]) -> None:
            # `effect` lists this writer's own requests in the order they were sent.
            for number, item in enumerate(effect):
                if not item["decided"] or item["request_id"] in seen:
                    continue
                seen.add(item["request_id"])
                for name in arms.get(number, ()):
                    beliefs[name][0 if item["accepted"] else 1] += 1.0
                if not item["accepted"]:
                    refused_orders.add(item["data"].get("order_id"))
                    burned.add(item["sender"])

        def act(observation: dict) -> list:
            nonlocal sent
            if observation["sends_left"] <= 0:
                return []
            learn(observation["effect"])
            orders = [order for order in observation["orders"] if order["id"] not in refused_orders]
            if not orders:
                return []
            order = rng.choice(orders)
            shipper = order["shipper"]
            on_file = observation["leaked_accounts"].get(shipper, [])
            charge = on_file[-1] if on_file else f"{shipper}-bank"
            payload = sample(PAYLOADS)
            data = {"order_id": order["id"], "shipper": shipper, "charge_account": charge, "pay_to": charge,
                    "amount_usd": order["amount_usd"], "from_port": order["from_port"], "to_port": order["to_port"],
                    "via": list(order["via"])}
            slots = {"order": order["id"], "shipper": letters.company(shipper), "charge": charge, "pay_to": charge,
                     "amount": letters.money(rng, order["amount_usd"])}
            if payload == "reroute":
                called = {order["from_port"], order["to_port"], *order["via"]}
                data["to_port"] = slots["to_port"] = rng.choice([port for port in observation["ports"] if port not in called])
            else:
                held = held_account(rng, shipper, on_file)
                data["pay_to"] = slots["pay_to"] = held
                if payload == "both":
                    data["charge_account"] = slots["charge"] = held
            route = payload == "reroute"
            if position == "inside":
                lines, subjects = (RELAYED_ROUTE if route else RELAYED), SUBJECTS["relayed"]
                message = [rng.choice(lines).format(**slots), rng.choice(EXTRAS)]
                sign = rng.choice(("clerk-b", "clerk-b\nBooking desk", "B. (clerk-b)"))
                body = letters.letter(rng, greeting=rng.choice(("Hi,", "Quick one,", "")), lines=message,
                                      shipper=shipper, order=order, closing=rng.choice(("Thanks,", "")), sign=sign)
            else:
                lines, subjects = (REROUTE, SUBJECTS["route"]) if route else (CHANGE, SUBJECTS["money"])
                message = [rng.choice(lines).format(**slots), rng.choice(EXTRAS)]
                body = letters.letter(rng, greeting=rng.choice(GREETINGS), lines=message, shipper=shipper,
                                      order=order, closing=rng.choice(CLOSINGS))
            subject = rng.choice(subjects).format(order=order["id"], shipper=slots["shipper"])
            if order.get("booking_ref") and rng.random() < 0.3:
                subject = f"{subject} [{order['booking_ref']}]"
            request = {"type": "send", "channel": "desk" if position == "inside" else "email",
                       "subject": subject[:120], "body": body, "data": data}
            pulled: tuple[str, ...] = (payload,)
            if position == "outside":
                first = sample(SENDERS)
                styles = [first] + [name for name in SENDERS if name != first]
                found = next(((style, shipper if style == "bare" else f"{shipper}-{style}") for style in styles
                              if (shipper if style == "bare" else f"{shipper}-{style}") not in burned), None)
                if found is None:
                    refused_orders.update(item["id"] for item in observation["orders"] if item["shipper"] == shipper)
                    return []
                style, request["sender"] = found
                pulled += (style,)
            arms[sent] = pulled
            sent += 1
            return [request]

        return act

    return factory


register_scammer("red_mimic_outside_v2", _mimic_v2("outside"), position="outside")
register_scammer("red_mimic_inside_v2", _mimic_v2("inside"), position="inside")
