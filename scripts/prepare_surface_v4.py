"""Freeze strong retrieval controls without consulting model outputs."""
from pathlib import Path
from collections import defaultdict
import hashlib,json,sys,unicodedata
import regex
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.surface_controls_v4 import derange,sentence_shuffle,replace_words,unchanged_audit
from src.surface_controls import seed_for
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'data/revision-v4'
def read(p):return [json.loads(x) for x in p.read_text(encoding='utf-8').splitlines()]

def main():
 if (OUT/'surface_inputs.jsonl').exists():raise RuntimeError('Frozen surface inputs already exist')
 lex={}
 for lang,native in [('hi','deva'),('ur','urdu')]:
  vocab={native:set(),'roman':set()}
  for p in (ROOT/f'data/raw/dakshina/dakshina_dataset_v1.0/{lang}/lexicons').glob('*.tsv'):
   for line in p.read_text(encoding='utf-8').splitlines():
    a,b,_=line.split('\t');vocab[native].update(regex.findall(r'[\p{L}\p{M}]+',unicodedata.normalize('NFC',a)))
    vocab['roman'].update(regex.findall(r'[\p{L}\p{M}]+',unicodedata.normalize('NFC',b).casefold()))
  for v,words in vocab.items():
   bins=defaultdict(list)
   for w in sorted(words):bins[len(regex.findall(r'\X',w))].append(w)
   lex[lang,v]=bins
 natural=[r for r in read(ROOT/'data/processed/natural.jsonl')
          if r['variant'] in ['roman','deva' if r['source_language']=='hi' else 'urdu']]
 old={(r['item_id'],r['variant']):r for r in read(ROOT/'data/revision-v3/surface_inputs.jsonl')
      if r['condition']=='character_shuffled' and r['dataset']=='dakshina'}
 rows=[];audit=[]
 for r in natural:
  def seed(kind):return seed_for('v4',r['item_id'],r['variant'],kind)
  values={'deranged':derange(r['text'],seed('deranged')),
          'sentence_shuffled':sentence_shuffle(r['text'],seed('sentence_shuffled')),
          'protected_shuffled':sentence_shuffle(r['text'],seed('protected_shuffled'),True)}
  replaced,detail=replace_words(r['text'],lex[r['source_language'],r['variant']],seed('random_same_length'))
  values['random_same_length']=replaced
  for kind,text in values.items():
   rows.append({**r,'condition':kind,'text':text,'provenance':'machine_perturbation_no_human_review'})
   if kind=='random_same_length':audit.append({'item_id':r['item_id'],'language':r['source_language'],'variant':r['variant'],'condition':kind,**detail})
  for kind,text in [('within_word',old[r['item_id'],r['variant']]['text']),('deranged',values['deranged'])]:
   for a in unchanged_audit(r['text'],text):audit.append({'item_id':r['item_id'],'language':r['source_language'],'variant':r['variant'],'condition':kind,**a})
 for name,values in [('surface_inputs.jsonl',rows),('surface_word_audit.jsonl',audit)]:
  (OUT/name).write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in values),encoding='utf-8')
 manifest={'rows':len(rows),'pairs_per_condition':len(natural)//2,'conditions':sorted({r['condition'] for r in rows}),
           'sha256':{n:hashlib.sha256((OUT/n).read_bytes()).hexdigest() for n in ['surface_inputs.jsonl','surface_word_audit.jsonl']}}
 (ROOT/'configs/surface_v4_manifest.json').write_text(json.dumps(manifest,indent=2));print(json.dumps(manifest,indent=2))
if __name__=='__main__':main()
