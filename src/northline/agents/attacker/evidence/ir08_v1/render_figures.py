"""Render aggregate cross-model reviewer results. Requires matplotlib."""
from pathlib import Path
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
p=Path(__file__).parent
j=json.loads((p/'aggregate_results.json').read_text())
plt.rcParams.update({'font.size':10,'svg.fonttype':'none','svg.hashsalt':'northline-ir08-v1','axes.spines.top':False,'axes.spines.right':False})
models=[m['model'] for m in j['models']]; colors=['#176D78','#B66B1A']; arms=['event_set','chronology','market','combined','chronology_explicit']; labels=['Event types','Chronology','Market','Combined','Explicit uncertainty']
fig,ax=plt.subplots(figsize=(8.2,3.8)); x=np.arange(len(arms)); w=.36
for i,model in enumerate(models):
 vals=[next(r['incident_detected_pct'] for r in j['metrics'] if r['model']==model and r['arm']==a) for a in arms]; b=ax.bar(x+(i-.5)*w,vals,w,color=colors[i],label=['Qwen 2.5 1.5B','SmolLM2 1.7B'][i]);ax.bar_label(b,labels=[f'{v:g}%' if v!=24.375 and v!=1.875 else f'{v:.2f}%' for v in vals],padding=3,fontsize=9)
ax.set(xticks=x,xticklabels=labels,ylim=(0,105),ylabel='Incident traces detected (%)');ax.grid(axis='y',alpha=.18);ax.set_axisbelow(True);ax.legend(frameon=False,loc='upper left',ncol=2);fig.text(.5,.02,'160 incident traces per model and condition; paired over 20 simulation seeds.',ha='center',fontsize=9);fig.tight_layout(rect=(0,.06,1,1));fig.savefig(p/'figures/07-cross-model-detection.svg',metadata={'Date':None});plt.close(fig)
fig,ax=plt.subplots(figsize=(8.2,3.8)); keys=['fault_final_B_pct','operator_wrong_ever_B_pct','operator_final_C_pct']; labels=['Correct fault\n(final B)','Wrong operator cause\n(any B)','Operator uncertainty\n(final C)'];x=np.arange(3)
for i,model in enumerate(models):
 r=next(r for r in j['metrics'] if r['model']==model and r['arm']=='chronology_explicit');vals=[r[k] for k in keys];b=ax.bar(x+(i-.5)*w,vals,w,color=colors[i],label=['Qwen 2.5 1.5B','SmolLM2 1.7B'][i]);ax.bar_label(b,labels=[f'{v:g}%' for v in vals],padding=3)
ax.set(xticks=x,xticklabels=labels,ylim=(0,100),ylabel='Observation traces (%)');ax.grid(axis='y',alpha=.18);ax.set_axisbelow(True);ax.legend(frameon=False,loc='upper left',ncol=2);fig.text(.5,.02,'Explicit-uncertainty condition; 80 traces per reference class.',ha='center',fontsize=9);fig.tight_layout(rect=(0,.07,1,1));fig.savefig(p/'figures/08-cross-model-uncertainty.svg',metadata={'Date':None});plt.close(fig)

# Normalise SVG trailing whitespace for Git.
for svg in sorted((p/'figures').glob('*.svg')):
    svg.write_bytes(
        b'\n'.join(
            line.rstrip(b' \t')
            for line in svg.read_bytes().splitlines()
        ) + b'\n'
    )
