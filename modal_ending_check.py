"""Only launch after the reviewed ending-check plan and code have been committed."""
from pathlib import Path
import hashlib
import io
import json
import subprocess
import zipfile
from datetime import datetime,timezone
import modal

models=modal.Volume.from_name('samewords-research-models')
results=modal.Volume.from_name('samewords-research-results')
image=(modal.Image.debian_slim(python_version='3.11')
 .pip_install('torch==2.6.0','transformers==4.51.3','huggingface-hub==0.30.2','accelerate==1.6.0',
              'numpy==2.2.5','scipy==1.15.2','safetensors==0.5.3','sentencepiece==0.2.0','protobuf','regex')
 .env({'HF_HUB_OFFLINE':'1','TRANSFORMERS_OFFLINE':'1','TOKENIZERS_PARALLELISM':'false','OMP_NUM_THREADS':'4'})
 .add_local_dir('src','/root/src')
 .add_local_file('ending_check/__init__.py','/root/ending_check/__init__.py')
 .add_local_file('ending_check/runner.py','/root/ending_check/runner.py'))
app=modal.App('samewords-ending-check')

@app.function(image=image,gpu='H100',volumes={'/models':models,'/results':results},
              cpu=4,memory=65536,timeout=7200,retries=0,max_containers=5,scaledown_window=2)
def check(spec,originals,corrected,uroman,auth):
    from ending_check.runner import run
    results.reload()
    try:return run(spec,originals,corrected,uroman,auth)
    finally:results.commit()


def authorization(reviewed_commit):
    if not reviewed_commit:raise RuntimeError('Explicit reviewed commit is required')
    head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
    commit=subprocess.check_output(['git','rev-parse',reviewed_commit+'^{commit}'],text=True).strip()
    assert head==commit,'Launch exactly the reviewed commit, not a later unreviewed edit'
    m=json.loads(Path('ending_check/inputs/manifest.json').read_text(encoding='utf8'))
    files={**m['source_sha256'],**m['prepared_sha256']}
    code=[str(p).replace('\\','/') for p in Path('ending_check').rglob('*.py')
          if '_vendor' not in p.parts and '__pycache__' not in p.parts]
    protected=code+['modal_ending_check.py','ending_check/PLAN.md','ending_check/inputs/manifest.json']+list(m['prepared_sha256'])
    for p in protected:
        subprocess.run(['git','ls-files','--error-unmatch',p],check=True,capture_output=True)
        subprocess.run(['git','diff','--exit-code',commit,'--',p],check=True,capture_output=True)
    for p,h in files.items():
        assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h,'Frozen source/input changed: '+p
    return {'execution_commit':head,'reviewed_commit':commit,'post_hoc':True,
            'launched_utc':datetime.now(timezone.utc).isoformat(),
            'input_manifest_sha256':hashlib.sha256(Path('ending_check/inputs/manifest.json').read_bytes()).hexdigest(),
            'code_sha256':{p:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in protected},
            'runtime_source_sha256':{p:files[p] for p in ['src/subject_patch_v4.py','src/causal_design_v4.py','src/inference.py']},
            'frozen_source_hashes_verified':True}


@app.local_entrypoint()
def main(reviewed_commit:str=''):
    auth=authorization(reviewed_commit)
    read=lambda p:[json.loads(s) for s in Path(p).read_text(encoding='utf8').splitlines()]
    original=read('data/revision-v4/subject_facts.jsonl')
    corrected=read('ending_check/inputs/corrected.jsonl');uroman=read('ending_check/inputs/uroman.jsonl')
    specs=json.loads(Path('configs/models.json').read_text())
    downloads={r['model']:r['revision'] for r in json.loads(Path('results/downloads.json').read_text())}
    assert len(specs)==5 and all(downloads[s['id']]==s['revision'] for s in specs)
    root=Path('ending_check/results')/auth['execution_commit'];root.mkdir(parents=True,exist_ok=False)
    (root/'launch.json').write_text(json.dumps(auth,indent=2))
    returned=list(check.starmap([(s,original,corrected,uroman,auth) for s in specs],return_exceptions=True))
    records=[]
    for spec,value in zip(specs,returned):
        out=root/spec['id'].replace('/','--');out.mkdir()
        if isinstance(value,Exception):
            summary={'model':spec['id'],'status':'transport_failed','error_type':type(value).__name__,'error':str(value)}
        else:
            summary,blob=value
            with zipfile.ZipFile(io.BytesIO(blob)) as z:
                assert all(Path(n).name==n for n in z.namelist())
                z.extractall(out)
        (out/'return.json').write_text(json.dumps(summary,indent=2));records.append(summary)
        print(json.dumps({k:summary[k] for k in ['model','status','seconds','max_parity_error','error_type','error'] if k in summary}),flush=True)
    (root/'runs.json').write_text(json.dumps(records,indent=2))
    if any(r['status']!='complete' for r in records):
        raise RuntimeError('All failures preserved; no silent retry or completed-result overwrite')
