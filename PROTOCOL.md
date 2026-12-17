# Analysis protocol v0.1 (before GPU inference)

## Claims under test

The three focal papers measure different objects: selectively language-associated
units; active features of individual sentences; and causal/decoding behavior.
Low overlap of *selected language units* does not logically imply that semantic
information is absent. High whole-vector similarity does not prove a common causal
mechanism. The primary question is how these measurements differ on matched inputs.

## Data and independent units

Natural data: deterministic seed-20260929 samples of up to 1,000 Hindi and 1,000
Urdu Dakshina native/attested-Roman pairs. All script variants of an item share a
split. Deduplicate normalized native text before sampling. Source-corpus identity
is an observational stratum, NOT a randomized vocabulary register. A machine-produced
third script remains provisional until native-speaker review. Use common punctuation
as a sensitivity analysis; report original-punctuation results as well.

Constructed data: a clearly labeled arithmetic diagnostic with mechanically
verified numeric answers, common numeral spellings, and matched register templates.
This supports internal validity and is not a substitute for a natural factual QA
benchmark. Constructed language has not been certified by a human annotator.

Factual QA: audit mLAMA by fact/entity identifiers. Keep the same entity and relation
across scripts; never assume translated template rows are aligned by file position.
Rank identical answer candidates across scripts to control output-script difficulty;
report unrestricted generation separately when run. Do not conflate these endpoints.

## Measurements

- Residual states after each transformer block. Compare masked mean pooling and
  last-content-token pooling. Preserve layer 0 / block-index conventions.
- Matched cosine against independently permuted pairs; centered linear CKA (a
  dataset-level quantity, NEVER replicated as an item-level predictor); bidirectional
  identity retrieval with explicit candidate-set size and chance level.
- Verma-style LAPE on activation-function outputs (>0), pooled over valid content
  tokens, with 95th-percentile activity filter and bottom-1% entropy selection.
  Use separate script conditions against fixed background languages; report changed
  background panels as sensitivity, and never call a reduced-language adaptation
  an exact replication of the full published setup.
- Gemma Scope SAE sets: correct hook and checkpoint, threshold/cardinality sweeps,
  sentence-level overlap versus corpus-selective overlap. Report active-set sizes,
  empty-set handling, random baselines, and reconstruction diagnostics.
- Logit lens: apply the model's final normalization and output head consistently.
  Token-string probabilities are descriptive and tokenization-sensitive; do not
  infer internal language from a first-subtoken preference alone.
- Activation patching: position-aligned readout, source clean / target corrupted,
  self-patch, unrelated-donor, and same-script controls. Report log-probability or
  logit differences before normalized recovery. Exclude zero/small recovery
  denominators from ratios and report exclusion counts.

## Behavior and association

Report per-script accuracy, pairwise and three-way answer agreement, jointly correct
answers, and agreement conditional on at least one answer being correct. Agreement
alone can reward a constant wrong answer. Confidence intervals resample independent
items (or entity/concept clusters), keeping all variants together.

Compare cross-validated behavior prediction with a tokenization/length-only baseline.
Group splits by source item/entity/concept, select layers and hyperparameters only
on training/development folds, and evaluate added held-out log loss / Brier score.
LAPE/CKA global set summaries cannot serve as varying predictors within one condition.
Use item-level activation or feature measures with training-derived selection.
Report total script effects and tokenization-adjusted associations separately:
token count can be a mediator, so adjustment does not identify a causal direct effect.

## Supportive experiments and interpretation

Natural versus algorithmic romanization; mean versus final-token pooling;
punctuation sensitivity; shuffled-word controls; length-matched random donors;
feature-threshold and LAPE selection-fraction sensitivity; base/instruct checkpoint
comparison; held-out behavior prediction; register/script interaction on matched
templates; and cross-script causal transfer with negative controls.

All completed runs and protocol deviations are reported. No significance-based
stopping, cherry-picked layers, retroactive hypotheses presented as preregistered,
or claim that benchmark disparity by itself quantifies real-world fairness.

## Budget

Hard authorization ceiling: USD 300. Target compute reservation: USD 220,
with USD 80 reserved for retries, storage, and overhead. H100 published rate checked
2026-09-29: USD 0.001097/s (3.9492/h), plus CPU and RAM. Budget at USD 6 per H100-hour
for conservative scheduling, fixed timeouts, no automatic retry, and at most five
concurrent GPUs. Parallel model downloads use CPU containers. Actual provider
billing is authoritative; timing estimates are not invoices.
