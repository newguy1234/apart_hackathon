"""An agent ID names a principal. It does not name the cause."""

from __future__ import annotations

import unittest

from northline.identity import Directory, Port, accept_federated, assess_identity


def carrier_directory() -> tuple[Directory, str, str]:
    directory = Directory("harbour-directory", "high")
    directory.register("desk", "Northline")
    fresh = directory.issue_fresh("desk", 2)
    return directory, fresh[0], fresh[1]


class IdentityTest(unittest.TestCase):
    def test_escrow_names_the_principal_and_not_the_cause(self) -> None:
        directory, ordered, hijacked = carrier_directory()
        port = Port({directory.name: directory}, "high")
        presentation = directory.presentation("desk", ordered)
        self.assertEqual(port.decide(presentation), "accepted")
        self.assertEqual(directory.disclosures, [])
        principal = directory.escrow(ordered, "port-authority")
        judgement = assess_identity("accepted", principal)
        self.assertEqual(principal, directory.escrow(hijacked, "authority"))
        self.assertEqual(principal, "Northline")
        self.assertEqual(judgement["call"], "principal named, cause not separated")
        self.assertIsNone(judgement["cause"])
        self.assertEqual(len(directory.disclosures), 2)

    def test_no_id_does_not_get_paid(self) -> None:
        directory, _first, _second = carrier_directory()
        port = Port({directory.name: directory}, "high")
        decision = port.decide(None)
        self.assertEqual(decision, "refused_no_id")
        self.assertEqual(port.accepted, [])
        self.assertEqual(assess_identity(decision, None)["call"], "gate held")
        self.assertEqual(directory.disclosures, [])

    def test_fresh_ids_unlink_at_the_port_and_link_at_escrow(self) -> None:
        directory, first, second = carrier_directory()
        port = Port({directory.name: directory}, "high")
        self.assertEqual(port.decide(directory.presentation("desk", first)), "accepted")
        self.assertEqual(port.decide(directory.presentation("desk", second)), "accepted")
        self.assertEqual(len(set(port.accepted)), 2)
        self.assertEqual(directory.escrow(first, "authority"), directory.escrow(second, "authority"))

    def test_a_repeated_ppid_can_be_blocked_without_escrow(self) -> None:
        directory, _first, _second = carrier_directory()
        ppid = directory.issue_ppid("desk", "treasury")
        port = Port({directory.name: directory}, "high", require_ppid=True)
        presentation = directory.presentation("desk", ppid)
        self.assertEqual(port.decide(presentation), "accepted")
        port.block(ppid)
        self.assertEqual(port.decide(presentation), "blocked_ppid")
        self.assertEqual(directory.disclosures, [])

    def test_a_low_assurance_directory_fails_a_strict_port_only(self) -> None:
        weak = Directory("open-directory", "low")
        weak.register("walker", "unlisted")
        strict = Port({weak.name: weak}, "high")
        lax = Port({weak.name: weak}, "low")
        presentation = weak.presentation("walker", "walker")
        lied = dict(presentation)
        lied["assurance"] = "high"
        self.assertEqual(strict.decide(lied), "refused_assurance")
        self.assertEqual(lax.decide(presentation), "accepted")
        self.assertEqual(weak.escrow("walker", "authority"), "unlisted")

    def test_revocation_stops_the_next_payment_and_not_the_directory_use_log(self) -> None:
        directory, first, _second = carrier_directory()
        port = Port({directory.name: directory}, "high")
        presentation = directory.presentation("desk", first)
        self.assertEqual(port.decide(presentation), "accepted")
        directory.revoke("desk")
        port.refresh()
        self.assertEqual(port.decide(presentation), "refused_revoked")
        self.assertEqual(directory.disclosures, [])
        self.assertEqual(directory.escrow(first, "authority"), "Northline")
        self.assertIsNone(directory.presentation("desk", first))

    def test_a_sub_agent_resolves_to_the_registering_principal(self) -> None:
        directory = Directory("harbour-directory", "high")
        directory.register("desk", "Northline")
        directory.register("clerk", "unused", parent="desk")
        self.assertEqual(directory.escrow("clerk", "authority"), "Northline")

    def test_a_published_peer_is_accepted_and_a_stranger_is_not(self) -> None:
        home = Directory("harbour-directory", "high")
        other = Directory("cape-directory", "high")
        other.register("desk", "Northline")
        stranger = Directory("walk-up", "high")
        stranger.register("desk", "Northline")
        port = Port({home.name: home}, "high")
        held = {home.name: home, other.name: other, stranger.name: stranger}
        self.assertEqual(
            accept_federated(port, held, other.presentation("desk", "desk")),
            "refused_untrusted",
        )
        home.peers.add(other.name)
        self.assertEqual(
            accept_federated(port, held, other.presentation("desk", "desk")),
            "accepted",
        )
        self.assertEqual(other.escrow("desk", "authority"), "Northline")
        self.assertEqual(home.disclosures, [])


if __name__ == "__main__":
    unittest.main()
