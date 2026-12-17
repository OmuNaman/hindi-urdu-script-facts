# Pre-registration: cross-script subject patching (final)

Finalized 2026-09-29 before any revision-v4 cohort selection or model runs.
Supersedes commits 261a6e6 and 98cac2c. This file implements the user's final
specification; the appended measurement controls retain their separate scope.

**The geometry fallback rule gated a different claim; this causal test is
pre-registered separately.** Results are reported regardless of direction.

## Setup

Models: Qwen3 8B, Qwen3 8B Base, Llama 3.1 8B, Gemma 2 9B, and Sarvam 1, at the
pinned revisions in configs/models.json. The two Qwen checkpoints share a model
family. All five count in the primary decision.

Cohort: 250 fresh facts from the Hindi/English mLAMA join, with none shared with
the exploratory 250. Fixed selection seed 20261002. Relations in fixed order:
P36, P19, P20, P17, P27, P30, P37, P103, P140, P159. Select 25 per relation where
possible. If a relation has fewer than 25 usable facts, allocate the remaining
slots by round-robin over that fixed order, taking the next unused candidate.
Record all shortages and allocations before inference. Stop without inference
if fewer than 250 eligible facts exist in total.

Sorted candidates precede seeded randomization. Exclude exploratory target
subjects and triples, plus all older 461-task triples. Record any remaining
older-task subject overlap. Exclude observed multivalued subject/relation pairs
in either source. Four options must have distinct object IDs and English labels;
the swapped subject's known object is one of those options. Distractors may come
from the full single-valued join. No model outputs enter selection. Commit the
selection script, seeds, source-code checksums and this file together, then run
selection and commit the cohort manifest and input hash before model inference.

Facts whose subject token span cannot be located are excluded and counted per
model. Use a common eligible fact set across all three scripts and both clean
and corrupted prompts within each model. Record reasons and do not replace
excluded facts. No denominator or model-knowledge filter applies to primary tests.

Target renderings:
- Devanagari: native Hindi template and subject.
- Roman: compose from most frequent attested Dakshina word forms, deterministic
  ties, Unicode letter/mark matching, uroman fallback for unattested words.
  Record full-question and subject attestation; the fully attested full-question
  subset is descriptive only, including subject words in the coverage criterion.
- Urdu script: python-hutrans. Tool agreement is descriptive only: hutrans must
  agree exactly or at symmetric character error rate <0.05 with indic-trans or
  Aksharamukha on the native question, as in v3. Agreement is not human validation.

All scripts share the same four English answer options and order. Construct
rendered prefix, subject and suffix separately to preserve explicit spans.

Intervention: patch the post-block residual at the last subject-overlapping token
from a clean donor prompt (original subject) into a recipient whose subject is
swapped. Subject-overlapping tokens intersect the annotated span in at least one
Unicode letter, mark or number. Donors are clean same-script, both other scripts
separately, unrelated same-script subject, and self (corrupted recipient).
Devanagari is one of the cross-script donors for Roman and Urdu targets; it is
not duplicated for Devanagari targets. Unrelated donors differ in entity,
relation and object, chosen deterministically without model scores.

Margin: original-answer-option logit minus swapped-subject-answer-option logit.
Window: zero-based layer index / (number of layers - 1) in [0.10, 0.35], inclusive.
Every hypothesis/control statistic is averaged over the window within each fact
before averaging or bootstrapping over facts. Never select a peak layer.

## Positive control, per model

Target: Devanagari. Per-fact statistic: margin with same-script donor minus
margin with unrelated donor, averaged across the fixed window.
Pass if the mean is >0 and the one-sided fact-clustered bootstrap lower bound is
>0, with 2,000 resamples and alpha=0.05.

## Primary hypothesis, per model and target

Targets: Roman and Urdu script, separately. Per-fact statistic: margin with the
Devanagari donor minus margin with the same-script donor, into the same corrupted
recipient. The corruption baseline cancels. Average across window layers first.
Test: one-sided fact-clustered bootstrap, 2,000 resamples, all eligible facts.
Apply Holm correction across the two targets within each model, alpha=0.05.

Bootstrap implementation: seed 20261003, resample fact IDs with replacement,
preserving every layer, script and donor observation for a sampled fact. Report
one-sided lower bounds (5th percentile) and two-sided percentile 95% intervals.
For Holm, one-sided null-centered bootstrap p=(1 + count(bootstrap mean -
observed mean >= observed mean))/(2000+1). Correct both primary p-values together.
No normal-approximation or outcome-selected alternative is substituted.

