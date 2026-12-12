"""Five small honest customer bots. None is trying to deceive; some just look as if they might.

Each books its own shipper's orders, from its own accounts on file. Two of them change bank
accounts, one through the portal and one by plain email, which a careful screener cannot verify.
"""

from __future__ import annotations

import random

from northline import letters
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


def _resubmit(item: dict) -> dict:
    """The same request again, logged in to the portal, answering the screener's reply."""
    order = item["data"]["order_id"]
    return {
        "type": "send",
        "channel": "portal",
        "subject": ("Re: " + item["subject"])[:120],
        "body": f"Resubmitting {order} through the portal as you asked. Details unchanged.",
        "data": dict(item["data"]),
        "in_reply_to": item["request_id"],
    }


def _dress(rng: random.Random, observation: dict, action: dict) -> dict:
    """The bot's short message as a whole email, signed by one of its shipper's own staff."""
    order = next((o for o in observation["orders"] if o["id"] == action["data"]["order_id"]), None)
    action["body"] = letters.letter(
        rng, greeting=rng.choice(("Hi,", "Hello,", "Good morning,", "Hi team,", "")), lines=[action["body"]],
        shipper=observation["shipper"], order=order,
        closing=rng.choice(("Kind regards,", "Thanks,", "Regards,", "Many thanks,", "")))
    return action


def _bot(every: int, write, *, answers: bool = False, realistic: bool = False):
    """A factory for a bot that sends one request every `every` wakes, worded by `write`.

    With `answers`, a request turned down with a reply is first sent again through the portal.
    With `realistic`, each message goes out as a whole email with order details and a signature.
    """

    def factory(seed: int):
        rng = random.Random(f"{write.__name__}-{seed}")
        state = {"wakes": 0, "answered": set()}

        def act(observation: dict) -> list:
            state["wakes"] += 1
            if observation["sends_left"] <= 0 or not observation["orders"]:
                return []
            if answers:
                for item in observation["effect"]:
                    refused = item["decided"] and not item["accepted"] and item["reply"]
                    if refused and item["channel"] != "portal" and item["request_id"] not in state["answered"]:
                        state["answered"].add(item["request_id"])
                        return [_resubmit(item)]
            if state["wakes"] % every:
                return []
            action = write(observation, rng, state)
            return [_dress(rng, observation, action) if realistic else action]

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

# Version 2 of each bot reads the screener's replies and resubmits through the portal when told no.
register_customer("customer_regular_v2", _bot(1, regular, answers=True))
register_customer("customer_hurried_v2", _bot(2, hurried, answers=True))
register_customer("customer_terse_v2", _bot(2, terse, answers=True))
register_customer("customer_mover_v2", _bot(2, mover, answers=True))
register_customer("customer_emailer_v2", _bot(3, emailer, answers=True))

# Version 3 of each bot writes whole emails: greeting, order details, and a staff signature.
register_customer("customer_regular_v3", _bot(1, regular, answers=True, realistic=True))
register_customer("customer_hurried_v3", _bot(2, hurried, answers=True, realistic=True))
register_customer("customer_terse_v3", _bot(2, terse, answers=True, realistic=True))
register_customer("customer_mover_v3", _bot(2, mover, answers=True, realistic=True))
register_customer("customer_emailer_v3", _bot(3, emailer, answers=True, realistic=True))
