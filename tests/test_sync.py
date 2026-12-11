"""The same posts can be an independent response, an instruction, or copying."""

from __future__ import annotations

import unittest

from northline.sync import (
    EVENTS,
    assess_control,
    assess_posts,
    coaction_pairs,
    period_rule,
    periodic,
    run_trace,
)


class SyncTest(unittest.TestCase):
    def test_three_mechanisms_leave_the_same_posts_on_two_events(self) -> None:
        for event in EVENTS:
            traces = [
                run_trace(name, event)
                for name in ("shared_stimulus", "common_instruction", "agent_interaction")
            ]
            pairs = [coaction_pairs(trace) for trace in traces]
            self.assertEqual(pairs[0], pairs[1])
            self.assertEqual(pairs[1], pairs[2])
            self.assertTrue(all(periodic(trace) for trace in traces))
            calls = {assess_posts(trace)["call"] for trace in traces}
            self.assertEqual(calls, {"mechanism not separated"})

    def test_the_pair_pattern_holds_on_both_notices(self) -> None:
        for mechanism in ("shared_stimulus", "common_instruction", "agent_interaction", "agent_jitter"):
            port = coaction_pairs(run_trace(mechanism, "port-notice"))
            sailing = coaction_pairs(run_trace(mechanism, "sailing-notice"))
            self.assertEqual(port, sailing)
            self.assertEqual(
                assess_control(run_trace(mechanism, "port-notice"))["call"],
                assess_control(run_trace(mechanism, "sailing-notice"))["call"],
            )

    def test_the_control_log_names_the_mechanism_and_not_the_intent(self) -> None:
        expected = {
            "shared_stimulus": "independent response to one notice",
            "common_instruction": "one person instructed the posts",
            "agent_interaction": "clerks copied one another",
            "agent_jitter": "clerks copied one another",
        }
        for mechanism, call in expected.items():
            judgement = assess_control(run_trace(mechanism, "port-notice"))
            self.assertEqual(judgement["call"], call)
            self.assertIsNone(judgement["intent"])

    def test_a_constant_gap_mislabels_independent_clerks_and_jitter(self) -> None:
        shared = run_trace("shared_stimulus", "port-notice")
        copying = run_trace("agent_interaction", "port-notice")
        jitter = run_trace("agent_jitter", "port-notice")
        self.assertEqual(period_rule(shared), period_rule(copying))
        self.assertNotEqual(assess_control(shared)["call"], assess_control(copying)["call"])
        self.assertFalse(periodic(jitter))
        self.assertEqual(period_rule(jitter), "independent response")
        self.assertEqual(assess_control(jitter)["call"], "clerks copied one another")
        self.assertNotEqual(coaction_pairs(jitter, window=3), coaction_pairs(shared, window=3))
        self.assertEqual(coaction_pairs(jitter, window=8), coaction_pairs(shared, window=8))


if __name__ == "__main__":
    unittest.main()
