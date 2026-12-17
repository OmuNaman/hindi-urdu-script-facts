"""Apply the frozen rule once; all other contrasts are explicitly secondary."""
from pathlib import Path
import gzip,json
import numpy as np
import pandas as pd
from src.causal_design_v4 import bootstrap_mean,holm,overall_decision
ROOT=Path(__file__).parent;OUT=ROOT/'../../outputs/revision-v4';TAB=OUT/'tables';TAB.mkdir(parents=True,exist_ok=True)

def read(path):return [json.loads(x) for x in path.read_text(encoding='utf-8').splitlines()]
def effect(x,**meta):return {**meta,**bootstrap_mean(np.asarray(x,dtype=float))}
def weights(n):
    ix=np.random.default_rng(20261003).integers(0,n,size=(2000,n))
    return np.stack([np.bincount(i,minlength=n) for i in ix])/n
def curve_rows(values,meta):
    # [facts,layers] with a fixed eligible cohort for this target and metric.
    if not len(values):return []
    mean=values.mean(0);bs=weights(len(values))@values;lo,hi=np.quantile(bs,[.025,.975],axis=0)
    return [{**meta,'layer':l,'depth':l/(values.shape[1]-1),'n':len(values),
             'mean':float(mean[l]),'lo':float(lo[l]),'hi':float(hi[l])} for l in range(values.shape[1])]

def slope(x,y,relations,adjusted):
    x=np.asarray(x);y=np.asarray(y)
    if len(x)<3 or np.std(x)==0:return dict(n=len(x),slope=None,lo=None,hi=None)
    cov=[np.ones(len(x)),x]
    if adjusted:
        for r in sorted(set(relations))[1:]:cov.append(np.array(relations)==r)
    X=np.column_stack(cov).astype(float);est=np.linalg.lstsq(X,y,rcond=None)[0][1]
    rng=np.random.default_rng(20261003);bs=[]
    for _ in range(2000):
        ix=rng.integers(0,len(x),len(x));bs.append(np.linalg.lstsq(X[ix],y[ix],rcond=None)[0][1])
    low,high=np.quantile(bs,[.025,.975]);return dict(n=len(x),slope=float(est),lo=float(low),hi=float(high))

