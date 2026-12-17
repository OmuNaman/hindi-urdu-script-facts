"""Prepare fixed human/ICU paired inputs without any model calls."""
from pathlib import Path
import argparse,hashlib,importlib.util,json

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--source',required=True);parser.add_argument('--natural',required=True);parser.add_argument('--manifest',required=True);parser.add_argument('--out',required=True)
    a=parser.parse_args();out=Path(a.out);out.mkdir(parents=True,exist_ok=False)
    spec=importlib.util.spec_from_file_location('released_romanizer',Path(a.source)/'data/romanize_flores_plus.py')
    romanizer=importlib.util.module_from_spec(spec);spec.loader.exec_module(romanizer)
    path=Path(a.natural);manifest=json.loads(Path(a.manifest).read_text())
    assert hashlib.sha256(path.read_bytes()).hexdigest()==manifest['file_sha256']
    import uroman
    ur=uroman.Uroman()
    rows=[json.loads(s) for s in path.read_text().splitlines()];audit=[]
    for lang,code,native_variant in [('hi','hin_Deva','deva'),('ur','urd_Arab','urdu')]:
        by_id={}
        for row in rows:
            if row['source_language']==lang:by_id.setdefault(row['item_id'],{})[row['variant']]=row
        order=manifest['languages'][lang]['item_ids'];assert len(order)==1000
        for variant in ['human','ascii','diacritics','uroman']:
            records=[]
            trans=romanizer.build_transliterator_for_suffix(code.split('_')[1],variant=='ascii') if variant not in ['human','uroman'] else None
            for ident in order:
                r=by_id[ident];text=r[native_variant]['text']
                roman=r['roman']['text'] if variant=='human' else (ur.romanize_string(text) if variant=='uroman' else romanizer.romanize_text(text,trans))
                records.append({'id':ident,'lang':code,'split':r[native_variant]['split'],'text_original':text,'text_romanized':roman})
            dest=out/variant/(code+'.dev.romanized.jsonl');dest.parent.mkdir(exist_ok=True)
            romanizer.write_jsonl(dest,records)
            audit.append({'language':lang,'variant':variant,'n':len(records),'sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),
                          'roman_source':'Dakshina upstream human-attested' if variant=='human' else ('uroman 1.3.1.1' if variant=='uroman' else 'upstream ICU romanizer function'),
                          'identical_to_human':sum(r['text_romanized']==by_id[r['id']]['roman']['text'] for r in records)})
    (out/'manifest.json').write_text(json.dumps(audit,indent=2))
    print(json.dumps(audit,indent=2))
if __name__=='__main__':main()
