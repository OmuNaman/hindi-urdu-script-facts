"""Stronger outcome-free controls for grapheme, word-length and position cues."""
from collections import Counter
import random,unicodedata
import regex
from .surface_controls import seed_for

def derange(text,seed):
 rng=random.Random(seed)
 def change(m):
  units=regex.findall(r'\X',m.group())
  if len(set(units))<2:return m.group()
  for _ in range(64):
   shuffled=units.copy();rng.shuffle(shuffled)
   if shuffled!=units:return ''.join(shuffled)
  for k in range(1,len(units)):
   shuffled=units[k:]+units[:k]
   if shuffled!=units:return ''.join(shuffled)
  raise AssertionError('Distinct units always admit a changed rotation')
 return regex.sub(r'[\p{L}\p{M}]+',change,text)

def sentence_shuffle(text,seed,protect=False):
 rng=random.Random(seed);units=regex.findall(r'\X',text)
 if not protect:
  rng.shuffle(units);return ''.join(units)
 # Preserve entire Latin-containing whitespace tokens, every digit and all
 # non-letter positions. Shuffle eligible letter/mark graphemes across words.
 protected=set()
 for m in regex.finditer(r'\S+',text):
  if regex.search(r'\p{Latin}',m.group()):protected.update(range(m.start(),m.end()))
 offsets=[];offset=0
 for u in units:offsets.append(offset);offset+=len(u)
 ix=[i for i,u in enumerate(units) if not any(o in protected for o in range(offsets[i],offsets[i]+len(u)))
     and all(unicodedata.category(c)[0] in 'LM' for c in u)]
 values=[units[i] for i in ix];rng.shuffle(values)
 for i,v in zip(ix,values):units[i]=v
 return ''.join(units)

def replace_words(text,lexicon,seed):
 rng=random.Random(seed);audit={'words':0,'missing_length_bin':0,'unavoidable_unchanged':0,'changed':0}
 def replace(m):
  word=m.group();n=len(regex.findall(r'\X',word));audit['words']+=1
  candidates=lexicon.get(n,[])
  if not candidates:audit['missing_length_bin']+=1;return word
  candidates=[w for w in candidates if w!=word]
  if not candidates:audit['unavoidable_unchanged']+=1;return word
  audit['changed']+=1;return rng.choice(candidates)
 return regex.sub(r'[\p{L}\p{M}]+',replace,text),audit

def unchanged_audit(original,changed):
 a=regex.findall(r'[\p{L}\p{M}]+',original);b=regex.findall(r'[\p{L}\p{M}]+',changed)
 rows=[]
 if len(a)!=len(b):return [{'grapheme_length':None,'words':len(a),'unchanged':None,'aligned_words':False}]
 for x,y in zip(a,b):
  units=regex.findall(r'\X',x)
  rows.append({'grapheme_length':len(units),'words':1,'unchanged':int(x==y),
               'aligned_words':True,'all_identical_graphemes':len(set(units))<2})
 return rows
