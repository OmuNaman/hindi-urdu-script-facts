"""Item-resampled LAPE factorials; target and background changes separated."""
from pathlib import Path
import hashlib,io,json,time,zipfile
import numpy as np
import torch
LANGS=['Bengali','Chinese','English','Hindi','Japanese','Korean','Russian','Spanish','Urdu']
CODES=['ben_Beng','zho_Hans','eng_Latn','hin_Deva','jpn_Jpan','kor_Hang','rus_Cyrl','spa_Latn','urd_Arab']
TARGETS=['Hindi','Urdu','English','Spanish','Japanese','Korean']
FRACTIONS=[.005,.01,.02,.05]


def selected_fractions(p):
    """Same arithmetic and deterministic ties as the validated NumPy selector."""
    p=np.asarray(p,dtype=np.float64)
    s=p.sum(-1,keepdims=True);q=np.divide(p,s,out=np.zeros_like(p),where=s>0)
    entropy=-np.sum(q*np.log(np.maximum(q,1e-30)),-1)
    flat=p.ravel();k=max(1,round(len(flat)*.95));bar=np.partition(flat,k-1)[k-1]
    entropy[~(p>bar).any(-1)]=np.inf
    order=np.argsort(entropy.ravel(),kind='stable')
    output={}
    for fraction in FRACTIONS:
        chosen=order[:max(1,round(entropy.size*fraction))]
        chosen=chosen[np.isfinite(entropy.ravel()[chosen])]
        mask=np.zeros(entropy.size,bool);mask[chosen]=True
        output[fraction]=mask.reshape(entropy.shape)[...,None] & (p>bar)
    return output


def comparison(a,b):
    inter=int((a&b).sum());union=int((a|b).sum())
    return dict(jaccard=inter/union if union else None,intersection=inter,union=union,
                n_a=int(a.sum()),n_b=int(b.sum()))


def factorial(pnative,proman,replicate=0,strict=True):
    full_native=selected_fractions(pnative);full_roman=selected_fractions(proman);rows=[]
    for lang in TARGETS:
        j=LANGS.index(lang)
        bg=proman.copy();bg[...,j]=pnative[...,j]
        tgt=pnative.copy();tgt[...,j]=proman[...,j]
        backgrounds=selected_fractions(bg);targets=selected_fractions(tgt)
        for fraction in FRACTIONS:
            a=full_native[fraction][...,j];b=backgrounds[fraction][...,j]
            c=targets[fraction][...,j];d=full_roman[fraction][...,j]
            for name,x,y in [('target_only',a,c),('background_only',a,b),('both',a,d),
                             ('target_given_roman_background',b,d),('background_given_roman_target',c,d)]:
                rows.append(dict(language=lang,fraction=fraction,comparison=name,
                                 replicate=replicate,identity='icu_observed',**comparison(x,y)))
            if strict and lang in ['English','Spanish']:
                for name,x,y in [('target_only',a,a),('background_only',a,b),('both',a,b)]:
                    rows.append(dict(language=lang,fraction=fraction,comparison=name,
                                     replicate=replicate,identity='strict_copied_target_counts',**comparison(x,y)))
    return rows


def count_model(model_id):
    from transformers import AutoTokenizer,AutoModelForCausalLM
    start=time.time();root=Path('/results/identity-counts-v4')/model_id.replace('/','--');root.mkdir(parents=True,exist_ok=True)
    if (root/'run.json').exists():raise RuntimeError('Completed counts exist; refusing overwrite')
    tok=AutoTokenizer.from_pretrained('/models/'+model_id,local_files_only=True);tok.padding_side='right'
    if tok.pad_token_id is None:tok.pad_token=tok.eos_token
    dtype=torch.float32 if model_id=='google/gemma-2-2b' else torch.bfloat16
    model=AutoModelForCausalLM.from_pretrained('/models/'+model_id,torch_dtype=dtype,device_map='cuda',
          attn_implementation='eager' if 'gemma' in model_id else 'sdpa',local_files_only=True).eval()
    L=len(model.model.layers);D=model.config.intermediate_size;handles=[];state={};current_mask=None
    for i,block in enumerate(model.model.layers):
        def hook(module,inputs,out,i=i):
            state[i]=((out>0)&current_mask[:,:,None]).sum(1).cpu().numpy().astype('uint16')
        handles.append(block.mlp.act_fn.register_forward_hook(hook))
    audit=[];manifest=[];checksums={};token_identity=[]
    try:
        for lang,code in zip(LANGS,CODES):
            path=Path('/results/verma-v3/data')/(code+'.dev.romanized.jsonl')
            rows=[json.loads(x) for x in path.read_text().splitlines()]
            # All items are short enough for uint16; explicit token-count guard below.
            enc_ids={mode:tok([r[field] for r in rows]).input_ids for mode,field in [('native','text_original'),('roman','text_romanized')]}
            token_identity.append({'language':lang,'n':len(rows),
                'identical_text':sum(r['text_original']==r['text_romanized'] for r in rows),
                'identical_tokens':sum(a==b for a,b in zip(enc_ids['native'],enc_ids['roman']))})
            for mode,field in [('native','text_original'),('roman','text_romanized')]:
                dest=root/(lang+'_'+mode+'.npy')
                counts=np.lib.format.open_memmap(dest,mode='w+',dtype='uint16',shape=(len(rows),L,D))
                totals=np.array([len(ids) for ids in enc_ids[mode]],dtype='int32')
                if totals.max()>2048:raise ValueError('Unexpected long FLORES sentence; no truncation')
                for b in range(0,len(rows),8):
                    texts=[r[field] for r in rows[b:b+8]]
                    enc=tok(texts,padding=True,return_tensors='pt');current_mask=enc.attention_mask.cuda().bool();state.clear()
                    with torch.inference_mode():model.model(**{k:v.cuda() for k,v in enc.items()},use_cache=False)
                    assert len(state)==L
                    result=np.stack([state[i] for i in range(L)],1);counts[b:b+len(texts)]=result
                    if b==0:
                        for j,text in enumerate(texts[:2]):
                            one=tok(text,return_tensors='pt');current_mask=one.attention_mask.cuda().bool();state.clear()
                            with torch.inference_mode():model.model(**{k:v.cuda() for k,v in one.items()},use_cache=False)
                            single=np.stack([state[i][0] for i in range(L)])
                            delta=result[j].astype('int32')-single.astype('int32')
                            audit.append({'language':lang,'mode':mode,'item_id':rows[j]['id'],
                                'changed_counts':int(np.count_nonzero(delta)),'max_count_difference':int(np.abs(delta).max()),
                                'total_absolute_count_difference':int(np.abs(delta).sum())})
                counts.flush();del counts
                np.save(root/(lang+'_'+mode+'_tokens.npy'),totals)
                checksums[dest.name]=hashlib.sha256(dest.read_bytes()).hexdigest()
                manifest.append({'language':lang,'mode':mode,'n':len(rows),'layers':L,'units':D,
                                 'token_total':int(totals.sum()),'item_ids':[r['id'] for r in rows]})
                print('identity counts',model_id,lang,mode,'seconds',round(time.time()-start),flush=True)
    finally:
        for h in handles:h.remove()
    summary={'model':model_id,'dtype':str(dtype),'layers':L,'units':D,'batch_size':8,
             'seconds':time.time()-start,'gpu':torch.cuda.get_device_name(),
             'definition':'positive act_fn output; BOS included; padding excluded',
             'per_sentence_counts_saved':True,'lossless_count_dtype':'uint16'}
    for name,value in [('run.json',summary),('manifest.json',manifest),('batch_audit.json',audit),
                       ('text_identity.json',token_identity),('checksums.json',checksums)]:
        (root/name).write_text(json.dumps(value,indent=2))
    return summary


