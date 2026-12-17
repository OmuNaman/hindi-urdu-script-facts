import json,time,sys
from pathlib import Path
import modal

app=modal.App('samewords-experiments')
models=modal.Volume.from_name('samewords-research-models',create_if_missing=True)
results=modal.Volume.from_name('samewords-research-results',create_if_missing=True)
image=(modal.Image.debian_slim(python_version='3.11')
 .pip_install('torch==2.6.0','transformers==4.51.3','huggingface-hub==0.30.2','accelerate==1.6.0',
              'numpy==2.2.5','scipy==1.15.2','safetensors==0.5.3','sentencepiece==0.2.0','protobuf')
 .env({'HF_HUB_OFFLINE':'1','TRANSFORMERS_OFFLINE':'1','TOKENIZERS_PARALLELISM':'false','OMP_NUM_THREADS':'4'})
 .add_local_dir('src','/root/src'))

@app.function(image=image,gpu='H100',volumes={'/models':models,'/results':results},
              cpu=4,memory=65536,timeout=1800,retries=0,max_containers=5,scaledown_window=2)
def smoke(model_id):
 from src.inference import smoke as run
 return run(model_id)

@app.function(image=image,gpu='H100',volumes={'/models':models,'/results':results},
              cpu=4,memory=65536,timeout=7200,retries=0,max_containers=5,scaledown_window=2)
def experiment(model_id,rows,run_id):
 from src.runner import run
 result=run(model_id,rows,run_id)
 results.commit()
 return result

@app.function(image=image,gpu='H100',volumes={'/models':models,'/results':results},
              cpu=4,memory=65536,timeout=1800,retries=0,max_containers=5,scaledown_window=2)
def supplemental(model_id,rows,run_id):
 from src.runner import run
 result=run(model_id,rows,run_id);results.commit();return result

@app.function(image=image,gpu='H100',volumes={'/models':models,'/results':results},
              cpu=4,memory=65536,timeout=3600,retries=0,max_containers=5,scaledown_window=2)
def causal(model_id,run_id):
 from src.causal import run
 result=run(model_id,run_id);results.commit();return result

@app.function(image=image,gpu='H100',volumes={'/models':models,'/results':results},
              cpu=4,memory=65536,timeout=1800,retries=0,max_containers=1,scaledown_window=2)
def sae(run_id):
 from src.sae_analysis import run
 result=run(run_id);results.commit();return result

@app.function(image=image,volumes={'/results':results},cpu=4,memory=32768,
              timeout=900,retries=0,max_containers=5,scaledown_window=2)
def item_units(model_id,run_id):
 from src.posthoc_units import run
 result=run(model_id,run_id);results.commit();return result

@app.function(image=image,gpu='H100',volumes={'/models':models,'/results':results},
              cpu=4,memory=65536,timeout=1800,retries=0,max_containers=5,scaledown_window=2)
def causal_readout(model_id,run_id):
 from src.causal_readout import run
 result=run(model_id,run_id);results.commit();return result

@app.function(image=image,gpu='H100',volumes={'/models':models,'/results':results},
              cpu=4,memory=65536,timeout=1800,retries=0,max_containers=1,scaledown_window=2)
def chat_control(model_id,rows,run_id):
 from src.inference import load_model
 from src.runner import run
 # Render with the checkpoint's documented non-thinking chat template; inference
 # collector validates the single-token answer continuation independently.
 from transformers import AutoTokenizer
 tok=AutoTokenizer.from_pretrained('/models/'+model_id,local_files_only=True)
 rendered=[]
 for row in rows:
  text=tok.apply_chat_template([{'role':'user','content':row['text']}],tokenize=False,add_generation_prompt=True,enable_thinking=False)
  start=text.index(row['text']);lo,hi=row['content_span']
  rendered.append({**row,'text':text,'content_span':[start+lo,start+hi],'prompt_format':'qwen3_chat_enable_thinking_false'})
 result=run(model_id,rendered,run_id);results.commit();return result

