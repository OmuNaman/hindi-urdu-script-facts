# Data and licences

## What this repository contains

| Part | Where | Terms |
|---|---|---|
| Code | `*.py`, `src/`, `scripts/`, `tools/`, `tests/`, `ending_check/*.py`, `punctuation_check/*.py`, `submission/scripts/` | MIT (`LICENSE`) |
| python-hutrans adapter | `scripts/hutrans_compat.py` | Adapts MIT-licensed python-hutrans; its notice is in `HUTRANS_LICENSE.md` |
| Protocols, plans, deviations, commit log | `PROTOCOL.md`, `prereg_*.md`, `REVISION_V3_PREREGISTRATION.md`, `DEVIATIONS.md`, `*/PLAN.md`, `reports/*/DEVIATIONS.md`, `provenance/` | CC BY 4.0 |
| Frozen result tables and figures | `reports/`, `ending_check/analysis/`, `punctuation_check/analysis/`, `submission/latex/` | CC BY 4.0. These hold numbers, model names and item identifiers, not question text. |
| Paper | `paper/` | CC BY 4.0 |
| Small text files needed to check specific claims | `ending_check/inputs/edits.csv`, `punctuation_check/inputs/edits.csv`, `submission/revision_checks/template_suffix_census.csv`, `submission/revision_checks/illustrative_example.json` | See below |

The four small text files hold question endings before and after the ending and
punctuation repairs, the relation-to-template suffix census, and the single example
shown in Figure 1. They are built from mLAMA templates and entity labels, Dakshina
Roman word forms and python-hutrans output. mLAMA's repository states CC BY-NC 4.0 and
its dataset card states CC BY-NC-SA 4.0; Dakshina is CC BY-SA 4.0. Both notices apply,
and these files are shared only for non-commercial research verification of the
paper's claims. Nothing inherited is relicensed. If you need other terms, regenerate
the files from the original sources with the scripts below.

## What this repository leaves out

- **Question cohorts and sentence samples** (`data/`): the 461-fact cohorts, the 250
  fresh causal facts in every rendering, Dakshina samples and paraphrases. Rebuild
  them from the original sources with `scripts/fetch_sources.py`,
  `scripts/fetch_mlama.py`, `scripts/download_dakshina.py` and the `prepare_*`
  scripts. The cohort hashes in `configs/causal_v4_cohort_manifest.json` let you
  check that a rebuild matches.
- **FLORES+ text**: never redistributed, as its access conditions require. Only
  counts and hashes appear here.
- **Raw model outputs** (`results/`): logits, layer activations and selected-unit
  counts, several gigabytes in total. They are not needed to rebuild the paper's
  tables; the frozen tables in `reports/` are their summaries.
- **Model weights**: downloaded from Hugging Face at the revisions pinned in
  `configs/models.json`.
- **Figure crops from other papers**: the Verma et al. reproduction keeps only the
  digitized bar values (`reports/revision-v5/digitization/`,
  `reports/revision-v6/provenance/`), not images of the published figures.

## Sources

- mLAMA: https://github.com/norakassner/mlama and https://huggingface.co/datasets/cis-lmu/m_lama
- Dakshina: https://github.com/google-research-datasets/dakshina
- FLORES+: https://huggingface.co/datasets/openlanguagedata/flores_plus
- python-hutrans: https://github.com/ltrc/python-hutrans
- uroman: https://github.com/isi-nlp/uroman
- Verma et al. released code: https://github.com/loadthecode0/multilingual-interpretability

`DATA_CARD.md` is the original data card from development. It records versions,
sampling and the python-hutrans revision used.
