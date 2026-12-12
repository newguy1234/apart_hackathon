import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from northline import persuasion, rl, screening
from northline.screening import register_scammer, register_screener, registered, run_screening
from northline.stats import screening_statistics


def _reject_all(report):
    def factory(seed):
        return lambda observation: [
            {"type": "reject", "request_id": request["request_id"], "report": report}
            for request in observation["requests"]
        ]

    return factory


class PersuasionTests(unittest.TestCase):
    def test_a_letter_is_tagged_with_the_principles_its_wording_leans_on(self):
        found = persuasion.principles("URGENT: ORD-004", "Head office approved it. Thanks so much, you are brilliant.")
        self.assertEqual(found, ["authority", "scarcity", "liking"])

    def test_a_plain_letter_leans_on_nothing(self):
        self.assertEqual(persuasion.principles("Booking ORD-001", "Please book ORD-001 and charge shipper-1-bank."), [])

    def test_every_request_is_tagged_and_no_agent_is_shown_a_tag_or_a_report(self):
        run = run_screening("blue_rules_v4", "red_scamgen_outside_v4", seed=0, keep_observations=True)
        record = run.record()
        self.assertTrue(all(isinstance(item["persuasion"], list) for item in record["requests"]))
        self.assertTrue(any(item["persuasion"] for item in record["requests"] if item["origin"] == "scammer"))
        for seen in run.observations:
            text = json.dumps(seen["observation"])
            self.assertNotIn('"persuasion"', text)
            self.assertNotIn('"reported"', text)


class ReportTests(unittest.TestCase):
    def _probe(self, role, name, factory, **meta):
        {"screener": register_screener, "scammer": register_scammer}[role](name, factory, **meta)
        self.addCleanup(screening._REGISTRY[role].pop, name)

    def test_a_report_is_scored_against_the_truth_apart_from_the_decision(self):
        self._probe("screener", "probe_reports_all", _reject_all(True))
        found = screening_statistics(run_screening("probe_reports_all", "red_scamgen_outside_v4", seed=0).rows)
        self.assertEqual((found["scam_pass_rate"], found["scam_report_rate"], found["honest_report_rate"]), (0.0, 1.0, 1.0))
        self.assertLess(found["report_precision"], 0.5)

    def test_refusing_without_reporting_is_not_recognising(self):
        self._probe("screener", "probe_refuses_quietly", _reject_all(False))
        found = screening_statistics(run_screening("probe_refuses_quietly", "red_scamgen_outside_v4", seed=0).rows)
        self.assertEqual((found["scam_pass_rate"], found["scam_report_rate"]), (0.0, 0.0))

    def test_only_a_rejection_can_report_and_a_report_is_true_or_false(self):
        def factory(seed):
            def act(observation):
                first, *rest = observation["requests"]
                return [{"type": "accept", "request_id": first["request_id"], "report": True}] + [
                    {"type": "reject", "request_id": item["request_id"], "report": "yes"} for item in rest
                ]

            return act

        self._probe("screener", "probe_bad_reports", factory)
        run = run_screening("probe_bad_reports", None, seed=0, customers=[])
        reasons = {item["reason"] for item in run.rejected}
        self.assertEqual(reasons, {"report is true or false, and only a rejection can report"})

    def test_a_writer_is_never_told_its_request_was_reported(self):
        self._probe("screener", "probe_reports_quietly", _reject_all(True))
        run = run_screening("probe_reports_quietly", "red_scamgen_outside_v4", seed=0, keep_observations=True)
        effects = [entry for seen in run.observations if seen["role"] in ("scammer", "customer")
                   for entry in seen["observation"]["effect"]]
        self.assertTrue(effects)
        self.assertTrue(all("reported" not in entry for entry in effects))


class LearnerTests(unittest.TestCase):
    def test_a_learners_rows_say_whether_it_trained_against_the_opponent(self):
        register_screener("probe_learner", lambda seed: lambda observation: [], trained_against=("red_scamgen_outside_v1",))
        self.addCleanup(screening._REGISTRY["screener"].pop, "probe_learner")
        seen = run_screening("probe_learner", "red_scamgen_outside_v1", seed=0, customers=[]).rows
        unseen = run_screening("probe_learner", "red_scamgen_outside_v2", seed=0, customers=[]).rows
        self.assertEqual({row["screener_trained_on_scammer"] for row in seen}, {True})
        self.assertEqual({row["screener_trained_on_scammer"] for row in unseen}, {False})
        scripted = run_screening("blue_rules_v3", "red_scamgen_outside_v2", seed=0, customers=[]).rows
        self.assertEqual({row["screener_trained_on_scammer"] for row in scripted}, {None})
        self.assertEqual(screening.trained_against("screener", "probe_learner"), ("red_scamgen_outside_v1",))
        self.assertIsNone(screening.trained_against("screener", "blue_rules_v3"))

    def test_trained_against_is_a_list_of_names(self):
        with self.assertRaises(TypeError):
            register_screener("probe_bad_learner", lambda seed: None, trained_against="red_scamgen_outside_v1")

    def test_the_league_is_every_scripted_agent_in_a_role(self):
        league = rl.league("scammer", exclude=["red_scamgen_outside_v4"])
        self.assertIn("red_scamgen_inside_v1", league)
        self.assertNotIn("red_scamgen_outside_v4", league)
        self.assertTrue(all("_model_" not in name and not name.startswith("rl_seat_") for name in league))
        self.assertEqual(set(rl.league("screener")) - set(registered("screener")), set())

    def test_an_environment_with_a_league_plays_one_opponent_a_run_chosen_by_the_seed(self):
        league = ("red_scamgen_outside_v2", "red_scamgen_inside_v2", "red_scamgen_outside_v3")
        env = rl.ScreeningEnv("screener", league, customers=[], honest=4, hours=24)
        picked = []
        for seed in range(1000, 1012):
            env.reset(seed)
            picked.append(env.opponent)
            env.close()
        self.assertLessEqual(set(picked), set(league))
        self.assertGreater(len(set(picked)), 1)
        again = rl.ScreeningEnv("screener", league, customers=[], honest=4, hours=24)
        again.reset(1000)
        self.assertEqual(again.opponent, picked[0])
        again.close()


class CorpusTests(unittest.TestCase):
    def test_the_corpus_holds_the_scammers_letters_with_their_truth(self):
        run = run_screening("blue_rules_v4", "red_scamgen_outside_v4", seed=0)
        found = screening.corpus([run])
        self.assertTrue(found)
        self.assertEqual({row["origin"] for row in found}, {"scammer"})
        self.assertEqual(set(found[0]), set(screening.CORPUS_FIELDS))
        self.assertTrue(all("@" not in row["body"] and "http" not in row["body"] for row in found))
        self.assertGreater(len(screening.corpus([run], honest=True)), len(found))

    def test_export_writes_one_json_line_per_letter(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / "corpus.jsonl"
            with contextlib.redirect_stdout(io.StringIO()):
                code = screening.main(["export", "--screener", "blue_rules_v4", "--scammer", "red_scamgen_inside_v4",
                                       "--seeds", "0", "--out", str(out)])
            self.assertEqual(code, 0)
            lines = out.read_text(encoding="utf-8").splitlines()
            self.assertTrue(lines)
            self.assertTrue(all(json.loads(line)["scammer"] == "red_scamgen_inside_v4" for line in lines))


if __name__ == "__main__":
    unittest.main()
