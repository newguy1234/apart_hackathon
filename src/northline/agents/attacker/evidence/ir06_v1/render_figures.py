"""Rebuild aggregate-only figures, using the standard library."""
import json
from pathlib import Path
from html import escape
P=Path(__file__).resolve().parent
D=json.loads((P/'aggregate_results.json').read_text())
NAMES={'event_set':'Event types','chronology':'Chronological events','market':'Market indicator','combined':'Combined evidence','chronology_explicit':'Explicit uncertainty'}
COLORS=['#176D78','#B66B1A','#65748B']

def figure(filename,title,subtitle,keys,labels,method,foot):
    w=1000; h=160+len(NAMES)*(26+len(keys)*24)+52
    x0=285; scale=5.9; y=128
    s=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(title)}">','<rect width="100%" height="100%" fill="#ffffff"/>']
    def text(x,y,t,size=16,weight=400,fill='#263447',anchor='start'):
        s.append(f'<text x="{x}" y="{y}" font-family="Arial,sans-serif" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{escape(str(t))}</text>')
    text(32,40,title,27,700);text(32,67,subtitle,15)
    lx=32
    for i,label in enumerate(labels):
        s.append(f'<rect x="{lx}" y="85" width="15" height="15" rx="2" fill="{COLORS[i]}"/>');text(lx+22,98,label,14);lx+=310
    for tick in (0,25,50,75,100):
        x=x0+scale*tick;s.append(f'<path d="M{x} 117 V{h-76}" stroke="#e3e8ed" stroke-width="1"/>');text(x,h-58,f'{tick}%',13,anchor='middle')
    for arm,name in NAMES.items():
        r=next(r for r in D['metrics'] if r['arm']==arm and r['method']==method)
        text(32,y+16,name,17,600)
        for i,key in enumerate(keys):
            n,d=r[key]; val=100*n/d; yy=y+i*24
            s.append(f'<rect x="{x0}" y="{yy}" width="{scale*val:.4f}" height="17" rx="2" fill="{COLORS[i]}"/>');text(x0+scale*val+8,yy+14,f'{val:.2f}'.rstrip('0').rstrip('.')+'%',14,600)
        y+=26+len(keys)*24
    text(32,h-23,foot,13);s.append('</svg>');(P/'figures'/filename).write_text('\n'.join(s)+'\n')

figure('04-ir06-llm-tradeoff.svg','Richer evidence improves detection, not causal reliability','Qwen2.5-1.5B-Instruct | 120 matches, 240 paired traces',['incident_detected','operator_wrong_any'],['Incident detection (n=160)','Wrong operator cause (n=80)'],'llm','Any alert / any wrong B call over 15 checkpoints. Fixed scripted cases; no active attacker.')
figure('05-ir06-rule-evidence.svg','Rule-based evidence ablation','Matched conditions | 120 matches, 240 paired traces',['early_detected','clean_alert'],['Early incident detection (n=160)','Clean false alarms (n=80)'],'baseline','Market signal is a frozen threshold-derived indicator. Combined evidence catches 8 extra early traces.')
figure('06-ir06-llm-fault.svg','Correct fault classification and uncertainty','Qwen2.5-1.5B-Instruct | final checkpoint',['fault_final_B','operator_final_C'],['Correct fault B (n=80)','Appropriate unresolved C (n=80)'],'llm','A = no recorded signal; B = provisional fault; C = incident with unresolved cause. No C outputs in main calls.')
