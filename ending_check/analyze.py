"""Prespecified descriptive ending-check analysis; all outputs stay separate."""
from pathlib import Path
import argparse
import csv
import gzip
import hashlib
import json
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.causal_design_v4 import bootstrap_mean, holm


def read(path):
    with (gzip.open(path,'rt',encoding='utf8') if str(path).endswith('.gz') else Path(path).open(encoding='utf8')) as f:
        return [json.loads(x) for x in f]


def write(path, rows):
    fields=list(dict.fromkeys(k for r in rows for k in r))
    with path.open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)


def canonical_check(estimate, canonical, prefix=''):
    """Check, never replace, previously published frozen summary cells."""
    result={k:float(estimate[k])-float(canonical[prefix+k]) for k in ['mean','lo','hi','p']}
    return {'passes':all(abs(v)<=1e-12 for v in result.values()),'differences':result}


def matrix(rows, ids, win, target, recipient, donor, value):
    lookup={}
    for r in rows:
        d=r.get('donor') or (r['source_script'] if r['control']=='cross_script' else r['control'])
        if r['target_script']==target and r['recipient']==recipient and d==donor and r['layer'] in win:
            key=(r['item_id'],r['layer']);assert key not in lookup
            lookup[key]=r[value]
    assert len(lookup)==len(ids)*len(win)
    return np.asarray([[lookup[i,l] for l in win] for i in ids],dtype=float)


