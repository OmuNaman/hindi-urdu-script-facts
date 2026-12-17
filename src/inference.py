import json,time,unicodedata
from pathlib import Path
import numpy as np
import torch
from transformers import AutoTokenizer,AutoModelForCausalLM

def load_model(model_id):
 path='/models/'+model_id
 tokenizer=AutoTokenizer.from_pretrained(path,local_files_only=True)
 tokenizer.padding_side='right'
 if tokenizer.pad_token_id is None:tokenizer.pad_token=tokenizer.eos_token
 model=AutoModelForCausalLM.from_pretrained(path,torch_dtype=torch.bfloat16,device_map='cuda',
       attn_implementation='eager' if 'gemma' in model_id else 'sdpa',local_files_only=True).eval()
 return model,tokenizer

class Collector:
 """Capture block outputs (pre-final norm), excluding padding/BOS from means."""
 def __init__(self,model):
  self.model=model;self.handles=[];self.records=[];self.state={};self.counts={};self.tokens={}
  for i,layer in enumerate(model.model.layers):
   self.handles.append(layer.register_forward_hook(self.residual_hook(i)))
   self.handles.append(layer.mlp.act_fn.register_forward_hook(self.gate_hook(i)))

 def residual_hook(self,i):
  def hook(module,inputs,out):
   x=out[0] if isinstance(out,tuple) else out
   mask=self.mask;idx=self.last
   self.state.setdefault('mean',{})[i]=((x.float()*mask[:,:,None]).sum(1)/mask.sum(1)[:,None]).cpu().numpy().astype('float16')
   self.state.setdefault('last',{})[i]=x[torch.arange(len(x),device=x.device),idx].float().cpu().numpy().astype('float16')
   self.state.setdefault('readout',{})[i]=x[torch.arange(len(x),device=x.device),self.readout].float().cpu().numpy().astype('float16')
  return hook

 def gate_hook(self,i):
  def hook(module,inputs,out):
   positive=out>0
   # Different blocks may share one stateless activation module in some libraries.
   # The smoke test checks that each layer fires exactly once per batch.
   self.gate_calls[i]=self.gate_calls.get(i,0)+1
   last=positive[torch.arange(len(out),device=out.device),self.last].cpu().numpy()
   self.state.setdefault('gate_last',{})[i]=np.packbits(last,axis=-1)
   for group in sorted(set(self.groups)):
    selection=torch.tensor([g==group and keep for g,keep in zip(self.groups,self.calibration)],device=out.device)
    if not selection.any():continue
    counts=(positive[selection]&self.mask[selection,:,None].bool()).sum((0,1)).cpu().numpy()
    if group not in self.counts:self.counts[group]={}
    self.counts[group][i]=self.counts[group].get(i,0)+counts
  return hook

 def close(self):
  for h in self.handles:h.remove()

 def run(self,tokenizer,rows,batch_size=8,max_tokens=256):
  arrays={k:[] for k in ('mean','last','readout','gate_last')};meta=[];scores=[]
  for start in range(0,len(rows),batch_size):
   batch=rows[start:start+batch_size];texts=[r['text'] for r in batch]
   enc=tokenizer(texts,padding=True,truncation=False,return_tensors='pt',return_offsets_mapping=True,
                 return_special_tokens_mask=True)
   if enc.input_ids.shape[1]>max_tokens:
    raise ValueError(f'Sequence length {enc.input_ids.shape[1]} exceeds explicit limit {max_tokens}; no silent truncation')
   offsets=enc.pop('offset_mapping');special=enc.pop('special_tokens_mask')
   mask=enc.attention_mask.bool()&~special.bool()
   for b,row in enumerate(batch):
    lo,hi=row.get('content_span',[0,len(row['text'])])
    for t,(a,z) in enumerate(offsets[b].tolist()):
     if z<=lo or a>=hi or not any(c.isalnum() for c in row['text'][a:z]):mask[b,t]=False
   if (mask.sum(1)==0).any():raise ValueError('Empty content span')
   self.mask=mask.to('cuda');self.last=(mask*torch.arange(mask.shape[1])).max(1).values.to('cuda')
   self.readout=(enc.attention_mask.sum(1)-1).to('cuda');self.groups=[r['group'] for r in batch]
   self.calibration=[r.get('split')=='calibration' for r in batch]
   for group in set(self.groups):
    selection=[g==group and keep for g,keep in zip(self.groups,self.calibration)]
    if any(selection):self.tokens[group]=self.tokens.get(group,0)+int(mask[selection].sum())
   self.state={};self.gate_calls={}
   with torch.inference_mode():
    out=self.model.model(**{k:v.to('cuda') for k,v in enc.items()},use_cache=False)
    final=out.last_hidden_state[torch.arange(len(batch),device='cuda'),self.readout]
    logits=self.model.lm_head(final).float()
    cap=getattr(self.model.config,'final_logit_softcapping',None)
    if cap:logits=torch.tanh(logits/cap)*cap
    lp=torch.log_softmax(logits,-1)
   if any(self.gate_calls.get(i)!=1 for i in range(len(self.model.model.layers))):
    raise RuntimeError(f'Unexpected activation hook counts: {self.gate_calls}')
   for key in arrays:arrays[key].append(np.stack([self.state[key][i] for i in range(len(self.model.model.layers))],1))
   for b,row in enumerate(batch):
    m={**row,'tokens':int(enc.attention_mask[b].sum()),'content_tokens':int(mask[b].sum()),'words':len(row.get('question',row['text']).split())}
    if 'answer_index' in row:
     ids=[]
     for letter in 'ABCD':
      prefix=tokenizer(row['text'],add_special_tokens=True).input_ids
      combined=tokenizer(row['text']+' '+letter,add_special_tokens=True).input_ids
      if combined[:len(prefix)]!=prefix or len(combined)!=len(prefix)+1:
       raise ValueError(f'Answer label is not a stable single-token continuation: {letter}')
      ids.append(combined[-1])
     values=logits[b,ids].cpu().numpy();m.update(prediction=int(values.argmax()),correct=bool(values.argmax()==row['answer_index']),
          candidate_logits=values.tolist(),candidate_logprobs=lp[b,ids].cpu().tolist(),answer_token_ids=ids)
    meta.append(m)
   if start%256==0:print('processed',start,'/',len(rows),flush=True)
  result={k:np.concatenate(v) for k,v in arrays.items()}
  return result,meta

