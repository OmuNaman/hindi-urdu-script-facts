"""Article-clustered summaries of prospectively specified cached/fresh controls."""
from pathlib import Path
from functools import lru_cache
import json
import numpy as np
import pandas as pd
ROOT=Path(__file__).parent;OUT=ROOT/'../../outputs/revision-v3/tables';OUT.mkdir(parents=True,exist_ok=True)
ART=json.loads((ROOT/'data/revision-v3/article_clusters.json').read_text())
def read(p):return [json.loads(x) for x in p.read_text(encoding='utf-8').splitlines()]
def cluster(i):
 r=ART.get(i);return r['language']+':'+str(r['article_id']) if r and r.get('article_id') is not None else 'singleton:'+i
@lru_cache(100)
def weights(ids):
 groups=np.array([cluster(i) for i in ids]);uniq,inv=np.unique(groups,return_inverse=True)
 w=np.random.default_rng(20261001).multinomial(len(uniq),np.ones(len(uniq))/len(uniq),size=2000)[:,inv].astype(np.float64)
 w/=w.sum(1,keepdims=True);return w,len(uniq)
def summarize(values,ids):
 values=np.asarray(values);w,n=weights(tuple(ids));valid=np.isfinite(values)
 denom=w@valid.astype(float);num=w@np.where(valid,values,0)
 boot=np.divide(num,denom,out=np.full_like(num,np.nan),where=denom>0)
 active=valid.any(0);low=np.full(values.shape[1],np.nan);high=low.copy()
 low[active],high[active]=np.nanquantile(boot[:,active],[.025,.975],axis=0)
 count=valid.sum(0);mean=np.divide(np.where(valid,values,0).sum(0),count,out=np.full(values.shape[1],np.nan),where=count>0)
 return mean,low,high,n
def add(rows,values,ids,meta):
 if not len(ids):return
 # directions are paired within each item in every bootstrap draw.
 v=np.concatenate([values,values.mean(1,keepdims=True)],axis=1).reshape(len(ids),9)
 mean,lo,hi,n=summarize(v,ids)
 for j,d in enumerate(['forward','reverse','symmetric']):
  for k,metric in enumerate(['r1','mrr','margin']):
   p=j*3+k;rows.append(dict(meta,direction=d,metric=metric,n=len(ids),n_metric=int(np.isfinite(v[:,p]).sum()),clusters=n,estimate=mean[p],low=lo[p],high=hi[p]))
