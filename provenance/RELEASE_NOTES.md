# Release notes

This repository is a cleaned release of the development repository behind the paper.
It keeps the code, protocols, plans and frozen results the paper relies on, and leaves
out drafts, working notes, superseded analyses and raw outputs. `commit_log.txt` in
this folder is the full development history.

## Unchanged

Every exported code, protocol, configuration and result file is byte-identical to its
version at the final development commit (`88e5079`), except the files listed below.

## Added

- `README.md`, `DATA.md`, `CITATION.cff`
- `rebuild_paper_displays.py`: one command that runs all paper display builders in order
- `assets/`: figures for the README
- `paper/`: the camera-ready paper
- `provenance/`: this file and the development commit log

## Changed

- `configs/causal_v4_cohort_manifest.json`: the four keys under `preserved_sha256` were
  absolute file paths on the development machine. They now read `outputs/...`. Values
  and all other fields are unchanged. The SHA-256 of this file recorded in
  `ending_check/inputs/manifest.json` is that of the original version.
- `submission/scripts/build_paper3_displays.py`: when `data/processed/facts.jsonl` is
  absent, it reads the number of answer options from
  `submission/revision_checks/illustrative_example.json`, so all builders run without
  the non-redistributed data. The generated tables are unchanged.
- `LICENSE`: the copyright line names the author instead of the development project name.
- `DATA_CARD.md`: its closing pre-release checklist is replaced by a pointer to `DATA.md`.
- `.gitignore`, `.gitattributes`: rewritten for this release. `.gitattributes` turns off
  line-ending conversion so that pinned file hashes hold on every platform.

## Left out

- Drafts of the paper and reports, working notes, planning files and simulated reviews
- Manuscript-writing and packaging scripts, and analyses superseded by later revisions
- Question cohorts, sentence samples and paraphrases (`data/`), and raw model outputs
  (`results/`), as described in `DATA.md`
- Images of figures from other papers; only their digitized values are kept
