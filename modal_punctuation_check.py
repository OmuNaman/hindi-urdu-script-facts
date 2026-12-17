"""Launch only the exact committed, prospectively reviewed follow-up."""
from pathlib import Path
import hashlib,io,json,subprocess,zipfile
from datetime import datetime,timezone
import modal
models=modal.Volume.from_name('samewords-research-models')
results=modal.Volume.from_name('samewords-research-results')
image=(modal.Image.debian_slim(python_version='3.11')
 .pip_install('torch==2.6.0','transformers==4.51.3','huggingface-hub==0.30.2','accelerate==1.6.0','numpy==2.2.5','scipy==1.15.2','safetensors==0.5.3','sentencepiece==0.2.0','protobuf','regex')
 .env({'HF_HUB_OFFLINE':'1','TRANSFORMERS_OFFLINE':'1','TOKENIZERS_PARALLELISM':'false','OMP_NUM_THREADS':'4'})
 .add_local_dir('src','/root/src').add_local_dir('punctuation_check','/root/punctuation_check',ignore=['inputs','results','analysis','__pycache__'])
 .add_local_file('ending_check/__init__.py','/root/ending_check/__init__.py').add_local_file('ending_check/runner.py','/root/ending_check/runner.py'))
app=modal.App('samewords-punctuation-check')
@app.function(image=image,gpu='H100',volumes={'/models':models,'/results':results},cpu=4,memory=65536,timeout=7200,retries=0,max_containers=5,scaledown_window=2)
def check(spec,batches,original,corrected,auth):
    from punctuation_check.runner import run
    results.reload()
    try:return run(spec,batches,original,corrected,auth)
    finally:results.commit()
@app.local_entrypoint()
def main(reviewed_commit:str=''):
    assert reviewed_commit
    head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
    commit=subprocess.check_output(['git','rev-parse',reviewed_commit+'^{commit}'],text=True).strip();assert head==commit
    m=json.loads(Path('punctuation_check/inputs/manifest.json').read_text())
    for p,h in {**m['source_sha256'],**m['input_sha256']}.items():assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h,p
    protected=['punctuation_check/PLAN.md','modal_punctuation_check.py']+[p.as_posix() for p in Path('punctuation_check').glob('*.py')]+[p.as_posix() for p in Path('punctuation_check/inputs').iterdir()]
    for p in protected:
        subprocess.run(['git','ls-files','--error-unmatch',p],check=True,capture_output=True)
        subprocess.run(['git','diff','--exit-code',commit,'--',p],check=True,capture_output=True)
    runtime=['src/inference.py','src/subject_patch_v4.py','src/causal_design_v4.py','punctuation_check/runner.py','ending_check/runner.py']
    auth={'execution_commit':commit,'post_hoc':True,'launched_utc':datetime.now(timezone.utc).isoformat(),'input_manifest_sha256':hashlib.sha256(Path('punctuation_check/inputs/manifest.json').read_bytes()).hexdigest(),'runtime_sha256':{p:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in runtime}}
    root=Path('punctuation_check/results')/commit;root.mkdir(parents=True,exist_ok=False);(root/'launch.json').write_text(json.dumps(auth,indent=2))
    read=lambda p:[json.loads(x) for x in Path(p).read_text(encoding='utf8').splitlines()]
    batches=json.loads(Path('punctuation_check/inputs/batches.json').read_text(encoding='utf8'))
    original=read('data/revision-v4/subject_facts.jsonl');corrected=read('ending_check/inputs/corrected.jsonl');specs=json.loads(Path('configs/models.json').read_text())
    returned=list(check.starmap([(s,batches,original,corrected,auth) for s in specs],return_exceptions=True));runs=[]
    for spec,val in zip(specs,returned):
        out=root/spec['id'].replace('/','--');out.mkdir()
        if isinstance(val,Exception): summary={'model':spec['id'],'status':'transport_failed','error_type':type(val).__name__,'error':str(val)}
        else:
            summary,blob=val
            with zipfile.ZipFile(io.BytesIO(blob)) as z:
                assert all(Path(n).name==n for n in z.namelist());z.extractall(out)
        (out/'return.json').write_text(json.dumps(summary,indent=2));runs.append(summary);print(json.dumps(summary),flush=True)
    (root/'runs.json').write_text(json.dumps(runs,indent=2));assert all(r['status']=='complete' for r in runs)
