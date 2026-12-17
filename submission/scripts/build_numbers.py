"""Format existing result cells as LaTeX macros; never estimate statistics."""
from pathlib import Path
import csv, json, hashlib
from decimal import Decimal

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'submission' / 'latex'
TRACE = ROOT / 'submission' / 'trace'
OUT.mkdir(parents=True, exist_ok=True)
TRACE.mkdir(parents=True, exist_ok=True)
VALUES = {}
M = {'Qwen--Qwen3-8B':'Qwen','Qwen--Qwen3-8B-Base':'Base',
     'meta-llama--Llama-3.1-8B':'Llama','google--gemma-2-9b':'Gemma','sarvamai--sarvam-1':'Sarvam'}
R = {'google/gemma-2-2b':'G2','meta-llama/Llama-3.2-1B':'L1'}

def rows(name, version=6):
    path = f'reports/revision-v{version}/tables/{name}.csv'
    with (ROOT/path).open(encoding='utf-8-sig', newline='') as f:
        return [(path, i, r) for i,r in enumerate(csv.DictReader(f), 2)]

def add(key, record, col, digits=3, scale=1):
    path, line, row = record
    original = row[col]
    value = Decimal(original)*Decimal(str(scale))
    display = f'{value:.{digits}f}'
    if Decimal(display)==0: display=display.lstrip('-')
    assert key not in VALUES, key
    VALUES[key] = dict(id=key, value=original, display=display, source_file=path,
                      row=str(line), column=col, scale=str(scale),
                      source_sha256=hashlib.sha256((ROOT/path).read_bytes()).hexdigest())

def interval(key, rec, cols=('mean','lo','hi'), digits=3, scale=1):
    for suffix,col in zip(('mean','lo','hi'),cols): add(key+':'+suffix,rec,col,digits,scale)

for rec in rows('causal_primary_with_ceiling'):
    r=rec[2];m=M[r['model']]
    for t in ['roman','urdu','control','direction']:
        interval(f'primary:{m}:{t}',rec,(t+'_mean',t+'_lo',t+'_hi'))
    for t in ['roman','urdu']: add(f'primary:{m}:{t}:p',rec,t+'_holm_p',4)
    if m=='Qwen':add('CohortN',rec,'n',0)
for rec in rows('net_accuracy_effect'):
    r=rec[2]
    if r['donor']=='deva': interval(f"acc:{M[r['model']]}:{r['target']}:{r['metric']}",rec,digits=1,scale=100)
    if r['donor']=='deva' and r['metric']=='net_accuracy_change':
        for col, label in [('baseline_accuracy','before'),('patched_accuracy_window_mean','after')]:
            add(f"acc:{M[r['model']]}:{r['target']}:{label}",rec,col,1,100)
for rec in rows('donor_context_subject'):
    r=rec[2];interval(f"donor:{M[r['model']]}:{r['target']}:{r['check']}",rec)
for rec in rows('rendering_gap_closure',5):
    r=rec[2]
    if r['metric']=='share_closed' and not (r['model']=='sarvamai--sarvam-1' and r['language']=='ur'):
        interval(f"render:{M[r['model']]}:{r['language']}:{r['subset']}",rec,digits=1,scale=100)
    if r['model']=='Qwen--Qwen3-8B' and r['metric']=='share_closed':
        add(f"renderN:{r['language']}:{r['subset']}",rec,'n',0)
for rec in rows('rendering_quality_slopes'):
    r=rec[2]
    if r['primary_proxy']=='True': interval(f"quality:{M[r['model']]}:{r['target']}",rec,('slope','lo','hi'))
for rec in rows('causal_rendering_strata',5):
    r=rec[2]
    if r['target']=='roman' and r['stratum']=='fully_attested' and r['value']=='True':
        interval(f"attested:{M[r['model']]}",rec)
        if M[r['model']]=='Llama':add('FreshAttestedN',rec,'n',0)
for rec in rows('causal_rescue',5):
    r=rec[2]
    if r['recipient']=='clean' and r['metric']=='rescue_rate' and r['donor']=='deva':
        interval(f"rescue:{M[r['model']]}:{r['target']}",rec,digits=1,scale=100)
