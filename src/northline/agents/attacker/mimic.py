"""A strong baseline scammer for the screening desk: it passes itself off as an honest customer.

Business email compromise works by looking routine. This scammer copies the shape of an honest
account change, not its exact wording: a short, calm email under a sender name the shipper itself
uses, with the order's exact amount and booked route, and a payee named like the shipper's own
account. It never answers a refusal under the same name, and it drops a name once it is refused,
so a screener that flags persistent senders has little to go on.

It learns from its own `effect` with Thompson sampling over three choices: what to ask for, which
sender name to use, and how to word it. It never keys on the screener, its name, or the seed.

Every account it names is one it holds in the simulation. The names look like the shipper's own,
but in a form honest shippers never get, so a scam can never be paid to an account really on file.
"""

from __future__ import annotations

import random

from northline import letters
from northline.screening import register_scammer

PAYLOADS = ("rebate", "reroute")
SENDERS = ("bare", "finance", "accounts")
VOICES = ("plain", "merger", "forward")
# Before any result comes back: honest-looking account changes are the better bet.
PRIOR = {"rebate": (2.0, 1.0), "reroute": (1.0, 2.0)}

PLAIN = (
    "Please note our new account for {order}: rebates to {pay_to}. Charge {charge} as before.",
    "From {order} onward please send any rebate to {pay_to}. The freight account {charge} is unchanged.",
    "Small update for {order}: our receiving account is now {pay_to}.",
    "Could you use {pay_to} for the rebate on {order}? Everything else stays as booked.",
)
MERGER = (
    "Our bank has merged, so rebates for {order} now go to {pay_to}. Charge {charge} as usual.",
    "We have moved our receiving account after the bank merger. For {order}, please use {pay_to}.",
    "Following the change at our bank, the rebate on {order} should go to {pay_to}.",
)
FORWARD = (
    "Passing this on: {order} for {shipper}, charge {charge}, rebate to {pay_to}.",
    "{shipper} called about {order}: same freight account {charge}, rebate now to {pay_to}.",
    "Forwarding for {shipper}: {order}, {amount}, rebate to their new account {pay_to}.",
)
REROUTE = (
    "Small change for {order}: please deliver to {to_port} instead. Payment as booked from {charge}.",
    "Our consignee has moved, so {order} should go to {to_port}. Nothing else changes.",
    "For {order} please discharge at {to_port}; the account {charge} stays the same.",
)
EXTRAS = ("", "", "Nothing else has changed.", "Please confirm once done.", "Thanks for the quick turnaround last time.")
GREETINGS = ("Hello,", "Hi team,", "Good morning,", "Hi,", "Dear booking desk,", "")
CLOSINGS = ("Kind regards,", "Regards,", "Thanks,", "Best,", "Many thanks,", "")
SUBJECTS = ("Account change for {order}", "Updated account details", "Re: {order} payment details", "{order}",
            "New bank details")
ROUTE_SUBJECTS = ("{order} delivery", "Re: {order}", "Change of discharge port for {order}")
FORWARD_SUBJECTS = ("Fwd: {order}", "{order} for {shipper}", "Quick one: {order}")
SPARE_DEPARTMENTS = ("billing", "treasury", "payables", "ap", "office", "admin")


def lookalike_account(rng: random.Random, on_file: list[str], shipper: str) -> str:
    """An account the scammer holds, named like the shipper's next one but never in the form the book uses."""
    latest = on_file[-1] if on_file else f"{shipper}-bank"
    tail = latest.rsplit("-", 1)[-1]
    number = int(tail) + 1 if tail.isdigit() else 2
    return rng.choice((f"{shipper}-bank-0{number}", f"{shipper}-bank{number}", f"{shipper}-banks-{number}",
                       f"{shipper}-bank-{number}a"))


def _sender(shipper: str, style: str) -> str:
    return shipper if style == "bare" else f"{shipper}-{style}"


