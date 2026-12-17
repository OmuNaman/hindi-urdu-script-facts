"""Window-only post-hoc rerun using the frozen patching implementation."""
from pathlib import Path
import gzip
import hashlib
import io
import json
import time
import zipfile
import numpy as np
import torch
from src.causal_design_v4 import window_layers
from src.subject_patch_v4 import encode, forward
from src.inference import load_model


def read(path):
    return [json.loads(x) for x in Path(path).read_text(encoding='utf8').splitlines()]


def cached_revision(path, expected):
    metadata=list((Path(path)/'.cache/huggingface/download').rglob('*.metadata'))
    if not metadata:
        raise RuntimeError('No cached model revision metadata; stop before inference')
    commits={p.read_text().splitlines()[0] for p in metadata}
    if commits != {expected}:
        raise RuntimeError('Cached model revision metadata does not match pinned revision')
    return {'metadata_files':len(metadata),'commit':expected}


def state_diagnostic(original, corrected):
    """Exact BF16 equality and maximum difference, without a relaxed tolerance."""
    a=torch.stack(original);b=torch.stack(corrected)
    assert a.shape==b.shape
    return {'exactly_equal':bool(torch.equal(a,b)),
            'changed_elements':int((a!=b).sum()),'total_elements':a.numel(),
            'max_absolute_difference':float((a.float()-b.float()).abs().max())}


