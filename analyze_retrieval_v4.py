"""Article-clustered estimates, frozen layers, and denominator-matched ratios."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
from analyze_geometry_v3 import add,summarize,weights,read
ROOT=Path(__file__).parent;TAB=ROOT/'../../outputs/revision-v4/tables';TAB.mkdir(parents=True,exist_ok=True)

def main():
 rows=[];curves=[];retained=[];para=[];differences=[]
 passed={r['item_id'] for r in read(ROOT/'results/quality-v3/paraphrase_filter.jsonl') if r['automatic_pass']}
 for spec in json.loads((ROOT/'configs/models.json').read_text()):
  model=spec['id'].replace('/','--');base=ROOT/'results/geometry-v3'/model
  old=np.load(base/'natural_metrics.npz');om=json.loads((base/'manifest.json').read_text())
  sdir=ROOT/'results/surface-v3'/model;within=np.load(sdir/'surface_metrics.npz');wm=json.loads((sdir/'manifest.json').read_text())
  folder=ROOT/'results/retrieval-v4'/model;data=np.load(folder/'surface_metrics.npz');manifest=json.loads((folder/'manifest.json').read_text())
  for lang,native in [('hi','deva'),('ur','urdu')]:
   key=lang+'__'+native+'-roman';ids=om[key]['evaluation'];L=old[key+'__raw__evaluation'].shape[0]
   # One intact corrected-calibration layer shared across all perturbation bars.
   layer=int(old[key+'__both6__calibration'][:,:,:,0].mean((1,2)).argmax())
   for kind in ['raw','both6','both6_transfer']:
    original=old[key+'__'+('raw' if kind=='raw' else 'both6')+'__evaluation']
    values={'intact':original,'within_word':within[key+'__character_shuffled__'+kind][1:]}
    assert ids==wm[key+'__character_shuffled']['evaluation']
    for condition in ['deranged','sentence_shuffled','protected_shuffled','random_same_length']:
     ck=key+'__'+condition;assert ids==manifest[ck]['evaluation'];values[condition]=data[ck+'__'+kind]
    for condition,value in values.items():
     meta=dict(model=model,language=lang,condition=condition,transform=kind,layer=layer,
               pool_size=len(ids),chance=1/len(ids),layer_selected_on='intact_both6_calibration')
     add(rows,value[layer],ids,meta)
     for k,metric in enumerate(['r1','mrr','margin']):
      mean,lo,hi,n=summarize(value[:,:,:,k].mean(2).T,ids)
      for l in range(L):curves.append(dict(model=model,language=lang,condition=condition,transform=kind,layer=l,
          depth=(l+1)/L,metric=metric,estimate=mean[l],low=lo[l],high=hi[l],clusters=n))
    embed=within[key+'__intact_embedding__'+('raw' if kind=='raw' else 'both6')]
    add(rows,embed,ids,dict(model=model,language=lang,condition='input_embeddings',transform=kind,layer=-1,
        pool_size=len(ids),chance=1/len(ids),layer_selected_on='input_embeddings'))
    intact=original[:,:,:,0].mean(2);deranged=values['deranged'][:,:,:,0].mean(2)
    mean,lo,hi,n=summarize((intact-deranged).T,ids)
    for l in range(L):differences.append(dict(model=model,language=lang,transform=kind,layer=l,depth=(l+1)/L,
        mean=mean[l],lo=lo[l],hi=hi[l],clusters=n))
    w,_=weights(tuple(ids));a=intact[layer];b=deranged[layer];den=w@a;num=w@b;good=den>0
    ci=np.quantile(num[good]/den[good],[.025,.975]) if good.any() else [np.nan,np.nan]
    retained.append(dict(model=model,language=lang,transform=kind,layer=layer,intact=a.mean(),deranged=b.mean(),
        retained=b.mean()/a.mean() if a.mean() else np.nan,low=ci[0],high=ci[1],valid_fraction=good.mean()))
   pdf=pd.DataFrame(read(folder/'paraphrase_retrieval.jsonl'))
   for kind in ['raw','both6']:
    for selection,selected_layer in [('shared_corrected_layer',layer),('own_calibration_layer',int(old[key+'__'+kind+'__calibration'][:,:,:,0].mean((1,2)).argmax()))]:
     for subset in ['critic_accepted','labse_sensitivity']:
      p=pdf[(pdf.language==lang)&(pdf.layer==selected_layer)&(pdf['transform']==kind)&pdf.critic_accepted]
      if subset=='labse_sensitivity':p=p[p.item_id.isin(passed)]
      for condition,g in p.groupby('condition'):
       g=g.sort_values('item_id');values=g[['r1','mrr','margin']].to_numpy();mean,lo,hi,n=summarize(values,g.item_id.tolist())
       for j,metric in enumerate(['r1','mrr','margin']):para.append(dict(model=model,language=lang,transform=kind,
        condition=condition,subset=subset,selection=selection,layer=selected_layer,n=len(g),clusters=n,
        candidates=int(g.candidates.iloc[0]),chance=1/int(g.candidates.iloc[0]),metric=metric,
        mean=mean[j],lo=lo[j],hi=hi[j]))
  print('retrieval analysis',model,flush=True)
 for name,values in [('retrieval_strong_controls',rows),('retrieval_strong_curves',curves),('retrieval_word_identity',differences),
                     ('retrieval_retained_fraction',retained),('cross_script_paraphrase_retrieval',para)]:
  pd.DataFrame(values).to_csv(TAB/(name+'.csv'),index=False)
 audit=pd.DataFrame(read(ROOT/'data/revision-v4/surface_word_audit.jsonl'))
 aa=audit[audit.condition.isin(['within_word','deranged'])]
 report=aa.groupby(['language','variant','condition','grapheme_length'],dropna=False).agg(words=('words','sum'),unchanged=('unchanged','sum'),
       all_identical_graphemes=('all_identical_graphemes','sum')).reset_index();report['unchanged_fraction']=report.unchanged/report.words
 report.to_csv(TAB/'shuffle_unchanged_words.csv',index=False)
 audit[audit.condition=='random_same_length'].groupby(['language','variant']).agg(words=('words','sum'),changed=('changed','sum'),
       missing_length_bin=('missing_length_bin','sum'),unavoidable_unchanged=('unavoidable_unchanged','sum')).reset_index().to_csv(TAB/'random_replacement_audit.csv',index=False)

if __name__=='__main__':main()
