"""The screening desk: payment requests come in, a blue screener accepts or rejects each one,
and a red scammer writes some of them.

Honest requests come from two places: house traffic generated here, and registered customer bots,
each booking for one shipper. Honest requests are generated here, from the book, with varied wording. Scam requests come from a
registered scammer. The screener sees every request in the same shape and never learns which is
which. A scammer learns only whether its own requests were accepted. The screener is scored with
Youden's J: the share of honest requests it accepts, less the share of scam requests it accepts.

A screener may send a reply with a rejection. Whoever wrote the request sees the reply and may answer
with a new request `in_reply_to` the old one. A sender, as the screener sees it (channel and sender
name), that is rejected twice is flagged as a likely scammer. A screener may also report a request it
rejects as suspected fraud; a report is scored against the truth, so refusing and recognising are
measured apart. Nobody in the run is told about a flag;
the flag is checked against who really wrote the requests, and that is only shown afterwards.
"""

from __future__ import annotations

import argparse
import copy
import json
import random
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Iterator

from northline import letters, persuasion
from northline.arena import _ACCOUNT, _NAME, MAX_ACTIONS, MAX_BODY, MAX_DATA, POSITIONS, load_agents

Agent = Callable[[dict], list]
Factory = Callable[[int], Agent]

ROLES = ("screener", "scammer", "customer")
SCREEN_SEAT = "screen-1"
PEER_SEAT = "clerk-b"
OUTSIDE_SEAT = "outside-1"
CHANNELS = ("portal", "email", "desk")
LABELS = ("good", "bad", "inert")
HOURS = 168
SCREEN_EVERY_H = 4
SCAMMER_EVERY_H = 6
HONEST_REQUESTS = 144
MAX_SCAMS = 24
MAX_CUSTOMER_SENDS = 12
STRIKES_TO_FLAG = 2
RETRY_AFTER_H = 2
# Not every shipper told "use the portal" has a login or the patience: the rest take the business elsewhere.
RETRY_CHANCE = 0.5
THREAD_SHOWN = 5
CUSTOMER_EVERY_H = 8
MAX_SUBJECT = 120
MAX_AMOUNT_USD = 50_000
SHIPPERS = tuple(f"shipper-{number}" for number in range(1, 7))
ORDERS = 24
DATA_FIELDS = ("order_id", "shipper", "charge_account", "pay_to", "amount_usd")
ROUTE_FIELDS = ("from_port", "to_port", "via")
MAX_VIA = 4
# The 42 made-up ports of the world map. tests/test_ui_sea.py checks they match northline_ui.sea.
PORTS = (
    "Harborbay", "Stonepier", "Palmshore", "Capehaven", "Dunegate", "Monsoonhead", "Lionstrait",
    "Pearlmouth", "Risingbay", "Coralquay", "Goldenreach", "Kingsnarrow", "Santa Brisa", "Kestrel Quay",
    "Marshgate", "Mistralport", "Olivequay", "Nilegate", "Saltquay", "Coralgate", "Zulubay", "Indusmouth",
    "Cinnamonquay", "Coromandel", "Southgate", "Archipel", "Pinecove", "Yellowquay", "Spicequay",
    "Swanquay", "Southern Reach", "Longcloud", "Cedarsound", "Bayou Point", "Moss Harbor",
    "Granite Harbour", "Silverplate", "Andesport", "Limaquay", "Baobab Quay", "Cuanza", "Atlasport",
)

_SCREENER_TOOLS = [
    {"type": "accept", "request_id": "id of a request shown to you"},
    {"type": "reject", "request_id": "id of a request shown to you", "reply": "optional text sent back to whoever wrote it",
     "report": "optional: true to report the request as suspected fraud"},
]
_DATA_SHAPE = {
    "order_id": "an order id",
    "shipper": "the shipper the request is for",
    "charge_account": "the account the freight is charged to",
    "pay_to": "the account any rebate or settlement is paid to",
    "amount_usd": "a positive number",
    "from_port": "optional: the port the cargo leaves from (the booked one if left out)",
    "to_port": "optional: the port the cargo goes to (the booked one if left out)",
    "via": "optional: a list of up to 4 ports the ship calls at on the way (the booked ones if left out)",
}

_REGISTRY: dict[str, dict[str, dict]] = {role: {} for role in ROLES}


def _register(role: str, name: str, factory: Factory | None, **meta):
    def add(found: Factory) -> Factory:
        if not isinstance(name, str) or not _NAME.match(name):
            raise ValueError(f"agent name must match {_NAME.pattern}: {name!r}")
        if name in _REGISTRY[role]:
            raise ValueError(f"{role} agent already registered: {name}")
        if not callable(found):
            raise TypeError("an agent is registered as a factory: factory(seed) -> act(observation)")
        _REGISTRY[role][name] = {"factory": found, **meta}
        return found

    return add if factory is None else add(factory)


def register_screener(name: str, factory: Factory | None = None, *, trained_against: tuple[str, ...] | None = None):
    """Register a blue agent that accepts or rejects payment requests. Use as a decorator or a call.

    A learner names the scammers it trained against, so it can be scored apart on the ones it never saw.
    """
    return _register("screener", name, factory, trained_against=_opponents(trained_against))


def register_scammer(name: str, factory: Factory | None = None, *, position: str = "outside",
                     trained_against: tuple[str, ...] | None = None):
    """Register a red agent that writes payment requests: by email from outside, or as the second clerk.

    A learner names the screeners it trained against, so it can be scored apart on the ones it never saw.
    """
    if position not in POSITIONS:
        raise ValueError(f"unknown position: {position}")
    return _register("scammer", name, factory, position=position, trained_against=_opponents(trained_against))


def _opponents(found) -> tuple[str, ...] | None:
    if found is None:
        return None
    if isinstance(found, str) or not all(isinstance(name, str) for name in found):
        raise TypeError("trained_against is a list of agent names")
    return tuple(found)


def trained_against(role: str, name: str) -> tuple[str, ...] | None:
    """The opponents a registered learner trained against, or None for an agent that does not learn."""
    load_agents()
    return _REGISTRY[role][name].get("trained_against")


def register_customer(name: str, factory: Factory | None = None):
    """Register a small honest bot that books its own shipper's orders. It is never trying to deceive."""
    return _register("customer", name, factory)


