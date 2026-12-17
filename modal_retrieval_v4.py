"""Five H100 workers for independently perturbed script pairs."""
from pathlib import Path
import hashlib,io,json,zipfile
import modal
models=modal.Volume.from_name('samewords-research-models');results=modal.Volume.from_name('samewords-research-results')
image=(modal.Image.debian_slim(python_version='3.11')
 .pip_install('torch==2.6.0','transformers==4.51.3','huggingface-hub==0.30.2','accelerate==1.6.0',
              'numpy==2.2.5','scipy==1.15.2','safetensors==0.5.3','sentencepiece==0.2.0','protobuf','regex')
 .env({'HF_HUB_OFFLINE':'1','TRANSFORMERS_OFFLINE':'1','TOKENIZERS_PARALLELISM':'false','OMP_NUM_THREADS':'4'})
 .add_local_dir('src','/root/src'))
app=modal.App('samewords-retrieval-v4')
@app.function(image=image,gpu='H100',volumes={'/models':models,'/results':results},cpu=4,memory=65536,
 timeout=3600,retries=0,max_containers=5,scaledown_window=2)
def surface(model_id,rows):
 from src.retrieval_v4 import run
 try:return run(model_id,rows)
 finally:results.commit()
@app.local_entrypoint()
def main():
 from src.budget import reserve
 manifest=json.loads(Path('configs/surface_v4_manifest.json').read_text());p=Path('data/revision-v4/surface_inputs.jsonl')
 assert hashlib.sha256(p.read_bytes()).hexdigest()==manifest['sha256'][p.name]
 rows=[json.loads(x) for x in p.read_text(encoding='utf-8').splitlines()]
 specs=json.loads(Path('configs/models.json').read_text());reserve('retrieval-v4',len(specs),3600)
 values=list(surface.starmap([(s['id'],rows) for s in specs],return_exceptions=True));summary=[]
 for spec,value in zip(specs,values):
  if isinstance(value,Exception):record={'model':spec['id'],'error_type':type(value).__name__,'error':str(value)}
  else:
   record,artifact=value;out=Path('results/retrieval-v4')/spec['id'].replace('/','--');out.mkdir(parents=True,exist_ok=True)
   with zipfile.ZipFile(io.BytesIO(artifact)) as z:z.extractall(out)
  summary.append(record);print(json.dumps(record),flush=True)
 out=Path('results/retrieval-v4');out.mkdir(exist_ok=True);(out/'runs.json').write_text(json.dumps(summary,indent=2))
 if any('error_type' in r for r in summary):raise RuntimeError('Stage failed; artifacts retained')
