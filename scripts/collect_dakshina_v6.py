"""Declared conditional counting changes; reference code/results stay untouched.

Runs only under the committed revision-six continuation amendment. Each saved probability tensor
contains the observed point and 50 fully refitted sentence-bootstrap counts.
"""
from pathlib import Path
import argparse,hashlib,json,time
import numpy as np
import torch
from transformers import AutoModelForCausalLM,AutoTokenizer,set_seed

def main():
    p=argparse.ArgumentParser();p.add_argument('--plan',required=True);a=p.parse_args()
    plan=json.loads(Path(a.plan).read_text())
    assert plan['amendment_commit'] and plan['provenance_audit_passed']
    assert plan['dtype']=='float32' and plan['cutoffs']==[0.] and not plan['remove_bos']
    out=Path(plan['out']);out.mkdir(parents=True,exist_ok=False);start=time.time()
    set_seed(42,deterministic=True);torch.set_num_threads(4);torch.backends.cuda.matmul.allow_tf32=False
    dtype=torch.bfloat16 if plan['dtype']=='bfloat16' else torch.float32
    model=AutoModelForCausalLM.from_pretrained(plan['model_path'],torch_dtype=dtype,device_map='auto').eval()
    tokenizer=AutoTokenizer.from_pretrained(plan['model_path']);L=model.config.num_hidden_layers;D=model.config.intermediate_size
    cutoffs=plan.get('cutoffs',[0.]);state={};handles=[]
    for layer,block in enumerate(model.model.layers):
        def hook(_m,_i,value,layer=layer):
            state[layer]=np.stack([(value>cutoff).sum((0,1)).cpu().numpy().astype('uint16') for cutoff in cutoffs])
        handles.append(block.mlp.act_fn.register_forward_hook(hook))
    metadata={'plan':plan,'dtype':str(next(model.parameters()).dtype),'attention_implementation':model.config._attn_implementation,
              'batch_size':1,'gpu':torch.cuda.get_device_name(),'languages':[]}
    try:
        for item in plan['languages']:
            alias=item['alias'];rows=[json.loads(s) for s in Path(item['path']).read_text().splitlines()]
            n=len(rows);tokens=np.zeros(n,dtype='int32');arrays=[]
            for cutoff in cutoffs:
                dest=out/('cutoff_'+str(cutoff));dest.mkdir(exist_ok=True)
                arrays.append(np.lib.format.open_memmap(dest/(alias+'_counts.npy'),mode='w+',dtype='uint16',shape=(n,L,D)))
            with torch.inference_mode():
                for i,row in enumerate(rows):
                    text=row['text_original' if plan['text_side']=='native' else 'text_romanized']
                    default=tokenizer(text,return_tensors='pt')
                    if plan.get('remove_bos',False):
                        assert default.input_ids[0,0].item()==tokenizer.bos_token_id, (alias,i,'default BOS absent')
                        inputs={k:v[:,1:] for k,v in default.items()}
                    else:inputs=dict(default)
                    tokens[i]=inputs['input_ids'].shape[1];assert 0<tokens[i]<65536
                    state.clear();model(**{k:v.to(model.device) for k,v in inputs.items()});assert len(state)==L
                    count=np.stack([state[j] for j in range(L)],axis=1)
                    for c,array in enumerate(arrays):array[i]=count[c]
            audit={'language':alias,'n':n,'tokens':int(tokens.sum()),'input_sha256':hashlib.sha256(Path(item['path']).read_bytes()).hexdigest(),
                   'bootstrap_seed':item.get('bootstrap_seed',20260929),'count_files':[]}
            for cutoff,array in zip(cutoffs,arrays):
                array.flush();dest=out/('cutoff_'+str(cutoff));np.save(dest/(alias+'_tokens.npy'),tokens)
                if cutoff==0. and item.get('reference'):
                    ref=torch.load(item['reference'],weights_only=False)
                    total=np.asarray(array,dtype='int64').sum(0);delta=total-ref['over_zero_token'].to_dense().numpy().astype('int64')
                    audit['different_counts']=int(np.count_nonzero(delta));audit['reference_tokens']=int(ref['num_tokens'])
                    assert not delta.any() and int(tokens.sum())==int(ref['num_tokens']),audit
                rng=np.random.default_rng(audit['bootstrap_seed'])
                weights=np.concatenate([np.ones((1,n),dtype='float32'),rng.multinomial(n,np.ones(n)/n,size=50).astype('float32')])
                den=weights@tokens.astype('float32');assert den.max()<2**24
                wt=torch.tensor(weights,device='cuda');probs=np.empty((51,L,D),dtype='float32')
                for layer in range(L):
                    values=torch.tensor(np.array(array[:,layer],dtype='float32'),device='cuda')
                    numerator=(wt@values).cpu().numpy();assert np.equal(numerator,np.rint(numerator)).all()
                    probs[:,layer]=numerator/den[:,None]
                np.save(dest/(alias+'_probabilities.npy'),probs)
                audit['count_files'].append({'cutoff':cutoff,'path':str(dest/(alias+'_counts.npy')),'sha256':hashlib.sha256((dest/(alias+'_counts.npy')).read_bytes()).hexdigest()})
            metadata['languages'].append(audit);(out/'audit.json').write_text(json.dumps(metadata,indent=2));print(json.dumps(audit),flush=True)
            del arrays
    finally:
        for h in handles:h.remove()
        metadata['seconds']=time.time()-start;(out/'audit.json').write_text(json.dumps(metadata,indent=2))

if __name__=='__main__':main()