def accuracy_summary(base, patched):
    """Average each fact's per-layer indicators before every contrast/bootstrap."""
    base=np.asarray(base,dtype=float);p=np.asarray(patched,dtype=float)
    assert p.ndim==2 and len(base)==len(p)
    per=p.mean(1)
    return {'before':base.mean(),'after':per.mean(),
            'net':per-base,'harm_all':base*(1-per),'rescue_all':(1-base)*per,
            'harm_conditional':(1-per)[base==1], 'rescue_conditional':per[base==0]}


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--run',required=True)
    args=parser.parse_args();run=(ROOT/args.run).resolve()
    assert run.is_relative_to((ROOT/'ending_check/results').resolve())
    out=ROOT/'ending_check/analysis'/run.name;out.mkdir(parents=True,exist_ok=False)
    primary=[];accuracy=[];rendering=[];paired=[];perfacts=[];source_hashes={};failed=[];canonical_audit=[]
    def use(p):
        source_hashes[str(p.relative_to(ROOT))]=hashlib.sha256(p.read_bytes()).hexdigest();return p
    def estimate(values,**meta):return {**meta,**bootstrap_mean(np.asarray(values,dtype=float))}
    specs=json.loads((ROOT/'configs/models.json').read_text())
    with use(ROOT/'reports/revision-v6/tables/causal_primary_with_ceiling.csv').open(encoding='utf8') as f:
        canonical_primary={r['model']:r for r in csv.DictReader(f)}
    with use(ROOT/'reports/revision-v6/tables/net_accuracy_effect.csv').open(encoding='utf8') as f:
        canonical_accuracy={(r['model'],r['target'],r['donor'],r['metric']):r for r in csv.DictReader(f)}
    def verify_original(estimated,reference,label,prefix=''):
        result={'comparison':label,**canonical_check(estimated,reference,prefix)}
        canonical_audit.append(result)
        (out/'original_summary_parity.json').write_text(json.dumps(canonical_audit,indent=2))
        if not result['passes']:raise RuntimeError('Original analysis differs from canonical frozen summary; investigate without replacement: '+label)
    for spec in specs:
        slug=spec['id'].replace('/','--');folder=run/slug
        status=json.loads(use(folder/'return.json').read_text())
        if status.get('status')!='complete':failed.append(status);continue
        summary=json.loads(use(folder/'run.json').read_text());win=summary['window_layers_zero_based']
        baseline=read(use(folder/'baselines.jsonl'));pnew=read(use(folder/'patches.jsonl.gz'))
        prior=ROOT/'results/causal-v4'/slug
        oldbase=read(use(prior/'baselines.jsonl'));pold=read(use(prior/'patches.jsonl.gz'))
        ids=sorted(r['item_id'] for r in oldbase if r['target_script']=='deva');assert len(ids)==250
        bnew={(r['condition'],r['target_script'],r['item_id']):r for r in baseline}
        bold={(r['target_script'],r['item_id']):r for r in oldbase}
        def correct(condition,target):
            return np.array([np.argmax(bnew[condition,target,i]['clean_logits'])==bnew[condition,target,i]['answer_index'] for i in ids],dtype=float)
        devacorrect=correct('corrected','deva')
        allgains={};controls={}
        for name,patch in [('original',pold),('corrected',pnew)]:
            controls[name]=(matrix(patch,ids,win,'deva','corrupt','same_script','patched_margin')-
                            matrix(patch,ids,win,'deva','corrupt','unrelated','patched_margin')).mean(1)
            ctl=estimate(controls[name]);gains={}
            if name=='original':verify_original(ctl,canonical_primary[slug],slug+':control','control_')
            for target in ['roman','urdu']:
                gains[target]=(matrix(patch,ids,win,target,'corrupt','deva','patched_margin')-
                               matrix(patch,ids,win,target,'corrupt','same_script','patched_margin')).mean(1)
            tests=[estimate(gains[t]) for t in ['roman','urdu']];adj=holm([x['p'] for x in tests])
            for target,test,hp in zip(['roman','urdu'],tests,adj):
                if name=='original':verify_original(test,canonical_primary[slug],slug+':'+target,target+'_')
                primary.append({'model':slug,'condition':name,'target':target,'analysis_status':'post_hoc_robustness',
                                **test, 'holm_p_within_model':float(hp),
                                'positive_control_mean':ctl['mean'],'positive_control_lower_one_sided':ctl['lower_one_sided'],
                                'control_pass':ctl['mean']>0 and ctl['lower_one_sided']>0,
                                'passes_original_rule_descriptive':ctl['mean']>0 and ctl['lower_one_sided']>0 and hp<.05})
            allgains[name]=gains
            for target in ['roman','urdu']:
                before=correct(name,target)
                for donor in ['same_script','deva','unrelated']:
                    aa=matrix(patch,ids,win,target,'clean',donor,'correct')
                    ss=accuracy_summary(before,aa)
                    for metric in ['net','harm_all','rescue_all','harm_conditional','rescue_conditional']:
                        result=estimate(ss[metric],model=slug,condition=name,target=target,donor=donor,
                                        metric=metric,baseline_accuracy=float(ss['before']),patched_accuracy=float(ss['after']))
                        if name=='original' and metric in ['net','harm_conditional','rescue_conditional']:
                            key={'net':'net_accuracy_change','harm_conditional':'harm_already_correct','rescue_conditional':'rescue_all_wrong'}[metric]
                            verify_original(result,canonical_accuracy[slug,target,donor,key],slug+':'+target+':'+donor+':'+key)
                        accuracy.append(result)
                    eligible=(before==0)&(devacorrect==1)
                    accuracy.append(estimate(aa.mean(1)[eligible],model=slug,condition=name,target=target,donor=donor,
                                             metric='deva_right_target_wrong_rescue',baseline_accuracy=float(ss['before']),patched_accuracy=float(ss['after'])))
                    for j,i in enumerate(ids):
                        perfacts.append({'model':slug,'item_id':i,'condition':name,'target':target,'donor':donor,
                                         'clean_before_correct':float(before[j]),'clean_after_window_correct':float(aa[j].mean()),
                                         'accuracy_change':float(ss['net'][j]),'primary_margin_gain':float(gains[target][j])})
        for target in ['roman','urdu']:
            paired.append(estimate(allgains['corrected'][target]-allgains['original'][target],model=slug,target=target,
                                   metric='corrected_minus_original_primary_margin_gain'))
            before_old=correct('original',target);before_new=correct('corrected',target)
            paired.append(estimate(before_new-before_old,model=slug,target=target,metric='ending_correction_baseline_accuracy_change'))
            for donor in ['same_script','deva','unrelated']:
                olda=matrix(pold,ids,win,target,'clean',donor,'correct').mean(1)-before_old
                newa=matrix(pnew,ids,win,target,'clean',donor,'correct').mean(1)-before_new
                paired.append(estimate(newa-olda,model=slug,target=target,donor=donor,metric='corrected_minus_original_net_accuracy_gain'))
        # Same fresh facts: whole-question uroman is newly evaluated here.
        cases={'native':correct('original','deva'),'word_composed_original':correct('original','roman'),
               'word_composed_corrected':correct('corrected','roman'),'uroman':correct('uroman','uroman')}
        for condition,values in cases.items():
            rendering.append(estimate(values,model=slug,condition=condition,metric='accuracy'))
        for condition in ['word_composed_original','word_composed_corrected']:
            rendering.append(estimate(cases[condition]-cases['uroman'],model=slug,condition=condition,metric='accuracy_minus_uroman'))
    for name,rows in [('primary',primary),('accuracy',accuracy),('rendering',rendering),('paired_changes',paired),('per_fact',perfacts)]:
        if rows:write(out/(name+'.csv'),rows)
    (out/'manifest.json').write_text(json.dumps({'analysis_status':'post_hoc_robustness',
        'bootstrap_seed':20261003,'resamples':2000,'source_hashes':source_hashes,'failed_models':failed,
        'complete_models':len(specs)-len(failed),'no_new_confirmatory_claim':True},indent=2))
    print(json.dumps({'complete_models':len(specs)-len(failed),'failed_models':len(failed),'out':str(out)}))


if __name__=='__main__':main()
