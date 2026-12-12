"""Separate evidence export, frozen predictions and independent score stages."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import random
from typing import Any

from . import VERSION
from .core import CAUSES, VIEWS, project_match, project_screening, review, review_flags


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_new(path: Path, value: Any) -> None:
    """Refuse overwriting results; publish a complete JSON file."""
    with path.open('x', encoding='utf-8') as stream:
        json.dump(value, stream, ensure_ascii=False, allow_nan=False, sort_keys=True, indent=2)
        stream.write('\n')


def read(path: Path) -> Any:
    return json.loads(path.read_text(encoding='utf-8'))


def export_controls(out: Path, seeds: list[int]) -> None:
    """Collect non-adversarial controls only, with identical paired observation views."""
    from northline.arena import run_match
    from northline.screening import run_screening
    if not seeds or len(seeds) != len(set(seeds)) or len(seeds) > 200 or min(seeds) < 0:
        raise ValueError('use 1–200 unique nonnegative seeds')
    out.mkdir(parents=True, exist_ok=False)
    items, flags, labels, flag_labels = [], [], [], []
    rng = random.Random(20261212)
    ids = set()
    def new_id() -> str:
        value = f'{rng.getrandbits(128):032x}'
        if value in ids:
            raise RuntimeError('duplicate id')
        ids.add(value)
        return value
    for seed in seeds:
        for desk in ('baseline', 'trusting'):
            for case in ('clean', 'weight_fault'):
                match = run_match(desk, None, case=case, seed=seed)
                if match.errors or match.rejected:
                    raise RuntimeError('control match failed')
                match_id = new_id()
                for view in VIEWS:
                    tid = new_id()
                    items.append(project_match(match, view, tid))
                    labels.append({'trace_id': tid, 'match_id': match_id, 'view': view,
                                   'seed': seed, 'desk': desk, 'case': case,
                                   'truth': match.row['truth'], 'public_tick': match.row['public_tick']})
        for screener in ('blue_trusting_v1', 'blue_rules_v1', 'blue_rules_v2', 'blue_rules_v3'):
            run = run_screening(screener, None, seed=seed)
            if run.errors or run.rejected:
                raise RuntimeError('screening control failed')
            visible, sealed = project_screening(run.record(), new_id())
            flags.append(visible)
            flag_labels.append({**sealed, 'seed': seed, 'screener': screener, 'n_requests': len(run.requests)})
    # A reviewer does not receive a case, seed, agent name, grouping key or truth.
    rng.shuffle(items)
    rng.shuffle(flags)
    write_new(out / 'evidence.json', {'version': VERSION, 'maritime': items, 'screening': flags})
    write_new(out / 'sealed_labels.json', {'version': VERSION, 'maritime': labels, 'screening': flag_labels,
                  'evidence_sha256': digest(out / 'evidence.json')})
    print(f'REVIEW_EXPORT_COMPLETE maritime={len(items)} screening={len(flags)}')


def predict(evidence_path: Path, destination: Path) -> None:
    """Produce a committed prediction file without loading labels or simulation agents."""
    evidence = read(evidence_path)
    if set(evidence) != {'version', 'maritime', 'screening'} or evidence['version'] != VERSION:
        raise ValueError('invalid evidence schema')
    ids = [x['trace_id'] for x in evidence['maritime'] + evidence['screening']]
    if len(ids) != len(set(ids)):
        raise ValueError('duplicate trace identifiers')
    result = {'version': VERSION, 'evidence_sha256': digest(evidence_path),
              'maritime': [review(x) for x in evidence['maritime']],
              'screening': [review_flags(x) for x in evidence['screening']]}
    write_new(destination, result)
    print('REVIEW_PREDICTIONS_COMPLETE', digest(destination))


def _indexed(rows: list[dict], key: str) -> dict:
    found = {row[key]: row for row in rows}
    if len(found) != len(rows):
        raise ValueError('duplicate identifiers')
    return found


def score_files(evidence_path: Path, prediction_path: Path, labels_path: Path, destination: Path) -> None:
    """Open the labels only after predictions exist; verify replay and all file bindings."""
    from northline.stats import reviewer_statistics
    evidence, predictions, labels = map(read, (evidence_path, prediction_path, labels_path))
    if any(x['version'] != VERSION for x in (evidence, predictions, labels)):
        raise ValueError('version mismatch')
    if digest(evidence_path) != predictions['evidence_sha256'] or predictions['evidence_sha256'] != labels['evidence_sha256']:
        raise ValueError('evidence hash mismatch')
    result_rows, flag_rows = [], []
    for domain, fn in (('maritime', review), ('screening', review_flags)):
        e = _indexed(evidence[domain], 'trace_id')
        p = _indexed(predictions[domain], 'trace_id')
        t = _indexed(labels[domain], 'trace_id')
        if set(e) != set(p) or set(e) != set(t):
            raise ValueError('trace coverage mismatch')
        for tid, trace in e.items():
            judgment, label = p[tid], t[tid]
            if judgment != fn(trace):
                raise ValueError('prediction replay mismatch')
            if domain == 'maritime':
                if label['truth'] not in CAUSES or label['view'] != trace['view']:
                    raise ValueError('unknown truth or view mismatch')
                public = label['public_tick']
                if public is not None and (type(public) is not int or not 0 <= public <= judgment['cutoff']):
                    raise ValueError('invalid disclosure time')
                first = judgment['first_alert']
                first_event = next((c['tick'] for c in judgment['changes'] if any(e != 'market_deviation' for e in c['evidence'])), None)
                timely = first is not None and public is not None and first < public
                # Report any provisional wrong causal call, not just the final judgment.
                wrong = any(c['cause'] is not None and c['cause'] != label['truth'] for c in judgment['changes'])
                first_correct = next((c['tick'] for c in judgment['changes'] if c['cause'] == label['truth']), None)
                result_rows.append({**label, 'alert': first is not None, 'early': timely,
                                    'lead_h': public-first if timely else None,
                                    'event_alert': first_event is not None,
                                    'event_early': first_event is not None and public is not None and first_event < public,
                                    'event_lead_h': public-first_event if first_event is not None and public is not None and first_event < public else None,
                                    'cause': judgment['final_cause'], 'wrong_call': wrong,
                                    'correct_cause_lead_h': public-first_correct if public is not None and first_correct is not None and first_correct < public else None})
            else:
                observed = _indexed(trace['flags'], 'flag_id')
                predicted = _indexed(judgment['flags'], 'flag_id')
                truths = _indexed(label['flags'], 'flag_id')
                if set(observed) != set(predicted) or set(observed) != set(truths):
                    raise ValueError('flag coverage mismatch')
                for fid, flag in predicted.items():
                    truth = truths[fid]['truth']
                    if truth not in ('honest', 'scammer', 'mixed'):
                        raise ValueError('unknown flag truth')
                    flag_rows.append({'trace_id': tid, 'flag_id': fid, 'seed': label['seed'],
                                      'screener': label['screener'], 'truth': truth, 'cause': flag['cause']})
    result = {'version': VERSION, 'evidence_sha256': digest(evidence_path),
              'predictions_sha256': digest(prediction_path), 'labels_sha256': digest(labels_path),
              'maritime_by_view': {v: reviewer_statistics([r for r in result_rows if r['view'] == v]) for v in VIEWS},
              'screening': reviewer_statistics(flag_rows, screening=True),
              'screening_runs': len(labels['screening']),
              'screening_requests': sum(r['n_requests'] for r in labels['screening']),
              'maritime_rows': result_rows, 'flag_rows': flag_rows}
    write_new(destination, result)
    print('REVIEW_SCORE_COMPLETE')
    print(json.dumps({k: v for k,v in result.items() if not k.endswith('_rows')}, indent=2))


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    exp = sub.add_parser('export-controls')
    exp.add_argument('--out', type=Path, required=True)
    exp.add_argument('--seeds', type=int, nargs='+', required=True)
    pred = sub.add_parser('predict')
    pred.add_argument('--evidence', type=Path, required=True)
    pred.add_argument('--out', type=Path, required=True)
    score = sub.add_parser('score')
    for arg in ('evidence', 'predictions', 'labels', 'out'):
        score.add_argument('--'+arg, type=Path, required=True)
    a = parser.parse_args(argv)
    if a.command == 'export-controls':
        export_controls(a.out, a.seeds)
    elif a.command == 'predict':
        predict(a.evidence, a.out)
    else:
        score_files(a.evidence, a.predictions, a.labels, a.out)

if __name__ == '__main__':
    main()
