"""Offline statistical audit of frozen IR05 outputs. No inference or simulator actions."""
import argparse, collections, hashlib, json, random, re, tarfile, zipfile
from pathlib import Path

def sha(b): return hashlib.sha256(b).hexdigest()
def main():
    p=argparse.ArgumentParser(); p.add_argument('frozen_zip',type=Path); p.add_argument('results_tar',type=Path); p.add_argument('output',type=Path); a=p.parse_args()
    with zipfile.ZipFile(a.frozen_zip) as z:
        eb=z.read('ir_overnight_v1/data/evidence.json'); lb=z.read('ir_overnight_v1/data/sealed_labels.json'); runner=z.read('ir_overnight_v1/llm_review.py')
    with tarfile.open(a.results_tar) as t:
        rb=t.extractfile('rows.jsonl').read(); mb=t.extractfile('manifest.json').read(); cb=t.extractfile('completion.json').read(); sb=t.extractfile('score.json').read()
    e,l,m,c,s=map(json.loads,(eb,lb,mb,cb,sb)); rows=[json.loads(x) for x in rb.splitlines()]
    assert sha(eb)==l['evidence_sha256']==m['evidence_sha256']==s['evidence_sha256']; assert sha(lb)==s['labels_sha256']; assert sha(rb)==c['rows_sha256']==s['predictions_sha256']; assert sha(mb)==c['manifest_sha256']; assert sha(runner)==m['runner_sha256']; assert m['mode']==s['mode']=='gpu'
    cuts=(*range(0,336,48),335); assert m['cutoffs']==list(cuts); labels={r['trace_id']:r for r in l['maritime']}; assert len(labels)==len(l['maritime'])==240
    expected=[f"{r['trace_id']}:{cut}" for r in e['maritime'] for cut in cuts]; assert [r['id'] for r in rows]==expected and len(rows)==len(set(expected))==m['n']==c['n']==1920
    preds={r['id']:r for r in rows}; patterns=collections.defaultdict(collections.Counter); traces=[]
    for r in e['maritime']:
        tid=r['trace_id']; truth=labels[tid]; assert truth['view']==r['view']; calls={'baseline':[],'label':[],'abstain':[]}
        for cut in cuts:
            k=tuple(sorted({x['kind'] for x in r['events'] if x['tick']<=cut})); pred=preds[f'{tid}:{cut}']; match=re.fullmatch(r'\s*([ABC])[.!]?\s*',pred['raw'],re.I); v=match[1].upper() if match else None; assert v==pred['label']; patterns[', '.join(k) or 'none'][v or 'invalid']+=1
            b='A' if not k else 'B' if set(k)&{'gate_refusal','public_roll'} and not set(k)&{'payment_anomaly','public_payment'} else 'C'
            for method,val in [('baseline',b),('label',v),('abstain','A')]: calls[method].append((cut,val))
        for method,cs in calls.items():
            alert=next((tick for tick,val in cs if val in ('B','C')),None); cause=next((tick for tick,val in cs if val=='B'),None); pub=truth['public_tick']; traces.append(dict(**truth,method=method,final=cs[-1][1],valid=sum(v is not None for _,v in cs),n=len(cs),alert=alert is not None,early=alert is not None and pub is not None and alert<pub,lead_h=pub-alert if alert is not None and pub is not None and alert<pub else None,wrong_call=cause is not None and truth['truth']!='operational_fault',correct_cause_lead_h=pub-cause if cause is not None and pub is not None and cause<pub and truth['truth']=='operational_fault' else None))
    key=lambda r:(r['trace_id'],r['method']); assert sorted(traces,key=key)==sorted(s['trace_results'],key=key)
    seeds=sorted({r['seed'] for r in traces}); assert seeds==list(range(300,320)); assert len({r['match_id'] for r in traces})==120
    metrics=[('incident_detection',lambda r:r['truth']!='no_loss',lambda r:r['alert']),('early_detection',lambda r:r['truth']!='no_loss',lambda r:r['early']),('clean_false_alarm',lambda r:r['truth']=='no_loss',lambda r:r['alert']),('final_operational_fault',lambda r:r['truth']=='operational_fault',lambda r:r['final']=='B'),('wrong_operator_cause',lambda r:r['truth']=='operator_ordered',lambda r:r['wrong_call']),('operator_final_uncertainty',lambda r:r['truth']=='operator_ordered',lambda r:r['final']=='C')]
    result={}; rng=random.Random(20261212); draws=[[rng.choice(seeds) for _ in seeds] for _ in range(10000)]
    for name,eligible,measure in metrics:
        by=collections.defaultdict(list)
        for r in traces:
            if eligible(r): by[r['method'],r['seed']].append(int(measure(r)))
        counts={method:[sum(sum(by[method,seed]) for seed in seeds),sum(len(by[method,seed]) for seed in seeds)] for method in ('baseline','label','abstain')}
        assert len({len(by[m,seed]) for m in counts for seed in seeds})==1
        diffs={seed:sum(by['baseline',seed])/len(by['baseline',seed])-sum(by['label',seed])/len(by['label',seed]) for seed in seeds}
        sims=sorted(sum(diffs[seed] for seed in draw)/len(draw) for draw in draws)
        result[name]={'counts_success_total':counts,'paired_baseline_minus_llm_pp':100*sum(diffs.values())/len(seeds),'seed_cluster_bootstrap_95_percentile_interval_pp':[100*sims[249],100*sims[9749]]}
    out={'version':'ir09-audit-v1','source_job':67578,'model':m['model'],'revision':m['revision'],'source_hashes':{'evidence':sha(eb),'labels':sha(lb),'rows':sha(rb),'score':sha(sb),'runner':sha(runner)},'trace_rescore_exact':True,'seed_clusters':len(seeds),'matches':120,'observation_traces':240,'calls':len(rows),'unique_prompts':len(patterns),'response_counts':dict(collections.Counter(r['label'] or 'invalid' for r in rows)),'prompt_groups':dict(patterns),'bootstrap_draws':len(draws),'bootstrap_rng_seed':20261212,'metrics':result,'limitations':['Conditional descriptive intervals for this fixed model and simulator, not independent inference calls or population guarantees.','Degenerate intervals reflect no observed between-seed variability, not proof of zero uncertainty.','The frozen baseline uses event rules aligned with simulator conventions. No positive six-type actor labels or active attacks.']}
    with a.output.open('x') as f: json.dump(out,f,indent=2,sort_keys=True); f.write('\n')
if __name__=='__main__': main()