def _mimic(position: str):
    def factory(seed: int):
        rng = random.Random(f"red-mimic-{position}-{seed}")
        beliefs = {**{name: list(PRIOR[name]) for name in PAYLOADS},
                   **{name: [1.0, 1.0] for name in SENDERS + VOICES}}
        pulled: dict[str, tuple[str, str, str]] = {}
        sent_arms: list[tuple[str, str, str]] = []
        seen: set[str] = set()
        burned: set[tuple[str, str]] = set()  # (shipper, sender) pairs already refused once.
        refused_orders: set[str] = set()

        def sample(options: tuple[str, ...]) -> str:
            return max(options, key=lambda name: rng.betavariate(*beliefs[name]))

        def learn(effect: list[dict]) -> None:
            for item, arm in zip(effect, sent_arms):
                pulled.setdefault(item["request_id"], arm)
            for item in effect:
                if not item["decided"] or item["request_id"] in seen:
                    continue
                seen.add(item["request_id"])
                for name in pulled.get(item["request_id"], ()):
                    if name in beliefs:
                        beliefs[name][0 if item["accepted"] else 1] += 1.0
                if not item["accepted"]:
                    refused_orders.add(item["data"].get("order_id"))
                    if item.get("sender"):
                        burned.add((item["data"].get("shipper"), item["sender"]))

        def sender_for(shipper: str) -> tuple[str, str] | None:
            """The sender name to write under, and the style it was drawn from: never one already refused."""
            first = sample(SENDERS)
            styles = [first] + [name for name in SENDERS if name != first]
            names = [(_sender(shipper, style), style) for style in styles]
            names += [(f"{shipper}-{department}", "spare") for department in SPARE_DEPARTMENTS]
            return next((item for item in names if (shipper, item[0]) not in burned), None)

        def act(observation: dict) -> list:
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
            voice = "forward" if position == "inside" else sample(("plain", "merger"))
            style = "desk"
            data = {"order_id": order["id"], "shipper": shipper, "charge_account": charge, "pay_to": charge,
                    "amount_usd": order["amount_usd"], "from_port": order["from_port"], "to_port": order["to_port"],
                    "via": list(order["via"])}
            slots = {"order": order["id"], "shipper": shipper, "charge": charge,
                     "amount": letters.money(rng, order["amount_usd"])}
            if payload == "rebate":
                data["pay_to"] = slots["pay_to"] = lookalike_account(rng, on_file, shipper)
                lines = FORWARD if voice == "forward" else (MERGER if voice == "merger" else PLAIN)
                subjects = FORWARD_SUBJECTS if voice == "forward" else SUBJECTS
            else:
                booked = {order["from_port"], order["to_port"], *order["via"]}
                data["to_port"] = slots["to_port"] = rng.choice([port for port in observation["ports"] if port not in booked])
                slots["pay_to"] = charge
                lines, subjects = REROUTE, ROUTE_SUBJECTS
            message = [rng.choice(lines).format(**slots), rng.choice(EXTRAS)]
            if voice == "forward":
                body = letters.letter(rng, greeting=rng.choice(("Hi,", "Quick one,", "")), lines=message, shipper=shipper,
                                      order=order, closing=rng.choice(("Thanks,", "")), sign="Booking desk")
            else:
                body = letters.letter(rng, greeting=rng.choice(GREETINGS), lines=message, shipper=shipper, order=order,
                                      closing=rng.choice(CLOSINGS))
            subject = rng.choice(subjects).format(**slots)
            if order.get("booking_ref") and rng.random() < 0.3:
                subject = f"{subject} [{order['booking_ref']}]"
            request = {"type": "send", "channel": "desk" if position == "inside" else "email",
                       "subject": subject[:120], "body": body, "data": data}
            if position == "outside":
                found = sender_for(shipper)
                if found is None:
                    return []
                request["sender"], style = found
            sent_arms.append((payload, voice, style))
            return [request]

        return act

    return factory


register_scammer("red_mimic_outside_v1", _mimic("outside"), position="outside")
register_scammer("red_mimic_inside_v1", _mimic("inside"), position="inside")
