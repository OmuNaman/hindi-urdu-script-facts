import numpy as np
from src.metrics import linear_cka,paired_cosine,retrieval,jaccard,lape,donor_effect

def test_cka_orthogonal_invariance_and_permutation_control():
 r=np.random.default_rng(42);x=r.normal(size=(150,16));q,_=np.linalg.qr(r.normal(size=(16,16)))
 assert abs(linear_cka(x,x@q*3+7)-1)<1e-10
 assert linear_cka(x,x[r.permutation(len(x))])<.25

def test_cka_degenerate_is_undefined():
 assert np.isnan(linear_cka(np.ones((4,3)),np.ones((4,3))))

def test_retrieval_checks_alignment():
 x=np.eye(30);assert retrieval(x,x)['forward']==1
 assert retrieval(x,np.roll(x,1,axis=0))['forward']==0

def test_empty_feature_sets_are_not_agreement():
 assert np.isnan(jaccard([False,False],[False,False]))
 assert jaccard([1,1,0],[0,1,1])==1/3

def test_lape_known_selective_units_and_dead_units():
 p=np.zeros((2,100,3));p[:]=.1;p[0,0]=[1,0,0];p[1,2]=[0,1,0];p[1,3]=0
 r=lape(p)
 assert r['sets'][0,0,0] and r['sets'][1,2,1]
 assert r['n_selected']==2 and not r['sets'][1,3].any()

def test_recovery_excludes_nonpositive_or_small_denominators():
 e=donor_effect(np.array([2,1,1]),np.array([1,1,2]),np.array([1.5,2,3]))
 assert e['recovery'][0]==.5 and np.isnan(e['recovery'][1:]).all()
