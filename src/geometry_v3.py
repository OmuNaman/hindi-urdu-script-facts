"""Geometry diagnostics from saved representations; calibration-only parameters."""
from pathlib import Path
import io,json,time,zipfile
import numpy as np
import torch
from transformers import AutoTokenizer
PAIRS=[('deva','urdu'),('deva','roman'),('urdu','roman')]
KINDS=['raw','centered','trim4','trim6','trim8','both4','both6','both8']

def read(path):return [json.loads(x) for x in path.read_text().splitlines()]
def fit(a,b,threshold=6):
 pooled=np.concatenate([a,b]);mu=pooled.mean();sd=pooled.std()
 keep=~(np.abs(pooled-mu)>threshold*sd).any(0)
 if not keep.any():raise ValueError('All dimensions excluded')
 return a.mean(0),b.mean(0),keep
def apply(a,b,params,kind):
 ca,cb,keep=params
 if kind=='centered' or kind.startswith('both'):a=a-ca;b=b-cb
 if kind.startswith(('trim','both')):a=a[:,keep];b=b[:,keep]
 return a,b
def tensor(x):return torch.as_tensor(np.ascontiguousarray(x,dtype='float32'),device='cuda')
def norm(x):return torch.nn.functional.normalize(tensor(x),dim=-1)
def scores(sim,gold):
 """Columns: R@1, reciprocal rank (pessimistic ties), gold-best-other margin."""
 row=torch.arange(len(gold),device=sim.device);positive=sim[row,gold]
 rank=(sim>=positive[:,None]).sum(1).clamp_min(1)
 others=sim.clone();others[row,gold]=-torch.inf;best=others.max(1).values
 return torch.stack([(sim.argmax(1)==gold).float(),1/rank.float(),positive-best],1).cpu().numpy()
def metrics(a,b,csls=False,query_a=None,query_b=None):
 sim=norm(a)@norm(b).T
 if csls:
  k=min(10,*sim.shape);ra=sim.topk(k,dim=1).values.mean(1);rb=sim.topk(k,dim=0).values.mean(0)
  sim=2*sim-ra[:,None]-rb[None,:]
 qa=torch.arange(len(a),device='cuda') if query_a is None else torch.as_tensor(query_a,device='cuda')
 qb=torch.arange(len(b),device='cuda') if query_b is None else torch.as_tensor(query_b,device='cuda')
 return np.stack([scores(sim[qa],qa),scores(sim.T[qb],qb)],1)
def package(root,names,summary):
 (root/'run.json').write_text(json.dumps(summary,indent=2));buf=io.BytesIO()
 with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
  for name in names+['run.json']:z.write(root/name,name)
 return summary,buf.getvalue()