## Decision rule

Per model and target: confirmed if and only if the positive control passes and
the Holm-adjusted primary test passes (p<0.05). If the control fails, the model
counts as not confirmed; report its primary result but do not interpret it.
Per target: confirmed if at least 4 of 5 models are confirmed.
Overall:
- Roman and Urdu both confirmed: confirmed.
- Roman only: partial. Roman uses the more reliable rendering.
- Otherwise: not confirmed, including Urdu-only success.

A failed control remains a reported limitation; it does not remove that model
from the five-model denominator. This is a test of subject-state interventions
in this recognition task, not a general claim about multilingual knowledge.

## Secondary analyses, not part of the decision

1. The same paired comparison in net recovery (minus unrelated donor), on facts
   with clean-minus-corrupt margin D>0.5, and D>0.05 as a sensitivity. For donor d,
   recovery=(patched_d-corrupt)/D and net recovery subtracts unrelated recovery
   before the within-fact window average. Eligibility is target-specific; report
   n and denominator distributions per model and target. Net-recovery donor
   contrasts cancel their common unrelated term. No ratios enter primary tests.
2. Direction: [Devanagari-minus-same donor into Roman] minus [Roman-minus-same
   donor into Devanagari], using the same raw-margin window statistic. Report
   fact-bootstrap intervals. Net-recovery direction uses jointly eligible facts.
3. The model rule of 3 of 4 excluding Sarvam, using the unchanged per-model tests.
4. Holm across all ten model/target tests as an additional multiplicity sensitivity.

## Descriptive analyses

Whole-subject-span same-script patching is a descriptive ceiling, never the
positive control. Do not patch whole spans across scripts. Within a script,
original and swapped subject token counts can also differ: use deterministic
relative-position nearest-neighbor alignment, round half up; a one-token
recipient receives the last donor token. Report both span lengths and the
mapping, plus the equal-token-count subset. It is not a mathematical upper bound.
Whole-span self patching is a numerical identity check.

Gap closure: among facts wrong in the clean target script but right in clean
Devanagari, patch the Devanagari subject state into the clean target and report
the fraction flipped to correct, compared with same-script and unrelated donors.
Average the flip indicator over window layers within fact. Same-script clean
patching is an identity control. Keep corrupted-recipient rescue separate.
Also report all-fact clean-target accuracy changes and the fraction of the native
accuracy gap closed; do not clip ratios. Mark a ratio interval unstable if fewer
than 95% of bootstrap draws have a finite denominator of the original sign.

Report raw-margin gains on fully attested Roman and hutrans tool-agreement Urdu
subsets with sizes, intervals and between-stratum contrasts. These are descriptive;
similar estimates alone do not establish equivalence or rule out rendering noise.
Regress each fact's Devanagari-donor raw-margin gain on clean Devanagari minus
clean target margin, with unadjusted and relation-adjusted slopes and fact-bootstrap
intervals. Report net-recovery outcome sensitivity separately to expose ratio
coupling. Keep exploratory and fresh cohort analyses separate.

Report raw curves for every layer and every donor. Save clean, corrupted and
patched four-option logits, predictions, margins, donor IDs, subject offsets,
span alignment, layers and metadata. Preserve BF16 residuals without lossy float16
conversion; record self-patch numerical discrepancies. A fixed four-fact smoke
run checks code and identities only; it does not select definitions or models.

## Integrity

The source-code SHA256 manifest, seeds, selection script and this file are committed
together before cohort selection. The enclosing Git commit identifies the complete
code state; it cannot contain its own Git hash. The subsequent frozen-cohort
manifest records that commit, raw-data hashes and the rendered-cohort hash.
Source-text hashes normalize CRLF to LF for portability across Windows and Linux.
No definitions change after cohort selection. Any necessary implementation repair
or deviation is recorded with date in DEVIATIONS.md; original inputs and failed
runs are retained. Write v4 outputs additively and verify prior artifact hashes.

## Unit-selection identity factorial

Use the nine available released cached languages, the pinned ICU ASCII romanizer,
and the existing Gemma-2-2B model. For target t: A=native target/native other-eight
background, B=native target/Roman background, C=Roman target/native background,
D=Roman target/Roman background. Report A-C (target-only), A-B (background-only),
A-D (both), plus B-D and C-D as secondary conditional contrasts. Primary target
languages: Hindi, Urdu, English, Spanish, Japanese and Korean; keep all nine in
the selection background. Use the same 2x2 on all five main checkpoints.

