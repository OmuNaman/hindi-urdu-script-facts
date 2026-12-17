"""Strong surface controls and full-pool cross-script paraphrase retrieval."""
from pathlib import Path
import json,time
import numpy as np
import torch
from .geometry_v3 import fit,apply,metrics,read,norm,scores,package
from .surface_inference_v3 import encode
from .inference import load_model


def run(model_id,rows):
 start=time.time();slug=model_id.replace('/','--');root=Path('/results/retrieval-v4')/slug;root.mkdir(parents=True,exist_ok=True)
 if (root/'run.json').exists():raise RuntimeError('Completed retrieval exists; refusing overwrite')
 model,tok=load_model(model_id);states,emb,meta=encode(model,tok,rows,root);L=states.shape[1]
 del model;torch.cuda.empty_cache()
 old=Path('/results/full-v1')/slug;om=read(old/'all_metadata.jsonl');os=np.load(old/'mean.npy',mmap_mode='r')
 groups={};original={}
 for i,r in enumerate(meta):groups.setdefault((r['condition'],r['source_language'],r['variant'],r['split']),{})[r['item_id']]=i
 for i,r in enumerate(om):
  if r['dataset']=='dakshina':original.setdefault((r['source_language'],r['variant'],r['split']),{})[r['item_id']]=i
 arrays={};manifest={};params={}
 for lang,native in [('hi','deva'),('ur','urdu')]:
  key=lang+'__'+native+'-roman';ci=sorted(original[lang,native,'calibration'])
  for l in range(L):params[lang,l]=fit(*[np.asarray(os[[original[lang,v,'calibration'][i] for i in ci],l],dtype='float32') for v in [native,'roman']])
  for condition in sorted({r['condition'] for r in meta}):
   ids={s:sorted(groups[condition,lang,native,s]) for s in ['calibration','evaluation']}
   assert all(ids[s]==sorted(groups[condition,lang,'roman',s]) for s in ids)
   ix={s:[[groups[condition,lang,v,s][i] for i in ids[s]] for v in [native,'roman']] for s in ids}
   ck=key+'__'+condition;manifest[ck]=ids
   for l in range(L):
    cal=[np.asarray(states[x,l],dtype='float32') for x in ix['calibration']]
    a,b=[np.asarray(states[x,l],dtype='float32') for x in ix['evaluation']]
    own=fit(*cal)
    for kind,par in [('raw',own),('both6',own),('both6_transfer',params[lang,l])]:
     arrays.setdefault(ck+'__'+kind,[]).append(metrics(*apply(a,b,par,'raw' if kind=='raw' else 'both6')))
   print('strong surface',model_id,lang,condition,round(time.time()-start),flush=True)
 np.savez_compressed(root/'surface_metrics.npz',**{k:np.stack(v) for k,v in arrays.items()})
 (root/'manifest.json').write_text(json.dumps(manifest));arrays.clear()
 robust=Path('/results/robust-v2')/slug;rm=read(robust/'metadata.jsonl');rs=np.load(robust/'mean.npy',mmap_mode='r')
 paraphrase=[]
 for lang,native in [('hi','deva'),('ur','urdu')]:
  pool=sorted({r['item_id'] for r in rm if r['dataset']=='hard_retrieval' and r['source_language']==lang})
  lookup={(r['item_id'],r['variant']):i for i,r in enumerate(rm) if r['dataset']=='hard_retrieval'}
  pmap={i:j for j,i in enumerate(pool)};pp=sorted([(i,r) for i,r in enumerate(rm) if r['dataset']=='paraphrase' and r['source_language']==lang],key=lambda x:x[1]['item_id'])
  pi=[i for i,r in pp];qi=[pmap[r['item_id']] for i,r in pp];gold=torch.tensor(qi,device='cuda')
  ix={v:[lookup[i,v] for i in pool] for v in [native,'roman']}
  for l in range(L):
   n=np.asarray(rs[ix[native],l],dtype='float32');r=np.asarray(rs[ix['roman'],l],dtype='float32');p=np.asarray(rs[pi,l],dtype='float32')
   ca,cb,keep=params[lang,l]
   for kind in ['raw','both6']:
    nn,rr,ppp=(n,r,p) if kind=='raw' else ((n-ca)[:,keep],(r-cb)[:,keep],(p-ca)[:,keep])
    for condition,query,target in [('script_only',nn[qi],rr),('rewording_only',ppp,nn),('both',ppp,rr)]:
     value=scores(norm(query)@norm(target).T,gold)
     for j,(_,row) in enumerate(pp):
      paraphrase.append({'item_id':row['item_id'],'language':lang,'layer':l,'condition':condition,'transform':kind,
       'r1':float(value[j,0]),'mrr':float(value[j,1]),'margin':float(value[j,2]),'candidates':len(pool),
       'critic_accepted':bool(row['automated_acceptable'] and row['number_sequence_match'])})
  manifest[lang+'_paraphrases']={'pool_ids':pool,'query_ids':[r['item_id'] for _,r in pp]}
  print('cross-script paraphrases',model_id,lang,round(time.time()-start),flush=True)
 (root/'paraphrase_retrieval.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in paraphrase))
 (root/'manifest.json').write_text(json.dumps(manifest))
 return package(root,['surface_metrics.npz','manifest.json','paraphrase_retrieval.jsonl'],
     {'model':model_id,'seconds':time.time()-start,'layers':L,'encoded_rows':len(rows),'gpu':torch.cuda.get_device_name()})