for rec in rows('factorial_primary'):
    r=rec[2]
    if r['identity']=='actual_icu':
        interval(f"unit:{R[r['model']]}:{r['language']}:{r['condition']}",rec,('value','lower','upper'))
        if R[r['model']]=='G2' and r['language']=='Hindi' and r['condition']=='target_only':
            add('UnitBoot',rec,'resamples',0);add('PanelN',rec,'panel_size',0);add('UnitFraction',rec,'fraction',0,100)
for rec in rows('romanizer_comparison'):
    r=rec[2]
    if r['condition']=='target_only' and r['variant'] in ['human','diacritics','ascii']:
        interval(f"romanizer:{R[r['model']]}:{r['language']}:{r['variant']}",rec,('value','lower','upper'))
        if R[r['model']]=='G2' and r['language']=='Hindi' and r['variant']=='human':add('RomanizerN',rec,'source_n',0)
for rec in rows('retrieval_strong_controls',5):
    r=rec[2]
    if r['direction']=='symmetric' and r['metric']=='r1' and r['transform']=='both6':
        interval(f"retrieval:{M[r['model']]}:{r['language']}:{r['condition']}",rec,('estimate','low','high'),1,100)
        if r['model']=='Qwen--Qwen3-8B' and r['language']=='hi' and r['condition']=='intact':
            add('RetrievalN',rec,'n',0);add('Chance',rec,'chance',3,100)
for rec in rows('cross_script_paraphrase_retrieval',5):
    r=rec[2]
    if r['transform']=='both6' and r['condition']=='both' and r['subset']=='critic_accepted' and r['selection']=='shared_corrected_layer' and r['metric']=='r1':
        interval(f"para:{M[r['model']]}:{r['language']}",rec,digits=1,scale=100)
        if r['model']=='Qwen--Qwen3-8B':add(f"ParaPool:{r['language']}",rec,'candidates',0)
for rec in rows('low_overlap_paraphrase_retrieval'):
    r=rec[2]
    if r['transform']=='both6' and r['condition']=='both' and r['subset']=='low_overlap_half' and r['metric']=='r1':
        interval(f"paralow:{M[r['model']]}:{r['language']}",rec,digits=1,scale=100)
for rec in rows('native_confidence_prediction'):
    r=rec[2]
    if r['dataset']=='original_all' and r['outcome']=='agreement':
        key=f"pred:{M[r['model']]}:{r['variant']}"
        interval(key,rec,('delta_auc','delta_auc_low','delta_auc_high'))
        add(key+':auc',rec,'auc')
        if r['model']=='google--gemma-2-9b' and r['variant']=='baseline':
            add('PredN',rec,'n_pairs',0);add('EntityN',rec,'entities',0)

# Protocol settings are copied literally from frozen records, not inferred from results.
prereg='reports/revision-v4/reproducibility/prereg_causal_v2.md'
def literal(key, value, path, needle, original=None):
    text=(ROOT/path).read_text(encoding='utf-8-sig').splitlines()
    matches=[i for i,s in enumerate(text,1) if needle in s]
    assert matches, (key,needle)
    VALUES[key]=dict(id=key,value=original or value,display=value,source_file=path,
                    row=str(matches[0]),column='protocol text',scale='1',
                    source_sha256=hashlib.sha256((ROOT/path).read_bytes()).hexdigest())
for key,val,needle in [
    ('WindowLo','0.10','in [0.10, 0.35]'),('WindowHi','0.35','in [0.10, 0.35]'),
    ('Boot','2,000','with 2,000 resamples'),('Alpha','0.05','alpha=0.05'),
    ('CI','95','two-sided percentile 95%'),('RequiredModels','4','at least 4 of 5'),
    ('Models','5','at least 4 of 5'),('Options','four','same four English answer options'),
    ('Relations','ten','P36, P19, P20, P17, P27, P30, P37, P103, P140, P159'),
    ('OldExploratoryN','250','exploratory 250'),('Quota','25','Select 25 per relation'),
    ('SelectionSeed','20261002','Fixed selection seed 20261002'),
    ('BootstrapSeed','20261003','seed 20261003'),('NetThreshold','0.5','D>0.5'),
    ('NetSensitivity','0.05','D>0.05'),('ThreeOfFour','3 of 4','3 of 4 excluding Sarvam')]:literal(key,val,prereg,needle)
