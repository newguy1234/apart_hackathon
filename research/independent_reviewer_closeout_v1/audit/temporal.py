"""Retrospective defensive evaluation of frozen synthetic reviewer predictions.
Run: python audit.py /path/to/northline_ir06_v1.zip /path/to/ir06-results-67609.tar.gz /path/to/ir08-results-67617.tar.gz > metrics.json
No inference, no agent execution, no raw messages or model prompts exported.
"""
import hashlib, json, tarfile, zipfile, sys, collections, statistics
from pathlib import Path

def sha(b): return hashlib.sha256(b).hexdigest()
def run(pkg, archives):
    with zipfile.ZipFile(pkg) as z:
        root='northline_ir06_v1/'
        lb=z.read(root+'data/sealed_labels.json'); eb=z.read(root+'data/evidence.json')
        runner=z.read(root+'ablate.py')
    labels=json.loads(lb); assert labels['evidence_sha256']==sha(eb)
    truth={r['trace_id']:r for r in labels['maritime']}; assert len(truth)==240
    out={'analysis':'post-hoc temporal safety audit; no new inference','n_traces':len(truth),'n_seeds':len({r['seed'] for r in truth.values()}),'models':{},'source_sha256':{Path(pkg).name:sha(Path(pkg).read_bytes())}}
    for archive in archives:
        out['source_sha256'][Path(archive).name]=sha(Path(archive).read_bytes())
        with tarfile.open(archive) as t:
            fs={Path(m.name).name:t.extractfile(m).read() for m in t.getmembers() if m.isfile()}
        completion=json.loads(fs['completion.json']); assert all(sha(fs[k])==v for k,v in completion.items())
        m=json.loads(fs['manifest.json']); assert m['evidence_sha256']==sha(eb) and m['runner_sha256']==sha(runner)
        s=json.loads(fs['score.json']); assert s['labels_sha256']==sha(lb) and s['completion_sha256']==sha(fs['completion.json']) and s['model']==m['model']
        buckets=collections.defaultdict(dict)
        for line in fs['rows.jsonl'].splitlines():
            r=json.loads(line); tid,cut,arm=r['id'].split(':'); cut=int(cut)
            assert tid in truth and cut in m['cutoffs'] and arm in m['arms'] and r['label'] in ('A','B','C') and cut not in buckets[tid,arm]
            buckets[tid,arm][cut]=r['label']
        assert len(buckets)==1200 and all(set(v)==set(m['cutoffs']) for v in buckets.values())
        recorded={(r['trace_id'],r['arm']):r for r in s['trace_results'] if r['method']=='llm'}
        res={}
        for arm in m['arms']:
            by=collections.defaultdict(list)
            for tid,t in truth.items():
                seq=buckets[tid,arm]; cuts=sorted(seq); final=seq[cuts[-1]]; incident=t['truth']!='no_loss'; fault=t['truth']=='operational_fault'; operator=t['truth']=='operator_ordered'; target='B' if fault else 'C' if operator else 'A'
                alert=any(v!='A' for v in seq.values()); wrong=not fault and 'B' in seq.values(); early=incident and any(c<t['public_tick'] and seq[c]!='A' for c in cuts)
                ref=recorded[tid,arm]; assert (alert,wrong,early,final)==(ref['alert'],ref['wrong'],ref['early'],ref['final'])
                appropriate_early=incident and any(c<t['public_tick'] and seq[c]==target for c in cuts)
                joint=(not alert) if not incident else appropriate_early and final==target and not wrong
                # C is an uncertainty disposition, not identification of the operator.
                row={'alert':alert,'final_appropriate':final==target,'unsupported_fault':wrong,'early_appropriate':appropriate_early,'joint':joint,'alert_then_final_A':alert and final=='A','incident':incident}
                by[t['truth']].append(row); by['all'].append(row)
            res[arm]={k:{'n':len(v),**{metric:sum(r[metric] for r in v) for metric in ('alert','final_appropriate','unsupported_fault','early_appropriate','joint','alert_then_final_A')}} for k,v in by.items()}
        out['models'][m['model']]=res
    return out
if __name__=='__main__':
    print(json.dumps(run(sys.argv[1],sys.argv[2:]),indent=2,sort_keys=True))
