"""Fetch source data and pinned transliteration/background references in parallel."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import subprocess,requests,hashlib,json,importlib.util
ROOT=Path(__file__).resolve().parents[1]
def clone(name,url,revision):
 target=ROOT/'references'/name;target.parent.mkdir(exist_ok=True)
 if not target.exists():subprocess.run(['git','clone',url,str(target)],check=True)
 subprocess.run(['git','-C',str(target),'checkout','--detach',revision],check=True)
 return {'name':name,'url':url,'revision':revision}
def lexical():
 url='https://raw.githubusercontent.com/google-research/google-research/e9b8f35f24c06d14f19b7d1a613e9a13984de006/distinguishing_romanized_hindi_urdu/full_list.tsv'
 r=requests.get(url,timeout=60);r.raise_for_status()
 assert hashlib.sha256(r.content).hexdigest()=='c4feaacd6eb1e6ca8a8c7cb28527d8b4575dd3d8cb557d448f5e472773163d91'
 out=ROOT/'data/raw/register_pairs.tsv';out.parent.mkdir(parents=True,exist_ok=True);out.write_bytes(r.content)
 return {'name':'register_pairs.tsv','url':url,'sha256':hashlib.sha256(r.content).hexdigest()}
if __name__=='__main__':
 with ThreadPoolExecutor(3) as pool:
  fs=[pool.submit(clone,'hutrans','https://github.com/ltrc/python-hutrans','eeeee1c6984b5bdb38f3af17d19eeb921b5784ca'),
      pool.submit(clone,'verma','https://github.com/loadthecode0/multilingual-interpretability','f0a38142cc8281c5b72080d6ea3f374c9328cc3c'),pool.submit(lexical)]
  results=[f.result() for f in fs]
 (ROOT/'data/raw/source_manifest.json').write_text(json.dumps(results,indent=2))
 with ThreadPoolExecutor(2) as pool:
  fs=[pool.submit(subprocess.run,[__import__('sys').executable,str(ROOT/'scripts'/f)],check=True) for f in ['download_dakshina.py','fetch_mlama.py']]
  for f in fs:f.result()