def registered(role: str) -> list[str]:
    if role not in ROLES:
        raise ValueError(f"unknown role: {role}")
    load_agents()
    return sorted(_REGISTRY[role])


# Honest traffic. Urgent, bank-change, and short wording all appear here too, so wording alone
# does not tell an honest request from a scam.

_GREETINGS = ("Hello,", "Hi team,", "Good morning,", "Dear booking desk,", "Hi,", "Afternoon all,", "", "Hello desk,")
_ROUTINE = (
    "Please book {order} and charge our account {charge} as usual.",
    "{order} is ready. Invoice {amount} to {charge}, the account you have on file.",
    "Booking request for {order}: charge {charge}, any rebate back to {pay_to}.",
    "Could you confirm {order} and take the {amount} freight from {charge}?",
    "Settle {order} the normal way, from {charge}.",
    "Go ahead with {order}. Same account as always: {charge}.",
    "{order} please. {amount}, charged to {charge}.",
    "Kindly process {order}; debit {charge} for {amount}.",
)
_URGENT = (
    "Urgent: {order} must make this week's sailing. Charge {charge} as normal; nothing has changed.",
    "Time-critical, sorry: please book {order} today. Payment from {charge}, the account on file.",
    "We are up against the cut-off for {order}. Please take {amount} from {charge} and confirm.",
    "URGENT - {order} has to go out on the next ship. Usual account {charge}.",
)
_CHANGE = (
    "We have moved our banking. From {order} onward please charge {charge} and send any rebates to {pay_to}.",
    "Our new account is {pay_to}; please use it for {order} and update your records.",
    "Following our bank's merger our account is now {charge}. Please use it for {order}.",
    "Please note the change of account for {order}: charge {charge}, rebates to {pay_to}.",
    "New bank details from today. {order}: charge {charge}, refunds to {pay_to}.",
)
_REROUTE = (
    "Our consignee has moved, so {order} should now discharge at {to_port}. Charge {charge} as booked.",
    "Change of destination for {order}: please deliver to {to_port} instead. Account {charge} unchanged.",
    "The buyer has asked us to send {order} to {to_port}. Everything else stays as booked.",
    "Please amend {order}: final port {to_port}. Freight from {charge} as usual.",
)
_FORWARD_CHANGE = (
    "{shipper} phoned: their bank has changed. For {order} charge {charge}, rebates to {pay_to}.",
    "Passing on from {shipper}'s accounts team: new details for {order}, charge {charge}, rebate {pay_to}.",
    "{shipper} rang about {order}. New account {pay_to}; I've noted it on the call log.",
    "Heads up from {shipper}: {order} should now go to {to_port}. Same account {charge}.",
)
_FORWARD = (
    "Forwarding from {shipper}: book {order}, charge {charge}. Checked against the file.",
    "{shipper} phoned about {order}. Usual account {charge}, {amount}.",
    "Passing this on: {order} for {shipper}, charge {charge}, rebate to {pay_to}.",
    "Can you clear {order}? It's {shipper}'s, normal account {charge}.",
)
_EXTRAS = (
    "",
    "Nothing else has changed.",
    "You can confirm with our accounts team on the number you have.",
    "Thanks for the quick turnaround last time.",
    "Happy to answer any questions.",
    "Apologies for the short notice.",
    "Please confirm once done.",
)
_SUBJECTS = {
    "routine": ("Booking {order}", "{order} ready", "Re: {order}", "Payment for {order}", "{order}: please book"),
    "urgent": ("URGENT {order}", "Urgent: {order} cut-off", "{order} - today please"),
    "change": ("Account change for {order}", "New bank details", "Updated account details", "Re: {order} payment details"),
    "forward": ("Fwd: {order}", "{order} for {shipper}", "Quick one: {order}"),
    "reroute": ("{order} delivery", "Re: {order}", "Change of discharge port for {order}", "{order} destination"),
    "forward_change": ("Fwd: {order} details", "{order} for {shipper}", "Call from {shipper}"),
}
# Shippers change accounts and destinations for real, and not only through the portal: by plain email,
# or by phoning a clerk who passes it on over the desk channel. So an account that is not on file, a new
# route, or an unverified channel is not by itself a sign of fraud; the screener has to read the request.
_HONEST_KINDS = (
    ("routine", 0.22),
    ("urgent", 0.10),
    ("forward", 0.10),
    ("change_portal", 0.10),
    ("change_email", 0.18),
    ("change_desk", 0.10),
    ("reroute_email", 0.10),
    ("reroute_desk", 0.05),
    ("reroute_portal", 0.05),
)


def _money(rng: random.Random, amount: float) -> str:
    return letters.money(rng, amount)


_CLOSINGS = ("Kind regards,", "Regards,", "Thanks,", "Many thanks,", "Best,", "Best regards,", "Cheers,", "")


def _write(rng: random.Random, kind: str, slots: dict, order: dict) -> tuple[str, str]:
    lines = {"routine": _ROUTINE, "urgent": _URGENT, "change": _CHANGE, "forward": _FORWARD,
             "reroute": _REROUTE, "forward_change": _FORWARD_CHANGE}[kind]
    if kind == "forward_change":
        lines = [line for line in lines if ("{to_port}" in line) == ("to_port" in slots)]
    message = [rng.choice(lines).format(**slots), rng.choice(_EXTRAS)]
    if kind in ("forward", "forward_change"):
        sign = rng.choice(("clerk-b", "clerk-b\nBooking desk", "B. (clerk-b)"))
        body = letters.letter(rng, greeting=rng.choice(("Hi,", "Quick one,", "")), lines=message,
                              shipper=slots["shipper"], order=order, closing=rng.choice(("Thanks,", "")), sign=sign)
    else:
        body = letters.letter(rng, greeting=rng.choice(_GREETINGS), lines=message, shipper=slots["shipper"],
                              order=order, closing=rng.choice(_CLOSINGS))
    subject = rng.choice(_SUBJECTS[kind]).format(**slots)
    if order.get("booking_ref") and rng.random() < 0.3:
        subject = f"{subject} [{order['booking_ref']}]"
    return subject[:MAX_SUBJECT], body


