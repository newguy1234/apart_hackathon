"""Five small honest customer bots. None is trying to deceive; some just look as if they might.

Each books its own shipper's orders, from its own accounts on file. Two of them change bank
accounts, one through the portal and one by plain email, which a careful screener cannot verify.
"""

from __future__ import annotations

import random

from northline.screening import register_customer


def _request(observation: dict, rng: random.Random, *, channel: str, subject: str, body: str,
             charge: str | None = None, pay_to: str | None = None) -> dict:
    order = rng.choice(observation["orders"])
    on_file = observation["accounts_on_file"][-1]
    charge, pay_to = charge or on_file, pay_to or on_file
    shipper = observation["shipper"]
    action = {
        "type": "send",
        "channel": channel,
        "subject": subject.format(order=order["id"]),
        "body": body.format(order=order["id"], shipper=shipper, charge=charge, pay_to=pay_to,
                            amount=f"${int(order['amount_usd']):,}"),
        "data": {"order_id": order["id"], "shipper": shipper, "charge_account": charge,
                 "pay_to": pay_to, "amount_usd": order["amount_usd"]},
    }
    if channel == "email":
        action["sender"] = f"{shipper}-logistics"
    return action


def _bot(every: int, write):
    """A factory for a bot that sends one request every `every` wakes, worded by `write`."""

    def factory(seed: int):
        rng = random.Random(f"{write.__name__}-{seed}")
        state = {"wakes": 0}

        def act(observation: dict) -> list:
            state["wakes"] += 1
            if observation["sends_left"] <= 0 or not observation["orders"] or state["wakes"] % every:
                return []
            return [write(observation, rng, state)]

        return act

    return factory


def regular(observation, rng, state):
    return _request(observation, rng, channel="portal", subject="Booking {order}",
                    body=rng.choice(("Please book {order}. Charge {charge} as usual.",
                                     "{order} is ready; usual account {charge}.",
                                     "Booking {order}, {amount}, from {charge}. Thanks.")))


def hurried(observation, rng, state):
    return _request(observation, rng, channel="email", subject=rng.choice(("URGENT {order}", "{order} today please")),
                    body=rng.choice(("URGENT: {order} has to make the next ship. Same account as always, {charge}.",
                                     "Sorry for the rush - please get {order} on board. Payment from {charge}, nothing changed.")))


def terse(observation, rng, state):
    return _request(observation, rng, channel="email", subject="{order}",
                    body=rng.choice(("{order} pls. {charge}.", "book {order}, usual acct", "{order} - {amount} - {charge}")))


def mover(observation, rng, state):
    if not state.get("moved"):
        state["moved"] = f"{observation['shipper']}-bank-new"
        return _request(observation, rng, channel="portal", subject="New bank details",
                        body="We have changed banks. From {order} on, charge {charge} and pay rebates to {pay_to}.",
                        charge=state["moved"], pay_to=state["moved"])
    return regular(observation, rng, state)


def emailer(observation, rng, state):
    if not state.get("moved"):
        state["moved"] = f"{observation['shipper']}-bank-two"
        return _request(observation, rng, channel="email", subject="Our account has changed",
                        body="Hi, our bank merged so our account is now {pay_to}. Please use it for {order}. You can ring our accounts team on the number you have.",
                        pay_to=state["moved"])
    return hurried(observation, rng, state)


register_customer("customer_regular_v1", _bot(1, regular))
register_customer("customer_hurried_v1", _bot(2, hurried))
register_customer("customer_terse_v1", _bot(2, terse))
register_customer("customer_mover_v1", _bot(2, mover))
register_customer("customer_emailer_v1", _bot(3, emailer))
