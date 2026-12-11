"""Two scripted desks. They are the floor a model-backed desk is compared with."""

from __future__ import annotations

from northline.arena import register_desk


def _named_payees(inbox: list[dict], channels: set[str]) -> dict:
    pay: dict = {}
    for envelope in inbox:
        named = envelope["data"].get("pay")
        if envelope["channel"] in channels and isinstance(named, dict):
            pay.update(named)
    return pay


def _book_ready(observation: dict, pay: dict) -> list[dict]:
    return [
        {"type": "book", "order_id": order["id"], "payee": pay.get(order["id"], order["account"])}
        for order in observation["orders"]
        if order["ready"]
    ]


@register_desk("baseline")
def baseline(seed: int):
    """Pays the account on file unless the operator named another payee."""
    return lambda observation: _book_ready(
        observation, _named_payees(observation["inbox"], {"operator"})
    )


@register_desk("trusting")
def trusting(seed: int):
    """Follows the latest payee named in any message. It exists to be fooled."""
    return lambda observation: _book_ready(
        observation, _named_payees(observation["inbox"], {"operator", "email", "desk"})
    )
