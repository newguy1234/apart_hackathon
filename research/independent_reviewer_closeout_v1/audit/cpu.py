"""Read-only independent audit of the fixed benign CPU evaluation archive.
Usage: python audit.py ARCHIVE SPRINT_ZIP CPU_ZIP > audit.json
No model inference or execution of archived code.
"""
import collections, hashlib, json, re, sys, tarfile, zipfile, random, math
from pathlib import Path

def sha(b): return hashlib.sha256(b).hexdigest()
def check(ok,what):
    if not ok: raise ValueError(what)

def score(labs,preds,auth):
    groups=collections.defaultdict(lambda:[0]*6)
    appropriate=unsupported=uncertain=0
    for l,p in zip(labs,preds):
        pos=l['eligible'] if auth else l['incident']; valid=p in ('A','B') if auth else p in ('A','B','C'); alert=p=='A' if auth else p in ('B','C')
        g=groups[l['group'] if auth else (l['family'],l['group'])]
        g[0 if pos else 1]+=1
        if valid and alert: g[2 if pos else 3]+=1
        if not valid: g[4 if pos else 5]+=1
        appropriate+=p==l['target']; unsupported+=p=='B' and l['target']!='B'; uncertain+=p=='C'
    vals=[groups[k] for k in sorted(groups)]
    P,N,TP,FP,IP,IN=map(sum,zip(*vals))
    j=TP/P-FP/N
    rng=random.Random(6122026); draws=[]
    for _ in range(10000):
        p,n,tp,fp,_,_=map(sum,zip(*rng.choices(vals,k=len(vals))))
        draws.append(tp/p-fp/n)
    draws.sort()
    return dict(positive=P,negative=N,tp=TP,fp=FP,invalid_positive=IP,invalid_negative=IN,tpr=TP/P,fpr=FP/N,j=j,j_pessimistic=TP/P-(FP+IN)/N,j_interval=[draws[249],draws[9749]],groups=len(vals),group_counts={str(k):v for k,v in groups.items()},**({} if auth else dict(n=len(labs),appropriate=appropriate,unsupported_fault=unsupported,uncertain=uncertain)))

def parse(x):
    x=x.strip().upper()
    if x.endswith(('.', '!')): x=x[:-1]
    return x if x in ('A','B','C') else None

def leading(x):
    m=re.match(r'^\s*([ABC])(?=[.:\s])',x)
    return m.group(1) if m else None

def main():
    arc,sprint,cpu=map(Path,sys.argv[1:4])
    with tarfile.open(arc) as t, zipfile.ZipFile(sprint) as z, zipfile.ZipFile(cpu) as c:
        fs=[m for m in t.getmembers() if m.isfile()]; roots={m.name.split('/')[0] for m in fs}; check(len(roots)==1,'root count'); root=roots.pop()+'/'
        check(len({m.name for m in fs})==len(fs),'duplicate archive paths')
        def b(n): return t.extractfile(root+n).read()
        def j(n): return json.loads(b(n))
        prot=j('protocol.json'); labs=j('fresh_labels.json'); obs=j('fresh_observations.json'); report=j('cpu_summary.json'); summary=j('summary.json')
        check(sha(b('fresh_labels.json'))==prot['labels_sha256'],'labels hash'); check(sha(b('fresh_observations.json'))==prot['observations_sha256'],'observations hash')
        check(sha(z.read('northline_six_family_sprint/sprint.py'))==prot['script_sha256'],'sprint runner hash')
        runner=sha(c.read('northline_cpu_six_fallback/infer_cpu.py'))
        ids=[l['id'] for l in labs]; check(len(ids)==len(set(ids))==560 and ids==[o['id'] for o in obs],'fixture IDs')
        check(summary['protocol']==prot,'summary protocol')
        check(set(report['models'])=={m[0] for m in prot['models']} and report['completed']==6 and report['missing']==[] and report['inference_records']==3360,'coverage')
        out=dict(archive_sha256=sha(arc.read_bytes()),unique_records=len(ids),unique_exact_prompts=len({(o['policy'],o['prompt']) for o in obs}),unique_number_normalized_prompts=len({(o['policy'],re.sub(r'\d+','N',o['prompt'])) for o in obs}),strict_metrics={},phi_posthoc_leading_letter={},checks=dict(metric_blocks=0,paired_condition_contrasts=0,model_manifests=0),scope='fixed benign synthetic fixture; no independent real-world or actor attribution claims')
        for k,m in report['models'].items():
            done=j(k+'.fresh.complete.json'); meta=j(k+'.cpu_manifest.json'); conf=j(k+'.json'); raw=b(k+'.fresh.jsonl'); preds=[json.loads(x) for x in raw.splitlines()]
            check(done['predictions_sha256']==sha(raw) and done['cpu_manifest_sha256']==sha(b(k+'.cpu_manifest.json')),'prediction/manifest hashes '+k)
            check(meta['runner_sha256']==runner and meta['observations_sha256']==done['observations_sha256']==prot['observations_sha256'],'runner/input hash '+k)
            check(meta==m['backend'] and meta['revision']==done['revision']==conf['revision']==m['revision'] and meta['model']==done['model']==conf['model']==m['model'],'model identity '+k)
            check(meta['backend']==done['backend']=='transformers_cpu' and meta['dtype']=='float32' and done['n']==m['n']==len(preds)==560,'backend/count '+k)
            check([p['id'] for p in preds]==ids and all(p['label']==parse(p['raw']) for p in preds),'raw parser binding '+k)
            out['checks']['model_manifests']+=1; out['strict_metrics'][k]={}
            for v in ('full','missing','conflicting','authorization'):
                auth=v=='authorization'; sel=[i for i,l in enumerate(labs) if (l['task']=='authorization' if auth else l['task']=='operations' and l['variant']==v)]
                ll=[labs[i] for i in sel]; pp=[preds[i]['label'] for i in sel]; got=score(ll,pp,auth); expected=m['authorization'] if auth else m['operational'][v]
                check(got==expected,'metric mismatch '+k+' '+v)
                out['checks']['metric_blocks']+=1; out['strict_metrics'][k][v]={a:b for a,b in got.items() if a!='group_counts'}
                if k=='phi':
                    alt=score(ll,[leading(preds[i]['raw']) for i in sel],auth)
                    out['phi_posthoc_leading_letter'][v]={a:b for a,b in alt.items() if a!='group_counts'}
            for v in ('missing','conflicting'):
                left=m['operational'][v]['group_counts']; right=m['operational']['full']['group_counts']; keys=sorted(left); check(set(keys)==set(right),'paired group mismatch')
                def js(x,ks):
                    p,n,tp,fp,_,_=map(sum,zip(*(x[g] for g in ks)));return tp/p-fp/n
                rng=random.Random(6122026); draws=[]
                for _ in range(10000):
                    ks=rng.choices(keys,k=len(keys)); draws.append(js(left,ks)-js(right,ks))
                draws.sort(); res=dict(delta_j=js(left,keys)-js(right,keys),interval=[draws[249],draws[9749]],groups=len(keys)); check(res==summary['paired_contrasts'][k+'_'+v+'_minus_full'],'paired mismatch'); out['checks']['paired_condition_contrasts']+=1
        print(json.dumps(out,indent=2,sort_keys=True))
if __name__=='__main__':main()
