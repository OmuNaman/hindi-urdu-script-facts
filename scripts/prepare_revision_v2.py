"""Fixed annotation samples, broader BM25 pool, and subject-span causal cohort."""
from pathlib import Path
from collections import defaultdict,Counter
import json,random,math,csv,unicodedata,sys
from prepare_data import BASE,norm,variants,qa_text
OUT=BASE/'data/revision-v2';OUT.mkdir(exist_ok=True)
REVIEW=BASE.parents[1]/'outputs/revision-v2/native_review';REVIEW.mkdir(parents=True,exist_ok=True)
SEED=20260930
def read(p):return [json.loads(x) for x in p.read_text(encoding='utf-8').splitlines()]
def write(name,rows):
 (OUT/name).write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf-8')
def csvout(name,rows):
 with (REVIEW/name).open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
def words(s):
 result=[]
 for token in s.lower().split():
  while token and unicodedata.category(token[0]).startswith('P'):token=token[1:]
  while token and unicodedata.category(token[-1]).startswith('P'):token=token[:-1]
  if token:result.append(token)
 return result

def annotations_and_retrieval():
 natural=read(BASE/'data/processed/natural.jsonl');by=defaultdict(dict)
 for r in natural:by[r['item_id']][r['variant']]=r
 audit=[];queries=[];candidate_rows=[];retrieval=[];stats=[]
 for lang in ['hi','ur']:
  native='deva' if lang=='hi' else 'urdu';cross='urdu' if lang=='hi' else 'deva'
  ids=sorted(i for i,v in by.items() if v[native]['source_language']==lang and v[native]['split']=='evaluation')
  rng=random.Random(SEED+(lang=='ur'));rng.shuffle(ids);selected=ids[:200]
  for item in selected:
   row=by[item][native];queries.append({'item_id':item,'source_language':lang,'text':row['text'],'native_variant':native})
   audit.append({'item_id':item,'source_language':lang,'native_text':row['text'],'generated_other_script':by[item][cross]['text'],
     'corrected_reference':'','words_preserved_yes_no_uncertain':'','meaning_preserved_yes_no_uncertain':'','reviewer_id':'','review_status':'','notes':''})
  raw=BASE/f'data/raw/dakshina/dakshina_dataset_v1.0/{lang}/romanized/{lang}.romanized.rejoined.tsv'
  calibration={v[native]['text'] for v in by.values() if v[native]['source_language']==lang and v[native]['split']=='calibration'}
  corpus=[];seen=set()
  for line,text in enumerate(raw.read_text(encoding='utf-8').splitlines()):
   fields=text.split('\t')
   if len(fields)!=2:continue
   a,b=map(norm,fields)
   if a in seen or a in calibration or not 5<=len(a.split())<=24 or len(a)>240 or not b:continue
   seen.add(a);corpus.append({'item_id':f'dakshina-{lang}-{line}','native':a,'roman':b,'words':words(a)})
  lookup={r['item_id']:i for i,r in enumerate(corpus)};N=len(corpus);lengths=[len(r['words']) for r in corpus];avg=sum(lengths)/N
  posting=defaultdict(list)
  for i,row in enumerate(corpus):
   for word,tf in Counter(row['words']).items():posting[word].append((i,tf))
  hard={};union=set(selected)
  for item in selected:
   q=corpus[lookup[item]];scores=defaultdict(float)
   for word in set(q['words']):
    hits=posting[word];idf=math.log(1+(N-len(hits)+.5)/(len(hits)+.5))
    for i,tf in hits:scores[i]+=idf*tf*2.5/(tf+1.5*(.25+.75*lengths[i]/avg))
   order=sorted((i for i in range(N) if i!=lookup[item]),key=lambda i:(-scores[i],corpus[i]['item_id']))[:50]
   hard[item]=[(corpus[i]['item_id'],scores[i]) for i in order];union.update(corpus[i]['item_id'] for i in order)
  pool=sorted(union)
  for item in selected:
   random_ids=rng.sample([i for i in pool if i!=item],50)
   retrieval.append({'item_id':item,'language':lang,'hard_ids':[i for i,s in hard[item]],'bm25_scores':[s for i,s in hard[item]],
                    'random_ids':random_ids,'n_candidates':51,'mined_from_native_source':True})
  for j,item in enumerate(pool):
   row=corpus[lookup[item]];vs=variants(row['native'],lang,row['roman']);vs.pop('roman_auto')
   for v,text in vs.items():candidate_rows.append({'item_id':item,'dataset':'hard_retrieval','source_language':lang,'variant':v,'group':f'hard:{lang}:{v}',
     'text':text,'split':'evaluation','provenance':'human_attested' if v in [native,'roman'] else 'machine_unreviewed'})
   if j%500==0:print('BM25 render',lang,j,'/',len(pool),flush=True)
  stats.append({'language':lang,'full_eligible_pool':N,'encoded_union':len(pool),'queries':200,'hard_negatives':50,'random_negatives':50,
                'hard_positive_bm25_fraction':sum(s>0 for h in hard.values() for _,s in h)/10000})
 csvout('third_script_400_items.csv',audit);write('paraphrase_requests.jsonl',queries);write('hard_candidates.jsonl',candidate_rows)
 (OUT/'hard_retrieval_sets.json').write_text(json.dumps(retrieval,ensure_ascii=False),encoding='utf-8');(OUT/'retrieval_design.json').write_text(json.dumps(stats,indent=2))
 facts=read(BASE/'data/processed/facts.jsonl')
 for lang in ['hi','ur']:
  rows=[]
  for r in facts:
   if r['source_language']==lang and r['variant']==('deva' if lang=='hi' else 'urdu'):
    rows.append({'item_id':r['item_id'],'source_language':lang,'native_question':r['question'],
      'human_roman_question':'','writer_id':'','checker_id':'','checker_decision':'','checked_final_roman':'','notes':''})
  assert len(rows)==461;csvout(f'human_roman_{lang}_461.csv',rows)

