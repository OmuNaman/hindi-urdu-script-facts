from collections import Counter
import regex,numpy as np
from src.surface_controls import lexical_words,shuffle_graphemes,strip_surface,inject_noise,has_surface_markers
from src.geometry_v3 import fit,apply

def test_coverage_excludes_danda_and_blank():
 assert lexical_words('भारत की राजधानी ____ है।')==['भारत','की','राजधानी','है']

def test_shuffle_preserves_graphemes_and_fixed_symbols():
 s='नमस्ते १२३, हिंदी!';t=shuffle_graphemes(s,7)
 assert Counter(regex.findall(r'\X',s))==Counter(regex.findall(r'\X',t))
 assert '१२३,' in t and t.endswith('!')

def test_stripping_roman_is_explicitly_empty():
 assert strip_surface('Bharat १२३ hai!')==''
 assert strip_surface('भारत १२३ ABC है।')=='भारत  है'.replace('  ',' ')
 assert has_surface_markers('भारत १२') and not has_surface_markers('भारत है।')

def test_noise_is_reproducible_and_never_changes_numbers():
 a,d=inject_noise('भारत १२ हिंदी',.5,['का','ना','मा'],9)
 assert (a,d)==inject_noise('भारत १२ हिंदी',.5,['का','ना','मा'],9)
 assert '१२' in a and d['deleted']+d['substituted']==round(.5*d['eligible_graphemes'])

def test_calibration_center_and_rogue_mask():
 rng=np.random.default_rng(1);a=rng.normal(size=(100,100));b=rng.normal(size=(100,100))+2
 a[0,3]=1000;par=fit(a,b,6)
 assert not par[2][3]
 x,y=apply(a,b,par,'both6')
 assert x.shape[1]==99 and np.max(np.abs(x.mean(0)))<1e-10
