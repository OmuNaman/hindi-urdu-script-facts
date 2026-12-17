"""Only the prospectively committed punctuation and numerical-state diagnostics."""
import csv, gzip, hashlib, io, json, time, zipfile
from pathlib import Path
import numpy as np
import torch
from src.inference import load_model
from src.subject_patch_v4 import encode, forward
from src.causal_design_v4 import window_layers
from ending_check.runner import cached_revision

def read(p): return [json.loads(x) for x in Path(p).read_text(encoding='utf8').splitlines()]
def writecsv(path,rows):
    with path.open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def score(model,tok,rows):
    enc=tok([r['text'] for r in rows],padding=True,return_tensors='pt',return_offsets_mapping=True,return_special_tokens_mask=True)
    enc.pop('offset_mapping');enc.pop('special_tokens_mask');assert enc.input_ids.shape[1]<=768
    end=(enc.attention_mask.sum(1)-1).cuda();bi=torch.arange(len(rows),device='cuda')
    labels=[]
    for r in rows:
        p=tok(r['text']).input_ids;ids=[]
        for a in 'ABCD':
            f=tok(r['text']+' '+a).input_ids;assert f[:-1]==p;ids.append(f[-1])
        labels.append(ids)
    with torch.inference_mode():
        hidden=model.model(**{k:v.cuda() for k,v in enc.items()},use_cache=False).last_hidden_state
        logits=model.lm_head(hidden[bi,end]).float();cap=getattr(model.config,'final_logit_softcapping',None)
        if cap:logits=cap*torch.tanh(logits/cap)
        vals=logits.gather(1,torch.tensor(labels,device='cuda')).cpu().numpy()
    return vals,labels

