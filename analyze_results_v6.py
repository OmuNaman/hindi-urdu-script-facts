"""Consolidate immutable v6 result files and check independent cross-run identities."""
from pathlib import Path
import gzip,json
import numpy as np
import pandas as pd
from src.causal_design_v4 import bootstrap_mean,holm
ROOT=Path(__file__).resolve().parent;OUT=(ROOT/'../../outputs/revision-v6').resolve();TAB=OUT/'tables'

def read(p):return [json.loads(s) for s in p.read_text(encoding='utf-8').splitlines()]
def write(name,rows):
    TAB.mkdir(parents=True,exist_ok=True);pd.DataFrame(rows).to_csv(TAB/(name+'.csv'),index=False)

def factorial():
    rows=[];differences=[]
    folders=sorted((ROOT/'results/revision-v6/factorial').glob('*/*'))
    folders=[p for p in folders if p.is_dir()];assert len(folders)==8
    folders=[p if json.loads((p/'return.json').read_text()).get('returncode')==0 else ROOT/'results/revision-v6/factorial_recovery1'/p.parent.name/p.name for p in folders]
    reference=pd.read_csv(ROOT/'reports/revision-v5/tables/v5_reference_all_languages.csv')
    for folder in folders:
        assert json.loads((folder/'return.json').read_text())['returncode']==0
        rr=json.loads((folder/'factorial.json').read_text());dd=json.loads((folder/'minus_english.json').read_text())
        raw=read(folder/'factorial_replicates.jsonl')
        for r in rr:
            values=[x['value'] for x in raw if x['replicate'] and all(x[k]==r[k] for k in ['model','variant','panel_size','fraction','language','identity','condition'])]
            good=[v for v in values if v is not None];assert len(good)==r['valid_resamples']
            if len(good)==50:assert np.allclose(np.quantile(good,[.025,.975]),[r['lower'],r['upper']],rtol=0,atol=1e-12)
            if r['fraction']==.01 and r['panel_size']==11 and r['condition']=='both' and r['identity']=='actual_icu':
                old=reference[(reference.model==r['model'])&(reference.variant==r['variant'])&(reference.language==r['language'])&(reference.comparison=='native')].iloc[0]
                assert np.allclose([r['value'],r['lower'],r['upper']],[old.jaccard,old.lower,old.upper],atol=1e-12,rtol=0)
        rows+=rr;differences+=dd
    write('factorial_all_settings',rows);write('factorial_minus_english_all_settings',differences)
    frame=pd.DataFrame(rows);diff=pd.DataFrame(differences)
    write('factorial_primary',frame[(frame.variant=='diacritics')&(frame.fraction==.01)&(frame.panel_size==11)])
    write('factorial_minus_english_primary',diff[(diff.variant=='diacritics')&(diff.fraction==.01)&(diff.panel_size==11)])
    # Paired 9-minus-11 panel contrasts reuse the same sentence-bootstrap draws.
    allraw=pd.concat([pd.DataFrame(read(p/'factorial_replicates.jsonl')) for p in folders])
    panel=[]
    for key,g in allraw.groupby(['model','variant','fraction','language','identity','condition']):
        pivot=g.pivot(index='replicate',columns='panel_size',values='value');delta=pivot[9]-pivot[11]
        valid=delta.loc[1:].notna();ci=np.quantile(delta.loc[1:],[.025,.975]) if valid.all() else [np.nan,np.nan]
        panel.append(dict(zip(['model','variant','fraction','language','identity','condition'],key))|{'value':delta.loc[0],'lower':ci[0],'upper':ci[1],'valid_resamples':int(valid.sum())})
    write('panel9_minus11',panel)

