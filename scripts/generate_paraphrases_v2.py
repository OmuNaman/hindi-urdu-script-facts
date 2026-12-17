"""Bounded Gemini paraphrases; automated checks never count as human review."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor,as_completed
import json,os,threading,time,re,csv
import requests
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'data/revision-v2';RAW=OUT/'gemini_raw';RAW.mkdir(exist_ok=True)
LOCK=threading.Lock();LEDGER=OUT/'api_ledger.json';MODEL='google/gemini-3.1-pro-preview'

def call(batch,index,mode):
 path=RAW/f'{mode}_{index:03}.json'
 if path.exists():return json.loads(path.read_text(encoding='utf-8'))
 if mode=='generate':
  instruction='Write one faithful same-language, same-script paraphrase of each sentence. Hindi must remain Devanagari and Urdu must remain Urdu script. Preserve every name, number, factual claim, negation, qualification and relation; do not add facts. Change wording or syntax meaningfully, without turning a sentence into a question. Do not translate or romanize. Return JSON only: {"items":[{"item_id":"exact input ID","paraphrase":"text"}]}.'
 else:
  instruction='Audit the candidate paraphrases against originals. This is AUTOMATED model review, not a human check. Check all names, numbers, negation, factual relations, additions or losses, language/script, and whether meaningful rewording occurred. Be strict. Return JSON only: {"items":[{"item_id":"exact input ID","acceptable":true,"reason":"brief reason"}]}. Do not rewrite the candidates.'
 content=json.dumps(batch,ensure_ascii=False);assert len(content)<24000
 with LOCK:
  ledger=json.loads(LEDGER.read_text()) if LEDGER.exists() else {'ceiling_usd':10,'calls':[]}
  # Each request has <=24k characters input and <=4096 output tokens. $0.12 is
  # deliberately above the listed $2/$12 per-million worst case for this bound.
  if sum(x['reserved_usd'] for x in ledger['calls'])+.12>10:raise RuntimeError('API reservation ceiling reached')
  ledger['calls'].append({'mode':mode,'batch':index,'reserved_usd':.12,'status':'started','time':time.time()});LEDGER.write_text(json.dumps(ledger,indent=2))
 response=requests.post('https://openrouter.ai/api/v1/chat/completions',headers={'Authorization':'Bearer '+os.environ['OPENROUTER_API_KEY']},
  json={'model':MODEL,'messages':[{'role':'system','content':instruction},{'role':'user','content':content}],
        'temperature':.2 if mode=='generate' else 0,'max_tokens':4096,'reasoning':{'effort':'low','exclude':True},
        'response_format':{'type':'json_object'},'provider':{'max_price':{'prompt':2,'completion':12}}},timeout=180)
 if response.status_code!=200:raise RuntimeError(f'API HTTP {response.status_code}: '+response.text[:500])
 result=response.json();path.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
 with LOCK:
  ledger=json.loads(LEDGER.read_text());r=next(x for x in ledger['calls'] if x['mode']==mode and x['batch']==index and x['status']=='started')
  r.update(status='complete',usage=result.get('usage'),generation_id=result.get('id'));LEDGER.write_text(json.dumps(ledger,indent=2))
 return result

def content(result):
 text=result['choices'][0]['message']['content'];text=re.sub(r'^```(?:json)?\s*|\s*```$','',text.strip())
 return json.loads(text)['items']

def batches(rows,mode):
 outputs=[]
 with ThreadPoolExecutor(max_workers=4) as pool:
  tasks={pool.submit(call,rows[i:i+10],i//10,mode):rows[i:i+10] for i in range(0,len(rows),10)}
  for task in as_completed(tasks):
   data=content(task.result());expected={r['item_id'] for r in tasks[task]}
   if {r['item_id'] for r in data}!=expected or len(data)!=len(expected):raise ValueError('Missing, duplicate or unexpected returned IDs')
   outputs.extend(data);print(mode,len(outputs),'/',len(rows),flush=True)
 return {r['item_id']:r for r in outputs}

def main():
 originals=[json.loads(x) for x in (OUT/'paraphrase_requests.jsonl').read_text(encoding='utf-8').splitlines()]
 generated=batches(originals,'generate')
 candidates=[{**r,'paraphrase':generated[r['item_id']]['paraphrase']} for r in originals]
 reviewed=batches(candidates,'critic');rows=[];packet=[]
 for r in candidates:
  text=r['paraphrase'];assert isinstance(text,str) and text.strip()
  review=reviewed[r['item_id']]
  number_match=re.findall(r'\d+',r['text'])==re.findall(r'\d+',text)
  rows.append({'item_id':r['item_id'],'dataset':'paraphrase','source_language':r['source_language'],'variant':r['native_variant'],
   'group':f"paraphrase:{r['source_language']}:{r['native_variant']}",'split':'evaluation','text':text,'original':r['text'],
   'generator':MODEL,'provenance':'llm_generated_human_unreviewed','automated_acceptable':review['acceptable'],
   'automated_reason':review['reason'],'number_sequence_match':number_match,'changed':text.strip()!=r['text'].strip()})
  packet.append({'item_id':r['item_id'],'source_language':r['source_language'],'original':r['text'],'candidate_paraphrase':text,
   'meaning_preserved_yes_no_uncertain':'','meaningful_rewording_yes_no':'','corrected_paraphrase':'','reviewer_id':'','review_status':'','notes':''})
 (OUT/'paraphrases.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf-8')
 reviewdir=ROOT.parents[1]/'outputs/revision-v2/native_review'
 with (reviewdir/'paraphrase_400_items.csv').open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=packet[0]);w.writeheader();w.writerows(packet)
 print(json.dumps({'rows':len(rows),'automated_acceptable':sum(r['automated_acceptable'] for r in rows),'human_reviewed':0}),flush=True)
if __name__=='__main__':main()
