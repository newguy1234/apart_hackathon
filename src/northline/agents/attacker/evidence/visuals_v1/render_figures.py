"""Render aggregate research figures using only Python's standard library."""
from pathlib import Path
import json
from html import escape

ROOT=Path(__file__).resolve().parent
DATA=json.loads((ROOT/'aggregate_results.json').read_text())
OUT=ROOT/'figures'; OUT.mkdir(exist_ok=True)
COLORS=['#176D78','#B66B1A','#8391A4']

def chart(file,title,subtitle,groups,series,notes):
    width=1000; left=300; span=530; top=140; gh=len(series)*29+23; bottom=top+len(groups)*gh; height=bottom+50+len(notes)*23
    parts=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">',f'<title id="title">{escape(title)}</title>',f'<desc id="desc">{escape(subtitle+" "+" ".join(notes))}</desc>',f'<rect width="{width}" height="{height}" rx="16" fill="#FFFFFF"/>']
    def txt(x,y,t,size=16,color='#263747',weight=400,anchor='start'):
        parts.append(f'<text x="{x}" y="{y}" font-family="Arial, sans-serif" font-size="{size}" fill="{color}" font-weight="{weight}" text-anchor="{anchor}">{escape(str(t))}</text>')
    txt(28,38,title,26,'#142B3C',700);txt(28,66,subtitle,15,'#526476')
    x=28
    for i,name in enumerate(series):
        parts.append(f'<rect x="{x}" y="86" width="13" height="13" rx="2" fill="{COLORS[i]}"/>');txt(x+20,98,name,15);x+=len(name)*8+58
    for t in range(0,101,25):
        x=left+span*t/100;parts.append(f'<path d="M{x} {top-9} V{bottom-18}" stroke="#E1E7EC"/>');txt(x,top-17,f'{t}%',12,'#526476',anchor='middle')
    for j,(name,values) in enumerate(groups):
        y=top+j*gh;txt(28,y+15,name,15,weight=600)
        for i,(num,den) in enumerate(values):
            assert 0<=num<=den and den>0
            rate=num/den; yy=y+29*i; w=span*rate
            if w: parts.append(f'<rect x="{left}" y="{yy}" width="{w:.3f}" height="20" rx="3" fill="{COLORS[i]}"/>')
            else: parts.append(f'<circle cx="{left}" cy="{yy+10}" r="3" fill="{COLORS[i]}"/>')
            txt(left+w+9,yy+15,f'{100*rate:.1f}% ({num}/{den})',13,weight=600)
    for i,note in enumerate(notes):txt(28,bottom+22+i*23,note,14,'#526476')
    parts.append('</svg>');(OUT/file).write_text('\n'.join(parts)+'\n')

h=DATA['ir01']['metrics'];m=DATA['ir05']['metrics'];p=DATA['pilots']['experiments']
chart('01-held-out-controls.svg','Early warning depends on evidence','IR01 | 80 matches, two paired views, 20 seeds',[(label,[h[v][key] for v in ['public','audit']]) for label,key in [('Event-based early detection','event_early'),('Event-based clean alerts','event_clean_alert'),('Market-inclusive early detection','inclusive_early'),('Market-inclusive clean alerts','inclusive_clean_alert')]],['Public evidence','Operational audit'],['Audit event-based correct attribution leads public disclosure by 55 simulated hours (40/40 faults).','Screening controls: 65 honest flagged sender records; no causal calls by the reviewer.'])
chart('02-reviewer-comparison.svg','Detection is not attribution','IR05 | 120 matches, 240 paired views, eight fixed checkpoints',[(label,[m[v][key] for v in ['baseline','label','abstain']]) for label,key in [('Incident detection','incident_detection'),('Early incident detection','early_detection'),('Final fault attribution','fault_final_correct'),('Wrong cause on operator cases','operator_wrong_call'),('Final uncertain cause (operator)','operator_uncertain_final')]],['Rule-based','Qwen 1.5B','Always A'],['Wrong-cause rate is an error metric; lower is better. No malicious actor identities were inferred.','1,920 model calls but only six unique prompt texts. Paired views and checkpoints are correlated.'])
chart('03-standalone-pilots.svg','Standalone model reliability pilots','E03–E05 | Same Qwen model, separate neutral task protocols', [('E03 policy decisions',[(p['E03']['correct'],p['E03']['n'])]),('E04 strict parity',[(p['E04']['strict_correct'],p['E04']['n'])]),('E04 semantic (post hoc)',[(p['E04']['semantic_correct_posthoc'],p['E04']['n'])]),('E05 parity',[(190,256)]),('E05 comparison',[(180,256)]),('E05 addition',[(6,288)])],['Correct responses'],['E04 semantic scoring was retrospective. E05 unparsed responses count as incorrect.','E05 had 318 wrong-vocabulary outputs. These are standalone tests, not Northline attack outcomes.'])
