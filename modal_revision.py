"""Bounded H100 revision experiments, reusing immutable cached model snapshots."""
import io,json,zipfile
from pathlib import Path
import modal
models=modal.Volume.from_name('samewords-research-models',create_if_missing=True)
results=modal.Volume.from_name('samewords-research-results',create_if_missing=True)
image=(modal.Image.debian_slim(python_version='3.11')
 .pip_install('torch==2.6.0','transformers==4.51.3','huggingface-hub==0.30.2','accelerate==1.6.0',
              'numpy==2.2.5','scipy==1.15.2','safetensors==0.5.3','sentencepiece==0.2.0','protobuf')
 .env({'HF_HUB_OFFLINE':'1','TRANSFORMERS_OFFLINE':'1','TOKENIZERS_PARALLELISM':'false','OMP_NUM_THREADS':'4'})
 .add_local_dir('src','/root/src'))
app=modal.App('samewords-revision-v2')

@app.function(image=image,gpu='H100',volumes={'/models':models,'/results':results},cpu=4,memory=65536,
 timeout=3000,retries=0,max_containers=4,scaledown_window=2)
def subject(model_id,rows):
 from src.subject_patch import run
 result=run(model_id,rows);results.commit();return result

@app.function(image=image,gpu='H100',volumes={'/models':models,'/results':results},cpu=4,memory=65536,
 timeout=900,retries=0,max_containers=1,scaledown_window=2)
def audit(model_id):
 from src.revision_audit import run
 result=run(model_id);results.commit();return result

@app.function(image=image,gpu='H100',volumes={'/models':models,'/results':results},cpu=4,memory=65536,
 timeout=1800,retries=0,max_containers=5,scaledown_window=2)
def robust(model_id,rows,sets):
 from src.robust_retrieval import run
 result=run(model_id,rows,sets);results.commit();return result

@app.function(image=image,gpu='H100',volumes={'/models':models,'/results':results},cpu=4,memory=65536,
 timeout=900,retries=0,max_containers=5,scaledown_window=2)
def finalize_robust(model_id,sets):
 from src.robust_finalize import run
 result=run(model_id,sets);results.commit();return result

@app.function(image=image,gpu='H100',volumes={'/models':models,'/results':results},cpu=4,memory=65536,
 timeout=180,retries=0,max_containers=1,scaledown_window=2)
def gemma_lens_check():
 from src.verify_gemma_lens import run
 result=run();results.commit();return result

@app.local_entrypoint()
def main(mode:str='subject',startup_retry:bool=False):
 from src.budget import reserve
 specs=json.loads(Path('configs/models.json').read_text());run_id=mode+'-v2'
 if mode=='subject':
  rows=[json.loads(x) for x in Path('data/revision-v2/subject_facts.jsonl').read_text(encoding='utf-8').splitlines()]
  if not startup_retry:reserve(run_id,5,3000)
  else:consume_startup_retry(run_id)
  returned=subject.starmap([(s['id'],rows) for s in specs],return_exceptions=True)
 elif mode=='audit':
  if not startup_retry:reserve(run_id,5,900)
  else:consume_startup_retry(run_id)
  returned=audit.map([s['id'] for s in specs],return_exceptions=True)
 elif mode=='robust':
  rows=[]
  for name in ['hard_candidates.jsonl','paraphrases.jsonl']:
   rows.extend(json.loads(x) for x in Path('data/revision-v2',name).read_text(encoding='utf-8').splitlines())
  sets=json.loads(Path('data/revision-v2/hard_retrieval_sets.json').read_text())
  reserve(run_id,5,1800);returned=robust.starmap([(s['id'],rows,sets) for s in specs],return_exceptions=True)
 elif mode=='finalize_robust':
  run_id='robust-v2';previous=json.loads(Path('results/robust-v2/runs.json').read_text())
  failed={r['model'] for r in previous if 'error_type' in r};specs=[s for s in specs if s['id'] in failed]
  if not specs:raise RuntimeError('No failed runs to resume; refusing unnecessary repeat')
  sets=json.loads(Path('data/revision-v2/hard_retrieval_sets.json').read_text())
  reserve('robust-v2-resume-from-embeddings',len(specs),900)
  returned=finalize_robust.starmap([(s['id'],sets) for s in specs],return_exceptions=True)
 elif mode=='gemma_lens_check':
  reserve('gemma-lens-softcap-check',1,180);run_id='audit-v2';specs=[s for s in specs if s['id']=='google/gemma-2-9b']
  returned=[gemma_lens_check.remote()]
 else:raise ValueError(mode)
 returned=list(returned)  # Exhaust Modal's result generator before closing the app.
 summaries=[]
 for spec,res in zip(specs,returned):
  if isinstance(res,Exception):record={'model':spec['id'],'error_type':type(res).__name__,'error':str(res)}
  else:
   record,artifact=res;out=Path('results')/run_id/spec['id'].replace('/','--');out.mkdir(parents=True,exist_ok=True)
   with zipfile.ZipFile(io.BytesIO(artifact)) as z:z.extractall(out)
  summaries.append(record);print(json.dumps(record),flush=True)
 root=Path('results')/run_id;root.mkdir(exist_ok=True)
 if mode=='finalize_robust':
  (root/'initial_attempt_runs.json').write_text(json.dumps(previous,indent=2))
  merged={r['model']:r for r in previous};merged.update({r['model']:r for r in summaries});summaries=list(merged.values())
 (root/('softcap_check_runs.json' if mode=='gemma_lens_check' else 'runs.json')).write_text(json.dumps(summaries,indent=2))
 if any('error_type' in r for r in summaries):raise RuntimeError('Revision job failed; reservations retained')

def consume_startup_retry(label):
 from filelock import FileLock
 with FileLock('budget_ledger.json.lock'):
  path=Path('budget_ledger.json');ledger=json.loads(path.read_text());r=next(r for r in ledger['reservations'] if r['label']==label)
  if r.get('startup_retry_consumed'):raise RuntimeError('One-time bounded startup retry already consumed')
  r['startup_retry_consumed']=True
  r['retry_timeout_s']=3000 if label=='subject-v2' else 900
  r['startup_failure_allowance_usd']=5 if label=='subject-v2' else 2.5
  r['startup_failure_note']='Missing module before function entry. Apps explicitly stopped 2026-09-29 06:49 UTC; original full reservation retained, retry uses only remaining reserved runtime.'
  path.write_text(json.dumps(ledger,indent=2))
