from collections import Counter
import regex
from src.surface_controls_v4 import derange,sentence_shuffle,replace_words

def test_all_changeable_words_change_and_inventory_is_retained():
 s='राम के घर 123 aa ab abc कक'
 t=derange(s,42)
 assert Counter(s)==Counter(t)
 for a,b in zip(regex.findall(r'[\p{L}\p{M}]+',s),regex.findall(r'[\p{L}\p{M}]+',t)):
  if len(set(regex.findall(r'\X',a)))>1:assert a!=b

def test_full_and_protected_shuffle_preserve_required_cues():
 s='राम हिंदी xyz 123, उर्दू!'
 assert Counter(sentence_shuffle(s,37))==Counter(s)
 t=sentence_shuffle(s,37,True)
 assert Counter(t)==Counter(s) and 'xyz 123,' in t
 assert sentence_shuffle('all Roman words 123!',1,True)=='all Roman words 123!'

def test_random_words_preserve_grapheme_lengths_and_report_unavailable():
 s='ab cdef z';out,a=replace_words(s,{2:['ab','xy'],4:['klmn']},1)
 assert out=='xy klmn z' and a['missing_length_bin']==1 and a['changed']==2
