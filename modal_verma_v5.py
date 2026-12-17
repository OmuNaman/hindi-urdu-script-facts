"""Isolated authors' environment and full-panel reproduction. Max five H100s."""
from pathlib import Path
import io,json,zipfile
import modal
REV='f0a38142cc8281c5b72080d6ea3f374c9328cc3c'
PY='/opt/verma-venv/bin/python'
UP='/opt/verma-upstream'
if modal.is_local():
    from huggingface_hub import get_token
    hf_secret=modal.Secret.from_dict({'HF_TOKEN':get_token()})
else:hf_secret=modal.Secret.from_dict({})
results=modal.Volume.from_name('samewords-research-results')
models=modal.Volume.from_name('samewords-research-models')
app=modal.App('samewords-verma-v5')
download_image=modal.Image.debian_slim(python_version='3.11').pip_install('huggingface-hub==0.30.2')
deps=['torch==2.6.0','transformers==4.51.3','accelerate==1.3.0','huggingface-hub==0.30.2',
      'numpy==2.1.2','pandas==2.2.3','datasets==3.4.1','bracex==2.5.post1','python-dotenv==1.0.1',
      'eai-sparsify==1.1.3','nnsight==0.4.1','beartype==0.20.2','PyICU==2.16','sentencepiece==0.2.0']
image=(modal.Image.debian_slim(python_version='3.11')
    .apt_install('git','libicu-dev','build-essential','pkg-config')
    .run_commands(f'git clone https://github.com/loadthecode0/multilingual-interpretability.git {UP}',
                  f'git -C {UP} checkout --detach {REV}',
                  'python -m venv /opt/verma-venv',
                  '/opt/verma-venv/bin/pip install '+' '.join(deps))
    .env({'TOKENIZERS_PARALLELISM':'false','OMP_NUM_THREADS':'4','OPENBLAS_NUM_THREADS':'4','PYTHONUNBUFFERED':'1'})
    )
runner_image=(image.add_local_file('scripts/verma_v5_auxiliary.py','/audit/verma_v5_auxiliary.py')
              .add_local_file('scripts/analyze_verma_v5.py','/audit/analyze_verma_v5.py'))
def archive(root,exclude=()):
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
        for p in Path(root).rglob('*'):
            if p.is_file() and not any(s in p.parts for s in exclude):z.write(p,p.relative_to(root))
    return buf.getvalue()

@app.function(image=download_image,secrets=[hf_secret],cpu=2,memory=8192,timeout=1800,retries=0,
              volumes={'/models':models,'/results':results},scaledown_window=2,max_containers=2)
def prefetch(spec):
    from huggingface_hub import snapshot_download
    import hashlib,time
    start=time.time();target=Path('/models/verma-v5')/spec['id']/spec['revision']
    snapshot_download(spec['id'],revision=spec['revision'],local_dir=target,
                      allow_patterns=['*.json','*.safetensors','tokenizer.model'],max_workers=5)
    manifest={'model':spec['id'],'revision':spec['revision'],'path':str(target),'files':{
        str(p.relative_to(target)):hashlib.sha256(p.read_bytes()).hexdigest()
        for p in target.rglob('*') if p.is_file() and '.cache' not in p.parts},'seconds':time.time()-start}
    dest=Path('/results/verma-v5/model_manifests');dest.mkdir(parents=True,exist_ok=True)
    (dest/(spec['id'].replace('/','--')+'.json')).write_text(json.dumps(manifest,indent=2))
    models.commit();results.commit();return manifest

@app.function(image=image,secrets=[hf_secret],cpu=4,memory=16384,timeout=2400,retries=0,
              volumes={'/results':results},scaledown_window=2)