def punctuation(model,tok,spec,batches,out):
    slug=spec['id'].replace('/','--')
    old=read(Path('/results/surface-v3')/slug/'metadata.jsonl')
    saved={(r['source_language'],r['item_id']):r for r in old if r['variant']=='roman_lexicon_v3'}
    assert len(saved)==922
    records=[];parity=[]
    for batch in batches:
        scores={}
        for condition in ['original','corrected']:
            vals,labels=score(model,tok,batch[condition]);scores[condition]=vals
            for j,r in enumerate(batch[condition]):
                if r['variant']!='roman_lexicon_v3':continue
                if condition=='original':
                    prior=saved[r['source_language'],r['item_id']]
                    assert prior['text']==r['text']
                    err=float(np.max(np.abs(vals[j]-np.array(prior['candidate_logits']))))
                    parity.append({'source_language':r['source_language'],'item_id':r['item_id'],'max_logit_error':err,'same_prediction':int(vals[j].argmax())==prior['prediction']})
                    if err>1e-6 or not parity[-1]['same_prediction']:
                        writecsv(out/'punctuation_parity.csv',parity);raise RuntimeError('Original punctuation score parity failed')
                records.append({'condition':condition,'source_language':r['source_language'],'item_id':r['item_id'],'relation':r['relation'],
                    'batch_index':batch['batch_index'],'answer_index':r['answer_index'],'logits':vals[j].tolist(),'answer_token_ids':labels[j],
                    'prediction':int(vals[j].argmax()),'correct':bool(vals[j].argmax()==r['answer_index'])})
    (out/'punctuation_logits.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in records))
    writecsv(out/'punctuation_parity.csv',parity)
    print(spec['id'],'punctuation complete',flush=True)
    return {'n_per_source':461,'punctuation_rows':len(records),'punctuation_max_parity_error':max(r['max_logit_error'] for r in parity)}

def labels(tok,rows):
    result=[]
    for r in rows:
        p=tok(r['text']).input_ids;v=[]
        for a in 'ABCD':
            f=tok(r['text']+' '+a).input_ids;assert f[:-1]==p;v.append(f[-1])
        result.append(v)
    return result

def padded(enc,width,pad):
    extra=width-enc['input_ids'].shape[1];assert extra>=0
    if not extra:return {k:v.clone() for k,v in enc.items()}
    return {k:torch.nn.functional.pad(v,(0,extra),value=pad if k=='input_ids' else 0) for k,v in enc.items()}

def capture(model,enc,pos,lab,window):
    _,s=forward(model,enc,pos,lab,capture=True)
    return torch.stack([torch.stack([x[l][-1] for l in window]) for x in s])

def differences(a,b,ids,window,condition,batch_index):
    af=a.double();bf=b.double();diff=bf-af;norm=af.norm(dim=-1);dn=diff.norm(dim=-1)
    maximum=diff.abs().amax(dim=-1)
    # A conservative full BF16 step at the original coordinate magnitude.
    exponent=torch.floor(torch.log2(af.abs().clamp_min(2.**-126)))
    ulp=torch.pow(2.,exponent-7)
    records=[]
    for j,item in enumerate(ids):
        for k,l in enumerate(window):
            coord=int(diff[j,k].abs().argmax());absd=float(maximum[j,k]);nm=float(norm[j,k])
            records.append({'condition':condition,'item_id':item,'layer':l,'batch_index':batch_index,
                'state_l2':nm,'difference_l2':float(dn[j,k]),'relative_l2':float(dn[j,k]/norm[j,k]),
                'max_abs_difference':absd,'max_abs_over_state_l2':absd/nm,'max_abs_coordinate':coord,
                'bf16_step_at_max_coordinate':float(ulp[j,k,coord]),
                'coordinates_above_one_bf16_step':int((diff[j,k].abs()>ulp[j,k]).sum()),
                'changed_coordinates':int((a[j,k]!=b[j,k]).sum()),'hidden_size':a.shape[-1]})
    return records

def diagnose(model,tok,spec,original,corrected,out):
    if not ('gemma' in spec['id'] or 'Llama' in spec['id']):return {'state_diagnostic':'not required'}
    slug=spec['id'].replace('/','--');oldrun=json.loads((Path('/results/causal-v4')/slug/'run.json').read_text())
    bs=oldrun['batch_size'];window=window_layers(len(model.model.layers)).tolist()
    orig=sorted([r for r in original if r['variant']=='urdu'],key=lambda r:r['item_id'])
    corr=sorted([r for r in corrected if r['variant']=='urdu'],key=lambda r:r['item_id'])
    assert len(orig)==len(corr)==250 and [r['item_id'] for r in orig]==[r['item_id'] for r in corr]
    records=[];shapes=[];arrays_a=[];arrays_b=[]
    for start in range(0,250,bs):
        aa,bb=orig[start:start+bs],corr[start:start+bs];ids=[r['item_id'] for r in aa]
        e0,p0,_=encode(tok,aa);e1,p1,_=encode(tok,bb);la=labels(tok,aa);lb=labels(tok,bb)
        assert p0==p1 and la==lb
        for j,p in enumerate(p0):
            assert torch.equal(e0['input_ids'][j,:p[-1]+1],e1['input_ids'][j,:p[-1]+1])
            assert torch.equal(e0['attention_mask'][j,:p[-1]+1],e1['attention_mask'][j,:p[-1]+1])
        a=capture(model,e0,p0,la,window);b=capture(model,e1,p1,lb,window);rep=capture(model,e0,p0,la,window)
        width=max(e0['input_ids'].shape[1],e1['input_ids'].shape[1])
        ap=capture(model,padded(e0,width,tok.pad_token_id),p0,la,window)
        bp=capture(model,padded(e1,width,tok.pad_token_id),p1,lb,window)
        for condition,x,y in [('natural_bf16',a,b),('repeat_original_bf16',a,rep),('matched_shape_bf16',ap,bp)]:
            records.extend(differences(x,y,ids,window,condition,start//bs))
        shapes.append({'batch_index':start//bs,'original_width':e0['input_ids'].shape[1],'corrected_width':e1['input_ids'].shape[1],'common_width':width,'unchanged_prefixes':True})
        arrays_a.append(a.float().numpy());arrays_b.append(b.float().numpy())
    # Preserve original BF16 values exactly in float32 containers for inspection.
    np.savez_compressed(out/'subject_states.npz',original=np.concatenate(arrays_a),corrected=np.concatenate(arrays_b),ids=np.array([r['item_id'] for r in orig]),window=np.array(window))
    prior=json.loads((Path('/results/ending-check/5f9d24b02b25c005f4f3ee582417b20477df1fbd')/slug/'subject_state_parity.json').read_text())
    for l in window:
        rr=[r for r in records if r['condition']=='natural_bf16' and r['layer']==l];pr=next(r for r in prior if r['script']=='urdu' and r['layer']==l)
        assert sum(r['changed_coordinates'] for r in rr)==pr['changed_elements']
        assert max(r['max_abs_difference'] for r in rr)==pr['max_absolute_difference']
    worst=max((r for r in records if r['condition']=='natural_bf16'),key=lambda r:r['relative_l2'])
    start=worst['batch_index']*bs;aa,bb=orig[start:start+bs],corr[start:start+bs]
    torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
    model.float();torch.cuda.empty_cache()
    e0,p0,_=encode(tok,aa);e1,p1,_=encode(tok,bb);la=labels(tok,aa);lb=labels(tok,bb)
    width=max(e0['input_ids'].shape[1],e1['input_ids'].shape[1]);ids=[r['item_id'] for r in aa]
    a=capture(model,e0,p0,la,window);b=capture(model,e1,p1,lb,window)
    ap=capture(model,padded(e0,width,tok.pad_token_id),p0,la,window);bp=capture(model,padded(e1,width,tok.pad_token_id),p1,lb,window)
    records.extend(differences(a,b,ids,window,'natural_float32',start//bs));records.extend(differences(ap,bp,ids,window,'matched_shape_float32',start//bs))
    writecsv(out/'state_diagnostics.csv',records);writecsv(out/'state_shapes.csv',shapes)
    print(spec['id'],'state diagnostics complete',flush=True)
    return {'state_diagnostic':'complete','diagnostic_facts':250,'float32_batch':worst['batch_index'],'float32_batch_facts':len(aa),'old_state_counts_and_maxima_match':True,'state_rows':len(records)}

def run(spec,batches,original,corrected,auth):
    out=Path('/results/punctuation-check')/auth['execution_commit']/spec['id'].replace('/','--');out.mkdir(parents=True,exist_ok=False)
    (out/'launch.json').write_text(json.dumps(auth,indent=2));start=time.time()
    try:
        for p,h in auth['runtime_sha256'].items():assert hashlib.sha256((Path('/root')/p).read_bytes()).hexdigest()==h
        rev=cached_revision('/models/'+spec['id'],spec['revision']);model,tok=load_model(spec['id'])
        p=punctuation(model,tok,spec,batches,out);d=diagnose(model,tok,spec,original,corrected,out)
        summary={'model':spec['id'],'status':'complete','seconds':time.time()-start,'revision_evidence':rev,**p,**d}
    except Exception as exc:
        import traceback
        (out/'failure.txt').write_text(traceback.format_exc());summary={'model':spec['id'],'status':'failed','error_type':type(exc).__name__,'error':str(exc),'seconds':time.time()-start}
    (out/'run.json').write_text(json.dumps(summary,indent=2))
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
        for p in out.iterdir():z.write(p,p.name)
    return summary,buf.getvalue()
