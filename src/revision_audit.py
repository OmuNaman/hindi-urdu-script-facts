"""Calibration-selected retrieval, calibration-only artifact controls, vocabulary lens."""
from pathlib import Path
import io,json,time,zipfile,unicodedata
from functools import lru_cache
import numpy as np
import torch
from .inference import load_model
PAIRS=[('deva','urdu'),('deva','roman'),('urdu','roman')]
TRANSFORMS=['raw','centered','trimmed','centered_trimmed']

def fit(a,b):
 pooled=np.concatenate([a,b]);mu=float(pooled.mean());sd=float(pooled.std())
 keep=~(np.abs(pooled-mu)>6*sd).any(0)
 if not keep.any():raise ValueError('All dimensions removed by predeclared outlier rule')
 return a.mean(0),b.mean(0),keep

def transform(a,b,params,kind):
 ca,cb,keep=params
 if 'centered' in kind:a=a-ca;b=b-cb
 if 'trimmed' in kind:a=a[:,keep];b=b[:,keep]
 return a,b

def retrieval(a,b):
 a=torch.as_tensor(np.ascontiguousarray(a),device='cuda');b=torch.as_tensor(np.ascontiguousarray(b),device='cuda')
 a=torch.nn.functional.normalize(a,dim=-1);b=torch.nn.functional.normalize(b,dim=-1);sim=a@b.T
 ids=torch.arange(len(a),device='cuda')
 return torch.stack([(sim.argmax(1)==ids).float(),(sim.argmax(0)==ids).float(),sim.diag()],-1).cpu().numpy()

def script_class(text):
 if '\ufffd' in text:return 'invalid'
 letters=[c for c in text if unicodedata.category(c).startswith('L')]
 if not letters:return 'nonletter'
 kinds=set()
 for c in letters:
  name=unicodedata.name(c,'')
  kinds.add('latin' if 'LATIN' in name else 'deva' if 'DEVANAGARI' in name else 'urdu' if 'ARABIC' in name else 'other')
 return next(iter(kinds)) if len(kinds)==1 else 'mixed'

