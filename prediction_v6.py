"""Nested entity-held-out prediction with surface, confidence and measure blocks."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import argparse,json,os
os.environ.setdefault('OPENBLAS_NUM_THREADS','1');os.environ.setdefault('OMP_NUM_THREADS','1')
import numpy as np
import pandas as pd
from scipy.special import softmax
from sklearn.model_selection import GroupKFold,GridSearchCV
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler,OneHotEncoder
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
ROOT=Path(__file__).parent;OUT=ROOT/'results/revision-v6/prediction';OUT.mkdir(parents=True,exist_ok=True)
def read(p):return [json.loads(x) for x in p.read_text(encoding='utf-8').splitlines()]
def key(r):return r['item_id'],r['group_a'],r['group_b']

def bootstrap_scores(y,p,groups,B=2000):
 unique,inv=np.unique(groups,return_inverse=True);rng=np.random.default_rng(20261001)
 weights=rng.multinomial(len(unique),np.full(len(unique),1/len(unique)),size=B).astype(float)
 loss=-(y*np.log(p)+(1-y)*np.log1p(-p));group_loss=np.bincount(inv,weights=loss);counts=np.bincount(inv);loss_boot=weights@group_loss/(weights@counts)
 # Weighted rank AUC, with ties grouped once and entity resamples vectorized.
 order=np.argsort(p,kind='stable');first=np.r_[0,np.flatnonzero(np.diff(p[order]))+1];auc=[]
 for start in range(0,B,100):
  w=weights[start:start+100,inv[order]];pos=np.add.reduceat(w*y[order],first,axis=1);neg=np.add.reduceat(w*(1-y[order]),first,axis=1)
  numerator=(pos*(np.cumsum(neg,axis=1)-.5*neg)).sum(1);den=pos.sum(1)*neg.sum(1)
  auc.extend(np.divide(numerator,den,out=np.full_like(numerator,np.nan),where=den>0))
 return loss_boot,np.array(auc)

def frame_for(model,dataset):
 folder=ROOT/'results/full-v1'/model;pred={(r['item_id'],r['group']):r for r in read(folder/'predictions.jsonl')}
 rows=read(ROOT/'results/geometry-v3'/model/'fact_features.jsonl');word=dataset.startswith('word_composed')
 if word:
  rows=[r for r in rows if ':roman' not in r['group_a']+r['group_b']]+read(ROOT/'results/surface-v3'/model/'corrected_fact_features.jsonl')
  pred.update({(r['item_id'],r['group']):r for r in read(ROOT/'results/surface-v3'/model/'predictions.jsonl') if r['condition']=='corrected_composition'})
 cohort=json.loads((ROOT/'data/revision-v3/attested_cohort.json').read_text());allowed={l:set(v['selected_ids']) for l,v in cohort.items()}
 cov={(r['item_id'],r['language'],r['rendering']):r for r in read(ROOT/'data/revision-v3/surface_covariates.jsonl')}
 selected={key(r):r['lape_active_jaccard'] for r in json.loads((folder/'lape_item_metrics.json').read_text())};sae={}
 if (folder/'sae_item_metrics.json').exists():
  for r in json.loads((folder/'sae_item_metrics.json').read_text()):sae.setdefault(key(r),{})[r['layer']]=r['sae_jaccard']
 result=[]
 for r in rows:
  lang=r['group_a'].split(':')[1]
  if dataset.endswith('attested') and r['item_id'] not in allowed[lang]:continue
  x={k:r[k] for k in ['item_id','entity','relation','tokens_a','tokens_b','words_a','words_b','agreement','joint_correct']};x['condition']=r['group_a']+'|'+r['group_b'];x['language']=lang
  x['token_diff']=abs(r['tokens_a']-r['tokens_b']);x['fertility_a']=r['tokens_a']/max(r['words_a'],1);x['fertility_b']=r['tokens_b']/max(r['words_b'],1)
  c=cov[r['item_id'],lang,'word_composed' if word else 'uroman'];n=c['sitelink_count'];x['popularity_log']=np.log1p(n) if n is not None else np.nan;x['popularity_missing']=int(n is None)
  x['option_surface_max']=c['subject_option_similarity_max'];x['option_surface_mean']=c['subject_option_similarity_mean']
  for side in ['a','b']:
   probs=softmax(pred[r['item_id'],r['group_'+side]]['candidate_logits']);s=np.sort(probs)
   x['confidence_'+side]=float(s[-1]);x['margin_'+side]=float(s[-1]-s[-2]);x['entropy_'+side]=float(-(probs*np.log(np.maximum(probs,1e-30))).sum())
  for family,values in [('raw',r['cosine_mean']),('transformed',r['cosine_transformed']),('mlp',r.get('gate_jaccard',[])),('selected',selected.get(key(r),[]))]:
   for l,v in enumerate(values):x[f'{family}_{l}']=v
  for l,v in sae.get(key(r),{}).items():x[f'sae_{l}']=v
  result.append(x)
 return pd.DataFrame(result)

def work(args):
 model,dataset=args;frame=frame_for(model,dataset)
 native_sides=[]
 for _,r in frame.iterrows():
  groups_pair=r.condition.split('|');native='deva' if r.language=='hi' else 'urdu'
  sides=[side for side,g in zip(['a','b'],groups_pair) if g.split(':')[-1]==native]
  native_sides.append(sides[0] if len(sides)==1 else None)
 frame['native_side']=native_sides;frame=frame[frame.native_side.notna()].reset_index(drop=True)
 for c in ['confidence','margin','entropy']:frame['native_'+c]=[r[c+'_'+r.native_side] for _,r in frame.iterrows()]
 groups=frame.entity.to_numpy();outer=list(GroupKFold(5).split(frame,groups=groups))
 base=['tokens_a','tokens_b','token_diff','words_a','words_b','fertility_a','fertility_b','popularity_log','popularity_missing','option_surface_max','option_surface_mean'];cats=['condition','relation']
 confidence=[c+'_'+side for side in ['a','b'] for c in ['confidence','margin','entropy']]
 nc=base+['native_confidence','native_margin','native_entropy']
 blocks={kind:[c for c in frame if c.startswith(kind+'_') and c.rsplit('_',1)[-1].isdigit()] for kind in ['raw','transformed']}
 variants={'baseline':base,'native_confidence':nc,'native_confidence_raw':nc+blocks['raw'],
           'native_confidence_corrected':nc+blocks['transformed'],'both_side_confidence':base+confidence}
 summary=[];oof=[];folds=[]
 for outcome in ['agreement','joint_correct']:
  y=frame[outcome].to_numpy();predictions={};boots={}
  for name,columns in variants.items():
   p=np.zeros(len(frame))
   for fold,(train,test) in enumerate(outer):
    assert not set(groups[train])&set(groups[test])
    prep=ColumnTransformer([('numeric',Pipeline([('impute',SimpleImputer(strategy='median',keep_empty_features=True,add_indicator=True)),('scale',StandardScaler())]),columns),('categorical',OneHotEncoder(handle_unknown='ignore'),cats)])
    pipe=Pipeline([('prep',prep),('clf',LogisticRegression(max_iter=3000))]);search=GridSearchCV(pipe,{'clf__C':[.01,.1,1,10]},cv=GroupKFold(3),scoring='neg_log_loss',n_jobs=1)
    search.fit(frame.iloc[train],y[train],groups=groups[train]);p[test]=search.predict_proba(frame.iloc[test])[:,1]
    folds.append({'model':model,'dataset':dataset,'outcome':outcome,'variant':name,'fold':fold,'C':search.best_params_['clf__C'],'train_entities':len(set(groups[train])),'test_entities':len(set(groups[test])),'train_entity_ids':'|'.join(sorted(set(groups[train]))),'test_entity_ids':'|'.join(sorted(set(groups[test])))})
   p=np.clip(p,1e-8,1-1e-8);predictions[name]=p;boots[name]=bootstrap_scores(y,p,groups)
   ref='baseline' if name in ['baseline','native_confidence'] else 'native_confidence';refp=predictions[ref]
   loss=-(y*np.log(p)+(1-y)*np.log1p(-p));refloss=-(y*np.log(refp)+(1-y)*np.log1p(-refp));auc=roc_auc_score(y,p);refauc=roc_auc_score(y,refp)
   dl=boots[name][0]-boots[ref][0];da=boots[name][1]-boots[ref][1];al,ah=np.nanquantile(boots[name][1],[.025,.975]);ll,lh=np.nanquantile(dl,[.025,.975]);pl,ph=np.nanquantile(da,[.025,.975])
   ptest=lambda b:min(1.,2*min((np.sum(b<=0)+1)/(len(b)+1),(np.sum(b>=0)+1)/(len(b)+1)))
   summary.append({'model':model,'dataset':dataset,'outcome':outcome,'variant':name,'reference':ref,'n_pairs':len(frame),'entities':len(set(groups)),'auc':auc,'auc_low':al,'auc_high':ah,'delta_auc':auc-refauc,'delta_auc_low':pl,'delta_auc_high':ph,'auc_p':ptest(da),'log_loss':loss.mean(),'delta_nats':(loss-refloss).mean(),'delta_nats_low':ll,'delta_nats_high':lh,'nats_p':ptest(dl),'numeric_features':len(columns)})
   for i,r in frame.iterrows():oof.append({'model':model,'dataset':dataset,'outcome':outcome,'variant':name,'item_id':r.item_id,'entity':r.entity,'condition':r.condition,'native_side':r.native_side,'y':int(y[i]),'p':float(p[i])})
   print(model,dataset,outcome,name,'AUC',round(auc,4),'delta',round(auc-refauc,4),flush=True)
   target=OUT/model;target.mkdir(exist_ok=True);pd.DataFrame(summary).to_csv(target/(dataset+'_summary.csv'),index=False)
 pd.DataFrame(oof).to_csv(target/(dataset+'_oof.csv'),index=False);pd.DataFrame(folds).to_csv(target/(dataset+'_folds.csv'),index=False)
 return {'model':model,'dataset':dataset,'rows':len(summary)}

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--datasets',nargs='+',default=['original_all','original_attested','word_composed_all','word_composed_attested']);parser.add_argument('--workers',type=int,default=4);args=parser.parse_args()
 models=[s['id'].replace('/','--') for s in json.loads((ROOT/'configs/models.json').read_text())];jobs=[(m,d) for d in args.datasets for m in models if not (OUT/m/(d+'_folds.csv')).exists()]
 with ProcessPoolExecutor(max_workers=args.workers) as pool:
  for result in pool.map(work,jobs):print(json.dumps(result),flush=True)

if __name__=='__main__':main()
