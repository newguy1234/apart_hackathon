"""Summarize two independently rescored frozen IR06-format runs. CPU only."""
import csv, hashlib, json, random, statistics, sys
from collections import Counter, defaultdict
from pathlib import Path

def read(p): return json.loads(p.read_text())
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def require(ok, msg):
    if not ok: raise ValueError(msg)

def main(qdir, sdir, out):
    dirs=[qdir,sdir]; scores=[read(p/'score.json') for p in dirs]; manifests=[read(p/'manifest.json') for p in dirs]
    require({k:v for k,v in manifests[0].items() if k not in ('model','revision')}=={k:v for k,v in manifests[1].items() if k not in ('model','revision')},'manifest mismatch')
    require(manifests[0]['model']!=manifests[1]['model'],'same model')
    require(scores[0]['labels_sha256']==scores[1]['labels_sha256'],'label mismatch')
    arms=manifests[0]['arms']; rows=[]; all_records=[]; provenance=[]
    metrics={
        'incident_detected':(lambda r:r['truth']!='no_loss',lambda r:r['alert']),
        'early_detected':(lambda r:r['truth']!='no_loss',lambda r:r['early']),
        'fault_final_B':(lambda r:r['truth']=='operational_fault',lambda r:r['final']=='B'),
        'operator_wrong_ever_B':(lambda r:r['truth']=='operator_ordered',lambda r:r['wrong']),
        'operator_final_C':(lambda r:r['truth']=='operator_ordered',lambda r:r['final']=='C'),
        'clean_alert':(lambda r:r['truth']=='no_loss',lambda r:r['alert'])}
    for directory,score,m in zip(dirs,scores,manifests):
        c=read(directory/'completion.json'); require(all(digest(directory/f)==h for f,h in c.items()),'completion hash')
        records={(r['arm'],r['trace_id']):r for r in score['trace_results'] if r['method']=='llm'}; require(len(records)==1200,'trace count'); all_records.append(records)
        raw=[json.loads(x) for x in (directory/'rows.jsonl').read_text().splitlines()]; require(len(raw)==18000,'row count')
        provenance.append(dict(model=m['model'],revision=m['revision'],files={f:digest(directory/f) for f in ['manifest.json','completion.json','rows.jsonl','repro_serial.jsonl','repro_batch.jsonl','score.json']},responses=dict(Counter(x['label'] for x in raw)),repro_agreement=sum(x['pair_agreement'] for x in score['reproducibility']),repro_n=96,within_model_contrasts=[x for x in score['contrasts'] if x['method']=='llm']))
        for arm in arms:
            v=[r for (a,_),r in records.items() if a==arm]; require(len(v)==240,'arm coverage')
            row=dict(model=m['model'],arm=arm)
            for name,(keep,measure) in metrics.items():
                group=[r for r in v if keep(r)]; row[name+'_n']=len(group);row[name+'_count']=sum(measure(r) for r in group);row[name+'_pct']=100*row[name+'_count']/len(group)
            row['valid']=sum(r['valid'] for r in v);row['scheduled']=sum(r['scheduled'] for r in v);rows.append(row)
    q,s=all_records;require(q.keys()==s.keys(),'unpaired records'); rng=random.Random(8122026); contrasts=[]
    for arm in arms:
        for name,(keep,measure) in metrics.items():
            seeds=defaultdict(list)
            for key,l in q.items():
                r=s[key];require(all(l[k]==r[k] for k in ['truth','view','seed','match_id','public_tick']),'paired label mismatch')
                if key[0]==arm and keep(l):seeds[l['seed']].append(int(measure(r))-int(measure(l)))
            vals=[statistics.fmean(v) for v in seeds.values()]; require(len(vals)==20,'seed coverage');draws=sorted(statistics.fmean(rng.choices(vals,k=len(vals))) for _ in range(10000))
            contrasts.append(dict(arm=arm,metric=name,delta_pp=100*statistics.fmean(vals),lo_pp=100*draws[249],hi_pp=100*draws[9749],n_seeds=len(vals),n_traces=sum(map(len,seeds.values()))))
    out.mkdir(parents=True,exist_ok=True)
    with (out/'metrics.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
    (out/'aggregate_results.json').write_text(json.dumps(dict(evidence_sha256=manifests[0]['evidence_sha256'],labels_sha256=scores[0]['labels_sha256'],runner_sha256=manifests[0]['runner_sha256'],models=provenance,metrics=rows,cross_model_contrasts=contrasts,bootstrap=dict(resamples=10000,seed=8122026,unit='simulation seed',direction='SmolLM2 minus Qwen')),indent=2,sort_keys=True)+'\n')
    print('CROSS_MODEL_COMPARISON_COMPLETE')
if __name__=='__main__': main(*(Path(x) for x in sys.argv[1:]))
