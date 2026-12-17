"""Existing count tensors and rendering outputs; no new model inference."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import torch
from src.identity_v4 import factorial,LANGS
ROOT=Path(__file__).parent;OUT=ROOT/'../../outputs/revision-v4/tables';OUT.mkdir(parents=True,exist_ok=True)
def read(p):return [json.loads(x) for x in p.read_text(encoding='utf-8').splitlines()]

def saved():
 rows=[]
 for panel in ['released_available_9','our_hindi_urdu']:
  probs={}
  for mode in ['native','romanized']:
   path=next((ROOT/'results/verma-v3-compatible'/panel/mode/'specific').glob('lape_neuron*.pt'))
   x=torch.load(path,map_location='cpu',weights_only=False);assert x['sorted_lang']==LANGS
   probs[mode]=(x['over_zero_token'].to_dense()/x['num_tokens']).numpy()
  rows += [dict(panel=panel,**r) for r in factorial(probs['native'],probs['romanized'])]
 pd.DataFrame(rows).to_csv(OUT/'identity_saved_counts_factorial.csv',index=False)
 print(pd.DataFrame(rows).query('fraction==.01 and identity=="icu_observed" and comparison in ["target_only","background_only","both"]')[['panel','language','comparison','jaccard']].to_string(index=False))

def rendering():
 att=json.loads((ROOT/'data/revision-v3/attested_cohort.json').read_text());rows=[]
 for spec in json.loads((ROOT/'configs/models.json').read_text()):
  model=spec['id'].replace('/','--')
  old=read(ROOT/'results/full-v1'/model/'predictions.jsonl')
  fresh=read(ROOT/'results/surface-v3'/model/'predictions.jsonl')
  lookup={(r['item_id'],r['source_language'],r['variant']):r for r in old if r['dataset']=='mlama'}
  for r in fresh:
   if r['condition']=='corrected_composition':lookup[r['item_id'],r['source_language'],r['variant']]=r
  for lang,native in [('hi','deva'),('ur','urdu')]:
   ids=sorted({i for i,l,v in lookup if l==lang})
   for subset,items in [('all',ids),('fully_attested',sorted(att[lang]['selected_ids']))]:
    values=np.array([[lookup[i,lang,v]['correct'] for v in [native,'roman','roman_lexicon_v3']] for i in items],float)
    entities=[lookup[i,lang,native]['entity'] for i in items];u,inv=np.unique(entities,return_inverse=True)
    w=np.random.default_rng(20261003).multinomial(len(u),np.ones(len(u))/len(u),size=2000)[:,inv].astype(float);w/=w.sum(1,keepdims=True)
    bs=w@values;means=values.mean(0)
    for metric,val,draw in [('native',means[0],bs[:,0]),('uroman',means[1],bs[:,1]),('composed',means[2],bs[:,2]),
                           ('residual_gap',means[0]-means[2],bs[:,0]-bs[:,2])]:
     lo,hi=np.quantile(draw,[.025,.975]);rows.append(dict(model=model,language=lang,subset=subset,metric=metric,n=len(items),clusters=len(u),mean=val,lo=lo,hi=hi,stable=True))
    den=means[0]-means[1];bd=bs[:,0]-bs[:,1];valid=(bd!=0)&(np.sign(bd)==np.sign(den))
    share=(means[2]-means[1])/den if den else None;draw=(bs[valid,2]-bs[valid,1])/bd[valid]
    lo,hi=np.quantile(draw,[.025,.975]) if len(draw) else [None,None]
    rows.append(dict(model=model,language=lang,subset=subset,metric='share_closed',n=len(items),clusters=len(u),mean=share,lo=lo,hi=hi,stable=bool(valid.mean()>=.95),valid_fraction=valid.mean()))
 pd.DataFrame(rows).to_csv(OUT/'rendering_gap_closure.csv',index=False)
 print('Rendering gap closure:',len(rows),'rows')

if __name__=='__main__':saved();rendering()