def matched():
    rows=[];four=[];bridge=[]
    published=json.loads((ROOT/'reports/revision-v6/provenance/frozen_digitized_bars.json').read_text())
    for folder in sorted((ROOT/'results/revision-v6/matched_analysis').iterdir()):
        if not folder.is_dir():continue
        audit=json.loads((folder/'analysis.json').read_text());assert len(audit['selector_parity'])==5 and all(r['released_selector_exact'] for r in audit['selector_parity'])
        rows+=json.loads((folder/'romanizers.json').read_text());four+=json.loads((folder/'four_rows.json').read_text());bridge+=json.loads((folder/'bridge.json').read_text())
        for lang in ['Hindi','Urdu']:
            p=next(r for r in published if r['model']==audit['plan']['model'] and r['language']==lang and r['track']=='raw' and r['comparison']=='native')
            four.append({'model':p['model'],'language':lang,'row':1,'setting':'published_pdf_vector_bar','value':p['jaccard_digitized'],
                         'lower':None,'upper':None,'valid_resamples':None,'resamples':None,'replicate':None})
    assert len(rows)==32 and len(four)==16
    write('romanizer_comparison',rows);write('four_row_comparison',sorted(four,key=lambda r:(r['model'],r['language'],r['row'])));write('row2_to4_bridge',bridge)
    examples=[]
    modes={v:read(ROOT/'data/revision-v6/dakshina_inputs'/v/'urd_Arab.dev.romanized.jsonl') for v in ['human','ascii','diacritics','uroman']}
    for i in range(10):
        row={'item_id':modes['human'][i]['id'],'native_urdu':modes['human'][i]['text_original']}
        for variant,items in modes.items():
            assert items[i]['id']==row['item_id'];row[variant]=items[i]['text_romanized']
        examples.append(row)
    write('urdu_romanizer_examples',examples)

def donor():
    old=pd.read_csv(TAB/'causal_saved_fact_values.csv').set_index(['model','target','item_id']).sort_index()
    rows=[];details=[]
    for spec in json.loads((ROOT/'configs/models.json').read_text()):
        model=spec['id'].replace('/','--');folder=ROOT/'results/revision-v6/donor'/model
        run=json.loads((folder/'run.json').read_text());assert run['n']==250 and run['max_parity_logit_error']<=1e-6
        with gzip.open(folder/'patches.jsonl.gz','rt',encoding='utf-8') as f:data=pd.DataFrame(json.loads(s) for s in f)
        for target,g in data.groupby('target_script'):
            assert g.groupby('item_id').size().eq(len(run['window'])).all()
            means=g.groupby('item_id').patched_margin.mean().sort_index();previous=old.loc[(model,target)].loc[means.index]
            context=means.to_numpy()-previous.margin_corrupt_unrelated.to_numpy()
            subject=previous.margin_corrupt_deva.to_numpy()-means.to_numpy()
            assert np.allclose(context+subject,previous.margin_corrupt_deva-previous.margin_corrupt_unrelated,atol=1e-12,rtol=0)
            for check,values in [('context',context),('subject',subject)]:
                rows.append({'model':model,'target':target,'check':check,'post_hoc':True,**bootstrap_mean(values)})
            for i,ident in enumerate(means.index):details.append({'model':model,'target':target,'item_id':ident,
                'context_contrast':context[i],'subject_contrast':subject[i],'unrelated_deva_margin':means.iloc[i]})
    write('donor_context_subject',rows);write('donor_context_subject_per_fact',details)

def prediction():
    files=sorted((ROOT/'results/revision-v6/prediction').glob('*/*_summary.csv'));assert len(files)==20
    frame=pd.concat([pd.read_csv(p) for p in files],ignore_index=True);assert len(frame)==200
    for metric in ['auc','nats']:
        frame[metric+'_holm_p']=np.nan
        for _,g in frame.groupby(['dataset','outcome','variant']):frame.loc[g.index,metric+'_holm_p']=holm(g[metric+'_p'])
    write('native_confidence_prediction',frame)
    for p in (ROOT/'results/revision-v6/prediction').glob('*/*_folds.csv'):
        for r in pd.read_csv(p).to_dict('records'):
            assert not set(r['train_entity_ids'].split('|'))&set(r['test_entity_ids'].split('|'))

if __name__=='__main__':
    factorial();matched();donor();prediction()
    print('Consolidated v6 results and checked cross-run identities')
