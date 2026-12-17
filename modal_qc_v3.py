"""CPU-only automatic transliteration proxies; never human validation."""
from pathlib import Path
import io,json,zipfile
import modal
app=modal.App('samewords-qc-v3')
image=(modal.Image.debian_slim(python_version='3.10').apt_install('build-essential')
 .pip_install('numpy==1.23.5','scipy==1.10.1','Cython==0.29.37','pbr','six','future','wxconv','regex','rapidfuzz','aksharamukha')
 .add_local_dir('references/indic-trans','/opt/indic-trans',copy=True,ignore=['.git'])
 .run_commands('cd /opt/indic-trans && python setup.py build_ext --inplace')
 .add_local_dir('references/hutrans','/root/references/hutrans',ignore=['.git'])
 .add_local_dir('scripts','/root/scripts'))

@app.function(image=image,cpu=4,memory=8192,timeout=5400,retries=0,max_containers=1,scaledown_window=2)
def quality(rows,pairs,vocab):
 import sys,time,unicodedata,regex
 sys.path.insert(0,'/root/scripts');sys.path.insert(0,'/opt/indic-trans')
 from hutrans_compat import Transliterator as Hu
 from indictrans import Transliterator as Indic
 from aksharamukha import transliterate
 from rapidfuzz.distance import Levenshtein
 start=time.time();hu={l:Hu(l) for l in ['hi','ur']};it={l:Indic(source='hin' if l=='hi' else 'urd',target='urd' if l=='hi' else 'hin',build_lookup=True) for l in ['hi','ur']}
 vocab={l:set(v) for l,v in vocab.items()}
 def normalize(s):return ' '.join(unicodedata.normalize('NFC',s).split())
 def error(a,b):return Levenshtein.distance(a,b)/max(1,len(b))
 paired=[];sentence=[];failures=[]
 for j,p in enumerate(pairs):
  for lang,target in [('hi','ur'),('ur','hi')]:
   pred=normalize(hu[lang].convert(p[lang]));ref=normalize(p[target]);paired.append({**p,'direction':lang+'-'+target,'hutrans':pred,'exact':pred==ref,'edits':Levenshtein.distance(pred,ref),'reference_characters':len(ref),'cer':error(pred,ref)})
  if j%500==0:print('lexicon audit',j,'/',len(pairs),flush=True)
 for j,r in enumerate(rows):
  lang=r['source_language'];target='ur' if lang=='hi' else 'hi';native=normalize(r['native_text']);outputs={'hutrans':normalize(r['third_script'])}
  for tool,fn in [('indictrans',lambda:it[lang].transform(native)),('aksharamukha',lambda:transliterate.process('Devanagari' if lang=='hi' else 'Urdu','Urdu' if lang=='hi' else 'Devanagari',native))]:
   try:outputs[tool]=normalize(fn())
   except Exception as e:failures.append({'item_id':r['item_id'],'language':lang,'tool':tool,'error':type(e).__name__+': '+str(e)[:160]})
  agreement={};consensus=False;hutrans_consensus=False
  tools=sorted(outputs)
  for a in range(len(tools)):
   for b in range(a+1,len(tools)):
    ta,tb=tools[a],tools[b];x,y=outputs[ta],outputs[tb];cer=max(error(x,y),error(y,x));match=x==y
    agreement[ta+'__'+tb]={'exact':match,'symmetric_cer':cer}
    if match or cer<.05:
     consensus=True
     if 'hutrans' in [ta,tb]:hutrans_consensus=True
  words=regex.findall(r'[\p{L}\p{M}]+',outputs['hutrans']);coverage=sum(w in vocab[target] for w in words)/max(1,len(words))
  roundtrip=None
  if r['dataset'] in ['dakshina','mlama']:
   rt=normalize(hu[target].convert(outputs['hutrans']));roundtrip={'text':rt,'exact':rt==native,'cer':error(rt,native),'edits':Levenshtein.distance(rt,native),'reference_characters':len(native)}
  sentence.append({**r,'outputs':outputs,'tool_agreement':agreement,'any_consensus':consensus,'hutrans_consensus':hutrans_consensus,'target_lexicon_coverage':coverage,'roundtrip':roundtrip})
  if j%500==0:print('tool agreement',j,'/',len(rows),'seconds',round(time.time()-start),flush=True)
 summary={'rows':len(sentence),'lexicon_pairs':len(pairs),'tool_failures':len(failures),'seconds':time.time()-start,'human_validated':False,'warning':'Tool agreement, target vocabulary and round trip are automatic proxies; shared training origins and homographs can inflate agreement.'}
 buf=io.BytesIO()
 with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
  for name,data in [('lexicon_quality.jsonl',paired),('tool_quality.jsonl',sentence)]:z.writestr(name,''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in data))
  z.writestr('tool_failures.json',json.dumps(failures,indent=2));z.writestr('run.json',json.dumps(summary,indent=2))
 return summary,buf.getvalue()

@app.local_entrypoint()
def main():
 import sys
 sys.path.insert(0,'scripts')
 # Lexicons are loaded directly; do not import the data-preparation environment.
 vocab={}
 for lang in ['hi','ur']:
  vocab[lang]=sorted({line.split('\t')[0] for p in Path(f'data/raw/dakshina/dakshina_dataset_v1.0/{lang}/lexicons').glob('*.tsv') for line in p.read_text(encoding='utf-8').splitlines()})
 groups={}
 for name in ['data/processed/natural.jsonl','data/processed/facts.jsonl','data/revision-v2/hard_candidates.jsonl']:
  for line in Path(name).read_text(encoding='utf-8').splitlines():
   r=json.loads(line)
   if r['source_language'] in ['hi','ur'] and r['variant'] in ['deva','urdu']:groups.setdefault((r['item_id'],r['source_language']),{})[r['variant']]=r
 rows=[]
 for (item,lang),g in groups.items():
  native='deva' if lang=='hi' else 'urdu';cross='urdu' if lang=='hi' else 'deva';r=g[native]
  # Natural rows retain their identity even when also in the broader pool.
  dataset='mlama' if item.startswith('mlama:') else ('dakshina' if r.get('dataset')=='dakshina' else 'hard_retrieval')
  if item in json.loads(Path('data/revision-v3/clean_subset.json').read_text()):dataset='dakshina'
  rows.append({'item_id':item,'source_language':lang,'dataset':dataset,'native_text':r.get('question',r['text']),'third_script':g[cross].get('question',g[cross]['text'])})
 pairs=[json.loads(x) for x in Path('data/revision-v3/lexicon_pairs.jsonl').read_text(encoding='utf-8').splitlines()]
 summary,artifact=quality.remote(rows,pairs,vocab);out=Path('results/quality-v3');out.mkdir(exist_ok=True)
 with zipfile.ZipFile(io.BytesIO(artifact)) as z:z.extractall(out)
 print(json.dumps(summary))
