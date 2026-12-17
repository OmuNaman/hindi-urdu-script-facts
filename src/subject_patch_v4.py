"""Final preregistered last-subject-token intervention, preserving all logits."""
import gzip, hashlib, io, json, time, zipfile, unicodedata
from pathlib import Path
import numpy as np
import torch
from .causal_design_v4 import window_layers


def subject_positions(text, span, offsets):
    lo, hi = span
    return [t for t,(a,b) in enumerate(offsets) if b>lo and a<hi and
            any(unicodedata.category(c)[0] in 'LMN' for c in text[max(a,lo):min(b,hi)])]


def alignment(source_length, target_length):
    if source_length < 1 or target_length < 1:
        raise ValueError('Empty subject span')
    if target_length == 1:
        return [source_length-1]
    return np.floor(np.linspace(0,source_length-1,target_length)+.5).astype(int).tolist()


def encode(tokenizer, rows):
    enc = tokenizer([r['text'] for r in rows], padding=True, return_tensors='pt',
                    return_offsets_mapping=True)
    offsets = enc.pop('offset_mapping').tolist(); positions=[]; audits=[]
    for j,row in enumerate(rows):
        lo,hi=row['subject_span']
        if row['text'][lo:hi] != row['subject_text']:
            raise ValueError('Subject character span mismatch')
        pos=subject_positions(row['text'],row['subject_span'],offsets[j])
        if not pos: raise ValueError('Unlocatable subject token span')
        positions.append(pos)
        audits.append({'item_id':row['item_id'],'variant':row['variant'],
                       'positions':pos,'offsets':[offsets[j][t] for t in pos],
                       'token_ids':[int(enc.input_ids[j,t]) for t in pos]})
    if enc.input_ids.shape[1]>768:
        raise ValueError('Prompt exceeds 768 tokens; no truncation permitted')
    return {k:v.cuda() for k,v in enc.items()}, positions, audits


def forward(model, enc, positions, labels, capture=False, layer=None,
            vectors=None, whole=False):
    """Captured CPU BF16 states preserve every bit of the model residuals."""
    handles=[]; states={}; batch=torch.arange(len(positions),device='cuda')
    last=torch.tensor([p[-1] for p in positions],device='cuda')
    def save(i):
        def hook(module, inputs, output):
            x=output[0] if isinstance(output,tuple) else output
            states[i]=[x[j,p].detach().cpu().clone() for j,p in enumerate(positions)]
        return hook
    if capture:
        handles=[block.register_forward_hook(save(i)) for i,block in enumerate(model.model.layers)]
    if layer is not None:
        if whole:
            patches=[v[alignment(len(v),len(p))].cuda(non_blocking=True)
                     for v,p in zip(vectors,positions)]
        else:
            patches=torch.stack([v[-1] for v in vectors]).cuda(non_blocking=True)
        def replace(module,inputs,output):
            x=(output[0] if isinstance(output,tuple) else output).clone()
            if whole:
                for j,p in enumerate(positions): x[j,p]=patches[j].to(x.dtype)
            else: x[batch,last]=patches.to(x.dtype)
            return (x,)+output[1:] if isinstance(output,tuple) else x
        handles.append(model.model.layers[layer].register_forward_hook(replace))
    try:
        with torch.inference_mode():
            out=model.model(**enc,use_cache=False)
            end=enc['attention_mask'].sum(1)-1
            logits=model.lm_head(out.last_hidden_state[batch,end]).float()
            cap=getattr(model.config,'final_logit_softcapping',None)
            if cap: logits=cap*torch.tanh(logits/cap)
            score=logits.gather(1,torch.tensor(labels,device='cuda')).cpu().numpy()
        # per item, list of layer tensors [subject tokens, hidden size]
        captured=[[states[l][j] for l in range(len(states))] for j in range(len(positions))] if capture else None
        return score,captured
    finally:
        for handle in handles: handle.remove()


