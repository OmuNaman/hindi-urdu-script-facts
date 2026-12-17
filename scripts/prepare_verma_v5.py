"""Freeze source/data provenance without performing model inference."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import argparse, hashlib, json, pickle, re, shutil, subprocess
from huggingface_hub import HfApi, hf_hub_download, get_token

ROOT = Path(__file__).resolve().parents[1]
UPSTREAM = ROOT.parent / 'verma-repro-v5' / 'upstream'
DATA_REV = '5fec6c13f9e5a4db2f745d4ec0d7c9721ddc4f06'
REPO_REV = 'f0a38142cc8281c5b72080d6ea3f374c9328cc3c'
OUT = ROOT / 'data/revision-v5'
META = ROOT / 'configs/revision-v5'
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    OUT.mkdir(parents=True, exist_ok=True); META.mkdir(parents=True, exist_ok=True)
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=UPSTREAM,text=True).strip()==REPO_REV
    script=UPSTREAM/'data/run_romanize_flores_plus.sh'
    panel=re.search(r'^LANGS="([^"]+)"',script.read_text(),re.M).group(1).split(',')
    aliases=re.search(r'^LANG_SET="\{([^}]+)\}"',(UPSTREAM/'language-specific-features/shell/run_icu_dakshina_lape_pipeline_gemma.sh').read_text(),re.M).group(1).split(',')
    assert len(panel)==len(aliases)==11
    token=get_token(); api=HfApi(token=token)
    assert api.whoami()['name'].lower()=='omunaman'
    def download(pair):
        code,alias=pair
        p=Path(hf_hub_download('openlanguagedata/flores_plus',f'dev/{code}.jsonl',repo_type='dataset',revision=DATA_REV,token=token))
        records=[json.loads(x) for x in p.read_text(encoding='utf-8').splitlines()]
        assert len(records)==997,(code,len(records))
        assert len({r['id'] for r in records})==997
        shutil.copyfile(p, OUT/f'{code}.dev.jsonl')
        texts=[r['text'] for r in records]
        cache=UPSTREAM/f'data/multilingual_datasets/flores_plus/{alias}-dev.pkl'
        row={'code':code,'alias':alias,'n':997,'raw_sha256':sha(p),'ordered_ids_sha256':hashlib.sha256(json.dumps([r['id'] for r in records]).encode()).hexdigest(),'text_sha256':hashlib.sha256(('\n'.join(texts)+'\n').encode()).hexdigest(),'cached_file_present':cache.exists()}
        if cache.exists():
            cached=pickle.loads(cache.read_bytes())
            if hasattr(cached,'column_names'): cached=cached['text']
            elif hasattr(cached,'to_dict'): cached=cached.to_dict('records')
            if isinstance(cached,dict): cached=cached.get('text',cached.get('sentence',cached))
            if len(cached) and isinstance(cached[0],dict): cached=[r.get('text',r.get('sentence')) for r in cached]
            row.update(cached_sha256=sha(cache),cached_n=len(cached),equal_ordered_text=list(cached)==texts,matching_positions=sum(a==b for a,b in zip(cached,texts)))
        return row
    with ThreadPoolExecutor(max_workers=5) as pool: rows=list(pool.map(download,zip(panel,aliases)))
    assert len({r['ordered_ids_sha256'] for r in rows})==1
    specs=[]
    for repo,typ in [('google/gemma-2-2b','model'),('meta-llama/Llama-3.2-1B','model'),('EleutherAI/sae-Llama-3.2-1B-131k','sae'),('google/gemma-scope-2b-pt-mlp','sae')]:
        info=api.model_info(repo); spec={'id':repo,'revision':info.sha,'type':typ}
        if typ=='model':
            try: spec.update(config_access=True,config_sha256=sha(hf_hub_download(repo,'config.json',revision=info.sha,token=token)))
            except Exception as e: spec.update(config_access=False,error_type=type(e).__name__)
        specs.append(spec)
    doc={'created_utc':datetime.now(timezone.utc).isoformat(),'upstream_commit':REPO_REV,'dataset_id':'openlanguagedata/flores_plus','dataset_revision':DATA_REV,'panel_source':'data/run_romanize_flores_plus.sh','panel_source_sha256':sha(script),'languages':rows,'models':specs,'privacy':'Raw FLORES+ text is excluded from Git; no public redistribution.'}
    (META/'setup.json').write_text(json.dumps(doc,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'languages':rows,'models':specs},indent=2))
if __name__=='__main__': main()
