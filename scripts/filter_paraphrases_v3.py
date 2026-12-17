"""English back-translations and entity inventory from an explicitly automated reviewer."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor,as_completed
import os,json,threading,time,re,requests
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'data/revision-v3';RAW=OUT/'backtranslations';RAW.mkdir(exist_ok=True)
LOCK=threading.Lock();LEDGER=OUT/'api_ledger.json';MODEL='google/gemini-3.1-pro-preview'
INSTRUCTION='''Translate each ORIGINAL and PARAPHRASE independently into English, preserving all details. This is an automated research audit, not human validation. Extract the named entities in each source, give their exact source span and a canonical English name. Determine whether every entity refers to the same thing across the two texts, including organization/person/place names and titles. Do not repair mistranslations, missing facts, or paraphrase mistakes. Return JSON only: {"items":[{"item_id":"exact input ID","original_english":"...","paraphrase_english":"...","original_entities":[{"span":"...","english":"..."}],"paraphrase_entities":[{"span":"...","english":"..."}],"entities_preserved":true,"reason":"brief"}]}'''

def call(batch,index):
 path=RAW/f'batch_{index:03}.json'
 if path.exists():return json.loads(path.read_text(encoding='utf-8'))
 content=json.dumps(batch,ensure_ascii=False);assert len(content)<24000
 with LOCK:
  ledger=json.loads(LEDGER.read_text()) if LEDGER.exists() else {'ceiling_usd':8,'calls':[]}
  if sum(x['reserved_usd'] for x in ledger['calls'])+.18>8:raise RuntimeError('API allocation reached')
  ledger['calls'].append({'batch':index,'reserved_usd':.18,'status':'started','time':time.time()});LEDGER.write_text(json.dumps(ledger,indent=2))
 response=requests.post('https://openrouter.ai/api/v1/chat/completions',headers={'Authorization':'Bearer '+os.environ['OPENROUTER_API_KEY']},json={'model':MODEL,'messages':[{'role':'system','content':INSTRUCTION},{'role':'user','content':content}],'temperature':0,'max_tokens':8192,'reasoning':{'effort':'low','exclude':True},'response_format':{'type':'json_object'},'provider':{'max_price':{'prompt':2,'completion':12}}},timeout=240)
 response.raise_for_status();data=response.json();path.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
 with LOCK:
  ledger=json.loads(LEDGER.read_text());record=next(r for r in ledger['calls'] if r['batch']==index and r['status']=='started');record.update(status='complete',usage=data.get('usage'),generation_id=data.get('id'));LEDGER.write_text(json.dumps(ledger,indent=2))
 return data

def main():
 rows=[json.loads(x) for x in (ROOT/'data/revision-v2/paraphrases.jsonl').read_text(encoding='utf-8').splitlines()]
 batches=[[{'item_id':r['item_id'],'language':r['source_language'],'original':r['original'],'paraphrase':r['text']} for r in rows[i:i+10]] for i in range(0,len(rows),10)]
 output=[]
 with ThreadPoolExecutor(max_workers=4) as pool:
  futures={pool.submit(call,b,i):b for i,b in enumerate(batches)}
  for future in as_completed(futures):
   result=future.result();content=result['choices'][0]['message']['content'];content=re.sub(r'^```(?:json)?\s*|\s*```$','',content.strip());items=json.loads(content)['items']
   assert {r['item_id'] for r in items}=={r['item_id'] for r in futures[future]} and len(items)==len(futures[future])
   output.extend(items);print('backtranslated',len(output),'/',len(rows),flush=True)
 lookup={r['item_id']:r for r in rows}
 for r in output:
  source=lookup[r['item_id']];r['number_sequence_match']=source['number_sequence_match'];r['human_validated']=False
  r['entity_spans_present']=all(e['span'] in source['original'] for e in r['original_entities']) and all(e['span'] in source['text'] for e in r['paraphrase_entities'])
  r['entity_inventory_exact_english']=sorted(e['english'].casefold().strip() for e in r['original_entities'])==sorted(e['english'].casefold().strip() for e in r['paraphrase_entities'])
 (OUT/'paraphrase_backtranslations.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in sorted(output,key=lambda r:r['item_id'])),encoding='utf-8')
 print(json.dumps({'rows':len(output),'automatic_entity_pass':sum(r['entities_preserved'] and r['entity_spans_present'] and r['entity_inventory_exact_english'] for r in output)}))

if __name__=='__main__':main()
