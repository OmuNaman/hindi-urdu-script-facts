"""Resume saved embeddings with GPU candidate matrices instead of repeated gathers."""
from pathlib import Path
import io,json,time,zipfile
import numpy as np
import torch
from .revision_audit import PAIRS,TRANSFORMS

def run(model_id,sets,encoding_seconds=0,resumed=True):
 start=time.time()-encoding_seconds;root=Path('/results/robust-v2')/model_id.replace('/','--')
 rows=[json.loads(x) for x in (root/'metadata.jsonl').read_text().splitlines()];states=np.load(root/'mean.npy',mmap_mode='r');L=states.shape[1]
 assert len(rows)==len(states)==28324
 audit=Path('/results/audit-v2')/model_id.replace('/','--');params=np.load(audit/'calibration_transforms.npz');scores=[];paraphrase=[];kernel_max_error=0.;kernel_mismatches=0;kernel_checks=0
 def norm(x):return torch.nn.functional.normalize(x,dim=-1)
 for lang in ['hi','ur']:
  qs=[r for r in sets if r['language']==lang];pool=sorted({r['item_id'] for r in rows if r['dataset']=='hard_retrieval' and r['source_language']==lang});index={i:j for j,i in enumerate(pool)}
  lookup={(r['item_id'],r['variant']):i for i,r in enumerate(rows) if r['dataset']=='hard_retrieval'}
  rowix={v:[lookup[i,v] for i in pool] for v in ['deva','urdu','roman']}
  qi=torch.tensor([index[q['item_id']] for q in qs],device='cuda')
  candidates={kind:torch.tensor([[index[i] for i in [q['item_id']]+q[kind+'_ids']] for q in qs],device='cuda') for kind in ['hard','random']}
  pp=[(i,r) for i,r in enumerate(rows) if r['dataset']=='paraphrase' and r['source_language']==lang];pi=[i for i,r in pp];ni=torch.tensor([index[r['item_id']] for i,r in pp],device='cuda')
  native='deva' if lang=='hi' else 'urdu';other='urdu' if lang=='hi' else 'deva'
  for layer in range(L):
   data={v:torch.as_tensor(np.asarray(states[ix,layer],dtype='float32'),device='cuda') for v,ix in rowix.items()}
   if not all(torch.isfinite(x).all() for x in data.values()):raise ValueError('Incomplete/nonfinite cached embeddings')
   for va,vb in PAIRS:
    key=f'mean__{lang}__{va}-{vb}';ca=torch.as_tensor(params[key+'__center_a'][layer],device='cuda');cb=torch.as_tensor(params[key+'__center_b'][layer],device='cuda');keep=torch.as_tensor(params[key+'__keep'][layer],device='cuda')
    for kind in TRANSFORMS:
     a,b=data[va],data[vb]
     if 'centered' in kind:a=a-ca;b=b-cb
     if 'trimmed' in kind:a=a[:,keep];b=b[:,keep]
     a,b=norm(a),norm(b)
     for source,target,x,y in [(va,vb,a,b),(vb,va,b,a)]:
      similarity=x[qi]@y.T
      for negative,cand in candidates.items():
       sim=similarity.gather(1,cand);correct=(sim.argmax(-1)==0).cpu().tolist();gap=(sim[:,0]-sim[:,1:].max(-1).values).cpu().tolist()
       if layer==L//2:
        direct=(x[qi[:16],None,:]*y[cand[:16]]).sum(-1)
        kernel_max_error=max(kernel_max_error,float((direct-sim[:16]).abs().max()))
        kernel_mismatches+=int((direct.argmax(-1)!=sim[:16].argmax(-1)).sum());kernel_checks+=16
       for j,q in enumerate(qs):scores.append({'item_id':q['item_id'],'language':lang,'pair':va+'-'+vb,'source_script':source,'target_script':target,
        'layer':layer,'transform':kind,'negative':negative,'correct':int(correct[j]),'positive_minus_best_negative':gap[j]})
   anchor=norm(data[native][ni]);candidate=norm(torch.as_tensor(np.asarray(states[pi,layer],dtype='float32'),device='cuda'))
   for comparison,x in [('paraphrase',candidate),('human_roman',norm(data['roman'][ni])),('third_script',norm(data[other][ni]))]:
    cos=(anchor*x).sum(-1).cpu().tolist()
    for (_,r),value in zip(pp,cos):paraphrase.append({'item_id':r['item_id'],'language':lang,'layer':layer,'comparison':comparison,'cosine':value,
     'automated_acceptable':r['automated_acceptable'],'number_sequence_match':r['number_sequence_match'],'human_reviewed':False})
   if layer%8==0:print('resume matrix retrieval',model_id,lang,layer,'seconds',round(time.time()-start),flush=True)
 for name,data in [('hard_retrieval.jsonl',scores),('paraphrase_cosines.jsonl',paraphrase)]:
  with (root/name).open('w') as f:
   for r in data:f.write(json.dumps(r)+'\n')
 summary={'model':model_id,'seconds':time.time()-start,'layers':L,'encoded_rows':len(rows),'hard_queries':len(sets),'candidates_per_query':51,
          'paraphrases':400,'human_checked_paraphrases':0,'gpu':torch.cuda.get_device_name(),'resumed_from_saved_embeddings':resumed,'encoding_seconds':encoding_seconds,
          'kernel_equivalence_checks':kernel_checks,'kernel_max_score_difference':kernel_max_error,'kernel_argmax_disagreements':kernel_mismatches,
          'prior_attempt':'Full inference finished; bounded original job timed out during repeated candidate scoring.' if resumed else None,
          'scoring_method':'normalized candidate matrix; equivalence checked against direct candidate dot products'}
 (root/'robust_run.json').write_text(json.dumps(summary,indent=2));buf=io.BytesIO()
 with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
  for name in ['hard_retrieval.jsonl','paraphrase_cosines.jsonl','robust_run.json']:z.write(root/name,name)
 return summary,buf.getvalue()
