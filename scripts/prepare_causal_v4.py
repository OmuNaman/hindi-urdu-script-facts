"""Select and render the final preregistered cohort. Run only after commit."""
from pathlib import Path
from collections import defaultdict
import hashlib, json, subprocess, sys
import regex
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.causal_design_v4 import select_facts

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return [json.loads(x) for x in path.read_text(encoding='utf-8').splitlines()]


def main():
    # Import rendering dependencies only in the preparation environment.
    from prepare_data import norm, romanize, qa_text, trans
    from prepare_revision_v3 import load_lexicons
    config = json.loads((ROOT/'configs/causal_v4.json').read_text())
    relevant = ['prereg_causal_v2.md', 'configs/causal_v4.json',
                'scripts/prepare_causal_v4.py', 'src/causal_design_v4.py']
    for name in relevant:
        subprocess.run(['git', 'diff', '--exit-code', 'HEAD', '--', name],
                       cwd=ROOT, check=True, capture_output=True)
        subprocess.run(['git', 'ls-files', '--error-unmatch', name], cwd=ROOT,
                       check=True, capture_output=True)
    prereg_commit = subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    out = ROOT/'data/revision-v4'
    if (out/'subject_facts.jsonl').exists():
        raise RuntimeError('Frozen cohort already exists; refusing to overwrite')
    old = read(ROOT/'data/revision-v2/subject_facts.jsonl')
    older = read(ROOT/'data/processed/facts.jsonl')
    excluded_subjects = {r['entity'] for r in old}
    excluded_triples = {(r['relation'], r['entity'], r['object']) for r in old+older}
    joined, source_files, multi_audit = {}, [], {}
    for rel in config['relations']:
        by, multi = {}, set()
        for lang in ['hi','en']:
            path = ROOT/f'data/raw/mlama/{lang}/{rel}.jsonl'; source_files.append(path)
            by[lang] = {(r['sub_uri'],r['obj_uri']):r for r in read(path)}
            obj = defaultdict(set)
            for sub, ob in by[lang]: obj[sub].add(ob)
            multi |= {s for s, objects in obj.items() if len(objects)>1}
        keys = sorted(set(by['hi']) & set(by['en']))
        joined[rel] = {k:{l:by[l][k] for l in by} for k in keys if k[0] not in multi}
        multi_audit[rel] = len(multi)
    chosen, audit = select_facts(joined, config['relations'], excluded_subjects,
        excluded_triples, config['selection_seed'], config['n_facts'], config['per_relation'])
    if len(chosen) != config['n_facts']:
        raise RuntimeError(f'Only {len(chosen)} fresh eligible facts. No inference allowed; document deviation.')
    templates_path = ROOT/'data/raw/mlama/hi/templates.jsonl'; source_files.append(templates_path)
    templates = {r['relation']:r['template'] for r in read(templates_path)}
    lex = load_lexicons()['hi']
    best = {w:sorted(c,key=lambda r:(-c[r],r))[0] for w,c in lex.items()}
    def composition(s):
        return regex.sub(r'[\p{L}\p{M}]+', lambda m: best.get(norm(m.group())) or romanize(m.group(),'hi'), s)
    def render(s, variant):
        return s if variant=='deva' else composition(s) if variant=='roman' else norm(trans['hi'].convert(s))
    def coverage(s):
        words = regex.findall(r'[\p{L}\p{M}]+',s)
        known = sum(norm(w) in best for w in words)
        return {'known':known,'total':len(words),'fully_attested':bool(words) and known==len(words)}
    rows=[]
    for item in chosen:
        rel,key,choices,foil = (item[k] for k in ['relation','key','choices','foil'])
        pool=joined[rel]; options=[pool[k]['en']['obj_label'] for k in choices]
        before,after=templates[rel].split('[X]')
        before=norm(before.replace('[Y]','____')); after=norm(after.replace('[Y]','____'))
        native_subject=norm(pool[key]['hi']['sub_label']); swapped=norm(pool[foil]['hi']['sub_label'])
        for variant in ['deva','roman','urdu']:
            def prompt(subject):
                pre=render(before,variant); post=render(after,variant); sub=render(subject,variant)
                pre=(pre+' ') if pre else ''; post=(' '+post) if post else ''
                q=pre+sub+post; text,span=qa_text(q,options); start=span[0]+len(pre)
                return {'text':text,'question':q,'content_span':span,'subject_span':[start,start+len(sub)],'subject_text':sub}
            clean=prompt(native_subject); corrupt=prompt(swapped)
            native_question=' '.join(s for s in [before,native_subject,after] if s)
            rows.append({'item_id':f'confirm:{rel}:{key[0]}:{key[1]}','dataset':'subject_patch_v4',
                'group':f'confirm:hi:{variant}','source_language':'hi','variant':variant,'split':'evaluation',
                'relation':rel,'entity':key[0],'object':key[1],'corrupt_entity':foil[0],
                'corrupt_object':foil[1], 'options':options,'answer_index':choices.index(key),
                'corrupt_answer_index':choices.index(foil), **clean,
                **{'corrupt_'+k:v for k,v in corrupt.items()},
                'native_question':native_question, 'question_attestation':coverage(native_question),
                'subject_attestation':coverage(native_subject),
                'provenance':'native_template' if variant=='deva' else 'machine_rendered_no_human_review'})
    out.mkdir(exist_ok=True)
    (out/'subject_facts.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf-8')
    preserved = [ROOT/'../../outputs/same-words-three-scripts-revision-v3.zip',
                 ROOT/'../../outputs/revision-v3/research_report.pdf',
                 ROOT/'../../outputs/revision-v3/paper_draft.pdf',
                 ROOT/'../../outputs/revision-v2/tables/subject_positive_controls.csv']
    manifest = {'prereg_commit':prereg_commit,'config':config,'n_facts':len(chosen),
        'relations':audit,'multivalued_subjects_excluded':multi_audit,
        'target_subject_overlap_exploratory':len({k['key'][0] for k in chosen}&excluded_subjects),
        'target_subject_overlap_older461':len({k['key'][0] for k in chosen}&{r['entity'] for r in older}),
        'fact_triple_overlap_previous':sum((r['relation'],*r['key']) in excluded_triples for r in chosen),
        'selected':[{'relation':r['relation'],'subject':r['key'][0],'object':r['key'][1]} for r in chosen],
        'source_sha256':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in source_files},
        'cohort_sha256':hashlib.sha256((out/'subject_facts.jsonl').read_bytes()).hexdigest(),
        'preserved_sha256':{str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in preserved},
        'fully_attested_questions':sum(r['question_attestation']['fully_attested'] for r in rows if r['variant']=='roman')}
    (ROOT/'configs/causal_v4_cohort_manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    (out/'cohort_manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in manifest.items() if k not in ['selected','source_sha256','preserved_sha256']},indent=2))


if __name__=='__main__':main()
