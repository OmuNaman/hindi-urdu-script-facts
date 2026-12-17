"""Matched romanizer comparison and implementation bridge from saved sentence counts."""
from pathlib import Path
import argparse, importlib.util, json
import numpy as np
import torch
from factorial_v6 import Selector, overlap, summarize

def main():
    p=argparse.ArgumentParser();p.add_argument('--plan',required=True);a=p.parse_args()
    plan=json.loads(Path(a.plan).read_text());assert plan['amendment_commit'] and plan['provenance_audit_passed']
    out=Path(plan['out']);out.mkdir(parents=True,exist_ok=False);torch.set_num_threads(4);select=Selector(plan['source'],out)
    aliases=sorted(plan['aliases'],key=select.const.lang_choices_to_qualified_name.get);names=[select.const.lang_choices_to_qualified_name[x] for x in aliases]
    arrays={key:[np.load(paths[x],mmap_mode='r') for x in aliases] for key,paths in plan['arrays'].items()}
    spec=importlib.util.spec_from_file_location('project_metrics','/audit/project_metrics.py');metrics=importlib.util.module_from_spec(spec);spec.loader.exec_module(metrics)
    def adapted(p,names):
        sets=metrics.lape(p)['sets'];return {lang:set(map(tuple,np.argwhere(sets[...,j]))) for j,lang in enumerate(names)}
    point_refs={}
    for mode,path in plan['released_selected_files'].items():
        r=torch.load(path,weights_only=False);assert r['sorted_lang']==names
        point_refs[mode]={k:set(map(tuple,v['indicies'])) for k,v in r['features_info'].items()}
    rows=[];four=[];bridges=[];parity=[]
    for b in range(51):
        probs={k:np.stack([x[b] for x in v],-1) for k,v in arrays.items()}
        sets={k:select(v,names) for k,v in probs.items()}
        if b==0:
            for mode,ref in point_refs.items():
                assert sets['matched_'+mode]==ref,(mode,'released selector parity failed')
                parity.append({'mode':mode,'released_selector_exact':True})
        keep=[j for j,x in enumerate(aliases) if x not in ['mr','bg']];names9=[names[j] for j in keep]
        adapted_native=adapted(probs['matched_native'],names);adapted_human=adapted(probs['matched_human'],names)
        nine_native=select(probs['matched_native'][...,keep],names9);nine_human=select(probs['matched_human'][...,keep],names9)
        for lang in ['Hindi','Urdu']:
            j=names.index(lang);n=sets['matched_native'][lang]
            estimates={}
            for variant in ['human','diacritics','ascii','uroman']:
                t=probs['matched_native'].copy();t[...,j]=probs['matched_'+variant][...,j];ts=select(t,names)
                for condition,other in [('both',sets['matched_'+variant][lang]),('target_only',ts[lang])]:
                    value=overlap(n,other)
                    rows.append({'replicate':b,'model':plan['model'],'language':lang,'variant':variant,'condition':condition,'value':value,
                                 'native_units':len(n),'roman_units':len(other),'source_n':1000,'panel_size':11})
                    if condition=='both':estimates[variant]=value
            reference=overlap(sets['reference_native'][lang],sets['reference_diacritics'][lang])
            row4=overlap(adapted_native[lang],adapted_human[lang])
            v9=overlap(nine_native[lang],nine_human[lang])
            for row,setting,value in [(2,'released_flores_diacritics_11',reference),(3,'released_dakshina_human_11',estimates['human']),
                                       (4,'adapted_selector_dakshina_human_11_float32',row4)]:
                four.append({'replicate':b,'model':plan['model'],'language':lang,'row':row,'setting':setting,'value':value})
            bridge=[('source_only_from_row2',estimates['diacritics'],reference),
                    ('ascii_romanizer_only_from_row2',overlap(sets['reference_native'][lang],sets['reference_ascii'][lang]),reference),
                    ('human_vs_diacritics_matched_source',estimates['human'],estimates['diacritics']),
                    ('panel9_vs11_matched_human',v9,estimates['human']),
                    ('adaptation_vs_released_matched_human',row4,estimates['human']),
                    ('row4_minus_row2',row4,reference)]
            for name,end,baseline in bridge:
                bridges.append({'replicate':b,'model':plan['model'],'language':lang,'contrast':name,'end_overlap':end,'baseline_overlap':baseline,
                                'value':end-baseline if end is not None and baseline is not None else None})
        if b%10==0:print('matched bootstrap',plan['model'],b,flush=True)
    for name,values,keys in [('romanizers',rows,['model','language','variant','condition']),('four_rows',four,['model','language','row','setting']),
                             ('bridge',bridges,['model','language','contrast'])]:
        (out/(name+'_replicates.jsonl')).write_text(''.join(json.dumps(r)+'\n' for r in values))
        (out/(name+'.json')).write_text(json.dumps(summarize(values,keys),indent=2))
    (out/'analysis.json').write_text(json.dumps({'plan':plan,'selector_parity':parity,'row4_dtype':'Same float32 activations; existing NumPy float64 selector, stable tie handling'},indent=2))

if __name__=='__main__':main()