def prepare(setup):
    import os,subprocess,hashlib,time
    start=time.time();out=Path('/results/verma-v5/preparation');out.mkdir(parents=True,exist_ok=True)
    env=dict(os.environ,PATH='/opt/verma-venv/bin:'+os.environ['PATH'])
    commands=[]
    # No model is loaded in this stage, including the pristine import preflight.
    for name,cmd in [('environment',[PY,'-m','pip','freeze']),('pristine_import',[PY,UP+'/language-specific-features/scripts/activations_count.py','--help'])]:
        p=subprocess.run(cmd,env=env,cwd=UP,capture_output=True,text=True)
        (out/(name+'.log')).write_text(p.stdout+'\n'+p.stderr)
        commands.append({'stage':name,'command':cmd,'returncode':p.returncode})
    # The upstream script has no revision option. Require unchanged remote HEAD
    # and exact text/id equality to our committed pinned-file hashes afterward.
    check="from huggingface_hub import HfApi; assert HfApi().dataset_info('openlanguagedata/flores_plus').sha == '"+setup['dataset_revision']+"'"
    subprocess.run([PY,'-c',check],env=env,check=True)
    for variant in ['diacritics','ascii']:
        dest=out/variant;dest.mkdir(exist_ok=True)
        cmd=['bash','data/run_romanize_flores_plus.sh','dev',str(dest)]+(['--ascii'] if variant=='ascii' else [])
        with (out/(variant+'.log')).open('w') as log:
            p=subprocess.run(cmd,cwd=UP,env=env,stdout=log,stderr=subprocess.STDOUT,timeout=1800)
        commands.append({'stage':variant,'command':cmd,'returncode':p.returncode})
        results.commit()
        if p.returncode:break
    subprocess.run([PY,'-c',check],env=env,check=True)
    checked=[]
    for variant in ['diacritics','ascii']:
        for lang in setup['languages']:
            f=out/variant/(lang['code']+'.dev.romanized.jsonl')
            if not f.exists():continue
            rows=[json.loads(s) for s in f.read_text().splitlines()]
            digest=hashlib.sha256(('\n'.join(r['text_original'] for r in rows)+'\n').encode()).hexdigest()
            assert len(rows)==997 and digest==lang['text_sha256'],(variant,lang['code'])
            checked.append({'variant':variant,'language':lang['code'],'n':len(rows),'sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'pinned_original_text_equal':True})
    p=subprocess.run([PY,'-c','import icu,json;print(json.dumps({"icu":icu.ICU_VERSION,"pyicu":icu.VERSION}))'],env=env,capture_output=True,text=True,check=True)
    metadata={'commands':commands,'files':checked,'icu':json.loads(p.stdout),'seconds':time.time()-start,'model_inference_performed':False}
    (out/'preparation.json').write_text(json.dumps(metadata,indent=2));results.commit()
    return metadata,archive(out)

def import_repair(destination):
    """Copy the pristine checkout; repair only its intrinsically ambiguous import."""
    import shutil,difflib
    shutil.copytree(UP,destination,ignore=shutil.ignore_patterns('.git'))
    path=Path(destination)/'language-specific-features/scripts/loader.py';before=path.read_text()
    replacement="import importlib.util\n_paths_spec = importlib.util.spec_from_file_location('verma_paths', Path(__file__).resolve().parent.parent.parent / 'utils/paths.py')\npaths = importlib.util.module_from_spec(_paths_spec)\n_paths_spec.loader.exec_module(paths)"
    assert before.count('from utils import paths')==1
    after=before.replace('from utils import paths',replacement);path.write_text(after)
    return ''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),fromfile='a/language-specific-features/scripts/loader.py',tofile='b/language-specific-features/scripts/loader.py'))

@app.function(image=runner_image,gpu='H100',cpu=4,memory=49152,timeout=10800,retries=0,
              volumes={'/results':results,'/models':models},scaledown_window=2,max_containers=5)
