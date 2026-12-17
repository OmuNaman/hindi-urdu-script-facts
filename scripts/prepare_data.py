from pathlib import Path
import sys,json,random,hashlib,re,unicodedata,pickle
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
from hutrans_compat import Transliterator
import uroman

BASE=Path(__file__).resolve().parents[1];OUT=BASE/'data/processed';OUT.mkdir(parents=True,exist_ok=True)
SEED=20260929;rng=random.Random(SEED);romanizer=uroman.Uroman()
trans={l:Transliterator(l) for l in ('hi','ur')}

def norm(s):return ' '.join(unicodedata.normalize('NFC',s).split())
def romanize(s,lang):return norm(romanizer.romanize_string(s,lcode='hin' if lang=='hi' else 'urd'))
def variants(native,lang,attested=None):
 cross=norm(trans[lang].convert(native))
 return {'deva':native if lang=='hi' else cross,'urdu':native if lang=='ur' else cross,
         'roman':attested if attested is not None else romanize(native,lang),
         **({'roman_auto':romanize(native,lang)} if attested is not None else {})}
def write(name,rows):
 p=OUT/name;p.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf-8')
 return {'name':name,'rows':len(rows),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}

def natural():
 rows=[];audit={}
 for lang in ('hi','ur'):
  p=BASE/f'data/raw/dakshina/dakshina_dataset_v1.0/{lang}/romanized/{lang}.romanized.rejoined.tsv'
  seen=set();candidates=[];raw=0
  for i,line in enumerate(p.read_text(encoding='utf-8').splitlines()):
   raw+=1;parts=line.split('\t')
   if len(parts)!=2:continue
   a,b=map(norm,parts)
   if a in seen or not 5<=len(a.split())<=24 or len(a)>240 or not b:continue
   seen.add(a);candidates.append((i,a,b))
  rng.shuffle(candidates);picked=candidates[:1000]
  for j,(line,a,b) in enumerate(picked):
   vs=variants(a,lang,b)
   # Reorder words in native script without inventing new lexical content.
   words=a.split();random.Random(SEED+line).shuffle(words);vs['shuffled']=' '.join(words)
   item=f'dakshina-{lang}-{line}'
   for v,text in vs.items():
    rows.append({'item_id':item,'dataset':'dakshina','source_language':lang,'variant':v,
                 'group':f'dakshina:{lang}:{v}','text':text,'split':'calibration' if j<200 else 'evaluation',
                 'provenance':'human_attested' if v in ('roman',('deva' if lang=='hi' else 'urdu')) else 'machine_unreviewed',
                 'source_line_0based':line,'register_label':None})
   if j%200==0:print('natural',lang,j,flush=True)
  audit[lang]={'raw_lines':raw,'unique_eligible':len(candidates),'selected':len(picked)}
 return rows,audit

def qa_text(q,options):
 prefix='Choose the correct option. Reply with one letter: A, B, C, or D.\nQuestion: '
 text=prefix+q+'\n'+'\n'.join(f'{letter}. {o}' for letter,o in zip('ABCD',options))+'\nAnswer:'
 return text,[len(prefix),len(prefix)+len(q)]

def factual():
 root=BASE/'data/raw/mlama';rows=[];audit={};allfacts=[]
 # Exclude multi-valued subject/relation pairs to avoid penalizing another correct object.
 relations=['P36','P19','P20','P17','P27','P30','P37','P103','P140','P159']
 templates={l:{x['relation']:x['template'] for x in map(json.loads,(root/l/'templates.jsonl').read_text(encoding='utf-8').splitlines())} for l in ('hi','ur','en')}
 for rel in relations:
  by={};multi=set()
  for l in ('hi','ur','en'):
   data=[json.loads(x) for x in (root/l/f'{rel}.jsonl').read_text(encoding='utf-8').splitlines()]
   objects=defaultdict(set)
   for r in data:objects[r['sub_uri']].add(r['obj_uri'])
   multi.update(s for s,o in objects.items() if len(o)>1)
   by[l]={(x['sub_uri'],x['obj_uri']):x for x in data}
  keys=sorted(set.intersection(*(set(x) for x in by.values())))
  keys=[k for k in keys if k[0] not in multi];rng.shuffle(keys)
  keys=keys[:60];audit[rel]={'eligible_common_single_answer':len(set.intersection(*(set(x) for x in by.values()))),'selected':len(keys),'multivalued_subjects_excluded':len(multi)}
  for k in keys:
   pool=[kk for kk in keys if kk[1]!=k[1]]
   if len(set(kk[1] for kk in pool))<3:continue
   rng.shuffle(pool);distr=[];used={k[1]}
   for kk in pool:
    if kk[1] not in used:distr.append(kk);used.add(kk[1])
    if len(distr)==3:break
   choices=[k]+distr;rng.shuffle(choices)
   options=[by['en'][kk]['obj_label'] for kk in choices]
   if len(set(options))!=4:continue
   ans=choices.index(k);item=f'mlama:{rel}:{k[0]}:{k[1]}'
   # Same candidate list under clean and subject-corrupted prompts.
   corrupt_key=distr[0]
   for lang in ('hi','ur'):
    template=templates[lang].get(rel,'')
    if not template or '[X]' not in template or '[Y]' not in template:continue
    clean=norm(template.replace('[X]',by[lang][k]['sub_label']).replace('[Y]','____'))
    corrupt=norm(template.replace('[X]',by[lang][corrupt_key]['sub_label']).replace('[Y]','____'))
    vs=variants(clean,lang);cv=variants(corrupt,lang)
    for v,q in vs.items():
     text,span=qa_text(q,options);ctext,cspan=qa_text(cv[v],options)
     rows.append({'item_id':item,'dataset':'mlama','source_language':lang,'variant':v,'group':f'mlama:{lang}:{v}',
                  'text':text,'question':q,'content_span':span,'options':options,'answer_index':ans,
                  'corrupt_text':ctext,'corrupt_content_span':cspan,'corrupt_answer_index':choices.index(corrupt_key),
                  'entity':k[0],'object':k[1],'relation':rel,'split':'evaluation','provenance':'native_template' if v==('deva' if lang=='hi' else 'urdu') else 'machine_unreviewed'})
   enq=norm(templates['en'][rel].replace('[X]',by['en'][k]['sub_label']).replace('[Y]','____'))
   text,span=qa_text(enq,options)
   rows.append({'item_id':item,'dataset':'mlama','source_language':'en','variant':'english','group':'mlama:en:english',
                'text':text,'question':enq,'content_span':span,'options':options,'answer_index':ans,'entity':k[0],
                'object':k[1],'relation':rel,'split':'evaluation','provenance':'native_template'})
  print('facts',rel,len(rows),flush=True)
 return rows,audit