def main():
    tests=[];secondary=[];curves=[];rescue=[];strata=[];regression=[];denominators=[];allper=[];ceilings=[]
    cohort={r['item_id']:r for r in read(ROOT/'data/revision-v4/subject_facts.jsonl') if r['variant']=='roman'}
    quality_path=ROOT/'results/quality-v4/tool_quality.jsonl'
    quality={r['item_id']:r['hutrans_consensus'] for r in read(quality_path)} if quality_path.exists() else {}
    if not quality:raise RuntimeError('Wait for the prespecified tool-quality data before producing the final stratified analysis')
    for spec in json.loads((ROOT/'configs/models.json').read_text()):
        model=spec['id'].replace('/','--');folder=ROOT/'results/causal-v4'/model
        run=json.loads((folder/'run.json').read_text()); assert not run['smoke']
        base=pd.DataFrame(read(folder/'baselines.jsonl'));ids=sorted(base.item_id.unique());n=len(ids);L=run['layers'];win=run['window_layers_zero_based']
        with gzip.open(folder/'patches.jsonl.gz','rt',encoding='utf-8') as f:patch=pd.DataFrame(json.loads(line) for line in f)
        b={v:base[base.target_script==v].set_index('item_id').loc[ids] for v in ['deva','roman','urdu']}
        matrices={};accuracy={};metadata={}
        for (target,recipient,control,source),g in patch.groupby(['target_script','recipient','control','source_script']):
            name=control if control!='cross_script' else source
            key=(target,recipient,name)
            matrices[key]=g.pivot(index='item_id',columns='layer',values='patched_margin').reindex(index=ids).to_numpy()
            accuracy[key]=g.pivot(index='item_id',columns='layer',values='correct').reindex(index=ids).to_numpy(dtype=float)
            metadata[key]=g
        control=(matrices['deva','corrupt','same_script']-matrices['deva','corrupt','unrelated'])[:,win].mean(1)
        ctl=effect(control);control_pass=ctl['mean']>0 and ctl['lower_one_sided']>0
        targets={};gains={}
        for v in ['roman','urdu']:
            gains[v]=(matrices[v,'corrupt','deva']-matrices[v,'corrupt','same_script'])[:,win].mean(1)
            targets[v]=effect(gains[v])
        adjusted=holm([targets[v]['p'] for v in ['roman','urdu']])
        record={'model':model,'n':n,'control_pass':bool(control_pass),
            **{'control_'+k:v for k,v in ctl.items()}}
        for v,p in zip(['roman','urdu'],adjusted):
            record.update({v+'_'+k:value for k,value in targets[v].items()})
            record[v+'_holm_p']=float(p);record[v+'_primary_pass']=bool(p<.05)
            record[v+'_confirmed']=bool(control_pass and p<.05)
        direction=gains['roman']-(matrices['deva','corrupt','roman']-matrices['deva','corrupt','same_script'])[:,win].mean(1)
        direction_result=effect(direction)
        record.update({'direction_'+k:value for k,value in direction_result.items()})
        record['direction_secondary_positive']=bool(direction_result['mean']>0 and direction_result['lower_one_sided']>0)
        secondary.append(dict(model=model,target='direction',metric='raw_margin',threshold=None,**direction_result))
        forward_gain=gains['roman']
        reverse_gain=(matrices['deva','corrupt','roman']-matrices['deva','corrupt','same_script'])[:,win].mean(1)
        dr=(b['roman'].clean_margin-b['roman'].corrupt_margin).to_numpy()
        dd=(b['deva'].clean_margin-b['deva'].corrupt_margin).to_numpy()
        for threshold in [.5,.05]:
            ok=(dr>threshold)&(dd>threshold)
            secondary.append(effect(forward_gain[ok]/dr[ok]-reverse_gain[ok]/dd[ok],model=model,target='direction',metric='net_recovery',threshold=threshold))
        tests.append(record)
        for v in ['deva','roman','urdu']:
            clean=b[v].clean_margin.to_numpy();corrupt=b[v].corrupt_margin.to_numpy();D=clean-corrupt
            for threshold in [.5,.05]:
                eligible=D>threshold
                denominators.append({'model':model,'target':v,'threshold':threshold,'n_selected':n,
                    'n_eligible':int(eligible.sum()),'minimum':float(D.min()),'median':float(np.median(D)),
                    'maximum':float(D.max()),'negative_or_zero':int((D<=0).sum())})
                netctl=(matrices[v,'corrupt','same_script']-matrices[v,'corrupt','unrelated'])[:,win].mean(1)
                secondary.append(effect(netctl[eligible]/D[eligible],model=model,target=v,metric='same_minus_unrelated_net',threshold=threshold))
                if v!='deva':secondary.append(effect(gains[v][eligible]/D[eligible],model=model,target=v,metric='deva_minus_same_net',threshold=threshold))
            for (target,recipient,donor),matrix in matrices.items():
                if target!=v or recipient!='corrupt':continue
                curves+=curve_rows(matrix,dict(model=model,target=v,donor=donor,metric='raw_margin',threshold=None))
                curves+=curve_rows(matrix-corrupt[:,None],dict(model=model,target=v,donor=donor,metric='raw_change',threshold=None))
                for threshold in [.5,.05]:
                    eligible=D>threshold
                    net=(matrix-matrices[v,'corrupt','unrelated'])[eligible]/D[eligible,None]
                    curves+=curve_rows(net,dict(model=model,target=v,donor=donor,metric='net_recovery',threshold=threshold))
            whole=matrices[v,'corrupt','whole_same'];unrelated=matrices[v,'corrupt','unrelated']
            gm=metadata[v,'corrupt','whole_same'];equal=gm[gm.layer==0].set_index('item_id').loc[ids]
            eq=(equal.donor_subject_tokens==equal.recipient_subject_tokens).to_numpy()
            for subset,keep in [('all',np.ones(n,bool)),('equal_token_count',eq)]:
                ceilings.append(effect((whole-unrelated)[keep][:,win].mean(1),model=model,target=v,subset=subset,metric='raw_margin_minus_unrelated',threshold=None))
                for threshold in [.5,.05]:
                    ok=keep&(D>threshold)
                    ceilings.append(effect(((whole-unrelated)[ok][:,win]/D[ok,None]).mean(1),model=model,target=v,subset=subset,metric='net_recovery',threshold=threshold))
            if v=='deva':continue
            clean_correct=np.array([np.argmax(s)==g for s,g in zip(b[v].clean_logits,b[v].answer_index)])
            deva_correct=np.array([np.argmax(s)==g for s,g in zip(b['deva'].clean_logits,b['deva'].answer_index)])
            gapset=~clean_correct&deva_correct
            for donor in ['deva','same_script','unrelated']:
                # Clean-recipient matrices contain only window layers, in sorted order.
                resc=accuracy[v,'clean',donor].mean(1)
                rescue.append(effect(resc[gapset],model=model,target=v,donor=donor,recipient='clean',metric='rescue_rate',eligible=int(gapset.sum())))
                corr=accuracy[v,'corrupt',donor][:,win].mean(1)
                rescue.append(effect(corr[gapset],model=model,target=v,donor=donor,recipient='corrupt',metric='rescue_rate',eligible=int(gapset.sum())))
                rescue.append(effect(resc-clean_correct,model=model,target=v,donor=donor,recipient='clean',metric='accuracy_change',eligible=n))
                num=resc-clean_correct;den=deva_correct.astype(float)-clean_correct;w=weights(n);bd=w@den;bn=w@num
                good=np.isfinite(bd)&(bd!=0)&(np.sign(bd)==np.sign(den.mean()))
                ratio=num.mean()/den.mean() if den.mean()!=0 else None
                ci=np.quantile(bn[good]/bd[good],[.025,.975]) if good.any() else [None,None]
                rescue.append(dict(model=model,target=v,donor=donor,recipient='clean',metric='accuracy_gap_share_closed',n=n,
                    mean=ratio,lo=ci[0],hi=ci[1],stable=bool(good.mean()>=.95),valid_fraction=float(good.mean())))
            flag=np.array([cohort[i]['question_attestation']['fully_attested'] if v=='roman' else quality[i] for i in ids])
            label='fully_attested' if v=='roman' else 'hutrans_tool_agreement'
            for status in [True,False]:strata.append(effect(gains[v][flag==status],model=model,target=v,stratum=label,value=status))
            if flag.any() and (~flag).any():
                rng=np.random.default_rng(20261003);diff=[]
                for _ in range(2000):
                    ix=rng.integers(0,n,n);f=flag[ix];gg=gains[v][ix]
                    if f.any() and (~f).any():diff.append(gg[f].mean()-gg[~f].mean())
                ci=np.quantile(diff,[.025,.975]);strata.append(dict(model=model,target=v,stratum=label,value='true_minus_false',n=n,
                    mean=float(gains[v][flag].mean()-gains[v][~flag].mean()),lo=float(ci[0]),hi=float(ci[1])))
            strength=b['deva'].clean_margin.to_numpy()-clean
            relations=b[v].relation.to_numpy()
            for adjusted_rel in [False,True]:
                regression.append(dict(model=model,target=v,cohort='fresh',outcome='raw_margin_gain',relation_adjusted=adjusted_rel,
                                       **slope(strength,gains[v],relations,adjusted_rel)))
                for threshold in [.5,.05]:
                    ok=D>threshold
                    regression.append(dict(model=model,target=v,cohort='fresh',outcome='net_recovery_gain',threshold=threshold,
                        relation_adjusted=adjusted_rel,**slope(strength[ok],gains[v][ok]/D[ok],relations[ok],adjusted_rel)))
            for j,i in enumerate(ids):allper.append(dict(model=model,target=v,item_id=i,relation=relations[j],raw_gain=float(gains[v][j]),
                clean_strength_difference=float(strength[j]),denominator=float(D[j]),quality_stratum=bool(flag[j]),
                rescue_eligible=bool(gapset[j])))
        print('causal analysis',model,record['control_pass'],record['roman_confirmed'],record['urdu_confirmed'],flush=True)
    df=pd.DataFrame(tests)
    cross=holm([r[v+'_p'] for r in tests for v in ['roman','urdu']]).reshape(5,2)
    df['roman_holm10_p']=cross[:,0];df['urdu_holm10_p']=cross[:,1]
    decision={'primary':overall_decision(df.roman_confirmed,df.urdu_confirmed),
        'roman_confirmed_models':int(df.roman_confirmed.sum()),'urdu_confirmed_models':int(df.urdu_confirmed.sum()),
        'passing_controls':int(df.control_pass.sum()),'model_rule':'4 of 5, including Sarvam',
        'sensitivity_3_of_4':overall_decision(df[~df.model.str.contains('sarvam')].roman_confirmed,
            df[~df.model.str.contains('sarvam')].urdu_confirmed,3),
        'prereg_commit':json.loads((ROOT/'configs/causal_v4_cohort_manifest.json').read_text())['prereg_commit']}
    for name,rows in [('causal_primary_decision',df),('causal_secondary',secondary),('causal_curves',curves),
        ('causal_rescue',rescue),('causal_rendering_strata',strata),('causal_donor_strength',regression),
        ('causal_denominators',denominators),('causal_per_fact',allper),('causal_whole_span_ceiling',ceilings)]:
        pd.DataFrame(rows).to_csv(TAB/(name+'.csv'),index=False)
    (OUT/'causal_decision.json').write_text(json.dumps(decision,indent=2));print(json.dumps(decision))

if __name__=='__main__':main()