def main():
 rows=[];curves=[];surface=[];pools=[];consensus=[];length=[];overlap=[]
 qc={(r['source_language'],r['item_id']):r for r in read(ROOT/'results/quality-v3/tool_quality.jsonl')}
 for folder in sorted((ROOT/'results/geometry-v3').iterdir()):
  if not folder.is_dir():continue
  model=folder.name;manifest=json.loads((folder/'manifest.json').read_text());data=np.load(folder/'natural_metrics.npz')
  surfdir=ROOT/'results/surface-v3'/model;sm=json.loads((surfdir/'manifest.json').read_text());sd=np.load(surfdir/'surface_metrics.npz')
  full=np.load(folder/'fullpool_metrics.npz')
  for cell,m in manifest.items():
   lang,pair=cell.split('__');base={'model':model,'language':lang,'pair':pair};ids=m['evaluation'];L=data[cell+'__raw__evaluation'].shape[0]
   third=np.arange(L//3,2*L//3);choice={}
   for kind in ['raw','centered','trim4','trim6','trim8','both4','both6','both8']:
    cal=data[cell+'__'+kind+'__calibration'];layer=int(cal[:,:,:,0].mean((1,2)).argmax());choice[kind]=layer
    evalv=data[cell+'__'+kind+'__evaluation'];add(rows,evalv[layer],ids,dict(base,transform=kind,layer=layer,selection='calibration'))
    add(rows,evalv[third].mean(0),ids,dict(base,transform=kind,layer=-1,selection='middle_third'))
    for l in range(L):
     for metric,k in [('r1',0),('mrr',1),('margin',2)]:curves.append(dict(base,transform=kind,layer=l,metric=metric,estimate=evalv[l,:,:,k].mean()))
    if kind not in ['raw','both6']:continue
    add(surface,evalv[layer],ids,dict(base,transform=kind,control='intact',layer=layer))
    add(surface,data[cell+'__'+kind+'__clean'][layer],m['clean_ids'],dict(base,transform=kind,control='clean_native_subset',layer=layer))
    # Fixed full candidate pool, but clean queries only: avoids easier smaller-pool confound.
    ix=[i for i,v in enumerate(ids) if v in set(m['clean_ids'])]
    add(surface,evalv[layer,ix],list(np.array(ids)[ix]),dict(base,transform=kind,control='clean_queries_full_pool',layer=layer))
    for c in ['intact_embedding','clean_embedding']:
     ci=sm[cell]['intact_ids' if c=='intact_embedding' else 'clean_ids']
     add(surface,sd[cell+'__'+c+'__'+kind],ci,dict(base,transform=kind,control=c,layer=-1))
    for c in ['character_shuffled','stripped']:
     ci=sm[cell+'__'+c]['evaluation'];key=cell+'__'+c+'__'+kind
     if key not in sd:continue
     add(surface,sd[key][layer+1],ci,dict(base,transform=kind,control=c,layer=layer))
     add(surface,sd[key][0],ci,dict(base,transform=kind,control=c+'_embedding',layer=-1))
     if kind=='both6':add(surface,sd[cell+'__'+c+'__both6_transfer'][layer+1],ci,dict(base,transform=kind,control=c+'_intact_transfer',layer=layer))
    for measure in ['cosine','csls','length_matched']:
     v=full[cell+'__'+kind+'__'+measure][layer];details=full[cell+'__length_candidate_details'];q=m['query_ids']
     meta=dict(base,transform=kind,measure=measure,layer=layer,pool_size=len(m['pool_ids']),mean_candidates=float(details[:,:,0].mean()) if measure=='length_matched' else len(m['pool_ids']),gold_eligibility=float(details[:,:,1].mean()))
     add(pools,v,q,meta)
     if measure=='length_matched':
      # Strict subset where the correct candidate satisfies the bound in both directions.
      take=np.flatnonzero(details[:,:,1].all(1));add(pools,v[take],[q[i] for i in take],dict(meta,measure='length_matched_gold_eligible'))
    # Same 800 candidate pool; quality proxy filters only queries, not distractors.
    for subset in ['tool_consensus','roundtrip_exact']:
     take=[i for i,item in enumerate(ids) if (qc[lang,item]['hutrans_consensus'] if subset=='tool_consensus' else qc[lang,item]['roundtrip']['exact'])]
     add(consensus,evalv[layer,take],[ids[i] for i in take],dict(base,transform=kind,subset=subset,layer=layer))
   ac=set(cluster(i) for i in m['calibration']);ae=set(cluster(i) for i in ids)
   overlap.append(dict(base,calibration_articles=len(ac),evaluation_articles=len(ae),shared_articles=len(ac&ae),evaluation_items_in_shared_articles=sum(cluster(i) in ac for i in ids)))
  lf=pd.DataFrame(read(folder/'length_only.jsonl'));lf['model']=model;length.extend(lf.to_dict('records'))
  print(model,'geometry summarized',flush=True)
 for name,records in [('geometry_selected',rows),('geometry_curves',curves),('surface_controls',surface),('fullpool_retrieval',pools),('quality_subset_retrieval',consensus),('length_only_items',length),('article_overlap',overlap)]:
  pd.DataFrame(records).to_csv(OUT/(name+'.csv'),index=False)
 if (ROOT/'results/quality-v3/paraphrase_filter.jsonl').exists():paraphrases()

def paraphrases():
 passed={r['item_id'] for r in read(ROOT/'results/quality-v3/paraphrase_filter.jsonl') if r['automatic_pass']};out=[]
 for folder in sorted((ROOT/'results/geometry-v3').iterdir()):
  if not folder.is_dir():continue
  d=pd.DataFrame(read(folder/'paraphrase_transformed.jsonl'));man=json.loads((folder/'manifest.json').read_text());npz=np.load(folder/'natural_metrics.npz')
  for (lang,comp,kind),g in d.groupby(['language','comparison','transform']):
   pair=('deva-roman' if lang=='hi' else 'urdu-roman') if comp=='human_roman' else 'deva-urdu';cell=lang+'__'+pair
   layer=int(npz[cell+'__'+kind+'__calibration'][:,:,:,0].mean((1,2)).argmax())
   for subset in ['all_generated','original_automatic_filter','automatic_filtered']:
    h=g[g.layer==layer]
    if subset=='automatic_filtered':h=h[h.item_id.isin(passed)]
    elif subset=='original_automatic_filter':h=h[h.automated_acceptable & h.number_sequence_match]
    cols=['script_cosine','paraphrase_cosine','distance_difference'];mean,lo,hi,n=summarize(h[cols].to_numpy(),h.item_id.tolist())
    for i,metric in enumerate(cols):out.append(dict(model=folder.name,language=lang,comparison=comp,transform=kind,subset=subset,layer=layer,n=len(h),clusters=n,metric=metric,estimate=mean[i],low=lo[i],high=hi[i]))
 pd.DataFrame(out).to_csv(OUT/'paraphrase_comparison.csv',index=False)
if __name__=='__main__':main()
