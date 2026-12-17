"""Deterministic preparation only. Refuses to overwrite an existing input freeze."""
import csv
import importlib.metadata
import json
from pathlib import Path
import sys
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT/'ending_check/_vendor'))
from ending_check.design import (COHORT, RELATIONS, URDU_ENDINGS, corrected_row,
                                digest, read_jsonl, uroman_row, validate_cohort)


def main():
    import uroman
    assert importlib.metadata.version('uroman') == '1.3.1.1'
    source = ROOT/COHORT
    prior = json.loads((ROOT/'configs/causal_v4_cohort_manifest.json').read_text())
    assert digest(source) == prior['cohort_sha256']
    original = read_jsonl(source); by = validate_cohort(original, ['deva','roman','urdu'])
    corrected = [corrected_row(r) for r in original]
    validate_cohort(corrected, ['deva','roman','urdu'])
    romanizer = uroman.Uroman()
    urows = [uroman_row(r, romanizer) for r in by['deva']]
    validate_cohort(urows, ['uroman'])
    out = ROOT/'ending_check/inputs'; out.mkdir(exist_ok=False)
    for name, rows in [('corrected.jsonl', corrected), ('uroman.jsonl', urows)]:
        (out/name).write_text(''.join(json.dumps(r, ensure_ascii=False)+'\n' for r in rows), encoding='utf8')
    edits = []
    for old, new in zip(original, corrected):
        if old['variant'] == 'deva': continue
        for prefix in ('','corrupt_'):
            edits.append({'item_id':old['item_id'], 'relation':old['relation'],
                          'variant':old['variant'],'recipient':'clean' if not prefix else 'corrupt',
                          'before':old[prefix+'question'],'after':new[prefix+'question'],
                          'subject_unchanged':old[prefix+'subject_text']==new[prefix+'subject_text']})
    with (out/'edits.csv').open('w', newline='', encoding='utf8') as f:
        w=csv.DictWriter(f, fieldnames=list(edits[0]));w.writeheader();w.writerows(edits)
    sources = [COHORT, 'configs/causal_v4_cohort_manifest.json','configs/causal_v4.json',
               'configs/models.json','results/downloads.json', 'data/raw/mlama/hi/templates.jsonl',
               'src/subject_patch_v4.py','src/subject_context_v6.py','src/causal_design_v4.py',
               'src/inference.py','scripts/prepare_data.py']
    sources += ['reports/revision-v6/tables/causal_primary_with_ceiling.csv',
                'reports/revision-v6/tables/net_accuracy_effect.csv']
    models=json.loads((ROOT/'configs/models.json').read_text())
    for spec in models:
        folder='results/causal-v4/'+spec['id'].replace('/','--')+'/'
        sources += [folder+x for x in ['run.json','baselines.jsonl','patches.jsonl.gz']]
    manifest={'prepared_utc':datetime.now(timezone.utc).isoformat(),'post_hoc':True,
              'n_facts':250,'n_corrected_rows':750,'n_uroman_rows':250,
              'uroman_version':'1.3.1.1','roman_edit':'terminal U+0964 to U+002E only',
              'urdu_terminal_map':URDU_ENDINGS,'relation_counts':{r:sum(x['relation']==r for x in by['deva']) for r in RELATIONS},
              'models':[{'id':s['id'],'revision':s['revision']} for s in models],
              'source_sha256':{p:digest(ROOT/p) for p in sources},
              'prepared_sha256':{str(p.relative_to(ROOT)):digest(p) for p in out.iterdir() if p.is_file()}}
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
    print(json.dumps({k:manifest[k] for k in ['n_facts','n_corrected_rows','n_uroman_rows','relation_counts']}))


if __name__ == '__main__':main()