def run(model_id):
 start=time.time();old=Path('/results/full-v1')/model_id.replace('/','--')
 root=Path('/results/audit-v2')/model_id.replace('/','--');root.mkdir(parents=True,exist_ok=True)
 meta=[json.loads(x) for x in (old/'all_metadata.jsonl').read_text().splitlines()]
 # Natural dataset name is identified by presence of the full three-script groups.
 groups={}
 for i,r in enumerate(meta):
  if r['item_id'].startswith('dakshina-') and r['variant'] in ['deva','urdu','roman']:
   groups.setdefault((r['source_language'],r['variant'],r['split']),{})[r['item_id']]=i
 arrays={};curves=[];selection=[];params_saved={};idmanifest={}
 for pooling in ['mean','last']:
  states=np.load(old/(pooling+'.npy'),mmap_mode='r');L=states.shape[1]
  for lang in ['hi','ur']:
   for va,vb in PAIRS:
    indices={};itemids={}
    for split in ['calibration','evaluation']:
     ga,gb=groups[lang,va,split],groups[lang,vb,split];ids=sorted(set(ga)&set(gb));itemids[split]=ids
     assert len(ids)==(200 if split=='calibration' else 800)
     indices[split]=([ga[i] for i in ids],[gb[i] for i in ids])
    key=f'{pooling}__{lang}__{va}-{vb}';idmanifest[key]=itemids
    buf={(kind,split):[] for kind in TRANSFORMS for split in indices};parameters=[]
    for layer in range(L):
     ac,bc=[np.asarray(states[ix,layer],dtype='float32') for ix in indices['calibration']];par=fit(ac,bc);parameters.append(par)
     for split,(ia,ib) in indices.items():
      a,b=(ac,bc) if split=='calibration' else [np.asarray(states[ix,layer],dtype='float32') for ix in [ia,ib]]
      for kind in TRANSFORMS:
       score=retrieval(*transform(a,b,par,kind));buf[kind,split].append(score)
       curves.append({'pooling':pooling,'language':lang,'pair':va+'-'+vb,'transform':kind,'split':split,'layer':layer,
                      'retrieval':float(score[:,:2].mean()),'cosine':float(score[:,2].mean()),'retained_dimensions':int(par[2].sum())})
    params_saved[key+'__center_a']=np.stack([p[0] for p in parameters]);params_saved[key+'__center_b']=np.stack([p[1] for p in parameters]);params_saved[key+'__keep']=np.stack([p[2] for p in parameters])
    for kind in TRANSFORMS:
     cal=np.stack(buf[kind,'calibration']);ev=np.stack(buf[kind,'evaluation']);chosen=int(cal[:,:,:2].mean((1,2)).argmax())
     arrays[key+'__'+kind+'__calibration']=cal;arrays[key+'__'+kind+'__evaluation']=ev
     selection.append({'pooling':pooling,'language':lang,'pair':va+'-'+vb,'transform':kind,'selected_layer':chosen,
        'calibration_retrieval':float(cal[chosen,:,:2].mean()),'evaluation_retrieval':float(ev[chosen,:,:2].mean()),
        'middle_third_retrieval':float(ev[L//3:2*L//3,:,:2].mean()),'layers':L,'n_evaluation':800})
    print('retrieval audit',model_id,key,'seconds',round(time.time()-start),flush=True)
 np.savez_compressed(root/'retrieval_items.npz',**arrays);np.savez_compressed(root/'calibration_transforms.npz',**params_saved)
 (root/'retrieval_ids.json').write_text(json.dumps(idmanifest));(root/'retrieval_curves.json').write_text(json.dumps(curves));(root/'retrieval_selected.json').write_text(json.dumps(selection))
 del arrays,params_saved,states
 model,tok=load_model(model_id)
 @lru_cache(None)
 def decoded(token):
  s=tok.decode([token],skip_special_tokens=False);return s,'special' if token in tok.all_special_ids else script_class(s)
 lens=[];rates=[];final_sanity=[]
 for lang,native in [('hi','deva'),('ur','urdu')]:
  gi=groups[lang,native,'evaluation'];ids=sorted(gi);ix=[gi[i] for i in ids]
  for pooling in ['last','readout']:
   states=np.load(old/(pooling+'.npy'),mmap_mode='r')
   for layer in range(L):
    kinds=[]
    for b in range(0,len(ix),64):
     indices=ix[b:b+64];x=torch.as_tensor(np.asarray(states[indices,layer]),device='cuda',dtype=torch.bfloat16)
     with torch.inference_mode():
      logits=model.lm_head(model.model.norm(x)).float()
      cap=getattr(model.config,'final_logit_softcapping',None)
      if cap:logits=cap*torch.tanh(logits/cap)
      top=logits.argmax(-1).cpu().tolist()
     for j,t in enumerate(top):
      token,kind=decoded(t);kinds.append(kind);lens.append({'item_id':ids[b+j],'language':lang,'native_script':native,'pooling':pooling,
        'layer':layer,'token_id':t,'token':token,'class':kind})
    rates.append({'language':lang,'native_script':native,'pooling':pooling,'layer':layer,'n':len(kinds),
                  **{k:kinds.count(k)/len(kinds) for k in ['latin','deva','urdu','other','mixed','nonletter','invalid','special']}})
   print('vocabulary lens',model_id,lang,pooling,'seconds',round(time.time()-start),flush=True)
 with (root/'vocabulary_lens.jsonl').open('w') as f:
  for r in lens:f.write(json.dumps(r,ensure_ascii=False)+'\n')
 (root/'vocabulary_lens_rates.json').write_text(json.dumps(rates))
 summary={'model':model_id,'seconds':time.time()-start,'layers':L,'n_native_lens_items':1600,
  'lens_positions':['last alphanumeric content token','actual final token'],'latin_is_not_english':True,
  'outlier_rule':'any calibration activation beyond 6 pooled scalar SD; calibration mean/SD only','gpu':torch.cuda.get_device_name()}
 (root/'audit_run.json').write_text(json.dumps(summary,indent=2));buf=io.BytesIO()
 with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
  for p in root.iterdir():z.write(p,p.name)
 return summary,buf.getvalue()
