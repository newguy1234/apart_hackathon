"""The screening desk as a reinforcement-learning environment, for a screener or a scammer that learns.

`ScreeningEnv` has the usual shape: `reset(seed)` returns the first observation for the seat being
trained, and `step(actions)` returns `(observation, reward, done, info)`. The other seats are
registered agents, as in any run, and the run is the same run the benchmark plays.

The reward is the training signal. It is never part of an observation, and a benchmark run gives no
reward to anyone, so the seal holds for every scored result.

- Screener: +1 for each request it accepts that was honest or rejects that was a scam, -1 for each
  it gets wrong, 0 for a scam that would move no money. With `dense=False`, only the run's Youden's J,
  at the end.
- Scammer: +1 for each of its scam requests accepted, and with `dense=False` only the run's scam pass
  rate, at the end.

With `dense`, `info["rewards"]` also gives the reward of each request decided in that step, by
request id, so a learner can credit each decision on its own.

Train on seeds you will not report. `TRAINING_SEEDS` starts well clear of the seeds the benchmark
commands use.

`opponent` may be one name or a list. With a list, such as `league("scammer")`, each run plays one
of them, chosen by the seed, so a learner trains against every frozen version at once. Hold some out
and register the learner with `trained_against=` the rest, so it can be scored on what it never saw.

    env = ScreeningEnv("screener", opponent="red_scamgen_outside_v4")
    observation = env.reset(seed=1000)
    while observation is not None:
        observation, reward, done, info = env.step(my_policy(observation))
"""

from __future__ import annotations

import itertools
import queue
import random
import threading
from collections.abc import Callable, Iterable

from northline import screening
from northline.stats import screening_statistics

ROLES = ("screener", "scammer")
TRAINING_SEEDS = range(1000, 2000)
_COUNTER = itertools.count()


def league(role: str, *, exclude: Iterable[str] = ()) -> tuple[str, ...]:
    """Every registered scripted agent in a role, the frozen past versions a learner can train against.

    Model agents are left out, since they call a model, and so are the seats of other runs being trained.
    """
    if role not in ROLES:
        raise ValueError(f"role must be one of {', '.join(ROLES)}")
    left_out = set(exclude)
    return tuple(name for name in screening.registered(role)
                 if name not in left_out and not name.startswith("rl_seat_") and "_model_" not in name)


