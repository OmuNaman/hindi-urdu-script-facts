import numpy as np
from src.metrics import lape
from src.identity_v4 import selected_fractions,factorial

def test_fraction_reuse_matches_validated_selector():
 p=np.random.default_rng(72).uniform(.01,.9,(7,103,9))
 for f,s in selected_fractions(p).items():assert np.array_equal(s,lape(p,f)['sets'])

def test_identical_target_has_exactly_unit_target_only_jaccard():
 rng=np.random.default_rng(81);a=rng.uniform(.01,.9,(10,300,9));b=rng.uniform(.01,.9,a.shape)
 b[...,2]=a[...,2]
 for r in factorial(a,b):
  if r['language']=='English' and r['comparison']=='target_only' and r['union']:
   assert r['jaccard']==1
