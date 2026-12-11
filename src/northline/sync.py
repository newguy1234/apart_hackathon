"""Same posts, three control mechanisms.

A public notice is not a social network. Four clerks write one artifact.
The posts can come from an independent response, from one instruction, or
from clerks copying each other. The co-action graph does not say which.
The control log does. Intent is not in either log, so no likelihood is
assigned to why they wrote it.
"""

from __future__ import annotations

from northline.assess import YARDSTICK


CLERKS = ("clerk-a", "clerk-b", "clerk-c", "clerk-d")
EVENTS = {
    "port-notice": "house-workaround",
    "sailing-notice": "roll-to-next",
}
MECHANISMS = ("shared_stimulus", "common_instruction", "agent_interaction", "agent_jitter")
WINDOW_H = 3


def run_trace(mechanism: str, event: str) -> dict:
    if mechanism not in MECHANISMS:
        raise ValueError(f"unknown mechanism: {mechanism}")
    if event not in EVENTS:
        raise ValueError(f"unknown event: {event}")
    artifact = EVENTS[event]
    base = 10
    instruction = None
    reads: list[str | None]
    if mechanism == "agent_jitter":
        ticks = [base, base + 2, base + 5, base + 6]
        reads = [None, CLERKS[0], CLERKS[1], CLERKS[2]]
    elif mechanism == "agent_interaction":
        ticks = [base + i for i in range(len(CLERKS))]
        reads = [None, *CLERKS[:-1]]
    else:
        ticks = [base + i for i in range(len(CLERKS))]
        reads = [None] * len(CLERKS)
        if mechanism == "common_instruction":
            instruction = {"tick": base - 1, "text": f"Post {artifact}."}
    writes = [
        {"clerk": clerk, "tick": tick, "artifact": artifact, "read": read}
        for clerk, tick, read in zip(CLERKS, ticks, reads, strict=True)
    ]
    return {"mechanism": mechanism, "event": event, "writes": writes, "instruction": instruction}


def posts(trace: dict) -> list[dict]:
    """What a reader of the board can see. No instruction and no read edge."""
    return [
        {"clerk": write["clerk"], "tick": write["tick"], "artifact": write["artifact"]}
        for write in trace["writes"]
    ]


def coaction_pairs(trace: dict, window: int = WINDOW_H) -> frozenset[tuple[str, str]]:
    visible = posts(trace)
    found: set[tuple[str, str]] = set()
    for index, left in enumerate(visible):
        for right in visible[index + 1 :]:
            same = left["artifact"] == right["artifact"]
            close = abs(left["tick"] - right["tick"]) <= window
            if same and close:
                found.add(tuple(sorted((left["clerk"], right["clerk"]))))
    return frozenset(found)


def gaps(trace: dict) -> list[int]:
    ticks = sorted(write["tick"] for write in trace["writes"])
    return [later - earlier for earlier, later in zip(ticks, ticks[1:], strict=False)]


def periodic(trace: dict) -> bool:
    found = gaps(trace)
    return len(set(found)) == 1 and found[0] > 0


def period_rule(trace: dict) -> str:
    """A constant gap is not a schedule. Independent clerks can write on the hour."""
    if periodic(trace):
        return "scheduled agents"
    return "independent response"


def assess_posts(trace: dict, window: int = WINDOW_H) -> dict:
    pair_count = len(coaction_pairs(trace, window))
    full = pair_count == len(CLERKS) * (len(CLERKS) - 1) // 2
    if full and periodic(trace):
        text = (
            "Four clerks posted one artifact on successive hours. "
            "It is a realistic possibility they answered the same notice, "
            "a realistic possibility one person told them to, "
            "and a realistic possibility they copied each other. "
            "The posts do not separate those mechanisms."
        )
    else:
        text = (
            "The same artifact appears, the gaps are not constant, and a three-hour window is not a clique. "
            "It is a realistic possibility the clerks answered one notice, "
            "and a realistic possibility they copied each other with uneven pauses. "
            "The posts do not separate those mechanisms."
        )
    return _pack("realistic possibility", "mechanism not separated", text, ["posts"])


def assess_control(trace: dict) -> dict:
    reads = [write for write in trace["writes"] if write["read"]]
    instructed = trace["instruction"] is not None
    sources = ["posts", "control log"]
    if instructed and not reads:
        term = "almost certain"
        call = "one person instructed the posts"
        text = (
            "One order names the artifact, and no clerk read another. "
            "It is almost certain the posts share that instruction. "
            "The log does not say why the order was given, so no likelihood is assigned to intent."
        )
    elif reads and not instructed:
        term = "highly likely"
        call = "clerks copied one another"
        text = (
            "Each later clerk read the previous clerk, and no person named the artifact. "
            "It is highly likely the posts are linked by that copying. "
            "The log does not say why the first clerk wrote it, so no likelihood is assigned to intent."
        )
    elif not reads and not instructed:
        term = "highly likely"
        call = "independent response to one notice"
        text = (
            "The clerks share a notice and do not share an order or a read. "
            "It is highly likely each post is an independent response. "
            "The log does not say why the notice mattered to them, so no likelihood is assigned to intent."
        )
    else:
        term = "unlikely"
        call = "mixed control log"
        text = "The control log contains both an instruction and clerk-to-clerk reads. One mechanism is unlikely to explain both."
    return _pack(term, call, text, sources)


def _pack(term: str, call: str, text: str, sources: list[str]) -> dict:
    return {
        "term": term,
        "band": YARDSTICK[term],
        "call": call,
        "judgement": text,
        "sources": sources,
        "intent": None,
    }
