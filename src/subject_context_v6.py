"""Post-hoc unrelated-Devanagari donor with strict parity to the saved v4 run."""
from pathlib import Path
import gzip, io, json, time, zipfile
import numpy as np
import torch
from .subject_patch_v4 import encode, forward
from .inference import load_model

def run(spec, rows, auth):
    start=time.time();model_id=spec['id'];slug=model_id.replace('/','--')
    old=Path('/results/causal-v4')/slug;out=Path('/results/revision-v6/donor')/slug
    out.mkdir(parents=True,exist_ok=False)
    previous=json.loads((old/'run.json').read_text());win=previous['window_layers_zero_based'];batch_size=previous['batch_size']
    baseline={(r['target_script'],r['item_id']):r for r in map(json.loads,(old/'baselines.jsonl').read_text().splitlines())}
    ids=sorted(i for v,i in baseline if v=='deva');assert len(ids)==250
    table={(r['variant'],r['item_id']):r for r in rows};by={v:[table[v,i] for i in ids] for v in ['deva','roman','urdu']}
    oldpatch={}
    with gzip.open(old/'patches.jsonl.gz','rt',encoding='utf-8') as f:
        for line in f:
            r=json.loads(line)
            if r['recipient']=='corrupt' and r['target_script'] in ['roman','urdu'] and r['layer'] in [win[0],win[-1]] and r['item_id'] in ids[:batch_size]:
                donor=r['source_script'] if r['control']=='cross_script' else r['control']
                if donor in ['deva','same_script','unrelated']:
                    oldpatch[r['target_script'],r['layer'],donor,r['item_id']]=r['logits']
    model,tok=load_model(model_id);assert len(model.model.layers)==previous['layers']
    states={};batches={};labels={};audits=[];parity=[]
    for v,items in by.items():
        labels[v]=[]
        for row in items:
            prefix=tok(row['text']).input_ids;answer=[]
            for a in 'ABCD':
                full=tok(row['text']+' '+a).input_ids;assert full[:-1]==prefix;answer.append(full[-1])
            labels[v].append(answer)
        for recipient in ['clean']+(['corrupt'] if v!='deva' else []):
            actual=items if recipient=='clean' else [{**r,**{k:r['corrupt_'+k] for k in ['text','subject_span','subject_text']}} for r in items]
            captured=[];scores=[];bb=[]
            for b in range(0,len(ids),batch_size):
                enc,pos,aa=encode(tok,actual[b:b+batch_size]);audits.extend({**x,'recipient':recipient} for x in aa)
                score,state=forward(model,enc,pos,labels[v][b:b+len(pos)],capture=recipient=='clean')
                scores.append(score)
                if state is not None:captured.extend(state)
                bb.append((b,enc,pos))
            if recipient=='clean':states[v]=captured
            if recipient=='corrupt':batches[v]=bb
            score=np.concatenate(scores);expected=np.array([baseline[v,i][recipient+'_logits'] for i in ids])
            error=float(np.abs(score-expected).max())
            parity.append({'kind':'baseline','target':v,'recipient':recipient,'max_logit_error':error,'n':len(ids)})
            (out/'parity.json').write_text(json.dumps(parity,indent=2));assert error<=1e-6,parity[-1]
    positions={i:j for j,i in enumerate(ids)}
    # The exact old unrelated donor identity is copied, not reselected.
    unrelated={v:[positions[baseline[v,i]['unrelated_donor_item_id']] for i in ids] for v in ['roman','urdu']}
    assert unrelated['roman']==unrelated['urdu']
    for target in ['roman','urdu']:
        b,enc,pos=batches[target][0]
        for layer in [win[0],win[-1]]:
            for donor,source in [('same_script',target),('unrelated',target),('deva','deva')]:
                donor_ids=unrelated[target] if donor=='unrelated' else list(range(len(ids)))
                vec=[states[source][j][layer] for j in donor_ids[:len(pos)]]
                score,_=forward(model,enc,pos,labels[target][:len(pos)],layer=layer,vectors=vec)
                expected=np.array([oldpatch[target,layer,donor,i] for i in ids[:len(pos)]])
                error=float(np.abs(score-expected).max());parity.append({'kind':'patch','target':target,'layer':layer,'donor':donor,'max_logit_error':error,'n':len(pos)})
                (out/'parity.json').write_text(json.dumps(parity,indent=2));assert error<=1e-6,parity[-1]
    count=0
    with gzip.open(out/'patches.jsonl.gz','wt',encoding='utf-8') as f:
        for target in ['roman','urdu']:
            for layer in win:
                vec=[states['deva'][j][layer] for j in unrelated[target]]
                score=np.concatenate([forward(model,enc,pos,labels[target][b:b+len(pos)],layer=layer,vectors=vec[b:b+len(pos)])[0]
                                      for b,enc,pos in batches[target]])
                for j,ident in enumerate(ids):
                    base=baseline[target,ident];margin=float(score[j,base['answer_index']]-score[j,base['foil_index']])
                    record={'item_id':ident,'relation':base['relation'],'target_script':target,'source_script':'deva','control':'unrelated_deva',
                        'recipient':'corrupt','layer':layer,'depth':layer/(previous['layers']-1),'in_window':True,
                        'donor_item_id':ids[unrelated[target][j]],'logits':score[j].tolist(),'patched_margin':margin,
                        'prediction':int(score[j].argmax()),'correct':bool(score[j].argmax()==base['answer_index'])}
                    f.write(json.dumps(record)+'\n');count+=1
                f.flush()
            print('posthoc donor',model_id,target,'complete',flush=True)
    (out/'span_audit.json').write_text(json.dumps(audits))
    summary={**auth,'model':model_id,'model_revision':spec['revision'],'post_hoc':True,'n':len(ids),'window':win,'rows':count,
             'seconds':time.time()-start,'max_parity_logit_error':max(r['max_logit_error'] for r in parity),'batch_size':batch_size}
    (out/'run.json').write_text(json.dumps(summary,indent=2))
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
        for p in out.iterdir():
            if p.is_file():z.write(p,p.name)
    return summary,buf.getvalue()
