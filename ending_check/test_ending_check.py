"""Outcome-free checks of input isolation, span preservation, and estimands."""
from copy import deepcopy
import json
from pathlib import Path
import numpy as np
import pytest
from ending_check.design import (ROOT, COHORT, RELATIONS, URDU_ENDINGS, IMMUTABLE,
    corrected_row, digest, read_jsonl, validate_cohort)
from ending_check.analyze import accuracy_summary, matrix, canonical_check
from src.causal_design_v4 import window_layers, bootstrap_mean
from src.subject_patch_v4 import subject_positions


@pytest.fixture(scope='module')
def inputs():
    return (read_jsonl(ROOT/COHORT),read_jsonl(ROOT/'ending_check/inputs/corrected.jsonl'),
            read_jsonl(ROOT/'ending_check/inputs/uroman.jsonl'))


def test_complete_paired_cohort_and_frozen_hashes(inputs):
    original,corrected,uro=inputs
    validate_cohort(original,['deva','roman','urdu']);validate_cohort(corrected,['deva','roman','urdu'])
    validate_cohort(uro,['uroman'])
    m=json.loads((ROOT/'ending_check/inputs/manifest.json').read_text(encoding='utf8'))
    for p,h in {**m['source_sha256'],**m['prepared_sha256']}.items():assert digest(ROOT/p)==h
    assert len(m['models'])==5 and sum(m['relation_counts'].values())==250


def test_unrelated_donors_are_exactly_preserved_across_scripts(inputs):
    ids={r['item_id'] for r in inputs[0]}
    specs=json.loads((ROOT/'configs/models.json').read_text())
    for spec in specs:
        old=read_jsonl(ROOT/'results/causal-v4'/spec['id'].replace('/','--')/'baselines.jsonl')
        by={(r['target_script'],r['item_id']):r for r in old}
        for i in ids:
            donors={by[v,i]['unrelated_donor_item_id'] for v in ['deva','roman','urdu']}
            assert len(donors)==1 and next(iter(donors)) in ids and i not in donors


def test_actual_subject_offsets_after_ending_edits(inputs):
    # Use character-granular offsets to exercise the real L/M/N span rule,
    # including names with marks, spaces and punctuation.
    for a,b in zip(inputs[0],inputs[1]):
        for prefix in ('','corrupt_'):
            def positions(r):
                text=r[prefix+'text']
                return subject_positions(text,r[prefix+'subject_span'],[(j,j+1) for j in range(len(text))])
            assert positions(a)==positions(b) and positions(a)


def test_only_allowed_terminal_edit_and_no_in_place_mutation(inputs):
    original,corrected,_=inputs
    for a,b in zip(original,corrected):
        untouched=deepcopy(a);assert corrected_row(a)==b;assert a==untouched
        assert all(a[k]==b[k] for k in IMMUTABLE)
        for pre in ('','corrupt_'):
            q=a[pre+'question'];new=b[pre+'question']
            oldend,newend= ('।','.') if a['variant']=='roman' else URDU_ENDINGS[a['relation']]
            if a['variant']=='deva':assert a==b;continue
            assert q.endswith(oldend) and new.endswith(newend)
            assert q[:-len(oldend)]==new[:-len(newend)]
            sa,ea=a[pre+'content_span'];sb,eb=b[pre+'content_span']
            assert a[pre+'text'][:sa]==b[pre+'text'][:sb]
            assert a[pre+'text'][ea:]==b[pre+'text'][eb:]


def test_unexpected_ending_fails_closed(inputs):
    r=deepcopy(next(r for r in inputs[0] if r['variant']=='urdu'))
    r['question']+='x'
    with pytest.raises(AssertionError):corrected_row(r)


def test_uroman_shared_id_options_and_subject_spans(inputs):
    native={r['item_id']:r for r in inputs[0] if r['variant']=='deva'}
    for r in inputs[2]:
        n=native[r['item_id']]
        for key in ['options','answer_index','corrupt_answer_index','entity','object','relation']:
            assert r[key]==n[key]
        assert r['question'].endswith('.')
        for prefix in ('','corrupt_'):
            text=r[prefix+'text'];span=r[prefix+'subject_span']
            offsets=[(j,j+1) for j in range(len(text))]
            pos=subject_positions(text,span,offsets)
            assert pos and min(pos)>=span[0] and max(pos)<span[1]


def test_all_layer_windows_use_the_original_depth_rule():
    assert window_layers(36).tolist()==list(range(4,13))
    assert window_layers(32).tolist()==list(range(4,11))
    assert window_layers(42).tolist()==list(range(5,15))
    assert window_layers(28).tolist()==list(range(3,10))


def test_accuracy_counts_rescues_and_harms_not_peak_or_average_logits():
    # Fact A starts correct and is harmed in one layer; B starts wrong and is
    # rescued in both layers; C stays wrong. Net is +1/6, not 1/3 or 2/3.
    s=accuracy_summary([1,0,0],[[1,0],[1,1],[0,0]])
    assert np.allclose(s['net'],[-.5,1,0]);assert s['net'].mean()==pytest.approx(1/6)
    assert s['harm_all'].mean()==pytest.approx(1/6)
    assert s['rescue_all'].mean()==pytest.approx(1/3)
    assert s['harm_conditional'].tolist()==[.5]
    assert s['rescue_conditional'].tolist()==[1,0]
    assert bootstrap_mean(s['net'])==bootstrap_mean(np.array([-.5,1.,0.]))


def test_matrix_requires_each_fact_layer_once():
    rr=[dict(item_id=i,layer=l,target_script='roman',recipient='clean',donor='deva',correct=v)
        for i,l,v in [('a',4,1),('a',5,0),('b',4,0),('b',5,1)]]
    assert matrix(rr,['a','b'],[4,5],'roman','clean','deva','correct').tolist()==[[1,0],[0,1]]
    with pytest.raises(AssertionError):matrix(rr[:-1],['a','b'],[4,5],'roman','clean','deva','correct')
    with pytest.raises(AssertionError):matrix(rr+rr[:1],['a','b'],[4,5],'roman','clean','deva','correct')


def test_donor_state_diagnostic_does_not_round_away_bf16_difference():
    import torch
    from ending_check.runner import state_diagnostic
    a=[torch.tensor([1.,2.],dtype=torch.bfloat16)]
    assert state_diagnostic(a,a)['exactly_equal']
    b=[torch.tensor([1.,2.015625],dtype=torch.bfloat16)]
    diagnostic=state_diagnostic(a,b)
    assert not diagnostic['exactly_equal'] and diagnostic['changed_elements']==1
    assert diagnostic['max_absolute_difference']==0.015625


def test_original_summary_check_detects_interval_or_mean_change():
    value={'mean':.1,'lo':.02,'hi':.2,'p':.04}
    old={k:str(v) for k,v in value.items()}
    assert canonical_check(value,old)['passes']
    assert not canonical_check({**value,'lo':.01},old)['passes']
