"""Wider-corpus BM25 retrieval and explicitly unreviewed paraphrase comparison."""
from pathlib import Path
import io,json,time,zipfile
import numpy as np
import torch
from .inference import load_model
from .revision_audit import PAIRS,TRANSFORMS

def encode(model,tok,rows,path,batch_size=32):
 L=len(model.model.layers);D=model.config.hidden_size
 states=np.lib.format.open_memmap(path,mode='w+',dtype='float16',shape=(len(rows),L,D));state={};handles=[]
 def hook(layer):
  def save(m,inp,out):
   x=out[0] if isinstance(out,tuple) else out
   state[layer]=((x.float()*mask[:,:,None]).sum(1)/mask.sum(1)[:,None]).cpu().numpy().astype('float16')
  return save
 for i,block in enumerate(model.model.layers):handles.append(block.register_forward_hook(hook(i)))
 try:
  for start in range(0,len(rows),batch_size):
   batch=rows[start:start+batch_size];enc=tok([r['text'] for r in batch],padding=True,return_tensors='pt',return_offsets_mapping=True,return_special_tokens_mask=True)
   if enc.input_ids.shape[1]>768:raise ValueError('Sentence exceeds 768 tokens; no silent truncation')
   offsets=enc.pop('offset_mapping');special=enc.pop('special_tokens_mask');mask=enc.attention_mask.bool()&~special.bool()
   for j,r in enumerate(batch):
    for t,(a,b) in enumerate(offsets[j].tolist()):
     if not any(c.isalnum() for c in r['text'][a:b]):mask[j,t]=False
   if (mask.sum(1)==0).any():raise ValueError('Empty sentence content')
   mask=mask.cuda();state.clear()
   with torch.inference_mode():model.model(**{k:v.cuda() for k,v in enc.items()},use_cache=False)
   states[start:start+len(batch)]=np.stack([state[i] for i in range(L)],1)
   if start%2048==0:print('robust encoded',start,'/',len(rows),flush=True)
 finally:
  for h in handles:h.remove()
 states.flush();return states

def normalize(a):return torch.nn.functional.normalize(torch.as_tensor(np.ascontiguousarray(a),device='cuda'),dim=-1)

def run(model_id,rows,sets):
 start=time.time();root=Path('/results/robust-v2')/model_id.replace('/','--');root.mkdir(parents=True,exist_ok=True)
 model,tok=load_model(model_id);states=encode(model,tok,rows,root/'mean.npy')
 (root/'metadata.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows))
 states.flush();del states,model,tok;torch.cuda.empty_cache()
 from .robust_finalize import run as score_saved
 return score_saved(model_id,sets,encoding_seconds=time.time()-start,resumed=False)
