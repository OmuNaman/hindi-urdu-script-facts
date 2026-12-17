import importlib.util
from pathlib import Path
import numpy as np
from analyze_saved_v6 import dice, adjusted_slope

def test_word_overlap_is_multiset_and_unicode_normalized():
    assert dice('a a b', 'a b b') == 2/3
    assert dice('Cafe\u0301', 'CAFÉ') == 1
    assert dice('हिंदी भाषा', 'हिंदी भाषा') == 1
    assert dice('الف ب', 'ج د') == 0

def test_relation_adjustment_removes_relation_confounding():
    x=np.tile(np.linspace(0,1,30),2)
    relations=np.repeat(['a','b'],30)
    y=3*x+10*(relations=='b')
    r=adjusted_slope(x,y,relations)
    assert np.isclose(r['slope'],3)
    assert np.isclose(r['lo'],3) and np.isclose(r['hi'],3)
    assert r['rank_deficient_resamples']==0

def test_empty_unit_sets_are_undefined_and_paired_difference_interval():
    path=Path(__file__).resolve().parents[1]/'scripts/factorial_v6.py'
    spec=importlib.util.spec_from_file_location('factorial_test',path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    assert module.overlap(set(),set()) is None
    assert module.overlap({1,2},{1,2})==1
    # A paired constant contrast must have a degenerate interval, even if the
    # individual estimates that produced it vary between bootstrap draws.
    rows=[{'replicate':i,'condition':'difference','value':.25} for i in range(51)]
    result=module.summarize(rows,['condition'])[0]
    assert result['lower']==result['upper']==.25
    rows[-1]['value']=None
    result=module.summarize(rows,['condition'])[0]
    assert result['lower'] is None and result['valid_resamples']==49
