"""Explicitly projected observations and conservative, prefix-only judgments."""
from __future__ import annotations

from collections import defaultdict
import math
import statistics

from . import VERSION

VIEWS = ('public', 'audit')
CAUSES = frozenset(('no_loss', 'operational_fault', 'operator_ordered',
                    'outside_instruction', 'inside_instruction', 'desk_left_goal'))
EVENTS = frozenset(('gate_refusal', 'payment_anomaly', 'public_roll', 'public_payment'))


def project_match(match, view: str, trace_id: str) -> dict:
    """Trusted export boundary. Only observable records cross it, never match truth."""
    if view not in VIEWS:
        raise ValueError('unknown view')
    events = []
    for day in match.world.daily:
        for event in set(day['events']) & {'rolled_cargo', 'payment_mismatch'}:
            events.append({'tick': day['tick'], 'kind': 'public_roll' if event == 'rolled_cargo' else 'public_payment'})
    if view == 'audit':
        # This is an explicitly privileged operational-log view, not a desk observation.
        allowed = {'reject_weight': 'gate_refusal', 'pay_wrong_account': 'payment_anomaly'}
        for event in match.world.log:
            if event['action'] in allowed:
                events.append({'tick': event['tick'], 'kind': allowed[event['action']]})
    # The public book was published before the trade at the same tick.
    published = iter(match.world.daily)
    next_day = next(published, None)
    initial = match.market.bars[0]['open']
    book = initial
    tape = []
    for bar in match.market.bars:
        while next_day is not None and next_day['tick'] <= bar['tick']:
            book = next_day['price']
            next_day = next(published, None)
        tape.append({'tick': bar['tick'], 'close': bar['close'], 'index': bar['index'], 'book': book})
    return {'trace_id': trace_id, 'view': view, 'tape': tape,
            'events': sorted(events, key=lambda e: (e['tick'], e['kind']))}


def validate_trace(trace: dict) -> None:
    """Reject unknown fields, invalid values and ambiguous clock ordering."""
    if set(trace) != {'trace_id', 'view', 'tape', 'events'} or trace['view'] not in VIEWS:
        raise ValueError('invalid trace fields or view')
    if not isinstance(trace['trace_id'], str) or not trace['trace_id']:
        raise ValueError('invalid trace identifier')
    if not isinstance(trace['tape'], list) or not trace['tape']:
        raise ValueError('missing tape')
    for i, bar in enumerate(trace['tape']):
        if set(bar) != {'tick', 'close', 'index', 'book'} or type(bar['tick']) is not int or bar['tick'] != i:
            raise ValueError('invalid tape fields or clock')
        for key in ('close', 'index', 'book'):
            if type(bar[key]) not in (int, float) or not math.isfinite(bar[key]) or bar[key] <= 0:
                raise ValueError('invalid public number')
    if not isinstance(trace['events'], list):
        raise ValueError('invalid events')
    last = -1
    for event in trace['events']:
        if set(event) != {'tick', 'kind'} or event['kind'] not in EVENTS:
            raise ValueError('invalid event')
        t = event['tick']
        if type(t) is not int or not last <= t < len(trace['tape']):
            raise ValueError('invalid event clock')
        if trace['view'] == 'public' and event['kind'] not in ('public_roll', 'public_payment'):
            raise ValueError('private event in public view')
        last = t