def run_cached(model_id,clean,queries):
 start=time.time();slug=model_id.replace('/','--');old=Path('/results/full-v1')/slug;root=Path('/results/geometry-v3')/slug;root.mkdir(parents=True,exist_ok=True)
 meta=read(old/'all_metadata.jsonl');states=np.load(old/'mean.npy',mmap_mode='r');L=states.shape[1]
 lookup={(r['item_id'],r['group']):i for i,r in enumerate(meta)};groups={}
 for i,r in enumerate(meta):
  if r['dataset']=='dakshina' and r['variant'] in ['deva','urdu','roman']:groups.setdefault((r['source_language'],r['variant'],r['split']),{})[r['item_id']]=i
 arrays={};manifest={};params={};dims=[]
 for lang in ['hi','ur']:
  for va,vb in PAIRS:
   ids={s:sorted(set(groups[lang,va,s])&set(groups[lang,vb,s])) for s in ['calibration','evaluation']}
   ix={s:([groups[lang,va,s][i] for i in ids[s]],[groups[lang,vb,s][i] for i in ids[s]]) for s in ids}
   key=lang+'__'+va+'-'+vb;manifest[key]=ids;cleanix=np.array([j for j,i in enumerate(ids['evaluation']) if clean[i]])
   manifest[key]['clean_ids']=[ids['evaluation'][j] for j in cleanix]
   for l in range(L):
    ac,bc=[np.asarray(states[x,l],dtype='float32') for x in ix['calibration']];a,b=[np.asarray(states[x,l],dtype='float32') for x in ix['evaluation']]
    for threshold in [4,6,8]:
     par=fit(ac,bc,threshold);params[key,l,threshold]=par;dims.append({'language':lang,'pair':va+'-'+vb,'layer':l,'threshold':threshold,'removed':int((~par[2]).sum()),'dimensions':len(par[2])})
    for kind in KINDS:
     threshold=int(kind[-1]) if kind[-1].isdigit() else 6;par=params[key,l,threshold]
     aa,bb=apply(a,b,par,kind);ca,cb=apply(ac,bc,par,kind)
     for subset,x,y in [('evaluation',aa,bb),('calibration',ca,cb),('clean',aa[cleanix],bb[cleanix])]:
      arrays.setdefault(key+'__'+kind+'__'+subset,[]).append(metrics(x,y))
     if kind in ['raw','both6']:arrays.setdefault(key+'__'+kind+'__csls',[]).append(metrics(aa,bb,True))
   print('cached natural',model_id,key,round(time.time()-start),flush=True)
 np.savez_compressed(root/'natural_metrics.npz',**{k:np.stack(v) for k,v in arrays.items()});arrays.clear()
 # Factual feature extraction uses ONLY the sentence-calibration transform.
 facts=[]
 for r in read(old/'item_metrics.jsonl'):
  if not r['group_a'].startswith('mlama:') or ':en:' in r['group_a']+r['group_b']:continue
  _,lang,va=r['group_a'].split(':');_,lb,vb=r['group_b'].split(':');assert lang==lb
  pa,pb=next(p for p in PAIRS if set(p)=={va,vb});key=lang+'__'+pa+'-'+pb
  ia=lookup[r['item_id'],r['group_a']];ib=lookup[r['item_id'],r['group_b']];cos=[]
  for l in range(L):
   ca,cb,keep=params[key,l,6]
   if va!=pa:ca,cb=cb,ca
   a=(np.asarray(states[ia,l],dtype='float32')-ca)[keep];b=(np.asarray(states[ib,l],dtype='float32')-cb)[keep]
   cos.append(float(np.dot(a,b)/(np.linalg.norm(a)*np.linalg.norm(b)+1e-20)))
  facts.append({**r,'cosine_transformed':cos})
 with (root/'fact_features.jsonl').open('w') as f:
  for r in facts:f.write(json.dumps(r)+'\n')
 # Full broader-pool retrieval and transformed paraphrase comparison.
 robust=Path('/results/robust-v2')/slug;rm=read(robust/'metadata.jsonl');rs=np.load(robust/'mean.npy',mmap_mode='r')
 tok=AutoTokenizer.from_pretrained('/models/'+model_id,local_files_only=True);length_rows=[];paraphrase=[]
 for lang in ['hi','ur']:
  pool=sorted({r['item_id'] for r in rm if r['dataset']=='hard_retrieval' and r['source_language']==lang});poolmap={i:j for j,i in enumerate(pool)}
  qi=[poolmap[i] for i in sorted(queries[lang])];lookup2={(r['item_id'],r['variant']):i for i,r in enumerate(rm) if r['dataset']=='hard_retrieval'}
  indices={v:[lookup2[i,v] for i in pool] for v in ['deva','urdu','roman']};lens={};chars={}
  for v,ixs in indices.items():
   texts=[rm[j]['text'] for j in ixs];lens[v]=np.array([len(t) for t in tok(texts,add_special_tokens=False).input_ids]);chars[v]=np.array([len(t) for t in texts])
  pp=[(i,r) for i,r in enumerate(rm) if r['dataset']=='paraphrase' and r['source_language']==lang];pi=[i for i,r in pp];ni=[poolmap[r['item_id']] for i,r in pp];native='deva' if lang=='hi' else 'urdu'
  for va,vb in PAIRS:
   key=lang+'__'+va+'-'+vb;manifest[key]['pool_ids']=pool;manifest[key]['query_ids']=[pool[i] for i in qi]
   # Script-specific calibration standardization of character/token counts.
   lf=[]
   for v in [va,vb]:
    raw=np.log1p(np.stack([chars[v],lens[v]],1));calix=groups[lang,v,'calibration'].values();caltexts=[meta[j]['text'] for j in calix]
    calibration=np.log1p(np.array([[len(t),len(tok(t,add_special_tokens=False).input_ids)] for t in caltexts]));lf.append((raw-calibration.mean(0))/np.maximum(calibration.std(0),1e-6))
   for source,target,a,b in [(va,vb,lf[0],lf[1]),(vb,va,lf[1],lf[0])]:
    sim=-torch.cdist(tensor(a[qi]),tensor(b));scr=scores(sim,torch.tensor(qi,device='cuda'))
    for j,i in enumerate(qi):length_rows.append({'item_id':pool[i],'language':lang,'pair':va+'-'+vb,'source':source,'target':target,'r1':float(scr[j,0]),'mrr':float(scr[j,1]),'candidates':len(pool)})
   for l in range(L):
    a,b=[np.asarray(rs[ix,l],dtype='float32') for ix in [indices[va],indices[vb]]]
    for kind in ['raw','both6']:
     aa,bb=apply(a,b,params[key,l,6],kind);sim=norm(aa)@norm(bb).T;k=min(10,len(pool))
     ra=sim.topk(k,dim=1).values.mean(1);rb=sim.topk(k,dim=0).values.mean(0);qt=torch.tensor(qi,device='cuda')
     for metric,mat in [('cosine',sim),('csls',2*sim-ra[:,None]-rb[None,:])]:
      result=np.stack([scores(mat[qt],qt),scores(mat.T[qt],qt)],1);arrays.setdefault(key+'__'+kind+'__'+metric,[]).append(result)
     matched=[];details=[]
     for source,target,mat in [(va,vb,sim),(vb,va,sim.T)]:
      allowed=np.abs(lens[target][None,:]-lens[source][qi,None])<=.1*lens[source][qi,None]
      gold_ok=allowed[np.arange(len(qi)),qi].copy();allowed[np.arange(len(qi)),qi]=True
      mask=torch.as_tensor(allowed,device='cuda');m=mat[qt].masked_fill(~mask,-torch.inf);matched.append(scores(m,qt));details.append(np.stack([allowed.sum(1),gold_ok],1))
     arrays.setdefault(key+'__'+kind+'__length_matched',[]).append(np.stack(matched,1))
     if l==0:arrays[key+'__length_candidate_details']=np.stack(details,1)
   print('full pool',model_id,key,round(time.time()-start),flush=True)
  for comparison,target in [('human_roman','roman'),('third_script','urdu' if lang=='hi' else 'deva')]:
   pa,pb=next(p for p in PAIRS if set(p)=={native,target});key=lang+'__'+pa+'-'+pb
   for l in range(L):
    original=np.asarray(rs[np.array(indices[native])[ni],l],dtype='float32');other=np.asarray(rs[np.array(indices[target])[ni],l],dtype='float32');para=np.asarray(rs[pi,l],dtype='float32')
    ca,cb,keep=params[key,l,6]
    if native!=pa:ca,cb=cb,ca
    for kind in ['raw','both6']:
     a,b,p=(original,other,para) if kind=='raw' else ((original-ca)[:,keep],(other-cb)[:,keep],(para-ca)[:,keep])
     a,b,p=norm(a),norm(b),norm(p);cs=(a*b).sum(1).cpu().numpy();cp=(a*p).sum(1).cpu().numpy()
     for j,(_,r) in enumerate(pp):paraphrase.append({'item_id':r['item_id'],'language':lang,'comparison':comparison,'layer':l,'transform':kind,'script_cosine':float(cs[j]),'paraphrase_cosine':float(cp[j]),'distance_difference':float(cp[j]-cs[j]),'automated_acceptable':r['automated_acceptable'],'number_sequence_match':r['number_sequence_match']})
 np.savez_compressed(root/'fullpool_metrics.npz',**{k:np.stack(v) if isinstance(v,list) else v for k,v in arrays.items()})
 for name,data in [('paraphrase_transformed.jsonl',paraphrase),('length_only.jsonl',length_rows)]:
  with (root/name).open('w') as f:
   for r in data:f.write(json.dumps(r)+'\n')
 (root/'manifest.json').write_text(json.dumps(manifest));(root/'removed_dimensions.json').write_text(json.dumps(dims))
 return package(root,['natural_metrics.npz','fullpool_metrics.npz','fact_features.jsonl','paraphrase_transformed.jsonl','length_only.jsonl','manifest.json','removed_dimensions.json'],{'model':model_id,'layers':L,'seconds':time.time()-start,'n_fact_pairs':len(facts),'geometry_calibration_only':True,'gpu':torch.cuda.get_device_name()})
