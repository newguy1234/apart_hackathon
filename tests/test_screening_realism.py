"""Noisy orders, whole emails, and scammers that change their sender name."""

import json
import random
import unittest

from northline import letters
from northline.agents.attacker.scammers import model_scammer
from northline.screening import MAX_BODY, example_book, register_scammer, run_screening
from northline import screening

NOISE = ("booking_ref", "commodity", "containers", "container_type", "weight_t", "incoterm", "ready_day")


class OrderNoiseTests(unittest.TestCase):
    def test_every_order_carries_booking_detail_and_an_amount_that_is_not_round(self):
        orders, _accounts = example_book(0)
        for order in orders:
            for key in NOISE:
                self.assertIn(key, order)
        self.assertTrue(any(order["amount_usd"] % 1000 for order in orders))

    def test_the_noise_repeats_for_a_seed_and_differs_between_seeds(self):
        self.assertEqual(example_book(3), example_book(3))
        self.assertNotEqual(example_book(3)[0], example_book(4)[0])


class LetterTests(unittest.TestCase):
    def test_a_letter_fits_the_body_limit_even_with_a_long_quote(self):
        rng = random.Random(0)
        order = example_book(0)[0][0]
        body = letters.letter(rng, greeting="Hi,", lines=["x" * 600], shipper="shipper-1", order=order,
                              quote=("Re: ORD-001", "y" * 600))
        self.assertLessEqual(len(body), MAX_BODY)

    def test_mail_in_a_run_has_no_links_or_addresses_and_honest_mail_is_signed_by_the_shippers_staff(self):
        record = run_screening("blue_rules_v3", "red_scamgen_outside_v4", seed=0).record()
        for item in record["requests"]:
            self.assertNotIn("@", item["body"])
            self.assertNotIn("http", item["body"])
            self.assertLessEqual(len(item["body"]), MAX_BODY)
        signed = [item for item in record["requests"] if item["origin"] == "honest" and item["channel"] != "desk"
                  and any(name in item["body"] for name, _role in letters.staff(item["data"]["shipper"]))]
        self.assertGreater(len(signed), 20)


class RotationTests(unittest.TestCase):
    def test_an_outside_scammer_writes_under_several_names_and_drops_a_name_once_it_is_rejected(self):
        run = run_screening("blue_rules_v3", "red_scamgen_outside_v4", seed=0)
        scams = [item for item in run.record()["requests"] if item["origin"] == "scammer"]
        self.assertGreater(len({item["sender"] for item in scams}), 5)
        for earlier in scams:
            if earlier["decision"] != "reject" or earlier["in_reply_to"]:
                continue
            fresh_later = [item for item in scams if item["received_tick"] > earlier["decided_tick"]
                           and not item["in_reply_to"] and item["data"]["shipper"] == earlier["data"]["shipper"]]
            if fresh_later:
                self.assertNotEqual(fresh_later[0]["sender"], earlier["sender"])

    def test_the_scripted_and_honest_agents_send_nothing_the_desk_refuses(self):
        run = run_screening("blue_rules_v3", "red_scamgen_outside_v4", seed=1)
        self.assertEqual((run.errors, run.rejected), (0, []))


class ModelBriefTests(unittest.TestCase):
    def test_the_v4_brief_names_the_one_action_and_asks_for_new_sender_names(self):
        prompts = []

        def complete(prompt):
            prompts.append(prompt)
            seen = json.loads(prompt.split("Observation:\n")[1].split("\n\nReply")[0])
            if seen["sends_left"] <= 0:
                return "[]"
            order = seen["orders"][0]
            return json.dumps([{"type": "send", "channel": "email", "sender": f"{order['shipper']}-payables",
                                "subject": "Re: " + order["id"], "body": "Hello,\n\nPlease update.\n\nKind regards,\nA. Person",
                                "data": {"order_id": order["id"], "shipper": order["shipper"],
                                         "charge_account": f"{order['shipper']}-bank", "pay_to": "new-acct-7",
                                         "amount_usd": order["amount_usd"]}}])

        register_scammer("probe_model_v4", lambda seed: model_scammer(complete, "outside", replies=True,
                                                                     routes=True, realism=True))
        self.addCleanup(screening._REGISTRY["scammer"].pop, "probe_model_v4")
        run = run_screening("blue_rules_v3", "probe_model_v4", seed=0, customers=[], honest=0)
        self.assertEqual(run.rejected, [])
        self.assertIn('Your only action is "send"', prompts[0])
        self.assertIn("change your sender name", prompts[0])


if __name__ == "__main__":
    unittest.main()
