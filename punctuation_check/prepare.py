"""Freeze deterministic terminal-punctuation edits and original batch contexts."""
import csv, hashlib, json
from pathlib import Path
from datetime import datetime, timezone

ROOT=Path(__file__).resolve().parents[1]
def read(p): return [json.loads(x) for x in (ROOT/p).read_text(encoding='utf8').splitlines()]
def sha(p): return hashlib.sha256((ROOT/p).read_bytes()).hexdigest()
def corrected(row):
    old=row['question']; assert old.endswith('\u0964' if row.get('source_language','hi')=='hi' else '\u06d4')
    lo,hi=row['content_span']; assert row['text'][lo:hi]==old
    q=old[:-1]+'.'; r={**row,'question':q,'text':row['text'][:lo]+q+row['text'][hi:]}
    assert len(r['text'])==len(row['text'])
    assert sum(a!=b for a,b in zip(r['text'],row['text']))==1
    return r

def main():
    source='data/revision-v3/corrected_composition.jsonl'
    original=read(source); assert len(original)==922
    assert all(sum(r['source_language']==l for r in original)==461 for l in ['hi','ur'])
    changes={(r['source_language'],r['item_id']):corrected(r) for r in original}
    assert len(changes)==922
    surface=read('data/revision-v3/surface_inputs.jsonl')
    batch_ids=sorted({i//24 for i,r in enumerate(surface) if r['variant']=='roman_lexicon_v3'})
    batches=[]
    for b in batch_ids:
        rows=surface[b*24:(b+1)*24]; fixed=[]
        for r in rows:
            if r['variant']=='roman_lexicon_v3':
                c=changes[r['source_language'],r['item_id']]
                assert r['text']==next(x['text'] for x in original if (x['source_language'],x['item_id'])==(r['source_language'],r['item_id']))
                fixed.append({**r,'question':c['question'],'text':c['text']})
            else: fixed.append(r)
        batches.append({'batch_index':b,'original':rows,'corrected':fixed})
    out=ROOT/'punctuation_check/inputs';out.mkdir(exist_ok=False)
    (out/'batches.json').write_text(json.dumps(batches,ensure_ascii=False),encoding='utf8')
    (out/'corrected.jsonl').write_text(''.join(json.dumps(changes[r['source_language'],r['item_id']],ensure_ascii=False)+'\n' for r in original),encoding='utf8')
    with (out/'edits.csv').open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['source_language','item_id','before','after']);w.writeheader()
        for r in original:w.writerow({k:r[k] for k in ['source_language','item_id']}|{'before':r['question'],'after':changes[r['source_language'],r['item_id']]['question']})
    files=[source,'data/revision-v3/surface_inputs.jsonl','data/revision-v4/subject_facts.jsonl',
           'ending_check/inputs/corrected.jsonl','configs/models.json','src/inference.py','src/subject_patch_v4.py','src/causal_design_v4.py',
           'reports/revision-v5/tables/retained_v3_rendering_comparison.csv']
    for p in (ROOT/'results/surface-v3').glob('*/predictions.jsonl'):files.append(p.relative_to(ROOT).as_posix())
    (out/'manifest.json').write_text(json.dumps({'prepared_utc':datetime.now(timezone.utc).isoformat(),'n_per_source':461,'n':922,'batch_size':24,'batches':len(batches),'bootstrap_seed':20261004,'bootstrap_draws':2000,'source_sha256':{p:sha(p) for p in files},'input_sha256':{p.relative_to(ROOT).as_posix():sha(p.relative_to(ROOT)) for p in out.iterdir()}},indent=2),encoding='utf8')
    print('Frozen 922 deterministic punctuation edits in 39 original batches.')
if __name__=='__main__': main()
