"""At most five H100 workers for the frozen causal confirmation."""
from pathlib import Path
import hashlib,io,json,zipfile
import modal
models=modal.Volume.from_name('samewords-research-models')
results=modal.Volume.from_name('samewords-research-results')
image=(modal.Image.debian_slim(python_version='3.11')
 .pip_install('torch==2.6.0','transformers==4.51.3','huggingface-hub==0.30.2','accelerate==1.6.0',
              'numpy==2.2.5','scipy==1.15.2','safetensors==0.5.3','sentencepiece==0.2.0','protobuf','regex')
 .env({'HF_HUB_OFFLINE':'1','TRANSFORMERS_OFFLINE':'1','TOKENIZERS_PARALLELISM':'false','OMP_NUM_THREADS':'4'})
 .add_local_dir('src','/root/src'))
app=modal.App('samewords-causal-v4')

@app.function(image=image,gpu='H100',volumes={'/models':models,'/results':results},cpu=4,memory=65536,
 timeout=3600,retries=0,max_containers=5,scaledown_window=2)
def causal(model_id,rows,smoke):
 from src.subject_patch_v4 import run
 try:return run(model_id,rows,'causal-v4-smoke' if smoke else 'causal-v4',smoke)
 finally:results.commit()

@app.local_entrypoint()
def main(smoke:bool=False):
 from src.budget import reserve
 for name,digest in json.loads(Path('configs/causal_v4_code_hashes.json').read_text()).items():
  assert hashlib.sha256(Path(name).read_bytes().replace(b'\r\n',b'\n')).hexdigest()==digest, 'Frozen source changed: '+name
 path=Path('data/revision-v4/subject_facts.jsonl');manifest=json.loads(Path('configs/causal_v4_cohort_manifest.json').read_text())
 assert hashlib.sha256(path.read_bytes()).hexdigest()==manifest['cohort_sha256']
 rows=[json.loads(x) for x in path.read_text(encoding='utf-8').splitlines()]
 specs=json.loads(Path('configs/models.json').read_text())
 if smoke:
  # Fixed first two facts from each of two relations, no result-based selection.
  ids=[]
  for rel in ['P36','P19']:
   ids+=sorted({r['item_id'] for r in rows if r['relation']==rel})[:2]
  rows=[r for r in rows if r['item_id'] in ids]
  specs=[s for s in specs if s['id']=='Qwen/Qwen3-8B']
 run_id='causal-v4-smoke' if smoke else 'causal-v4'
 reserve(run_id,len(specs),1800 if smoke else 3600)
 returned=list(causal.starmap([(s['id'],rows,smoke) for s in specs],return_exceptions=True));summaries=[]
 for spec,value in zip(specs,returned):
  if isinstance(value,Exception):record={'model':spec['id'],'error_type':type(value).__name__,'error':str(value)}
  else:
   record,artifact=value;out=Path('results')/run_id/spec['id'].replace('/','--');out.mkdir(parents=True,exist_ok=True)
   with zipfile.ZipFile(io.BytesIO(artifact)) as z:z.extractall(out)
  summaries.append(record);print(json.dumps(record),flush=True)
 out=Path('results')/run_id;out.mkdir(exist_ok=True);(out/'runs.json').write_text(json.dumps(summaries,indent=2))
 if any('error_type' in r for r in summaries):raise RuntimeError('Failed runs recorded without silent retry')
