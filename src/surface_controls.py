"""Deterministic Unicode-safe perturbations; no model outcomes enter selection."""
import hashlib,random,unicodedata
import regex

def seed_for(*parts):
 return int.from_bytes(hashlib.sha256('|'.join(map(str,parts)).encode()).digest()[:8],'big')

def lexical_words(text):
 return regex.findall(r'[\p{L}\p{M}]+',unicodedata.normalize('NFC',text))

def has_surface_markers(text):
 return any(unicodedata.category(c).startswith('N') or regex.fullmatch(r'\p{Latin}',c) for c in text)

def shuffle_graphemes(text,seed):
 rng=random.Random(seed)
 def word(m):
  units=regex.findall(r'\X',m.group());positions=[i for i,u in enumerate(units) if any(unicodedata.category(c).startswith('L') for c in u)]
  values=[units[i] for i in positions];rng.shuffle(values)
  for i,v in zip(positions,values):units[i]=v
  return ''.join(units)
 return regex.sub(r'\S+',word,text)

def strip_surface(text):
 tokens=[t for t in text.split() if not regex.search(r'\p{Latin}',t)]
 return ' '.join(''.join(c for c in ' '.join(tokens) if not unicodedata.category(c).startswith(('N','P'))).split())

def inject_noise(text,rate,alphabet,seed):
 rng=random.Random(seed);units=regex.findall(r'\X',text)
 eligible=[i for i,u in enumerate(units) if any(unicodedata.category(c).startswith('L') for c in u)]
 count=min(len(eligible),round(rate*len(eligible)));chosen=rng.sample(eligible,count);deleted=0;substituted=0
 for i in chosen:
  if rng.random()<.5:units[i]='';deleted+=1
  else:
   alternatives=[u for u in alphabet if u!=units[i]]
   if alternatives:units[i]=rng.choice(alternatives);substituted+=1
 return ''.join(units),{'eligible_graphemes':len(eligible),'deleted':deleted,'substituted':substituted,'achieved_rate':(deleted+substituted)/max(1,len(eligible))}
