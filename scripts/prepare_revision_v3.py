"""Freeze prospective surface controls and corrected word-attestation cohorts."""
from pathlib import Path
from collections import defaultdict,Counter
import json,sys,hashlib,unicodedata,gzip
import regex
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.surface_controls import lexical_words,has_surface_markers,shuffle_graphemes,strip_surface,inject_noise,seed_for
from prepare_data import BASE,norm,romanize,qa_text
OUT=BASE/'data/revision-v3';OUT.mkdir(exist_ok=True)
def read(path):return [json.loads(x) for x in path.read_text(encoding='utf-8').splitlines()]
def write(name,rows):
 (OUT/name).write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf-8')

def load_lexicons():
 lex={}
 for lang in ['hi','ur']:
  counts=defaultdict(Counter)
  for p in (BASE/f'data/raw/dakshina/dakshina_dataset_v1.0/{lang}/lexicons').glob('*.tsv'):
   for line in p.read_text(encoding='utf-8').splitlines():
    word,roman,n=line.split('\t');counts[norm(word)][norm(roman).casefold()]+=int(n)
  lex[lang]=counts
 return lex

def main():
 lex=load_lexicons();best={l:{w:sorted(c,key=lambda r:(-c[r],r))[0] for w,c in d.items()} for l,d in lex.items()}
 natural=[r for r in read(BASE/'data/processed/natural.jsonl') if r['variant'] in ['deva','urdu','roman']]
 facts=read(BASE/'data/processed/facts.jsonl');queries={r['item_id'] for r in read(BASE/'data/revision-v2/paraphrase_requests.jsonl')}
 alphabet={}
 for lang in ['hi','ur']:
  native='deva' if lang=='hi' else 'urdu'
  units=Counter(u for r in natural if r['source_language']==lang and r['variant']==native and r['split']=='calibration' for u in regex.findall(r'\X',r['text']) if any(unicodedata.category(c).startswith('L') for c in u))
  alphabet[lang]=[u for u,n in units.most_common(100)]
 rows=[];surface=[];coverage=[];composition=[];noise=[];clean={}
 for r in natural:
  native='deva' if r['source_language']=='hi' else 'urdu'
  if r['variant']==native:clean[r['item_id']]=not has_surface_markers(r['text'])
  for kind,txt in [('character_shuffled',shuffle_graphemes(r['text'],seed_for('v3',r['item_id'],r['variant']))),('stripped',strip_surface(r['text']))]:
   valid=bool(lexical_words(txt));surface.append({'item_id':r['item_id'],'source_language':r['source_language'],'variant':r['variant'],'condition':kind,'valid':valid,'changed':txt!=r['text']})
   if valid:rows.append({**r,'text':txt,'condition':kind,'provenance':'machine-rendered perturbation of '+r['provenance']})
  if r['variant']==native and r['item_id'] in queries:
   for rate in [.02,.05,.10]:
    txt,detail=inject_noise(r['text'],rate,alphabet[r['source_language']],seed_for('noise',r['item_id'],rate))
    rows.append({**r,'text':txt,'condition':f'noise_{rate}','provenance':'machine-rendered perturbation'})
    noise.append({'item_id':r['item_id'],'dataset':'dakshina','language':r['source_language'],'rate':rate,**detail})
 for r in facts:
  lang=r['source_language']
  if lang not in lex or r['variant']!=('deva' if lang=='hi' else 'urdu'):continue
  words=lexical_words(r['question']);known=sum(w in lex[lang] for w in words);coverage.append({'item_id':r['item_id'],'language':lang,'known_words':known,'total_words':len(words),'coverage':known/max(1,len(words))})
  q=regex.sub(r'[\p{L}\p{M}]+',lambda m:best[lang].get(norm(m.group())) or romanize(m.group(),lang),r['question'])
  text,span=qa_text(q,r['options']);composition.append({**r,'variant':'roman_lexicon_v3','group':f'mlama:{lang}:roman_lexicon_v3','text':text,'question':q,'content_span':span,'condition':'corrected_composition','lexicon_word_coverage':known/max(1,len(words)),'provenance':'machine-rendered composition of human-attested words'})
  for rate in [.02,.05,.10]:
   q,detail=inject_noise(r['question'],rate,alphabet[lang],seed_for('noise',r['item_id'],lang,rate));text,span=qa_text(q,r['options'])
   rows.append({**r,'text':text,'question':q,'content_span':span,'condition':f'noise_{rate}','provenance':'machine-rendered perturbation'})
   noise.append({'item_id':r['item_id'],'dataset':'mlama','language':lang,'rate':rate,**detail})
 rows+=composition
 write('surface_inputs.jsonl',rows);write('surface_retention.jsonl',surface);write('corrected_composition.jsonl',composition);write('word_coverage.jsonl',coverage);write('noise_audit.jsonl',noise)
 (OUT/'clean_subset.json').write_text(json.dumps(clean,indent=2))
 choice={}
 for lang in ['hi','ur']:
  cc=[r for r in coverage if r['language']==lang];full=sum(r['coverage']==1 for r in cc);threshold=1 if full>=100 else .9
  choice[lang]={'threshold':threshold,'fully_attested':full,'at_least_90_percent':sum(r['coverage']>=.9 for r in cc),'selected_ids':[r['item_id'] for r in cc if r['coverage']>=threshold]}
 (OUT/'attested_cohort.json').write_text(json.dumps(choice,indent=2))
 # Unique mappings are tested against ALL attested forms, before the >=2 filter.
 inverse={l:defaultdict(dict) for l in lex}
 for lang,d in lex.items():
  for word,forms in d.items():
   for roman,count in forms.items():inverse[lang][roman][word]=count
 pairs=[]
 for roman in sorted(set(inverse['hi'])&set(inverse['ur'])):
  a,b=inverse['hi'][roman],inverse['ur'][roman]
  if len(a)!=1 or len(b)!=1:continue
  hi,hc=next(iter(a.items()));ur,uc=next(iter(b.items()))
  if min(hc,uc)<2 or min(len(hi),len(ur),len(roman))<3:continue
  pairs.append({'roman':roman,'hi':hi,'ur':ur,'hi_attestations':hc,'ur_attestations':uc})
 write('lexicon_pairs.jsonl',pairs)
 # Extend article mapping to the complete already-encoded pool.
 hard=read(BASE/'data/revision-v2/hard_candidates.jsonl');allnative=[r for r in natural+hard if r['variant']==('deva' if r['source_language']=='hi' else 'urdu')];articles={}
 for lang in ['hi','ur']:
  wanted={norm(r['text']):r['item_id'] for r in allnative if r['source_language']==lang};mapping={}
  path=BASE/f'data/raw/dakshina/dakshina_dataset_v1.0/{lang}/native_script_wikipedia/{lang}.wiki-filt.valid.text.sorted.tsv.gz'
  with gzip.open(path,'rt',encoding='utf-8') as f:
   for line in f:
    fields=line.rstrip('\n').split('\t',6)
    if len(fields)==7 and norm(fields[-1]) in wanted:mapping.setdefault(norm(fields[-1]),fields[0])
  for text,item in wanted.items():articles[item]={'article_id':mapping.get(text),'language':lang}
 (OUT/'article_clusters.json').write_text(json.dumps(articles))
 manifest={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in OUT.iterdir() if p.is_file()}
 (OUT/'input_checksums.json').write_text(json.dumps(manifest,indent=2))
 print(json.dumps({'surface_inputs':len(rows),'composition':len(composition),'attestation':{l:{k:v for k,v in a.items() if k!='selected_ids'} for l,a in choice.items()},'lexicon_pairs':len(pairs),'article_ids':len(articles),'clean':{l:sum(v for k,v in clean.items() if k.startswith('dakshina-'+l)) for l in ['hi','ur']}}))

if __name__=='__main__':main()