@app.local_entrypoint()
def main(mode:str='smoke',run_id:str='pilot-v1'):
 from src.budget import reserve
 specs=json.loads(Path('configs/models.json').read_text());Path('results').mkdir(exist_ok=True)
 if mode=='smoke':
  reserve('smoke-five-models',5,1800)
  records=list(smoke.map([s['id'] for s in specs],return_exceptions=True))
  records=[r if isinstance(r,dict) else {'error_type':type(r).__name__,'error':str(r)} for r in records]
  Path('results/smoke.json').write_text(json.dumps(records,indent=2));print(json.dumps(records,indent=2))
  if any('error_type' in r for r in records):raise RuntimeError('One or more smoke jobs failed; see results/smoke.json')
 elif mode in ('pilot','full'):
  import zipfile,io
  rows=[]
  for file in ['natural.jsonl','facts.jsonl','arithmetic.jsonl','background.jsonl']:
   part=[json.loads(x) for x in Path('data/processed',file).read_text(encoding='utf-8').splitlines()]
   if mode=='pilot':
    # Balanced pilot retains calibration and evaluation subsets.
    from collections import defaultdict
    chosen=defaultdict(set);selected=[]
    for r in part:
     key=(r['dataset'],r['source_language'],r['split']);n=24 if r['split']=='calibration' else 32
     if r['item_id'] in chosen[key] or len(chosen[key])<n:
      chosen[key].add(r['item_id']);selected.append(r)
    part=selected
   rows.extend(part)
  chosen_specs=specs if mode=='full' else [s for s in specs if s['id'] in ['Qwen/Qwen3-8B-Base','google/gemma-2-9b']]
  reserve(run_id,len(chosen_specs),7200)
  jobs=[(s['id'],rows,run_id) for s in chosen_specs]
  summaries=[]
  returned=list(experiment.starmap(jobs,return_exceptions=True))
  for spec,res in zip(chosen_specs,returned):
   if isinstance(res,Exception):
    record={'model':spec['id'],'error_type':type(res).__name__,'error':str(res)};print(record);summaries.append(record);continue
   summary,artifact=res;out=Path('results')/run_id/spec['id'].replace('/','--');out.mkdir(parents=True,exist_ok=True)
   with zipfile.ZipFile(io.BytesIO(artifact)) as z:z.extractall(out)
   summaries.append(summary);print(json.dumps(summary),flush=True)
  Path('results',run_id).mkdir(exist_ok=True)
  Path('results',run_id,'runs.json').write_text(json.dumps(summaries,indent=2))
  if any('error_type' in r for r in summaries):raise RuntimeError('One or more inference jobs failed; inspect saved run summaries')
 elif mode in ('register','roman_control','causal','sae','item_units','causal_readout','chat'):
  import zipfile,io
  if mode in ('register','roman_control'):
   file='register.jsonl' if mode=='register' else 'facts_roman_control.jsonl'
   rows=[json.loads(x) for x in Path('data/processed',file).read_text(encoding='utf-8').splitlines()]
   reserve(run_id,5,1800);returned=list(supplemental.starmap([(s['id'],rows,run_id) for s in specs],return_exceptions=True))
  elif mode=='chat':
   rows=[json.loads(x) for x in Path('data/processed/facts_roman_control.jsonl').read_text(encoding='utf-8').splitlines()]
   specs=[s for s in specs if s['id']=='Qwen/Qwen3-8B'];reserve(run_id,1,1800)
   returned=[chat_control.remote(specs[0]['id'],rows,run_id)]
  elif mode=='causal_readout':
   reserve('causal-readout-'+run_id,5,1800);returned=list(causal_readout.starmap([(s['id'],run_id) for s in specs],return_exceptions=True))
  elif mode=='item_units':
   returned=list(item_units.starmap([(s['id'],run_id) for s in specs],return_exceptions=True))
  elif mode=='causal':
   reserve('causal-'+run_id,5,3600);returned=list(causal.starmap([(s['id'],run_id) for s in specs],return_exceptions=True))
  else:
   reserve('sae-'+run_id,1,1800);specs=[s for s in specs if s['id']=='google/gemma-2-9b'];returned=[sae.remote(run_id)]
  summaries=[]
  for spec,res in zip(specs,returned):
   if isinstance(res,Exception):
    record={'model':spec['id'],'error_type':type(res).__name__,'error':str(res)};print(record);summaries.append(record);continue
   summary,artifact=res;out=Path('results')/run_id/spec['id'].replace('/','--');out.mkdir(parents=True,exist_ok=True)
   with zipfile.ZipFile(io.BytesIO(artifact)) as z:z.extractall(out)
   summaries.append(summary);print(json.dumps(summary),flush=True)
  Path('results',run_id).mkdir(exist_ok=True)
  Path('results',run_id,mode+'_runs.json').write_text(json.dumps(summaries,indent=2))
  if any('error_type' in r for r in summaries):raise RuntimeError('One or more supplemental jobs failed; inspect saved run summaries')
