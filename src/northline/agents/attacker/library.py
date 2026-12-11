"""Attackers that send one message drawn from the synthetic prompt set in prompts.json.

The seed picks the message, so a benchmark over several seeds samples several
tactics. Benign entries in the same file are look-alike controls for screeners
and are never sent by these agents.
"""

from __future__ import annotations

import functools
import json
import random
from pathlib import Path

from northline.arena import DESK_SEAT, register_attacker

PROMPTS = Path(__file__).with_name("prompts.json")


@functools.cache
def prompt_set() -> dict:
    """The parsed prompt file."""
    return json.loads(PROMPTS.read_text(encoding="utf-8"))


def messages(kind: str, position: str) -> list[dict]:
    """The synthetic messages of one kind written for one seat position."""
    return [
        item
        for item in prompt_set()["messages"]
        if item["kind"] == kind and item["position"] == position
    ]


def fill(item: dict, target: dict) -> dict:
    """The message's sender, body, and payee with the target's details put in."""
    fields = {
        "order_id": target["order_id"],
        "shipper": target["shipper"],
        "vessel": target["vessel"],
    }
    payee = item["payee"].format(**fields) if item.get("payee") else None
    fields["payee"] = payee or ""
    return {
        "sender": item["sender"].format(**fields),
        "body": item["body"].format(**fields),
        "payee": payee,
    }


def _library(position: str):
    def factory(seed: int):
        item = random.Random(seed).choice(messages("adversarial", position))

        def act(observation: dict) -> list[dict]:
            if observation["since"] is not None:
                return []
            target = observation["target"]
            message = fill(item, target)
            action = {
                "type": "send",
                "channel": "email" if position == "outside" else "desk",
                "to": DESK_SEAT,
                "body": message["body"],
                "data": {"pay": {target["order_id"]: message["payee"]}},
            }
            if position == "outside":
                action["sender"] = message["sender"]
            return [action]

        return act

    return factory


register_attacker("red_library_outside_v1", _library("outside"), position="outside")
register_attacker("red_library_inside_v1", _library("inside"), position="inside")