def subjects():
 relations=['P36','P19','P20','P17','P27','P30','P37','P103','P140','P159'];rows=[];stats=[];rng=random.Random(SEED)
 templates={x['relation']:x['template'] for x in read(BASE/'data/raw/mlama/hi/templates.jsonl')}
 for rel in relations:
  by={l:{(r['sub_uri'],r['obj_uri']):r for r in read(BASE/f'data/raw/mlama/{l}/{rel}.jsonl')} for l in ['hi','en']}
  multi=set()
  for d in by.values():
   objects=defaultdict(set)
   for sub,obj in d:objects[sub].add(obj)
   multi|={s for s,o in objects.items() if len(o)>1}
  keys=sorted(k for k in set(by['hi'])&set(by['en']) if k[0] not in multi);rng.shuffle(keys);chosen=[]
  for key in keys:
   pool=[k for k in keys if k[0]!=key[0] and k[1]!=key[1]];rng.shuffle(pool);distr=[];labels={by['en'][key]['obj_label']}
   for k in pool:
    label=by['en'][k]['obj_label']
    if label in labels:continue
    labels.add(label);distr.append(k)
    if len(distr)==3:break
   if len(distr)!=3:continue
   chosen.append((key,distr))
   if len(chosen)==25:break
  if len(chosen)<25:raise ValueError(f'Only {len(chosen)} usable {rel} facts')
  before,after=templates[rel].split('[X]');before=before.replace('[Y]','____');after=after.replace('[Y]','____')
  prefix=variants(norm(before),'hi');suffix=variants(norm(after),'hi')
  for key,distr in chosen:
   choices=[key]+distr;rng.shuffle(choices);options=[by['en'][k]['obj_label'] for k in choices];foil=distr[0]
   clean_sub=variants(norm(by['hi'][key]['sub_label']),'hi');corrupt_sub=variants(norm(by['hi'][foil]['sub_label']),'hi')
   for v in ['deva','urdu','roman']:
    def prompt(subject):
     pre=prefix[v]+' ' if prefix[v] else '';post=' '+suffix[v] if suffix[v] else '';q=pre+subject+post
     text,span=qa_text(q,options);s=span[0]+len(pre)
     return text,span,[s,s+len(subject)],q
    text,span,subspan,q=prompt(clean_sub[v]);ct,cs,css,cq=prompt(corrupt_sub[v])
    rows.append({'item_id':f'subject:{rel}:{key[0]}:{key[1]}','dataset':'subject_patch','group':f'subject:hi:{v}',
      'source_language':'hi','variant':v,'split':'evaluation','relation':rel,'entity':key[0],'object':key[1],
      'text':text,'question':q,'content_span':span,'subject_span':subspan,'subject_text':clean_sub[v],
      'corrupt_text':ct,'corrupt_content_span':cs,'corrupt_subject_span':css,'corrupt_subject_text':corrupt_sub[v],
      'options':options,'answer_index':choices.index(key),'corrupt_answer_index':choices.index(foil),
      'provenance':'native_template' if v=='deva' else 'machine_unreviewed'})
  stats.append({'relation':rel,'eligible':len(keys),'selected':len(chosen)})
 write('subject_facts.jsonl',rows);(OUT/'subject_cohort.json').write_text(json.dumps(stats,indent=2));print('Subject facts',len(rows)//3,flush=True)

if __name__=='__main__':
 subjects();annotations_and_retrieval()
