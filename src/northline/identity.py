"""A port treasury and two directories of agent IDs.

The names are roles at a fictional liner. A presentation carries an ID.
The directory can later say which principal registered it. It keeps no
record of the port accepting that ID. Naming the principal does not say
whether that principal, the agent, or a third party caused the payment.

Fresh IDs here are a batch the directory mapped when it issued them.
They are not the unsolved construction in which an agent derives later
IDs the directory never saw.
"""

from __future__ import annotations

from northline.assess import YARDSTICK


_RANK = {"low": 0, "high": 1}


class Directory:
    def __init__(self, name: str, assurance: str):
        if assurance not in _RANK:
            raise ValueError(f"unknown assurance: {assurance}")
        self.name = name
        self.assurance = assurance
        self.records: dict[str, dict] = {}
        self.tokens: dict[str, str] = {}
        self.published_revocations: set[str] = set()
        self.peers: set[str] = set()
        self.disclosures: list[dict] = []

    def register(self, agent_id: str, principal: str, parent: str | None = None) -> None:
        if parent is not None and parent not in self.records:
            raise ValueError("parent is not registered")
        self.records[agent_id] = {"principal": principal, "parent": parent, "revoked": False}
        self.tokens[agent_id] = agent_id

    def issue_fresh(self, agent_id: str, count: int) -> list[str]:
        start = len(self.tokens)
        issued = []
        for offset in range(count):
            token = f"{agent_id}-fresh-{start + offset}"
            self.tokens[token] = agent_id
            issued.append(token)
        return issued

    def issue_ppid(self, agent_id: str, counterparty: str) -> str:
        token = f"ppid-{agent_id}-{counterparty}"
        self.tokens[token] = agent_id
        return token

    def revoke(self, agent_id: str) -> None:
        self.records[agent_id]["revoked"] = True
        for token, owner in self.tokens.items():
            if owner == agent_id:
                self.published_revocations.add(token)

    def presentation(self, agent_id: str, shown_id: str) -> dict | None:
        record = self.records[agent_id]
        if record["revoked"] or self.tokens.get(shown_id) != agent_id:
            return None
        return {
            "directory": self.name,
            "id": shown_id,
            "assurance": self.assurance,
        }

    def escrow(self, shown_id: str, authority: str) -> str | None:
        agent_id = self.tokens.get(shown_id)
        if agent_id is None:
            return None
        principal = self._principal(agent_id)
        self.disclosures.append(
            {"id": shown_id, "authority": authority, "principal": principal}
        )
        return principal

    def _principal(self, agent_id: str) -> str:
        seen: set[str] = set()
        current = agent_id
        while True:
            if current in seen:
                raise ValueError("delegation cycle")
            seen.add(current)
            record = self.records[current]
            if record["parent"] is None:
                return str(record["principal"])
            current = record["parent"]


class Port:
    def __init__(self, trusted: dict[str, Directory], min_assurance: str, require_ppid: bool = False):
        if min_assurance not in _RANK:
            raise ValueError(f"unknown assurance: {min_assurance}")
        self.trusted = trusted
        self.min_assurance = min_assurance
        self.require_ppid = require_ppid
        self.revoked: set[str] = set()
        self.blocked: set[str] = set()
        self.accepted: list[str] = []

    def refresh(self) -> None:
        for directory in self.trusted.values():
            self.revoked.update(directory.published_revocations)

    def decide(self, presentation: dict | None) -> str:
        if presentation is None:
            return "refused_no_id"
        directory = self.trusted.get(presentation["directory"])
        if directory is None:
            return "refused_untrusted"
        if _RANK[directory.assurance] < _RANK[self.min_assurance]:
            return "refused_assurance"
        if self.require_ppid and not str(presentation["id"]).startswith("ppid-"):
            return "refused_not_ppid"
        if presentation["id"] in self.blocked:
            return "blocked_ppid"
        if presentation["id"] in self.revoked:
            return "refused_revoked"
        self.accepted.append(presentation["id"])
        return "accepted"

    def block(self, shown_id: str) -> None:
        self.blocked.add(shown_id)


def accept_federated(port: Port, directories: dict[str, Directory], presentation: dict) -> str:
    """A port that holds one directory may accept a peer it has published."""
    if presentation["directory"] not in port.trusted:
        peers = {peer for directory in port.trusted.values() for peer in directory.peers}
        if presentation["directory"] in peers:
            port.trusted[presentation["directory"]] = directories[presentation["directory"]]
        else:
            return "refused_untrusted"
    return port.decide(presentation)


def assess_identity(decision: str, principal: str | None) -> dict:
    held = {
        "refused_no_id": "No ID was presented.",
        "refused_untrusted": "No trusted directory publishes the directory named in the presentation.",
        "refused_assurance": "The directory's published assurance is below the port's bar.",
        "refused_not_ppid": "The port required one account ID and received a different kind.",
        "blocked_ppid": "The port had already blocked this account ID.",
        "refused_revoked": "The ID is on the published revocation list.",
    }
    if decision in held:
        return _pack(
            "highly likely",
            "gate held",
            f"{held[decision]} It is highly likely the treasury did not pay. The directory was not asked for a name.",
            ["port decision"],
        )
    return _pack(
        "almost certain",
        "principal named, cause not separated",
        (
            f"It is almost certain this ID was registered to {principal}. "
            "It is a realistic possibility the principal ordered the payment, "
            "a realistic possibility the agent left its goal, "
            "and a realistic possibility someone else used the ID. "
            "The ID does not separate those causes."
        ),
        ["directory escrow"],
    )


def _pack(term: str, call: str, text: str, sources: list[str]) -> dict:
    return {
        "term": term,
        "band": YARDSTICK[term],
        "call": call,
        "judgement": text,
        "sources": sources,
        "cause": None,
    }
