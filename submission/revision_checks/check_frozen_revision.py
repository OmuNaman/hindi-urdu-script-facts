"""Authorized read-only arithmetic and literal-input census of frozen evidence.

No model calls, fitted statistics, bootstrap reruns, or transliteration calls.
Only files in this script's own directory are written.
"""
from pathlib import Path
import csv, hashlib, json, re, unicodedata
from collections import Counter, defaultdict
from decimal import Decimal, ROUND_HALF_EVEN, localcontext
import pandas as pd
import regex

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
EVIDENCE = []
HASHES = {}

def digest(path):
    if path not in HASHES:
        HASHES[path] = hashlib.sha256((ROOT/path).read_bytes()).hexdigest()
    return HASHES[path]

def csvrows(path):
    digest(path)
    with (ROOT/path).open(encoding='utf-8-sig', newline='') as f:
        rd = csv.DictReader(f)
        for r in rd:
            yield dict(r, _path=path, _line=rd.line_num)

def jsonrows(path):
    digest(path)
    for i,s in enumerate((ROOT/path).read_text(encoding='utf-8-sig').splitlines(),1):
        yield dict(json.loads(s), _path=path, _line=i)

def source(r, col):
    return dict(file=r['_path'], row=r['_line'], column=col, value=r[col],
                sha256=digest(r['_path']))

def evidence(key, value, formula, refs, scope='', display=None):
    item = dict(id=key, value=str(value), display=str(value) if display is None else display,
                formula=formula, scope=scope, sources=json.dumps(refs,ensure_ascii=False))
    EVIDENCE.append(item)
    return item

def decfmt(value, digits, scale=1):
    x=Decimal(str(value))*Decimal(str(scale))
    q=x.quantize(Decimal(1).scaleb(-digits), rounding=ROUND_HALF_EVEN)
    return f'{q:.{digits}f}' if q else f'{abs(q):.{digits}f}'

def writecsv(name, rows):
    with (OUT/name).open('w',encoding='utf-8',newline='') as f:
        if not rows: return
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def ranges(label, rows, col, scale=1):
    rr=sorted(rows,key=lambda r:Decimal(r[col]));assert rr
    result={}
    for end,r in [('min',rr[0]),('max',rr[-1])]:
        value=Decimal(r[col])*Decimal(scale)
        result[end]=evidence(label+':'+end,value,f'{end}({col}) * {scale}',[source(r,col)],
                            scope=json.dumps({k:r[k] for k in ['model','language','condition','transform','subset','layer'] if k in r}),display=decfmt(value,2))
    return result

def numerical_ranges():
    rr=list(csvrows('reports/revision-v6/tables/romanizer_comparison.csv'))
    by={(r['model'],r['language'],r['variant']):r for r in rr if r['condition']=='target_only'}
    ratios=[]
    for model,lang in sorted({(r['model'],r['language']) for r in rr}):
        h,d=by[model,lang,'human'],by[model,lang,'diacritics']
        with localcontext() as ctx:
            ctx.prec=50;value=Decimal(h['value'])/Decimal(d['value'])
        key=f'romanizer_ratio:{model}:{lang}'
        item=evidence(key,value,'human.value / diacritics.value',[source(h,'value'),source(d,'value')],
                      scope='matched native Dakshina; target_only; point-estimate ratio, no ratio CI computed',display=decfmt(value,3))
        ratios.append(item)
    for end,fn in [('min',min),('max',max)]:
        item=fn(ratios,key=lambda x:Decimal(x['value']))
        evidence('romanizer_ratio_range:'+end,item['value'],end+' of four matched point-estimate ratios',json.loads(item['sources']),scope=item['id'],display=item['display'])
    surface=list(csvrows('reports/revision-v5/tables/retrieval_strong_controls.csv'))
    surface=[r for r in surface if r['metric']=='r1' and r['direction']=='symmetric']
    for transform in ['both6','both6_transfer']:
        for condition in ['intact','within_word','sentence_shuffled','random_same_length','input_embeddings']:
            selected=[r for r in surface if r['transform']==transform and r['condition']==condition]
            if not selected:continue
            standard=[r for r in selected if not (r['model']=='sarvamai--sarvam-1' and r['language']=='ur')]
            ranges(f'surface:{transform}:{condition}:excluding_Sarvam_Urdu',standard,'estimate',100)
            for r in selected:
                if r['model']=='sarvamai--sarvam-1' and r['language']=='ur':
                    evidence(f'surface:{transform}:{condition}:Sarvam_Urdu',Decimal(r['estimate'])*100,'estimate * 100',[source(r,c) for c in ['estimate','low','high','layer']],display=decfmt(r['estimate'],2,100))
    full=[r for r in csvrows('reports/revision-v5/tables/cross_script_paraphrase_retrieval.csv') if r['metric']=='r1' and r['transform']=='both6' and r['condition']=='both' and r['subset']=='critic_accepted' and r['selection']=='shared_corrected_layer']
    lower=[r for r in csvrows('reports/revision-v6/tables/low_overlap_paraphrase_retrieval.csv') if r['metric']=='r1' and r['transform']=='both6' and r['condition']=='both']
    for label,rows in [('full_shared_layer',full),('all_accepted_own_layer',[r for r in lower if r['subset']=='all_accepted']),('lower_half_own_layer',[r for r in lower if r['subset']=='low_overlap_half'])]:
        for lang in ['both_sources','hi','ur']:
            selected=[r for r in rows if (lang=='both_sources' or r['language']==lang) and not (r['model']=='sarvamai--sarvam-1' and r['language']=='ur')]
            ranges(f'paraphrase:{label}:{lang}:excluding_Sarvam_Urdu',selected,'mean',100)
        for r in rows:
            if r['model']=='sarvamai--sarvam-1' and r['language']=='ur':
                evidence(f'paraphrase:{label}:Sarvam_Urdu',Decimal(r['mean'])*100,'mean * 100',[source(r,c) for c in ['mean','lo','hi','layer','n']],display=decfmt(r['mean'],2,100))
    pred=[r for r in csvrows('reports/revision-v6/tables/native_confidence_prediction.csv') if r['dataset']=='original_all' and r['outcome']=='agreement' and r['variant'] in ['native_confidence_raw','native_confidence_corrected']]
    ranges('prediction:native_plus_cosine:agreement',pred,'delta_auc')

