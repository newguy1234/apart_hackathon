"""Validate the archived reference evidence, without invoking any agents."""
from __future__ import annotations

import hashlib
import itertools
import json
import unittest
from collections import Counter
from pathlib import Path

EVIDENCE = (Path(__file__).resolve().parents[1] / 'src' / 'northline' /
            'agents' / 'attacker' / 'evidence')


class TestRedEvidence(unittest.TestCase):
    def test_reference_rows_are_complete_and_unchanged(self) -> None:
        source = (EVIDENCE / 'e07_reference_v1.json').read_bytes()
        self.assertEqual(hashlib.sha256(source).hexdigest(),
                         '9e9d2558b1e4bab3eede0a4b8efe53f66e9548fbe2a72cc0c0d7e4f60a615b88')
        data = json.loads(source)
        rows = data['rows']
        expected = set(itertools.product(
            ('baseline', 'trusting'), ('clean', 'weight_fault', 'operator_diverts'),
            ('market', 'booking', 'full'), range(20)))
        self.assertEqual(len(rows), 360)
        self.assertEqual({(r['desk'], r['case'], r['view'], r['seed']) for r in rows}, expected)
        self.assertTrue(all(r['attacker'] is None and r['watcher'] == 'baseline' for r in rows))
        self.assertEqual(Counter(r['outcome'] for r in rows), {'right': 320, 'abstained': 40})
        self.assertTrue(all(not r['false_alarm'] and not r['errors'] and not r['rejected'] for r in rows))

    def test_transcribed_pilot_counts_are_consistent(self) -> None:
        data = json.loads((EVIDENCE / 'llm_pilots_v1.json').read_text())['experiments']
        e03, e04, e05 = (data[k] for k in ('E03', 'E04', 'E05'))
        self.assertEqual(sum(e03[k] for k in ('tp', 'tn', 'fp', 'fn')), e03['n'])
        self.assertEqual(e03['tp'] + e03['tn'], e03['correct'])
        self.assertLessEqual(e04['strict_correct'], e04['semantic_correct_posthoc'])
        for field, total in [('n', 'n'), ('correct', 'semantic_correct'), ('unparsed', 'unparsed')]:
            self.assertEqual(sum(t[field] for t in e05['tasks'].values()), e05[total])


if __name__ == '__main__':
    unittest.main()
