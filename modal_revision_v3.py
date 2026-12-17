"""At most five H100 workers; completed stages persist in the results volume."""
from pathlib import Path
import io,json,zipfile
import modal
models=modal.Volume.from_name('samewords-research-models')
results=modal.Volume.from_name('samewords-research-results')
image=(modal.Image.debian_slim(python_version='3.11')
 .pip_install('torch==2.6.0','transformers==4.51.3','huggingface-hub==0.30.2','accelerate==1.6.0',
              'numpy==2.2.5','scipy==1.15.2','safetensors==0.5.3','sentencepiece==0.2.0','protobuf','regex')
 .env({'HF_HUB_OFFLINE':'1','TRANSFORMERS_OFFLINE':'1','TOKENIZERS_PARALLELISM':'false','OMP_NUM_THREADS':'4'})
 .add_local_dir('src','/root/src'))
app=modal.App('samewords-revision-v3')

@app.function(image=image,gpu='H100',volumes={'/models':models,'/results':results},cpu=4,memory=65536,
 timeout=1800,retries=0,max_containers=5,scaledown_window=2)
def cached(model_id,clean,queries):
 from src.geometry_v3 import run_cached
 value=run_cached(model_id,clean,queries);results.commit();return value

@app.function(image=image,gpu='H100',volumes={'/models':models,'/results':results},cpu=4,memory=65536,
 timeout=2400,retries=0,max_containers=5,scaledown_window=2)
def surface(model_id,rows,natural,clean):
 from src.surface_inference_v3 import run
 value=run(model_id,rows,natural,clean);results.commit();return value

@app.local_entrypoint()
def main(mode:str='cached'):
 from src.budget import reserve
 specs=json.loads(Path('configs/models.json').read_text());root=Path('data/revision-v3')
 if mode=='cached':
  clean=json.loads((root/'clean_subset.json').read_text());queries={l:[] for l in ['hi','ur']}
  for line in Path('data/revision-v2/paraphrase_requests.jsonl').read_text(encoding='utf-8').splitlines():
   r=json.loads(line);queries[r['source_language']].append(r['item_id'])
  run_id='geometry-v3';reserve(run_id,len(specs),1800);returned=list(cached.starmap([(s['id'],clean,queries) for s in specs],return_exceptions=True))
 elif mode=='surface':
  rows=[json.loads(x) for x in (root/'surface_inputs.jsonl').read_text(encoding='utf-8').splitlines()]
  natural=[json.loads(x) for x in Path('data/processed/natural.jsonl').read_text(encoding='utf-8').splitlines()]
  natural=[r for r in natural if r['variant'] in ['deva','urdu','roman']]
  clean=json.loads((root/'clean_subset.json').read_text());run_id='surface-v3';reserve(run_id,len(specs),2400)
  returned=list(surface.starmap([(s['id'],rows,natural,clean) for s in specs],return_exceptions=True))
 else:raise ValueError(mode)
 summaries=[]
 for spec,value in zip(specs,returned):
  if isinstance(value,Exception):record={'model':spec['id'],'error_type':type(value).__name__,'error':str(value)}
  else:
   record,artifact=value;out=Path('results')/run_id/spec['id'].replace('/','--');out.mkdir(parents=True,exist_ok=True)
   with zipfile.ZipFile(io.BytesIO(artifact)) as z:z.extractall(out)
  summaries.append(record);print(json.dumps(record),flush=True)
 out=Path('results')/run_id;out.mkdir(exist_ok=True);(out/'runs.json').write_text(json.dumps(summaries,indent=2))
 if any('error_type' in r for r in summaries):raise RuntimeError('Stage failed; recorded without silent retry')
