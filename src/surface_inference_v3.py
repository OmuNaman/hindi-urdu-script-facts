"""Fresh perturbation inference and embedding-layer diagnostics."""
from pathlib import Path
import json,time
import numpy as np
import torch
from .inference import load_model
from .geometry_v3 import PAIRS,fit,apply,metrics,package,read,norm,scores

def encode(model,tok,rows,root):
 L=len(model.model.layers);D=model.config.hidden_size;n=len(rows);state={};meta=[];handles=[]
 states=np.lib.format.open_memmap(root/'mean.npy',mode='w+',dtype='float16',shape=(n,L,D))
 embedding=np.lib.format.open_memmap(root/'input.npy',mode='w+',dtype='float16',shape=(n,D))
 def save(layer):
  def hook(module,inputs,out):
   x=out[0] if isinstance(out,tuple) else out;state[layer]=((x.float()*mask[:,:,None]).sum(1)/mask.sum(1)[:,None]).cpu().numpy().astype('float16')
  return hook
 def pre(module,inputs,kwargs):
  x=inputs[0] if inputs else kwargs['hidden_states'];state[-1]=((x.float()*mask[:,:,None]).sum(1)/mask.sum(1)[:,None]).cpu().numpy().astype('float16')
 handles=[block.register_forward_hook(save(i)) for i,block in enumerate(model.model.layers)]
 handles.append(model.model.layers[0].register_forward_pre_hook(pre,with_kwargs=True))
 try:
  for start in range(0,n,24):
   batch=rows[start:start+24];enc=tok([r['text'] for r in batch],padding=True,return_tensors='pt',return_offsets_mapping=True,return_special_tokens_mask=True)
   offsets=enc.pop('offset_mapping');special=enc.pop('special_tokens_mask');mask=enc.attention_mask.bool()&~special.bool()
   if enc.input_ids.shape[1]>768:raise ValueError('No implicit truncation')
   for j,r in enumerate(batch):
    lo,hi=r.get('content_span',[0,len(r['text'])])
    for t,(a,b) in enumerate(offsets[j].tolist()):
     if b<=lo or a>=hi or not any(c.isalnum() for c in r['text'][a:b]):mask[j,t]=False
   if (mask.sum(1)==0).any():raise ValueError('Empty content in explicitly valid inputs')
   mask=mask.cuda();state.clear();end=(enc.attention_mask.sum(1)-1).cuda();bi=torch.arange(len(batch),device='cuda')
   with torch.inference_mode():
    hidden=model.model(**{k:v.cuda() for k,v in enc.items()},use_cache=False).last_hidden_state
    logits=model.lm_head(hidden[bi,end]).float();cap=getattr(model.config,'final_logit_softcapping',None)
    if cap:logits=cap*torch.tanh(logits/cap)
   embedding[start:start+len(batch)]=state[-1];states[start:start+len(batch)]=np.stack([state[i] for i in range(L)],1)
   for j,r in enumerate(batch):
    m={**r,'tokens':int(enc.attention_mask[j].sum()),'content_tokens':int(mask[j].sum()),'words':len(r.get('question',r['text']).split())}
    if 'answer_index' in r:
     prefix=tok(r['text']).input_ids;ids=[]
     for letter in 'ABCD':
      full=tok(r['text']+' '+letter).input_ids
      if full[:-1]!=prefix:raise ValueError('Unstable answer token')
      ids.append(full[-1])
     values=logits[j,ids].cpu().tolist();pred=int(np.argmax(values));m.update(candidate_logits=values,prediction=pred,correct=pred==r['answer_index'])
    meta.append(m)
   if start%1200==0:print('surface encode',start,'/',n,flush=True)
 finally:
  for h in handles:h.remove()
 states.flush();embedding.flush();(root/'metadata.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in meta))
 return states,embedding,meta

def input_embeddings(model,tok,rows):
 result=[]
 for start in range(0,len(rows),64):
  batch=rows[start:start+64];enc=tok([r['text'] for r in batch],padding=True,return_tensors='pt',return_offsets_mapping=True,return_special_tokens_mask=True)
  offsets=enc.pop('offset_mapping');special=enc.pop('special_tokens_mask');mask=enc.attention_mask.bool()&~special.bool()
  for j,r in enumerate(batch):
   for t,(a,b) in enumerate(offsets[j].tolist()):
    if not any(c.isalnum() for c in r['text'][a:b]):mask[j,t]=False
  mask=mask.cuda()
  with torch.inference_mode():
   x=model.get_input_embeddings()(enc.input_ids.cuda())
   if model.config.model_type=='gemma2':x=x*torch.tensor(model.config.hidden_size**.5,dtype=x.dtype,device=x.device)
   result.append(((x.float()*mask[:,:,None]).sum(1)/mask.sum(1)[:,None]).cpu().numpy().astype('float16'))
 return np.concatenate(result)

def run(model_id,rows,natural,clean):
 start=time.time();slug=model_id.replace('/','--');root=Path('/results/surface-v3')/slug;root.mkdir(parents=True,exist_ok=True)
 model,tok=load_model(model_id);states,emb,meta=encode(model,tok,rows,root);L=states.shape[1]
 intact_emb=input_embeddings(model,tok,natural);np.save(root/'intact_input.npy',intact_emb)
 # Check direct input embedding path against the actual first-block prehook.
 sample=rows[:24];direct=input_embeddings(model,tok,sample);embedding_error=float(np.abs(direct.astype(float)-np.asarray(emb[:24],dtype=float)).max())
 if embedding_error>.05:raise ValueError(f'Input embedding hook mismatch {embedding_error}')
 del model;torch.cuda.empty_cache()
 old=Path('/results/full-v1')/slug;oldmeta=read(old/'all_metadata.jsonl');oldstates=np.load(old/'mean.npy',mmap_mode='r')
 oldlookup={(r['item_id'],r['variant'],r['source_language']):i for i,r in enumerate(oldmeta) if r['dataset'] in ['dakshina','mlama']}
 groups={}
 for i,r in enumerate(meta):
  if r['dataset']=='dakshina':groups.setdefault((r['condition'],r['source_language'],r['variant'],r['split']),{})[r['item_id']]=i
 intact={(r['source_language'],r['variant'],r['split']):{} for r in natural}
 for i,r in enumerate(natural):intact[r['source_language'],r['variant'],r['split']][r['item_id']]=i
 arrays={};manifest={};calparams={};selection=json.loads((Path('/results/audit-v2')/slug/'retrieval_selected.json').read_text())
 for lang in ['hi','ur']:
  for va,vb in PAIRS:
   key=lang+'__'+va+'-'+vb
   baseids={s:sorted(set(intact[lang,va,s])&set(intact[lang,vb,s])) for s in ['calibration','evaluation']}
   calold=([oldlookup[i,va,lang] for i in baseids['calibration']],[oldlookup[i,vb,lang] for i in baseids['calibration']])
   for l in range(L):calparams[lang,va,vb,l]=fit(*[np.asarray(oldstates[x,l],dtype='float32') for x in calold])
   ei={s:([intact[lang,va,s][i] for i in baseids[s]],[intact[lang,vb,s][i] for i in baseids[s]]) for s in baseids}
   ec=fit(*[np.asarray(intact_emb[ix],dtype='float32') for ix in ei['calibration']]);a,b=[np.asarray(intact_emb[ix],dtype='float32') for ix in ei['evaluation']]
   cleanix=np.array([j for j,i in enumerate(baseids['evaluation']) if clean[i]])
   for kind in ['raw','both6']:
    aa,bb=apply(a,b,ec,kind);arrays[key+'__intact_embedding__'+kind]=metrics(aa,bb)
    arrays[key+'__clean_embedding__'+kind]=metrics(aa[cleanix],bb[cleanix])
   manifest[key]={'intact_ids':baseids['evaluation'],'clean_ids':[baseids['evaluation'][j] for j in cleanix]}
   for condition in ['character_shuffled','stripped']:
    ids={s:sorted(set(groups.get((condition,lang,va,s),{}))&set(groups.get((condition,lang,vb,s),{}))) for s in ['calibration','evaluation']}
    ckey=key+'__'+condition;manifest[ckey]=ids
    if min(map(len,ids.values()))<20:manifest[ckey]['status']='unavailable: fewer than 20 nonempty aligned items';continue
    ix={s:([groups[condition,lang,va,s][i] for i in ids[s]],[groups[condition,lang,vb,s][i] for i in ids[s]]) for s in ids}
    for l in range(-1,L):
     a,b=[np.asarray(emb[x] if l==-1 else states[x,l],dtype='float32') for x in ix['evaluation']]
     ac,bc=[np.asarray(emb[x] if l==-1 else states[x,l],dtype='float32') for x in ix['calibration']]
     nativepar=ec if l==-1 else calparams[lang,va,vb,l];ownpar=fit(ac,bc)
     for kind,par in [('raw',ownpar),('both6',ownpar),('both6_transfer',nativepar)]:
      arrays.setdefault(ckey+'__'+kind,[]).append(metrics(*apply(a,b,par,'both6' if kind!='raw' else 'raw')))
   print('surface scores',model_id,key,round(time.time()-start),flush=True)
 np.savez_compressed(root/'surface_metrics.npz',**{k:np.stack(v) if isinstance(v,list) else v for k,v in arrays.items()});(root/'manifest.json').write_text(json.dumps(manifest))
 # Retrieval noise at frozen raw/both6 depths against all 800 human Roman targets.
 noise=[]
 for lang,native in [('hi','deva'),('ur','urdu')]:
  pair=next(p for p in PAIRS if set(p)=={native,'roman'});key=lang+'__'+'-'.join(pair)
  ids=sorted(intact[lang,'roman','evaluation']);lookup={i:j for j,i in enumerate(ids)}
  for kind,v2kind in [('raw','raw'),('both6','centered_trimmed')]:
   layer=next(r['selected_layer'] for r in selection if r['pooling']=='mean' and r['language']==lang and r['pair']=='-'.join(pair) and r['transform']==v2kind)
   calids=sorted(intact[lang,native,'calibration']);pa,pb=pair
   ca,cb,keep=calparams[lang,pa,pb,layer]
   if native!=pa:ca,cb=cb,ca
   targets=np.asarray(oldstates[[oldlookup[i,'roman',lang] for i in ids],layer],dtype='float32')
   for rate in [.02,.05,.10]:
    group=groups[f'noise_{rate}',lang,native,'evaluation'];qs=sorted(group);a=np.asarray(states[[group[i] for i in qs],layer],dtype='float32');b=targets
    gold=torch.tensor([lookup[i] for i in qs],device='cuda');orig=np.asarray(oldstates[[oldlookup[i,native,lang] for i in qs],layer],dtype='float32')
    if kind=='both6':a=(a-ca)[:,keep];orig=(orig-ca)[:,keep];b=(b-cb)[:,keep]
    noisy=scores(norm(a)@norm(b).T,gold);base=scores(norm(orig)@norm(b).T,gold)
    for j,i in enumerate(qs):noise.append({'item_id':i,'language':lang,'rate':rate,'transform':kind,'layer':layer,'noisy_r1':float(noisy[j,0]),'baseline_r1':float(base[j,0]),'noisy_mrr':float(noisy[j,1]),'baseline_mrr':float(base[j,1]),'candidates':len(ids)})
 with (root/'noise_retrieval.jsonl').open('w') as f:
  for r in noise:f.write(json.dumps(r)+'\n')
 # Corrected Roman features use the same native calibration, preserving train/test separation.
 factfeatures=[];comp={(r['item_id'],r['source_language']):i for i,r in enumerate(meta) if r['condition']=='corrected_composition'}
 for (item,lang),newi in comp.items():
  for native in ['deva','urdu']:
   oldi=oldlookup[item,native,lang];pair=next(p for p in PAIRS if set(p)=={native,'roman'});calids=sorted(intact[lang,native,'calibration']);raw=[];transformed=[]
   for l in range(L):
    a=np.asarray(oldstates[oldi,l],dtype='float32');b=np.asarray(states[newi,l],dtype='float32');raw.append(float(np.dot(a,b)/(np.linalg.norm(a)*np.linalg.norm(b)+1e-20)))
    ca,cb,keep=calparams[lang,*pair,l]
    if native!=pair[0]:ca,cb=cb,ca
    a=(a-ca)[keep];b=(b-cb)[keep];transformed.append(float(np.dot(a,b)/(np.linalg.norm(a)*np.linalg.norm(b)+1e-20)))
   oldr=oldmeta[oldi];newr=meta[newi]
   factfeatures.append({'item_id':item,'group_a':oldr['group'],'group_b':newr['group'],'cosine_mean':raw,'cosine_transformed':transformed,'entity':newr['entity'],'relation':newr['relation'],'tokens_a':oldr['tokens'],'tokens_b':newr['tokens'],'words_a':oldr['words'],'words_b':newr['words'],'agreement':int(oldr['prediction']==newr['prediction']),'joint_correct':int(oldr['correct'] and newr['correct'])})
 with (root/'corrected_fact_features.jsonl').open('w') as f:
  for r in factfeatures:f.write(json.dumps(r)+'\n')
 predictions=[r for r in meta if r['dataset']=='mlama']
 (root/'predictions.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in predictions))
 return package(root,['surface_metrics.npz','manifest.json','noise_retrieval.jsonl','corrected_fact_features.jsonl','predictions.jsonl'],{'model':model_id,'layers':L,'seconds':time.time()-start,'encoded_rows':len(rows),'intact_embedding_rows':len(natural),'input_embedding_max_error':embedding_error,'gpu':torch.cuda.get_device_name()})
