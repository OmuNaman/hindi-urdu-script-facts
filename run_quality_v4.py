"""Use the unchanged v3 automatic quality tools on the fresh frozen cohort."""
from pathlib import Path
import json,io,zipfile
from modal_qc_v3 import app,quality

@app.local_entrypoint()
def fresh():
 by={}
 for line in Path('data/revision-v4/subject_facts.jsonl').read_text(encoding='utf-8').splitlines():
  r=json.loads(line);by.setdefault(r['item_id'],{})[r['variant']]=r
 rows=[{'item_id':i,'source_language':'hi','dataset':'mlama','native_text':g['deva']['question'],
        'third_script':g['urdu']['question']} for i,g in sorted(by.items())]
 vocab={l:sorted({line.split('\t')[0] for p in Path(f'data/raw/dakshina/dakshina_dataset_v1.0/{l}/lexicons').glob('*.tsv')
                 for line in p.read_text(encoding='utf-8').splitlines()}) for l in ['hi','ur']}
 summary,artifact=quality.remote(rows,[],vocab);out=Path('results/quality-v4');out.mkdir(exist_ok=True)
 with zipfile.ZipFile(io.BytesIO(artifact)) as z:z.extractall(out)
 print(json.dumps(summary))
