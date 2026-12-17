"""A failed primary must stop downstream work even if another variant matches."""
import importlib.util,json
from pathlib import Path
import pytest

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('v5_gate',ROOT/'scripts/evaluate_verma_v5_gate.py')
gate_module=importlib.util.module_from_spec(spec);spec.loader.exec_module(gate_module)
MODELS=['google/gemma-2-2b','meta-llama/Llama-3.2-1B']

def setup(tmp_path,monkeypatch,offsets,valid=50):
    targets=json.loads((ROOT/'reports/revision-v5/digitization/digitized_bars.json').read_text())
    path=tmp_path/'reports/revision-v5/digitization/digitized_bars.json';path.parent.mkdir(parents=True);path.write_text(json.dumps(targets))
    for model,offset in zip(MODELS,offsets):
        t=next(r['jaccard_digitized'] for r in targets if r['model']==model and r['language']=='Hindi' and r['track']=='raw' and r['comparison']=='native')
        rows=[{'language':'Hindi','variant':variant,'comparison':'native','jaccard':t+(offset if variant=='ascii' else 0),
               'lower':0,'upper':1,'valid_resamples':valid} for variant in ['diacritics','ascii']]
        p=tmp_path/'results/verma-v5'/model.replace('/','--')/'primary/overlaps.json';p.parent.mkdir(parents=True);p.write_text(json.dumps(rows))
    monkeypatch.setattr(gate_module,'ROOT',tmp_path);monkeypatch.setattr('sys.argv',['gate'])
    return tmp_path/'results/verma-v5/gate.json'

def test_other_model_variant_and_wide_ci_cannot_rescue_failed_primary(tmp_path,monkeypatch):
    p=setup(tmp_path,monkeypatch,[.031,0]);gate_module.main();g=json.loads(p.read_text())
    assert not g['primary_continuation_gate']
    assert g['models'][MODELS[1]]['headline_reproduced']
    assert not any(r['continue'] for r in g['models'].values())

def test_secondary_failure_stops_only_secondary_followups(tmp_path,monkeypatch):
    p=setup(tmp_path,monkeypatch,[0,.031]);gate_module.main();g=json.loads(p.read_text())
    assert g['primary_continuation_gate'] and g['models'][MODELS[0]]['continue']
    assert not g['models'][MODELS[1]]['continue']

def test_frozen_bound_is_inclusive_and_decision_cannot_be_overwritten(tmp_path,monkeypatch):
    p=setup(tmp_path,monkeypatch,[.03,-.03]);gate_module.main();old=p.read_bytes()
    assert all(r['headline_reproduced'] for r in json.loads(old)['models'].values())
    with pytest.raises(RuntimeError,match='already recorded'):gate_module.main()
    assert p.read_bytes()==old

def test_incomplete_interval_is_not_a_scientific_failure(tmp_path,monkeypatch):
    p=setup(tmp_path,monkeypatch,[0,0],valid=49)
    with pytest.raises(AssertionError):gate_module.main()
    assert not p.exists()