def aggregate_bootstraps(model_id):
    """Reuse item counts; 50 exact multinomial reweightings, no repeated inference."""
    start=time.time();root=Path('/results/identity-counts-v4')/model_id.replace('/','--')
    meta=json.loads((root/'run.json').read_text());L=meta['layers'];D=meta['units'];B=50
    ps={mode:np.empty((B+1,L,D,len(LANGS)),dtype='float64') for mode in ['native','roman']}
    torch.backends.cuda.matmul.allow_tf32=False
    for j,lang in enumerate(LANGS):
        n=len(np.load(root/(lang+'_native_tokens.npy')))
        # Reuse the same paired source-sentence bootstrap draws across languages.
        rng=np.random.default_rng(20261004)
        weights=np.concatenate([np.ones((1,n),dtype='float32'),rng.multinomial(n,np.ones(n)/n,size=B).astype('float32')])
        wt=torch.tensor(weights,device='cuda')
        for mode in ['native','roman']:
            arr=np.load(root/(lang+'_'+mode+'.npy'),mmap_mode='r')
            totals=np.load(root/(lang+'_'+mode+'_tokens.npy'));den=weights.astype('float64')@totals
            assert den.max()<2**24 # exact integer sums within FP32 range
            for layer in range(L):
                data=torch.tensor(np.asarray(arr[:,layer],dtype='float32'),device='cuda')
                summed=(wt@data).double().cpu().numpy()
                if not np.equal(summed,np.round(summed)).all():raise ValueError('Nonintegral count sum')
                ps[mode][:,layer,:,j]=summed/den[:,None]
        print('bootstrap counts',model_id,lang,flush=True)
    out=Path('/results/identity-v4')/model_id.replace('/','--');out.mkdir(parents=True,exist_ok=True)
    np.save(out/'probabilities.npy',np.stack([ps['native'],ps['roman']]))
    # CPU selectors are kept separate from GPU counting, avoiding idle GPU charges.
    return {'model':model_id,'seconds':time.time()-start,'probability_shape':list(ps['native'].shape),'destination':str(out)}


def analyze_bootstraps(model_id):
    start=time.time();root=Path('/results/identity-v4')/model_id.replace('/','--')
    probs=np.load(root/'probabilities.npy',mmap_mode='r');rows=[]
    for b in range(probs.shape[1]):
        rows.extend(factorial(probs[0,b],probs[1,b],b))
        if b%5==0:print('identity factorial',model_id,b,'/',probs.shape[1]-1,flush=True)
    (root/'factorials.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows))
    summary={'model':model_id,'seconds':time.time()-start,'bootstrap_resamples':probs.shape[1]-1,'rows':len(rows)}
    (root/'run.json').write_text(json.dumps(summary,indent=2));buf=io.BytesIO()
    countroot=Path('/results/identity-counts-v4')/model_id.replace('/','--')
    with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
        for name in ['factorials.jsonl','run.json']:z.write(root/name,name)
        for name in ['manifest.json','batch_audit.json','text_identity.json','checksums.json']:z.write(countroot/name,name)
        z.write(countroot/'run.json','count_run.json')
    return summary,buf.getvalue()