def run(model_id, rows, run_id='causal-v4', smoke=False):
    from .inference import load_model
    start=time.time(); model,tok=load_model(model_id); L=len(model.model.layers)
    window=window_layers(L).tolist(); batch_size=24 if 'gemma' in model_id else 32
    root=Path('/results')/run_id/model_id.replace('/','--');root.mkdir(parents=True,exist_ok=True)
    if (root/'run.json').exists(): raise RuntimeError('Completed run exists; refusing overwrite')
    by={v:sorted([r for r in rows if r['variant']==v],key=lambda r:r['item_id'])
        for v in ['deva','roman','urdu']}
    ids=[r['item_id'] for r in by['deva']]
    assert all([r['item_id'] for r in rs]==ids for rs in by.values())
    # Tokenization-only eligibility, common across clean/corrupt scripts per model.
    excluded=[]; keep=[]
    for j,item in enumerate(ids):
        reasons=[]
        for v in by:
            r=by[v][j]
            for tag in ['', 'corrupt_']:
                e=tok(r[tag+'text'],return_offsets_mapping=True)
                if not subject_positions(r[tag+'text'],r[tag+'subject_span'],e.offset_mapping):
                    reasons.append(v+':'+(tag or 'clean')+':unlocatable_subject')
        if reasons: excluded.append({'item_id':item,'reasons':reasons})
        else: keep.append(j)
    by={v:[rs[j] for j in keep] for v,rs in by.items()};ids=[ids[j] for j in keep];n=len(ids)
    if not n: raise ValueError('No eligible facts')
    vectors={}; baselines={}; batches={}; audit=[]; labels={}
    for v,rs in by.items():
        labels[v]=[]
        for r in rs:
            prefix=tok(r['text']).input_ids;answer=[]
            for letter in 'ABCD':
                full=tok(r['text']+' '+letter).input_ids
                if full[:-1]!=prefix:raise ValueError('Unstable answer continuation')
                answer.append(full[-1])
            # Corruption must preserve the option-token mapping too.
            cp=tok(r['corrupt_text']).input_ids
            assert all(tok(r['corrupt_text']+' '+a).input_ids==cp+[i] for a,i in zip('ABCD',answer))
            labels[v].append(answer)
        corrupt=[{**r,**{k:r['corrupt_'+k] for k in ['text','subject_span','subject_text']}} for r in rs]
        for tag,items in [('clean',rs),('corrupt',corrupt)]:
            scores=[];states=[];bb=[]
            for b in range(0,n,batch_size):
                enc,pos,aa=encode(tok,items[b:b+batch_size]);audit.extend({**a,'run':tag} for a in aa)
                score,state=forward(model,enc,pos,labels[v][b:b+len(pos)],capture=True)
                scores.append(score);states.extend(state);bb.append((b,enc,pos))
            vectors[v,tag]=states;baselines[v,tag]=np.concatenate(scores);batches[v,tag]=bb
    unrelated=[]
    for j,r in enumerate(by['deva']):
        k=next((j+d)%n for d in range(1,n) if all(by['deva'][(j+d)%n][key]!=r[key]
               for key in ['relation','entity','object']))
        unrelated.append(k)
    baseline_rows=[]
    for v,rs in by.items():
        for j,r in enumerate(rs):
            baseline_rows.append({'item_id':ids[j],'target_script':v,'relation':r['relation'],
                'answer_index':r['answer_index'],'foil_index':r['corrupt_answer_index'],
                'clean_logits':baselines[v,'clean'][j].tolist(),'corrupt_logits':baselines[v,'corrupt'][j].tolist(),
                'clean_margin':float(baselines[v,'clean'][j,r['answer_index']]-baselines[v,'clean'][j,r['corrupt_answer_index']]),
                'corrupt_margin':float(baselines[v,'corrupt'][j,r['answer_index']]-baselines[v,'corrupt'][j,r['corrupt_answer_index']]),
                'unrelated_donor_item_id':ids[unrelated[j]]})
    (root/'baselines.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in baseline_rows))
    (root/'span_audit.json').write_text(json.dumps(audit))
    (root/'exclusions.json').write_text(json.dumps(excluded,indent=2))
    count=0;max_self=0.;max_whole_self=0.;max_clean_self=0.
    layers=sorted(set([0,L-1]+window)) if smoke else range(L)
    with gzip.open(root/'patches.jsonl.gz','wt',encoding='utf-8') as f:
        for target,rs in by.items():
            gold=np.array([r['answer_index'] for r in rs]);foil=np.array([r['corrupt_answer_index'] for r in rs]);ix=np.arange(n)
            controls=[('same_script',target)]+[('cross_script',v) for v in by if v!=target]+[('unrelated',target),('self',target),('whole_same',target),('whole_self',target)]
            for layer in layers:
                for recipient in ['corrupt']+(['clean'] if target in ['roman','urdu'] and layer in window else []):
                    these=controls if recipient=='corrupt' else [('same_script',target),('cross_script','deva'),('unrelated',target)]
                    for control,source in these:
                        state_tag='corrupt' if control in ['self','whole_self'] else 'clean'
                        donor_ids=unrelated if control=='unrelated' else list(range(n))
                        vec=[vectors[source,state_tag][j][layer] for j in donor_ids]
                        score=np.concatenate([forward(model,enc,pos,labels[target][b:b+len(pos)],layer=layer,
                            vectors=vec[b:b+len(pos)],whole=control.startswith('whole_'))[0]
                            for b,enc,pos in batches[target,recipient]])
                        margin=score[ix,gold]-score[ix,foil]
                        err=float(np.abs(score-baselines[target,recipient]).max())
                        if control=='self':max_self=max(max_self,err)
                        if control=='whole_self':max_whole_self=max(max_whole_self,err)
                        if recipient=='clean' and control=='same_script':max_clean_self=max(max_clean_self,err)
                        for j,r in enumerate(rs):
                            record={'item_id':ids[j],'relation':r['relation'],'target_script':target,
                                'source_script':source,'control':control,'recipient':recipient,
                                'layer':int(layer),'depth':layer/(L-1),'in_window':layer in window,
                                'logits':score[j].tolist(),'patched_margin':float(margin[j]),
                                'prediction':int(score[j].argmax()),'correct':bool(score[j].argmax()==gold[j]),
                                'donor_item_id':ids[donor_ids[j]],
                                'donor_subject_tokens':len(vec[j]),
                                'recipient_subject_tokens':len(vectors[target,recipient][j][layer])}
                            if control.startswith('whole_'):
                                record['span_alignment']=alignment(record['donor_subject_tokens'],record['recipient_subject_tokens'])
                            f.write(json.dumps(record)+'\n');count+=1
                if layer%4==0:
                    f.flush(); print('causal-v4',model_id,target,layer+1,'/',L,'seconds',round(time.time()-start),flush=True)
    summary={'model':model_id,'n_selected':len(keep)+len(excluded),'n_eligible':n,'n_excluded':len(excluded),
        'layers':L,'window_layers_zero_based':window,'depth_formula':'index/(L-1)',
        'rows':count,'seconds':time.time()-start,'batch_size':batch_size,'gpu':torch.cuda.get_device_name(),
        'max_self_logit_error':max_self,'max_whole_self_logit_error':max_whole_self,
        'max_clean_same_logit_error':max_clean_self,'smoke':smoke,
        'state_storage':'lossless CPU BF16; no float16 conversion',
        'whole_span_alignment':'round half up on relative positions; single recipient uses last donor token'}
    (root/'run.json').write_text(json.dumps(summary,indent=2))
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
        for p in root.iterdir():
            if p.is_file():z.write(p,p.name)
    return summary,buf.getvalue()