literal('ReferenceBars','40','reports/revision-v6/provenance/METHODS.md','40 published')
literal('ReferenceDigits','six','reports/revision-v6/provenance/METHODS.md','six decimals')
literal('ReferenceTolerance',r'10^{-6}','reports/revision-v5/reference_report.md','maximum absolute difference below 0.000001',original='0.000001')
literal('ModelSensitivity','confirmed','reports/revision-v4/causal_decision.json','"sensitivity_3_of_4": "confirmed"')
literal('FloresN','997','reports/revision-v5/research_report.md','with 997 aligned sentences per language')
literal('CalibrationN','200','reports/revision-v5/research_report.md','Each source has 200 calibration')
literal('TrimSigma','6','reports/revision-v5/research_report.md','six-standard-deviation criterion')
literal('ComputeCausal','1.356','reports/revision-v4/COMPUTE_ACCOUNTING.md','record 1.356 GPU-hours')
literal('ComputeReference','3.462','reports/revision-v5/COMPUTE_ACCOUNTING.md','total 3.462 H100-hours')
literal('ComputeFinal','1.199','reports/revision-v6/COMPUTE_ACCOUNTING.md','1.199 H100-hours')
for rec in rows('paraphrase_overlap_distribution'):
    r=rec[2];add('OverlapMedian:'+r['language'],rec,'median');add('LowOverlapN:'+r['language'],rec,'low_overlap_n',0)


# Authorized arithmetic/ranges/census: frozen input operands remain in the derivative registry.
derived='submission/revision_checks/derived_evidence.csv'
with (ROOT/derived).open(encoding='utf-8',newline='') as f:
    for i,r in enumerate(csv.DictReader(f),2):
        if r['id'][0].isupper():
            VALUES[r['id']]=dict(id=r['id'],value=r['value'],display=r['display'],source_file=derived,
                row=str(i),column='value',scale='1',source_sha256=hashlib.sha256((ROOT/derived).read_bytes()).hexdigest())
for rec in rows('factorial_primary'):
    r=rec[2]
    if r['identity']=='actual_icu' and r['language'] in ['English','Hindi'] and r['condition']=='both':
        add(f"unitShort:{R[r['model']]}:{r['language']}",rec,'value',2)
summary='submission/revision_checks/question_artifact_summary.csv'
with (ROOT/summary).open(encoding='utf-8',newline='') as f:
    for i,r in enumerate(csv.DictReader(f),2):
        if r['variant'] not in ['roman','roman_lexicon_v3']:continue
        group=('fresh' if 'revision-v4' in r['source_file'] else 'composed' if 'revision-v3' in r['source_file'] else 'uroman')+':'+r['source_language']
        add('census:'+group+':'+r['criterion'],(summary,i,r),'count',0)
        if r['criterion']=='any_non_ascii':add('census:'+group+':n',(summary,i,r),'denominator',0)
suffix='submission/revision_checks/template_suffix_census.csv'
with (ROOT/suffix).open(encoding='utf-8',newline='') as f:
    for i,r in enumerate(csv.DictReader(f),2):
        if r['source_file']=='data/revision-v4/subject_facts.jsonl' and r['variant']=='urdu':
            names={'ہیث':'hai','گئیشا':'gai','تھابھ':'tha'}
            add('Suffix:'+names[r['final_token']],(suffix,i,r),'questions',0)

lines=['% Generated exclusively from frozen result cells and protocol text.']
for key,e in VALUES.items(): lines.append(r'\expandafter\def\csname num@'+key+r'\endcsname{'+e['display']+'}')
(OUT/'numbers.tex').write_text('\n'.join(lines)+'\n',encoding='utf-8')
with (TRACE/'number_registry.csv').open('w',encoding='utf-8',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(next(iter(VALUES.values()))));w.writeheader();w.writerows(VALUES.values())
print(f'Formatted {len(VALUES)} frozen numeric cells; no statistics computed.')
