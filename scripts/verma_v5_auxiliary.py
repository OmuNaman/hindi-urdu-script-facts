"""Auxiliary sentence counts. Never substitutes for the released reference run.

Every count tensor must match the independently saved upstream aggregate exactly
before these sentence counts can support a reference bootstrap interval.
"""
from pathlib import Path
import argparse,hashlib,json,time
import numpy as np
import torch
from transformers import AutoModelForCausalLM,AutoTokenizer,set_seed

def main():
    p=argparse.ArgumentParser();p.add_argument('--model-path',required=True);p.add_argument('--data',required=True)
    p.add_argument('--out',required=True);p.add_argument('--reference',required=True);p.add_argument('--mode',required=True)
    p.add_argument('--panel',required=True);p.add_argument('--seed',type=int,default=20260929)
    a=p.parse_args();start=time.time();out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    set_seed(42,deterministic=True);torch.set_num_threads(4);torch.backends.cuda.matmul.allow_tf32=False
    model=AutoModelForCausalLM.from_pretrained(a.model_path,device_map='auto').eval()
    tokenizer=AutoTokenizer.from_pretrained(a.model_path);L=model.config.num_hidden_layers;D=model.config.intermediate_size
    state={};handles=[]
    for layer,block in enumerate(model.model.layers):
        def hook(_m,_i,v,layer=layer):
            state[layer]=(v>0).sum((0,1)).cpu().numpy().astype('uint16')
        handles.append(block.mlp.act_fn.register_forward_hook(hook))
    meta={'dtype':str(next(model.parameters()).dtype),'attention_implementation':model.config._attn_implementation,
          'gpu':torch.cuda.get_device_name(),'batch_size':1,'bos_handling':'tokenizer default','languages':[]}
    panel=json.loads(a.panel)
    try:
        for item in panel:
            lang=item['alias'];rows=[json.loads(s) for s in (Path(a.data)/(item['code']+'.dev.romanized.jsonl')).read_text().splitlines()]
            n=len(rows);path=out/(lang+'_counts.npy');counts=np.lib.format.open_memmap(path,mode='w+',dtype='uint16',shape=(n,L,D));tokens=np.zeros(n,dtype='int32')
            with torch.inference_mode():
                for i,row in enumerate(rows):
                    text=row['text_original'] if a.mode=='native' else row['text_romanized']
                    inputs=tokenizer(text,return_tensors='pt').to(model.device);tokens[i]=inputs.input_ids.shape[1]
                    assert tokens[i]<65536
                    state.clear();model(**inputs);assert len(state)==L
                    counts[i]=np.stack([state[j] for j in range(L)])
            counts.flush();total=np.asarray(counts,dtype='int64').sum(0)
            suffix='' if a.mode=='native' else '_romanized'
            ref=torch.load(Path(a.reference)/'counts/icu_dakshina'/(lang+suffix+'.pt'),weights_only=False)
            delta=total-ref['over_zero_token'].to_dense().numpy().astype('int64')
            audit={'language':lang,'n':n,'tokens':int(tokens.sum()),'reference_tokens':int(ref['num_tokens']),
                   'different_counts':int(np.count_nonzero(delta)),'max_count_difference':int(np.abs(delta).max())}
            meta['languages'].append(audit)
            (out/'parity.json').write_text(json.dumps(meta,indent=2))
            assert not delta.any() and int(tokens.sum())==int(ref['num_tokens']),audit
            np.save(out/(lang+'_tokens.npy'),tokens)
            # Float32 integer matrix products are exact below 2**24. The original
            # code divides float32 counts by token totals, so retain that dtype.
            rng=np.random.default_rng(a.seed)
            weights=np.concatenate([np.ones((1,n),dtype='float32'),rng.multinomial(n,np.ones(n)/n,size=50).astype('float32')])
            den=weights@tokens.astype('float32');assert den.max()<2**24
            wt=torch.tensor(weights,device='cuda');probs=np.empty((51,L,D),dtype='float32')
            for layer in range(L):
                values=torch.tensor(np.array(counts[:,layer],dtype='float32'),device='cuda')
                numerator=(wt@values).cpu().numpy();assert np.equal(numerator,np.rint(numerator)).all()
                probs[:,layer]=numerator/den[:,None]
            np.save(out/(lang+'_probabilities.npy'),probs)
            audit['counts_sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
            audit['probabilities_sha256']=hashlib.sha256((out/(lang+'_probabilities.npy')).read_bytes()).hexdigest()
            del counts,total,delta,probs
            print(json.dumps(audit),flush=True)
    finally:
        for h in handles:h.remove()
        meta['seconds']=time.time()-start
        (out/'parity.json').write_text(json.dumps(meta,indent=2))
if __name__=='__main__':main()
