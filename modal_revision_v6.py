"""Authorized v6 continuation; immutable prior data, maximum five H100 workers."""
from pathlib import Path
import io, json, zipfile
import modal
from modal_verma_v5 import image as base_image, results, models, import_repair, archive, PY, UP

app = modal.App('samewords-revision-v6')
image = (base_image.run_commands(PY+' -m pip install uroman==1.3.1.1')
    .add_local_python_source('modal_verma_v5')
    .add_local_file('scripts/factorial_v6.py', '/audit/factorial_v6.py')
    .add_local_file('scripts/matched_analysis_v6.py', '/audit/matched_analysis_v6.py')
    .add_local_file('src/metrics.py', '/audit/project_metrics.py')
    .add_local_file('scripts/collect_dakshina_v6.py', '/audit/collect.py')
    .add_local_file('scripts/prepare_dakshina_v6.py', '/audit/prepare.py')
    .add_local_file('data/processed/natural.jsonl', '/inputs/natural.jsonl')
    .add_local_file('configs/revision-v5/dakshina_manifest.json', '/inputs/dakshina_manifest.json'))

def authorization():
    import subprocess
    audit=json.loads(Path('reports/revision-v6/provenance/reference_provenance.json').read_text())
    assert audit['all_checks_passed']
    record=json.loads(Path('configs/revision-v6/amendment_commit.json').read_text())
    assert subprocess.run(['git','merge-base','--is-ancestor',record['amendment_commit'],'HEAD']).returncode==0
    assert not subprocess.check_output(['git','status','--porcelain'],text=True).strip(), 'Commit implementation before execution'
    return {'amendment_commit':record['amendment_commit'],'execution_commit':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),'provenance_audit_passed':True}

@app.function(image=image,cpu=4,memory=16384,timeout=14400,volumes={'/results':results},max_containers=8)
def factorial(job, setup, mapping, auth):
    import subprocess,tempfile,os,uuid
    results.reload();base=Path('/results/verma-v5')/job['model'].replace('/','--')
    out=Path('/results/revision-v6')/job.get('output_family','factorial')/job['model'].replace('/','--')/(job['variant']+'_'+str(job['panel_size']))
    if out.exists():
        if (out/'analysis.json').exists():
            return {**job,'returncode':0,'reused_completed_result':True,'remote_result_path':str(out)},archive(out),'Completed result reused after interrupted delivery.'
        out=out.with_name(out.name+'_preemption_retry_'+uuid.uuid4().hex[:10])
    scratch=Path(tempfile.mkdtemp(prefix='v6-factorial-'));import_repair(scratch/'source')
    plan={**job,**auth,'source':str(scratch/'source/language-specific-features/scripts'),'out':str(out),
          'aliases':[x['alias'] for x in setup['languages']], 'roots':{v:str(base/t/v) for v,t in mapping.items()}}
    (scratch/'plan.json').write_text(json.dumps(plan));out.parent.mkdir(parents=True,exist_ok=True)
    log=out.parent/(out.name+'.log')
    with log.open('w') as f:proc=subprocess.run([PY,'/audit/factorial_v6.py','--plan',str(scratch/'plan.json')],stdout=f,stderr=subprocess.STDOUT,timeout=14000)
    results.commit()
    return {**job,'returncode':proc.returncode,'remote_result_path':str(out)},archive(out) if out.exists() else b'',log.read_text()[-4000:]

@app.function(image=image,cpu=4,memory=8192,timeout=1200,volumes={'/results':results})
def prepare(auth):
    import subprocess
    results.reload();out=Path('/results/revision-v6/dakshina_inputs');out.parent.mkdir(exist_ok=True)
    proc=subprocess.run([PY,'/audit/prepare.py','--source',UP,'--natural','/inputs/natural.jsonl',
        '--manifest','/inputs/dakshina_manifest.json','--out',str(out)],capture_output=True,text=True)
    (out.parent/'preparation.log').write_text(proc.stdout+'\n'+proc.stderr)
    results.commit();assert proc.returncode==0,proc.stderr[-3000:]
    return json.loads((out/'manifest.json').read_text()),archive(out)

@app.function(image=image,gpu='H100',cpu=4,memory=49152,timeout=5400,retries=0,
              volumes={'/results':results,'/models':models},max_containers=5,scaledown_window=2)
