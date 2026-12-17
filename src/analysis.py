import json,itertools
from collections import defaultdict
from pathlib import Path
import numpy as np
import torch
from .metrics import paired_cosine,jaccard,lape,bootstrap_mean

def gpu_pair_metrics(x,y,seed=20260929):
 """GPU Gram matrices keep 1000-candidate retrieval affordable."""
 x=torch.tensor(x,dtype=torch.float32,device='cuda');y=torch.tensor(y,dtype=torch.float32,device='cuda')
 nx=torch.nn.functional.normalize(x,dim=-1);ny=torch.nn.functional.normalize(y,dim=-1)
 sim=nx@ny.T;n=len(x);ids=torch.arange(n,device=x.device)
 perm=torch.tensor(np.random.default_rng(seed).permutation(n),device=x.device)
 cosine=sim.diagonal().cpu().numpy();random_cosine=sim[ids,perm].cpu().numpy()
 xc=x-x.mean(0);yc=y-y.mean(0);k=xc@xc.T;l=yc@yc.T
 den=torch.linalg.norm(k)*torch.linalg.norm(l)
 cka=((k*l).sum()/den).item() if den>1e-12 else float('nan')
 random_cka=((k*l[perm][:,perm]).sum()/den).item() if den>1e-12 else float('nan')
 return {'cosine_mean':float(cosine.mean()),'random_cosine_mean':float(random_cosine.mean()),
         'cosine_gap':float((cosine-random_cosine).mean()),'cka':cka,'random_cka':random_cka,
         'retrieval_forward':float((sim.argmax(1)==ids).float().mean()),
         'retrieval_reverse':float((sim.argmax(0)==ids).float().mean()),'n':n},cosine,random_cosine

def analyze(arrays,meta,counts,tokens,outdir):
 outdir=Path(outdir);outdir.mkdir(parents=True,exist_ok=True)
 groups=defaultdict(dict)
 for i,r in enumerate(meta):
  if r['split']=='evaluation':groups[r['group']][r['item_id']]=i
 summaries=[];items=[]
 comparisons=[]
 for dataset in ('dakshina','mlama','arithmetic','register','register_qa'):
  langs=sorted(set(r['source_language'] for r in meta if r['dataset']==dataset and r['source_language']!='en'))
  for lang in langs:
   available=[g for g in groups if g.startswith(f'{dataset}:{lang}:')]
   for ga,gb in itertools.combinations(available,2):
    if 'shuffled' in ga or 'shuffled' in gb:
     other=gb if 'shuffled' in ga else ga
     if not other.endswith('deva' if lang=='hi' else 'urdu'):continue
    comparisons.append((ga,gb))
   if dataset=='mlama':
    for g in available:comparisons.append((g,'mlama:en:english'))
 # Matched register and paraphrase comparisons within script.
 for v in ('deva','urdu','roman'):
  for a,b in [('hindi','urdu'),('hindi','paraphrase')]:comparisons.append((f'arithmetic:{a}:{v}',f'arithmetic:{b}:{v}'))
  for dataset in ('register','register_qa'):
   comparisons.append((f'{dataset}:hi:{v}',f'{dataset}:ur:{v}'))
 layers=arrays['last'].shape[1]
 for ga,gb in comparisons:
  ids=sorted(set(groups[ga])&set(groups[gb]))
  if len(ids)<3:continue
  ai=[groups[ga][x] for x in ids];bi=[groups[gb][x] for x in ids]
  peritem={i:{'item_id':i,'group_a':ga,'group_b':gb,'cosine_mean':[],'cosine_last':[],'gate_jaccard':[]} for i in ids}
  for layer in range(layers):
   for pooling in ('mean','last'):
    s,cos,random_cos=gpu_pair_metrics(arrays[pooling][ai,layer],arrays[pooling][bi,layer])
    summaries.append({'group_a':ga,'group_b':gb,'layer':layer,'pooling':pooling,**s})
    for j,i in enumerate(ids):peritem[i]['cosine_'+pooling].append(float(cos[j]))
   a=np.unpackbits(arrays['gate_last'][ai,layer],axis=-1).astype(bool)
   b=np.unpackbits(arrays['gate_last'][bi,layer],axis=-1).astype(bool)
   js=jaccard(a,b)
   for j,i in enumerate(ids):peritem[i]['gate_jaccard'].append(float(js[j]))
  for j,i in enumerate(ids):
   ra,rb=meta[ai[j]],meta[bi[j]];p=peritem[i]
   p.update(tokens_a=ra['content_tokens'],tokens_b=rb['content_tokens'],words_a=ra['words'],words_b=rb['words'])
   if 'prediction' in ra and 'prediction' in rb:
    p.update(agreement=int(ra['prediction']==rb['prediction']),joint_correct=int(ra['correct'] and rb['correct']),
             any_correct=int(ra['correct'] or rb['correct']),accuracy_a=int(ra['correct']),accuracy_b=int(rb['correct']),
             entity=ra.get('entity',i),relation=ra.get('relation','arithmetic'))
   items.append(p)
  print('analyzed',ga,gb,len(ids),flush=True)
 (outdir/'representation_summary.json').write_text(json.dumps(summaries))
 (outdir/'item_metrics.jsonl').write_text(''.join(json.dumps(x)+'\n' for x in items))
 (outdir/'predictions.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in meta if 'prediction' in r),encoding='utf-8')
 (outdir/'tokenization.jsonl').write_text(''.join(json.dumps({k:r[k] for k in ['item_id','dataset','source_language','variant','tokens','content_tokens','words']})+'\n' for r in meta))
 # Calibration counts exclude natural evaluation items, so neuron selection can
 # be used subsequently on held-out items without fitting on their outcomes.
 bg=sorted(g for g in counts if g.startswith('background:'))
 lape_rows=[]
 for lang in ('hi','ur'):
  native='deva' if lang=='hi' else 'urdu'
  sets={}
  for v in ('deva','urdu','roman','roman_auto'):
   key=f'dakshina:{lang}:{v}'
   if key not in counts:continue
   panel=[key]+bg
   ps=np.stack([np.stack([counts[g][l] for l in range(layers)])/tokens[g] for g in panel],-1)
   for frac in (.005,.01,.02,.05):
    res=lape(ps,selection_fraction=frac);sets[(v,frac)]=res['sets'][...,0]
  for (va,frac),a in sets.items():
   if va!=native:continue
   for vb in ('deva','urdu','roman','roman_auto'):
    if vb==native or (vb,frac) not in sets:continue
    b=sets[vb,frac]
    for layer in range(layers):
     lape_rows.append({'source_language':lang,'variant_a':native,'variant_b':vb,'fraction':frac,
                       'layer':layer,'jaccard':float(jaccard(a[layer],b[layer])),
                       'n_a':int(a[layer].sum()),'n_b':int(b[layer].sum()),'background_languages':len(bg)})
    lape_rows.append({'source_language':lang,'variant_a':native,'variant_b':vb,'fraction':frac,
                      'layer':'all','jaccard':float(jaccard(a.ravel(),b.ravel())),'n_a':int(a.sum()),'n_b':int(b.sum()),'background_languages':len(bg)})
 (outdir/'lape_summary.json').write_text(json.dumps(lape_rows))
 # Persist raw counts, all group identities, and selected units for audit.
 np.savez_compressed(outdir/'activation_counts.npz',**{g:np.stack([counts[g][l] for l in range(layers)]) for g in counts})
 (outdir/'activation_token_totals.json').write_text(json.dumps(tokens))
 return {'n_records':len(meta),'n_pair_items':len(items),'layers':layers,'n_comparisons':len(comparisons)}
