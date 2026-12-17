from pathlib import Path
import requests,zipfile,hashlib,json
p=Path(__file__).resolve().parents[1]/'data/raw/mlama.zip';p.parent.mkdir(exist_ok=True,parents=True)
if not p.exists():
 r=requests.get('https://cistern.cis.lmu.de/mlama/mlama1.1.zip',timeout=120);r.raise_for_status();p.write_bytes(r.content)
out=Path(__file__).resolve().parents[1]/'data/raw/mlama'
with zipfile.ZipFile(p) as z:
 for name in z.namelist():
  parts=Path(name).parts
  if len(parts)>=3 and parts[1] in ('hi','ur','en') and name.endswith('.jsonl'):
   target=out.joinpath(*parts[1:]);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(z.read(name))
print('sha256',hashlib.sha256(p.read_bytes()).hexdigest())
for lang in ('hi','ur','en'):
 print(lang,'templates',[json.loads(x) for x in (out/lang/'templates.jsonl').read_text(encoding='utf-8').splitlines() if 'P36' in x])
 print(lang,'sample',(out/lang/'P36.jsonl').read_text(encoding='utf-8').splitlines()[:2])
