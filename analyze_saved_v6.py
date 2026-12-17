"""Rendering quality, ceiling shares, full-cohort accuracy and paraphrase reanalysis."""
from pathlib import Path
from collections import Counter, defaultdict
import argparse, gzip, json, unicodedata
import numpy as np
import pandas as pd
import regex
from src.causal_design_v4 import bootstrap_mean
from analyze_geometry_v3 import summarize

ROOT=Path(__file__).resolve().parent
OUT=(ROOT/'../../outputs/revision-v6').resolve(); TAB=OUT/'tables'

def read(p):return [json.loads(s) for s in p.read_text(encoding='utf-8').splitlines()]
def save(name, rows):
    TAB.mkdir(parents=True,exist_ok=True);pd.DataFrame(rows).to_csv(TAB/(name+'.csv'),index=False)

def adjusted_slope(x,y,relations):
    x=np.asarray(x,float);y=np.asarray(y,float)
    X=np.column_stack([np.ones(len(x)),x]+[(np.asarray(relations)==r).astype(float) for r in sorted(set(relations))[1:]])
    rank=np.linalg.matrix_rank(X);assert rank==X.shape[1]
    point=np.linalg.lstsq(X,y,rcond=None)[0][1];rng=np.random.default_rng(20261003);bs=[];singular=0
    for _ in range(2000):
        ix=rng.integers(0,len(x),len(x));singular+=int(np.linalg.matrix_rank(X[ix])<X.shape[1])
        bs.append(np.linalg.lstsq(X[ix],y[ix],rcond=None)[0][1])
    lo,hi=np.quantile(bs,[.025,.975])
    return {'n':len(x),'slope':point,'lo':lo,'hi':hi,'x_min':x.min(),'x_max':x.max(),
            'relation_adjusted':True,'resamples':2000,'rank_deficient_resamples':singular}

def causal_saved():
    facts={r['item_id']:r for r in read(ROOT/'data/revision-v4/subject_facts.jsonl') if r['variant']=='roman'}
    quality={r['item_id']:r for r in read(ROOT/'results/quality-v4/tool_quality.jsonl')}
    oldper=pd.read_csv(ROOT/'reports/revision-v4/tables/causal_per_fact.csv').set_index(['model','target','item_id'])
    details=[];net=[];ceilings=[];slopes=[]
    for spec in json.loads((ROOT/'configs/models.json').read_text()):
        model=spec['id'].replace('/','--');folder=ROOT/'results/causal-v4'/model
        run=json.loads((folder/'run.json').read_text());win=run['window_layers_zero_based'];nwin=len(win)
        base={(r['item_id'],r['target_script']):r for r in read(folder/'baselines.jsonl')}
        sums=defaultdict(lambda:np.zeros(3,float))
        with gzip.open(folder/'patches.jsonl.gz','rt',encoding='utf-8') as f:
            for line in f:
                r=json.loads(line)
                if r['target_script'] not in ['roman','urdu'] or r['layer'] not in win:continue
                donor=r['source_script'] if r['control']=='cross_script' else r['control']
                if donor not in ['same_script','unrelated','deva','whole_same']:continue
                sums[r['item_id'],r['target_script'],r['recipient'],donor]+=np.array([r['patched_margin'],int(r['correct']),1.])
        for target in ['roman','urdu']:
            group=[]
            for ident in sorted(facts):
                b=base[ident,target];d=base[ident,'deva'];r={'model':model,'target':target,'item_id':ident,'relation':b['relation']}
                r['clean_correct']=int(np.argmax(b['clean_logits'])==b['answer_index'])
                r['deva_clean_correct']=int(np.argmax(d['clean_logits'])==d['answer_index'])
                for recipient,donors in [('corrupt',['same_script','unrelated','deva','whole_same']),('clean',['same_script','unrelated','deva'])]:
                    for donor in donors:
                        value=sums[ident,target,recipient,donor];assert value[2]==nwin,(model,target,ident,recipient,donor,value)
                        r[f'margin_{recipient}_{donor}']=value[0]/nwin;r[f'accuracy_{recipient}_{donor}']=value[1]/nwin
                r['raw_gain']=r['margin_corrupt_deva']-r['margin_corrupt_same_script']
                assert np.isclose(r['raw_gain'],oldper.loc[(model,target,ident),'raw_gain'],atol=1e-12,rtol=0)
                r['whole_span_effect']=r['margin_corrupt_whole_same']-r['margin_corrupt_unrelated']
                att=facts[ident]['question_attestation'];r['attested_share']=att['known']/att['total']
                for pair,value in quality[ident]['tool_agreement'].items():r['cer_'+pair]=value['symmetric_cer']
                details.append(r);group.append(r)
            frame=pd.DataFrame(group);assert len(frame)==250
            measures=['attested_share'] if target=='roman' else ['cer_hutrans__indictrans','cer_aksharamukha__hutrans','cer_aksharamukha__indictrans']
            for measure in measures:
                slopes.append({'model':model,'target':target,'quality_measure':measure,'primary_proxy':measure in ['attested_share','cer_hutrans__indictrans'],
                               **adjusted_slope(frame[measure],frame.raw_gain,frame.relation)})
            gain=frame.raw_gain.to_numpy();den=frame.whole_span_effect.to_numpy();rng=np.random.default_rng(20261003)
            ix=rng.integers(0,len(frame),size=(2000,len(frame)));bd=den[ix].mean(1);bg=gain[ix].mean(1)
            valid=(bd!=0)&(np.sign(bd)==np.sign(den.mean()));stable=bool(valid.mean()>=.95)
            lo,hi=np.quantile(bg[valid]/bd[valid],[.025,.975]) if stable else [np.nan,np.nan]
            ceilings.append({'model':model,'target':target,'n':len(frame),'mean_gain':gain.mean(),'mean_whole_span_effect':den.mean(),
                             'gain_share_of_ceiling':gain.mean()/den.mean(),'lo':lo,'hi':hi,'stable':stable,'valid_resamples':int(valid.sum())})
            clean=frame.clean_correct.to_numpy()
            for donor in ['same_script','deva','unrelated']:
                accuracy=frame['accuracy_clean_'+donor].to_numpy()
                for metric,values in [('net_accuracy_change',accuracy-clean),('rescue_all_wrong',accuracy[clean==0]),('harm_already_correct',1-accuracy[clean==1])]:
                    net.append({'model':model,'target':target,'donor':donor,'metric':metric,'all_fact_n':len(frame),
                                'baseline_accuracy':clean.mean(),'patched_accuracy_window_mean':accuracy.mean(),**bootstrap_mean(values)})
        print('saved causal reanalysis',model,flush=True)
    save('causal_saved_fact_values',details);save('rendering_quality_slopes',slopes);save('gain_share_of_ceiling',ceilings);save('net_accuracy_effect',net)
    primary=pd.read_csv(ROOT/'reports/revision-v4/tables/causal_primary_decision.csv')
    for target in ['roman','urdu']:
        c=pd.DataFrame(ceilings);c=c[c.target==target].set_index('model')
        for col in ['gain_share_of_ceiling','lo','hi','stable']:
            primary[target+'_ceiling_'+col]=primary.model.map(c[col])
    save('causal_primary_with_ceiling',primary)