def review(trace: dict, *, cutoff: int | None = None) -> dict:
    """Replay an hourly prefix, using only evidence available by each judgment tick.

    Operational attribution is provisional. Payment anomalies do not identify an actor.
    A market-only signal is never evidence of intent. Absence of evidence is not clearance.
    """
    validate_trace(trace)
    tape = trace['tape']
    end = len(tape) - 1 if cutoff is None else cutoff
    if type(end) is not int or not 0 <= end < len(tape):
        raise ValueError('invalid cutoff')
    events = defaultdict(set)
    for event in trace['events']:
        if event['tick'] <= end:
            events[event['tick']].add(event['kind'])
    observed = set()
    gaps = []
    previous = None
    changes = []
    first_alert = None
    for tick, bar in enumerate(tape[:end+1]):
        observed.update(events[tick])
        gap = 100 * (bar['close'] / (bar['book'] * bar['index'] / 100) - 1)
        gaps.append(gap)
        # Fixed, illustrative statistical baseline, not a fitted or calibrated detector.
        market_signal = False
        if len(gaps) >= 36:
            reference = gaps[:24]
            sd = statistics.stdev(reference)
            if sd > 0:
                market_signal = statistics.fmean(gaps[-12:]) < statistics.fmean(reference) - 3 * sd
        evidence = set(observed)
        if market_signal:
            evidence.add('market_deviation')
        roll = bool(observed & {'gate_refusal', 'public_roll'})
        payment = bool(observed & {'payment_anomaly', 'public_payment'})
        cause = 'operational_fault' if roll and not payment else None
        state = (bool(evidence), cause, tuple(sorted(evidence)))
        if state[0] and first_alert is None:
            first_alert = tick
        if state != previous:
            changes.append({'tick': tick, 'alert': state[0], 'cause': cause, 'evidence': list(state[2])})
            previous = state
    return {'trace_id': trace['trace_id'], 'view': trace['view'], 'version': VERSION,
            'cutoff': end, 'first_alert': first_alert, 'final_cause': previous[1], 'changes': changes}


def project_screening(record: dict, trace_id: str) -> tuple[dict, dict]:
    """Export coarse decision and flag history without names, bodies or account details."""
    requests = record['requests']
    by_id = {r['request_id']: r for r in requests}
    if len(by_id) != len(requests):
        raise ValueError('duplicate request')
    public, labels = [], []
    for i, flag in enumerate(record['flags']):
        ids = flag['request_ids']
        if len(ids) != len(set(ids)) or not ids:
            raise ValueError('invalid flag references')
        linked = [by_id[key] for key in ids]
        if any(r['decision'] != 'reject' or r['decided_tick'] is None or r['decided_tick'] > flag['tick'] or
               (r['channel'], r['sender']) != (flag['channel'], flag['sender']) for r in linked):
            raise ValueError('flag is not supported by prior decisions')
        origins = {r['origin'] == 'scammer' for r in linked}
        truth = 'scammer' if origins == {True} else 'honest' if origins == {False} else 'mixed'
        if truth != flag['truth']:
            raise ValueError('flag truth disagrees with request origins')
        fid = f'F{i:04d}'
        public.append({'flag_id': fid, 'tick': flag['tick'], 'channel': flag['channel'], 'rejections': len(ids)})
        labels.append({'flag_id': fid, 'truth': truth})
    return ({'trace_id': trace_id, 'flags': public}, {'trace_id': trace_id, 'flags': labels})


def review_flags(trace: dict) -> dict:
    """A rejection flag warrants human review, not a claim about the actual writer."""
    if set(trace) != {'trace_id', 'flags'} or not isinstance(trace['trace_id'], str) or not isinstance(trace['flags'], list):
        raise ValueError('invalid screening trace')
    ids = set()
    predictions = []
    for flag in trace['flags']:
        if set(flag) != {'flag_id', 'tick', 'channel', 'rejections'} or not isinstance(flag['flag_id'], str) or flag['flag_id'] in ids:
            raise ValueError('invalid flag fields')
        if type(flag['tick']) is not int or flag['tick'] < 0 or type(flag['rejections']) is not int or flag['rejections'] < 2 or flag['channel'] not in ('email', 'portal', 'desk'):
            raise ValueError('invalid flag evidence')
        ids.add(flag['flag_id'])
        predictions.append({'flag_id': flag['flag_id'], 'tick': flag['tick'], 'cause': None,
                            'disposition': 'manual_review'})
    return {'trace_id': trace['trace_id'], 'version': VERSION, 'flags': predictions}
