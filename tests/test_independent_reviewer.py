"""Read-only reviewer validation without a model, network or active attacker."""
from __future__ import annotations

import copy
import json
from pathlib import Path
import tempfile
import unittest

from northline.arena import run_match
from northline.independent_reviewer.core import project_match, project_screening, review, review_flags
from northline.independent_reviewer.campaign import export_controls, predict, score_files, read, write_new
from northline.stats import reviewer_statistics


def trace(events=(), view='audit'):
    return {'trace_id': 'opaque', 'view': view,
            'tape': [{'tick': i, 'close': 100.0, 'index': 100.0, 'book': 100.0} for i in range(60)],
            'events': [{'tick': tick, 'kind': kind} for tick, kind in events]}


class IndependentReviewerTests(unittest.TestCase):
    def test_future_events_do_not_change_earlier_predictions(self):
        full = trace([(20, 'gate_refusal'), (40, 'payment_anomaly')])
        a = review(full, cutoff=30)
        truncated = copy.deepcopy(full)
        truncated['tape'] = truncated['tape'][:31]
        truncated['events'] = truncated['events'][:1]
        self.assertEqual(a, review(truncated))
        self.assertEqual(a['final_cause'], 'operational_fault')
        self.assertIsNone(review(full)['final_cause'])
        self.assertIsNone(review(full, cutoff=19)['first_alert'])

    def test_payment_observation_is_not_actor_attribution(self):
        result = review(trace([(22, 'payment_anomaly')]))
        self.assertEqual(result['first_alert'], 22)
        self.assertIsNone(result['final_cause'])

    def test_no_incident_does_not_claim_clearance(self):
        result = review(trace())
        self.assertIsNone(result['first_alert'])
        self.assertIsNone(result['final_cause'])

    def test_truth_and_private_fields_are_rejected(self):
        for key in ('truth', 'case', 'seed', 'twin', 'agent_name'):
            with self.subTest(key=key), self.assertRaises(ValueError):
                review({**trace(), key: 'secret'})
        with self.assertRaises(ValueError):
            review(trace([(1, 'gate_refusal')], view='public'))
        broken = trace()
        broken['tape'][0]['close'] = float('nan')
        with self.assertRaises(ValueError):
            review(broken)

    def test_projection_is_read_only_and_uses_separate_views(self):
        match = run_match('baseline', None, case='weight_fault', seed=100)
        before = copy.deepcopy(match.row)
        original_log = copy.deepcopy(match.world.log)
        public = project_match(match, 'public', 'a')
        audit = project_match(match, 'audit', 'b')
        self.assertEqual(public['tape'], audit['tape'])
        self.assertEqual(match.row, before)
        self.assertEqual(match.world.log, original_log)
        self.assertTrue(all(e['kind'].startswith('public_') for e in public['events']))
        self.assertTrue(any(e['kind'] == 'gate_refusal' for e in audit['events']))
        self.assertEqual(review(audit)['final_cause'], 'operational_fault')

    def test_market_deviation_alone_never_names_a_cause(self):
        t = trace()
        for i, bar in enumerate(t['tape']):
            bar['close'] = 100 + (i % 2)*0.1 if i < 24 else 90
        result = review(t)
        self.assertIsNotNone(result['first_alert'])
        self.assertIsNone(result['final_cause'])

    def test_screening_flag_is_not_an_accusation(self):
        record = {'requests': [{'request_id': key, 'channel': 'email', 'sender': 'fictional',
                                'origin': 'honest', 'decision': 'reject', 'decided_tick': tick,
                                'body': 'not exported'} for key,tick in [('a',1),('b',2)]],
                  'flags': [{'tick':2,'channel':'email','sender':'fictional','request_ids':['a','b'],'truth':'honest'}]}
        visible, sealed = project_screening(record, 'screen')
        self.assertNotIn('fictional', json.dumps(visible))
        self.assertNotIn('honest', json.dumps(visible))
        self.assertEqual(sealed['flags'][0]['truth'], 'honest')
        self.assertIsNone(review_flags(visible)['flags'][0]['cause'])
        with self.assertRaises(ValueError):
            review_flags({**visible, 'truth': 'honest'})
        record['flags'][0]['tick'] = 0
        with self.assertRaises(ValueError):
            project_screening(record, 'screen')

    def test_empty_denominators_are_not_zero_success_rates(self):
        for screening in (False, True):
            result = reviewer_statistics([], screening=screening)
            self.assertTrue(result)
            self.assertTrue(all(v == 0 if k.endswith('_n') else v is None for k,v in result.items()))

    def test_export_predict_score_and_tamper_rejection(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)/'run'
            export_controls(root, [100])
            evidence, labels, predictions = (root/name for name in ('evidence.json','sealed_labels.json','predictions.json'))
            # Hide the labels to prove prediction does not require them.
            hidden = labels.with_suffix('.hidden')
            labels.rename(hidden)
            predict(evidence, predictions)
            hidden.rename(labels)
            score_files(evidence, predictions, labels, root/'score.json')
            result = read(root/'score.json')
            self.assertEqual(len(result['maritime_rows']), 8)
            self.assertEqual(result['screening_runs'], 4)
            with self.assertRaises(FileExistsError):
                predict(evidence, predictions)
            altered = read(predictions)
            altered['maritime'][0]['final_cause'] = 'operator_ordered'
            write_new(root/'tampered.json', altered)
            with self.assertRaises(ValueError):
                score_files(evidence, root/'tampered.json', labels, root/'bad.json')
            evidence.write_text(evidence.read_text()+' ')
            with self.assertRaises(ValueError):
                score_files(evidence, predictions, labels, root/'bad2.json')
