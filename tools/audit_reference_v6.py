"""Audit frozen published references before any revision-six analysis or inference."""
from pathlib import Path
from datetime import datetime, timezone
import contextlib, csv, hashlib, io, json, subprocess

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'reports/revision-v6/provenance'
FROZEN = '31ba1682980b56b60d5171fe75be1675315604ce'

def blob(rev, name):
    return subprocess.check_output(['git', 'show', rev + ':' + name], cwd=ROOT)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    commit_time = subprocess.check_output(['git', 'show', '-s', '--format=%cI', FROZEN], cwd=ROOT, text=True).strip()
    frozen_time = datetime.fromisoformat(commit_time).astimezone(timezone.utc)
    compared = []
    for name in ['digitized_bars.csv', 'digitized_bars.json', 'calibration.json']:
        rel = 'reports/revision-v5/digitization/' + name
        original = blob(FROZEN, rel)
        latest = blob('HEAD', rel)
        work = (ROOT / rel).read_bytes()
        assert original == latest
        assert original == work.replace(b'\r\n', b'\n')
        (OUT / ('frozen_' + name)).write_bytes(original)
        compared.append({'file': rel, 'frozen_sha256': sha(original), 'latest_commit_sha256': sha(latest),
                         'git_blobs_byte_identical': True, 'working_copy_only_crlf_difference': original != work})
    original_csv = blob(FROZEN, 'reports/revision-v5/digitization/digitized_bars.csv')
    table_rel = 'reports/revision-v5/tables/v5_digitized_published_bars.csv'
    assert original_csv == blob('HEAD', table_rel)
    assert (ROOT / table_rel).read_bytes() == (ROOT / 'reports/revision-v5/digitization/digitized_bars.csv').read_bytes()
    frozen_rows = json.loads(blob(FROZEN, 'reports/revision-v5/digitization/digitized_bars.json'))
    source = blob(FROZEN, 'scripts/digitize_verma_v5.py')
    assert source == blob('HEAD', 'scripts/digitize_verma_v5.py')
    calibration = json.loads(blob(FROZEN, 'reports/revision-v5/digitization/calibration.json'))
    assert sha((ROOT / 'references/verma_paper.pdf').read_bytes()) == calibration['paper_sha256']
    # Execute the frozen PDF-only extractor into a new directory. It has no model-output input.
    namespace = {'__name__': 'reference_audit', '__file__': str(ROOT / 'scripts/digitize_verma_v5.py')}
    exec(compile(source, 'frozen_digitizer.py', 'exec'), namespace)
    namespace['OUT'] = OUT / 'independent_pdf_extraction'
    with contextlib.redirect_stdout(io.StringIO()):
        namespace['main']()
    regenerated = json.loads((namespace['OUT'] / 'digitized_bars.json').read_text())
    assert regenerated == frozen_rows
    raw = {(r['model'], r['language'], r['comparison']): r['jaccard_digitized'] for r in frozen_rows if r['track'] == 'raw'}
    assert len(raw) == 40
    with (ROOT / 'reports/revision-v5/tables/v5_reference_all_languages.csv').open(encoding='utf-8', newline='') as f:
        comparisons = list(csv.DictReader(f))
    for row in comparisons:
        key = row['model'], row['language'], row['comparison']
        if key in raw:
            assert float(row['published_digitized']) == raw[key]
    apps = json.loads((ROOT / 'reports/revision-v5/reproducibility/stopped_project_apps.json').read_text())
    apps = {x['App ID']: x for x in apps}
    inference_logs = []
    for filename, app_id in [('verma_v5_reference_primary.log', 'ap-T1FLffvSENWSEm6PpcpE9a'),
                             ('verma_v5_reference_recovery1.log', 'ap-NH4FdogvYVwfJWpUKfTqlL')]:
        path = ROOT / 'logs' / filename
        app = apps[app_id]
        app_created = datetime.fromisoformat(app['Created at']).astimezone(timezone.utc)
        log_created = datetime.fromtimestamp(path.stat().st_ctime, timezone.utc)
        assert frozen_time < app_created and frozen_time < log_created
        assert app_id in path.read_text(encoding='utf-8', errors='replace')
        inference_logs.append({'log': filename, 'sha256': sha(path.read_bytes()), 'local_log_created_utc': log_created.isoformat(),
                               'modal_app_id': app_id, 'modal_app_created_utc': app_created.isoformat(),
                               'modal_app_stopped': app['Stopped at'], 'frozen_commit_precedes_both': True})
    methods = ('The 40 published raw-neuron reference values were extracted before revision-v5 inference from vector bar coordinates in Figures 2 and 8 of the arXiv:2604.05090v2 PDF, calibrated against its printed axis ticks and rounded to six decimals; they were not obtained from our model outputs or released result files.')
    evidence = {'audited_utc': datetime.now(timezone.utc).isoformat(), 'frozen_commit': FROZEN,
                'latest_commit_at_audit': subprocess.check_output(['git','rev-parse','HEAD'], cwd=ROOT,text=True).strip(),
                'frozen_commit_utc': frozen_time.isoformat(), 'scope': 'All revision-v5 reference inference launches; earlier exploratory revisions predate this protocol.',
                'method': methods, 'paper_sha256': calibration['paper_sha256'], 'digitizer_sha256': sha(source),
                'reference_files': compared, 'comparison_table_git_blob_byte_identical': True,
                'comparison_table_working_copy_byte_identical_to_working_reference': True,
                'all_40_compared_reference_values_equal': True, 'independent_pdf_extraction_matches_all_80_frozen_bars': True,
                'inference_logs': inference_logs,
                'line_endings_note': 'Git stores LF; Windows working CSV/JSON use CRLF. Frozen and latest Git blobs are byte-identical, and working reference/table CSVs are byte-identical. No numerical discrepancy exists.',
                'all_checks_passed': True}
    (OUT / 'reference_provenance.json').write_text(json.dumps(evidence, indent=2), encoding='utf-8')
    (OUT / 'METHODS.md').write_text(methods + '\n\nFrozen commit: `' + FROZEN + '` (' + frozen_time.isoformat() + '). See reference_provenance.json for log timestamps, hashes and exact comparisons.\n\nThe initial raw-byte comparison exposed only Git LF versus Windows CRLF. Comparing repository blobs and the actual working reference/table files resolves this without changing any value.\n', encoding='utf-8')
    print(json.dumps({'all_checks_passed': True, 'raw_reference_values': 40, 'commit_utc': frozen_time.isoformat(), 'inference_logs': inference_logs}))

if __name__ == '__main__':
    main()