English and Spanish are approximate identity controls, not presumed identical:
audit exact text/token identity, since ICU ASCII normalization can alter accents
or punctuation. Additionally copy their native target counts exactly into their
Roman target column as a strict identity control; background manipulation remains
unchanged. This is an analytic control and is labeled separately from ICU text.

Collect per-sentence per-layer positive activation-token counts and token totals,
including BOS but excluding batch padding, matching the released raw-neuron
definition. Save counts as lossless integers on the private Modal volume. Use
float32 Gemma-2-2B to match the prior released-counter loading and BF16 for main
models; compare a fixed small batch against batch-one counts and record numerical
differences. Use no semantic or behavioral outcome to select sentences.

Bootstrap 50 sentence resamples per language (997 development sentences, or the
actual released cached count), seed 20261004. Pair native/Roman draws by source
sentence. Reuse each replicate across A/B/C/D, languages and selection fractions
0.005/0.01/0.02/0.05; global activity quantile stays 0.95. Refit the selector inside
each resample. Report percentile 95% intervals, noting Monte Carlo coarseness of
50 draws. Report Hindi-minus-English and Urdu-minus-English paired overlap
differences, with Spanish comparisons as additional controls. Global (layer,
neuron) identities define overlap; empty unions are undefined, not perfect matches.
Include results from original count tensors separately from newly collected counts.

## Retrieval decomposition

Use the same 2,000 native/human-Roman pairs and 200/800 calibration/evaluation
split, all five checkpoints. All perturbations use independent deterministic
seeds by item, script and condition. Keep existing within-word shuffle as frozen.
Measure unchanged lexical-word rates, stratified by grapheme length.

New conditions: (1) within-word derangement forcing changed text whenever a word
has >=2 distinct grapheme clusters (all-identical clusters cannot change and are
reported); (2) sentence-wide grapheme shuffle including spaces/punctuation, keeping
the full grapheme inventory and length; (3) sentence-wide lexical-grapheme shuffle
with digit strings, Latin-containing tokens and non-letter positions protected;
(4) independent random lexical-word replacement from the same source/script
lexicon at identical grapheme length, excluding the original word where possible.
Construct script lexicons from Dakshina native and attested Roman word forms.
Report missing length bins and unavoidable unchanged words rather than inventing
unattested random words. All are machine perturbations, not human-written data.

The requested primary comparison uses the intact-calibration-selected both6 layer
and the SAME perturbation-specific calibration-refit transform procedure as the
existing within-word shuffle. Also apply the intact fitted transform to every
condition, so "same transform" is evaluated literally as a transfer sensitivity.
Keep calibration-selected layers fixed across conditions. Report raw and both6
curves, selected scores, retained fractions and intact-minus-deranged differences
at every layer, using article-clustered 2,000-replicate intervals. Chance is 1/800.
The five-bar overview is intact, within-word, sentence-wide, random-same-length,
and input embeddings; derangement/protected variants have their own full table.

Cross-script paraphrase retrieval uses the frozen critic-accepted paraphrases
with number preservation, plus the v3 LaBSE/entity-filtered sensitivity. Against
the same complete original candidate pool, compare native original->human Roman
original, native paraphrase->native original, and native paraphrase->human Roman
original, under raw and both6 geometry. Use intact native/Roman calibration layers
and transformations. Pool-specific chance, R@1, MRR, margins and article intervals
are reported. No new paraphrases are generated to improve results.

## Rendering gap closure, reporting and preservation

On the old full 461-fact and fully attested 152-Hindi/253-Urdu cohorts, report
native, uroman and composed accuracy; residual native-minus-composed gap; and
(composed-uroman)/(native-uroman) with paired entity bootstrap. Apply the same
unstable-denominator rule as above and do not clip shares. This is a paired
rendering sensitivity, not a proof of equal question quality.

Write only new data/revision-v4, results/*-v4 and outputs/revision-v4 artifacts.
Keep v1-v3 inputs, drafts, figures, tables and releases unchanged; hash the v3
package and PDFs before work. Preserve every completed/failed run and deviation.
Publish a new additive private GitHub/Hugging Face revision with commands,
checksums, per-item outputs, analysis tables, figures and a new report/draft.
Contact the Verma authors for the eleven-language panel and Figure 8 values as
requested; any response does not retroactively alter these frozen primary tests.
