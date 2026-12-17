"""Post-hoc donor intervention, launched only after the matched-count GPU batch."""
from pathlib import Path
import hashlib, io, json, zipfile
import modal
if modal.is_local():
    from modal_revision_v6 import authorization
models=modal.Volume.from_name('samewords-research-models');results=modal.Volume.from_name('samewords-research-results')
image=(modal.Image.debian_slim(python_version='3.11')
 .pip_install('torch==2.6.0','transformers==4.51.3','huggingface-hub==0.30.2','accelerate==1.6.0',
              'numpy==2.2.5','scipy==1.15.2','safetensors==0.5.3','sentencepiece==0.2.0','protobuf','regex')
 .env({'HF_HUB_OFFLINE':'1','TRANSFORMERS_OFFLINE':'1','TOKENIZERS_PARALLELISM':'false','OMP_NUM_THREADS':'4'})
 .add_local_dir('src','/root/src'))
app=modal.App('samewords-donor-v6')

@app.function(image=image,gpu='H100',volumes={'/models':models,'/results':results},cpu=4,memory=65536,
 timeout=3600,retries=0,max_containers=5,scaledown_window=2)
def donor(spec,rows,auth):
    from src.subject_context_v6 import run
    results.reload()
    try:return run(spec,rows,auth)
    finally:results.commit()

@app.local_entrypoint()
def main():
    auth=authorization();path=Path('data/revision-v4/subject_facts.jsonl')
    manifest=json.loads(Path('configs/causal_v4_cohort_manifest.json').read_text())
    assert hashlib.sha256(path.read_bytes()).hexdigest()==manifest['cohort_sha256']
    rows=[json.loads(s) for s in path.read_text(encoding='utf-8').splitlines()];specs=json.loads(Path('configs/models.json').read_text())
    failures=[]
    returned=list(donor.starmap([(s,rows,auth) for s in specs],return_exceptions=True))
    for spec,value in zip(specs,returned):
        out=Path('results/revision-v6/donor')/spec['id'].replace('/','--');out.mkdir(parents=True,exist_ok=True)
        if isinstance(value,Exception):metadata={'model':spec['id'],'error_type':type(value).__name__,'error':str(value)};failures.append(metadata)
        else:
            metadata,blob=value
            with zipfile.ZipFile(io.BytesIO(blob)) as z:z.extractall(out)
        (out/'return.json').write_text(json.dumps(metadata,indent=2));print(json.dumps(metadata),flush=True)
    assert not failures,'Failures preserved; investigate parity before combining results'