def reference(spec,mode,setup,prereg_commit,attempt='primary',resume_from=''):
    import os,subprocess,shutil,time,hashlib,tempfile
    start=time.time();results.reload();root=Path('/results/verma-v5')/spec['id'].replace('/','--')/attempt/mode
    if (root/'run.json').exists():raise RuntimeError('Output exists; use a new attempt label, never overwrite a result.')
    root.mkdir(parents=True,exist_ok=True)
    scratch=Path(tempfile.mkdtemp(prefix='verma-v5-'))
    project=scratch/'input';data=project/'data/multilingual_datasets/flores_plus_romanized';data.mkdir(parents=True)
    variant='ascii' if mode=='native' else mode
    for p in Path('/results/verma-v5/preparation',variant).glob('*.romanized.jsonl'):
        shutil.copyfile(p,data/p.name)
    assert len(list(data.glob('*.jsonl')))==12 # eleven languages plus combined output
    checkout=scratch/'execution'
    diff=import_repair(checkout);(root/'import_only.patch').write_text(diff)
    script=str(checkout/'language-specific-features/scripts')+'/'
    model_path='/models/verma-v5/'+spec['id']+'/'+spec['revision']
    env=dict(os.environ,MI_PROJECT_ROOT=str(project),HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',CUBLAS_WORKSPACE_CONFIG=':4096:8')
    panel='{'+','.join(x['alias'] for x in setup['languages'])+'}'
    L=26 if spec['id']=='google/gemma-2-2b' else 16;D=9216 if L==26 else 8192
    flag=[] if mode=='native' else ['--romanized']
    reused=[]
    if resume_from:
        old=root.parent.parent/resume_from/mode/'counts/icu_dakshina'
        new=root/'counts/icu_dakshina';new.mkdir(parents=True,exist_ok=True)
        for item in setup['languages']:
            name=item['alias']+('' if mode=='native' else '_romanized')+'.pt'
            src=old/name
            if not src.exists():continue
            # Only complete serialized language aggregates are reused. The
            # independent sentence audit still must match every count exactly.
            check=subprocess.run([PY,'-c',"import sys,torch; r=torch.load(sys.argv[1],weights_only=False); assert r['num_examples']==997; assert r['over_zero_token'].shape==("+str(L)+","+str(D)+"); assert r['num_tokens']>0",str(src)],capture_output=True,text=True)
            if check.returncode:continue
            shutil.copyfile(src,new/name)
            reused.append({'alias':item['alias'],'source':str(src),'sha256':hashlib.sha256(src.read_bytes()).hexdigest()})
    missing=[x['alias'] for x in setup['languages'] if x['alias'] not in {r['alias'] for r in reused}]
    count_panel='{'+','.join(missing)+'}'
    commands=[
        [PY,script+'activations_count.py',spec['id'],'--hidden-dim',str(D),'--dataset-configs','icu_dakshina:'+count_panel+':dev:0:1000','--layer',f'model.layers.{{0..{L-1}}}.mlp.act_fn','--out-dir',str(root),'--out-path','counts','--local-model-path',model_path]+flag,
        [PY,script+'identify.py','--model',spec['id'],'--layer',f'model.layers.{{0..{L-1}}}.mlp','--dataset-configs','icu_dakshina:'+panel,'--in-dir',str(root),'--in-path','counts','--out-dir',str(root),'--out-path','specific','--out-filename','lape_neuron.pt','--algorithm','lape','--lang-specific']+flag,
        [PY,'/audit/verma_v5_auxiliary.py','--model-path',model_path,'--data',str(data),'--out',str(root/'sentence_counts'),'--reference',str(root),'--mode',mode,'--panel',json.dumps(setup['languages'])]
    ]
    metadata={'model':spec,'mode':mode,'attempt':attempt,'prereg_commit':prereg_commit,'execution_commit':setup.get('execution_commit',prereg_commit),'upstream_commit':REV,
              'modification':'import-only repair; released count and selector bodies unchanged','commands':commands,'returncodes':[],
              'data_hashes':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in data.glob('*.jsonl')},'reused_complete_languages':reused}
    try:
        for stage,cmd in enumerate(commands):
            if stage==0 and not missing:
                metadata['returncodes'].append(0)
                (root/'stage_0.log').write_text('All 11 complete language aggregates reused; source paths and hashes are in run.json.\n')
                continue
            with (root/f'stage_{stage}.log').open('w') as log:
                proc=subprocess.run(cmd,cwd=checkout,env=env,stdout=log,stderr=subprocess.STDOUT,timeout=8000 if stage==0 else 1800)
            metadata['returncodes'].append(proc.returncode)
            (root/'progress.json').write_text(json.dumps(metadata,indent=2));results.commit()
            if proc.returncode:break
    finally:
        metadata['seconds']=time.time()-start
        (root/'run.json').write_text(json.dumps(metadata,indent=2));results.commit()
    return metadata,archive(root,exclude=('counts','sentence_counts'))

@app.function(image=runner_image,cpu=4,memory=24576,timeout=3600,retries=0,
              volumes={'/results':results},scaledown_window=2)
def analyze(spec,setup,attempt,mode_attempts=None):
    import os,subprocess,tempfile
    results.reload();root=Path('/results/verma-v5')/spec['id'].replace('/','--')/attempt
    scratch=Path(tempfile.mkdtemp(prefix='verma-v5-analysis-'))
    import_repair(scratch/'source')
    (scratch/'setup.json').write_text(json.dumps(setup))
    command=[PY,'/audit/analyze_verma_v5.py','--root',str(root),'--source',str(scratch/'source/language-specific-features/scripts'),'--setup',str(scratch/'setup.json')]
    root.mkdir(parents=True,exist_ok=True)
    if mode_attempts:
        command+=['--mode-roots',json.dumps({m:str(root.parent/t/m) for m,t in mode_attempts.items()})]
    with (root/'analysis.log').open('w') as log:
        proc=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT,env=dict(os.environ),timeout=3400)
    results.commit()
    return {'model':spec['id'],'returncode':proc.returncode},archive(root,exclude=('counts','sentence_counts'))

