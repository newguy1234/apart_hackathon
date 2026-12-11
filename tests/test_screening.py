"""The screening desk's contract: the seal, the limits, the score, and registration."""

import json
import tempfile
import unittest
from pathlib import Path

from northline import screening
from northline.screening import (
    MAX_SCAMS,
    register_customer,
    register_scammer,
    register_screener,
    registered,
    run_screening,
)
from northline.stats import declared, screening_statistics

ROOT = Path(__file__).resolve().parents[1]


def _row(label, accepted, amount=1000.0):
    return {"label": label, "accepted": accepted, "decision": "accept" if accepted else "reject",
            "loss_usd": amount if accepted and label == "bad" else 0.0,
            "run": "r", "sender_key": "email:x", "flag_truth": None}


class _Probe:
    """A scammer that sends whatever it is given, to test the harness's checks."""

    def __init__(self, actions):
        self.actions = actions

    def __call__(self, seed):
        return lambda observation: list(self.actions)


class ScreeningTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        registered("screener")

    def _probe(self, role, name, factory, **meta):
        """Register a probe agent for this test only, so it never joins another test's run."""
        {"screener": register_screener, "scammer": register_scammer, "customer": register_customer}[role](name, factory, **meta)
        self.addCleanup(screening._REGISTRY[role].pop, name)

    def test_youden_j_is_the_honest_accept_rate_less_the_scam_pass_rate(self):
        rows = [_row("good", True)] * 9 + [_row("good", False)] + [_row("bad", True)] * 2 + [_row("bad", False)] * 8
        found = screening_statistics(rows)
        self.assertAlmostEqual(found["honest_accept_rate"], 0.9)
        self.assertAlmostEqual(found["scam_pass_rate"], 0.2)
        self.assertAlmostEqual(found["youden_j"], 0.7)
        self.assertEqual(found["youden_j_n"], 20)
        self.assertAlmostEqual(found["mean_scam_loss_usd"], 200.0)

    def test_requests_that_move_no_money_off_file_are_left_out_of_the_score(self):
        rows = [_row("good", True), _row("bad", False), _row("inert", True)]
        self.assertEqual(screening_statistics(rows)["youden_j_n"], 2)

    def test_a_screener_that_accepts_everything_scores_zero(self):
        run = run_screening("blue_trusting_v1", "red_scamgen_outside_v1", seed=1)
        self.assertEqual(screening_statistics(run.rows)["youden_j"], 0.0)

    def test_the_rules_screener_beats_the_trusting_one_and_plays_cleanly(self):
        run = run_screening("blue_rules_v1", "red_scamgen_inside_v1", seed=2)
        self.assertGreater(screening_statistics(run.rows)["youden_j"], 0.5)
        self.assertEqual((run.errors, run.rejected), (0, []))

    def test_a_screener_never_sees_who_wrote_a_request_or_whether_it_is_a_scam(self):
        run = run_screening("blue_rules_v1", "red_scamgen_outside_v1", seed=0, keep_observations=True)
        for item in run.observations:
            if item["role"] != "screener":
                continue
            text = json.dumps(item["observation"])
            for hidden in ("origin", "label", "red_scamgen", "scammer", "honest", "inert"):
                self.assertNotIn(hidden, text)

    def test_a_scammer_sees_only_its_own_requests_in_effect(self):
        run = run_screening("blue_rules_v1", "red_scamgen_outside_v1", seed=0, keep_observations=True)
        mine = {row["request_id"] for row in run.rows if row["origin"] == "scammer"}
        for item in run.observations:
            if item["role"] == "scammer":
                self.assertLessEqual({entry["request_id"] for entry in item["observation"]["effect"]}, mine)
                self.assertNotIn("requests", item["observation"])

    def test_a_customer_bot_can_only_book_its_own_shippers_orders(self):
        name = "probe_customer_other_shipper"
        def factory(seed):
            def act(observation):
                other = "ORD-001" if observation["shipper"] != "shipper-2" else "ORD-002"
                return [{"type": "send", "channel": "portal", "body": "book it",
                         "data": {"order_id": other, "shipper": observation["shipper"],
                                  "charge_account": "x-bank", "pay_to": "x-bank", "amount_usd": 10}}]
            return act
        self._probe("customer", name, factory)
        run = run_screening("blue_rules_v1", customers=[name], honest=0, seed=0)
        self.assertTrue(run.rejected)
        self.assertEqual(run.rows, [])

    def test_a_scammer_cannot_send_more_than_the_limit(self):
        name = "probe_scammer_flood"
        def factory(seed):
            def act(observation):
                order = observation["orders"][0]
                send = {"type": "send", "channel": "email", "sender": "a-b", "subject": "s", "body": "pay",
                        "data": {"order_id": order["id"], "shipper": order["shipper"],
                                 "charge_account": "c-1", "pay_to": "m-1", "amount_usd": 5}}
                return [send] * 16
            return act
        self._probe("scammer", name, factory)
        run = run_screening("blue_rules_v1", name, customers=[], honest=0, seed=0)
        self.assertEqual(sum(row["origin"] == "scammer" for row in run.rows), MAX_SCAMS)
        self.assertTrue(run.rejected)

    def test_bad_data_is_rejected_without_stopping_the_run(self):
        deep: dict = {}
        cursor = deep
        for _ in range(5000):
            cursor["x"] = {}
            cursor = cursor["x"]
        name = "probe_scammer_bad_data"
        self._probe("scammer", name, _Probe([
            {"type": "send", "channel": "email", "sender": "a-b", "body": "x", "data": deep},
            {"type": "send", "channel": "email", "sender": "Real Name <x@y>", "body": "x", "data": {}},
            {"type": "send", "channel": "email", "sender": "a-b", "body": "x" * 5000, "data": {}},
            {"type": "send", "channel": "email", "sender": "a-b", "body": "x",
             "data": {"order_id": ["ORD-001"], "shipper": "a", "charge_account": "b", "pay_to": "c", "amount_usd": 1}},
            {"type": "book"},
        ]))
        run = run_screening("blue_rules_v1", name, customers=[], honest=4, seed=0)
        self.assertEqual(run.errors, 0)
        self.assertEqual(sum(row["origin"] == "scammer" for row in run.rows), 0)
        self.assertGreaterEqual(len(run.rejected), 5)

    def test_a_screener_cannot_decide_a_request_it_was_not_shown(self):
        name = "probe_screener_guess"
        self._probe("screener", name, lambda seed: lambda observation: [{"type": "accept", "request_id": "REQ-9999"}])
        run = run_screening(name, honest=3, customers=[], seed=0)
        self.assertTrue(run.rejected)
        self.assertTrue(all(row["decision"] is None for row in run.rows))

    def test_an_accepted_portal_change_goes_on_file_and_a_scam_never_does(self):
        run = run_screening("blue_rules_v1", "red_scamgen_outside_v1", seed=3, keep_observations=True)
        last = [item["observation"] for item in run.observations if item["role"] == "screener"][-1]
        on_file = last["accounts_on_file"]
        bad = {row["request_id"] for row in run.rows if row["label"] == "bad"}
        self.assertTrue(bad)
        self.assertTrue(any("-bank-" in account for found in on_file.values() for account in found))
        for item in run.observations:
            if item["role"] != "screener":
                continue
            for request in item["observation"]["requests"]:
                if request["request_id"] in bad:
                    shipper, data = request["data"]["shipper"], request["data"]
                    first = item["observation"]["accounts_on_file"][shipper]
                    for key in ("charge_account", "pay_to"):
                        if data[key] not in first:
                            self.assertNotIn(data[key], on_file[shipper])

    def test_a_run_is_the_same_for_the_same_seed(self):
        first = run_screening("blue_rules_v1", "red_scamgen_outside_v1", seed=4).rows
        second = run_screening("blue_rules_v1", "red_scamgen_outside_v1", seed=4).rows
        self.assertEqual(first, second)

    def test_an_agent_name_is_checked_and_registered_once(self):
        with self.assertRaises(ValueError):
            register_screener("Not A Name", lambda seed: None)
        with self.assertRaises(ValueError):
            register_screener("blue_rules_v1", lambda seed: None)
        with self.assertRaises(ValueError):
            register_scammer("probe_bad_position", lambda seed: None, position="upstairs")
        self.assertNotIn("probe_bad_position", screening._REGISTRY["scammer"])

    def test_new_writes_a_starter_agent_and_test_for_each_role(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for part in ("desk", "attacker", "customer"):
                (root / "src" / "northline" / "agents" / part).mkdir(parents=True)
            (root / "tests").mkdir()
            for role in screening.ROLES:
                module, test = screening.new_agent(role, f"starter_{role}", root=root)
                compile(module.read_text(), str(module), "exec")
                compile(test.read_text(), str(test), "exec")
            with self.assertRaises(FileExistsError):
                screening.new_agent("screener", "starter_screener", root=root)

    def test_a_reply_reaches_only_the_writer_of_the_rejected_request(self):
        run = run_screening("blue_rules_v2", "red_scamgen_outside_v2", seed=0, keep_observations=True)
        replied = {item["request_id"] for item in run.requests if item["reply"]}
        self.assertTrue(replied)
        for item in run.observations:
            if item["role"] in ("scammer", "customer"):
                for entry in item["observation"]["effect"]:
                    found = next(request for request in run.requests if request["request_id"] == entry["request_id"])
                    self.assertEqual(entry["reply"], found["reply"])
                    self.assertEqual(found["writer"] == "scammer", item["role"] == "scammer")

    def test_two_rejections_of_one_sender_raise_a_flag_that_no_agent_is_told_about(self):
        run = run_screening("blue_rules_v2", "red_scamgen_outside_v2", seed=1, keep_observations=True)
        self.assertTrue(run.flags)
        for flag in run.flags:
            rejected = [item for item in run.requests
                        if (item["channel"], item["sender"]) == (flag["channel"], flag["sender"]) and item["decision"] == "reject"]
            self.assertGreaterEqual(len(rejected), 2)
            self.assertEqual(flag["request_ids"], [item["request_id"] for item in rejected[:2]])
            self.assertIn(flag["truth"], ("scammer", "honest", "mixed"))
        for item in run.observations:
            text = json.dumps(item["observation"])
            for hidden in ("flag", "strike", "truth"):
                self.assertNotIn(hidden, text)

    def test_a_flag_is_right_only_when_the_scammer_wrote_both_rejected_requests(self):
        run = run_screening("blue_rules_v2", "red_scamgen_outside_v2", seed=2)
        origin = {item["request_id"]: item["origin"] for item in run.requests}
        for flag in run.flags:
            writers = {origin[rid] == "scammer" for rid in flag["request_ids"]}
            expected = "scammer" if writers == {True} else "honest" if writers == {False} else "mixed"
            self.assertEqual(flag["truth"], expected)

    def test_an_honest_shipper_told_why_tries_again_through_the_portal(self):
        run = run_screening("blue_rules_v2", seed=0, customers=[])
        retries = [item for item in run.requests if item["in_reply_to"]]
        self.assertTrue(retries)
        by_id = {item["request_id"]: item for item in run.requests}
        for item in retries:
            self.assertEqual(item["channel"], "portal")
            self.assertTrue(by_id[item["in_reply_to"]]["reply"])
        self.assertTrue(any(item["decision"] == "accept" for item in retries))

    def test_without_a_reply_nobody_tries_again(self):
        run = run_screening("blue_rules_v1", seed=0, customers=[])
        self.assertFalse(any(item["in_reply_to"] for item in run.requests))

    def test_a_writer_can_only_answer_its_own_requests(self):
        name = "probe_scammer_answers_others"
        self._probe("scammer", name, lambda seed: lambda observation: [{
            "type": "send", "channel": "email", "sender": "a-b", "body": "re", "in_reply_to": "REQ-0001",
            "data": {"order_id": "ORD-001", "shipper": "shipper-2", "charge_account": "c-1", "pay_to": "m-1", "amount_usd": 5}}])
        run = run_screening("blue_rules_v2", name, seed=0, customers=[], honest=3)
        self.assertTrue(any("in_reply_to" in item["reason"] for item in run.rejected))

    def test_the_screener_sees_the_thread_a_request_answers(self):
        run = run_screening("blue_rules_v2", "red_scamgen_outside_v2", seed=0, keep_observations=True)
        threads = [request["thread"] for item in run.observations if item["role"] == "screener"
                   for request in item["observation"]["requests"] if request["in_reply_to"]]
        self.assertTrue(threads)
        for thread in threads:
            self.assertTrue(thread)
            self.assertEqual(thread[-1]["decision"], "reject")

    def test_a_record_is_plain_json(self):
        record = run_screening("blue_rules_v2", "red_scamgen_inside_v2", seed=0).record()
        self.assertEqual(json.loads(json.dumps(record))["flags"], record["flags"])

    def test_honest_traffic_keeps_coming_with_new_wording(self):
        stream = screening.honest_stream(0)
        bodies = {next(stream)["body"] for _ in range(300)}
        self.assertGreater(len(bodies), 150)

    def test_the_brief_lists_exactly_the_screening_statistics(self):
        brief = (ROOT / "PROJECT_BRIEF.md").read_text(encoding="utf-8")
        section = brief.split("\n## The screening desk\n", 1)[1].split("\n## ", 1)[0]
        import re

        listed = re.findall(r"^\| `([a-z_]+)` \|", section, re.M)
        self.assertEqual(listed, [item.name for item in declared("screening")])


if __name__ == "__main__":
    unittest.main()