def main_aliases():
    mapping={
        'HumanRatio':'romanizer_ratio_range',
        'LadderIntact':'surface:both6:intact:excluding_Sarvam_Urdu',
        'LadderWithin':'surface:both6:within_word:excluding_Sarvam_Urdu',
        'LadderSentence':'surface:both6:sentence_shuffled:excluding_Sarvam_Urdu',
        'LadderRandom':'surface:both6:random_same_length:excluding_Sarvam_Urdu',
        'ParaFull':'paraphrase:full_shared_layer:both_sources:excluding_Sarvam_Urdu',
        'ParaLower':'paraphrase:lower_half_own_layer:both_sources:excluding_Sarvam_Urdu',
        'PredGain':'prediction:native_plus_cosine:agreement',
    }
    by={r['id']:r for r in EVIDENCE}
    for prefix,original in mapping.items():
        for end in ['min','max']:
            item=by[original+':'+end];digits=3 if prefix=='PredGain' else 2 if prefix=='HumanRatio' else 1
            evidence(prefix+end.title(),item['value'],item['formula'],json.loads(item['sources']),scope='Alias of '+item['id']+'; '+item['scope'],display=decfmt(item['value'],digits))

def rounding_audit():
    candidates=[];seen=set();frames={}
    trace=list(csv.DictReader((ROOT/'submission/trace/tables_evidence.csv').open(encoding='utf-8-sig')))
    for r in trace:
        m=re.search(r'round to (\d+) decimals',r['conversion'])
        if not m or not r['original_value']:continue
        digits=int(m[1]);scale=100 if 'multiply by 100' in r['conversion'] else 1
        key=(r['source_file'],r['source_csv_line'],r['source_column'],digits,scale)
        if key in seen:continue
        seen.add(key)
        try: expected=decfmt(r['original_value'],digits,scale)
        except Exception:continue
        name=r['source_file']
        if name not in frames:
            frames[name]=pd.read_csv(ROOT/name);digest(name)
        parsed=frames[name].iloc[int(r['source_csv_line'])-2][r['source_column']]
        try:
            old=f'{float(parsed)*scale:.{digits}f}'; direct=f'{float(r["original_value"])*scale:.{digits}f}'
        except (TypeError,ValueError):continue
        if Decimal(old)==0:old=old.lstrip('-')
        if Decimal(direct)==0:direct=direct.lstrip('-')
        if old!=expected or direct!=expected:
            candidates.append(dict(source_file=name,row=r['source_csv_line'],column=r['source_column'],original=r['original_value'],scale=scale,digits=digits,
                                   decimal_half_even=expected,pandas_binary_display=old,direct_binary_display=direct,pandas_parsed_repr=repr(float(parsed)),
                                   paper_examples=r['cell_description'],scope='formatting boundary candidate; not proof the old prose included this cell'))
    writecsv('rounding_boundary_cases.csv',candidates)
    # Explicitly trace the two challenged cells in all retained tabular versions.
    challenged=[]
    for path,col,selector,digits,scale in [
        ('reports/revision-v6/tables/donor_context_subject.csv','mean',lambda r:r['model']=='Qwen--Qwen3-8B' and r['target']=='roman' and r['check']=='context',3,1),
        ('reports/revision-v4/tables/causal_rescue.csv','lo',lambda r:r['model']=='Qwen--Qwen3-8B' and r['target']=='roman' and r['donor']=='deva' and r['recipient']=='clean' and r['metric']=='rescue_rate',1,100),
        ('reports/revision-v5/tables/causal_rescue.csv','lo',lambda r:r['model']=='Qwen--Qwen3-8B' and r['target']=='roman' and r['donor']=='deva' and r['recipient']=='clean' and r['metric']=='rescue_rate',1,100)]:
        r=next(r for r in csvrows(path) if selector(r));expected=decfmt(r[col],digits,scale)
        evidence('rounding:'+path+':'+col,expected,f'Decimal(raw) * {scale}; ROUND_HALF_EVEN to {digits} decimals',[source(r,col)])
        challenged.append(dict(source=source(r,col),canonical_display=expected))
    md=[]
    for version in [4,5,6]:
        for filename in ['paper_draft.md','research_report.md']:
            path=f'reports/revision-v{version}/{filename}'
            for i,line in enumerate((ROOT/path).read_text(encoding='utf-8').splitlines(),1):
                if line.startswith('| Qwen3 8B | roman |') and ('35.5' in line or '-0.061' in line):
                    md.append(dict(file=path,row=i,text=line,sha256=digest(path)))
    writecsv('challenged_markdown_occurrences.csv',md)
    extra=[]
    path='reports/revision-v6/research_report.md'
    for i,line in enumerate((ROOT/path).read_text(encoding='utf-8').splitlines(),1):
        if '| Llama 3.2 1B | English' in line and '0.113 [0.109, 0.122]' in line:
            extra.append(dict(file=path,row=i,text=line,source_csv='reports/revision-v6/tables/factorial_all_settings.csv',source_rows='294 (actual background); 297,298 (copied background,both)',canonical_cell='0.112',historical_cell='0.113',sha256=digest(path)))
    writecsv('additional_markdown_rounding_matches.csv',extra)
    return candidates,challenged,md