def smoke(model_id):
 start=time.time();m,t=load_model(model_id);c=Collector(m)
 rows=[{'item_id':'smoke','group':'hi','text':'भारत की राजधानी नई दिल्ली है।'},
       {'item_id':'smoke','group':'roman','text':'Bharat ki rajdhani Nai Dilli hai.'}]
 arrays,meta=c.run(t,rows,batch_size=2);c.close()
 # Padding invariance and hook location sanity are tested with unequal-length sequences.
 c=Collector(m);single,_=c.run(t,rows[:1],batch_size=1);c.close()
 a=arrays['last'][0].astype(float);b=single['last'][0].astype(float)
 err=float(np.abs(a-b).max())
 rel=float(np.linalg.norm(a-b)/np.linalg.norm(a))
 cosine=float(np.min((a*b).sum(-1)/(np.linalg.norm(a,axis=-1)*np.linalg.norm(b,axis=-1))))
 return {'model':model_id,'seconds':time.time()-start,'shape':list(arrays['last'].shape),
         'finite':bool(np.isfinite(arrays['last']).all()),'padding_max_abs_error':err,
         'padding_relative_l2_error':rel,'padding_min_layer_cosine':cosine,
         'tokens':[x['tokens'] for x in meta],'gpu':torch.cuda.get_device_name()}
