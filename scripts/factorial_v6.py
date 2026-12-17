"""Exploratory saved-count factorial, with paired selector refits and identity controls."""
from pathlib import Path
import argparse, contextlib, difflib, importlib, inspect, io, json, sys, time
import numpy as np
import torch

def overlap(a, b):
    return len(a & b) / len(a | b) if a | b else None

def summarize(rows, keys):
    out = []
    for r in (r for r in rows if r['replicate'] == 0):
        values = [s['value'] for s in rows if s['replicate'] and all(s[k] == r[k] for k in keys)]
        good = [v for v in values if v is not None and np.isfinite(v)]
        ci = np.quantile(good, [.025, .975]) if len(good) == 50 else [None, None]
        out.append({**r, 'lower': None if ci[0] is None else float(ci[0]),
                    'upper': None if ci[1] is None else float(ci[1]), 'valid_resamples': len(good), 'resamples': 50})
    return out

class Selector:
    def __init__(self, source, destination):
        sys.path.insert(0, source)
        self.module = importlib.import_module('identify')
        self.const = importlib.import_module('const')
        self.destination = Path(destination)
        self.functions = {.01: self.module.lape}

    def __call__(self, probabilities, names, fraction=.01):
        if fraction not in self.functions:
            original = inspect.getsource(self.module.lape)
            assert original.count('top_rate = 0.01') == 1
            changed = original.replace('top_rate = 0.01', f'top_rate = {fraction!r}')
            scope = dict(self.module.__dict__)
            exec(compile(changed, '<selection-fraction-only>', 'exec'), scope)
            self.functions[fraction] = scope['lape']
            (self.destination / f'selection_{fraction}.patch').write_text(''.join(difflib.unified_diff(
                original.splitlines(True), changed.splitlines(True), fromfile='released', tofile='fraction_only')))
        p = torch.from_numpy(np.asarray(probabilities, dtype='float32'))
        zero = torch.zeros(p.shape[:2])
        with contextlib.redirect_stdout(io.StringIO()):
            info = self.functions[fraction](p, torch.ones(len(names), dtype=torch.int64), zero, zero, zero, names)[-1]
        return {k: set(map(tuple, v['indicies'])) for k, v in info.items()}

def main():
    parser = argparse.ArgumentParser(); parser.add_argument('--plan', required=True)
    a = parser.parse_args(); plan = json.loads(Path(a.plan).read_text()); start = time.time()
    assert plan['amendment_commit'] and plan['provenance_audit_passed']
    out = Path(plan['out']); out.mkdir(parents=True, exist_ok=False); torch.set_num_threads(4)
    select = Selector(plan['source'], out)
    aliases = sorted(plan['aliases'], key=select.const.lang_choices_to_qualified_name.get)
    if plan['panel_size'] == 9: aliases = [x for x in aliases if x not in ['mr', 'bg']]
    names = [select.const.lang_choices_to_qualified_name[x] for x in aliases]
    arrays = {v: [np.load(Path(plan['roots'][v]) / 'sentence_counts' / (x + '_probabilities.npy'), mmap_mode='r') for x in aliases]
              for v in ['native', plan['variant']]}
    records = []; differences = []
    for b in range(51):
        native = np.stack([x[b] for x in arrays['native']], -1)
        roman = np.stack([x[b] for x in arrays[plan['variant']]], -1)
        for fraction in [.005, .01, .02, .05]:
            n = select(native, names, fraction); r = select(roman, names, fraction)
            current = []
            for alias in ['hi', 'ur', 'en', 'es']:
                j = aliases.index(alias); lang = names[j]
                t = native.copy(); t[..., j] = roman[..., j]
                bg = roman.copy(); bg[..., j] = native[..., j]
                ts = select(t, names, fraction); bs = select(bg, names, fraction)
                for condition, other in [('target_only', ts[lang]), ('background_only', bs[lang]), ('both', r[lang])]:
                    current.append({'language': lang, 'identity': 'actual_icu', 'condition': condition,
                                    'value': overlap(n[lang], other), 'baseline_units': len(n[lang]), 'changed_units': len(other)})
                if alias == 'en':
                    for condition, other in [('target_only', n[lang]), ('background_only', bs[lang]), ('both', bs[lang])]:
                        current.append({'language': lang, 'identity': 'strict_copied_english', 'condition': condition,
                                        'value': overlap(n[lang], other), 'baseline_units': len(n[lang]), 'changed_units': len(other)})
                    assert overlap(n[lang], n[lang]) in [1., None]
                if plan['variant'] == 'diacritics' and alias in ['en', 'es']:
                    assert np.array_equal(native[..., j], roman[..., j]), 'Unchanged-text count control changed'
                    assert ts[lang] == n[lang] and bs[lang] == r[lang]
            metadata = {'replicate': b, 'model': plan['model'], 'variant': plan['variant'], 'panel_size': len(aliases), 'fraction': fraction}
            records.extend({**metadata, **x} for x in current)
            for identity in ['actual_icu', 'strict_copied_english']:
                for condition in ['target_only', 'background_only', 'both']:
                    e = next(x for x in current if x['language'] == 'English' and x['identity'] == identity and x['condition'] == condition)
                    for lang in ['Hindi', 'Urdu']:
                        x = next(x for x in current if x['language'] == lang and x['condition'] == condition)
                        differences.append({**metadata, 'language': lang, 'english_control': identity, 'condition': condition,
                                            'value': x['value'] - e['value'] if x['value'] is not None and e['value'] is not None else None})
        if b % 10 == 0: print(plan['model'], plan['variant'], plan['panel_size'], 'bootstrap', b, flush=True)
    for name, rows, keys in [('factorial', records, ['model','variant','panel_size','fraction','language','identity','condition']),
                             ('minus_english', differences, ['model','variant','panel_size','fraction','language','english_control','condition'])]:
        (out / (name + '_replicates.jsonl')).write_text(''.join(json.dumps(r)+'\n' for r in rows))
        (out / (name + '.json')).write_text(json.dumps(summarize(rows, keys), indent=2))
    (out / 'analysis.json').write_text(json.dumps({'plan': plan, 'seconds': time.time()-start,
        'strict_english_target_only_identity_verified': True, 'unchanged_diacritics_controls_verified': plan['variant']=='diacritics'}, indent=2))

if __name__ == '__main__': main()
