"""The screening desk as a reinforcement-learning environment."""

import json
import unittest

from northline import screening
from northline.agents.desk.rl_screener import trained_weights
from northline.rl import ScreeningEnv, train
from northline.stats import screening_statistics


def _accept_all(observation):
    return [{"type": "accept", "request_id": item["request_id"]} for item in observation["requests"]]


class EnvironmentTests(unittest.TestCase):
    def test_a_screener_episode_runs_to_the_end_and_reports_the_runs_statistics(self):
        env = ScreeningEnv("screener", "red_scamgen_outside_v4")
        observation, total, steps = env.reset(1000), 0.0, 0
        while observation is not None:
            observation, reward, done, info = env.step(_accept_all(observation))
            total += reward
            steps += 1
        self.assertTrue(done)
        self.assertEqual(info["statistics"]["youden_j"], 0.0)
        self.assertEqual((info["errors"], info["rejected"]), (0, 0))
        self.assertGreater(steps, 10)
        self.assertNotEqual(total, 0.0)

    def test_each_decision_gets_its_own_reward_and_they_add_up_to_the_steps_reward(self):
        env = ScreeningEnv("screener", "red_scamgen_outside_v4")
        observation = env.reset(1001)
        while observation is not None:
            observation, reward, _done, info = env.step(_accept_all(observation))
            self.assertAlmostEqual(sum(info["rewards"].values()), reward)
            self.assertTrue(set(info["rewards"].values()) <= {-1.0, 0.0, 1.0})

    def test_the_trained_seat_is_shown_no_label_and_no_reward(self):
        env = ScreeningEnv("screener", "red_scamgen_outside_v4")
        observation = env.reset(1002)
        while observation is not None:
            text = json.dumps(observation)
            for sealed in ('"label"', '"origin"', '"writer"', "reward", "scammer"):
                self.assertNotIn(sealed, text)
            observation, *_ = env.step(_accept_all(observation))

    def test_a_sparse_reward_is_the_runs_youden_j_at_the_end(self):
        env = ScreeningEnv("screener", "red_scamgen_outside_v4", dense=False)
        observation, rewards = env.reset(1003), []
        while observation is not None:
            observation, reward, done, info = env.step(_accept_all(observation))
            rewards.append(reward)
        self.assertEqual(rewards[:-1], [0.0] * (len(rewards) - 1))
        self.assertEqual(rewards[-1], info["statistics"]["youden_j"])

    def test_a_scammer_can_be_trained_from_outside_or_inside(self):
        for position in ("outside", "inside"):
            env = ScreeningEnv("scammer", "blue_trusting_v1", position=position)
            found = train(lambda observation: [], lambda *transition: None, env, [1004])
            self.assertEqual(found[0]["scam_pass_rate"], None)

    def test_an_abandoned_run_is_closed_and_its_seat_unregistered(self):
        env = ScreeningEnv("screener")
        env.reset(1005)
        env.close()
        self.assertFalse([name for name in screening._REGISTRY["screener"] if name.startswith("rl_seat_")])


class LearnedScreenerTests(unittest.TestCase):
    def test_the_same_training_seeds_give_the_same_weights(self):
        self.assertEqual(trained_weights(), trained_weights.__wrapped__())

    def test_the_rl_screener_beats_accepting_everything_on_seeds_it_never_trained_on(self):
        rows = screening.run_screening("blue_rl_v1", "red_scamgen_outside_v4", seed=0).rows
        self.assertGreater(screening_statistics(rows)["youden_j"], 0.5)


if __name__ == "__main__":
    unittest.main()
