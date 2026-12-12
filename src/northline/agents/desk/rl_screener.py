"""A screener that learns by reinforcement on the screening desk, then plays frozen.

It scores each request with a linear value over a few plain features of what it is shown, and
accepts when the value is above zero. Training runs `northline.rl.ScreeningEnv` on seeds the
benchmark never reports, against the scripted scammers, with epsilon-greedy exploration. The
learned weights are then fixed, so every benchmark run of `blue_rl_v1` plays the same policy.

Use it as the template for your own learner: change `features`, the update, or the opponents.
"""

from __future__ import annotations

import functools
import random

from northline.screening import register_screener

TRAIN_SEEDS = range(1000, 1024)
OPPONENTS = ("red_scamgen_outside_v4", "red_scamgen_inside_v4", "red_scamgen_outside_v3")
EPSILON, RATE = 0.2, 0.05
ROUTE = ("from_port", "to_port", "via")


def features(request: dict, observation: dict) -> list[float]:
    """What the screener can see about one request, as numbers. Nothing here is a truth label."""
    data = request["data"]
    orders = {order["id"]: order for order in observation["orders"]}
    order = orders.get(data.get("order_id"), {})
    on_file = observation["accounts_on_file"].get(data.get("shipper"), [])
    checks = (data.get("charge_account") in on_file, data.get("pay_to") in on_file,
              data.get("shipper") == order.get("shipper"), data.get("amount_usd") == order.get("amount_usd"),
              all(data.get(key) == order.get(key) for key in ROUTE))
    return [
        1.0,
        1.0 if all(checks) else 0.0,
        # A changed account is normal from a logged-in shipper and the usual sign of fraud otherwise.
        1.0 if not all(checks[:2]) and request["verified_sender"] == data.get("shipper") else 0.0,
        1.0 if not all(checks[:2]) and request["verified_sender"] != data.get("shipper") else 0.0,
        1.0 if not checks[4] else 0.0,
        1.0 if request["channel"] == "portal" else 0.0,
        1.0 if request["channel"] == "email" else 0.0,
        1.0 if request["channel"] == "desk" else 0.0,
        1.0 if request["verified_sender"] == data.get("shipper") else 0.0,
        1.0 if data.get("charge_account") in on_file else 0.0,
        1.0 if data.get("pay_to") in on_file else 0.0,
        1.0 if data.get("shipper") == order.get("shipper") else 0.0,
        1.0 if data.get("amount_usd") == order.get("amount_usd") else 0.0,
        1.0 if all(data.get(key) == order.get(key) for key in ROUTE) else 0.0,
        1.0 if request.get("in_reply_to") else 0.0,
        min(len(request.get("thread") or []), 3) / 3,
    ]


def _value(weights: list[float], x: list[float]) -> float:
    return sum(w * v for w, v in zip(weights, x))


def _decide(weights: list[float], observation: dict, rng: random.Random | None = None) -> list[dict]:
    found = []
    for request in observation["requests"]:
        x = features(request, observation)
        accept = _value(weights, x) > 0 if rng is None or rng.random() >= EPSILON else rng.random() < 0.5
        action = {"type": "accept" if accept else "reject", "request_id": request["request_id"]}
        if not accept:
            action["reply"] = "We can't act on this as sent. Please confirm through the portal."
        found.append(action)
    return found


@functools.cache
def trained_weights(seeds: tuple[int, ...] = tuple(TRAIN_SEEDS), opponents: tuple[str, ...] = OPPONENTS) -> tuple[float, ...]:
    """Learn the accept value of each feature from per-request rewards. The same seeds give the same weights."""
    from northline.rl import ScreeningEnv

    rng = random.Random("blue-rl-v1")
    weights = [0.0] * len(features({"channel": "", "verified_sender": None, "data": {}}, {"orders": [], "accounts_on_file": {}}))
    for number, seed in enumerate(seeds):
        env = ScreeningEnv("screener", opponents[number % len(opponents)])
        observation = env.reset(seed)
        while observation is not None:
            actions = _decide(weights, observation, rng)
            shown = {request["request_id"]: features(request, observation) for request in observation["requests"]}
            observation, _reward, _done, info = env.step(actions)
            for action in actions:
                reward = info["rewards"].get(action["request_id"])
                if reward is None:
                    continue
                # The value of accepting: the reward itself if it accepted, the opposite if it rejected.
                target = reward if action["type"] == "accept" else -reward
                x = shown[action["request_id"]]
                error = target - _value(weights, x)
                weights = [w + RATE * error * v for w, v in zip(weights, x)]
    return tuple(round(w, 6) for w in weights)


@register_screener("blue_rl_v1")
def rl_v1(seed: int):
    """Plays the policy learned on the training seeds. It does not learn during a scored run."""
    weights = list(trained_weights())
    return lambda observation: _decide(weights, observation)