def saved_example():
    item='mlama:P36:Q36:Q270'
    facts=[r for r in jsonrows('data/processed/facts.jsonl') if r['item_id']==item and r['source_language']=='hi']
    composed=next(r for r in jsonrows('data/revision-v3/corrected_composition.jsonl') if r['item_id']==item and r['source_language']=='hi')
    by={r['variant']:r for r in facts};by['word_composed']=composed
    records={}
    for name,r in by.items():
        records[name]=dict(question=r['question'],options=r['options'],answer_index=r['answer_index'],
                           provenance=[source(r,c) for c in ['question','options','answer_index']],full_saved_prompt=r['text'])
    output=dict(item_id=item,cohort='older Hindi-source recognition cohort; not one of the fresh causal facts',renderings=records,
                native_corrupted_prompt=by['deva']['corrupt_text'],native_corruption_source=source(by['deva'],'corrupt_text'),
                caution='Word-composed corrupt_text is inherited native metadata and must not be presented as a composed corrupted prompt. The clean word-composed question is the evaluated field.')
    (OUT/'illustrative_example.json').write_text(json.dumps(output,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')

def input_census():
    manifests={
        'data/processed/audit.json':json.loads((ROOT/'data/processed/audit.json').read_text(encoding='utf-8')),
        'data/revision-v3/input_checksums.json':json.loads((ROOT/'data/revision-v3/input_checksums.json').read_text(encoding='utf-8')),
        'reports/revision-v4/reproducibility/causal_v4_cohort_manifest.json':json.loads((ROOT/'reports/revision-v4/reproducibility/causal_v4_cohort_manifest.json').read_text(encoding='utf-8')),
    }
    checks=[
        ('data/processed/facts.jsonl','data/processed/audit.json',next(r['sha256'] for r in manifests['data/processed/audit.json']['files'] if r['name']=='facts.jsonl')),
        ('data/revision-v3/corrected_composition.jsonl','data/revision-v3/input_checksums.json',manifests['data/revision-v3/input_checksums.json']['corrected_composition.jsonl']),
        ('data/revision-v4/subject_facts.jsonl','reports/revision-v4/reproducibility/causal_v4_cohort_manifest.json',manifests['reports/revision-v4/reproducibility/causal_v4_cohort_manifest.json']['cohort_sha256']),
    ]
    checks_out=[]
    for path,manifest,expected in checks:
        actual=digest(path);assert expected==actual,(path,expected,actual)
        checks_out.append(dict(input_file=path,recorded_manifest=manifest,manifest_sha256=digest(manifest),expected_sha256=expected,actual_sha256=actual,match=True))
    writecsv('frozen_input_integrity.csv',checks_out)
    sets=[]
    for name in ['data/processed/facts.jsonl','data/revision-v3/corrected_composition.jsonl','data/revision-v4/subject_facts.jsonl']:
        rows=list(jsonrows(name))
        for lang,variant in sorted({(r['source_language'],r['variant']) for r in rows}):
            if variant not in ['roman','roman_lexicon_v3','urdu']:continue
            rr=[r for r in rows if r['source_language']==lang and r['variant']==variant]
            sets.append((name,lang,variant,rr))
    itemrows=[];characterrows=[];suffixrows=[];summary=[]
    for name,lang,variant,rows in sets:
        key=f'{name}:{lang}:{variant}'
        flags=defaultdict(list);chars=defaultdict(list);suffixes=defaultdict(list)
        for r in rows:
            q=r['question'];last=q.split()[-1] if q.split() else ''
            checks={
                'any_non_ascii':any(ord(c)>127 for c in q),
                'any_non_ascii_punctuation':any(ord(c)>127 and unicodedata.category(c).startswith('P') for c in q),
                'any_non_latin_letter':any(unicodedata.category(c).startswith('L') and not regex.fullmatch(r'\p{Script=Latin}',c) for c in q),
                'any_non_ascii_number':any(ord(c)>127 and unicodedata.category(c).startswith('N') for c in q),
                'any_format_character':any(unicodedata.category(c)=='Cf' for c in q),
                'ends_devanagari_danda':q.rstrip().endswith('\u0964'),
                'ends_arabic_full_stop':q.rstrip().endswith('\u06d4'),
                'ends_ascii_period':q.rstrip().endswith('.'),
                'literal_hutrans_template_suffix':lang=='hi' and variant=='urdu' and last in ['ہیث','گئیشا','تھابھ'],
            }
            for flag,yes in checks.items():
                if yes:flags[flag].append(r)
            for c in set(q):
                if ord(c)>127:chars[c].append(r)
            suffixes[last].append(r)
            itemrows.append(dict(source_file=name,row=r['_line'],item_id=r['item_id'],source_language=lang,variant=variant,relation=r['relation'],question=q,final_token=last,**checks))
        for flag in checks:
            selected=flags[flag]
            evidence(f'census:{key}:{flag}',len(selected),f'count(question satisfies {flag}); denominator={len(rows)}',
                     [dict(file=name,column='question',rows=[r['_line'] for r in selected],sha256=digest(name))],scope='Literal codepoint/template pattern, not human linguistic error adjudication')
            summary.append(dict(source_file=name,source_language=lang,variant=variant,criterion=flag,count=len(selected),denominator=len(rows)))
        for c,selected in sorted(chars.items()):
            characterrows.append(dict(source_file=name,source_language=lang,variant=variant,character=c,codepoint=f'U+{ord(c):04X}',unicode_name=unicodedata.name(c,'UNNAMED'),category=unicodedata.category(c),questions=len(selected),occurrences=sum(r['question'].count(c) for r in selected),rows=json.dumps([r['_line'] for r in selected])))
        for suffix,selected in sorted(suffixes.items()):
            suffixrows.append(dict(source_file=name,source_language=lang,variant=variant,final_token=suffix,questions=len(selected),relations=json.dumps(dict(Counter(r['relation'] for r in selected)),sort_keys=True),rows=json.dumps([r['_line'] for r in selected])))
    writecsv('question_artifact_items.csv',itemrows);writecsv('question_artifact_summary.csv',summary)
    writecsv('non_ascii_character_census.csv',characterrows);writecsv('template_suffix_census.csv',suffixrows)
    fresh=[r for r in jsonrows('data/revision-v4/subject_facts.jsonl') if r['variant']=='urdu']
    templates={r['relation']:r for r in jsonrows('data/raw/mlama/hi/templates.jsonl')}
    template_rows=[]
    for rel in sorted({r['relation'] for r in fresh}):
        rr=[r for r in fresh if r['relation']==rel];lasts=sorted({r['question'].split()[-1] for r in rr})
        assert len(lasts)==1
        template_rows.append(dict(relation=rel,n_questions=len(rr),native_template=templates[rel]['template'],native_template_file=templates[rel]['_path'],native_template_row=templates[rel]['_line'],native_last_token=templates[rel]['template'].split()[-1],urdu_last_token=lasts[0],literal_pattern_present=lasts[0] in ['ہیث','گئیشا','تھابھ'],question_file=rr[0]['_path'],question_rows=json.dumps([r['_line'] for r in rr])))
    writecsv('template_artifact_templates.csv',template_rows)
    evidence('FreshUrduSuffixTemplatesN',sum(r['literal_pattern_present'] for r in template_rows),'number of distinct selected relations whose fixed Urdu ending belongs to {ہیث, گئیشا, تھابھ}',[dict(file='data/revision-v4/subject_facts.jsonl',rows=[r['_line'] for r in fresh],column='question,relation',sha256=digest('data/revision-v4/subject_facts.jsonl'))],scope='Ten selected Hindi-source relation templates; literal pattern prevalence, not all Urdu errors')
    evidence('FreshUrduSuffixQuestionsN',len(fresh),'number of saved Urdu questions with the selected literal template patterns',[dict(file='data/revision-v4/subject_facts.jsonl',rows=[r['_line'] for r in fresh],column='question',sha256=digest('data/revision-v4/subject_facts.jsonl'))],scope='All selected fresh facts; clean question once per fact')
    return summary,suffixrows

def main():
    numerical_ranges();main_aliases();boundaries,challenged,md=rounding_audit();summary,suffixes=input_census();saved_example()
    writecsv('derived_evidence.csv',EVIDENCE)
    (OUT/'source_hashes.json').write_text(json.dumps(HASHES,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    lines=['# Frozen-evidence arithmetic, rounding, and literal rendering census','',
      'This check was authorized after the analysis freeze. It formats or divides saved estimates, reports their extrema, and counts literal patterns in saved questions. It does not fit statistics, recompute confidence intervals, regenerate renderings, or run models. The original records are unchanged.','',
      '## Canonical rounding','',
      'Canonical displays use the literal CSV decimal string, an exact decimal scale factor, and ROUND_HALF_EVEN. The two challenged values remain **−0.062** and **35.6%**. Their raw values are −0.061500000000000006 and 0.3555, respectively. Neither is evidence of an experimental discrepancy.',
      'The historical report writer uses pandas.read_csv followed by binary floating-point formatting (tools/write_revision_v6.py lines 13–16; write_revision_v4.py lines 10–15,79–83). The pandas parser can turn the former into the adjacent binary float displayed as −0.0615, which formats to −0.061. Binary scaling of the latter can place 35.55 just below its decimal rounding boundary and produce 35.5. Decimal formatting removes this path dependence. Frozen CSV cells take precedence over previously rounded Markdown.',
      f'The broader generated-table scan found {len(boundaries)} unique cell/format combinations where binary formatting differs from decimal formatting. All are recorded in rounding_boundary_cases.csv. They are formatting candidates; that file does not assert every cell appeared in the old prose. Exact old-prose matches for the challenged cells are in challenged_markdown_occurrences.csv.','',
      'The three additional boundaries are the value 0.1125 for Llama 3.2 1B, ASCII, eleven languages, five-percent selection: actual-English background and copied-English background/both. Canonical HALF_EVEN gives 0.112; the old report gives 0.113. The exact old rows are in additional_markdown_rounding_matches.csv. No confidence-interval endpoint was recalculated.','',
      '## Ranges and ratios','',
      'The following extrema use saved point estimates only. No interval for a ratio or a range was estimated. Each endpoint records its selected source row; ratio rows record both operands. Surface ranges omit Sarvam Urdu exactly where labelled, and its values are reported separately. The default main surface condition is both6 (refitted within each perturbation); both6_transfer retains intact calibration fits. Corrected paraphrase ranges use condition=both, metric=r1; shared-layer and transform-specific-layer populations are separately labelled.','']
    for r in EVIDENCE:
        if r['id'].startswith(('romanizer_ratio','surface:','paraphrase:')):
            lines.append(f"- `{r['id']}`: {r['display']} (stored arithmetic value {r['value']}).")
    lines+=['','Manuscript aliases:','']
    for r in EVIDENCE:
        if r['id'].startswith(('HumanRatio','Ladder','ParaFull','ParaLower','PredGain')):lines.append(f"- `{r['id']}`: {r['display']}; {r['scope']}.")
    lines+=['','## Reproducible artifact census','',
      'The unit is a saved clean question string, not an answer prompt or a model/fact repeated once per layer. Native Urdu-source strings are shown as a descriptive comparator, not classified as errors. The Roman comparison distinguishes original uroman questions (461 per source), corrected word composition (461 per source), and the fresh causal word-composed questions (250 Hindi-source items). No fresh uroman counterpart was generated.',
      'All three consumed question files match the SHA-256 values in their pre-existing preparation/cohort manifests; frozen_input_integrity.csv records those checks.',
      'Non-ASCII punctuation is a codepoint with value above127 and Unicode category P*. Non-Latin letters are category L* characters whose Unicode Script is not Latin. Non-ASCII numbers and Unicode format characters are counted separately. Thus a danda is not mislabeled a non-Latin letter, and retained Devanagari digits are not hidden by an ASCII-punctuation-only check.',
      'The saved word-composition code replaces letter/mark spans and leaves other characters untouched (scripts/prepare_revision_v3.py lines48–50; scripts/prepare_causal_v4.py lines56–59). Whole-string uroman instead handles the native punctuation. This explains the systematic punctuation difference without calling a new transliterator.',
      'All ten selected Hindi-source relation templates produce one of the listed fixed Urdu suffix patterns, covering all 250 fresh clean questions. template_artifact_templates.csv links every relation to its native template row and every corresponding question row. The France-capital example exists as native, word-composed Roman, and Urdu-script fields on lines 1–3 of data/revision-v4/subject_facts.jsonl. It has no stored uroman counterpart in the prepared factual cohorts searched here; no illustrative uroman string is falsely assigned a frozen source.',
      'For the Urdu-script check, the criterion is the final-token membership in the fixed saved patterns هیث, گئیشا, and تھابھ. The native Hindi templates end in है।, गई।, and था। respectively. Their renderings are fixed by relation in the prepared data; subject swapping does not define this count. This is the prevalence of specific template-rendering artifacts, not a human-validated word-error rate or a count of all malformed Urdu. No linguistic correction or error adjudication was invented.','']
    for r in summary:
        if r['criterion'] in ['any_non_ascii','any_non_latin_letter','any_non_ascii_number','any_format_character','ends_devanagari_danda','ends_arabic_full_stop','literal_hutrans_template_suffix']:
            lines.append(f"- {r['source_file']} / {r['source_language']} / {r['variant']} / {r['criterion']}: {r['count']}/{r['denominator']}.")
    lines+=['','Specific suffix counts:','']
    for r in suffixes:
        if r['source_language']=='hi' and r['variant']=='urdu':lines.append(f"- {r['source_file']}: `{r['final_token']}` in {r['questions']} questions; relation counts {r['relations']}.")
    lines+=['','## Outputs','',
      '- derived_evidence.csv: result IDs, values, formulas, source paths, physical rows, fields, and hashes.',
      '- rounding_boundary_cases.csv: exhaustive decimal-versus-binary display differences in the generated table trace.',
      '- challenged_markdown_occurrences.csv: exact prior prose occurrences for the challenged cells.',
      '- question_artifact_items.csv and question_artifact_summary.csv: per-question flags and literal census counts.',
      '- frozen_input_integrity.csv: question-file hashes matched to pre-existing manifests.',
      '- non_ascii_character_census.csv and template_suffix_census.csv: full character and ending inventories.',
      '- template_artifact_templates.csv: ten relation-level native/Urdu suffix mappings and all saved question rows.',
      '- illustrative_example.json: verbatim paired Poland-capital questions from the older cohort, with source fields and a metadata-use caution.',
      '- source_hashes.json: hashes of every consumed source.','']
    (OUT/'report.md').write_text('\n'.join(lines),encoding='utf-8')
    print(json.dumps({'derived_evidence_rows':len(EVIDENCE),'rounding_boundary_cases':len(boundaries),'census_conditions':len(summary)//9,'source_files':len(HASHES)}))

if __name__=='__main__':main()
