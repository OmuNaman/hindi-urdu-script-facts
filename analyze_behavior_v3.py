"""Paired source/script, rendering, noise, and automatic quality summaries."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
from scipy.special import expit
ROOT=Path(__file__).parent;OUT=ROOT/'../../outputs/revision-v3/tables';OUT.mkdir(parents=True,exist_ok=True)
def read(p):return [json.loads(l) for l in p.read_text(encoding='utf-8').splitlines()]
def boot(values,groups,B=2000):
 values=np.asarray(values,dtype=float);groups=np.array(groups);u,inv=np.unique(groups,return_inverse=True)
 w=np.random.default_rng(20261001).multinomial(len(u),np.ones(len(u))/len(u),size=B)[:,inv].astype(float);w/=w.sum(1,keepdims=True)
 b=w@values;lo,hi=np.quantile(b,[.025,.975],axis=0)
 p=np.minimum(1,2*np.minimum((np.sum(b<=0,axis=0)+1)/(B+1),(np.sum(b>=0,axis=0)+1)/(B+1)))
 return np.mean(values,axis=0),lo,hi,p
def row(values,groups,**meta):
 m,l,h,p=boot(values,groups);return dict(meta,n=len(values),clusters=len(set(groups)),estimate=float(m),low=float(l),high=float(h),p=float(p))
def holm(values):
 values=np.array(values,float);order=np.argsort(values);out=np.empty(len(values));out[order]=np.minimum(1,np.maximum.accumulate(values[order]*(len(values)-np.arange(len(values)))));return out
def main():
 q=read(ROOT/'results/quality-v3/tool_quality.jsonl');quality={(r['source_language'],r['item_id']):r for r in q}
 cohort=json.loads((ROOT/'data/revision-v3/attested_cohort.json').read_text());att={l:set(v['selected_ids']) for l,v in cohort.items()}
 accuracy=[];render=[];interactions=[];noise=[];mixed=[];frames=[];quality_behavior=[]
 for folder in sorted((ROOT/'results/full-v1').iterdir()):
  if not folder.is_dir():continue
  model=folder.name;old=[r for r in read(folder/'predictions.jsonl') if r['dataset']=='mlama'];fresh=read(ROOT/'results/surface-v3'/model/'predictions.jsonl')
  lookup={(r['item_id'],r['source_language'],r['variant']):r for r in old}
  for r in fresh:
   if r['condition']=='corrected_composition':lookup[r['item_id'],r['source_language'],r['variant']]=r
  all_ids=sorted(set(r['item_id'] for r in old));by_id={r['item_id']:r for r in old}
  both_consensus={i for i in all_ids if all(quality[l,i]['hutrans_consensus'] for l in ['hi','ur'])}
  both_roundtrip={i for i in all_ids if all(quality[l,i]['roundtrip']['exact'] for l in ['hi','ur'])}
  subsets={'all':set(all_ids),'attested_both':att['hi']&att['ur'],'consensus_both':both_consensus,'roundtrip_both':both_roundtrip}
  for subset,allowed in subsets.items():
   for lang,variant in [('hi','deva'),('hi','urdu'),('hi','roman'),('ur','deva'),('ur','urdu'),('ur','roman'),('en','english'),('hi','roman_lexicon_v3'),('ur','roman_lexicon_v3')]:
    rr=[r for (i,l,v),r in lookup.items() if i in allowed and l==lang and v==variant]
    if rr:accuracy.append(row([r['correct'] for r in rr],[r['entity'] for r in rr],model=model,subset=subset,language=lang,variant=variant))
   ids=sorted(allowed)
   if not ids:continue
   # (Hindi-source Deva - Urdu) - (Urdu-source Deva - Urdu), within identical facts.
   val=np.array([[lookup[i,l,v]['correct'] for l,v in [('hi','deva'),('hi','urdu'),('ur','deva'),('ur','urdu')]] for i in ids],float)
   interactions.append(row(val[:,0]-val[:,1]-val[:,2]+val[:,3],[by_id[i]['entity'] for i in ids],model=model,subset=subset,metric='source_by_native_script_difference_in_differences'))
   # Three-script marginal source effects, without claiming randomized register.
   for variant in ['deva','urdu','roman']:
    delta=[int(lookup[i,'hi',variant]['correct'])-int(lookup[i,'ur',variant]['correct']) for i in ids]
    interactions.append(row(delta,[by_id[i]['entity'] for i in ids],model=model,subset=subset,metric='Hindi_minus_Urdu_source',script=variant))
   if len(ids)>=30:
    for i in ids:
     for l in ['hi','ur']:
      for v in ['deva','urdu','roman']:
       r=lookup[i,l,v];frames.append(dict(model=model,subset=subset,item_id=i,entity=r['entity'],relation=r['relation'],source=l,script=v,correct=int(r['correct'])))
  for lang in ['hi','ur']:
   for subset in ['hutrans_consensus','roundtrip_exact','high_vocab_roundtrip']:
    ids=[i for i in all_ids if (quality[lang,i]['hutrans_consensus'] if subset=='hutrans_consensus' else quality[lang,i]['roundtrip']['exact'] if subset=='roundtrip_exact' else quality[lang,i]['target_lexicon_coverage']>=.9 and quality[lang,i]['roundtrip']['cer']<=.05)]
    for variant in ['deva','urdu','roman']:
     rr=[lookup[i,lang,variant] for i in ids]
     if rr:quality_behavior.append(row([r['correct'] for r in rr],[r['entity'] for r in rr],model=model,language=lang,subset=subset,variant=variant,status='automatic_proxy'))
     else:quality_behavior.append(dict(model=model,language=lang,subset=subset,variant=variant,n=0,status='unavailable_empty_subset'))
   for subset,ids in [('all',all_ids),('attested',sorted(att[lang]))]:
    for variant in ['deva','urdu','roman','roman_lexicon_v3']:
     rr=[lookup[i,lang,variant] for i in ids];render.append(row([r['correct'] for r in rr],[r['entity'] for r in rr],model=model,language=lang,subset=subset,variant=variant,metric='accuracy'))
    rr=[lookup[i,lang,'roman_lexicon_v3'] for i in ids];delta=[int(r['correct'])-int(lookup[r['item_id'],lang,'roman']['correct']) for r in rr]
    render.append(row(delta,[r['entity'] for r in rr],model=model,language=lang,subset=subset,variant='word_minus_uroman',metric='difference'))
  for (lang,condition),g in pd.DataFrame([r for r in fresh if r['condition'].startswith('noise_')]).groupby(['source_language','condition']):
   base=np.array([lookup[r.item_id,lang,'deva' if lang=='hi' else 'urdu']['correct'] for r in g.itertuples()],int)
   noise.append(row(g.correct.to_numpy().astype(int)-base,g.entity.tolist(),model=model,language=lang,rate=float(condition.split('_')[1]),metric='accuracy_delta',baseline=base.mean(),noisy=g.correct.mean()))
  nr=pd.DataFrame(read(ROOT/'results/surface-v3'/model/'noise_retrieval.jsonl'))
  for (lang,rate,transform),g in nr.groupby(['language','rate','transform']):
   from analyze_geometry_v3 import cluster
   noise.append(row((g.noisy_r1-g.baseline_r1).to_numpy(),[cluster(i) for i in g.item_id],model=model,language=lang,rate=rate,transform=transform,metric='retrieval_delta',baseline=g.baseline_r1.mean(),noisy=g.noisy_r1.mean()))
  print(model,'behavior summarized',flush=True)
 rf=pd.DataFrame(render);rf['holm_p']=np.nan
 for _,g in rf[rf.metric=='difference'].groupby(['language','subset']):rf.loc[g.index,'holm_p']=holm(g.p)
 for name,df in [('behavior_accuracy',pd.DataFrame(accuracy)),('rendering_comparison',rf),('source_script_interaction',pd.DataFrame(interactions)),('noise_sensitivity',pd.DataFrame(noise)),('mixed_model_input',pd.DataFrame(frames)),('quality_subset_behavior',pd.DataFrame(quality_behavior))]:df.to_csv(OUT/(name+'.csv'),index=False)
 quality_summaries(q)
def quality_summaries(q):
 out=[]
 for direction,g in pd.DataFrame(read(ROOT/'results/quality-v3/lexicon_quality.jsonl')).groupby('direction'):
  for metric in ['exact','cer']:out.append(row(g[metric].to_numpy(),g.roman.tolist(),source=direction,subset='lexicon',metric=metric))
  rng=np.random.default_rng(20261001);idx=rng.integers(len(g),size=(2000,len(g)));v=g.edits.to_numpy()[idx].sum(1)/g.reference_characters.to_numpy()[idx].sum(1)
  out.append(dict(source=direction,subset='lexicon',metric='micro_cer',n=len(g),estimate=g.edits.sum()/g.reference_characters.sum(),low=np.quantile(v,.025),high=np.quantile(v,.975)))
 for (lang,dataset),g in pd.DataFrame(q).groupby(['source_language','dataset']):
  for metric in ['any_consensus','hutrans_consensus','target_lexicon_coverage']:out.append(row(g[metric].to_numpy(),g.item_id.tolist(),source=lang,subset=dataset,metric=metric))
  roundtrip=g[g['roundtrip'].map(lambda v:isinstance(v,dict))]
  if len(roundtrip):
   for metric in ['exact','cer']:out.append(row([r[metric] for r in roundtrip['roundtrip']],roundtrip.item_id.tolist(),source=lang,subset=dataset,metric='roundtrip_'+metric))
  for pair in g.tool_agreement.iloc[0]:
   for metric in ['exact','symmetric_cer']:out.append(row([r[pair][metric] for r in g.tool_agreement],g.item_id.tolist(),source=lang,subset=dataset,metric=pair+'_'+metric))
 pd.DataFrame(out).to_csv(OUT/'automatic_quality.csv',index=False)
 pd.DataFrame(read(ROOT/'data/revision-v3/noise_audit.jsonl')).groupby(['dataset','language','rate']).agg(n=('achieved_rate','size'),mean_achieved_rate=('achieved_rate','mean'),unchanged=('achieved_rate',lambda x:(x==0).sum())).reset_index().to_csv(OUT/'noise_achieved_rates.csv',index=False)
def mixed_models():
 from statsmodels.genmod.bayes_mixed_glm import BinomialBayesMixedGLM
 import patsy
 data=pd.read_csv(OUT/'mixed_model_input.csv');data=data[data.script.isin(['deva','urdu'])];out=[];fixed=[]
 for (model,subset),df in data.groupby(['model','subset']):
  spec=BinomialBayesMixedGLM.from_formula('correct ~ C(source)*C(script)',{'fact':'0+C(item_id)','relation':'0+C(relation)'},df,vcp_p=.5,fe_p=2)
  fit=spec.fit_vb();converged=bool(fit.optim_retvals.get('success',False))
  for name,m,s in zip(spec.exog_names,fit.fe_mean,fit.fe_sd):fixed.append(dict(model=model,subset=subset,term=name,mean=m,sd=s,converged=converged))
  # Integrate random intercept population distribution; mean-field posterior draws.
  rng=np.random.default_rng(20261001);draws=2000;beta=rng.normal(fit.fe_mean,fit.fe_sd,(draws,len(fit.fe_mean)))
  vc=rng.normal(fit.vcp_mean,fit.vcp_sd,(draws,len(fit.vcp_mean)));sd=np.sqrt(np.exp(2*vc).sum(1))
  nodes,weights=np.polynomial.hermite.hermgauss(30);grid=pd.DataFrame([{'source':l,'script':v} for l in ['hi','ur'] for v in ['deva','urdu']])
  design=np.asarray(patsy.dmatrix('C(source)*C(script)',grid));pred=expit((beta@design.T)[:,:,None]+np.sqrt(2)*sd[:,None,None]*nodes[None,None,:])@weights/np.sqrt(np.pi)
  for j,r in grid.iterrows():out.append(dict(model=model,subset=subset,metric='marginal_accuracy',source=r.source,script=r.script,estimate=pred[:,j].mean(),low=np.quantile(pred[:,j],.025),high=np.quantile(pred[:,j],.975),converged=converged))
  contrasts={'interaction':pred[:,0]-pred[:,1]-pred[:,2]+pred[:,3],
   'source_hi_minus_ur':(pred[:,0]+pred[:,1]-pred[:,2]-pred[:,3])/2,
   'script_deva_minus_urdu':(pred[:,0]+pred[:,2]-pred[:,1]-pred[:,3])/2}
  for metric,diff in contrasts.items():out.append(dict(model=model,subset=subset,metric=metric,estimate=diff.mean(),low=np.quantile(diff,.025),high=np.quantile(diff,.975),converged=converged))
  print(model,subset,'mixed model',converged,flush=True)
 pd.DataFrame(out).to_csv(OUT/'mixed_model_marginals.csv',index=False);pd.DataFrame(fixed).to_csv(OUT/'mixed_model_fixed_effects.csv',index=False)
if __name__=='__main__':
 import sys
 mixed_models() if '--mixed' in sys.argv else main()