def arithmetic():
 words={
 'deva':'शून्य एक दो तीन चार पाँच छह सात आठ नौ दस ग्यारह बारह तेरह चौदह पंद्रह सोलह सत्रह अठारह उन्नीस बीस'.split(),
 'urdu':'صفر ایک دو تین چار پانچ چھ سات آٹھ نو دس گیارہ بارہ تیرہ چودہ پندرہ سولہ سترہ اٹھارہ انیس بیس'.split(),
 'roman':'shunya ek do teen chaar paanch chhah saat aath nau das gyarah barah terah chaudah pandrah solah satrah atharah unnees bees'.split()}
 templates={
 'hindi':{'deva':'{a} और {b} का योग कितना है?','urdu':'{a} اور {b} کا یوگ کتنا ہے؟','roman':'{a} aur {b} ka yog kitna hai?'},
 'urdu':{'deva':'{a} और {b} का मजमूआ कितना है?','urdu':'{a} اور {b} کا مجموعہ کتنا ہے؟','roman':'{a} aur {b} ka majmua kitna hai?'},
 'paraphrase':{'deva':'{a} में {b} जोड़ने पर कितना मिलता है?','urdu':'{a} میں {b} جوڑنے پر کتنا ملتا ہے؟','roman':'{a} mein {b} jodne par kitna milta hai?'}}
 combos=[(a,b) for a in range(1,21) for b in range(a,21)];rng.shuffle(combos);rows=[]
 for a,b in combos[:180]:
  val=a+b;options=rng.sample([x for x in range(2,41) if x!=val],3)+[val];rng.shuffle(options)
  for register in templates:
   for v in ('deva','urdu','roman'):
    q=templates[register][v].format(a=words[v][a],b=words[v][b]);text,span=qa_text(q,list(map(str,options)))
    rows.append({'item_id':f'arithmetic:{a}:{b}','dataset':'arithmetic','source_language':register,'variant':v,
                 'group':f'arithmetic:{register}:{v}','text':text,'question':q,'content_span':span,'options':list(map(str,options)),
                 'answer_index':options.index(val),'a':a,'b':b,'answer':val,'split':'evaluation','provenance':'constructed_unreviewed'})
 return rows

def backgrounds():
 rows=[]
 for lang in ('en','es','fr','de','ru','bn','ja','ko','zh'):
  p=BASE/f'references/verma/data/multilingual_datasets/flores_plus/{lang}-dev.pkl'
  ds=pickle.loads(p.read_bytes())
  eligible=[r for r in ds if 5<=len(r['text'].split())<=30 and len(r['text'])<220]
  random.Random(SEED).shuffle(eligible)
  for r in eligible[:100]:
   rows.append({'item_id':f'flores:{lang}:{r["id"]}','dataset':'background','source_language':lang,'variant':'native',
                'group':f'background:{lang}:native','text':norm(r['text']),'split':'calibration','provenance':'upstream_reference_snapshot'})
 return rows

if __name__=='__main__':
 nat,na=natural();fa,ma=factual();ar=arithmetic();bg=backgrounds()
 manifest=[write('natural.jsonl',nat),write('facts.jsonl',fa),write('arithmetic.jsonl',ar),write('background.jsonl',bg)]
 audit={'seed':SEED,'natural':na,'facts':ma,'files':manifest,'human_review_completed':False}
 (OUT/'audit.json').write_text(json.dumps(audit,indent=2));print(json.dumps(audit,indent=2))