def count(job,setup,mapping,auth):
    import os,subprocess,shutil,tempfile,time,hashlib
    results.reload();start=time.time();spec=job['model'];side=job['side'];native=side=='native'
    out=Path('/results/revision-v6/dakshina')/spec['id'].replace('/','--')/side
    out.mkdir(parents=True,exist_ok=False);scratch=Path(tempfile.mkdtemp(prefix='v6-count-'))
    checkout=scratch/'source';(out/'import_only.patch').write_text(import_repair(checkout))
    script=checkout/'language-specific-features/scripts';project=scratch/'project'
    data=project/'data/multilingual_datasets/flores_plus_romanized';data.mkdir(parents=True)
    base=Path('/results/verma-v5')/spec['id'].replace('/','--');refmode='native' if native else 'diacritics'
    reference=base/mapping[refmode]/refmode;aliases={r['alias']:r for r in setup['languages']}
    model_path='/models/verma-v5/'+spec['id']+'/'+spec['revision'];L,D=(26,9216) if 'gemma' in spec['id'] else (16,8192)
    paths=[];sources={}
    for item in setup['languages']:
        alias=item['alias'];variant='human' if native else side
        src=(Path('/results/revision-v6/dakshina_inputs')/variant if alias in ['hi','ur'] else Path('/results/verma-v5/preparation/diacritics'))/(item['code']+'.dev.romanized.jsonl')
        shutil.copyfile(src,data/src.name);sources[alias]={'path':str(src),'sha256':hashlib.sha256(src.read_bytes()).hexdigest()}
        suffix='' if native else '_romanized'
        if alias not in ['hi','ur']:
            old=reference/'counts/icu_dakshina'/(alias+suffix+'.pt');dest=out/'counts/icu_dakshina'/old.name
            dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(old,dest)
        else:
            paths.append({'alias':alias,'path':str(data/src.name),'bootstrap_seed':20260930 if alias=='hi' else 20260931,
                          'reference':str(out/'counts/icu_dakshina'/(alias+suffix+'.pt'))})
    flag=[] if native else ['--romanized'];panel='{'+','.join(aliases)+'}'
    commands=[
        [PY,str(script/'activations_count.py'),spec['id'],'--hidden-dim',str(D),'--dataset-configs','icu_dakshina:{hi,ur}:dev:0:1000','--layer',f'model.layers.{{0..{L-1}}}.mlp.act_fn','--out-dir',str(out),'--out-path','counts','--local-model-path',model_path]+flag,
        [PY,str(script/'identify.py'),'--model',spec['id'],'--layer',f'model.layers.{{0..{L-1}}}.mlp','--dataset-configs','icu_dakshina:'+panel,'--in-dir',str(out),'--in-path','counts','--out-dir',str(out),'--out-path','specific','--out-filename','lape_neuron.pt','--algorithm','lape','--lang-specific']+flag]
    plan={**auth,'model_id':spec['id'],'model_path':model_path,'out':str(out/'sentence_counts'),'text_side':'native' if native else 'roman',
          'languages':paths,'dtype':'float32','cutoffs':[0.],'remove_bos':False}
    (scratch/'plan.json').write_text(json.dumps(plan));commands.append([PY,'/audit/collect.py','--plan',str(scratch/'plan.json')])
    metadata={**auth,'job':job,'commands':commands,'sources':sources,'collection_plan':plan,'returncodes':[]}
    env=dict(os.environ,MI_PROJECT_ROOT=str(project),HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',CUBLAS_WORKSPACE_CONFIG=':4096:8')
    try:
        for i,command in enumerate(commands):
            with (out/f'stage_{i}.log').open('w') as log:
                proc=subprocess.run(command,cwd=checkout,env=env,stdout=log,stderr=subprocess.STDOUT,timeout=5100)
            metadata['returncodes'].append(proc.returncode);results.commit()
            if proc.returncode:break
    finally:
        metadata['seconds']=time.time()-start;(out/'run.json').write_text(json.dumps(metadata,indent=2));results.commit()
    return metadata,archive(out,exclude=('counts','sentence_counts'))

@app.function(image=image,cpu=4,memory=24576,timeout=14400,volumes={'/results':results},max_containers=2)
def analyze_matched(spec,setup,mapping,auth):
    import subprocess,tempfile
    results.reload();base=Path('/results/verma-v5')/spec['id'].replace('/','--')
    matched=Path('/results/revision-v6/dakshina')/spec['id'].replace('/','--')
    out=Path('/results/revision-v6/matched_analysis')/spec['id'].replace('/','--');out.parent.mkdir(parents=True,exist_ok=True)
    scratch=Path(tempfile.mkdtemp(prefix='v6-matched-'));import_repair(scratch/'source')
    aliases=[x['alias'] for x in setup['languages']];arrays={};point_refs={}
    for mode in ['native','ascii','diacritics']:
        arrays['reference_'+mode]={a:str(base/mapping[mode]/mode/'sentence_counts'/(a+'_probabilities.npy')) for a in aliases}
    for mode in ['native','human','ascii','diacritics','uroman']:
        root=matched/mode;run=json.loads((root/'run.json').read_text());assert run['returncodes']==[0,0,0]
        audit=json.loads((root/'sentence_counts/audit.json').read_text());assert len(audit['languages'])==2
        assert all(r['different_counts']==0 and r['tokens']==r['reference_tokens'] for r in audit['languages'])
        background='native' if mode=='native' else 'diacritics'
        arrays['matched_'+mode]={a:str(root/'sentence_counts/cutoff_0.0'/(a+'_probabilities.npy')) if a in ['hi','ur'] else arrays['reference_'+background][a] for a in aliases}
        point_refs[mode]=str(root/'specific'/('lape_neuron'+('' if mode=='native' else '_romanized')+'.pt'))
    plan={**auth,'model':spec['id'],'out':str(out),'source':str(scratch/'source/language-specific-features/scripts'),
          'aliases':aliases,'arrays':arrays,'released_selected_files':point_refs}
    (scratch/'plan.json').write_text(json.dumps(plan));log=out.parent/(out.name+'.log')
    with log.open('w') as f:proc=subprocess.run([PY,'/audit/matched_analysis_v6.py','--plan',str(scratch/'plan.json')],stdout=f,stderr=subprocess.STDOUT,timeout=14000)
    results.commit();return {'model':spec['id'],'returncode':proc.returncode},archive(out) if out.exists() else b'',log.read_text()[-4000:]

@app.local_entrypoint()
def main(mode:str='factorial'):
    auth=authorization();setup=json.loads(Path('configs/revision-v5/setup.json').read_text())
    setup['models']=[m for m in setup['models'] if m['id'] in ['google/gemma-2-2b','meta-llama/Llama-3.2-1B']]
    assert len(setup['models'])==2
    mapping=json.loads(Path('configs/revision-v5/analysis_sources.json').read_text())
    if mode=='prepare':
        manifest,blob=prepare.remote(auth);out=Path('data/revision-v6/dakshina_inputs');out.mkdir(parents=True,exist_ok=False)
        with zipfile.ZipFile(io.BytesIO(blob)) as z:z.extractall(out)
        p=Path('reports/revision-v6/reproducibility/dakshina_preparation.json');p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(manifest,indent=2))
        print(json.dumps(manifest));return
    if mode in ['factorial','factorial_retry']:
        jobs=[{'model':m['id'],'variant':v,'panel_size':n} for m in setup['models'] for v in ['diacritics','ascii'] for n in [11,9]]
        if mode=='factorial_retry':
            jobs=[{**j,'output_family':'factorial_recovery1'} for j in jobs if (Path('results/revision-v6/factorial')/j['model'].replace('/','--')/(j['variant']+'_'+str(j['panel_size']))/'return.json').exists()
                  and json.loads((Path('results/revision-v6/factorial')/j['model'].replace('/','--')/(j['variant']+'_'+str(j['panel_size']))/'return.json').read_text()).get('returncode')!=0]
            assert jobs,'No recorded failed factorial jobs to retry'
        returned=list(factorial.starmap([(j,setup,mapping[j['model']],auth) for j in jobs],return_exceptions=True))
        failures=[]
        for job,result in zip(jobs,returned):
            out=Path('results/revision-v6')/job.get('output_family','factorial')/job['model'].replace('/','--')/(job['variant']+'_'+str(job['panel_size']));out.mkdir(parents=True,exist_ok=True)
            if isinstance(result,Exception):metadata={**job,'error_type':type(result).__name__,'error':str(result)}
            else:
                metadata,blob,tail=result
                if blob:
                    with zipfile.ZipFile(io.BytesIO(blob)) as z:z.extractall(out)
                (out/'log_tail.txt').write_text(tail,encoding='utf-8')
            (out/'return.json').write_text(json.dumps(metadata,indent=2));print(json.dumps(metadata),flush=True)
            if metadata.get('returncode')!=0:failures.append(metadata)
        assert not failures,failures
        return
    if mode=='matched':
        failures=[]
        for metadata,blob,tail in analyze_matched.starmap([(s,setup,mapping[s['id']],auth) for s in setup['models']]):
            out=Path('results/revision-v6/matched_analysis')/metadata['model'].replace('/','--');out.mkdir(parents=True,exist_ok=True)
            if blob:
                with zipfile.ZipFile(io.BytesIO(blob)) as z:z.extractall(out)
            (out/'log_tail.txt').write_text(tail,encoding='utf-8');print(json.dumps(metadata),flush=True)
            if metadata['returncode']:failures.append(metadata)
        assert not failures,failures
        return
    assert mode=='count'
    jobs=[{'model':m,'side':s} for m in setup['models'] for s in ['native','human','diacritics','ascii','uroman']]
    returned=list(count.starmap([(j,setup,mapping[j['model']['id']],auth) for j in jobs],return_exceptions=True))
    failures=[]
    for job,result in zip(jobs,returned):
        out=Path('results/revision-v6/dakshina')/job['model']['id'].replace('/','--')/job['side'];out.mkdir(parents=True,exist_ok=True)
        if isinstance(result,Exception):metadata={'job':job,'error_type':type(result).__name__,'error':str(result)}
        else:
            metadata,blob=result
            with zipfile.ZipFile(io.BytesIO(blob)) as z:z.extractall(out)
        (out/'return.json').write_text(json.dumps(metadata,indent=2))
        print(json.dumps({k:v for k,v in metadata.items() if k not in ['commands','sources','collection_plan']}),flush=True)
        if metadata.get('returncodes')!=[0,0,0]:failures.append(metadata)
    assert not failures,'Failed attempts retained'