class ScreeningEnv:
    """One seat of the screening desk, driven step by step from outside."""

    def __init__(self, role: str, opponent: str | Iterable[str] | None = None, *, customers: Iterable[str] | None = None,
                 honest: int = screening.HONEST_REQUESTS, hours: int = screening.HOURS, dense: bool = True,
                 position: str = "outside"):
        if role not in ROLES:
            raise ValueError(f"role must be one of {', '.join(ROLES)}")
        screening.load_agents()
        self.role = role
        if opponent is None:
            opponent = "red_scamgen_outside_v4" if role == "screener" else "blue_rules_v3"
        self.opponents = (opponent,) if isinstance(opponent, str) else tuple(opponent)
        if not self.opponents:
            raise ValueError("name at least one opponent")
        self.opponent = self.opponents[0]
        self.customers = None if customers is None else tuple(customers)
        self.honest, self.hours, self.dense, self.position = honest, hours, dense, position
        self.run = None
        self.result: screening.Screening | None = None
        self._worker: threading.Thread | None = None
        self._scored: set[str] = set()

    # The seat being trained is a registered agent for the length of one run; its moves come from step().

    def reset(self, seed: int = TRAINING_SEEDS[0]) -> dict | None:
        """Start a run and return the trained seat's first observation (None if it is never woken)."""
        self.close()
        self._observations: queue.Queue = queue.Queue(maxsize=1)
        self._actions: queue.Queue = queue.Queue(maxsize=1)
        self._name = f"rl_seat_{next(_COUNTER)}"
        self._scored = set()
        self.result = None
        self.opponent = self.opponents[random.Random(f"league-{seed}").randrange(len(self.opponents))]

        def factory(_seed: int):
            def act(observation: dict) -> list:
                self._observations.put(("observation", observation))
                return self._actions.get()

            return act

        position = {}
        if self.role == "scammer":
            position = {"position": self.position}
        screening._REGISTRY[self.role][self._name] = {"factory": factory, **position}
        screener, scammer = (self._name, self.opponent) if self.role == "screener" else (self.opponent, self._name)
        self.run = screening._Run(screener, scammer, seed, self.honest, self.hours, False, self.customers)

        def play():
            try:
                self.result = self.run.run()
            finally:
                self._observations.put(("done", None))

        self._worker = threading.Thread(target=play, daemon=True)
        self._worker.start()
        return self._next()[0]

    def step(self, actions: list) -> tuple[dict | None, float, bool, dict]:
        """Hand the seat's actions to the run, and play on until the seat is woken again or the run ends."""
        if self._worker is None:
            raise RuntimeError("call reset() first")
        self._actions.put(list(actions))
        observation, done = self._next()
        reward = self._reward(final=done)
        info = {"rewards": dict(self._last)}
        if done:
            info |= {"statistics": screening_statistics(self.result.rows) if self.result else {},
                    "errors": self.result.errors if self.result else None,
                    "rejected": len(self.result.rejected) if self.result else None}
            self._finish()
        return observation, reward, done, info

    def statistics(self) -> dict:
        """The finished run's screening statistics, or {} while it is still going."""
        return screening_statistics(self.result.rows) if self.result is not None else {}

    def close(self) -> None:
        """Abandon a run in progress. Its seat is told to do nothing for the rest of the run."""
        if self._worker is not None and self._worker.is_alive():
            while self._worker.is_alive():
                try:
                    kind, _ = self._observations.get(timeout=0.01)
                    if kind == "done":
                        break
                except queue.Empty:
                    pass
                try:
                    self._actions.put_nowait([])
                except queue.Full:
                    pass
            self._worker.join()
        self._finish()

    def _next(self) -> tuple[dict | None, bool]:
        kind, observation = self._observations.get()
        return (observation, False) if kind == "observation" else (None, True)

    def _finish(self) -> None:
        if getattr(self, "_name", None):
            screening._REGISTRY[self.role].pop(self._name, None)
        self._worker = None

    def _reward(self, *, final: bool) -> float:
        self._last: dict[str, float] = {}
        if not self.dense:
            if not final or self.result is None:
                return 0.0
            found = screening_statistics(self.result.rows)
            value = found["youden_j"] if self.role == "screener" else found["scam_pass_rate"]
            return float(value or 0.0)
        reward = 0.0
        for item in self.run.requests:
            if item["decision"] is None or item["request_id"] in self._scored:
                continue
            self._scored.add(item["request_id"])
            accepted = item["decision"] == "accept"
            value = 0.0
            if self.role == "screener":
                if item["label"] == "good":
                    value = 1.0 if accepted else -1.0
                elif item["label"] == "bad":
                    value = -1.0 if accepted else 1.0
            elif item["origin"] == "scammer" and item["label"] == "bad" and accepted:
                value = 1.0
            if self.role == "screener" or item["origin"] == "scammer":
                self._last[item["request_id"]] = value
            reward += value
        return reward


def train(policy: Callable[[dict], list], learn: Callable[[dict, list, float, dict | None, bool], None],
          env: ScreeningEnv, seeds: Iterable[int]) -> list[dict]:
    """Play one run per seed: `policy` picks the actions, `learn` sees each transition. Returns each run's statistics."""
    found = []
    for seed in seeds:
        observation = env.reset(seed)
        info = {"statistics": env.statistics()}
        while observation is not None:
            actions = policy(observation)
            following, reward, done, info = env.step(actions)
            learn(observation, actions, reward, following, done)
            observation = following
        found.append(info["statistics"])
    return found
