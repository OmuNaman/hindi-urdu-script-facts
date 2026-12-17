<div align="center">

# Why Do Language Models Miss Hindi and Urdu Facts When the Script Changes?

**Naman Dwivedi** · Vizuara AI Labs

5th Workshop on Deployable AI (DAI) at AAAI-27 · Montréal, Canada

[**Paper (PDF)**](paper/dwivedi_dai2027_hindi_urdu_script.pdf) · [Results](#results) · [Reproduce](#reproduce-the-paper) · [Pre-registration](#pre-registration) · [Citation](#citation)

[![Code: MIT](https://img.shields.io/badge/code-MIT-blue.svg)](LICENSE)
[![Results: CC BY 4.0](https://img.shields.io/badge/results%20%26%20paper-CC%20BY%204.0-lightgrey.svg)](DATA.md)
[![Python 3.12](https://img.shields.io/badge/python-3.12-3776AB.svg)](requirements-analysis.txt)
[![Workshop: DAI @ AAAI-27](https://img.shields.io/badge/DAI-AAAI--27-8A2BE2.svg)](paper/dwivedi_dai2027_hindi_urdu_script.pdf)

</div>

<p align="center">
  <img src="assets/same_question_four_scripts.png" width="92%" alt="The same Hindi question in Devanagari, Urdu script, automatic Roman and common Roman spellings. Five open models answer 79-86% correctly in Devanagari but 50-53% in automatic Roman.">
</p>

Hindi and Urdu are widely typed in Roman letters, but language models are usually
evaluated in the native script. We ask the same factual questions in Devanagari, Urdu
script and Roman spellings, keep the four English answer options fixed, and look inside
five open models (2–9B parameters) to find where the lost accuracy goes.

## TL;DR

- **Native-script scores overstate reliability.** On 461 Hindi facts, accuracy falls from
  79–86% in Devanagari to 50–53% when the same question is romanized automatically.
- **Part of the failure is in how the model reads the subject.** Copying the model's
  internal state at the subject from the Devanagari question into the Roman or
  Urdu-script question recovers 4.2–17.7 accuracy points, after subtracting answers
  the copy breaks. A pre-registered test confirms the effect in 5/5 models for Roman and
  4/5 for Urdu script.
- **Spelling matters.** Using each word's most common human spelling closes 28.2–40.3%
  of the Hindi accuracy gap.
- **Representation similarity is not enough.** Neuron overlap and sentence similarity
  shift with the comparison languages and the spelling, so they cannot locate this
  failure without behavioral tests.

## Results

### 1. Accuracy drops by about 30 points in Roman letters

<p align="center">
  <img src="assets/accuracy_drop_by_script.png" width="88%" alt="Dot plot: accuracy per model in Devanagari, common Roman spellings and automatic Roman.">
</p>

Same 461 facts, same answer options, five models: Qwen3 8B, Qwen3 8B Base, Llama 3.1 8B,
Gemma 2 9B and Sarvam 1 (2B). Chance is 25%.

| Model | Devanagari | Roman, common spellings | Roman, automatic (uroman) |
|---|---:|---:|---:|
| Qwen3 8B | 83.1 | 59.9 | 50.8 |
| Qwen3 8B Base | 85.9 | 62.3 | 52.5 |
| Llama 3.1 8B | 80.0 | 63.3 | 52.1 |
| Gemma 2 9B | 79.2 | 61.4 | 49.7 |
| Sarvam 1 | 85.2 | 63.8 | 52.7 |

### 2. Locating the failure: copy one internal state

<p align="center">
  <img src="assets/subject_state_copy.png" width="88%" alt="Diagram: the vector at the subject token of the Devanagari question is copied into the Roman question at one early layer.">
</p>

A language model builds a vector at every token it reads. We take the vector at the last
token of the subject ("Poland") from a Devanagari run and write it into the Roman or
Urdu-script run at one early layer, then let the model finish as usual. If accuracy
improves, the Devanagari reading of the subject holds information the model can use but
fails to build from the other script.

### 3. The Devanagari subject state wins back part of the lost accuracy

<p align="center">
  <img src="assets/accuracy_after_copy.png" width="88%" alt="Dumbbell chart: accuracy before and after copying the Devanagari subject state, for Roman and Urdu-script questions, with Devanagari accuracy as a reference.">
</p>

On 250 fresh Hindi facts selected after the protocol was frozen:

| Target script | Net accuracy gain | Share of the gap to Devanagari closed | Pre-registered test |
|---|---:|---:|---:|
| Roman | +5.3 to +10.1 points | 29–51% | confirmed in 5/5 models |
| Urdu script | +4.2 to +17.7 points | 24–48% | confirmed in 4/5 models (not Llama 3.1 8B) |

Gains count answers the copy breaks as well as the ones it fixes. Matched controls show
that the benefit comes from supplying the *correct* subject rather than from Devanagari
context in general, and it survives after the rendering errors in the generated
questions are repaired.

### 4. Where it happens in the network

<p align="center">
  <img src="assets/effect_by_layer.png" width="88%" alt="Line chart: effect of the Devanagari subject state on the answer margin at each layer, for Roman and Urdu-script targets.">
</p>

The effect is concentrated in early layers. The shaded band is the pre-registered window
(relative depth 0.10–0.35), fixed before any fact was selected; no peak layer was chosen
after seeing results.

### 5. Representation measures need behavioral checks

Unchanged English text can show only 0.09–0.14 neuron overlap with itself when the other
comparison languages change, and sentence retrieval still reaches 21.5–63.9% after the
letters inside each word are shuffled. These measures describe resemblance; the subject
intervention tests whether the transferred information actually improves an answer.

**For practitioners:** report accuracy for each script users actually type, test common
human spellings as well as automatic romanization, state your romanization tool and its
punctuation handling, and inspect rendered inputs before scoring. Section 6 of the paper
lists these checks.

## Reproduce the paper

Every table, number and figure in the paper is rebuilt from frozen result files in this
repository. It needs a CPU only, takes a few minutes, and uses no network or private data.

```bash
git clone https://github.com/OmuNaman/hindi-urdu-script-facts.git
cd hindi-urdu-script-facts
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements-analysis.txt
python rebuild_paper_displays.py
git diff --ignore-cr-at-eol --stat submission/latex
```

The last command should list only the figure PDFs, whose embedded creation times change on
every build. Every table and number file comes out byte-identical to the committed one.

<details>
<summary><b>Where each paper table and figure comes from</b></summary>

| Paper display | Builder (`submission/scripts/`) | Frozen input |
|---|---|---|
| Tables 1, 4: pre-registered test, controls | `build_readability_displays.py`, `build_paper3_displays.py` | `reports/revision-v6/tables/causal_primary_with_ceiling.csv` |
| Table 2: accuracy before and after the copy | `build_readability_displays.py` | `reports/revision-v6/tables/net_accuracy_effect.csv`, `ending_check/analysis/*/rendering.csv` |
| Table 3: accuracy by rendering | `build_readability_displays.py` | `reports/revision-v5/tables/retained_v3_rendering_comparison.csv` |
| Table 5: subject vs context donors | `build_tables.py` | `reports/revision-v6/tables/donor_context_subject.csv` |
| Table 6: rescue rates | `build_paper3_displays.py` | `reports/revision-v5/tables/causal_rescue.csv` |
| Table 7: rendering-quality slopes | `build_tables.py` | `reports/revision-v6/tables/rendering_quality_slopes.csv` |
| Table 8: character census | `build_numbers.py` | `submission/revision_checks/question_artifact_summary.csv` |
| Tables 9–11: ending correction | `build_ending_displays.py` | `ending_check/analysis/5f9d24b…/` |
| Tables 12–13: state diagnostics, punctuation | `build_paper3_displays.py` | `punctuation_check/analysis/ca82a82…/` |
| Tables 14–15: neuron-overlap reproduction, romanizers | `build_tables.py` | `reports/revision-v6/tables/four_row_comparison.csv`, `romanizer_comparison.csv` |
| Table 16: paraphrase retrieval | `build_tables.py` | `reports/revision-v5/tables/cross_script_paraphrase_retrieval.csv`, `reports/revision-v6/tables/low_overlap_paraphrase_retrieval.csv` |
| Table 17: agreement prediction | `build_tables.py` | `reports/revision-v6/tables/native_confidence_prediction.csv` |
| Figure 1: schematic | `build_patch_diagram.py` | none |
| Figures 2, 4: effect by layer | `build_readability_displays.py`, `build_paper3_displays.py` | `reports/revision-v5/tables/causal_curves.csv`, `configs/causal_v4.json` |
| Figure 3: gap closure | `build_figures.py` | `reports/revision-v5/tables/rendering_gap_closure.csv` |
| Figure 5: neuron overlap | `build_figures.py` | `reports/revision-v6/tables/factorial_primary.csv` |
| Figure 6: sentence retrieval | `build_figures.py` | `reports/revision-v5/tables/retrieval_strong_controls.csv` |

`reports/revision-v5/tables/` and `reports/revision-v6/tables/` also hold every other
result the paper refers to: donor curves, direction contrasts, net-recovery
sensitivities, rendering strata, the full neuron-selection factorial with
English-minus contrasts and panel-size sensitivities, and the complete retrieval and
prediction grids.

</details>

## Prompt and scoring

Every question, in every script, uses the same English prompt (`qa_text` in
`scripts/prepare_data.py`):

```text
Choose the correct option. Reply with one letter: A, B, C, or D.
Question: <question in Devanagari, Urdu script or Roman>
A. <option>
B. <option>
C. <option>
D. <option>
Answer:
```

The prediction is the option letter with the highest next-token logit
(`src/inference.py`, `src/subject_patch_v4.py`). Distractors are other objects of the
same mLAMA relation with distinct identifiers and English labels, drawn with a fixed
seed, and option order is shuffled with the same seed (`src/causal_design_v4.py`). A fact
keeps one option list in every script, so only the question changes.

## Pre-registration

The causal test was frozen before any test fact was selected:

1. [`prereg_causal_v2.md`](prereg_causal_v2.md) and [`PROTOCOL.md`](PROTOCOL.md) fix the
   statistic, the layer window, the fact-level bootstrap, the Holm correction, the
   positive control and the 4-of-5 model rule.
2. [`configs/causal_v4.json`](configs/causal_v4.json) and
   [`configs/causal_v4_code_hashes.json`](configs/causal_v4_code_hashes.json) freeze the
   seeds and the hashes of the selection code.
3. [`scripts/prepare_causal_v4.py`](scripts/prepare_causal_v4.py) selected the 250 fresh
   facts; [`configs/causal_v4_cohort_manifest.json`](configs/causal_v4_cohort_manifest.json)
   records the cohort.

[`provenance/commit_log.txt`](provenance/commit_log.txt) gives the order and times of
these steps. The follow-up checks were planned before inference too:
[`ending_check/PLAN.md`](ending_check/PLAN.md),
[`punctuation_check/PLAN.md`](punctuation_check/PLAN.md), the unrelated-donor control
([`reports/revision-v6/posthoc_donor_expectation.md`](reports/revision-v6/posthoc_donor_expectation.md))
and the continuation amendment
([`reports/revision-v6/continuation_protocol.md`](reports/revision-v6/continuation_protocol.md)).
Deviations are recorded in [`DEVIATIONS.md`](DEVIATIONS.md) and `reports/*/DEVIATIONS.md`.

## Rerunning the experiments (GPU)

<details>
<summary><b>Launchers, data preparation and notes</b></summary>

The original runs used [Modal](https://modal.com) with up to five H100 or H200 GPUs; the
recorded stages took about 6 GPU-hours (`reports/revision-v*/COMPUTE_ACCOUNTING.md`).

1. Install `requirements.txt` and set up Modal.
2. Rebuild the inputs from the original sources with `scripts/fetch_sources.py`,
   `scripts/fetch_mlama.py`, `scripts/download_dakshina.py` and the
   `scripts/prepare_*.py` scripts.
3. Download the models at the revisions pinned in `configs/models.json` with
   `modal_download.py`.
4. Run the launchers:

| Stage | Launcher | Main code |
|---|---|---|
| Recognition across renderings (461 facts) | `modal_experiment.py --mode full`, `modal_revision_v3.py --mode surface` | `src/inference.py`, `src/surface_inference_v3.py` |
| Pre-registered causal test (250 facts) | `modal_causal_v4.py` | `src/subject_patch_v4.py`, `src/causal_design_v4.py` |
| Unrelated Devanagari donor | `modal_donor_v6.py` | `src/subject_context_v6.py` |
| Ending correction | `modal_ending_check.py` | `ending_check/` |
| Punctuation check, state diagnostics | `modal_punctuation_check.py` | `punctuation_check/` |
| Neuron-overlap reproduction and factorial | `modal_verma_v5.py`, `modal_revision_v6.py` | `scripts/*verma_v5*.py`, `scripts/factorial_v6.py`, `scripts/matched_analysis_v6.py` |
| Sentence retrieval | `modal_retrieval_v4.py`, `modal_revision.py` | `src/retrieval_v4.py`, `src/robust_retrieval.py` |
| Rendering quality, agreement prediction (CPU) | `run_quality_v4.py`, `modal_qc_v3.py`, `prediction_v6.py` | `src/revision_audit.py` |

The `analyze_*.py` scripts turn raw outputs into the tables in `reports/`.

Notes:

- Several launchers check that they run at a specific commit of the development history
  (for example, that a plan was committed before inference). These checks are kept as a
  record of how each run was gated and will stop a rerun from this repository; remove
  them locally to rerun.
- The analysis scripts write to `outputs/revision-vN`, two levels above the repository
  folder (`ROOT/'../../outputs'` in each script).

</details>

## Tests

```bash
pip install -r requirements.txt     # CPU builds of torch and transformers are enough
python -m pytest tests punctuation_check/test_check.py
```

`tests/test_data.py`, `tests/test_revision_v6.py` and `ending_check/test_ending_check.py`
also need the rebuilt `data/` folder.

## Repository layout

```text
paper/                 camera-ready paper (PDF)
assets/                figures used in this README
src/                   model running, activation patching, selection, retrieval, statistics
scripts/               data download and preparation
*.py (top level)       GPU launchers (modal_*.py) and analyses (analyze_*.py), by study stage
configs/               pinned model revisions, seeds and frozen hashes
ending_check/          pre-planned ending-correction follow-up: code, plan, results
punctuation_check/     pre-planned punctuation follow-up: code, plan, results
reports/               frozen result tables, protocols and compute accounting
submission/            paper display builders and their outputs (submission/latex/)
provenance/            development commit log and release notes
tests/                 unit tests
```

## Data and licences

Code is released under the [MIT licence](LICENSE). Results, records and the paper are
CC BY 4.0. Source text from mLAMA, Dakshina and FLORES+ keeps its original terms and is
mostly not redistributed: [`DATA.md`](DATA.md) lists what is included, what is left out
and how to rebuild it. This repository is a cleaned release of the development
repository; [`provenance/RELEASE_NOTES.md`](provenance/RELEASE_NOTES.md) lists every
difference.

## Citation

```bibtex
@inproceedings{dwivedi2027script,
  title     = {Why Do Language Models Miss {H}indi and {U}rdu Facts When the Script Changes?},
  author    = {Dwivedi, Naman},
  booktitle = {5th Workshop on Deployable AI (DAI) at AAAI-27},
  address   = {Montr{\'e}al, Canada},
  year      = {2027},
  note      = {Non-archival}
}
```

## Contact

Questions and issues are welcome through [GitHub issues](https://github.com/OmuNaman/hindi-urdu-script-facts/issues)
or by email to naman@vizuara.com.
