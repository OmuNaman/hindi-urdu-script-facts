"""Independent output, cohort, old-release and exact-count checks for revision six."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import argparse,hashlib,json,subprocess,sys
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1];OUT=(ROOT/'../../outputs/revision-v6').resolve();DEST=OUT/'reproducibility'

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def fetch():
    import modal
    volume=modal.Volume.from_name('samewords-research-results')
    paths=[f'revision-v6/dakshina/{m}/{v}/sentence_counts/audit.json' for m in ['google--gemma-2-2b','meta-llama--Llama-3.2-1B']
           for v in ['native','human','diacritics','ascii','uroman']]
    def one(path):
        data=b''.join(volume.read_file(path));rel=Path(path).relative_to('revision-v6/dakshina')
        dest=DEST/'matched_count_audits'/rel;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
        return path
    with ThreadPoolExecutor(max_workers=4) as pool:list(pool.map(one,paths))
    print('Fetched all ten exact-count audits')

def verify():
    checks=[]
    audit=json.loads((ROOT/'reports/revision-v6/provenance/reference_provenance.json').read_text());assert audit['all_checks_passed']
    checks.append('Frozen reference provenance passed independently before continuation')
    old_gate=ROOT/'results/verma-v5/gate.json';saved_gate=ROOT/'reports/revision-v5/reproducibility/reference_gate.json'
    assert json.loads(old_gate.read_text())==json.loads(saved_gate.read_text())
    assert not json.loads(old_gate.read_text())['primary_continuation_gate']
    changed=subprocess.check_output(['git','diff','--name-only','bf86069','--','prereg_verma_repro.md','prereg_causal_v2.md','src/subject_patch_v4.py','src/causal_design_v4.py','reports/revision-v4','reports/revision-v5'],cwd=ROOT,text=True)
    assert not changed.strip();checks.append('Original gates, protocols, causal code and reports unchanged')
    count_audits=list((DEST/'matched_count_audits').rglob('audit.json'));assert len(count_audits)==10
    for p in count_audits:
        r=json.loads(p.read_text());assert r['dtype']=='torch.float32' and r['batch_size']==1 and len(r['languages'])==2
        assert all(x['n']==1000 and x['different_counts']==0 and x['tokens']==x['reference_tokens'] for x in r['languages'])
    checks.append('All 20 matched language count tensors and token totals exactly equal released counts')
    for model in ['google--gemma-2-2b','meta-llama--Llama-3.2-1B']:
        a=json.loads((ROOT/'results/revision-v6/matched_analysis'/model/'analysis.json').read_text())
        assert len(a['selector_parity'])==5 and all(x['released_selector_exact'] for x in a['selector_parity'])
    checks.append('All ten matched selected-unit point sets exactly equal released selector outputs')
    donor_rows=0
    for p in (ROOT/'results/revision-v6/donor').glob('*/run.json'):
        r=json.loads(p.read_text());assert r['n']==250 and r['max_parity_logit_error']==0
        assert r['rows']==500*len(r['window']);donor_rows+=r['rows']
        parity=json.loads((p.parent/'parity.json').read_text());assert len(parity)==17 and all(v['max_logit_error']==0 for v in parity)
    assert donor_rows==21000;checks.append('All five donor runs have exact baseline and old-patch parity; 21,000 new rows')
    prediction=pd.read_csv(OUT/'tables/native_confidence_prediction.csv');assert len(prediction)==200
    for p in (ROOT/'results/revision-v6/prediction').glob('*/*_oof.csv'):
        d=pd.read_csv(p);assert d.native_side.isin(['a','b']).all()
        for condition,side in d[['condition','native_side']].drop_duplicates().itertuples(index=False,name=None):
            a,b=condition.split('|');source=a.split(':')[1];native='deva' if source=='hi' else 'urdu'
            assert (a if side=='a' else b).split(':')[-1]==native
        for _,g in d.groupby('outcome'):
            groups=[set(zip(s.item_id,s.condition)) for _,s in g.groupby('variant')]
            assert all(v==groups[0] for v in groups)
    checks.append('All native confidence sides are genuine native scripts; variants share identical evaluation pairs')
    for p in (ROOT/'results/revision-v6/prediction').glob('*/*_folds.csv'):
        for r in pd.read_csv(p).to_dict('records'):
            assert not set(r['train_entity_ids'].split('|'))&set(r['test_entity_ids'].split('|'))
    checks.append('Every outer prediction split is entity disjoint')
    para=pd.read_csv(OUT/'tables/paraphrase_word_overlap.csv')
    assert para.groupby('language').low_overlap.sum().to_dict()=={'hi':98,'ur':98}
    for _,g in para.groupby('language'):
        assert g[g.low_overlap].overlap_dice.max()<=g[~g.low_overlap].overlap_dice.min()
    net=pd.read_csv(OUT/'tables/net_accuracy_effect.csv');assert (net[net.metric=='net_accuracy_change'].n==250).all()
    checks.append('Low-overlap halves are fixed by text alone; all net-accuracy rows use the full 250 facts')
    for row in json.loads((DEST/'analytical_output_hashes.json').read_text()):assert sha(OUT/row['path'])==row['sha256']
    checks.append('Every table and figure matches the analytical hash manifest')
    result={'all_passed':True,'checks':checks,'matched_count_audits':20,'selector_point_audits':10,'donor_rows':donor_rows,
            'prediction_rows':200,'new_model_inference_scope':'10 matched rendering runs plus 5 post-hoc donor runs',
            'skipped_by_user':['SAE','BOS/dtype/activity ablations','new retrieval/paraphrase/prediction activation runs','new models','logit-lens rework','register','human review']}
    DEST.mkdir(parents=True,exist_ok=True);(DEST/'revision_verification.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--fetch-only',action='store_true');a=p.parse_args()
    if a.fetch_only:fetch()
    else:verify()