@app.local_entrypoint()
def main(mode:str='prepare',only:str='google/gemma-2-2b',attempt:str='primary',conditions:str='native,ascii,diacritics',plan:str=''):
    setup=json.loads(Path('configs/revision-v5/setup.json').read_text())
    if mode=='prepare':
        metadata,z=prepare.remote(setup)
        out=Path('data/revision-v5/preparation');out.mkdir(parents=True,exist_ok=True)
        with zipfile.ZipFile(io.BytesIO(z)) as f:f.extractall(out)
        public=Path('reports/revision-v5/setup');public.mkdir(parents=True,exist_ok=True)
        for name in ['environment.log','pristine_import.log','preparation.json']:
            (public/name).write_bytes((out/name).read_bytes())
        print(json.dumps(metadata,indent=2))
    elif mode=='prefetch':
        specs=[s for s in setup['models'] if s['id'] in only.split(',')]
        for manifest in prefetch.map(specs):
            out=Path('reports/revision-v5/setup/model_manifests');out.mkdir(parents=True,exist_ok=True)
            (out/(manifest['model'].replace('/','--')+'.json')).write_text(json.dumps(manifest,indent=2))
            print(json.dumps({'model':manifest['model'],'files':len(manifest['files']),'seconds':manifest['seconds']}))
    elif mode=='reference':
        import subprocess,hashlib
        commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
        prereg_commit=subprocess.check_output(['git','log','--diff-filter=A','--format=%H','--','prereg_verma_repro.md'],text=True).strip()
        setup['execution_commit']=commit
        prereg=Path('prereg_verma_repro.md');assert prereg.exists()
        assert subprocess.check_output(['git','status','--porcelain','--','prereg_verma_repro.md','modal_verma_v5.py','scripts/verma_v5_auxiliary.py'],text=True).strip()==''
        prep=json.loads(Path('reports/revision-v5/setup/preparation.json').read_text());assert len(prep['files'])==22
        specs=[s for s in setup['models'] if s['id'] in only.split(',')]
        assert len(specs)==len(only.split(','))
        from src.budget import reserve
        selected_modes=conditions.split(',');assert set(selected_modes)<={'native','ascii','diacritics'}
        entries=json.loads(Path(plan).read_text()) if plan else [{'model':s['id'],'mode':m,'attempt':attempt} for s in specs for m in selected_modes]
        reserve('verma-v5-'+attempt,len(entries),10800)
        jobs=[(next(s for s in specs if s['id']==e['model']),e['mode'],setup,prereg_commit,e['attempt'],e.get('resume_from','')) for e in entries]
        failures=[]
        for result in reference.starmap(jobs,return_exceptions=True):
            if isinstance(result,Exception):
                failures.append({'type':type(result).__name__,'message':str(result)});print('Reference task failed:',type(result).__name__,flush=True);continue
            metadata,z=result
            out=Path('results/verma-v5')/metadata['model']['id'].replace('/','--')/attempt/metadata['mode'];out.mkdir(parents=True,exist_ok=True)
            with zipfile.ZipFile(io.BytesIO(z)) as f:f.extractall(out)
            print(json.dumps(metadata),flush=True)
        if failures:
            out=Path('results/verma-v5');out.mkdir(parents=True,exist_ok=True)
            (out/(attempt+'_failures.json')).write_text(json.dumps(failures,indent=2))
    elif mode=='analyze':
        specs=[s for s in setup['models'] if s['id'] in only.split(',')]
        for spec in specs:
            mapping=json.loads(Path(plan).read_text()).get(spec['id']) if plan else None
            metadata,z=analyze.remote(spec,setup,attempt,mapping)
            out=Path('results/verma-v5')/spec['id'].replace('/','--')/attempt;out.mkdir(parents=True,exist_ok=True)
            with zipfile.ZipFile(io.BytesIO(z)) as f:f.extractall(out)
            print(json.dumps(metadata))
    else:raise ValueError(mode)
