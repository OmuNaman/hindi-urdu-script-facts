"""Sentence bootstrap using the released LAPE selector, with a point-parity gate."""
from pathlib import Path
import argparse,contextlib,importlib,io,json,sys,time
import numpy as np
import torch

def jaccard(a,b):
    return len(a&b)/len(a|b) if a|b else None
def indices(info):return {lang:set(map(tuple,row['indicies'])) for lang,row in info.items()}
def main():
    p=argparse.ArgumentParser();p.add_argument('--root',required=True);p.add_argument('--source',required=True);p.add_argument('--setup',required=True)
    p.add_argument('--mode-roots',default='{}')
    a=p.parse_args();root=Path(a.root);start=time.time();torch.set_num_threads(4)
    sys.path.insert(0,a.source);source=importlib.import_module('identify');const=importlib.import_module('const')
    setup=json.loads(Path(a.setup).read_text());alias_names={r['alias']:const.lang_choices_to_qualified_name[r['alias']] for r in setup['languages']}
    ordered=sorted(alias_names,key=alias_names.get);names=[alias_names[k] for k in ordered]
    arrays={};reference={};parity=[]
    mode_roots={k:Path(v) for k,v in json.loads(a.mode_roots).items()}
    for mode in ['native','ascii','diacritics']:
        mode_root=mode_roots.get(mode,root/mode)
        run=json.loads((mode_root/'run.json').read_text());assert run['returncodes']==[0,0,0],run
        audit=json.loads((mode_root/'sentence_counts/parity.json').read_text())
        assert len(audit['languages'])==11 and all(r['different_counts']==0 for r in audit['languages'])
        suffix='' if mode=='native' else '_romanized'
        ref=torch.load(mode_root/'specific'/('lape_neuron'+suffix+'.pt'),weights_only=False)
        assert ref['sorted_lang']==names
        reference[mode]=indices(ref['features_info'])
        arrays[mode]=[np.load(mode_root/'sentence_counts'/(lang+'_probabilities.npy'),mmap_mode='r') for lang in ordered]
    distributions=[]
    with (root/'bootstrap_selector.log').open('w') as log:
        for b in range(51):
            sets={}
            for mode in arrays:
                probs=torch.from_numpy(np.stack([v[b] for v in arrays[mode]],axis=-1))
                zeros=torch.zeros(probs.shape[:2]);den=torch.ones(len(names),dtype=torch.int64)
                with contextlib.redirect_stdout(log):
                    info=source.lape(probs,den,zeros,zeros,zeros,names)[-1]
                sets[mode]=indices(info)
                if b==0:
                    same=sets[mode]==reference[mode];parity.append({'mode':mode,'selector_point_exactly_equal':same})
                    assert same,(mode,'selector point mismatch')
            for mode in ['ascii','diacritics']:
                for lang in names:
                    for comparison in ['native','english']:
                        other=sets['native'][lang if comparison=='native' else alias_names['en']]
                        distributions.append({'bootstrap':b,'variant':mode,'language':lang,'comparison':comparison,
                            'jaccard':jaccard(sets[mode][lang],other),'roman_units':len(sets[mode][lang]),'comparison_units':len(other)})
            if b%10==0:print('bootstrap',b,flush=True)
    summary=[]
    for r in [r for r in distributions if r['bootstrap']==0]:
        values=[s['jaccard'] for s in distributions if s['bootstrap'] and all(s[k]==r[k] for k in ['variant','language','comparison'])]
        valid=[x for x in values if x is not None]
        lo,hi=np.quantile(valid,[.025,.975]) if len(valid)==50 else (None,None)
        summary.append({**r,'lower':None if lo is None else float(lo),'upper':None if hi is None else float(hi),'bootstrap_resamples':50,'valid_resamples':len(valid)})
    (root/'overlaps.json').write_text(json.dumps(summary,indent=2))
    (root/'bootstrap_overlaps.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in distributions))
    (root/'analysis_audit.json').write_text(json.dumps({'selector_parity':parity,'seconds':time.time()-start,'sentence_seed':20260929,'paired_across_languages_and_variants':True,'mode_roots':{m:str(mode_roots.get(m,root/m)) for m in arrays}},indent=2))
    print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
