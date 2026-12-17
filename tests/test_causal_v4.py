import numpy as np
from src.causal_design_v4 import select_facts,window_layers,bootstrap_mean,holm,overall_decision
from src.subject_patch_v4 import subject_positions,alignment

def test_final_window_formula_and_mean_not_peak():
    assert window_layers(36).tolist()==list(range(4,13))
    assert window_layers(32).tolist()==list(range(4,11))
    assert window_layers(42).tolist()==list(range(5,15))
    assert window_layers(28).tolist()==list(range(3,10))
    x=np.array([[4.,0.,-1.],[0.,0.,0.]])
    assert bootstrap_mean(x.mean(1),resamples=100)['mean']==.5

def test_final_asymmetric_overall_rule():
    assert overall_decision([1]*5,[1]*3+[0]*2)=='partial'
    assert overall_decision([1]*3+[0]*2,[1]*5)=='not confirmed'
    assert overall_decision([1]*4+[0],[0]+[1]*4)=='confirmed'

def test_holm_and_bootstrap_null():
    assert np.allclose(holm([.04,.02]),[.04,.04])
    assert np.allclose(holm([.049,.03]),[.06,.06])
    result=bootstrap_mean(np.zeros(10))
    assert result['p']==1 and result['lower_one_sided']==0
    result=bootstrap_mean(np.ones(10))
    assert result['lower_one_sided']==1 and result['p']==1/2001

def test_mark_tokens_and_span_alignment():
    assert subject_positions('x a\u0301 z',[2,4],[(0,1),(2,3),(3,4),(5,6)])==[1,2]
    assert alignment(3,1)==[2]
    assert alignment(2,3)==[0,1,1]
    assert alignment(4,4)==[0,1,2,3]

def test_selection_exclusion_shortfall_and_unique_options():
    joined={r:{(f'{r}s{i}',f'o{i}'): {'en':{'obj_label':f'label{i}'},'hi':{}}
               for i in range(n)} for r,n in [('a',4),('b',9)]}
    selected,audit=select_facts(joined,['a','b'],{'as0'}, {('a','as1','o1')},
                               n_facts=8,per_relation=4)
    assert [r['selected'] for r in audit]==[2,6]
    assert len(selected)==8
    assert not any(s['key'][0] in ['as0','as1'] for s in selected)
    assert all(len({k[1] for k in s['choices']})==4 for s in selected)
    assert selected==select_facts(joined,['a','b'],{'as0'},{('a','as1','o1')},n_facts=8,per_relation=4)[0]
