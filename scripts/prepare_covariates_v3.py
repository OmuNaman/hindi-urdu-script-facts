"""Outcome-independent popularity and subject/option surface covariates."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import json,sys,time,requests,hashlib
from rapidfuzz.distance import Levenshtein
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.surface_controls import lexical_words
from prepare_data import BASE,romanize,norm
from prepare_revision_v3 import load_lexicons
OUT=BASE/'data/revision-v3';CACHE=OUT/'wikidata';CACHE.mkdir(exist_ok=True)

def fetch(batch):
 name=CACHE/(hashlib.sha256('|'.join(batch).encode()).hexdigest()+'.json')
 if name.exists():return json.loads(name.read_text())
 for attempt in range(3):
  try:
   response=requests.get('https://www.wikidata.org/w/api.php',params={'action':'wbgetentities','ids':'|'.join(batch),'props':'sitelinks','format':'json'},headers={'User-Agent':'SameWordsThreeScriptsResearch/0.3'},timeout=45);response.raise_for_status();payload=response.json()
   result={q:len(payload.get('entities',{}).get(q,{}).get('sitelinks',{})) if q in payload.get('entities',{}) else None for q in batch};name.write_text(json.dumps(result));return result
  except Exception as e:
   if attempt==2:return {q:None for q in batch}
   time.sleep(1+attempt)

def main():
 facts=[json.loads(x) for x in (BASE/'data/processed/facts.jsonl').read_text(encoding='utf-8').splitlines()];entities=sorted({r['entity'] for r in facts});pop={}
 with ThreadPoolExecutor(max_workers=3) as pool:
  for r in pool.map(fetch,[entities[i:i+40] for i in range(0,len(entities),40)]):pop.update(r)
 (OUT/'entity_popularity.json').write_text(json.dumps(pop,indent=2))
 labels={}
 for lang in ['hi','ur']:
  for file in (BASE/f'data/raw/mlama/{lang}').glob('P*.jsonl'):
   for line in file.read_text(encoding='utf-8').splitlines():
    r=json.loads(line);labels[lang,r['sub_uri']]=norm(r['sub_label'])
 lex=load_lexicons();best={l:{w:sorted(c,key=lambda r:(-c[r],r))[0] for w,c in d.items()} for l,d in lex.items()}
 records=[]
 for r in facts:
  lang=r['source_language']
  if lang not in lex or r['variant']!=('deva' if lang=='hi' else 'urdu'):continue
  subject=labels.get((lang,r['entity']))
  if subject is None:continue
  for rendering,roman in [('uroman',romanize(subject,lang)),('word_composed',' '.join(best[lang].get(w) or romanize(w,lang) for w in lexical_words(subject)))]:
   values=[Levenshtein.normalized_similarity(roman.casefold(),o.casefold()) for o in r['options']]
   records.append({'item_id':r['item_id'],'language':lang,'rendering':rendering,'roman_subject':roman,'subject_option_similarity_max':max(values),'subject_option_similarity_mean':sum(values)/len(values),'sitelink_count':pop.get(r['entity'])})
 (OUT/'surface_covariates.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in records),encoding='utf-8')
 print(json.dumps({'entities':len(pop),'popularity_available':sum(v is not None for v in pop.values()),'surface_covariates':len(records)}))

if __name__=='__main__':main()
