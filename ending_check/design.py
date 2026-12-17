"""Outcome-free input corrections and lineage checks for the ending check."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
COHORT = 'data/revision-v4/subject_facts.jsonl'
RELATIONS = ('P36', 'P19', 'P20', 'P17', 'P27', 'P30', 'P37', 'P103', 'P140', 'P159')
# Repair only the malformed final auxiliary/token and add Urdu sentence punctuation.
# Hindi relation wording and register remain transliterated, not translated to Urdu.
URDU_ENDINGS = {r: ('ہیث', 'ہے۔') for r in RELATIONS}
URDU_ENDINGS.update({'P19': ('تھابھ', 'تھا۔'), 'P20': ('گئیشا', 'گئی۔')})
IMMUTABLE = ('item_id', 'relation', 'entity', 'object', 'corrupt_entity',
             'corrupt_object', 'options', 'answer_index', 'corrupt_answer_index',
             'subject_span', 'subject_text', 'corrupt_subject_span', 'corrupt_subject_text')


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_jsonl(path):
    return [json.loads(line) for line in Path(path).read_text(encoding='utf8').splitlines()]


def norm(text):
    return ' '.join(unicodedata.normalize('NFC', text).split())


def replace_question(row, prefix, question, subject=None):
    """Replace precisely the question's content span, preserving prompt/options."""
    oldq, text = row[prefix+'question'], row[prefix+'text']
    a, b = row[prefix+'content_span']
    assert text[a:b] == oldq
    row[prefix+'question'] = question
    row[prefix+'text'] = text[:a] + question + text[b:]
    row[prefix+'content_span'] = [a, a+len(question)]
    if subject is not None:
        # All ten native templates begin with [X]. Require the exact prefix;
        # do not guess spans if romanization has a contextual boundary effect.
        assert question.startswith(subject), (row['item_id'], prefix)
        assert len(question) == len(subject) or question[len(subject)].isspace()
        row[prefix+'subject_text'] = subject
        row[prefix+'subject_span'] = [a, a+len(subject)]
    lo, hi = row[prefix+'subject_span']
    assert row[prefix+'text'][lo:hi] == row[prefix+'subject_text']


def corrected_row(original):
    row = deepcopy(original)
    for prefix in ('', 'corrupt_'):
        q = original[prefix+'question']
        if row['variant'] == 'roman':
            assert q.endswith('।') and not q.endswith('।।')
            corrected = q[:-1] + '.'
        elif row['variant'] == 'urdu':
            old, new = URDU_ENDINGS[row['relation']]
            assert q.endswith(' '+old)
            corrected = q[:-len(old)] + new
        elif row['variant'] == 'deva':
            corrected = q
        else:
            raise ValueError('Unexpected variant')
        replace_question(row, prefix, corrected)
    assert all(row[k] == original[k] for k in IMMUTABLE)
    return row


def uroman_row(native, romanizer):
    row = deepcopy(native)
    row['variant'] = 'uroman'
    row['group'] = 'ending_check:hi:uroman'
    row['provenance'] = 'new_machine_uroman_same_fresh_cohort_no_human_review'
    for prefix in ('', 'corrupt_'):
        question = norm(romanizer.romanize_string(native[prefix+'question'], lcode='hin'))
        subject = norm(romanizer.romanize_string(native[prefix+'subject_text'], lcode='hin'))
        replace_question(row, prefix, question, subject=subject)
    for key in IMMUTABLE:
        if 'span' not in key and 'text' not in key:
            assert row[key] == native[key]
    return row


def validate_cohort(rows, variants):
    by = {v: sorted((r for r in rows if r['variant'] == v), key=lambda r:r['item_id'])
          for v in variants}
    ids = [r['item_id'] for r in by[variants[0]]]
    assert len(ids) == len(set(ids)) == 250
    assert set(r['relation'] for r in by[variants[0]]) == set(RELATIONS)
    assert all([r['item_id'] for r in rs] == ids for rs in by.values())
    assert len(rows) == len(variants)*250
    for rs in by.values():
        for r in rs:
            assert len(r['options']) == len(set(r['options'])) == 4
            assert r['answer_index'] != r['corrupt_answer_index']
            for prefix in ('', 'corrupt_'):
                text = r[prefix+'text']; a,b = r[prefix+'content_span']; lo,hi = r[prefix+'subject_span']
                assert text[a:b] == r[prefix+'question']
                assert text[lo:hi] == r[prefix+'subject_text']
                assert a <= lo < hi < b
    return by