def tokens(text):
    return Counter(regex.findall(r'[\p{L}\p{N}][\p{L}\p{M}\p{N}]*',unicodedata.normalize('NFC',text).casefold()))

def dice(a,b):
    a,b=tokens(a),tokens(b);den=sum(a.values())+sum(b.values())
    return 2*sum((a&b).values())/den if den else 1.

def paraphrases():
    pairs=read(ROOT/'data/revision-v2/paraphrases.jsonl');meta=[];summaries=[];retrieval=[]
    # Critic acceptance is copied from saved retrieval inputs, avoiding changed inclusion rules.
    first=read(ROOT/'results/retrieval-v4/Qwen--Qwen3-8B/paraphrase_retrieval.jsonl')
    accepted={r['item_id'] for r in first if r['critic_accepted']}
    for lang in ['hi','ur']:
        rows=[{'item_id':r['item_id'],'language':lang,'overlap_dice':dice(r['original'],r['text'])} for r in pairs if r['source_language']==lang and r['item_id'] in accepted]
        rows=sorted(rows,key=lambda r:(r['overlap_dice'],r['item_id']));cut=len(rows)//2
        for i,row in enumerate(rows):row['low_overlap']=i<cut
        meta+=rows;values=np.array([r['overlap_dice'] for r in rows])
        summaries.append({'language':lang,'n':len(rows),'low_overlap_n':cut,'min':values.min(),'q25':np.quantile(values,.25),
                          'median':np.median(values),'q75':np.quantile(values,.75),'max':values.max(),'mean':values.mean(),
                          'low_half_max':rows[cut-1]['overlap_dice'],'high_half_min':rows[cut]['overlap_dice']})
    selected={(lang,subset):{r['item_id'] for r in meta if r['language']==lang and (subset=='all_accepted' or r['low_overlap'])} for lang in ['hi','ur'] for subset in ['all_accepted','low_overlap_half']}
    for spec in json.loads((ROOT/'configs/models.json').read_text()):
        model=spec['id'].replace('/','--');pdf=pd.DataFrame(read(ROOT/'results/retrieval-v4'/model/'paraphrase_retrieval.jsonl'))
        old=np.load(ROOT/'results/geometry-v3'/model/'natural_metrics.npz')
        for lang,native in [('hi','deva'),('ur','urdu')]:
            key=lang+'__'+native+'-roman'
            for transform in ['raw','both6']:
                layer=int(old[key+'__'+transform+'__calibration'][:,:,:,0].mean((1,2)).argmax())
                p=pdf[(pdf.language==lang)&(pdf.layer==layer)&(pdf['transform']==transform)&pdf.critic_accepted]
                for subset in ['all_accepted','low_overlap_half']:
                    for condition,g in p[p.item_id.isin(selected[lang,subset])].groupby('condition'):
                        g=g.sort_values('item_id');assert len(g)==len(selected[lang,subset])
                        m,lo,hi,n=summarize(g[['r1','mrr','margin']].to_numpy(),g.item_id.tolist())
                        for j,metric in enumerate(['r1','mrr','margin']):
                            retrieval.append({'model':model,'language':lang,'transform':transform,'layer':layer,'subset':subset,
                                'condition':condition,'metric':metric,'n':len(g),'article_clusters':n,'candidates':int(g.candidates.iloc[0]),
                                'mean':m[j],'lo':lo[j],'hi':hi[j]})
        print('saved paraphrase reanalysis',model,flush=True)
    save('paraphrase_word_overlap',meta);save('paraphrase_overlap_distribution',summaries);save('low_overlap_paraphrase_retrieval',retrieval)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--part',choices=['causal','paraphrase','all'],default='all');a=p.parse_args()
    if a.part in ['causal','all']:causal_saved()
    if a.part in ['paraphrase','all']:paraphrases()
