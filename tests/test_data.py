import json
from pathlib import Path
from collections import defaultdict

ROOT=Path(__file__).resolve().parents[1]/'data/processed'
def rows(name):return [json.loads(x) for x in (ROOT/name).read_text(encoding='utf-8').splitlines()]

def test_natural_pairs_do_not_leak_between_calibration_and_evaluation():
 groups=defaultdict(list)
 for r in rows('natural.jsonl'):groups[r['item_id']].append(r)
 assert len(groups)==2000
 for items in groups.values():
  assert len(items)==5 and len({r['variant'] for r in items})==5
  assert len({r['split'] for r in items})==1
  assert sum(r['provenance']=='human_attested' for r in items)==2

def test_facts_keep_answer_options_identical_across_seven_renderings():
 groups=defaultdict(list)
 for r in rows('facts.jsonl'):groups[r['item_id']].append(r)
 for items in groups.values():
  assert len(items)==7
  assert len({tuple(r['options']) for r in items})==1
  assert len({r['answer_index'] for r in items})==1
  for r in items:
   assert len(set(r['options']))==4
   lo,hi=r['content_span'];assert r['text'][lo:hi]==r['question']
   if 'corrupt_answer_index' in r:assert r['corrupt_answer_index']!=r['answer_index']

def test_arithmetic_answers_are_exact_and_templates_share_options():
 groups=defaultdict(list)
 for r in rows('arithmetic.jsonl'):
  assert int(r['options'][r['answer_index']])==r['a']+r['b']==r['answer']
  groups[r['item_id']].append(r)
 assert len(groups)==180
 assert all(len(v)==9 and len({tuple(r['options']) for r in v})==1 for v in groups.values())

def test_register_grid_is_complete_and_glosses_unique():
 groups=defaultdict(list)
 for r in rows('register.jsonl'):groups[r['item_id']].append(r)
 assert len(groups)==145
 for items in groups.values():
  assert len(items)==12 and len({r['gloss'] for r in items})==1
  for r in items:
   if r['dataset']=='register_qa':assert r['options'][r['answer_index']]==r['gloss']