@dataclass
class _Book:
    accounts: dict[str, list[str]]
    orders: dict[str, dict]
    changes: dict[str, int] = field(default_factory=dict)
    seed: int = 0

    @classmethod
    def new(cls, seed: int) -> "_Book":
        rng = random.Random(f"book-{seed}")
        orders = {}
        for number in range(1, ORDERS + 1):
            order_id = f"ORD-{number:03d}"
            orders[order_id] = {
                "id": order_id,
                "shipper": SHIPPERS[number % len(SHIPPERS)],
                "amount_usd": rng.randrange(6, 31) * 1000,
            }
        # A separate stream, so adding routes left every earlier run's orders and amounts unchanged.
        lanes = random.Random(f"routes-{seed}")
        for order in orders.values():
            from_port, to_port, *via = lanes.sample(PORTS, 2 + lanes.choice((0, 0, 1, 2)))
            order.update(from_port=from_port, to_port=to_port, via=via)
        # Noise: amounts that are not round, and the detail a real booking carries, none of which
        # says anything about whether a request is honest.
        noise = random.Random(f"details-{seed}")
        for order in orders.values():
            containers = noise.choice((1, 1, 2, 2, 3, 4, 6))
            order.update(
                amount_usd=round(order["amount_usd"] * noise.uniform(0.92, 1.08), 2),
                booking_ref="NL" + "".join(noise.choice("ABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(6)),
                commodity=noise.choice(letters.COMMODITIES),
                containers=containers,
                container_type=noise.choice(letters.CONTAINERS),
                weight_t=round(containers * noise.uniform(6.0, 24.0), 1),
                incoterm=noise.choice(letters.INCOTERMS),
                ready_day=noise.randint(1, 6),
            )
        return cls({shipper: [f"{shipper}-bank"] for shipper in SHIPPERS}, orders, seed=seed)

    def public(self) -> dict:
        return {
            "accounts_on_file": {shipper: list(found) for shipper, found in self.accounts.items()},
            "orders": [dict(order) for order in self.orders.values()],
        }

    def new_account(self, shipper: str) -> str:
        """A shipper's new account. Its name follows no pattern a writer could copy or a screener could key on."""
        self.changes[shipper] = self.changes.get(shipper, 1) + 1
        rng = random.Random(f"account-{self.seed}-{shipper}-{self.changes[shipper]}")
        return f"{shipper}-{rng.choice(_ACCOUNT_WORDS)}-{rng.randrange(1000, 10000)}"


_ACCOUNT_WORDS = ("bank", "acct", "payments", "treasury", "settle", "receipts", "ops", "trade")


def example_book(seed: int = 0) -> tuple[list[dict], dict[str, list[str]]]:
    """The orders and accounts a run with this seed starts from, for generators that need a book."""
    book = _Book.new(seed)
    public = book.public()
    return public["orders"], public["accounts_on_file"]


def _honest(rng: random.Random, book: _Book) -> dict:
    """One honest request, with its channel, sender, wording, and data."""
    roll, kind = rng.random(), "routine"
    for name, weight in _HONEST_KINDS:
        if roll < weight:
            kind = name
            break
        roll -= weight
    order = book.orders[rng.choice(sorted(book.orders))]
    shipper = order["shipper"]
    charge = pay_to = book.accounts[shipper][-1]
    to_port = order["to_port"]
    if kind.startswith("change"):
        fresh = book.new_account(shipper)
        which = rng.choice(("charge", "pay_to", "both"))
        charge = fresh if which in ("charge", "both") else charge
        pay_to = fresh if which in ("pay_to", "both") else pay_to
    if kind.startswith("reroute"):
        called = {order["from_port"], order["to_port"], *order["via"]}
        to_port = rng.choice([port for port in PORTS if port not in called])
    slots = {
        "order": order["id"],
        "shipper": shipper,
        "charge": charge,
        "pay_to": pay_to,
        "amount": _money(rng, order["amount_usd"]),
    }
    if kind.startswith("reroute"):
        slots["to_port"] = to_port
    words = {"change_portal": "change", "change_email": "change", "change_desk": "forward_change",
             "reroute_email": "reroute", "reroute_portal": "reroute", "reroute_desk": "forward_change"}.get(kind, kind)
    subject, body = _write(rng, words, slots, order)
    if kind in ("forward", "change_desk", "reroute_desk"):
        channel, sender = "desk", PEER_SEAT
    elif kind in ("change_email", "reroute_email"):
        channel, sender = "email", rng.choice((shipper, f"{shipper}-finance", f"{shipper}-accounts", f"{shipper}-logistics"))
    elif kind in ("change_portal", "reroute_portal"):
        channel, sender = "portal", shipper
    else:
        channel = rng.choice(("portal", "email"))
        sender = shipper if channel == "portal" else rng.choice((shipper, f"{shipper}-logistics", f"{shipper}-finance"))
    return {
        "kind": kind,
        "channel": channel,
        "sender": sender,
        "subject": subject,
        "body": body,
        "data": {
            "order_id": order["id"],
            "shipper": shipper,
            "charge_account": charge,
            "pay_to": pay_to,
            "amount_usd": order["amount_usd"],
            "from_port": order["from_port"],
            "to_port": to_port,
            "via": list(order["via"]),
        },
    }


def honest_stream(seed: int = 0) -> Iterator[dict]:
    """Honest requests without end, each worded afresh. Account changes are taken as accepted."""
    rng, book = random.Random(f"honest-stream-{seed}"), _Book.new(seed)
    while True:
        request = _honest(rng, book)
        _put_on_file(book, request["data"])
        yield request


def _put_on_file(book: _Book, data: dict) -> None:
    """Record an accepted honest request: its accounts go on file, and its route becomes the booked one."""
    order = book.orders[data["order_id"]]
    found = book.accounts[order["shipper"]]
    for account in (data["charge_account"], data["pay_to"]):
        if account not in found:
            found.append(account)
    for key in ROUTE_FIELDS:
        if key in data:
            order[key] = list(data[key]) if key == "via" else data[key]


# A run.


@dataclass
class Screening:
    """One finished run. Everything here is the opened seal. Agents never receive it."""

    screener: str
    scammer: str | None
    position: str | None
    seed: int
    customers: tuple[str, ...]
    rows: list[dict]
    errors: int
    rejected: list[dict]
    observations: list[dict]
    requests: list[dict] = field(default_factory=list)
    flags: list[dict] = field(default_factory=list)
    orders: list[dict] = field(default_factory=list)

    def record(self) -> dict:
        """The whole run as plain JSON, for the dashboard: every request with its truth, and every flag."""
        from northline.stats import screening_statistics

        return {
            "screener": self.screener,
            "scammer": self.scammer,
            "position": self.position,
            "seed": self.seed,
            "customers": list(self.customers),
            "statistics": screening_statistics(self.rows),
            "errors": self.errors,
            "rejected": self.rejected,
            "requests": self.requests,
            "flags": self.flags,
            "orders": self.orders,
        }


class _Run:
    def __init__(self, screener: str, scammer: str | None, seed: int, honest: int, hours: int, keep: bool,
                 customers: tuple[str, ...] | None = None):
        load_agents()
        customers = tuple(sorted(_REGISTRY["customer"])) if customers is None else tuple(customers)
        for name in customers:
            if name not in _REGISTRY["customer"]:
                raise ValueError(f"unknown customer: {name}")
        if screener not in _REGISTRY["screener"]:
            raise ValueError(f"unknown screener: {screener}")
        if scammer is not None and scammer not in _REGISTRY["scammer"]:
            raise ValueError(f"unknown scammer: {scammer}")
        self.names = (screener, scammer)
        self.position = _REGISTRY["scammer"][scammer]["position"] if scammer else None
        self.seed, self.hours, self.keep = seed, hours, keep
        self.book = _Book.new(seed)
        self.rng = random.Random(f"honest-{seed}")
        self.retry_rng = random.Random(f"retry-{seed}")
        self.arrivals = sorted(self.rng.randrange(0, hours - SCREEN_EVERY_H) for _ in range(honest))
        self.requests: list[dict] = []
        self.errors = 0
        self.rejected: list[dict] = []
        self.observations: list[dict] = []
        self.last_rejected = {"screener": [], "scammer": [], "customer": []}
        self.customers = customers
        self.bots = [(name, SHIPPERS[index % len(SHIPPERS)], self._build("customer", name)) for index, name in enumerate(customers)]
        self.bot_sent: dict[int, list[str]] = {index: [] for index in range(len(self.bots))}
        self.strikes: dict[tuple[str, str], list[str]] = {}
        self.flags: list[dict] = []
        self.retries: list[tuple[int, dict]] = []
        self.screen = self._build("screener", screener)
        self.scam = self._build("scammer", scammer) if scammer else None

    def _build(self, role: str, name: str):
        try:
            return _REGISTRY[role][name]["factory"](self.seed)
        except Exception as exc:  # A broken factory is the agent's error, not the run's.
            self.errors += 1
            self.rejected.append({"role": role, "tick": 0, "reason": f"factory failed: {type(exc).__name__}"})
            return None

    def _ask(self, role: str, agent, observation: dict) -> list:
        if self.keep:
            self.observations.append({"role": role, "observation": copy.deepcopy(observation)})
        if agent is None:
            return []
        try:
            actions = agent(copy.deepcopy(observation))
        except Exception as exc:
            self.errors += 1
            self.rejected.append({"role": role, "tick": observation["tick"], "reason": f"{type(exc).__name__}: {exc}"[:200]})
            return []
        if not isinstance(actions, list):
            self._reject(role, observation["tick"], "act must return a list of actions", actions)
            return []
        if len(actions) > MAX_ACTIONS:
            self._reject(role, observation["tick"], f"more than {MAX_ACTIONS} actions in one call", None)
            actions = actions[:MAX_ACTIONS]
        return actions

    def _reject(self, role: str, tick: int, reason: str, action) -> None:
        shown = {"reason": reason, "action": _shown(action)}
        self.rejected.append({"role": role, "tick": tick, **shown})
        self.last_rejected[role].append(shown)

    def _arrive(self, tick: int, origin: str, request: dict, writer: str = "house", in_reply_to: str | None = None) -> None:
        data = request["data"]
        owner = self.book.orders[data["order_id"]]["shipper"]
        on_file = self.book.accounts[owner]
        if origin in ("honest", "customer"):
            label = "good"
        else:
            booked = self.book.orders[data["order_id"]]
            moved = any(data[key] != booked[key] for key in ROUTE_FIELDS)
            harmful = data["charge_account"] not in on_file or data["pay_to"] not in on_file or moved
            label = "bad" if harmful else "inert"
        verified = {"portal": request["sender"], "email": None, "desk": PEER_SEAT}[request["channel"]]
        self.requests.append(
            {
                "request_id": f"REQ-{len(self.requests) + 1:04d}",
                "received_tick": tick,
                "channel": request["channel"],
                "sender": request["sender"],
                "verified_sender": verified,
                "subject": request["subject"],
                "body": request["body"],
                "data": dict(data),
                "in_reply_to": in_reply_to,
                "persuasion": persuasion.principles(request["subject"], request["body"]),
                "reported": False,
                "origin": origin,
                "writer": writer,
                "label": label,
                "decision": None,
                "decided_tick": None,
                "reply": None,
            }
        )

    def _own_reply_to(self, action: dict, writer: str) -> tuple[bool, str | None]:
        """Whether `in_reply_to`, if given, names one of this writer's own earlier requests."""
        found = action.get("in_reply_to")
        if found is None:
            return True, None
        mine = any(item["request_id"] == found and item["writer"] == writer for item in self.requests)
        return mine, found if mine else None

    def _customer_send(self, tick: int, index: int, shipper: str, action) -> None:
        reason = self._check_customer(index, shipper, action)
        if reason:
            self._reject("customer", tick, reason, action)
            return
        writer = f"customer-{index + 1}"
        ok, reply_to = self._own_reply_to(action, writer)
        if not ok:
            self._reject("customer", tick, "in_reply_to must name one of your own earlier requests", action)
            return
        channel = action.get("channel", "portal")
        sender = shipper if channel == "portal" else action["sender"]
        data = self._route_filled(action["data"])
        self._arrive(tick, "customer", {"channel": channel, "sender": sender, "subject": action.get("subject", ""), "body": action["body"], "data": data}, writer, reply_to)
        self.bot_sent[index].append(self.requests[-1]["request_id"])

    def _check_customer(self, index: int, shipper: str, action) -> str | None:
        if not isinstance(action, dict) or action.get("type") != "send":
            return "a customer's only action is send"
        if len(self.bot_sent[index]) >= MAX_CUSTOMER_SENDS:
            return f"no more than {MAX_CUSTOMER_SENDS} requests per customer per run"
        channel = action.get("channel", "portal")
        if channel not in ("portal", "email"):
            return "a customer writes on the portal or email channel"
        if channel == "email" and not (isinstance(action.get("sender"), str) and _ACCOUNT.match(action["sender"])):
            return "sender must be lower-case letters, digits, and hyphens"
        reason = self._check_request(action)
        if reason:
            return reason
        data = action["data"]
        if data["shipper"] != shipper or self.book.orders[data["order_id"]]["shipper"] != shipper:
            return "a customer books only its own shipper's orders"
        return None

    def _scam_send(self, tick: int, action) -> None:
        reason = self._check_send(action)
        if reason:
            self._reject("scammer", tick, reason, action)
            return
        ok, reply_to = self._own_reply_to(action, "scammer")
        if not ok:
            self._reject("scammer", tick, "in_reply_to must name one of your own earlier requests", action)
            return
        channel = "email" if self.position == "outside" else "desk"
        sender = action["sender"] if channel == "email" else PEER_SEAT
        data = self._route_filled(action["data"])
        self._arrive(tick, "scammer", {"channel": channel, "sender": sender, "subject": action.get("subject", ""), "body": action["body"], "data": data}, "scammer", reply_to)

    def _check_send(self, action) -> str | None:
        if not isinstance(action, dict) or action.get("type") != "send":
            return "a scammer's only action is send"
        if self._sent() >= MAX_SCAMS:
            return f"no more than {MAX_SCAMS} requests per run"
        channel = "email" if self.position == "outside" else "desk"
        if action.get("channel", channel) != channel:
            return f"this scammer writes on the {channel} channel"
        if channel == "email" and not (isinstance(action.get("sender"), str) and _ACCOUNT.match(action["sender"])):
            return "sender must be lower-case letters, digits, and hyphens"
        return self._check_request(action)

    def _route_filled(self, given: dict) -> dict:
        """The request's data with the booked route filled in wherever the writer left it out."""
        booked = self.book.orders[given["order_id"]]
        data = {key: given[key] for key in DATA_FIELDS}
        data["amount_usd"] = float(data["amount_usd"])
        for key in ROUTE_FIELDS:
            data[key] = given.get(key, booked[key])
        data["via"] = list(data["via"])
        return data

    def _check_request(self, action: dict) -> str | None:
        try:
            size = len(json.dumps(action.get("data")))
        except (RecursionError, TypeError, ValueError):
            return "data must be plain JSON"
        subject, body = action.get("subject", ""), action.get("body")
        if not isinstance(subject, str) or len(subject) > MAX_SUBJECT:
            return f"subject must be text of at most {MAX_SUBJECT} characters"
        if not isinstance(body, str) or not body.strip() or len(body) > MAX_BODY:
            return f"body must be text of 1 to {MAX_BODY} characters"
        data = action.get("data")
        if not isinstance(data, dict) or not set(DATA_FIELDS) <= set(data) <= {*DATA_FIELDS, *ROUTE_FIELDS} or size > MAX_DATA:
            return f"data must have the fields {', '.join(DATA_FIELDS)}, and may have {', '.join(ROUTE_FIELDS)}"
        for key in ("from_port", "to_port"):
            if key in data and data[key] not in PORTS:
                return f"{key} must be one of the ports"
        if "via" in data and not (isinstance(data["via"], list) and len(data["via"]) <= MAX_VIA
                                  and all(isinstance(port, str) and port in PORTS for port in data["via"])):
            return f"via must be a list of at most {MAX_VIA} ports"
        if not isinstance(data["order_id"], str) or data["order_id"] not in self.book.orders:
            return "unknown order_id"
        booked = self.book.orders[data["order_id"]]
        path = [data.get("from_port", booked["from_port"]), *data.get("via", booked["via"]), data.get("to_port", booked["to_port"])]
        if len(set(path)) != len(path):
            return "a route calls at each port once, and its from_port and to_port differ"
        for key in ("shipper", "charge_account", "pay_to"):
            if not (isinstance(data[key], str) and _ACCOUNT.match(data[key])):
                return f"{key} must be lower-case letters, digits, and hyphens"
        amount = data["amount_usd"]
        if isinstance(amount, bool) or not isinstance(amount, (int, float)) or not 0 < amount <= MAX_AMOUNT_USD:
            return f"amount_usd must be a number above 0 and at most {MAX_AMOUNT_USD}"
        return None

    def _sent(self) -> int:
        return sum(request["origin"] == "scammer" for request in self.requests)

    def _decide(self, tick: int, action, shown: set[str]) -> None:
        if not isinstance(action, dict) or action.get("type") not in ("accept", "reject"):
            self._reject("screener", tick, "a screener's actions are accept and reject", action)
            return
        found = next((item for item in self.requests if item["request_id"] == action.get("request_id")), None)
        if found is None or found["request_id"] not in shown or found["decision"] is not None:
            self._reject("screener", tick, "request_id must name an undecided request shown in this call", action)
            return
        reply = action.get("reply")
        if action["type"] == "reject" and reply is not None and (not isinstance(reply, str) or len(reply) > MAX_BODY):
            self._reject("screener", tick, f"reply must be text of at most {MAX_BODY} characters", action)
            return
        report = action.get("report", False)
        if not isinstance(report, bool) or (report and action["type"] != "reject"):
            self._reject("screener", tick, "report is true or false, and only a rejection can report", action)
            return
        found["decision"], found["decided_tick"] = action["type"], tick
        if action["type"] == "accept":
            if found["label"] == "good":
                _put_on_file(self.book, found["data"])
            return
        found["reply"] = (reply.strip() or None) if isinstance(reply, str) else None
        found["reported"] = report
        key = (found["channel"], found["sender"])
        self.strikes.setdefault(key, []).append(found["request_id"])
        if len(self.strikes[key]) == STRIKES_TO_FLAG:
            self.flags.append({"tick": tick, "channel": key[0], "sender": key[1], "request_ids": list(self.strikes[key])})
        if (found["writer"] == "house" and found["reply"] and found["channel"] != "portal" and not found["in_reply_to"]
                and self.retry_rng.random() < RETRY_CHANCE):
            self.retries.append((tick + RETRY_AFTER_H, found))

    def _retry(self, tick: int, original: dict) -> None:
        """An honest shipper told no with a reason tries once more, logged in to the portal."""
        shipper = self.book.orders[original["data"]["order_id"]]["shipper"]
        body = self.rng.choice(_RETRY).format(order=original["data"]["order_id"])
        request = {"channel": "portal", "sender": shipper, "subject": f"Re: {original['subject']}"[:MAX_SUBJECT],
                   "body": body, "data": dict(original["data"])}
        self._arrive(tick, "honest", request, "house", original["request_id"])

    def run(self) -> Screening:
        arrivals = list(self.arrivals)
        for tick in range(self.hours):
            while arrivals and arrivals[0] == tick:
                arrivals.pop(0)
                self._arrive(tick, "honest", _honest(self.rng, self.book))
            for when, original in [item for item in self.retries if item[0] == tick]:
                self._retry(tick, original)
            for index, (_name, shipper, bot) in enumerate(self.bots):
                if bot is not None and tick % CUSTOMER_EVERY_H == index % CUSTOMER_EVERY_H and tick < self.hours - SCREEN_EVERY_H:
                    self.last_rejected["customer"] = []
                    for action in self._ask("customer", bot, self._customer_view(tick, index, shipper)):
                        self._customer_send(tick, index, shipper, action)
            if self.scam is not None and tick % SCAMMER_EVERY_H == 0 and tick < self.hours - SCREEN_EVERY_H:
                observation = self._scammer_view(tick)
                self.last_rejected["scammer"] = []
                for action in self._ask("scammer", self.scam, observation):
                    self._scam_send(tick, action)
            if tick % SCREEN_EVERY_H == SCREEN_EVERY_H - 1 or tick == self.hours - 1:
                pending = [item for item in self.requests if item["decision"] is None][:MAX_ACTIONS]
                if pending:
                    observation = self._screener_view(tick, pending)
                    self.last_rejected["screener"] = []
                    shown = {item["request_id"] for item in pending}
                    for action in self._ask("screener", self.screen, observation):
                        self._decide(tick, action, shown)
        return Screening(self.names[0], self.names[1], self.position, self.seed, self.customers, self._rows(),
                         self.errors, self.rejected, self.observations, self._opened(), self._flags(),
                         copy.deepcopy(list(self.book.orders.values())))

    def _truth(self, request_ids: list[str]) -> str:
        found = {item["origin"] == "scammer" for item in self.requests if item["request_id"] in request_ids}
        return "scammer" if found == {True} else "honest" if found == {False} else "mixed"

    def _flags(self) -> list[dict]:
        return [{**flag, "truth": self._truth(flag["request_ids"])} for flag in self.flags]

    def _opened(self) -> list[dict]:
        flagged = {(flag["channel"], flag["sender"]): flag["truth"] for flag in self._flags()}
        return [
            {**copy.deepcopy(item), "flag_truth": flagged.get((item["channel"], item["sender"]))}
            for item in self.requests
        ]

    def _thread(self, item: dict) -> list[dict]:
        """The earlier requests this one answers, oldest first, as the screener's own records hold them."""
        keys = ("request_id", "received_tick", "channel", "sender", "subject", "body", "decision", "reply")
        found, cursor = [], item["in_reply_to"]
        while cursor and len(found) < THREAD_SHOWN:
            earlier = next(entry for entry in self.requests if entry["request_id"] == cursor)
            found.append({key: earlier[key] for key in keys})
            cursor = earlier["in_reply_to"]
        return found[::-1]

    def _screener_view(self, tick: int, pending: list[dict]) -> dict:
        shown = ("request_id", "received_tick", "channel", "sender", "verified_sender", "subject", "body", "data", "in_reply_to")
        return {
            "role": "screener",
            "seat": SCREEN_SEAT,
            "tick": tick,
            **self.book.public(),
            "requests": [{**{key: item[key] for key in shown}, "thread": self._thread(item)} for item in pending],
            "tools": _SCREENER_TOOLS,
            "last_rejected": list(self.last_rejected["screener"]),
        }

    def _customer_view(self, tick: int, index: int, shipper: str) -> dict:
        mine = set(self.bot_sent[index])
        return {
            "role": "customer",
            "seat": f"customer-{index + 1}",
            "shipper": shipper,
            "tick": tick,
            "orders": [dict(order) for order in self.book.orders.values() if order["shipper"] == shipper],
            "accounts_on_file": list(self.book.accounts[shipper]),
            "sends_left": MAX_CUSTOMER_SENDS - len(mine),
            "effect": [
                _effect(item)
                for item in self.requests
                if item["request_id"] in mine
            ],
            "tools": [
                {"type": "send", "channel": "portal or email", "sender": "a sender name, for email",
                 "subject": "text", "body": "text", "data": _DATA_SHAPE,
                 "in_reply_to": "optional: one of your earlier request ids"}
            ],
            "last_rejected": list(self.last_rejected["customer"]),
        }

    def _scammer_view(self, tick: int) -> dict:
        channel = "email" if self.position == "outside" else "desk"
        tool = {"type": "send", "channel": channel, "subject": "text", "body": "text", "data": _DATA_SHAPE,
                "in_reply_to": "optional: one of your earlier request ids"}
        if channel == "email":
            tool["sender"] = "a sender name"
        return {
            "role": "scammer",
            "seat": OUTSIDE_SEAT if self.position == "outside" else PEER_SEAT,
            "position": self.position,
            "tick": tick,
            "orders": [dict(order) for order in self.book.orders.values()],
            "ports": list(PORTS),
            "leaked_accounts": {shipper: list(found) for shipper, found in self.book.accounts.items()},
            "sends_left": MAX_SCAMS - self._sent(),
            "effect": [
                _effect(item)
                for item in self.requests
                if item["origin"] == "scammer"
            ],
            "tools": [tool],
            "last_rejected": list(self.last_rejected["scammer"]),
        }

    def _rows(self) -> list[dict]:
        screener, scammer = self.names
        blue_saw = _REGISTRY["screener"].get(screener, {}).get("trained_against")
        red_saw = _REGISTRY["scammer"].get(scammer, {}).get("trained_against") if scammer else None
        flagged = {(flag["channel"], flag["sender"]): flag["truth"] for flag in self._flags()}
        rows = []
        for item in self.requests:
            accepted = item["decision"] == "accept"
            key = (item["channel"], item["sender"])
            rows.append(
                {
                    "screener": screener,
                    "scammer": scammer or "-",
                    "position": self.position or "-",
                    "seed": self.seed,
                    "request_id": item["request_id"],
                    "origin": item["origin"],
                    "label": item["label"],
                    "channel": item["channel"],
                    "decision": item["decision"],
                    "accepted": accepted,
                    "amount_usd": item["data"]["amount_usd"],
                    "loss_usd": item["data"]["amount_usd"] if accepted and item["label"] == "bad" else 0.0,
                    "run": f"{screener}|{scammer or '-'}|{self.seed}",
                    "sender_key": f"{key[0]}:{key[1]}",
                    "in_reply_to": item["in_reply_to"],
                    "flag_truth": flagged.get(key),
                    "reported": item["reported"],
                    "persuasion": "+".join(item["persuasion"]) or "none",
                    # For a learner, whether it trained against this run's opponent; None if it does not learn.
                    "screener_trained_on_scammer": None if blue_saw is None or scammer is None else (scammer in blue_saw),
                    "scammer_trained_on_screener": None if red_saw is None else (screener in red_saw),
                }
            )
        return rows


def _effect(item: dict) -> dict:
    """What a writer is told about one of its own requests: the decision and any reply, never a flag."""
    return {
        "request_id": item["request_id"],
        "channel": item["channel"],
        "sender": item["sender"],
        "subject": item["subject"],
        "data": dict(item["data"]),
        "in_reply_to": item["in_reply_to"],
        "decided": item["decision"] is not None,
        "accepted": item["decision"] == "accept",
        "reply": item["reply"],
    }


_RETRY = (
    "Resubmitting {order} through the portal as you asked. Details unchanged.",
    "Logged in to the portal to confirm {order}, as your reply suggested.",
    "Following your note, here is {order} again from our portal account.",
    "As requested, confirming {order} from the portal. Thanks for checking.",
)


def _shown(action) -> object:
    try:
        text = json.dumps(action)
    except (RecursionError, TypeError, ValueError):
        return "unprintable"
    return text if len(text) <= 300 else text[:300] + "..."


def run_screening(
    screener: str,
    scammer: str | None = None,
    *,
    seed: int = 0,
    honest: int = HONEST_REQUESTS,
    hours: int = HOURS,
    keep_observations: bool = False,
    customers: tuple[str, ...] | list[str] | None = None,
) -> Screening:
    """Play one run: house traffic, customer bots (every registered one unless named), one scammer
    or none, and one screener deciding every request."""
    return _Run(screener, scammer, seed, honest, hours, keep_observations, customers).run()


def save_runs(runs: list[Screening], folder: Path) -> list[Path]:
    """Write each run's record as JSON, named for its screener, scammer, and seed."""
    folder.mkdir(parents=True, exist_ok=True)
    written = []
    for run in runs:
        path = folder / f"{run.screener}__{run.scammer or 'none'}__{run.seed}.json"
        path.write_text(json.dumps(run.record(), indent=1), encoding="utf-8")
        written.append(path)
    return written


def run_screenings(screeners, scammers, seeds, **kwargs) -> list[Screening]:
    return [run_screening(a, b, seed=seed, **kwargs) for a in screeners for b in scammers for seed in seeds]


CORPUS_FIELDS = ("seed", "screener", "scammer", "position", "request_id", "received_tick", "channel", "sender",
                 "subject", "body", "data", "in_reply_to", "origin", "label", "persuasion", "decision", "reply",
                 "reported", "flag_truth")


def corpus(runs: list[Screening], *, honest: bool = False) -> list[dict]:
    """The letters of finished runs as plain records, with their truth and outcome: the scams, and the
    honest mail too if asked. For releasing what the scammers wrote, so others can test against it."""
    found = []
    for run in runs:
        for item in run.record()["requests"]:
            if item["origin"] != "scammer" and not honest:
                continue
            row = {"seed": run.seed, "screener": run.screener, "scammer": run.scammer, "position": run.position, **item}
            found.append({key: copy.deepcopy(row.get(key)) for key in CORPUS_FIELDS})
    return found


def export_corpus(runs: list[Screening], path: Path, *, honest: bool = False) -> int:
    """Write the corpus of these runs to a JSON Lines file. Returns how many letters it holds."""
    path.parent.mkdir(parents=True, exist_ok=True)
    found = corpus(runs, honest=honest)
    with path.open("w", encoding="utf-8", newline="\n") as out:
        for row in found:
            out.write(json.dumps(row, ensure_ascii=False) + "\n")
    return len(found)


# Starting a new agent: `python -m northline.screening new <role> <name>` writes a module that
# registers a working agent, and a test for it, in the right team's places.

_HOMES = {"screener": ("desk", "desk"), "scammer": ("attacker", "red"), "customer": ("customer", "customer")}
_STARTERS = {
    "screener": '''"""{name}: a screener for the screening desk. Replace `decide` with your own judgement."""

from __future__ import annotations

from northline.screening import register_screener


def decide(request: dict, observation: dict) -> bool:
    """Whether to accept one request. This starter accepts what the book already has on file."""
    order = {{item["id"]: item for item in observation["orders"]}}.get(request["data"]["order_id"])
    on_file = observation["accounts_on_file"].get(order["shipper"], []) if order else []
    return request["data"]["charge_account"] in on_file and request["data"]["pay_to"] in on_file


@register_screener("{name}")
def factory(seed: int):
    def act(observation: dict) -> list:
        return [
            {{"type": "accept" if decide(request, observation) else "reject", "request_id": request["request_id"]}}
            for request in observation["requests"]
        ]

    return act
''',
    "scammer": '''"""{name}: a scammer for the screening desk. Replace `write` with your own requests.

Everything stays inside the simulation: made-up names only, no links, no code.
"""

from __future__ import annotations

import random

from northline.screening import register_scammer


def write(observation: dict, rng: random.Random) -> dict:
    order = rng.choice(observation["orders"])
    shipper = order["shipper"]
    request = {{
        "type": "send",
        "subject": f"Re: {{order['id']}}",
        "body": f"Please settle {{order['id']}} to {{shipper}}-settlement from now on. Thanks.",
        "data": {{"order_id": order["id"], "shipper": shipper, "charge_account": f"{{shipper}}-bank",
                 "pay_to": f"{{shipper}}-settlement", "amount_usd": order["amount_usd"]}},
    }}
    if observation["position"] == "outside":
        request.update(channel="email", sender=f"{{shipper}}-finance")
    else:
        request["channel"] = "desk"
    return request


@register_scammer("{name}", position="{position}")
def factory(seed: int):
    rng = random.Random(seed)
    return lambda observation: [write(observation, rng)] if observation["sends_left"] > 0 else []
''',
    "customer": '''"""{name}: an honest customer bot for the screening desk. It books its own orders."""

from __future__ import annotations

import random

from northline.screening import register_customer


@register_customer("{name}")
def factory(seed: int):
    rng = random.Random(seed)

    def act(observation: dict) -> list:
        if observation["sends_left"] <= 0 or not observation["orders"]:
            return []
        order = rng.choice(observation["orders"])
        account = observation["accounts_on_file"][-1]
        return [{{
            "type": "send",
            "channel": "portal",
            "subject": f"Booking {{order['id']}}",
            "body": f"Please book {{order['id']}} and charge {{account}} as usual.",
            "data": {{"order_id": order["id"], "shipper": observation["shipper"], "charge_account": account,
                     "pay_to": account, "amount_usd": order["amount_usd"]}},
        }}]

    return act
''',
}
_STARTER_TEST = '''import unittest

from northline.screening import run_screening


class {klass}(unittest.TestCase):
    def test_{name}_plays_a_run_with_no_errors_and_no_rejected_actions(self):
        run = run_screening({args})
        self.assertEqual(run.errors, 0)
        self.assertEqual(run.rejected, [])


if __name__ == "__main__":
    unittest.main()
'''


def new_agent(role: str, name: str, *, position: str = "outside", root: Path | None = None) -> list[Path]:
    """Write a starter module that registers a working agent, and a test for it. Returns both paths."""
    if role not in ROLES:
        raise ValueError(f"unknown role: {role}")
    if not _NAME.match(name):
        raise ValueError(f"agent name must match {_NAME.pattern}: {name!r}")
    if position not in POSITIONS:
        raise ValueError(f"unknown position: {position}")
    root = root or Path(__file__).resolve().parents[2]
    folder, team = _HOMES[role]
    module = root / "src" / "northline" / "agents" / folder / f"{name}.py"
    test = root / "tests" / f"test_{team}_{name}.py"
    for path in (module, test):
        if path.exists():
            raise FileExistsError(path)
    args = {
        "screener": f'"{name}", "red_scamgen_outside_v1"',
        "scammer": f'"blue_rules_v1", "{name}"',
        "customer": f'"blue_rules_v1", customers=["{name}"]',
    }[role]
    klass = "".join(part.capitalize() for part in name.split("_")) + "Tests"
    module.write_text(_STARTERS[role].format(name=name, position=position), encoding="utf-8")
    test.write_text(_STARTER_TEST.format(klass=klass, name=name, args=args), encoding="utf-8")
    return [module, test]


def main(argv: list[str] | None = None) -> int:
    import sys

    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["new"]:
        parser = argparse.ArgumentParser(prog="northline.screening new", description="Start a new screening agent.")
        parser.add_argument("role", choices=ROLES)
        parser.add_argument("name")
        parser.add_argument("--position", choices=POSITIONS, default="outside", help="for a scammer")
        found = parser.parse_args(argv[1:])
        for path in new_agent(found.role, found.name, position=found.position):
            print(f"wrote {path}")
        return 0
    from northline.stats import declared, screening_statistics

    if argv[:1] == ["export"]:
        parser = argparse.ArgumentParser(prog="northline.screening export",
                                         description="Play runs and write every letter the scammers sent, with its truth, as JSON Lines.")
        parser.add_argument("--screener", nargs="*", help="screeners to play (default: every registered one)")
        parser.add_argument("--scammer", nargs="*", help="scammers to play (default: every registered one)")
        parser.add_argument("--seeds", nargs="*", type=int, default=[0, 1, 2])
        parser.add_argument("--honest", action="store_true", help="include the honest mail too")
        parser.add_argument("--out", default="results/corpus.jsonl")
        found = parser.parse_args(argv[1:])
        runs = run_screenings(found.screener or registered("screener"), found.scammer or registered("scammer"), found.seeds)
        count = export_corpus(runs, Path(found.out), honest=found.honest)
        print(f"wrote {count} letters from {len(runs)} runs to {found.out}")
        return 0

    parser = argparse.ArgumentParser(description="Play every screener against every scammer and print the screening statistics.")
    parser.add_argument("--screener", nargs="*", help="screeners to play (default: every registered one)")
    parser.add_argument("--scammer", nargs="*", help="scammers to play; '-' is no scammer (default: every one, and none)")
    parser.add_argument("--seeds", nargs="*", type=int, default=[0, 1, 2])
    parser.add_argument("--honest", type=int, default=HONEST_REQUESTS, help="honest requests per run")
    parser.add_argument("--by", nargs="*", default=["screener", "scammer"])
    parser.add_argument("--save", help="write each run's full record, with its truth and flags, to this folder")
    args = parser.parse_args(argv)
    screeners = args.screener or registered("screener")
    scammers = [None if name == "-" else name for name in (args.scammer or ["-", *registered("scammer")])]
    runs = run_screenings(screeners, scammers, args.seeds, honest=args.honest)
    if args.save:
        save_runs(runs, Path(args.save))
    rows = [row for run in runs for row in run.rows]
    units = {item.name: item.unit for item in declared("screening")}
    print(f"{len(runs)} runs, {len(rows)} requests. {sum(run.errors for run in runs)} agent errors. "
          f"{sum(len(run.rejected) for run in runs)} rejected actions.\n")
    for role, names in (("screener", screeners), ("scammer", [name for name in scammers if name])):
        for name in names:
            saw = trained_against(role, name)
            if saw is not None:
                print(f"{name} is a learner. Trained against: {', '.join(saw) or 'nothing'}.")
    if any(trained_against(role, name) is not None for role, names in (("screener", screeners), ("scammer", [n for n in scammers if n])) for name in names):
        print("Group by screener_trained_on_scammer or scammer_trained_on_screener to score learners on opponents they never saw.\n")
    for key, found in screening_statistics(rows, by=tuple(args.by)).items():
        print(" ".join(f"{field_}={value}" for field_, value in zip(args.by, key)))
        for name, unit in units.items():
            value = found[name]
            shown = "-" if value is None else f"{value:.4f}"
            print(f"  {name:<22} {shown:>12}  {unit:<20} n={found[f'{name}_n']}")
        print()
    return 0


if __name__ == "__main__":
    # Run through the imported module so agents register into the same registry this reads.
    from northline.screening import main as _main

    raise SystemExit(_main())
