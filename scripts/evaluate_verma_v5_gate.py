"""Apply the frozen tolerance once; never search settings for a passing match."""
from pathlib import Path
from datetime import datetime,timezone
import argparse,hashlib,json
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser();p.add_argument('--attempt',default='primary');a=p.parse_args()
    targets=json.loads((ROOT/'reports/revision-v5/digitization/digitized_bars.json').read_text())
    out=ROOT/'results/verma-v5/gate.json'
    if out.exists():raise RuntimeError('Gate decision already recorded; preserve it rather than re-evaluating a favorable setting.')
    doc={'preregistration_commit':'31ba168','evaluated_utc':datetime.now(timezone.utc).isoformat(),'tolerance':.03,'models':{}}
    for model in ['google/gemma-2-2b','meta-llama/Llama-3.2-1B']:
        target=next(r for r in targets if r['model']==model and r['language']=='Hindi' and r['track']=='raw' and r['comparison']=='native')
        path=ROOT/'results/verma-v5'/model.replace('/','--')/a.attempt/'overlaps.json'
        if not path.exists():raise RuntimeError(f'Incomplete overlap audit for {model}; no scientific verdict is recorded.')
        rows=json.loads(path.read_text());r=next(r for r in rows if r['language']=='Hindi' and r['variant']=='ascii' and r['comparison']=='native')
        assert r['valid_resamples']==50 and r['jaccard'] is not None
        gap=r['jaccard']-target['jaccard_digitized'];passed=target['jaccard_digitized']-.03<=r['jaccard']<=target['jaccard_digitized']+.03
        doc['models'][model]={'figure':target['figure'],'language':'Hindi','variant':'ascii','selection_fraction':.01,
            'reported_digitized':target['jaccard_digitized'],'observed':r['jaccard'],'lower':r['lower'],'upper':r['upper'],
            'difference':gap,'headline_reproduced':passed,'continue':passed,'overlaps_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
            'verdict':'headline within frozen tolerance' if passed else 'not reproduced in our environment'}
    primary=doc['models']['google/gemma-2-2b']['headline_reproduced']
    if not primary:
        for record in doc['models'].values():record['continue']=False
    doc['primary_continuation_gate']=primary
    doc['scope']='One frozen raw-neuron Hindi bar per model; not a whole-paper replication claim.'
    out.write_text(json.dumps(doc,indent=2)+'\n');print(json.dumps(doc,indent=2))
if __name__=='__main__':main()