def execute(spec, originals, corrected, uroman, auth, out):
    start=time.time();model_id=spec['id'];slug=model_id.replace('/','--')
    for relative, expected in auth['runtime_source_sha256'].items():
        path=Path('/root')/relative
        assert hashlib.sha256(path.read_bytes()).hexdigest()==expected, 'Remote runtime source changed'
    prior=Path('/results/causal-v4')/slug
    oldrun=json.loads((prior/'run.json').read_text())
    assert oldrun['n_eligible']==250 and not oldrun['smoke']
    old={(r['target_script'],r['item_id']):r for r in read(prior/'baselines.jsonl')}
    ids=sorted(i for v,i in old if v=='deva');assert len(ids)==250
    position={i:j for j,i in enumerate(ids)}
    unrelated=[position[old['deva',i]['unrelated_donor_item_id']] for i in ids]
    assert all([position[old[v,i]['unrelated_donor_item_id']] for i in ids]==unrelated for v in ['roman','urdu'])
    revision=cached_revision('/models/'+model_id,spec['revision'])
    model,tok=load_model(model_id)
    L=len(model.model.layers);window=window_layers(L).tolist();bs=oldrun['batch_size']
    assert L==oldrun['layers'] and window==oldrun['window_layers_zero_based']
    tables={}
    for mode, rows in [('original',originals),('corrected',corrected),('uroman',uroman)]:
        lookup={(r['variant'],r['item_id']):r for r in rows}
        for v in sorted({r['variant'] for r in rows}):
            tables[mode,v]=[lookup[v,i] for i in ids]
    labels={};batches={};states={};scores={};audits=[];parity=[];baseline_rows=[]
    def record_parity(kind, actual, expected, **meta):
        expected=np.asarray(expected)
        error=float(np.abs(actual-expected).max())
        same_predictions=bool(np.array_equal(actual.argmax(1),expected.argmax(1)))
        record={'kind':kind,'max_logit_error':error,'identical_predictions':same_predictions,**meta};parity.append(record)
        (out/'parity.json').write_text(json.dumps(parity,indent=2))
        if error>1e-6 or not same_predictions:raise RuntimeError('Parity failed: '+json.dumps(record))
    for (mode,v),rs in tables.items():
        key=(mode,v);labels[key]=[]
        for r in rs:
            prefix=tok(r['text']).input_ids;answer=[]
            for letter in 'ABCD':
                full=tok(r['text']+' '+letter).input_ids
                assert full[:-1]==prefix,'Unstable answer continuation'
                answer.append(full[-1])
            cp=tok(r['corrupt_text']).input_ids
            assert all(tok(r['corrupt_text']+' '+a).input_ids==cp+[j] for a,j in zip('ABCD',answer))
            labels[key].append(answer)
        for recipient in ['clean','corrupt']:
            items=rs if recipient=='clean' else [{**r,**{k:r['corrupt_'+k] for k in ['text','subject_span','subject_text']}} for r in rs]
            captured=[];ss=[];bb=[]
            for b in range(0,len(ids),bs):
                enc,pos,aa=encode(tok,items[b:b+bs])
                for j,a in enumerate(aa):
                    a['prefix_through_subject_ids']=enc['input_ids'][j,:pos[j][-1]+1].cpu().tolist()
                audits.extend({**a,'condition':mode,'recipient':recipient} for a in aa)
                score,state=forward(model,enc,pos,labels[key][b:b+len(pos)],capture=recipient=='clean' and mode!='uroman')
                if state is not None:captured.extend(state)
                ss.append(score);bb.append((b,enc,pos))
            scores[mode,v,recipient]=np.concatenate(ss)
            batches[mode,v,recipient]=bb
            if captured:states[mode,v]=captured
            if mode=='original':
                record_parity('baseline',scores[mode,v,recipient],
                              [old[v,i][recipient+'_logits'] for i in ids],target=v,recipient=recipient,n=250)
        for j,r in enumerate(rs):
            clean=scores[mode,v,'clean'][j];corrupt=scores[mode,v,'corrupt'][j]
            a=r['answer_index'];f=r['corrupt_answer_index']
            baseline_rows.append({'condition':mode,'item_id':r['item_id'],'target_script':v,
                 'relation':r['relation'],'answer_index':a,'foil_index':f,
                 'clean_logits':clean.tolist(),'corrupt_logits':corrupt.tolist(),
                 'clean_margin':float(clean[a]-clean[f]),'corrupt_margin':float(corrupt[a]-corrupt[f]),
                 'unrelated_donor_item_id':ids[unrelated[j]]})
    # Ending edits must not alter the intervention location or its subject tokens.
    amap={(r['condition'],r['variant'],r['recipient'],r['item_id']):r for r in audits}
    for v in ['deva','roman','urdu']:
        for recipient in ['clean','corrupt']:
            for i in ids:
                a=amap['original',v,recipient,i];b=amap['corrected',v,recipient,i]
                assert all(a[k]==b[k] for k in ['positions','offsets','token_ids','prefix_through_subject_ids']), 'Ending correction changed subject tokenization/context'
    donor_diagnostics=[]
    for v in ['deva','roman','urdu']:
        for layer in window:
            donor_diagnostics.append({'script':v,'layer':layer,'n':250,
                **state_diagnostic([s[layer][-1] for s in states['original',v]],
                                   [s[layer][-1] for s in states['corrected',v]])})
    (out/'subject_state_parity.json').write_text(json.dumps(donor_diagnostics,indent=2))
    (out/'baselines.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in baseline_rows))
    (out/'span_audit.json').write_text(json.dumps(audits))
    # Recover exactly the frozen first-batch, endpoint-layer patch checks.
    expected={}
    with gzip.open(prior/'patches.jsonl.gz','rt',encoding='utf8') as f:
        for line in f:
            r=json.loads(line)
            donor=r['source_script'] if r['control']=='cross_script' else r['control']
            if (r['recipient']=='corrupt' and r['target_script'] in ['roman','urdu']
                and r['layer'] in [window[0],window[-1]] and r['item_id'] in ids[:bs]
                and donor in ['deva','same_script','unrelated']):
                expected[r['target_script'],r['layer'],donor,r['item_id']]=r['logits']
    for target in ['roman','urdu']:
        b,enc,pos=batches['original',target,'corrupt'][0]
        for layer in [window[0],window[-1]]:
            for donor,source in [('same_script',target),('deva','deva'),('unrelated',target)]:
                donors=unrelated if donor=='unrelated' else list(range(250))
                vec=[states['original',source][j][layer] for j in donors[:len(pos)]]
                score,_=forward(model,enc,pos,labels['original',target][:len(pos)],layer=layer,vectors=vec)
                record_parity('patch',score,[expected[target,layer,donor,i] for i in ids[:len(pos)]],
                              target=target,layer=layer,donor=donor,n=len(pos))
    del expected
    count=0
    with gzip.open(out/'patches.jsonl.gz','wt',encoding='utf8') as f:
        for target in ['deva','roman','urdu']:
            rs=tables['corrected',target]
            for recipient in (['corrupt'] if target=='deva' else ['corrupt','clean']):
                controls=[('same_script',target),('unrelated',target)]
                if target!='deva':controls.insert(1,('deva','deva'))
                for layer in window:
                    for donor,source in controls:
                        donor_ids=unrelated if donor=='unrelated' else list(range(250))
                        vec=[states['corrected',source][j][layer] for j in donor_ids]
                        score=np.concatenate([forward(model,enc,pos,labels['corrected',target][b:b+len(pos)],
                            layer=layer,vectors=vec[b:b+len(pos)])[0]
                            for b,enc,pos in batches['corrected',target,recipient]])
                        if recipient=='clean' and donor=='same_script':
                            record_parity('clean_identity',score,scores['corrected',target,'clean'],target=target,layer=layer,n=250)
                        for j,r in enumerate(rs):
                            gold=r['answer_index'];foil=r['corrupt_answer_index']
                            rec={'condition':'corrected','item_id':r['item_id'],'relation':r['relation'],
                                'target_script':target,'source_script':source,'donor':donor,
                                'recipient':recipient,'layer':layer,'depth':layer/(L-1),'in_window':True,
                                'donor_item_id':ids[donor_ids[j]],'logits':score[j].tolist(),
                                'patched_margin':float(score[j,gold]-score[j,foil]),
                                'prediction':int(score[j].argmax()),'correct':bool(score[j].argmax()==gold)}
                            f.write(json.dumps(rec)+'\n');count+=1
                    f.flush()
                print('ending check',model_id,target,recipient,'complete',flush=True)
    summary={**auth,'model':model_id,'revision':spec['revision'],'revision_evidence':revision,
       'post_hoc':True,'n':250,'layers':L,'window_layers_zero_based':window,'batch_size':bs,
       'patch_rows':count,'baseline_rows':len(baseline_rows),'seconds':time.time()-start,
       'max_parity_error':max(x['max_logit_error'] for x in parity),
       'donor_states_exactly_equal':all(x['exactly_equal'] for x in donor_diagnostics),
       'max_donor_state_difference':max(x['max_absolute_difference'] for x in donor_diagnostics),
       'state_storage':'lossless CPU BF16; frozen encode/forward reused','status':'complete'}
    (out/'run.json').write_text(json.dumps(summary,indent=2))
    return summary


def run(spec, originals, corrected, uroman, auth):
    out=Path('/results/ending-check')/auth['execution_commit']/spec['id'].replace('/','--')
    out.mkdir(parents=True,exist_ok=False)
    (out/'launch.json').write_text(json.dumps({**auth,'model':spec['id'],'revision':spec['revision']},indent=2))
    try:
        summary=execute(spec, originals, corrected, uroman, auth, out)
    except Exception as e:
        summary={**auth,'model':spec['id'],'revision':spec['revision'],'status':'failed',
                 'error_type':type(e).__name__,'error':str(e)}
        (out/'failure.json').write_text(json.dumps(summary,indent=2))
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
        for p in out.iterdir():
            if p.is_file():z.write(p,p.name)
    return summary,buf.getvalue()
