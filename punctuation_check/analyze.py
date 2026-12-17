"""Paired summary of the committed follow-up. Never overwrites frozen files."""
import csv, hashlib, json, sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
def read(p):return [json.loads(x) for x in p.read_text(encoding='utf8').splitlines()]
def csvread(p):return list(csv.DictReader(p.open(encoding='utf-8-sig')))
def write(p,rs):
    with p.open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rs[0]));w.writeheader();w.writerows(rs)
def main(commit):
    root=ROOT/'punctuation_check/results'/commit;out=ROOT/'punctuation_check/analysis'/commit
    if out.exists():assert not list(out.iterdir()),'Refuse to overwrite analysis outputs'
    else:out.mkdir(parents=True)
    runs=json.loads((root/'runs.json').read_text());assert len(runs)==5 and all(r['status']=='complete' for r in runs)
    frozen=csvread(ROOT/'reports/revision-v5/tables/retained_v3_rendering_comparison.csv')
    summaries=[];perfacts=[];diag=[];diagnostic_details=[]
    for run in runs:
        slug=run['model'].replace('/','--');rows=read(root/slug/'punctuation_logits.jsonl')
        old=read(ROOT/'results/full-v1'/slug/'predictions.jsonl')
        for lang in ['hi','ur']:
            oo={r['item_id']:r for r in rows if r['source_language']==lang and r['condition']=='original'}
            cc={r['item_id']:r for r in rows if r['source_language']==lang and r['condition']=='corrected'}
            uu={r['item_id']:r for r in old if r.get('dataset')=='mlama' and r['source_language']==lang and r['variant']=='roman'}
            ids=sorted(oo);assert len(ids)==461 and set(ids)==set(cc)==set(uu)
            o=np.array([oo[i]['correct'] for i in ids],float);c=np.array([cc[i]['correct'] for i in ids],float);u=np.array([uu[i]['correct'] for i in ids],float)
            f={v:next(r for r in frozen if r['model']==slug and r['language']==lang and r['variant']==v and r['subset']=='all' and r['metric']=='accuracy') for v in [('deva' if lang=='hi' else 'urdu'),'roman','roman_lexicon_v3']}
            assert abs(o.mean()-float(f['roman_lexicon_v3']['estimate']))<1e-12
            assert abs(u.mean()-float(f['roman']['estimate']))<1e-12
            rng=np.random.default_rng(20261004);ix=rng.integers(0,461,size=(2000,461))
            for metric,vals in [('corrected_minus_original',c-o),('corrected_minus_uroman',c-u)]:
                lo,hi=np.quantile(vals[ix].mean(1),[.025,.975])
                summaries.append({'model':slug,'source':lang,'n':461,'metric':metric,'native_accuracy':f['deva' if lang=='hi' else 'urdu']['estimate'],'uroman_accuracy':f['roman']['estimate'],'original_composed_accuracy':f['roman_lexicon_v3']['estimate'],'corrected_composed_accuracy':float(c.mean()),'mean':float(vals.mean()),'lo':float(lo),'hi':float(hi),'gains':int(((c==1)&(o==0)).sum()),'harms':int(((c==0)&(o==1)).sum()),'bootstrap_draws':2000,'bootstrap_seed':20261004})
            for j,i in enumerate(ids):perfacts.append({'model':slug,'source':lang,'item_id':i,'original_correct':int(o[j]),'corrected_correct':int(c[j]),'uroman_correct':int(u[j]),'corrected_minus_original':int(c[j]-o[j]),'corrected_minus_uroman':int(c[j]-u[j])})
        path=root/slug/'state_diagnostics.csv'
        if path.exists():
            ds=csvread(path)
            for condition in sorted({r['condition'] for r in ds}):
                rr=[r for r in ds if r['condition']==condition];r=max(rr,key=lambda r:float(r['relative_l2']));a=max(rr,key=lambda r:float(r['max_abs_difference']))
                diag.append({'model':slug,'condition':condition,'n_facts':len({r['item_id'] for r in rr}),'n_states':len(rr),'max_relative_l2':r['relative_l2'],'relative_max_item':r['item_id'],'relative_max_layer':r['layer'],'state_l2_at_relative_max':r['state_l2'],'difference_l2_at_relative_max':r['difference_l2'],'max_abs_difference':a['max_abs_difference'],'absolute_max_item':a['item_id'],'absolute_max_layer':a['layer'],'state_l2_at_absolute_max':a['state_l2'],'relative_l2_at_absolute_max':a['relative_l2'],'max_abs_over_state_l2_at_absolute_max':a['max_abs_over_state_l2'],'max_coordinates_above_one_bf16_step':max(int(x['coordinates_above_one_bf16_step']) for x in rr),'total_changed_coordinates':sum(int(x['changed_coordinates']) for x in rr)})
            diagnostic_details.extend({'model':slug,**r} for r in ds)
    write(out/'accuracy.csv',summaries);write(out/'per_fact.csv',perfacts);write(out/'state_summary.csv',diag);write(out/'state_details.csv',diagnostic_details)
    files=[p for p in root.rglob('*') if p.is_file()]+[ROOT/'reports/revision-v5/tables/retained_v3_rendering_comparison.csv']
    (out/'manifest.json').write_text(json.dumps({'execution_commit':commit,'bootstrap_draws':2000,'bootstrap_seed':20261004,'source_hashes':{p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in files},'frozen_accuracy_parity':True,'all_runs_reported':True},indent=2))
    print(json.dumps({'summary_rows':len(summaries),'paired_facts':len(perfacts),'state_summary_rows':len(diag)}))
if __name__=='__main__':main(sys.argv[1])
