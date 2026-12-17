"""Read uncompressed TAR headers with HTTP ranges; download requested members concurrently."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import requests,json,hashlib,time
URL='https://storage.googleapis.com/gresearch/dakshina/dakshina_dataset_v1.0.tar'
OUT=Path(__file__).resolve().parents[1]/'data/raw/dakshina';OUT.mkdir(parents=True,exist_ok=True)
def get_range(start,end):
 for attempt in range(4):
  try:
   r=requests.get(URL,headers={'Range':f'bytes={start}-{end}'},timeout=90)
   r.raise_for_status()
   assert r.status_code==206 and len(r.content)==end-start+1,(r.status_code,len(r.content))
   return r.content
  except Exception:
   if attempt==3:raise
   time.sleep(2**attempt)
def download(m):
 content=get_range(m['offset'],m['offset']+m['size']-1)
 p=OUT/m['name'];p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(content)
 m['sha256']=hashlib.sha256(content).hexdigest();print('downloaded',m['name'],m['size'],flush=True);return m
def main():
 manifest=OUT/'tar_index.json'
 if manifest.exists():index=json.loads(manifest.read_text())
 else:
  index=[];pos=0
  while True:
   h=get_range(pos,pos+511)
   if not any(h):break
   name=h[:100].split(b'\0')[0].decode();prefix=h[345:500].split(b'\0')[0].decode()
   if prefix:name=prefix+'/'+name
   size=int(h[124:136].strip(b'\0 '),8)
   index.append({'name':name,'offset':pos+512,'size':size})
   if '/hi/' in name or '/ur/' in name:print('indexed',name,size,flush=True)
   pos+=512+((size+511)//512)*512
  manifest.write_text(json.dumps(index,indent=2))
 wanted=[m for m in index if any(f'/{l}/' in m['name'] for l in ('hi','ur')) and ('/romanized/' in m['name'] or '/lexicons/' in m['name'] or m['name'].endswith('valid.text.sorted.tsv.gz')) and m['size']>0]
 wanted += [m for m in index if m['name'].lower().endswith(('license','license.txt','readme.md')) and m['size']>0]
 with ThreadPoolExecutor(8) as ex:done=list(ex.map(download,wanted))
 (OUT/'download_manifest.json').write_text(json.dumps(done,indent=2))
if __name__=='__main__':main()
